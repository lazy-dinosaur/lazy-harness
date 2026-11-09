"""Read-only adapter for the existing native broker, not business authority."""
from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import task321_readonly_closeout as ro


class NativeFinancialInvariant:
    """Retain the exact old prefix; distinguish in-flight from terminal UNKNOWN."""
    def __init__(self, output, raw, totals):
        self.output=Path(output)
        self.raw=raw
        self.old_rows=[json.loads(r) for r in raw.splitlines()]
        self.old_latest={r['id']:r for r in self.old_rows}
        self.totals=totals

    def __call__(self, broker, inflight):
        if broker is None:return
        if not (self.output/'trial-paid.jsonl').read_bytes().startswith(self.raw):
            raise ValueError('original 4447 ledger bytes lost')
        if broker.ledger.rows[:len(self.old_rows)] != self.old_rows:
            raise ValueError('original ledger semantic prefix changed')
        latest={r['id']:r for r in broker.ledger.rows}
        holds={k:r for k,r in self.old_latest.items() if r['state']=='reserved'}
        if not all(latest[k]==r for k,r in holds.items()):
            raise ValueError('original UNKNOWN carry changed')
        pending={k for k,r in latest.items() if k not in self.old_latest and r['state']=='reserved'}
        current=getattr(broker,'current_request',None)
        legitimate=inflight and current is not None and len(pending)<=1 and all(latest[k].get('request')==current for k in pending)
        if pending and not legitimate:raise ValueError('new UNKNOWN/HOLD terminal reservation')
        if broker.stopped:raise ValueError('native failure/HOLD terminal')
        liability=Decimal(str(self.totals(broker.ledger.rows,broker.carry)[1]))
        if not liability.is_finite() or liability>Decimal('1'):
            raise ValueError('global liability including uncertainty exceeds USD1')


class ReadOnlyFacade:
    """Only READ compatibility deadlines/checks; no effect/rebind/business interface."""
    def __init__(self, scope, financial_check):
        self._scope = scope
        self._financial_check = financial_check
        self._broker = None
        self._inflight = False

    @property
    def physical_end(self): return self._scope.approval.expires

    @property
    def write_end(self): return self.physical_end  # new READ deadline ONLY

    def attach(self, broker):
        self._broker = broker
        self.final_read_check()
        original = broker.exchange

        def exchange(kind, body, role):
            # Keep the existing >3 partition owner. Only its recursive leaves count.
            if kind == 'jev' and len(body['questions']) > 3:
                self.final_read_check()
                return original(kind, body, role)
            self.final_read_check()
            delta = self.project(kind, body)
            self._budget(delta)

            def leaf():
                self._inflight = True
                try:
                    return original(kind, body, role)
                finally:
                    # Preserve actual attempts even on failure. The request scope makes
                    # failures terminal; no following callback can retry native transport.
                    try: self._sync()
                    finally: self._inflight = False
            try:
                result = self._scope.request(leaf, http_requests=delta.get('jev_http',0))
                self.final_read_check()
                return result
            except BaseException:
                self._scope.unknown = True
                raise
        broker.exchange = exchange

    @staticmethod
    def project(kind, body):
        if kind == 'jev' and 0 < len(body['questions']) <= 3:
            return {'jev_http': 1, 'logical': len(body['questions'])}
        if kind == 'embedding' and type(body['input']) is list and body['input']:
            return {'embedding_post': 1, 'embedding_inputs': len(body['input'])}
        raise ValueError('SDK/foreign/empty native READ request forbidden')

    def _budget(self, delta):
        caps = ro.READ_CAPS
        if any(self._scope.counters[k] + delta.get(k, 0) > caps[k] for k in ro.BASELINE):
            raise ValueError('cumulative READ cap exceeded before native callback')
        if self._scope.counters['jev_http'] + delta.get('jev_http', 0) - ro.BASELINE['jev_http'] > ro.READ_HTTP_ALLOWANCE:
            raise ValueError('additional READ HTTP allowance exceeded before native callback')

    def _sync(self):
        if self._broker is None: return
        actual = self._broker.new
        if set(actual) != set(ro.BASELINE): raise ValueError('native counter schema drift')
        delta = {k: actual[k] - self._scope.counters[k] for k in actual}
        if any(type(actual[k]) is not int or delta[k] < 0 for k in actual):
            raise ValueError('native cumulative counter reset')
        if any(delta.values()): self._scope.account(delta)

    def final_read_check(self):
        self._sync()
        self._scope.final_read_check()
        self._financial_check(self._broker, self._inflight)

    check = final_read_check


# Reserve cleanup INSIDE the original READ window; no expiry/lease extension.
# This is an execution budget, not a measured guarantee of cleanup duration.
REGISTERED_CLEANUP_SECONDS = 30
REGISTERED_MIN_LAUNCH_SECONDS = 1


def registered_probe_command(owner, output, auth):
    """Exact original batch.registered Node command; no algorithm/tool substitute."""
    return ['node', str(owner.E/'registered_probe.mjs'), str(output),
            str(Path(auth['runtimePath']).parents[2])]


class _RegisteredSubprocessPort:
    def __init__(self, original, command, approval, read_check, clock):
        self.original, self.command = original, command
        self.approval, self.read_check, self.clock = approval, read_check, clock

    def __getattr__(self, name):
        return getattr(self.original, name)

    def run(self, *args, **kwargs):
        # Only the exact registered owner's command is shadowed. Other commands,
        # all original env/cwd/auth/capture kwargs and all other ports pass through.
        if len(args) == 1 and args[0] == self.command:
            import math
            self.read_check()
            now = self.clock()  # AFTER checks, immediately before the actual launch
            remaining = self.approval.expires - now
            executable_budget = remaining - REGISTERED_CLEANUP_SECONDS
            if (not all(math.isfinite(v) for v in
                        (now, self.approval.issued, self.approval.expires, executable_budget)) or
                    now < self.approval.issued or
                    executable_budget < REGISTERED_MIN_LAUNCH_SECONDS):
                raise ValueError('READ expired/insufficient remaining time before registered launch')
            kwargs = {**kwargs, 'timeout': executable_budget}
        return self.original.run(*args, **kwargs)


from contextlib import contextmanager


@contextmanager
def registered_read_deadline(owner, approval, output, auth, read_check, *, clock=None):
    """Shadow ONLY owner.subprocess, never the process-global subprocess.run.

    Deadline = fresh remaining READ seconds MINUS the reserved 30s cleanup budget.
    At least 1s executable time must remain. Original expiry, outer watchdog and
    per-query 180000ms signals, query bodies, owner, auth and env are unmodified.
    """
    import time
    original = owner.subprocess
    owner.subprocess = _RegisteredSubprocessPort(original,
        registered_probe_command(owner, output, auth), approval, read_check, clock or time.time)
    try:
        yield
    finally:
        owner.subprocess = original
