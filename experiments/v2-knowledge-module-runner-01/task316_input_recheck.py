"""Exact same-entry structural recheck; never a generic retry/READY0 relaxation.

Existing unit-first semantics are caller-owned. This module only authenticates the
known phase3 metadata-context failure and preserves the previous signed history.
"""
import copy
from contextlib import nullcontext
import hashlib
import hmac
import json
from pathlib import Path

import durable_role_review as durable
import source_role_contract as rc
import task314_evidence as ev
import task314_execution as ex
from writer_worker import digest

E=Path('.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01')
OLD=E/'task314/live02'
PRIOR=E/'task314/bound10'
HISTORY=E/'task315-read01/registered-read-phase'
ENTRY='1127a280-9018-4e47-b6d9-88ecaa3c9386'
UNIT='ffeb70c5-25d7-4259-a568-9d4f22847799'
CAPS={'sdk':0,'jev_http':300,'logical':900,'embedding_post':8,'embedding_inputs':128}
USED={'sdk':0,'jev_http':116,'logical':248,'embedding_post':2,'embedding_inputs':7}
GENERATION='input-recheck-1'


def require(value, reason):
    if not value:raise ValueError('same-entry structural recheck: '+reason)


def load(path):return rc.strict_json(Path(path).read_text())


def data_files(root):
    files=[OLD/n for n in ('accounting.json','committed-final.dump','case-deterministic-failure.json','trial-paid.jsonl','native-terminal-count.json','lh-g16-task314-bound-cleanup.json','request-jev-004.json','request-jev-005.json')]
    files += [HISTORY/n for n in ('accounting.json','trial-paid.jsonl','read-only-after.json','native-terminal.json','lh-g16-task314-restore-cleanup.json')]
    files += [PRIOR/n for n in ('pg-before.json','namespace-plan.json','packet.json')]
    files += [Path(ex.EXECUTION_DIRECTORY)/(phase+'-edge.json') for phase in ('namespace','record','worktime')]
    rows=[load_line for load_line in (rc.strict_json(s) for s in (root/OLD/'trial-paid.jsonl').read_text().splitlines()[4207:])
          if load_line.get('state')=='done' and load_line.get('request',{}).get('role')=='worktime-actor']
    require(len(rows)==2,'original four-question worktime DATA missing/duplicated')
    for row in rows:
        p=Path(row['result']);p=p if p.is_absolute() else root/OLD/p
        require(p.resolve().is_relative_to(root.resolve()),'foreign result path')
        files.append(p.relative_to(root))
    return sorted(set(files),key=str)


def inspect_recheck(store, root, current, *, db=None):
    root=Path(root)
    require(store.directory==root/ex.EXECUTION_DIRECTORY,'stable private journal required')
    state=digest(current)
    with (nullcontext(db) if db is not None else store.connect()) as conn:
        row=conn.execute('select spec,mac,status,phase,state,receipt from pipeline where operation=?',(ev.OPERATION,)).fetchone()
        require(row is not None,'missing pipeline')
        old=rc.strict_json(row[0])
        require(hmac.compare_digest(row[1],store._mac(old)),'old pipeline MAC invalid')
        require(old.get('operation')==ev.OPERATION and old.get('packet')==ev.file_sha(root/PRIOR/'packet.json'),'old operation/packet differs')
        require(row[2:5]==('ready',3,state) and row[5] is not None,'only exact ready phase3 known state')
        exists=conn.execute("select name from sqlite_master where type='table' and name='pipeline_input_recheck'").fetchone()
        require(not exists or conn.execute('select 1 from pipeline_input_recheck where operation=?',(ev.OPERATION,)).fetchone() is None,'one structural recheck already used')
        generic=conn.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
        require(generic and generic[1]==row[0] and hmac.compare_digest(generic[2],store._mac(old)) and generic[3:]==(0,'bound-pipeline',old['prestate'],None),'generic journal differs')
        recovered=conn.execute('select archive,mac from pipeline_recovery where operation=?',(ev.OPERATION,)).fetchone()
        require(recovered is not None,'original once-only READY0 recovery history missing')
        archive=rc.strict_json(recovered[0])
        require(hmac.compare_digest(recovered[1],store._mac(archive)) and archive['new_spec']==old,'original recovery archive invalid')
        base=load(root/PRIOR/'pg-before.json')
        require(set(base)==set(current) and all(all(v in current[t] for v in values) for t,values in base.items()),'protected original rows/schema changed')
        require(current['knowledge.fragment']==base['knowledge.fragment'] and current['knowledge.fragment_history']==base['knowledge.fragment_history'],'canonical/history changed')
        before=digest(base)
        edge=None
        for phase in ('namespace','record','worktime'):
            edge=load(root/ex.EXECUTION_DIRECTORY/(phase+'-edge.json'));body=edge['body']
            require(hmac.compare_digest(edge['mac'],store._mac(body)) and body['operation']==ev.OPERATION and body['phase']==phase and body['before']==before,'old phase edge/chain invalid')
            before=body['after']
        require(before==state and rc.strict_json(row[5])==edge,'actual committed state differs from old worktime edge')
        work=edge['body']['effect']
        require(work.get('failures')==[] and len(work.get('results',[]))==1,'worktime failure differs')
        result=work['results'][0]
        require(result.get('entry_id')==ENTRY and result.get('state')=='rejected_input' and len(result.get('facts',[]))==1,'wrong entry/outcome')
        errors=result['facts'][0].get('errors',[])
        require(len(errors)==1 and errors[0].get('code')=='E_SUBJECT_TYPE','not the exact legacy-context structural error')
        entries=[v for v in current['knowledge.ledger_entry'] if str(v.get('entry_id'))==ENTRY]
        require(len(entries)==1,'owned entry missing/duplicated')
        entry=entries[0];body=entry['judgement_body']
        require(str(entry['work_unit_id'])==UNIT and entry['state']=='rejected_input' and len(body.get('facts',[]))==1,'entry state/unit/body differs')
        fact=body['facts'][0]
        require(fact.get('fact')==ev.CANDIDATE and not fact.get('subject_type') and not fact.get('parent_subject'),'unit-first candidate/type/parent drift')
        require(not any(str(v.get('entry_id'))==ENTRY for v in current['knowledge.absorption']),'entry already has an absorption')
        failed=load(root/OLD/'case-deterministic-failure.json')
        require(failed['registration']['entry_id']==ENTRY and failed['unit']['unit_id']==UNIT and failed['fact']['fact']==ev.CANDIDATE,'saved actual tail differs')
        acct=load(root/HISTORY/'accounting.json');paid=(root/HISTORY/'trial-paid.jsonl').read_bytes()
        oldpaid=(root/OLD/'trial-paid.jsonl').read_bytes()
        require(paid.startswith(oldpaid) and len(paid.splitlines())==4443 and acct['actual_frontier']==4443 and acct['no_counter_reset'] is True,'financial prefix/frontier differs')
        require(acct['current_total_SDK_HTTP_logical_embedding']==USED and acct['new_UNKNOWN']==0 and acct['old_UNKNOWN']==1,'used counters/UNKNOWN differ')
        rows=[rc.strict_json(s) for s in paid.decode().splitlines()];latest={v['id']:v for v in rows}
        original={v['id']:v for v in rows[:4207]}
        old_reserved={k:v for k,v in original.items() if v['state']=='reserved'}
        current_reserved={k:v for k,v in latest.items() if v['state']=='reserved'}
        require(current_reserved==old_reserved,'new pending/UNKNOWN or changed old reservation')
        require(load(root/HISTORY/'read-only-after.json')['all_tables_unchanged'] is True,'READ mutated partial state')
        require(load(root/HISTORY/'native-terminal.json')['no_live_children'] is True and load(root/HISTORY/'lh-g16-task314-restore-cleanup.json')['container_absent'] is True,'READ owner not terminal')
        require(load(root/OLD/'native-terminal-count.json')['all_cleanup_confirmed_no_live_proc'] is True and load(root/OLD/'lh-g16-task314-bound-cleanup.json')['container_absent'] is True,'D owner not terminal')
        files={str(p):ev.file_sha(root/p) for p in data_files(root)}
        return {'kind':'Task316-exact-unit-first-input-recheck/1','operation':ev.OPERATION,
                'entry_id':ENTRY,'unit_id':UNIT,'prestate':state,'old_spec_sha':digest(old),
                'old_lease':{k:old[k] for k in ('started','write_end','physical_end')},
                'body_sha':digest(body),'validation_receipt_id':result['validation_receipt_id'],
                'files':files,'used':copy.deepcopy(USED),'paid_frontier':4443}


def rebind_input_recheck(store, root, current, expected, new_spec, db):
    """Called only in the trusted constructor's BEGIN IMMEDIATE transaction."""
    require(db.in_transaction,'explicit immediate transaction required')
    actual=inspect_recheck(store,root,current,db=db)
    require(actual==expected,'independently frozen proof differs')
    require(new_spec.get('operation')==ev.OPERATION and new_spec.get('prestate')==actual['prestate'] and new_spec.get('generation')==GENERATION,'new scope differs')
    pipeline=db.execute('select * from pipeline where operation=?',(ev.OPERATION,)).fetchone()
    execution=db.execute('select * from execution where operation=?',(ev.OPERATION,)).fetchone()
    archive={'operation':ev.OPERATION,'old_pipeline':list(pipeline),'old_execution':list(execution),'proof':actual,'new_spec':copy.deepcopy(new_spec)}
    db.execute('create table if not exists pipeline_input_recheck (operation text primary key,archive text not null,mac text not null)')
    db.execute('insert into pipeline_input_recheck values(?,?,?)',(ev.OPERATION,durable.canonical(archive),store._mac(archive)))
    text=durable.canonical(new_spec);mac=store._mac(new_spec)
    a=db.execute("update pipeline set spec=?,mac=?,phase=2,receipt=null where operation=? and status='ready' and phase=3 and state=?",(text,mac,ev.OPERATION,actual['prestate']))
    b=db.execute("update execution set spec=?,mac=?,state=? where operation=? and stage=0 and status='bound-pipeline' and receipt is null",(text,mac,actual['prestate'],ev.OPERATION))
    require(a.rowcount==b.rowcount==1,'lost same-primary-key CAS')


def reopen_entry(dsn, pg, proof):
    """Existing state/event writer, exact row lock, immutable judgement and failure."""
    require(proof.get('entry_id')==ENTRY and proof.get('unit_id')==UNIT,'wrong same-entry proof')
    with pg.connect(dsn) as conn,conn.cursor() as cur:
        cur.execute('select * from knowledge.ledger_entry where entry_id=%s for no key update',(ENTRY,))
        rows=pg._rows(cur)
        require(len(rows)==1,'entry disappeared')
        entry=rows[0]
        require(str(entry['work_unit_id'])==UNIT and entry['state']=='rejected_input' and digest(entry['judgement_body'])==proof['body_sha'],'entry CAS/body drift')
        pg._transition(cur,entry,'proposed','runner',validation_receipt_ref=proof['validation_receipt_id'])


class WorktimeData:
    """Reuse paid typed observations, not verdict authority, only on identical body."""
    def __init__(self, root, worker, ledger_digest):
        from task314_pipeline import ObservationBank
        self.bank=ObservationBank(root,Path(root)/OLD,worker,ledger_digest)
        self.bank.rows=self.bank.rows[4207:]
        self.used=set()

    def take(self, body):
        raw=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        key=hashlib.sha256(raw).hexdigest()
        require(key not in self.used,'worktime observation replay')
        value=self.bank.result({'kind':'jev','model':body['model'],'role':'worktime-actor','body_sha':key})
        from jev_protocol import validate
        import operator_control as op
        result=validate(value,body,op.JEV_RESPONSE_OBSERVATION)
        self.used.add(key)
        return result
