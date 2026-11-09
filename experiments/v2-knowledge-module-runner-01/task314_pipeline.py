"""Bound Task314 D: real mechanical09.process, not four substitute transactions.

Only a trusted externally authenticated startup may create PipelineAuthority. Historical
SOURCE decisions and cached naming/DDD observations are DATA, never effect permission.
"""
import copy
from contextlib import contextmanager, closing
from dataclasses import dataclass, replace, field
import hashlib
import hmac
import io
import json
from pathlib import Path
import sqlite3
import time
from unittest.mock import patch

import task314_evidence as ev
import task314_execution as ex
import durable_role_review as durable
import task314_ready_recovery as ready_recovery
import task316_input_recheck as input_recheck
import task317_rollback_recovery as rollback_recovery
import task318_complete_recovery as complete_recovery
import source_role_contract as rc
import normal_source_review as nr
import domain_source_review as dr
from writer_worker import digest

PHASES = ('namespace', 'record', 'worktime', 'complete', 'route', 'actor', 'canonical')
CAPS = {'sdk':0, 'jev_http':200, 'logical':600, 'embedding_post':8, 'embedding_inputs':128}


class Boundary(BaseException):
    """Precise no-egress/no-effect probe stop; ordinary exception handlers cannot hide it."""
    def __init__(self, kind, value):self.kind,self.value=kind,value


@dataclass(frozen=True)
class BoundApproval:
    root: str
    packet_sha: str
    reviewer: str
    evidence_hashes: dict
    code_pins: dict
    prestate: str
    expires: int
    cash_limit: str

    recovery: dict | None = None
    input_recheck: dict | None = None
    caps: dict = field(default_factory=lambda:copy.deepcopy(CAPS))
    rollback_recovery: dict | None = None
    complete_recovery: dict | None = None

def external_approval(root, packet, grant, key_file):
    """Verify Parent-supplied HMAC grant. NO signer/key generation in this controller.

    Same-UID trusted HOST boundary, not protection from hostile Python/OS code. Parent
    keeps this key outside the untrusted controller and supplies it only after review.
    """
    value=rc.strict_json(Path(grant).read_text());body=value['body']
    key=durable.safe_path(Path(key_file),True).read_bytes()
    if len(key)<32 or not hmac.compare_digest(hmac.new(key,durable.canonical(body).encode(),hashlib.sha256).hexdigest(),value['mac']):
        raise ValueError('independent HOST signature invalid')
    required={'operation','root','packet_sha','reviewer','evidence_hashes','prestate','expires','cash_limit','write_seconds','physical_seconds','caps','read_http_reserve'}
    if (set(body)!=required or body['operation']!=ev.OPERATION or body['root']!=str(root) or
        body['packet_sha']!=ev.file_sha(packet) or body['caps'] not in (CAPS,input_recheck.CAPS) or body['read_http_reserve']<130 or
        body['write_seconds']!=900 or body['physical_seconds']!=3600 or
        type(body['expires']) is not int or not time.time()<body['expires']<=time.time()+900 or not body['reviewer'].strip()):
        raise ValueError('exact independently reviewed Task314 grant required')
    packet=Path(packet);p=rc.strict_json(packet.read_text())
    if set(p['manifests'])!={'source-manifest.json','semantic-manifest.json','execution-manifest.json'}:raise ValueError('all frozen manifests required')
    for name,sha in p['manifests'].items():
        if ev.file_sha(packet.parent/name)!=sha:raise ValueError('review packet manifest drift')
    pins=rc.strict_json((packet.parent/'source-manifest.json').read_text())['pins']
    for name in ('task314_evidence.py','task314_execution.py','task314_pipeline.py','task314_pg_guard.py','source_role_contract.py'):
        if 'experiments/v2-knowledge-module-runner-01/'+name not in pins:raise ValueError('missing bound source pin')
    semantic=rc.strict_json((packet.parent/'semantic-manifest.json').read_text())
    for name,sha in semantic['files'].items():
        if Path(name).name!=name or ev.file_sha(packet.parent/name)!=sha:raise ValueError('semantic carrier drift')
    ready=rc.strict_json((packet.parent/'ready.json').read_text())
    proofs=rc.strict_json((packet.parent/'static-evidence-proofs.json').read_text())
    if body['prestate']!=ready['prestate'] or body['evidence_hashes']!={r:v['evidence_hash'] for r,v in proofs.items()}:raise ValueError('grant differs from independently frozen current-state/evidence plan')
    recovery = rc.strict_json((packet.parent/'ready-recovery.json').read_text()) if 'ready-recovery.json' in semantic['files'] else None
    if recovery is not None and 'experiments/v2-knowledge-module-runner-01/task314_ready_recovery.py' not in pins:
        raise ValueError('ready recovery verifier source pin required')
    from decimal import Decimal
    cash=Decimal(body['cash_limit'])
    if not cash.is_finite() or cash<0:raise ValueError('explicit finite independent liability ceiling required')
    recheck = rc.strict_json((packet.parent/'input-recheck.json').read_text()) if 'input-recheck.json' in semantic['files'] else None
    completed = rc.strict_json((packet.parent/'committed-worktime.json').read_text()) if 'committed-worktime.json' in semantic['files'] else None
    limits = input_recheck.CAPS if recheck is not None or completed is not None else CAPS
    if body['caps']!=limits or ((recheck is not None or completed is not None) and (recovery is not None or cash>1)):
        raise ValueError('exact mode-specific cumulative limits required')
    if recheck is not None and 'experiments/v2-knowledge-module-runner-01/task316_input_recheck.py' not in pins:
        raise ValueError('same-entry recheck verifier source pin required')
    rolled = rc.strict_json((packet.parent/'rollback-recovery.json').read_text()) if 'rollback-recovery.json' in semantic['files'] else None
    if rolled is not None:
        if recheck is None or recovery is not None or digest(recheck)!=rolled.get('original_input_recheck_sha'):
            raise ValueError('exact original input recheck DATA required for rollback')
        if 'experiments/v2-knowledge-module-runner-01/task317_rollback_recovery.py' not in pins:
            raise ValueError('known rollback verifier source pin required')
    if completed is not None:
        if recheck is not None or rolled is not None or recovery is not None or 'experiments/v2-knowledge-module-runner-01/task318_complete_recovery.py' not in pins:
            raise ValueError('exclusive committed-worktime mode and verifier source pin required')
    return BoundApproval(str(root),ev.file_sha(packet),body['reviewer'],body['evidence_hashes'],pins,body['prestate'],body['expires'],body['cash_limit'],recovery,input_recheck=recheck,caps=copy.deepcopy(limits),rollback_recovery=rolled,complete_recovery=completed)


class PipelineAuthority(ex.HostDExecutionAuthority):
    """One monolithic logical operation, genuine nested function phase boundaries.

    PG commits and SQLite journal are NOT atomic. Each edge records actual before/after
    snapshots and a real effect receipt. Crash stays pending; no auto-resume or replay.
    The immutable initial MODEL evidence is checked once at ready; subsequent current
    permission follows actual validated own PG write sets, never an old catalog hash.
    """
    def __init__(self, approval, verifier, evidence, policies, requests, directory, snapshot, validate_delta):
        if type(approval) is not BoundApproval or type(verifier) is not ev.DStaticVerifier:raise ValueError('trusted typed startup required')
        self.approval=copy.deepcopy(approval);self.evidence=evidence.copy()
        self.current_state=snapshot;self.validate_delta=validate_delta
        self.started=time.time();self.physical_end=self.started+3600
        self.write_end=min(self.started+900,approval.expires)
        self.before=copy.deepcopy(snapshot());self.active=None;self.next=3 if approval.complete_recovery is not None else 2 if approval.input_recheck is not None else 0
        self.directory=Path(directory)
        if self.directory!=Path(approval.root)/ex.EXECUTION_DIRECTORY:raise ValueError('stable private journal only')
        self._dependencies()
        for role in ev.ROLES:
            if verifier.verify(evidence[role],policies[role],requests[role])['evidence_hash']!=approval.evidence_hashes[role]:raise ValueError('evidence approval mismatch')
        if digest(self.before)!=approval.prestate:raise ValueError('actual ready PG prestate drift')
        # initialize only from this externally authenticated trusted startup, never preflight.
        if not self.directory.exists():ex.initialize_execution(Path(approval.root),self.directory)
        self.store=durable.DurableReviewStore(Path(approval.root),self.directory,verifier.policy.host,'Task314-Parent-HOST',snapshot,ev.OPERATION)
        self.spec={'operation':ev.OPERATION,'packet':approval.packet_sha,'started':self.started,'write_end':self.write_end,'physical_end':self.physical_end,'prestate':approval.prestate}
        if approval.complete_recovery is not None:self.spec['generation']=complete_recovery.GENERATION
        elif approval.rollback_recovery is not None:self.spec['generation']=rollback_recovery.GENERATION
        elif approval.input_recheck is not None:self.spec['generation']=input_recheck.GENERATION
        with self.store.connect() as db:
            db.execute('create table if not exists pipeline (operation text primary key,spec text,mac text,status text,phase integer,state text,receipt text)')
            db.execute('begin immediate')
            # Same primary key across both APIs; only an explicitly approved, frozen
            # zero-send/zero-effect proof can rebind READY0 once, with signed archive.
            if self.approval.complete_recovery is not None:
                if any(v is not None for v in (self.approval.input_recheck,self.approval.recovery,self.approval.rollback_recovery)):raise ValueError('exclusive complete mode required')
                complete_recovery.rebind_complete(self.store,approval.root,self.before,self.approval.complete_recovery,self.spec,db)
            elif self.approval.rollback_recovery is not None:
                if self.approval.input_recheck is None or self.approval.recovery is not None:raise ValueError('closed rollback mode required')
                rollback_recovery.rebind_rollback(self.store,approval.root,self.before,self.approval.rollback_recovery,self.spec,db)
            elif self.approval.input_recheck is not None:
                if self.approval.recovery is not None:raise ValueError('recheck and READY0 recovery are exclusive')
                input_recheck.rebind_input_recheck(self.store,approval.root,self.before,self.approval.input_recheck,self.spec,db)
            elif self.approval.recovery is None:
                db.execute('insert into execution values(?,?,?,?,?,?,?)',(ev.OPERATION,durable.canonical(self.spec),self.store._mac(self.spec),0,'bound-pipeline',approval.prestate,None))
                db.execute('insert into pipeline values(?,?,?,?,?,?,?)',(ev.OPERATION,durable.canonical(self.spec),self.store._mac(self.spec),'ready',0,approval.prestate,None))
            else:
                ready_recovery.rebind_ready(self.store,approval.root,approval.prestate,self.approval.recovery,self.spec,db)
            db.commit()
        self.check()

    def committed_worktime(self):
        """Authenticated already-committed result DATA, never another worktime effect."""
        if self.approval.complete_recovery is None or self.next!=3 or self.active is not None:
            raise ValueError('committed worktime is available only before exact complete')
        self.check()
        return copy.deepcopy(self.approval.complete_recovery['worktime_edge']['body']['effect'])

    def _dependencies(self):
        a=self.approval
        if any(ev.file_sha(Path(a.root)/p)!=h for p,h in a.code_pins.items()):raise ValueError('frozen current CODE drift')
        if set(self.evidence)!=set(ev.ROLES) or any(e.fingerprint!=a.evidence_hashes[r] for r,e in self.evidence.items()):raise ValueError('evidence drift')

    def _row(self, db):
        row=db.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?',(ev.OPERATION,)).fetchone()
        if not row or row[0]!=durable.canonical(self.spec) or not hmac.compare_digest(row[1],self.store._mac(self.spec)):raise ValueError('current pipeline journal invalid')
        return row

    def check(self, *, receipt=False, readonly=False):
        self._dependencies()
        if time.time()>=self.physical_end or (not readonly and time.time()>=self.write_end):raise ValueError('new Task314 current window expired')
        with self.store.connect() as db:row=self._row(db)
        actual=self.current_state()
        if row[2] not in ('ready','pending'):raise ValueError('PG drift/UNKNOWN/replay; no permission')
        if row[2]=='pending':
            if self.active is None:raise ValueError('crashed pending operation HOLD')
            if digest(self.before)!=row[4]:raise ValueError('pending baseline drift')
            self.validate_delta(self.active,self.before,actual)
        elif digest(actual)!=row[4]:raise ValueError('external PG drift; no permission')
        return True

    def effect(self, phase, callback, describe):
        self.check()
        if self.active is not None or self.next>=len(PHASES) or phase!=PHASES[self.next]:raise ValueError('phase replay/order rejected')
        before=copy.deepcopy(self.current_state())
        with self.store.connect() as db:
            db.execute('begin immediate');row=self._row(db)
            if row[2]!='ready' or row[3]!=self.next or row[4]!=digest(before):raise ValueError('concurrent phase CAS lost')
            db.execute("update pipeline set status='pending' where operation=?",(ev.OPERATION,));db.commit()
        self.active=phase
        try:
            result=callback()
            after=self.current_state();self.validate_delta(phase,before,after)
            receipt={'operation':ev.OPERATION,'phase':phase,'before':digest(before),'after':digest(after),'effect':describe(result)}
            # Persist a recoverable, MACed exact edge before advancing the local CAS.
            edge={'body':receipt,'mac':self.store._mac(receipt)}
            path=self.directory/((self.spec['generation']+'-' if 'generation' in self.spec else '')+phase+'-edge.json')
            import os
            with path.open('x') as f:
                os.chmod(path,0o600);json.dump(edge,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
            self.reconcile(phase,edge)
            self.before=after
            return result
        finally:self.active=None

    def reconcile(self, phase, edge):
        """PG readback of exact actual edge only. Never invokes callback or grants a retry."""
        self._dependencies()
        body=edge['body']
        if not hmac.compare_digest(edge['mac'],self.store._mac(body)) or body['operation']!=ev.OPERATION or body['phase']!=phase or body['after']!=digest(self.current_state()):raise ValueError('unproved PG receipt reconciliation')
        with self.store.connect() as db:
            db.execute('begin immediate');row=self._row(db)
            if row[2]!='pending' or PHASES[row[3]]!=phase or row[4]!=body['before']:raise ValueError('no matching pending edge')
            db.execute("update pipeline set status=?,phase=phase+1,state=?,receipt=? where operation=?",('complete' if row[3]+1==len(PHASES) else 'ready',body['after'],durable.canonical(edge),ev.OPERATION));db.commit()
        self.before=copy.deepcopy(self.current_state());self.next=row[3]+1

    def final_read_check(self):
        self._dependencies()
        if time.time()>=self.physical_end:raise ValueError('physical window expired')
        with self.store.connect() as db:row=self._row(db)
        if row[2]!='complete' or digest(self.current_state())!=row[4]:raise ValueError('canonical pipeline incomplete/drift')


class ObservationBank:
    """Original native/ledger-backed DATA, exact serialized request/model/role only."""
    def __init__(self, root, original, worker, ledger_digest):
        self.root,self.original,self.worker,self.ledger_digest=Path(root),Path(original),worker,ledger_digest
        self.rows=[rc.strict_json(s) for s in (self.original/'trial-paid.jsonl').read_text().splitlines()]
        self.used=[]

    def result(self, identity):
        matches=[r for r in self.rows if r.get('state')=='done' and all(r.get('request',{}).get(k)==v for k,v in identity.items())]
        if len(matches)!=1:raise Boundary('fresh-paid-request-required',identity)
        row=matches[0];path=Path(row['result']);path=path if path.is_absolute() else self.original/path
        result=rc.strict_json(path.read_text())
        if self.ledger_digest(result)!=row['sha']:raise ValueError('native observation receipt SHA mismatch')
        self.used.append({'result':str(path.relative_to(self.root)),'sha':ev.file_sha(path),'request':row['request'],'DATA_only':True})
        return result

    def jev(self, body):
        raw=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        value=self.result({'kind':'jev','model':body['model'],'role':'active-ingestion','body_sha':hashlib.sha256(raw).hexdigest()})
        from jev_protocol import validate
        import operator_control as op
        return validate(value,body,op.JEV_RESPONSE_OBSERVATION)

    def name(self, role, packet):
        if role!='subject-name':raise ValueError('no new name/owner/DOMAIN/NORMAL/writer SDK')
        original=rc.strict_json((self.original/'sdk-input-07.json').read_text())
        rebuilt=self.worker.build_request(role,packet,144000)
        if rebuilt!=original['public_request']:raise ValueError('cached name actual question/model/state/body mismatch')
        wire=rc.strict_json((self.original/'sdk-final-07.json').read_text())
        if (wire['model']!='gpt-6-luna' or wire['input'][0]['content']!=rebuilt['context']['systemPrompt'] or
            wire['input'][1]['content'][0]['text'].encode()!=rebuilt['context']['messages'][0]['content'].encode()):raise ValueError('cached name actual SDK wire mismatch')
        value=self.result({'kind':'sdk','provider':'openai','model':'gpt-6-luna','role':role,'inputBinding':rebuilt['inputBinding'],'sourceBinding':rebuilt['sourceBinding'],
                           'body_sha':hashlib.sha256(json.dumps(wire,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()})
        # SDK native result is a reduced saved object (no invented provenance field).
        # Its immutable settled ledger binds exact provider/model/role/input/source,
        # and rebuilt public request binds system/user/selection/body. Freeze both.
        if value.get('ok') is not True or value.get('accepted') is not True:raise ValueError('native name result rejected')
        return self.worker.parse_output(value['text'],role)


def fresh_source_choice(choose, held):
    """A new genuine SOURCE negative/unclear must HOLD, not be overridden by old DATA."""
    def checked(kind,state,options):
        value=choose(kind,state,options)
        if kind=='fidelity' and max(value,key=value.get)!='supported':
            raise held('fresh SOURCE completeness failure HOLD; no retry/alternate claim',{'probabilities':value})
        return value
    return checked


def native_once(send, stop):
    """Prevent legacy question helpers from retrying ordinary protocol/HTTP failures."""
    try:return send()
    except BaseException as exc:raise stop('native actual failure/UNKNOWN HOLD once: '+type(exc).__name__) from exc


@contextmanager
def bind_pipeline(g, dsn, case, broker, policies, authority, output, *, probe=False, expected_placements=None, resume_row=None):
    """Smallest composition binding: call the actual process unchanged; wrap actual
    function effects, not a parallel fact store or four pretend PG transactions.
    """
    x,m=g.x,g.m;unit=case['unit'];source=g.source_for(case['record']);events=[]
    def wrap(phase, function):
        def call(*args,**kw):
            events.append({'phase':phase,'function':function.__module__+'.'+function.__name__})
            if probe:raise Boundary('first-business-effect',events[-1])
            def effect():
                if resume_row is not None and phase=='worktime':
                    input_recheck.reopen_entry(dsn,x.pg,authority.approval.input_recheck)
                return function(*args,**kw)
            return authority.effect(phase,effect,lambda r:x.artifact_value(r))
        return call
    worktime=wrap('worktime',x.wd.run_worktime)
    if getattr(getattr(authority,'approval',None),'complete_recovery',None) is not None:
        def worktime(*args,**kw):
            # Original finish_registered retains its admission/result checks. Only this
            # typed mode reads a real committed receipt instead of replaying worktime.
            if len(args)!=3 or args[:2]!=(dsn,1) or kw!={'entry_ids':[input_recheck.ENTRY],'semantic_grounding':True}:
                raise ValueError('exact same-entry committed worktime read required')
            result=authority.committed_worktime()
            events.append({'guard':'MAC-committed-worktime-DATA','new_model_calls':0,'effect_replayed':False})
            return result
    ports=replace(x.ports_for(broker),domain_review_policy=policies[dr.ROLE],normal_fidelity_policy=policies[nr.ROLE],domain_catalog=lambda:m.catalog(dsn))
    def frozen_writer(role, packet):
        if role!='write' or packet['unit']!=unit:raise x.pw.PlacementHeld('two writers spent; SOURCE/Q1Q2 HOLD; no rewrite/alternate claim',{})
        answer=copy.deepcopy(case['draft_DATA']);answer.pop('_source_modality',None);answer.pop('kind',None)
        if answer['fact']!=ev.CANDIDATE:raise ValueError('D exact body drift')
        events.append({'guard':'writer2-DATA-exact'});return answer
    ports=replace(ports,writer=frozen_writer,choose=fresh_source_choice(ports.choose,x.pw.PlacementHeld))
    def placement(kind,actual,area,cat,p,k,document=None):
        if actual!=unit or document!=source:raise ValueError('exact current source/unit required')
        events.append({'guard':'ordinary-'+kind+'-lookup','catalog':digest(cat)})
        trace=(g.BASE_PLACE(kind,actual,area,cat,p,k,document=document) if kind=='subject' else
               x.pw.resolve_ambiguous_domain(actual,document,cat,p,{}))
        chosen={k:copy.deepcopy(v) for k,v in trace['chosen'].items() if k!='vector'}
        if not probe and (expected_placements is None or chosen!=expected_placements[kind]):raise ValueError('ordinary actual placement differs from frozen plan')
        events.append({'placement':kind,'chosen':chosen,'new':trace['new']})
        return trace
    import resume10
    from contextlib import nullcontext
    from task314_pg_guard import guarded_connect, guarded_driver_connect
    raw_driver=x.pg.driver
    native_connect=raw_driver.connect
    from contextlib import closing
    @contextmanager
    def raw_connect(target):
        # Preserve store_pg.connect's close+commit/rollback semantics on psycopg2/3.
        with closing(native_connect(target)) as conn:
            with conn:yield conn
    transaction_snapshot=lambda conn:authority.transaction_snapshot(conn)
    class OwnedDriver:
        def __getattr__(self,name):return getattr(raw_driver,name)
        def connect(self,target):
            # digest_driver's only direct driver route is a session advisory lock.
            return guarded_driver_connect(native_connect,target,authority,transaction_snapshot,owned_dsn=dsn,lock_only=True)
    from contextlib import ExitStack
    pg_guard=ExitStack()
    if not probe:
        pg_guard.enter_context(patch.object(x.pg,'connect',lambda target:guarded_connect(raw_connect,target,authority,transaction_snapshot,owned_dsn=dsn)))
        pg_guard.enter_context(patch.object(x.pg,'driver',OwnedDriver()))
    with x.unit_first_metadata(),pg_guard,patch.object(m,'OUT',Path(output)),patch.object(x,'OUT',Path(output)),patch.object(x,'actor_for',resume10.actor_for),patch.object(x.pw,'place_identity',placement),patch.object(x.pw,'fact_kind',g.BASE_KIND),patch.object(x.absorb,'install',wrap('namespace',x.absorb.install)),patch.object(x.absorb,'record_unit',wrap('record',x.absorb.record_unit)),patch.object(x.wd,'run_worktime',worktime),patch.object(x.pg,'complete',wrap('complete',x.pg.complete)),patch.object(x.dr,'route_pending',wrap('route',x.dr.route_pending)),patch.object(x.dd,'run_digestion',wrap('actor',x.dd.run_digestion)),patch.object(x,'finish_absorbed',wrap('canonical',x.finish_absorbed)):
        def invoke():
            if resume_row is None:
                return m.process(g.selected(case['record'])['record'],unit,broker,ports,dsn,g.d.subjects_for(dsn))
            proof=getattr(authority.approval,'complete_recovery',None) or authority.approval.input_recheck
            if proof is None or resume_row['unit']!=unit or resume_row['registration']['entry_id']!=proof['entry_id']:
                raise ValueError('trusted exact same-entry continuation required')
            row=copy.deepcopy(resume_row);row.update(stage='registered',outcome='pending',technical_defect=False)
            def checkpoint():
                folder=Path(output)/'units'/unit['unit_id'];folder.mkdir(parents=True,exist_ok=True)
                x.b.put(folder/(row['stage']+'-%03d.json'%len(list(folder.glob('*.json')))),x.artifact_value(row))
            checkpoint()
            return x.finish_registered(row,broker,dsn,checkpoint)
        yield invoke,events
