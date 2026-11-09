"""Offline TEMP MAC journals only; no fixture is an actual HOST permission/effect."""
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest

import durable_role_review as durable
import task314_execution as ex
import task314_ready_recovery as recovery
from task314_evidence import OPERATION, file_sha
from writer_worker import digest


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def seed(root, store, state):
    prestate = digest(state)
    live = root / recovery.E / 'task314/live01'
    prior = root / recovery.E / 'task313'
    packet = root / recovery.E / 'task314/bound09/packet.json'
    put(packet, {'offline_fixture': True})
    prior.mkdir(parents=True, exist_ok=True)
    (prior/'trial-paid.jsonl').write_bytes(b'OFFLINE-fixed-financial-frontier\n')
    accounting = {
        'new_attempts_SDK_HTTP_logical_embedding': copy.deepcopy(recovery.ZERO),
        'actual_frontier': 4207, 'old_frontier': 4207, 'new_frontier_rows': 0,
        'new_UNKNOWN': 0, 'old_UNKNOWN': 1, 'new_cash_observed_known': '0',
        'canonical_total_rows': 21, 'canonical_active_rows': 21, 'new_canonical_ids': []}
    put(live/'accounting.json', accounting)
    (live/'trial-paid.jsonl').write_bytes((prior/'trial-paid.jsonl').read_bytes())
    put(live/'native-terminal-count.json', {'count': 0, 'all_cleanup_confirmed_no_live_proc': True})
    put(live/'lh-g16-task314-bound-cleanup.json', {'container_absent': True, 'all_owned_tasks_closed': True})
    (live/'committed-final.dump').write_bytes(b'OFFLINE dump; not a real PG effect')
    old = time.time()-7200
    spec = {'operation': OPERATION, 'packet': file_sha(packet), 'started': old,
            'write_end': old+900, 'physical_end': old+3600, 'prestate': prestate}
    text, mac = durable.canonical(spec), store._mac(spec)
    with store.connect() as db:
        db.execute('create table if not exists pipeline (operation text primary key,spec text,mac text,status text,phase integer,state text,receipt text)')
        db.execute('insert into execution values(?,?,?,?,?,?,?)', (OPERATION,text,mac,0,'bound-pipeline',prestate,None))
        db.execute('insert into pipeline values(?,?,?,?,?,?,?)', (OPERATION,text,mac,'ready',0,prestate,None))
        db.commit()
    return live, spec, accounting


class ReadyRecovery(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'.local').mkdir()
        self.directory=self.root/ex.EXECUTION_DIRECTORY
        ex.initialize_execution(self.root,self.directory)
        self.state={'offline': 'unchanged source state'};self.prestate=digest(self.state)
        self.store=durable.DurableReviewStore(self.root,self.directory,'OFFLINE-host','Task314-Parent-HOST',lambda:self.state,OPERATION)
        self.live,self.old,self.accounting=seed(self.root,self.store,self.state)

    def inspect(self):
        return recovery.inspect_ready(self.store,self.root,self.prestate)

    def new_spec(self):
        now=time.time()
        return {**self.old,'packet':'1'*64,'started':now,'write_end':now+900,'physical_end':now+3600}

    def test_expired_old_lease_is_evidence_not_revived(self):
        proof=self.inspect()
        self.assertLess(proof['old_lease']['physical_end'],time.time())
        self.assertEqual(proof['old_lease']['write_end'],self.old['write_end'])
        self.assertEqual(proof['attempts'],recovery.ZERO)

    def test_same_primary_key_and_immutable_mac_archive_once(self):
        proof=self.inspect();new=self.new_spec()
        with self.store.connect() as db:
            db.execute('begin immediate')
            recovery.rebind_ready(self.store,self.root,self.prestate,proof,new,db)
            db.commit()
            self.assertEqual(db.execute('select count(*) from execution').fetchone()[0],1)
            self.assertEqual(db.execute('select count(*) from pipeline').fetchone()[0],1)
            text,mac=db.execute('select archive,mac from pipeline_recovery').fetchone()
            archive=json.loads(text)
            self.assertEqual(mac,self.store._mac(archive))
            self.assertEqual(json.loads(archive['old_pipeline'][1]),self.old)
            self.assertEqual(archive['old_execution'][2],self.store._mac(self.old))
            self.assertEqual(json.loads(db.execute('select spec from pipeline').fetchone()[0]),new)
        with self.assertRaises(ValueError):self.inspect()

    def test_any_attempt_unknown_money_or_business_effect_rejects(self):
        values=[]
        for key in recovery.ZERO:
            value=copy.deepcopy(self.accounting);value['new_attempts_SDK_HTTP_logical_embedding'][key]=1;values.append(value)
        for key,value in [('new_UNKNOWN',1),('actual_frontier',4208),('new_frontier_rows',1),('canonical_total_rows',22),('new_canonical_ids',['OFFLINE-new']),('new_cash_observed_known','.001')]:
            item=copy.deepcopy(self.accounting);item[key]=value;values.append(item)
        for value in values:
            with self.subTest(value=value):
                put(self.live/'accounting.json',value)
                with self.assertRaises(ValueError):self.inspect()
        put(self.live/'accounting.json',self.accounting)

    def test_ledger_difference_even_when_counters_zero_rejects(self):
        (self.live/'trial-paid.jsonl').write_bytes(b'changed')
        with self.assertRaises(ValueError):self.inspect()

    def test_pending_phase_receipt_generic_and_mac_drift_reject(self):
        changes=[("update pipeline set status='pending'",None),
                 ('update pipeline set phase=1',None),
                 ("update pipeline set receipt='{}'",None),
                 ("update pipeline set mac='bad'",None),
                 ("update execution set status='complete'",None),
                 ('update execution set stage=1',None)]
        for query,_ in changes:
            with self.subTest(query=query):
                with self.store.connect() as db:
                    db.execute('begin immediate');db.execute(query)
                    with self.assertRaises(ValueError):
                        recovery.inspect_ready(self.store,self.root,self.prestate,db=db)
                    db.rollback()

    def test_cleanup_and_effect_edge_reject(self):
        put(self.live/'native-terminal-count.json',{'count':1,'all_cleanup_confirmed_no_live_proc':True})
        with self.assertRaises(ValueError):self.inspect()
        put(self.live/'native-terminal-count.json',{'count':0,'all_cleanup_confirmed_no_live_proc':True})
        put(self.live/'lh-g16-task314-bound-cleanup.json',{'container_absent':False,'all_owned_tasks_closed':True})
        with self.assertRaises(ValueError):self.inspect()
        put(self.live/'lh-g16-task314-bound-cleanup.json',{'container_absent':True,'all_owned_tasks_closed':True})
        (self.directory/'namespace-edge.json').write_text('{}')
        with self.assertRaises(ValueError):self.inspect()

    def test_changed_prestate_or_proof_rejects_without_archive(self):
        with self.assertRaises(ValueError):recovery.inspect_ready(self.store,self.root,'0'*64)
        proof=self.inspect();proof['old_spec_sha']='0'*64
        with self.store.connect() as db:
            db.execute('begin immediate')
            with self.assertRaises(ValueError):
                recovery.rebind_ready(self.store,self.root,self.prestate,proof,self.new_spec(),db)
            db.rollback()
            self.assertIsNone(db.execute("select name from sqlite_master where name='pipeline_recovery'").fetchone())

    def test_owned_read_connection_closed_borrowed_transaction_retained(self):
        from contextlib import contextmanager
        from unittest.mock import patch
        original = self.store.connect
        opened = []
        @contextmanager
        def tracked():
            with original() as db:
                opened.append(db)
                yield db
        with patch.object(self.store, 'connect', side_effect=tracked):
            self.inspect()
        with self.assertRaises(sqlite3.ProgrammingError):
            opened[0].execute('select 1')
        with original() as db:
            recovery.inspect_ready(self.store,self.root,self.prestate,db=db)
            self.assertEqual(db.execute('select 1').fetchone()[0],1)
    def test_active_atomic_transaction_required(self):
        proof=self.inspect()
        with self.store.connect() as db:
            with self.assertRaises(ValueError):
                recovery.rebind_ready(self.store,self.root,self.prestate,proof,self.new_spec(),db)

    def test_concurrent_current_rebind_only_one_wins(self):
        proof=self.inspect();results=[]
        def run():
            try:
                with self.store.connect() as db:
                    db.execute('begin immediate')
                    recovery.rebind_ready(self.store,self.root,self.prestate,proof,self.new_spec(),db)
                    db.commit()
                results.append('done')
            except (ValueError,sqlite3.Error):results.append('rejected')
        threads=[threading.Thread(target=run) for _ in range(2)]
        for thread in threads:thread.start()
        for thread in threads:thread.join()
        self.assertEqual(sorted(results),['done','rejected'])


class TypedPipelineRecovery(unittest.TestCase):
    def test_actual_typed_constructor_consumes_proof_and_checks_current_scope(self):
        import test_task314_authority_offline as fixtures
        import task314_pipeline as bound
        f=fixtures.DAuthority(methodName='runTest')
        self.addCleanup(f.doCleanups);f.setUp()
        store=durable.DurableReviewStore(f.root,f.exec_dir,f.host,'Task314-Parent-HOST',lambda:f.state,OPERATION)
        _,old,_=seed(f.root,store,f.state)
        proof=recovery.inspect_ready(store,f.root,digest(f.state))
        approval=bound.BoundApproval(str(f.root),file_sha(f.packet),'OFFLINE separately approved fixture',
            {role:e.fingerprint for role,e in f.evidence.items()},f.code,digest(f.state),int(time.time())+900,'1',proof)
        authority=bound.PipelineAuthority(approval,f.verifier,f.evidence,f.policies,f.old_requests,
            f.exec_dir,lambda:copy.deepcopy(f.state),lambda *args:None)
        self.assertTrue(authority.check())
        self.assertEqual(authority.next,0)
        self.assertGreater(authority.write_end,time.time())
        self.assertLess(old['physical_end'],time.time())
        with store.connect() as db:self.assertEqual(db.execute('select count(*) from pipeline_recovery').fetchone()[0],1)
        with self.assertRaises((ValueError,sqlite3.Error)):
            bound.PipelineAuthority(approval,f.verifier,f.evidence,f.policies,f.old_requests,
                f.exec_dir,lambda:copy.deepcopy(f.state),lambda *args:None)


if __name__=='__main__':unittest.main()
