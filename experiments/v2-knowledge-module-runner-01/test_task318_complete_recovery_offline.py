"""TEMP-only committed-worktime fixtures, never actual PG/MODEL/HOST authority."""
import copy
import json
from pathlib import Path
import threading
import time
from types import SimpleNamespace as NS
import unittest

import task314_evidence as ev
import task314_execution as ex
import task314_pipeline as pipeline
import task316_input_recheck as original
import task317_rollback_recovery as previous
import task318_complete_recovery as recovery
import test_task317_rollback_recovery_offline as prior_fixture
from test_task316_input_recheck_offline import put
from writer_worker import digest


class CommittedWorktime(unittest.TestCase):
    def setUp(self):
        prior_fixture.KnownRollback.setUp(self)
        oldproof=previous.inspect_rollback(self.store,self.root,self.state)
        put(self.root,recovery.PRIOR/'packet.json',{'OFFLINE':'317 packet'})
        put(self.root,recovery.PRIOR/'input-recheck.json',self.original)
        current=prior_fixture.KnownRollback.fresh(self);current['packet']=ev.file_sha(self.root/recovery.PRIOR/'packet.json')
        for key in ('started','write_end','physical_end'):current[key]-=7200
        with self.store.connect() as db:
            db.execute('begin immediate');previous.rebind_rollback(self.store,self.root,self.state,oldproof,current,db);db.commit()
        self.failed=current
        self.state=copy.deepcopy(self.state)
        self.state['knowledge.ledger_entry'][0]['state']='provisional'
        self.state.setdefault('knowledge.work_unit',[]).append({'work_unit_id':original.UNIT,'status':'active'})
        self.state.setdefault('knowledge.check_receipt',[]).append({'entry_id':original.ENTRY,'receipt_id':recovery.RECEIPT})
        work={'results':[{'entry_id':original.ENTRY,'state':'provisional','facts':[{'fact_index':0,'receipt_id':recovery.RECEIPT,'combined':'record'}]}],'failures':[]}
        body={'operation':ev.OPERATION,'phase':'worktime','before':current['prestate'],'after':digest(self.state),'effect':work}
        self.edge={'body':body,'mac':self.store._mac(body)}
        put(self.root,Path(ex.EXECUTION_DIRECTORY)/(previous.GENERATION+'-worktime-edge.json'),self.edge)
        with self.store.connect() as db:
            db.execute("update pipeline set status='pending',phase=3,state=?,receipt=?",(digest(self.state),json.dumps(self.edge)));db.commit()
        put(self.root,recovery.OLD/'committed-final.dump',{'OFFLINE':'latest committed worktime dump'})
        (self.root/recovery.OLD/'trial-paid.jsonl').write_bytes((self.root/original.HISTORY/'trial-paid.jsonl').read_bytes())
        put(self.root,recovery.OLD/'accounting.json',{'new_attempts_SDK_HTTP_logical_embedding':original.USED,'actual_frontier':4443,'new_UNKNOWN':0,'new_canonical_ids':[]})
        put(self.root,recovery.OLD/'native-terminal-count.json',{'count':0,'all_cleanup_confirmed_no_live_proc':True})
        put(self.root,recovery.OLD/'lh-g16-task314-recheck-cleanup.json',{'container_absent':True})
        put(self.root,recovery.OLD/'ready.json',{'prestate':current['prestate']})
        flags=('ledger4443_exact','original21_and_history_exact','last_worktime_MAC_valid','workunit_still_active','complete_transaction_rolled_back','no_actual_D_retry')
        put(self.root,recovery.AUDIT/'actual-failure.json',{**dict.fromkeys(flags,True),'committed_snapshot':digest(self.state),'worktime_receipt':recovery.RECEIPT,'new_paid_calls':0,'canonical_new':0})
        put(self.root,recovery.AUDIT/'lh-g16-task314-restore-cleanup.json',{'container_absent':True})
        (self.root/recovery.AUDIT/'controller-trace.txt').write_text('OFFLINE task317_control.py guarded_connect\nValueError: unplanned PG effect table knowledge.ledger_entry in complete\n')
    def inspect(self):return recovery.inspect_complete(self.store,self.root,self.state)
    def fresh(self):
        now=time.time();return {**self.failed,'packet':'c'*64,'prestate':digest(self.state),'started':now,'write_end':now+900,'physical_end':now+3600,'generation':recovery.GENERATION}
    def apply(self,proof=None):
        proof=proof or self.inspect()
        with self.store.connect() as db:
            db.execute('begin immediate');recovery.rebind_complete(self.store,self.root,self.state,proof,self.fresh(),db);db.commit()
    def test_same_PK_last_worktime_receipt_and_old_scope_lease_preserved_once(self):
        proof=self.inspect();self.assertLess(proof['old_lease']['write_end'],time.time());self.apply(proof)
        with self.store.connect() as db:
            self.assertEqual(db.execute('select count(*) from pipeline').fetchone()[0],1)
            status,phase,state,receipt=db.execute('select status,phase,state,receipt from pipeline').fetchone()
            self.assertEqual((status,phase,state),('ready',3,digest(self.state)));self.assertEqual(json.loads(receipt),self.edge)
            text,mac=db.execute('select archive,mac from pipeline_complete_recovery').fetchone();archive=json.loads(text)
            self.assertEqual(mac,self.store._mac(archive));self.assertEqual(archive['old_pipeline'][3:5],['pending',3])
            self.assertEqual(json.loads(archive['old_pipeline'][1]),self.failed)
            self.assertEqual(json.loads(archive['old_pipeline'][6]),self.edge)
            self.assertEqual(db.execute('select count(*) from pipeline_rollback_recovery').fetchone()[0],1)
        with self.assertRaises(ValueError):self.inspect()
    def test_old_recovery_APIs_still_reject_this_pending(self):
        for module,name in ((original,'inspect_recheck'),(previous,'inspect_rollback')):
            with self.assertRaises(ValueError):getattr(module,name)(self.store,self.root,self.state)
    def test_wrong_phase_ready_MAC_state_receipt_reject(self):
        for column,value in [('phase',2),('status','ready'),('receipt',None),('receipt','{}'),('mac','bad'),('state','bad')]:
            with self.subTest(column=column),self.store.connect() as db:
                db.execute('begin immediate');db.execute('update pipeline set '+column+'=?',(value,))
                with self.assertRaises(ValueError):recovery.inspect_complete(self.store,self.root,self.state,db=db)
                db.rollback()
    def test_changed_current_rows_or_already_completed_reject(self):
        for table,key,value in [('knowledge.ledger_entry','state','eligible'),('knowledge.work_unit','status','completed'),('knowledge.check_receipt','receipt_id','other')]:
            state=copy.deepcopy(self.state);state[table][0][key]=value
            with self.assertRaises(ValueError):recovery.inspect_complete(self.store,self.root,state)
    def test_frozen_latest_dump_change_reject_without_journal_mutation(self):
        proof=self.inspect();put(self.root,recovery.OLD/'committed-final.dump',{'OFFLINE':'changed'})
        with self.assertRaises(ValueError):self.apply(proof)
        with self.store.connect() as db:self.assertEqual(db.execute('select status,phase from pipeline').fetchone(),('pending',3))
    def test_new_attempt_UNKNOWN_or_canonical_reject(self):
        path=self.root/recovery.OLD/'accounting.json';old=json.loads(path.read_text())
        for key,value in [('new_UNKNOWN',1),('new_canonical_ids',['new']),('new_attempts_SDK_HTTP_logical_embedding',{**original.USED,'jev_http':117})]:
            put(self.root,recovery.OLD/'accounting.json',{**old,key:value})
            with self.assertRaises(ValueError):self.inspect()
        put(self.root,recovery.OLD/'accounting.json',old)
    def test_worktime_MAC_or_completed_edge_reject(self):
        path=Path(ex.EXECUTION_DIRECTORY)/(previous.GENERATION+'-worktime-edge.json')
        put(self.root,path,{**self.edge,'mac':'invalid'})
        with self.assertRaises(ValueError):self.inspect()
        put(self.root,path,self.edge)
        put(self.root,Path(ex.EXECUTION_DIRECTORY)/(previous.GENERATION+'-complete-edge.json'),{'OFFLINE':True})
        with self.assertRaises(ValueError):self.inspect()
    def test_different_failure_is_not_permission(self):
        (self.root/recovery.AUDIT/'controller-trace.txt').write_text('HTTP timeout or semantic negative')
        with self.assertRaises(ValueError):self.inspect()
    def test_previous_archive_MAC_reject(self):
        with self.store.connect() as db:db.execute("update pipeline_rollback_recovery set mac='bad'");db.commit()
        with self.assertRaises(ValueError):self.inspect()
    def test_explicit_transaction_required(self):
        with self.store.connect() as db:
            with self.assertRaises(ValueError):recovery.rebind_complete(self.store,self.root,self.state,self.inspect(),self.fresh(),db)
    def test_two_contenders_one_winner(self):
        proof=self.inspect();results=[]
        def run():
            try:self.apply(proof);results.append('ok')
            except ValueError:results.append('held')
        threads=[threading.Thread(target=run) for _ in range(2)]
        for thread in threads:thread.start()
        for thread in threads:thread.join()
        self.assertEqual(sorted(results),['held','ok'])
    def test_committed_DATA_defensive_copy_and_no_worktime_effect_replay(self):
        authority=object.__new__(pipeline.PipelineAuthority)
        authority.approval=NS(complete_recovery=self.inspect());authority.next=3;authority.active=None;authority.check=lambda **kw:True
        data=authority.committed_worktime();data['results'][0]['state']='mutated'
        self.assertEqual(authority.committed_worktime()['results'][0]['state'],'provisional')
        calls=[]
        with self.assertRaises(ValueError):authority.effect('worktime',lambda:calls.append(1),lambda x:x)
        self.assertEqual(calls,[])
        authority.next=4
        with self.assertRaises(ValueError):authority.committed_worktime()


if __name__=='__main__':unittest.main()
