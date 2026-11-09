"""Exact once-only complete false-veto recovery; committed worktime is never replayed."""
import copy
from contextlib import nullcontext
import hmac
from pathlib import Path

import durable_role_review as durable
import source_role_contract as rc
import task314_evidence as ev
import task314_execution as ex
import task316_input_recheck as original
import task317_rollback_recovery as previous
from writer_worker import digest

E=original.E
OLD=E/'task317/live01'
PRIOR=E/'task317/bound01'
AUDIT=E/'task317/failure-audit02'
GENERATION='committed-worktime-complete-1'
RECEIPT='47447123-85ec-4f51-a5c4-06bf837789c0'


def require(value,reason):
    if not value:raise ValueError('committed worktime recovery: '+reason)


def load(path):return rc.strict_json(Path(path).read_text())


def inspect_complete(store,root,current,*,db=None):
    root=Path(root);state=digest(current)
    require(store.directory==root/ex.EXECUTION_DIRECTORY,'stable operation directory required')
    with (nullcontext(db) if db is not None else store.connect()) as conn:
        row=conn.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?',(ev.OPERATION,)).fetchone()
        require(row is not None,'pipeline missing');old=rc.strict_json(row[0])
        require(hmac.compare_digest(row[1],store._mac(old)),'pending MAC invalid')
        require(row[2:5]==('pending',3,state) and row[5] is not None,'only exact committed-worktime pending3')
        require(old.get('operation')==ev.OPERATION and old.get('generation')==previous.GENERATION and old.get('packet')==ev.file_sha(root/PRIOR/'packet.json'),'old scope differs')
        times=[old.get(k) for k in ('started','write_end','physical_end')]
        require(all(type(v) in (float,int) for v in times) and times[0]<times[1]<=times[0]+900 and times[1]<=times[2]<=times[0]+3600,'old lease malformed')
        generic=conn.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
        require(generic and generic[1]==row[0] and hmac.compare_digest(generic[2],store._mac(old)) and generic[3:]==(0,'bound-pipeline',old['prestate'],None),'generic scope differs')
        exists=conn.execute("select name from sqlite_master where type='table' and name='pipeline_complete_recovery'").fetchone()
        require(not exists or conn.execute('select 1 from pipeline_complete_recovery where operation=?',(ev.OPERATION,)).fetchone() is None,'complete recovery consumed')
        saved=conn.execute('select archive,mac from pipeline_rollback_recovery where operation=?',(ev.OPERATION,)).fetchone()
        require(saved is not None,'previous rollback archive missing')
        archive=rc.strict_json(saved[0]);proof=load(root/PRIOR/'input-recheck.json')
        require(hmac.compare_digest(saved[1],store._mac(archive)) and archive['new_spec']==old and archive['proof']['original_input_recheck_sha']==digest(proof),'previous archive/proof differs')
        path=Path(ex.EXECUTION_DIRECTORY)/(previous.GENERATION+'-worktime-edge.json')
        edge=load(root/path);body=edge['body'];work=body['effect']
        require(hmac.compare_digest(edge['mac'],store._mac(body)) and rc.strict_json(row[5])==edge,'committed worktime MAC/receipt differs')
        require(body['operation']==ev.OPERATION and body['phase']=='worktime' and body['before']==old['prestate'] and body['after']==state,'worktime chain/current state differs')
        require(work.get('failures')==[] and len(work.get('results',[]))==1,'worktime failure')
        result=work['results'][0]
        require(result.get('entry_id')==original.ENTRY and result.get('state')=='provisional' and result.get('facts')==[{'fact_index':0,'receipt_id':RECEIPT,'combined':'record'}],'not exact admitted worktime')
        require(not (store.directory/(previous.GENERATION+'-complete-edge.json')).exists(),'complete edge already exists')
        entries=[v for v in current['knowledge.ledger_entry'] if str(v.get('entry_id'))==original.ENTRY]
        require(len(entries)==1,'entry missing');entry=entries[0]
        require(entry['state']=='provisional' and str(entry['work_unit_id'])==original.UNIT and digest(entry['judgement_body'])==proof['body_sha'],'entry/body differs')
        units=[v for v in current['knowledge.work_unit'] if str(v.get('work_unit_id'))==original.UNIT]
        require(len(units)==1 and units[0]['status']=='active','completion already applied')
        require(any(str(v.get('receipt_id'))==RECEIPT and str(v.get('entry_id'))==original.ENTRY for v in current['knowledge.check_receipt']),'committed check receipt absent')
        require(not any(str(v.get('entry_id'))==original.ENTRY for v in current['knowledge.absorption']),'absorption already exists')
        base=load(root/original.PRIOR/'pg-before.json')
        require(all(all(v in current[t] for v in values) for t,values in base.items()),'protected initial rows changed')
        require(current['knowledge.fragment']==base['knowledge.fragment'] and current['knowledge.fragment_history']==base['knowledge.fragment_history'],'canonical/history changed')
        paid=(root/OLD/'trial-paid.jsonl').read_bytes()
        require(paid==(root/original.HISTORY/'trial-paid.jsonl').read_bytes() and len(paid.splitlines())==4443,'new paid/history drift')
        acct=load(root/OLD/'accounting.json')
        require(acct['new_attempts_SDK_HTTP_logical_embedding']==original.USED and acct['actual_frontier']==4443 and acct['new_UNKNOWN']==0 and acct['new_canonical_ids']==[],'new attempt/UNKNOWN/canonical')
        require(load(root/OLD/'native-terminal-count.json')=={'count':0,'all_cleanup_confirmed_no_live_proc':True},'native owner not terminal')
        require(load(root/OLD/'lh-g16-task314-recheck-cleanup.json')['container_absent'] is True and load(root/AUDIT/'lh-g16-task314-restore-cleanup.json')['container_absent'] is True,'owned PG remains')
        audit=load(root/AUDIT/'actual-failure.json')
        require(all(audit.get(k) is True for k in ('ledger4443_exact','original21_and_history_exact','last_worktime_MAC_valid','workunit_still_active','complete_transaction_rolled_back','no_actual_D_retry')) and audit.get('committed_snapshot')==state and audit.get('worktime_receipt')==RECEIPT and audit.get('new_paid_calls')==0 and audit.get('canonical_new')==0,'actual failure audit differs')
        trace=(root/AUDIT/'controller-trace.txt').read_text()
        require(trace.rstrip().endswith('ValueError: unplanned PG effect table knowledge.ledger_entry in complete') and 'task317_control.py' in trace and 'guarded_connect' in trace,'not exact complete false-veto')
        files=[OLD/n for n in ('trial-paid.jsonl','accounting.json','committed-final.dump','native-terminal-count.json','lh-g16-task314-recheck-cleanup.json','ready.json')]
        files += [AUDIT/n for n in ('actual-failure.json','controller-trace.txt','lh-g16-task314-restore-cleanup.json')]
        files += [PRIOR/'packet.json',PRIOR/'input-recheck.json',path,original.PRIOR/'pg-before.json']
        return {'kind':'Task318-exact-complete-false-veto/1','operation':ev.OPERATION,'entry_id':original.ENTRY,'unit_id':original.UNIT,
            'prestate':state,'old_spec_sha':digest(old),'old_lease':{k:old[k] for k in ('started','write_end','physical_end')},
            'worktime_edge':edge,'used':copy.deepcopy(original.USED),'paid_frontier':4443,
            'files':{str(p):ev.file_sha(root/p) for p in files},'latest_failure_dump':str(OLD/'committed-final.dump')}


def rebind_complete(store,root,current,expected,new_spec,db):
    require(db.in_transaction,'explicit immediate transaction required')
    actual=inspect_complete(store,root,current,db=db)
    require(actual==expected,'frozen committed-worktime proof differs')
    require(new_spec.get('operation')==ev.OPERATION and new_spec.get('prestate')==actual['prestate'] and new_spec.get('generation')==GENERATION,'new scope differs')
    pipeline=db.execute('select * from pipeline where operation=?',(ev.OPERATION,)).fetchone()
    generic=db.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
    archive={'operation':ev.OPERATION,'old_pipeline':list(pipeline),'old_execution':list(generic),'proof':actual,'new_spec':copy.deepcopy(new_spec)}
    db.execute('create table if not exists pipeline_complete_recovery (operation text primary key,archive text not null,mac text not null)')
    db.execute('insert into pipeline_complete_recovery values(?,?,?)',(ev.OPERATION,durable.canonical(archive),store._mac(archive)))
    text=durable.canonical(new_spec);mac=store._mac(new_spec)
    a=db.execute("update pipeline set spec=?,mac=?,status='ready' where operation=? and spec=? and status='pending' and phase=3 and state=? and receipt=?",(text,mac,ev.OPERATION,pipeline[1],actual['prestate'],pipeline[6]))
    b=db.execute("update execution set spec=?,mac=?,state=? where operation=? and spec=? and stage=0 and status='bound-pipeline' and state=? and receipt is null",(text,mac,actual['prestate'],ev.OPERATION,generic[1],generic[5]))
    require(a.rowcount==b.rowcount==1,'lost same-operation CAS')
