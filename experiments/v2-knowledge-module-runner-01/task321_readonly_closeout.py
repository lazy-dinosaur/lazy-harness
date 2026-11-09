"""Task321 distinct read-only closeout authority; never grants business execution.

The caller is the trusted same-UID HOST, not a hostile Python/OS sandbox. This module
has no signer, no execution journal rebind, and no business-effect capability.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import threading
import time
from typing import Mapping, Callable

import durable_role_review as durable

PURPOSE = 'task321-readonly-closeout'
MAX_WINDOW = 3600
# Jev caps are cumulative totals; the additional READ allowance is separately 130.
READ_CAPS = {'sdk': 0, 'jev_http': 300, 'logical': 900, 'embedding_post': 8, 'embedding_inputs': 128, 'total_usd': '1'}
READ_HTTP_ALLOWANCE = 130
BASELINE = {'sdk': 0, 'jev_http': 118, 'logical': 252, 'embedding_post': 2, 'embedding_inputs': 7}
GLOBAL_BASELINE = {'sdk': 182, 'jev_http': 1154, 'logical': 2088, 'embedding_post': 84, 'embedding_inputs': 138}
OLD_OPERATION = 'Task314:D:'


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value) -> str:
    return durable.canonical(value)


@dataclass(frozen=True, slots=True)
class ReadOnlyApproval:
    purpose: str
    target_root: str
    old_operation: str
    old_packet_sha: str
    old_final_snapshot: str
    canonical_id: str
    current_packet_sha: str
    current_code_pins: tuple[tuple[str, str], ...]
    current_data_pins: tuple[tuple[str, str], ...]
    financial_prefix_sha: str
    financial_prefix_rows: int
    caps: tuple[tuple[str, object], ...]
    reviewer: str
    issued: int
    expires: int


@dataclass(slots=True)
class ReadOnlyScope:
    """READ-only admission, cumulative accounting and drift pinning.

    Only `request` can invoke an externally supplied read callback. No business
    perform/effect/rebind/reconcile methods are provided.
    """
    approval: ReadOnlyApproval
    counters: dict[str, int] = field(default_factory=lambda: dict(BASELINE))
    pin_check: Callable[[], None] | None = None
    snapshot_check: Callable[[], str] | None = None
    expected_snapshot: str | None = None
    unknown: bool = False
    requests: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _counter_highwater: dict[str, int] = field(default_factory=lambda: dict(BASELINE), repr=False)
    _request_highwater: int = field(default=0, repr=False)

    def check(self, *, now: int | None = None) -> None:
        current = int(time.time()) if now is None else now
        if not self.approval.issued <= current < self.approval.expires:
            raise ValueError('read-only grant expired/not yet active')
        if self.unknown:
            raise ValueError('UNKNOWN/HOLD permanently blocks further READ')
        if self.counters != self._counter_highwater or self.requests < self._request_highwater:
            raise ValueError('cumulative counters reset/backward drift')
        if self.pin_check is not None:
            self.pin_check()
        if self.snapshot_check is not None and self.snapshot_check() != self.expected_snapshot:
            raise ValueError('current PostgreSQL snapshot drift')

    def admit_read(self, *, purpose: str, requests: int = 1, now: int | None = None) -> None:
        self.check(now=now)
        if purpose != PURPOSE or type(requests) is not int or requests < 0:
            raise ValueError('read-only request admission denied')
        if self.counters['jev_http'] - BASELINE['jev_http'] + requests > READ_HTTP_ALLOWANCE:
            raise ValueError('additional READ HTTP allowance exhausted')

    def account(self, delta: Mapping[str, int], *, now: int | None = None) -> None:
        with self._lock:
            self.check(now=now)
            allowed = {'sdk': 0, 'jev_http': READ_CAPS['jev_http'], 'logical': READ_CAPS['logical'],
                       'embedding_post': READ_CAPS['embedding_post'], 'embedding_inputs': READ_CAPS['embedding_inputs']}
            if set(delta) - set(allowed) or any(type(v) is not int or v < 0 for v in delta.values()):
                raise ValueError('invalid cumulative counter delta')
            next_values = {k: self.counters.get(k, 0) + delta.get(k, 0) for k in allowed}
            if any(next_values[k] > allowed[k] for k in allowed):
                raise ValueError('cumulative read cap exceeded')
            if next_values['jev_http'] - BASELINE['jev_http'] > READ_HTTP_ALLOWANCE:
                raise ValueError('additional READ HTTP allowance exceeded')
            self.counters.clear(); self.counters.update(next_values)
            self._counter_highwater.clear(); self._counter_highwater.update(next_values)

    def request(self, callback: Callable, *args, purpose: str = PURPOSE, http_requests: int = 1, **kwargs):
        with self._lock:
            self.admit_read(purpose=purpose, requests=http_requests)
            self.requests += 1
            self._request_highwater = self.requests
            before = dict(self.counters)
        try:
            result = callback(*args, **kwargs)
        except BaseException:
            # Transport ambiguity/failure is terminal. Never retry this scope.
            with self._lock:
                self.unknown = True
            raise
        try:
            with self._lock:
                self.check()
                if self.counters == before:
                    # Callback must report/account its actual transport before returning.
                    raise ValueError('READ callback did not report native cumulative accounting')
        except BaseException:
            self.unknown = True
            raise
        return result

    def final_read_check(self, *, now: int | None = None) -> None:
        self.check(now=now)


def _read_fd(fd: int) -> bytes:
    if type(fd) is not int or fd < 0:
        raise ValueError('trusted grant key file descriptor required')
    try:
        os.lseek(fd, 0, os.SEEK_SET)
    except OSError:
        pass
    chunks = []; size = 0
    while True:
        block = os.read(fd, 4096)
        if not block: break
        size += len(block)
        if size > 4096: raise ValueError('trusted key exceeds bound')
        chunks.append(block)
    key = b''.join(chunks)
    if len(key) < 32: raise ValueError('trusted key too short')
    return key


def verify_external_grant(envelope: Mapping, key_fd: int, expected_body: Mapping, *, now: int | None = None) -> ReadOnlyApproval:
    """Verify Parent HMAC and exact packet-bound closed schema."""
    if type(envelope) is not dict or set(envelope) != {'body', 'mac'} or type(envelope['body']) is not dict:
        raise ValueError('signed external grant envelope required')
    body = envelope['body']; key = _read_fd(key_fd)
    mac = hmac.new(key, canonical(body).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, str(envelope['mac'])):
        raise ValueError('Parent HOST signature invalid')
    required = {'purpose', 'target_root', 'old_operation', 'old_packet_sha', 'old_final_snapshot',
                'canonical_id', 'current_packet_sha', 'current_code_pins', 'current_data_pins',
                'financial_prefix_sha', 'financial_prefix_rows', 'caps', 'reviewer', 'issued', 'expires'}
    if set(body) != required or canonical(body) != canonical(dict(expected_body)):
        raise ValueError('signed grant differs from exact current packet/schema')
    if body['purpose'] != PURPOSE or canonical(body['caps']) != canonical(READ_CAPS):
        raise ValueError('grant purpose/cumulative caps mismatch')
    if type(body['current_code_pins']) is not dict or type(body['current_data_pins']) is not dict:
        raise ValueError('pin sets must be exact mappings')
    for pins in (body['current_code_pins'], body['current_data_pins']):
        if not pins or any(type(k) is not str or type(v) is not str or len(v) != 64 for k, v in pins.items()):
            raise ValueError('malformed/empty current pins')
    current = int(time.time()) if now is None else now
    if (type(body['issued']) is not int or type(body['expires']) is not int or
        not body['issued'] <= current < body['expires'] <= current + MAX_WINDOW or
        body['expires'] - body['issued'] > MAX_WINDOW):
        raise ValueError('read-only grant expiry must be current and <=3600 seconds')
    if (not isinstance(body['reviewer'], str) or not body['reviewer'].strip() or
        body['financial_prefix_rows'] != 4447 or len(body['financial_prefix_sha']) != 64):
        raise ValueError('reviewer or immutable financial-prefix baseline mismatch')
    if not isinstance(body['old_operation'], str) or not body['old_operation'].startswith(OLD_OPERATION) or len(body['old_operation']) != len(OLD_OPERATION)+64:
        raise ValueError('old operation identity malformed')
    return ReadOnlyApproval(
        purpose=body['purpose'], target_root=body['target_root'], old_operation=body['old_operation'],
        old_packet_sha=body['old_packet_sha'], old_final_snapshot=body['old_final_snapshot'],
        canonical_id=body['canonical_id'], current_packet_sha=body['current_packet_sha'],
        current_code_pins=tuple(sorted(body['current_code_pins'].items())),
        current_data_pins=tuple(sorted(body['current_data_pins'].items())),
        financial_prefix_sha=body['financial_prefix_sha'], financial_prefix_rows=body['financial_prefix_rows'],
        caps=tuple(sorted(body['caps'].items())), reviewer=body['reviewer'], issued=body['issued'], expires=body['expires'])


def verify_old_journal(db_path: Path, key: bytes, *, operation: str, expected_snapshot: str,
                       packet_path: Path, code_pins: Mapping[str, str], data_pins: Mapping[str, str],
                       archive_paths: Mapping[str, Path] | None = None, now: int | None = None) -> dict:
    """Authenticate actual completed pipeline schema, archive MACs and final edge chain."""
    if not code_pins and not data_pins:
        raise ValueError('complete nonempty old authenticated pin set required')
    if len(key) != 32: raise ValueError('internal journal key length invalid')
    uri = Path(db_path).resolve().as_uri() + '?mode=ro'
    db = sqlite3.connect(uri, uri=True)
    try:
        db.execute('PRAGMA query_only=ON')
        row = db.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?', (operation,)).fetchone()
        generic = db.execute('select spec,mac,stage,status,state,receipt from execution where operation=?', (operation,)).fetchone()
        if not row or not generic: raise ValueError('old execution journal missing')
        spec = json.loads(row[0]); receipt = json.loads(row[5]) if row[5] else None
        mac_ok = hmac.compare_digest(row[1], hmac.new(key, canonical(spec).encode(), hashlib.sha256).hexdigest())
        receipt_body = receipt.get('body') if type(receipt) is dict else None
        receipt_mac_ok = (type(receipt_body) is dict and type(receipt.get('mac')) is str and
            hmac.compare_digest(receipt['mac'], hmac.new(key, canonical(receipt_body).encode(), hashlib.sha256).hexdigest()))
        generic_mac_ok = hmac.compare_digest(generic[1], hmac.new(key, canonical(spec).encode(), hashlib.sha256).hexdigest())
        # Actual generic execution record remains its original bound-pipeline/prestate row.
        generic_ok = (generic[0] == row[0] and generic[2] == 0 and generic[3] == 'bound-pipeline'
                      and generic[4] == spec.get('prestate') and generic[5] is None and generic_mac_ok)
        if (spec.get('operation') != operation or spec.get('packet') is None or
            row[2] != 'complete' or row[3] != 7 or row[4] != expected_snapshot or
            not receipt_mac_ok or receipt_body.get('phase') != 'canonical' or
            receipt_body.get('after') != expected_snapshot or not mac_ok or not generic_ok):
            raise ValueError('old completed pipeline/generic MAC/state/receipt mismatch')
        current = time.time() if now is None else now
        if not isinstance(spec.get('physical_end'), (int,float)) or spec['physical_end'] >= current:
            raise ValueError('old physical lease is not historical/expired')
        if sha_file(Path(packet_path)) != spec.get('packet'): raise ValueError('old completed packet mismatch')
        for path, expected in (*code_pins.items(), *data_pins.items()):
            if sha_file(Path(path)) != expected: raise ValueError('old packet pin drift: ' + str(path))
        archives = {}
        archive_paths = dict(archive_paths or {})
        edge_dir = archive_paths.pop('_edge_dir', None)
        for name, path in archive_paths.items():
            archive_row = db.execute('select archive,mac from "'+name+'" where operation=?', (operation,)).fetchone()
            if not archive_row: raise ValueError('required old authenticated archive missing: '+name)
            archive = json.loads(archive_row[0])
            valid = hmac.compare_digest(archive_row[1], hmac.new(key, canonical(archive).encode(), hashlib.sha256).hexdigest())
            if not valid: raise ValueError('old archive MAC invalid: '+name)
            if type(archive) is not dict or archive.get('operation', operation) != operation:
                raise ValueError('old archive operation binding invalid: '+name)
            archives[name] = archive
        chain = []
        previous = spec.get('prestate')
        for phase in ('complete','route','actor','canonical'):
            if edge_dir is None: break
            # Edge filenames and generation are fixed by the authenticated old spec.
            edge_path = Path(edge_dir) / f"{spec.get('generation')}-{phase}-edge.json"
            if not edge_path.is_file(): raise ValueError('old final edge missing: '+phase)
            edge = json.loads(edge_path.read_text(encoding='utf-8')); body=edge['body']
            valid_mac = hmac.compare_digest(edge['mac'], hmac.new(key, canonical(body).encode(), hashlib.sha256).hexdigest())
            valid = valid_mac and body.get('operation') == operation and body.get('phase') == phase and body.get('before') == previous
            if not valid: raise ValueError('old final edge chain invalid: '+phase)
            previous=body.get('after');chain.append(body)
        if chain and (previous != expected_snapshot or chain[-1].get('after') != expected_snapshot or
                      receipt_body.get('phase') != chain[-1].get('phase') or receipt_body.get('after') != chain[-1].get('after')):
            raise ValueError('old final edge receipt/snapshot mismatch')
        return {'spec':spec,'pipeline_row':row,'generic_row':generic,'receipt':receipt,'archives':archives,
                'final_edges':chain,'old_mac_valid':True,'generic_mac_valid':True,'old_expired':True,'journal_opened_readonly':True}
    finally: db.close()


def verify_pin_sets(root: Path, packet: Mapping, *, excluded_paths=()) -> dict:
    """Verify every authenticated old pin; exclusions cannot suppress expected pins."""
    root=Path(root).resolve(); excluded=set(excluded_paths)
    pins=packet['source-manifest.json']['pins']
    missing=[];drift=[]
    for relative,expected in pins.items():
        if relative in excluded:
            missing.append(relative); continue
        path=root/relative
        if not path.is_file(): missing.append(relative)
        elif sha_file(path)!=expected: drift.append(relative)
    return {'old_pin_count':len(pins),'missing':sorted(missing),'drift':sorted(drift),'pins_valid':not missing and not drift}


def reserve_once(run_dir: Path, approval: ReadOnlyApproval) -> Path:
    """Create invocation-only O_EXCL receipt; never touch the old journal."""
    run_dir=Path(run_dir);run_dir.mkdir(mode=0o700,parents=True,exist_ok=False)
    path=run_dir/'read-only-run.json'
    payload={'purpose':PURPOSE,'old_operation':approval.old_operation,'old_packet_sha':approval.old_packet_sha,
             'packet_sha':approval.current_packet_sha,'expires':approval.expires,'reviewer':approval.reviewer,
             'issued':approval.issued,'requests':0,'status':'reserved'}
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as stream:
        json.dump(payload,stream,sort_keys=True,separators=(',',':'));stream.flush();os.fsync(stream.fileno())
    return path
