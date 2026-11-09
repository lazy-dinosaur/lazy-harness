"""Fresh D execution capability, separate from immutable static MODEL evidence.

Only trusted HOST startup may construct ReviewedDApproval/HostDExecutionAuthority.
Python same-UID callers are trusted: this is not a sandbox against malicious HOST code.
No env/job/model boolean, provider callback, old permit renewal or raw JSON importer.
Journal CAS is local SQLite; business effects MUST retain their own transaction/CAS.
"""
import copy
from contextlib import contextmanager, closing
from dataclasses import dataclass
import hmac
from pathlib import Path
import sqlite3
import time

import durable_role_review as durable
from writer_worker import digest
from task314_evidence import OPERATION, ROLES, StaticEvidence, DStaticVerifier, file_sha

STAGES = ('namespace', 'ordinary-record', 'worktime-actor-canonical', 'independent-restore-hybrid')
EXECUTION_DIRECTORY = '.local/g16-task314-D-execution-private'


@dataclass(frozen=True)
class StagePlan:
    name: str
    before: str
    after: str
    receipt_digest: str


@dataclass(frozen=True)
class ReviewedDApproval:
    """Created by independent Parent review in trusted startup, NEVER by controller.

    Review binds exact current executable pins, evidence, reconstructed prestate and
    all planned transitions/receipts. An absent/unplannable stage is HOLD, not a wildcard.
    No instances are created by production imports, preflight or execution CLI.
    """
    root: str
    packet_sha: str
    reviewer: str
    operation: str
    evidence_hashes: dict
    code_pins: dict
    prestate: str
    stages: tuple


def initialize_execution(root, directory):
    if Path(directory) != Path(root)/EXECUTION_DIRECTORY:raise ValueError('stable D journal location required; no new namespace replay')
    """Explicit future trusted startup provisioning. Never called by offline preflight."""
    durable.initialize(root, directory)
    with closing(sqlite3.connect(Path(directory) / 'reviews.sqlite')) as db:
        db.execute('create table execution (operation text primary key, spec text not null, mac text not null, stage integer not null, status text not null, state text not null, receipt text)')


class ExecutionReceipt(dict):
    """Not a new model review. Authority is this current HOST execution capability."""
    def __init__(self, authority, evidence):
        from task314_pipeline import PipelineAuthority
        if type(authority) not in (HostDExecutionAuthority, PipelineAuthority) or type(evidence) is not StaticEvidence:
            raise ValueError('trusted current HOST grant and typed static evidence required')
        self._authority, self._evidence = authority, evidence
        super().__init__(copy.deepcopy(evidence.envelope['payload']))

    def __deepcopy__(self, memo):
        result = ExecutionReceipt(self._authority, self._evidence)
        result.clear(); result.update(copy.deepcopy(dict(self), memo))
        return result

    def verified(self):
        try:
            self._authority.check(receipt=True)
            return (dict(self) == self._evidence.envelope['payload'] and
                    self._authority.approval.evidence_hashes.get(self._evidence.role) == self._evidence.fingerprint)
        except (ValueError, OSError, sqlite3.Error, KeyError, TypeError):return False


class ExecutionScope:
    def __init__(self, authority, evidence):
        self.authority, self.evidence = authority, evidence

    def review(self, policy, req, semantic, evaluate):
        # evaluate deliberately NOT called; counter stays zero new MODEL reviews.
        e = self.evidence
        if req != e.request or semantic != e.semantic:raise ValueError('current execution request/semantic binding mismatch')
        self.authority.check(receipt=True)
        return ExecutionReceipt(self.authority, e)

    def retain_hold(self, *args):raise ValueError('execution scope cannot import/clear/rewrite historical judgments')
    def record(self, *args):raise ValueError('execution scope cannot record a MODEL completion')


class HostDExecutionAuthority:
    def __init__(self, approval, packet_path, verifier, evidence, policies, requests,
                 directory, current_state, ttl_seconds=900):
        if (type(approval) is not ReviewedDApproval or type(verifier) is not DStaticVerifier or
            not callable(current_state) or type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 900):
            raise ValueError('explicit trusted Parent-reviewed HOST startup capability required')
        if (approval.operation != OPERATION or approval.root != str(verifier.policy.root) or not approval.reviewer.strip() or
            file_sha(packet_path) != approval.packet_sha or set(approval.evidence_hashes) != set(ROLES) or
            set(evidence) != set(ROLES) or set(policies) != set(ROLES) or set(requests) != set(ROLES)):
            raise ValueError('independent reviewed packet/root/roles/operation mismatch')
        if Path(directory) != Path(approval.root)/EXECUTION_DIRECTORY:raise ValueError('stable D journal location required')
        import source_role_contract as rc
        packet_path=durable.safe_path(Path(packet_path))
        packet=rc.strict_json(packet_path.read_text())
        if packet.get('format') != 'Task314-frozen-independent-review-packet/1':raise ValueError('frozen independent packet required')
        for name, sha in packet['manifests'].items():
            if Path(name).name != name or file_sha(packet_path.parent/name) != sha:raise ValueError('reviewed manifest drift')
        source=rc.strict_json((packet_path.parent/'source-manifest.json').read_text())
        if source['pins'] != approval.code_pins:raise ValueError('approval differs from independently frozen CODE manifest')
        if not approval.code_pins or not all(file_sha(Path(approval.root)/p) == h for p,h in approval.code_pins.items()):
            raise ValueError('current audited executable pin mismatch')
        # The independent verifier must itself be among the independently approved pins.
        for name in ('task314_evidence.py','task314_execution.py','source_role_contract.py'):
            if 'experiments/v2-knowledge-module-runner-01/' + name not in approval.code_pins:
                raise ValueError('missing independent verifier/execution/dispatch pin')
        if (len(approval.stages) != len(STAGES) or tuple(s.name for s in approval.stages) != STAGES or
            any(type(s) is not StagePlan or not all(isinstance(v,str) and len(v)==64 for v in (s.before,s.after,s.receipt_digest)) for s in approval.stages) or
            approval.stages[0].before != approval.prestate or
            any(a.after != b.before for a,b in zip(approval.stages,approval.stages[1:]))):
            raise ValueError('exact independently reviewed stage/CAS/receipt plan required')
        for role in ROLES:
            proof = verifier.verify(evidence[role], policies[role], requests[role])
            if proof['evidence_hash'] != approval.evidence_hashes[role]:raise ValueError('reviewed static evidence hash mismatch')
        if digest(current_state()) != approval.prestate:raise ValueError('prestate changed before grant/first mutation')
        self.approval = copy.deepcopy(approval)
        self.evidence = evidence.copy(); self.current_state = current_state
        self.store = durable.DurableReviewStore(Path(approval.root),Path(directory),verifier.policy.host,'Task314-Parent-HOST',current_state,OPERATION,ttl_seconds)
        now = int(time.time())
        self.spec = {'operation':OPERATION,'root':approval.root,'packet_sha':approval.packet_sha,
                     'approval':digest(approval_value(approval)),'issued':now,'expires':now+ttl_seconds}
        self.mac = self.store._mac(self.spec)
        with self.connect() as db:
            db.execute('begin immediate')
            # Stable operation PRIMARY KEY: restart/concurrency/new grant cannot replay.
            db.execute('insert into execution values(?,?,?,?,?,?,?)',
                       (OPERATION,durable.canonical(self.spec),self.mac,0,'ready',approval.prestate,None))
            db.commit()

    @contextmanager
    def connect(self):
        with self.store.connect() as db:yield db

    def _row(self, db):
        row = db.execute('select spec,mac,stage,status,state,receipt from execution where operation=?',(OPERATION,)).fetchone()
        if (not row or row[0] != durable.canonical(self.spec) or row[1] != self.mac or
            not hmac.compare_digest(self.store._mac(self.spec),self.mac)):
            raise ValueError('current grant journal/authentication mismatch')
        now = int(time.time())
        if not self.spec['issued'] <= now < self.spec['expires']:raise ValueError('current execution permit expired; no revival')
        return row

    def _dependencies(self):
        a = self.approval
        if any(file_sha(Path(a.root)/p) != h for p,h in a.code_pins.items()):raise ValueError('current CODE drift')
        if any(e.fingerprint != a.evidence_hashes[role] for role,e in self.evidence.items()):raise ValueError('static evidence changed')

    def check(self, *, receipt=False):
        self._dependencies()
        with self.connect() as db:row = self._row(db)
        actual=digest(self.current_state())
        allowed={row[4]}
        if receipt and row[3]=='pending' and row[2]<len(STAGES):allowed.add(self.approval.stages[row[2]].after)
        if (row[3] not in (('ready','pending') if receipt else ('ready',)) or actual not in allowed):
            raise ValueError('pending/replayed/unplanned current state; reconciliation required')
        return True

    def bind(self, policy, role):
        if role not in ROLES or type(policy).__name__ not in ('NormalAdmissionPolicy','DomainReviewPolicy'):
            raise ValueError('only exact separately verified D NORMAL/DOMAIN policies may bind')
        from task314_evidence import data
        e = self.evidence[role]
        if (policy.host_id != data(e.request)['host_id'] or policy.provider != e.envelope['body']['provider'] or
            policy.model != e.envelope['body']['model']):raise ValueError('role policy drift')
        object.__setattr__(policy,'_reviews',ExecutionScope(self,e))
        return policy

    def perform(self, stage, effect):
        """Reserve before effect. Crash/unknown leaves pending and NEVER auto-replays."""
        self._dependencies()
        with self.connect() as db:
            db.execute('begin immediate'); row = self._row(db); index = row[2]
            if (row[3] != 'ready' or index >= len(STAGES) or stage != STAGES[index] or
                digest(self.current_state()) != row[4] or row[4] != self.approval.stages[index].before):
                raise ValueError('stage replay/concurrency/prestate CAS rejected')
            changed = db.execute("update execution set status='pending' where operation=? and status='ready' and stage=?",(OPERATION,index)).rowcount
            if changed != 1:raise ValueError('stage CAS lost')
            db.commit()
        receipt = effect()  # Code-owned callable, never eval/model answer as shell.
        self.reconcile_applied(stage, receipt)
        return receipt

    def reconcile_applied(self, stage, receipt):
        """Independent exact receipt+current-state proof only; UNKNOWN remains pending.

        This reconciles an applied effect, never authorizes a repeat. No assertion of
        cross-store atomicity: a crash before a provable receipt needs human HOLD.
        """
        self._dependencies()
        with self.connect() as db:
            db.execute('begin immediate'); row = self._row(db); index = row[2]
            if row[3] != 'pending' or index >= len(STAGES) or STAGES[index] != stage:raise ValueError('no matching pending stage')
            plan = self.approval.stages[index]
            if digest(receipt) != plan.receipt_digest or digest(self.current_state()) != plan.after:
                raise ValueError('unproved current effect/receipt CAS; retain UNKNOWN no replay')
            status = 'complete' if index+1 == len(STAGES) else 'ready'
            db.execute("update execution set stage=?,status=?,state=?,receipt=? where operation=? and stage=? and status='pending'",
                       (index+1,status,plan.after,durable.canonical(receipt),OPERATION,index))
            db.commit()


def approval_value(a):
    return {'root':a.root,'packet_sha':a.packet_sha,'reviewer':a.reviewer,'operation':a.operation,
            'evidence_hashes':a.evidence_hashes,'code_pins':a.code_pins,'prestate':a.prestate,
            'stages':[vars(s) for s in a.stages]}


def execute_d(authority, effects):
    """Trusted Parent composition interface; ordinary guards live in each exact effect.

    No default callbacks, restored old window or implicit authority construction.
    The live owner supplies the actual ordinary namespace/record/worktime+actor+
    canonical/independent restore+ALL-active hybrid functions after independent review.
    """
    if type(authority) is not HostDExecutionAuthority or set(effects) != set(STAGES):
        raise ValueError('trusted grant and all four independently reviewed ordinary stages required')
    return [authority.perform(stage,effects[stage]) for stage in STAGES]
