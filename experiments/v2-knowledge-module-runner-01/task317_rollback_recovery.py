"""Once-only exact known actor-CHECK rollback; never generic pending/UNKNOWN recovery."""
import copy
from contextlib import nullcontext
import hmac
from pathlib import Path

import durable_role_review as durable
import source_role_contract as rc
import task314_evidence as ev
import task314_execution as ex
import task316_input_recheck as input_recheck
from writer_worker import digest

E=input_recheck.E
OLD=E/'task316/live01'
PRIOR=E/'task316/bound03'
AUDIT=E/'task316/failure-audit01'
GENERATION='known-actor-rollback-1'


def require(value,reason):
    if not value:raise ValueError('known actor rollback: '+reason)


def load(path):return rc.strict_json(Path(path).read_text())


def inspect_rollback(store,root,current,*,db=None):
    root=Path(root);state=digest(current)
    require(store.directory==root/ex.EXECUTION_DIRECTORY,'stable operation directory required')
    with (nullcontext(db) if db is not None else store.connect()) as conn:
        row=conn.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?',(ev.OPERATION,)).fetchone()
        require(row is not None,'pipeline absent');old=rc.strict_json(row[0])
        require(hmac.compare_digest(row[1],store._mac(old)),'old pending MAC invalid')
        require(row[2:]==('pending',2,state,None) and old.get('generation')==input_recheck.GENERATION,'only exact pending input-recheck phase2')
        require(old.get('operation')==ev.OPERATION and old.get('packet')==ev.file_sha(root/PRIOR/'packet.json') and old.get('prestate')==state,'old scope/packet/state differs')
        times=[old.get(k) for k in ('started','write_end','physical_end')]
        require(all(type(v) in (float,int) for v in times) and times[0]<times[1]<=times[0]+900 and times[1]<=times[2]<=times[0]+3600,'old lease malformed')
        generic=conn.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
        require(generic and generic[1]==row[0] and hmac.compare_digest(generic[2],store._mac(old)) and generic[3:]==(0,'bound-pipeline',state,None),'generic current scope differs')
        exists=conn.execute("select name from sqlite_master where type='table' and name='pipeline_rollback_recovery'").fetchone()
        require(not exists or conn.execute('select 1 from pipeline_rollback_recovery where operation=?',(ev.OPERATION,)).fetchone() is None,'one rollback recovery consumed')
        original=conn.execute('select archive,mac from pipeline_input_recheck where operation=?',(ev.OPERATION,)).fetchone()
        require(original is not None,'consumed input-recheck archive absent')
        archive=rc.strict_json(original[0]);proof=load(root/PRIOR/'input-recheck.json')
        require(hmac.compare_digest(original[1],store._mac(archive)) and archive['new_spec']==old and archive['proof']==proof,'old input-recheck archive/proof invalid')
        require(not (store.directory/(input_recheck.GENERATION+'-worktime-edge.json')).exists(),'worktime edge exists; cannot retry a committed result')
        require(current==load(root/PRIOR/'pg-before.json'),'not exact pre-attempt table rows')
        entries=[v for v in current['knowledge.ledger_entry'] if str(v.get('entry_id'))==input_recheck.ENTRY]
        require(len(entries)==1,'owned entry missing')
        entry=entries[0]
        require(entry['state']=='rejected_input' and str(entry['work_unit_id'])==input_recheck.UNIT and digest(entry['judgement_body'])==proof['body_sha'],'same-entry state/body differs')
        paid=(root/OLD/'trial-paid.jsonl').read_bytes();prior=(root/input_recheck.HISTORY/'trial-paid.jsonl').read_bytes()
        require(paid==prior and len(paid.splitlines())==4443,'new paid dispatch/history drift')
        acct=load(root/OLD/'accounting.json')
        require(acct['new_attempts_SDK_HTTP_logical_embedding']==input_recheck.USED and acct['actual_frontier']==4443 and acct['new_UNKNOWN']==0 and acct['new_canonical_ids']==[],'attempt/UNKNOWN/canonical changed')
        require(load(root/OLD/'native-terminal-count.json')=={'count':0,'all_cleanup_confirmed_no_live_proc':True},'native request was dispatched/not terminal')
        require(load(root/OLD/'lh-g16-task314-recheck-cleanup.json')['container_absent'] is True,'old owned PG is live')
        audit=load(root/AUDIT/'audit.json')
        expected=('ledger_exact4443','all_table_rows_exact_pre_attempt','entry_still_rejected_input','pending_MAC_valid','recheck_once_consumed','phase_edge_absent','old_failure_archive_preserved','fixed_runner_transition_real_SQL_accepted','fixed_transition_forced_rollback_table_rows_exact')
        require(all(audit.get(k) is True for k in expected) and audit.get('new_paid_calls')==0 and audit.get('new_UNKNOWN')==0 and audit.get('new_canonical')==0,'actual independent failure/SQL audit not PASS')
        trace=(root/AUDIT/'controller-trace.txt').read_text()
        require('psycopg2.errors.CheckViolation:' in trace and 'ledger_entry_event_actor_check' in trace and 'Task316-existing-unit-first-context-recheck' in trace,'not the exact known actor CHECK failure')
        files=[OLD/n for n in ('trial-paid.jsonl','accounting.json','committed-final.dump','native-terminal-count.json','lh-g16-task314-recheck-cleanup.json','ready.json','worktime-DATA-reuse.json')]
        files += [AUDIT/n for n in ('audit.json','controller-trace.txt','lh-g16-task314-restore-cleanup.json')]
        files += [PRIOR/n for n in ('packet.json','input-recheck.json','pg-before.json','ready.json')]
        require(load(root/AUDIT/'lh-g16-task314-restore-cleanup.json')['container_absent'] is True,'audit PG not closed')
        require(load(root/OLD/'worktime-DATA-reuse.json')['used']==[],'worktime inference was evaluated; not this boundary')
        return {'kind':'Task317-known-actor-CHECK-zero-row-rollback/1','operation':ev.OPERATION,
                'entry_id':input_recheck.ENTRY,'unit_id':input_recheck.UNIT,'prestate':state,
                'old_spec_sha':digest(old),'old_lease':{k:old[k] for k in ('started','write_end','physical_end')},
                'original_input_recheck_sha':digest(proof),'used':copy.deepcopy(input_recheck.USED),'paid_frontier':4443,
                'files':{str(p):ev.file_sha(root/p) for p in files},'latest_failure_dump':str(OLD/'committed-final.dump'),
                'table_rows_not_sequence_identity':True}


def rebind_rollback(store,root,current,expected,new_spec,db):
    require(db.in_transaction,'explicit immediate transaction required')
    actual=inspect_rollback(store,root,current,db=db)
    require(actual==expected,'independently frozen exact rollback proof differs')
    require(new_spec.get('operation')==ev.OPERATION and new_spec.get('prestate')==actual['prestate'] and new_spec.get('generation')==GENERATION,'new current scope differs')
    pipeline=db.execute('select * from pipeline where operation=?',(ev.OPERATION,)).fetchone()
    generic=db.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
    archive={'operation':ev.OPERATION,'old_pipeline':list(pipeline),'old_execution':list(generic),'proof':actual,'new_spec':copy.deepcopy(new_spec)}
    db.execute('create table if not exists pipeline_rollback_recovery (operation text primary key,archive text not null,mac text not null)')
    db.execute('insert into pipeline_rollback_recovery values(?,?,?)',(ev.OPERATION,durable.canonical(archive),store._mac(archive)))
    text=durable.canonical(new_spec);mac=store._mac(new_spec)
    a=db.execute("update pipeline set spec=?,mac=?,status='ready' where operation=? and spec=? and status='pending' and phase=2 and state=? and receipt is null",(text,mac,ev.OPERATION,pipeline[1],actual['prestate']))
    b=db.execute("update execution set spec=?,mac=? where operation=? and spec=? and stage=0 and status='bound-pipeline' and state=? and receipt is null",(text,mac,ev.OPERATION,generic[1],actual['prestate']))
    require(a.rowcount==b.rowcount==1,'lost same-operation CAS')



def actual_reopen_rollback(dsn,pg,native_connect,snapshot,proof):
    """Owned disposable PG only: real SQL/constraint validation, no committed row."""
    from contextlib import contextmanager,closing
    from types import SimpleNamespace
    before=snapshot(dsn)
    with closing(native_connect(dsn)) as conn:
        @contextmanager
        def forced(target):
            require(target==dsn,'foreign rollback probe target')
            try:yield conn
            finally:conn.rollback()
        proxy=SimpleNamespace(connect=forced,_rows=pg._rows,_transition=pg._transition)
        input_recheck.reopen_entry(dsn,proxy,proof)
    require(snapshot(dsn)==before,'real SQL probe changed table rows')
    return {'actual_runner_SQL_accepted':True,'forced_rollback':True,'all_table_rows_unchanged':True,'sequence_identity_not_claimed':True,'not_permission':True}
