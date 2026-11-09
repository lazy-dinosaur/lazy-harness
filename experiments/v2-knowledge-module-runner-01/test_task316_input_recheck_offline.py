"""Offline temporary MAC/state fixtures; no fixture grants actual product permission."""
import copy
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest

import durable_role_review as durable
import subject_contract as sc
import task314_evidence as ev
import task314_execution as ex
import task314_pipeline as pipeline
import task316_input_recheck as recheck
from writer_worker import digest


def put(root,path,value):
    path=root/path;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value))


def seed(root,store):
    base={'knowledge.fragment':[{'id':'protected','text':'OFFLINE original'}],
          'knowledge.fragment_history':[{'id':'protected-history'}],
          'knowledge.ledger_entry':[],'knowledge.absorption':[]}
    current=copy.deepcopy(base)
    body={'facts':[{'fact':ev.CANDIDATE,'subject':'자동완성','subject_description':'OFFLINE 대상'}]}
    current['knowledge.ledger_entry']=[{'entry_id':recheck.ENTRY,'work_unit_id':recheck.UNIT,'state':'rejected_input','judgement_body':body}]
    put(root,recheck.PRIOR/'pg-before.json',base);put(root,recheck.PRIOR/'packet.json',{'OFFLINE':True})
    put(root,recheck.PRIOR/'namespace-plan.json',{'OFFLINE':True})
    old=time.time()-7200
    spec={'operation':ev.OPERATION,'packet':ev.file_sha(root/recheck.PRIOR/'packet.json'),
          'started':old,'write_end':old+900,'physical_end':old+3600,'prestate':digest(base)}
    work={'results':[{'entry_id':recheck.ENTRY,'state':'rejected_input','facts':[{'fact_index':0,'errors':[{'code':'E_SUBJECT_TYPE'}]}],'validation_receipt_id':'OFFLINE-failure'}],'failures':[]}
    before=digest(base);edge=None
    for phase in ('namespace','record','worktime'):
        after=digest(current) if phase=='worktime' else before
        b={'operation':ev.OPERATION,'phase':phase,'before':before,'after':after,'effect':work if phase=='worktime' else {'OFFLINE':True}}
        edge={'body':b,'mac':store._mac(b)};put(root,Path(ex.EXECUTION_DIRECTORY)/(phase+'-edge.json'),edge);before=after
    with store.connect() as db:
        db.execute('create table pipeline (operation text primary key,spec text,mac text,status text,phase integer,state text,receipt text)')
        db.execute('insert into pipeline values(?,?,?,?,?,?,?)',(ev.OPERATION,durable.canonical(spec),store._mac(spec),'ready',3,digest(current),durable.canonical(edge)))
        db.execute('insert into execution values(?,?,?,?,?,?,?)',(ev.OPERATION,durable.canonical(spec),store._mac(spec),0,'bound-pipeline',digest(base),None))
        archive={'new_spec':spec,'OFFLINE':True}
        db.execute('create table pipeline_recovery (operation text primary key,archive text,mac text)')
        db.execute('insert into pipeline_recovery values(?,?,?)',(ev.OPERATION,durable.canonical(archive),store._mac(archive)));db.commit()
    put(root,recheck.OLD/'case-deterministic-failure.json',{'registration':{'entry_id':recheck.ENTRY},'unit':{'unit_id':recheck.UNIT},'fact':body['facts'][0]})
    for name in ('accounting.json','committed-final.dump'):
        put(root,recheck.OLD/name,{'OFFLINE':True})
    put(root,recheck.OLD/'native-terminal-count.json',{'all_cleanup_confirmed_no_live_proc':True})
    put(root,recheck.OLD/'lh-g16-task314-bound-cleanup.json',{'container_absent':True})
    rows=[{'id':'historic-'+str(i),'state':'reserved' if i==0 else 'done'} for i in range(4207)]
    rows += [{'id':'old-'+str(i),'state':'done'} for i in range(16)]
    for index in (14,15):
        rows[4207+index].update(request={'role':'worktime-actor'},result='responses/OFFLINE-'+str(index)+'.json')
        put(root,recheck.OLD/rows[4207+index]['result'],{'OFFLINE':True})
    oldraw=''.join(json.dumps(v)+'\n' for v in rows)
    p=root/recheck.OLD/'trial-paid.jsonl';p.write_text(oldraw)
    for index in (4,5):put(root,recheck.OLD/('request-jev-%03d.json'%index),{'OFFLINE':True})
    rows += [{'id':'read-'+str(i),'state':'done'} for i in range(220)]
    path=root/recheck.HISTORY/'trial-paid.jsonl';path.parent.mkdir(parents=True);path.write_text(''.join(json.dumps(v)+'\n' for v in rows))
    put(root,recheck.HISTORY/'accounting.json',{'actual_frontier':4443,'no_counter_reset':True,'current_total_SDK_HTTP_logical_embedding':recheck.USED,'new_UNKNOWN':0,'old_UNKNOWN':1})
    put(root,recheck.HISTORY/'read-only-after.json',{'all_tables_unchanged':True})
    put(root,recheck.HISTORY/'native-terminal.json',{'no_live_children':True})
    put(root,recheck.HISTORY/'lh-g16-task314-restore-cleanup.json',{'container_absent':True})
    return current,spec


class StructuralRecheck(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'.local').mkdir()
        directory=self.root/ex.EXECUTION_DIRECTORY;ex.initialize_execution(self.root,directory)
        self.store=durable.DurableReviewStore(self.root,directory,'OFFLINE-host','Task314-Parent-HOST',lambda:self.state,ev.OPERATION)
        self.state,self.old=seed(self.root,self.store)
    def inspect(self):return recheck.inspect_recheck(self.store,self.root,self.state)
    def fresh(self):
        now=time.time();return {'operation':ev.OPERATION,'packet':'a'*64,'started':now,'write_end':now+900,'physical_end':now+3600,'prestate':digest(self.state),'generation':recheck.GENERATION}
    def apply(self,proof=None):
        proof=proof or self.inspect()
        with self.store.connect() as db:
            db.execute('begin immediate');recheck.rebind_input_recheck(self.store,self.root,self.state,proof,self.fresh(),db);db.commit()
    def test_same_key_old_mac_lease_and_edges_preserved_once(self):
        proof=self.inspect();edge=(self.root/ex.EXECUTION_DIRECTORY/'worktime-edge.json').read_bytes()
        self.apply(proof)
        with self.store.connect() as db:
            self.assertEqual(db.execute('select count(*) from execution').fetchone()[0],1)
            self.assertEqual(db.execute('select phase from pipeline').fetchone()[0],2)
            text,mac=db.execute('select archive,mac from pipeline_input_recheck').fetchone();arc=json.loads(text)
            self.assertEqual(mac,self.store._mac(arc));self.assertEqual(json.loads(arc['old_pipeline'][1]),self.old)
            self.assertLess(arc['proof']['old_lease']['write_end'],time.time())
        self.assertEqual(edge,(self.root/ex.EXECUTION_DIRECTORY/'worktime-edge.json').read_bytes())
        with self.assertRaises(ValueError):self.inspect()
    def test_pending_unknown_phase_and_bad_mac_rejected(self):
        for assignment,value in [('status','pending'),('phase',4),('mac','bad'),('state','bad')]:
            with self.subTest(assignment=assignment),self.store.connect() as db:
                db.execute('begin immediate');db.execute('update pipeline set '+assignment+'=?',(value,))
                with self.assertRaises(ValueError):recheck.inspect_recheck(self.store,self.root,self.state,db=db)
                db.rollback()
    def test_protected_row_and_canonical_change_reject(self):
        for table in ('knowledge.fragment','knowledge.fragment_history'):
            state=copy.deepcopy(self.state);state[table][0]['id']='tampered'
            with self.assertRaises(ValueError):recheck.inspect_recheck(self.store,self.root,state)
    def test_frozen_file_tamper_rejects_before_rebind(self):
        proof=self.inspect();put(self.root,recheck.OLD/'accounting.json',{'OFFLINE':'changed'})
        with self.assertRaises(ValueError):self.apply(proof)
        with self.store.connect() as db:self.assertEqual(db.execute('select phase from pipeline').fetchone()[0],3)
    def test_counter_reset_or_unknown_rejects(self):
        path=self.root/recheck.HISTORY/'accounting.json';original=json.loads(path.read_text())
        for key,value in [('no_counter_reset',False),('new_UNKNOWN',1),('current_total_SDK_HTTP_logical_embedding',dict(recheck.USED,jev_http=0))]:
            put(self.root,recheck.HISTORY/'accounting.json',{**original,key:value})
            with self.assertRaises(ValueError):self.inspect()
        put(self.root,recheck.HISTORY/'accounting.json',original)
    def test_semantic_or_other_error_is_not_structural_recheck(self):
        edgepath=self.root/ex.EXECUTION_DIRECTORY/'worktime-edge.json';edge=json.loads(edgepath.read_text())
        edge['body']['effect']['results'][0]['facts'][0]['errors'][0]['code']='E_SOURCE'
        edge['mac']=self.store._mac(edge['body']);edgepath.write_text(json.dumps(edge))
        with self.store.connect() as db:db.execute('update pipeline set receipt=?',(durable.canonical(edge),));db.commit()
        with self.assertRaises(ValueError):self.inspect()
    def test_same_entry_payload_is_immutable(self):
        state=copy.deepcopy(self.state);state['knowledge.ledger_entry'][0]['judgement_body']['facts'][0]['fact']='alternate'
        with self.assertRaises(ValueError):recheck.inspect_recheck(self.store,self.root,state)
    def test_carry_UNKNOWN_is_not_a_local_reservation_count(self):
        # Historical carry remains1 even when no original local row is pending.
        for relative in (recheck.OLD/'trial-paid.jsonl',recheck.HISTORY/'trial-paid.jsonl'):
            path=self.root/relative;rows=[json.loads(s) for s in path.read_text().splitlines()]
            rows[0]['state']='done';path.write_text(''.join(json.dumps(v)+'\n' for v in rows))
        self.assertEqual(self.inspect()['used'],recheck.USED)
    def test_new_local_pending_is_rejected_even_if_summary_lies(self):
        path=self.root/recheck.HISTORY/'trial-paid.jsonl';rows=[json.loads(s) for s in path.read_text().splitlines()]
        rows[-1]['state']='reserved';path.write_text(''.join(json.dumps(v)+'\n' for v in rows))
        with self.assertRaises(ValueError):self.inspect()

    def test_untransactional_rebind_is_rejected_before_any_archive(self):
        proof=self.inspect()
        with self.store.connect() as db:
            self.assertFalse(db.in_transaction)
            with self.assertRaises(ValueError):recheck.rebind_input_recheck(self.store,self.root,self.state,proof,self.fresh(),db)
            self.assertEqual(db.execute('select phase from pipeline').fetchone()[0],3)
    def test_actual_phase_effect_uses_new_edge_generation_not_old_file(self):
        proof=self.inspect();self.apply(proof)
        old=(self.root/ex.EXECUTION_DIRECTORY/'worktime-edge.json').read_bytes()
        authority=object.__new__(pipeline.PipelineAuthority)
        authority.approval=NS(input_recheck=proof);authority.active=None;authority.next=2
        authority.physical_end=time.time()+3600;authority.write_end=time.time()+900
        authority.store=self.store;authority.directory=self.root/ex.EXECUTION_DIRECTORY
        authority.current_state=lambda:self.state;authority.before=copy.deepcopy(self.state)
        authority._dependencies=lambda:None  # isolated MAC/state CAS; source verification covered separately
        authority.validate_delta=lambda *args:None
        with self.store.connect() as db:authority.spec=json.loads(db.execute('select spec from pipeline').fetchone()[0])
        def commit():
            self.state['knowledge.ledger_entry'][0]['state']='provisional'
            return {'OFFLINE':'actual callback after ready-to-pending CAS'}
        authority.effect('worktime',commit,lambda value:value)
        self.assertEqual(old,(self.root/ex.EXECUTION_DIRECTORY/'worktime-edge.json').read_bytes())
        edge=json.loads((authority.directory/(recheck.GENERATION+'-worktime-edge.json')).read_text())
        self.assertEqual(edge['mac'],self.store._mac(edge['body']))
        with self.store.connect() as db:self.assertEqual(db.execute('select phase,state from pipeline').fetchone(),(3,digest(self.state)))

    def test_reopen_uses_schema_runner_category_and_original_failure_link(self):
        from unittest.mock import MagicMock
        proof=self.inspect();entry=copy.deepcopy(self.state['knowledge.ledger_entry'][0])
        conn=MagicMock();conn.__enter__.return_value=conn;cur=MagicMock();conn.cursor.return_value.__enter__.return_value=cur
        calls=[]
        pg=NS(connect=lambda _:conn,_rows=lambda _: [entry],_transition=lambda *args,**kw:calls.append((args,kw)))
        recheck.reopen_entry('OFFLINE',pg,proof)
        self.assertEqual(len(calls),1);self.assertEqual(calls[0][0][2:4],('proposed','runner'))
        self.assertEqual(calls[0][1]['validation_receipt_ref'],proof['validation_receipt_id'])
        self.assertEqual(entry['judgement_body'],self.state['knowledge.ledger_entry'][0]['judgement_body'])
    def test_reopen_body_drift_stops_before_transition(self):
        from unittest.mock import MagicMock
        proof=self.inspect();entry=copy.deepcopy(self.state['knowledge.ledger_entry'][0]);entry['judgement_body']['facts'][0]['fact']='altered'
        conn=MagicMock();conn.__enter__.return_value=conn;calls=[]
        pg=NS(connect=lambda _:conn,_rows=lambda _: [entry],_transition=lambda *a,**kw:calls.append(1))
        with self.assertRaises(ValueError):recheck.reopen_entry('OFFLINE',pg,proof)
        self.assertEqual(calls,[])

    def test_concurrent_one_winner(self):
        proof=self.inspect();out=[]
        def run():
            try:self.apply(proof);out.append('ok')
            except (ValueError,RuntimeError):out.append('held')
        threads=[threading.Thread(target=run) for _ in range(2)]
        for thread in threads:thread.start()
        for thread in threads:thread.join()
        self.assertEqual(sorted(out),['held','ok'])


@dataclass
class Ports:
    domain_review_policy:object=None
    normal_fidelity_policy:object=None
    domain_catalog:object=None
    writer:object=None
    choose:object=lambda *a:None


class CallerContext(unittest.TestCase):
    def fixture(self,throw=False):
        from unittest.mock import patch
        self.enterContext(patch.dict('sys.modules',{'resume10':NS(actor_for=lambda *args:None)}))
        fact={'fact':ev.CANDIDATE,'subject':'자동완성','subject_description':'OFFLINE 대상'}
        process=lambda *a:sc.metadata_errors(fact)
        if throw:
            def process(*args):raise RuntimeError('OFFLINE actual invocation')
        x=NS(OUT=None,pg=NS(driver=NS(connect=lambda *a:None),connect=lambda *a:None,complete=lambda *a:None),
             pw=NS(place_identity=None,fact_kind=None,PlacementHeld=RuntimeError,resolve_ambiguous_domain=None),
             absorb=NS(install=None,record_unit=None),wd=NS(run_worktime=None),dr=NS(route_pending=None),dd=NS(run_digestion=None),
             actor_for=None,finish_absorbed=None,unit_first_metadata=sc.unit_first_metadata,ports_for=lambda b:Ports())
        g=NS(x=x,m=NS(OUT=None,process=process),source_for=lambda _:"OFFLINE-source",selected=lambda _:{'record':{}},
             BASE_KIND=None,BASE_PLACE=None,d=NS(subjects_for=lambda _:{}))
        case={'unit':{'unit_id':recheck.UNIT},'record':'OFFLINE','draft_DATA':{'fact':ev.CANDIDATE}}
        policies={pipeline.nr.ROLE:None,pipeline.dr.ROLE:None}
        return g,case,policies,fact
    def test_actual_binder_carries_existing_mode_and_resets_public_default(self):
        g,case,policies,fact=self.fixture()
        self.assertEqual([e['code'] for e in sc.metadata_errors(fact)],['E_SUBJECT_TYPE'])
        with pipeline.bind_pipeline(g,'OFFLINE',case,NS(),policies,NS(),Path('/unused'),probe=True) as (run,_):
            self.assertEqual(run(),[])
        self.assertEqual([e['code'] for e in sc.metadata_errors(fact)],['E_SUBJECT_TYPE'])
    def test_exception_does_not_leak_unit_first(self):
        g,case,policies,fact=self.fixture(True)
        with self.assertRaises(RuntimeError):
            with pipeline.bind_pipeline(g,'OFFLINE',case,NS(),policies,NS(),Path('/unused'),probe=True) as (run,_):run()
        self.assertEqual([e['code'] for e in sc.metadata_errors(fact)],['E_SUBJECT_TYPE'])
    def test_worker_or_environment_like_flags_cannot_enable_mode(self):
        fact={'fact':ev.CANDIDATE,'subject':'자동완성','subject_description':'OFFLINE 대상','unit_first':True,'_UNIT_FIRST':True}
        self.assertIn('E_SUBJECT_TYPE',[e['code'] for e in sc.metadata_errors(fact)])
    def test_actual_probe_blocks_before_reopen_or_business_callback(self):
        g,case,policies,fact=self.fixture()
        g.x.artifact_value=lambda value:value
        g.x.b=NS(put=lambda path,value:path.write_text(json.dumps(value)))
        g.x.wd.run_worktime=lambda *args:self.fail('business callback executed before permission')
        g.x.finish_registered=lambda row,*args:g.x.wd.run_worktime('OFFLINE',1,None)
        row={'unit':case['unit'],'registration':{'entry_id':recheck.ENTRY}}
        authority=NS(approval=NS(input_recheck={'entry_id':recheck.ENTRY}))
        with tempfile.TemporaryDirectory() as directory:
            with pipeline.bind_pipeline(g,'OFFLINE',case,NS(),policies,authority,Path(directory),probe=True,resume_row=row) as (run,events):
                with self.assertRaises(pipeline.Boundary) as stopped:run()
                self.assertEqual(stopped.exception.kind,'first-business-effect')
                self.assertEqual(events[-1]['phase'],'worktime')
        self.assertEqual([e['code'] for e in sc.metadata_errors(fact)],['E_SUBJECT_TYPE'])

    def test_default_resource_limit_is_unchanged(self):
        a=pipeline.BoundApproval('r','p','reviewer',{}, {},'s',1,'1')
        self.assertEqual(a.caps,pipeline.CAPS);self.assertIsNone(a.input_recheck)
        self.assertEqual(recheck.CAPS,{'sdk':0,'jev_http':300,'logical':900,'embedding_post':8,'embedding_inputs':128})


if __name__=='__main__':unittest.main()
