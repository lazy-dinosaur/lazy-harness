"""TEMP-only known rollback fixtures. No actual HOST permission, PG or model calls."""
import copy
import json
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest

import durable_role_review as durable
import task314_evidence as ev
import task314_execution as ex
import task314_pipeline as pipeline
import task316_input_recheck as recheck
import task317_rollback_recovery as recovery
from test_task316_input_recheck_offline import seed,put
from writer_worker import digest


class KnownRollback(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'.local').mkdir()
        directory=self.root/ex.EXECUTION_DIRECTORY;ex.initialize_execution(self.root,directory)
        self.state={}
        self.store=durable.DurableReviewStore(self.root,directory,'OFFLINE-host','Task314-Parent-HOST',lambda:self.state,ev.OPERATION)
        self.state,_=seed(self.root,self.store)
        self.original=recheck.inspect_recheck(self.store,self.root,self.state)
        put(self.root,recovery.PRIOR/'packet.json',{'OFFLINE':True})
        put(self.root,recovery.PRIOR/'input-recheck.json',self.original)
        put(self.root,recovery.PRIOR/'pg-before.json',self.state)
        put(self.root,recovery.PRIOR/'ready.json',{'prestate':digest(self.state)})
        now=time.time()-7200
        self.failed={'operation':ev.OPERATION,'packet':ev.file_sha(self.root/recovery.PRIOR/'packet.json'),
            'started':now,'write_end':now+900,'physical_end':now+3600,'prestate':digest(self.state),'generation':recheck.GENERATION}
        with self.store.connect() as db:
            db.execute('begin immediate');recheck.rebind_input_recheck(self.store,self.root,self.state,self.original,self.failed,db)
            db.execute("update pipeline set status='pending'");db.commit()
        (self.root/recovery.OLD).mkdir(parents=True,exist_ok=True)
        (self.root/recovery.OLD/'trial-paid.jsonl').write_bytes((self.root/recheck.HISTORY/'trial-paid.jsonl').read_bytes())
        put(self.root,recovery.OLD/'accounting.json',{'new_attempts_SDK_HTTP_logical_embedding':recheck.USED,'actual_frontier':4443,'new_UNKNOWN':0,'new_canonical_ids':[]})
        put(self.root,recovery.OLD/'native-terminal-count.json',{'count':0,'all_cleanup_confirmed_no_live_proc':True})
        put(self.root,recovery.OLD/'lh-g16-task314-recheck-cleanup.json',{'container_absent':True})
        put(self.root,recovery.OLD/'committed-final.dump',{'OFFLINE':'latest dump, not a PG claim'})
        put(self.root,recovery.OLD/'ready.json',{'OFFLINE':True})
        put(self.root,recovery.OLD/'worktime-DATA-reuse.json',{'used':[]})
        keys=('ledger_exact4443','all_table_rows_exact_pre_attempt','entry_still_rejected_input','pending_MAC_valid','recheck_once_consumed','phase_edge_absent','old_failure_archive_preserved','fixed_runner_transition_real_SQL_accepted','fixed_transition_forced_rollback_table_rows_exact')
        put(self.root,recovery.AUDIT/'audit.json',{**dict.fromkeys(keys,True),'new_paid_calls':0,'new_UNKNOWN':0,'new_canonical':0})
        put(self.root,recovery.AUDIT/'lh-g16-task314-restore-cleanup.json',{'container_absent':True})
        (self.root/recovery.AUDIT/'controller-trace.txt').write_text('OFFLINE fixture\npsycopg2.errors.CheckViolation: ledger_entry_event_actor_check Task316-existing-unit-first-context-recheck\n')
    def inspect(self):return recovery.inspect_rollback(self.store,self.root,self.state)
    def fresh(self):
        now=time.time();return {**self.failed,'packet':'b'*64,'started':now,'write_end':now+900,'physical_end':now+3600,'generation':recovery.GENERATION}
    def apply(self,proof=None):
        proof=proof or self.inspect()
        with self.store.connect() as db:
            db.execute('begin immediate');recovery.rebind_rollback(self.store,self.root,self.state,proof,self.fresh(),db);db.commit()
    def test_same_PK_old_pending_signed_rows_and_expired_lease_retained_once(self):
        proof=self.inspect();self.assertLess(proof['old_lease']['write_end'],time.time())
        self.apply(proof)
        with self.store.connect() as db:
            self.assertEqual(db.execute('select count(*) from pipeline').fetchone()[0],1)
            self.assertEqual(db.execute('select count(*) from execution').fetchone()[0],1)
            self.assertEqual(db.execute('select status,phase from pipeline').fetchone(),('ready',2))
            text,mac=db.execute('select archive,mac from pipeline_rollback_recovery').fetchone();archive=json.loads(text)
            self.assertEqual(mac,self.store._mac(archive));self.assertEqual(archive['old_pipeline'][3:5],['pending',2])
            self.assertEqual(json.loads(archive['old_pipeline'][1]),self.failed)
            self.assertEqual(db.execute('select count(*) from pipeline_input_recheck').fetchone()[0],1)
        with self.assertRaises(ValueError):self.inspect()
    def test_default_phase3_recheck_does_not_accept_this_pending(self):
        with self.assertRaises(ValueError):recheck.inspect_recheck(self.store,self.root,self.state)
    def test_other_pending_phase_ready_receipt_or_bad_MAC_reject(self):
        for column,value in [('phase',3),('status','ready'),('receipt','{}'),('mac','invalid'),('state','invalid')]:
            with self.subTest(column=column),self.store.connect() as db:
                db.execute('begin immediate');db.execute('update pipeline set '+column+'=?',(value,))
                with self.assertRaises(ValueError):recovery.inspect_rollback(self.store,self.root,self.state,db=db)
                db.rollback()
    def test_frozen_dump_tamper_is_not_a_new_grant(self):
        proof=self.inspect();put(self.root,recovery.OLD/'committed-final.dump',{'OFFLINE':'changed'})
        with self.assertRaises(ValueError):self.apply(proof)
        with self.store.connect() as db:self.assertEqual(db.execute('select status from pipeline').fetchone()[0],'pending')
    def test_paid_attempt_or_UNKNOWN_or_canonical_summary_reject(self):
        path=self.root/recovery.OLD/'accounting.json';old=json.loads(path.read_text())
        for key,value in [('new_UNKNOWN',1),('new_canonical_ids',['unexpected']),('new_attempts_SDK_HTTP_logical_embedding',{**recheck.USED,'jev_http':117})]:
            put(self.root,recovery.OLD/'accounting.json',{**old,key:value})
            with self.assertRaises(ValueError):self.inspect()
        put(self.root,recovery.OLD/'accounting.json',old)
    def test_no_committed_rows_or_entry_state_change_allowed(self):
        value=copy.deepcopy(self.state);value['knowledge.ledger_entry'][0]['state']='provisional'
        with self.assertRaises(ValueError):recovery.inspect_rollback(self.store,self.root,value)
    def test_model_or_transport_failure_trace_is_not_the_known_SQL_error(self):
        (self.root/recovery.AUDIT/'controller-trace.txt').write_text('OFFLINE HTTP timeout / unsupported SOURCE')
        with self.assertRaises(ValueError):self.inspect()
    def test_completed_phase_edge_prevents_replay(self):
        put(self.root,Path(ex.EXECUTION_DIRECTORY)/(recheck.GENERATION+'-worktime-edge.json'),{'OFFLINE':True})
        with self.assertRaises(ValueError):self.inspect()
    def test_old_input_recheck_archive_MAC_tamper_reject(self):
        with self.store.connect() as db:db.execute("update pipeline_input_recheck set mac='bad'");db.commit()
        with self.assertRaises(ValueError):self.inspect()
    def test_no_autocommit_rebind(self):
        proof=self.inspect()
        with self.store.connect() as db:
            with self.assertRaises(ValueError):recovery.rebind_rollback(self.store,self.root,self.state,proof,self.fresh(),db)
    def test_two_current_contenders_only_one_winner(self):
        proof=self.inspect();results=[]
        def run():
            try:self.apply(proof);results.append('ok')
            except ValueError:results.append('held')
        threads=[threading.Thread(target=run) for _ in range(2)]
        for thread in threads:thread.start()
        for thread in threads:thread.join()
        self.assertEqual(sorted(results),['held','ok'])
    def test_new_generation_effect_preserves_all_original_edges(self):
        proof=self.inspect();self.apply(proof)
        original=(self.store.directory/'worktime-edge.json').read_bytes()
        a=object.__new__(pipeline.PipelineAuthority);a.approval=NS(input_recheck=self.original,rollback_recovery=proof)
        a.store=self.store;a.directory=self.store.directory;a.before=copy.deepcopy(self.state)
        a.current_state=lambda:self.state;a._dependencies=lambda:None;a.validate_delta=lambda *args:None
        a.active=None;a.next=2;a.write_end=time.time()+900;a.physical_end=time.time()+3600
        with self.store.connect() as db:a.spec=json.loads(db.execute('select spec from pipeline').fetchone()[0])
        def callback():self.state['knowledge.ledger_entry'][0]['state']='provisional';return {'OFFLINE':'after pending CAS'}
        a.effect('worktime',callback,lambda v:v)
        edge=json.loads((a.directory/(recovery.GENERATION+'-worktime-edge.json')).read_text())
        self.assertEqual(edge['mac'],self.store._mac(edge['body']))
        self.assertEqual(original,(a.directory/'worktime-edge.json').read_bytes())
        self.assertFalse((a.directory/(recheck.GENERATION+'-worktime-edge.json')).exists())


if __name__=='__main__':unittest.main()
