"""Offline Task321 authority/admission regressions; no real native request or authority."""
from __future__ import annotations
import hashlib
import hmac
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
import task321_readonly_closeout as ro


class ReadOnlyGrant(unittest.TestCase):
    def setUp(self):
        self.key=os.memfd_create('task321-test-key');os.write(self.key,b'k'*32)
        self.now=int(time.time())
        self.body={'purpose':ro.PURPOSE,'target_root':'/host/root','old_operation':'Task314:D:'+'a'*64,
            'old_packet_sha':'b'*64,'old_final_snapshot':'c'*64,'canonical_id':'1b82a9ce-5b28-4e2a-8e80-efecf4e56fc7',
            'current_packet_sha':'d'*64,'current_code_pins':{'x.py':'e'*64},'current_data_pins':{'dump':'f'*64},
            'financial_prefix_sha':'1'*64,'financial_prefix_rows':4447,'caps':ro.READ_CAPS.copy(),
            'reviewer':'independent-parent','issued':self.now,'expires':self.now+3600}
        self.envelope=self.sign(self.body)
    def tearDown(self): os.close(self.key)
    def sign(self,body): return {'body':body,'mac':hmac.new(b'k'*32,ro.canonical(body).encode(),hashlib.sha256).hexdigest()}
    def approval(self,**kwargs): return ro.verify_external_grant(self.envelope,self.key,self.body,now=self.now,**kwargs)

    def test_external_signature_and_exact_packet_fields(self):
        ap=self.approval();self.assertEqual(ap.purpose,ro.PURPOSE)
        for field,bad in [('purpose','business'),('target_root','/other'),('current_packet_sha','0'*64),('old_final_snapshot','0'*64)]:
            changed=dict(self.body);changed[field]=bad
            with self.assertRaises(ValueError):ro.verify_external_grant(self.envelope,self.key,changed,now=self.now)
        forged=dict(self.envelope);forged['mac']='0'*64
        with self.assertRaises(ValueError):ro.verify_external_grant(forged,self.key,self.body,now=self.now)

    def test_signature_expiry_caps_purpose_and_new_unknown_are_closed(self):
        for field,bad in [('caps',{**ro.READ_CAPS,'jev_http':130}),('expires',self.now+3601),
            ('issued',self.now-3601),('financial_prefix_rows',4446),('reviewer','')]:
            body=dict(self.body);body[field]=bad
            with self.assertRaises(ValueError):ro.verify_external_grant(self.sign(body),self.key,body,now=self.now)
        scope=ro.ReadOnlyScope(self.approval())
        scope.unknown=True
        with self.assertRaisesRegex(ValueError,'UNKNOWN'):scope.admit_read(purpose=ro.PURPOSE,now=self.now)

    def test_scope_is_not_business_pipeline_authority_and_deadline_is_bounded(self):
        scope=ro.ReadOnlyScope(self.approval())
        for name in ('perform','effect','rebind','reconcile','write','renew','bind_pipeline'):
            self.assertFalse(hasattr(scope,name))
        for purpose in ('business','task314-write'):
            with self.assertRaises(ValueError):scope.admit_read(purpose=purpose,now=self.now)
        with self.assertRaises(ValueError):scope.final_read_check(now=self.now+3600)

    def test_cumulative_http_allowance_across_calls_and_no_counter_reset(self):
        scope=ro.ReadOnlyScope(self.approval())
        def one_http(): scope.account({'jev_http':1,'logical':2}); return None
        for _ in range(130):scope.request(one_http)
        self.assertEqual(scope.counters['jev_http'],248) # saved baseline118 + new130
        self.assertEqual(scope.counters['logical'],512) # saved baseline252 + new260
        with self.assertRaisesRegex(ValueError,'HTTP'):
            scope.request(one_http)
        scope.counters['jev_http'] -= 1
        with self.assertRaisesRegex(ValueError,'reset/backward'):
            scope.admit_read(purpose=ro.PURPOSE)

    def test_global_caps_and_no_sdk_or_embedding_expansion(self):
        scope=ro.ReadOnlyScope(self.approval())
        scope.account({'jev_http':130,'logical':648,'embedding_post':6,'embedding_inputs':121})
        self.assertEqual(scope.counters,{'sdk':0,'jev_http':248,'logical':900,'embedding_post':8,'embedding_inputs':128})
        for delta in ({'jev_http':1},{'logical':1},{'embedding_post':1},{'embedding_inputs':1},{'sdk':1}):
            with self.assertRaises(ValueError):scope.account(delta)

    def test_actual_admission_checks_mutable_snapshot_pins_and_zero_callback_on_drift(self):
        state={'snapshot':'right','source':'pinned'};calls=[]
        scope=ro.ReadOnlyScope(self.approval(),pin_check=lambda: (_ for _ in ()).throw(ValueError('pin drift')) if state['source']!='pinned' else None,
            snapshot_check=lambda:state['snapshot'],expected_snapshot='right')
        def callback():calls.append('request');scope.account({'jev_http':1,'logical':1});return 'response'
        self.assertEqual(scope.request(callback),'response');self.assertEqual(len(calls),1)
        state['snapshot']='drift'
        with self.assertRaisesRegex(ValueError,'snapshot drift'):scope.request(callback)
        self.assertEqual(len(calls),1)
        state.update(snapshot='right',source='drift')
        with self.assertRaisesRegex(ValueError,'pin drift'):scope.request(callback)
        self.assertEqual(len(calls),1)

    def test_transport_unknown_is_once_and_never_retried(self):
        scope=ro.ReadOnlyScope(self.approval());calls=[]
        def fail():calls.append(1);raise TimeoutError('ambiguous')
        with self.assertRaises(TimeoutError):scope.request(fail)
        with self.assertRaisesRegex(ValueError,'UNKNOWN'):scope.request(fail)
        self.assertEqual(calls,[1])

    def test_once_directory_and_concurrent_replay(self):
        approval=self.approval()
        with tempfile.TemporaryDirectory() as td:
            ro.reserve_once(Path(td)/'once',approval)
            with self.assertRaises(FileExistsError):ro.reserve_once(Path(td)/'once',approval)
            results=[]
            def reserve():
                try:ro.reserve_once(Path(td)/'race',approval);results.append('won')
                except (FileExistsError,OSError):results.append('lost')
            threads=[threading.Thread(target=reserve) for _ in range(2)]
            [t.start() for t in threads];[t.join() for t in threads]
            self.assertEqual(sorted(results),['lost','won'])

    def test_old_real_generic_bound_pipeline_schema_and_pipeline_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);dbpath=root/'journal.sqlite';packet=root/'packet';packet.write_bytes(b'old packet')
            now=self.now;op=self.body['old_operation'];key=b'z'*32
            spec={'operation':op,'packet':hashlib.sha256(b'old packet').hexdigest(),'prestate':'a'*64,
                'physical_end':now-1,'write_end':now-10,'generation':'g','started':now-100}
            mac=hmac.new(key,ro.canonical(spec).encode(),hashlib.sha256).hexdigest()
            receipt_body={'phase':'canonical','after':'b'*64,'receipt':'final'}
            receipt={'body':receipt_body,'mac':hmac.new(key,ro.canonical(receipt_body).encode(),hashlib.sha256).hexdigest()}
            db=sqlite3.connect(dbpath)
            db.execute('create table pipeline(operation text,spec text,mac text,status text,phase int,state text,receipt text)')
            db.execute('create table execution(operation text,spec text,mac text,stage int,status text,state text,receipt text)')
            db.execute('create table pipeline_complete_recovery(operation text,archive text,mac text)')
            db.execute('create table pipeline_rollback_recovery(operation text,archive text,mac text)')
            db.execute('insert into pipeline values(?,?,?,?,?,?,?)',(op,ro.canonical(spec),mac,'complete',7,'b'*64,json.dumps(receipt)))
            db.execute('insert into execution values(?,?,?,?,?,?,?)',(op,ro.canonical(spec),mac,0,'bound-pipeline','a'*64,None))
            archive={'operation':op,'old_status':'archived'};am=hmac.new(key,ro.canonical(archive).encode(),hashlib.sha256).hexdigest()
            for table in ('pipeline_complete_recovery','pipeline_rollback_recovery'):
                db.execute('insert into '+table+' values(?,?,?)',(op,ro.canonical(archive),am))
            db.commit();db.close()
            edge_dir=root/'edges';edge_dir.mkdir();previous='a'*64
            for phase,after in zip(('complete','route','actor','canonical'),('c'*64,'d'*64,'e'*64,'b'*64)):
                body={'operation':op,'phase':phase,'before':previous,'after':after,'effect':{'fixture':True}}
                edge={'body':body,'mac':hmac.new(key,ro.canonical(body).encode(),hashlib.sha256).hexdigest()}
                (edge_dir/f'g-{phase}-edge.json').write_text(json.dumps(edge));previous=after
            before=dbpath.read_bytes()
            archives={'pipeline_complete_recovery':root,'pipeline_rollback_recovery':root,'_edge_dir':edge_dir}
            guard=root/'guard';guard.write_bytes(b'fresh code')
            data=root/'data';data.write_bytes(b'fresh data')
            kwargs=dict(operation=op,expected_snapshot='b'*64,packet_path=packet,code_pins={str(guard):ro.sha_file(guard)},data_pins={str(data):ro.sha_file(data)},archive_paths=archives,now=now)
            result=ro.verify_old_journal(dbpath,key,**kwargs)
            self.assertTrue(result['old_mac_valid'] and result['generic_mac_valid'] and result['old_expired'])
            self.assertEqual(len(result['final_edges']),4);self.assertEqual(before,dbpath.read_bytes())
            for p in (guard,data):
                saved=p.read_bytes();p.write_bytes(b'drift')
                with self.assertRaisesRegex(ValueError,'pin drift'):ro.verify_old_journal(dbpath,key,**kwargs)
                p.unlink()
                with self.assertRaises(FileNotFoundError):ro.verify_old_journal(dbpath,key,**kwargs)
                p.write_bytes(saved)
            with self.assertRaisesRegex(ValueError,'nonempty'):
                ro.verify_old_journal(dbpath,key,**{**kwargs,'code_pins':{},'data_pins':{}})
            bad_receipt={**receipt,'mac':'0'*64}
            db=sqlite3.connect(dbpath);db.execute('update pipeline set receipt=?',(json.dumps(bad_receipt),));db.commit();db.close()
            with self.assertRaisesRegex(ValueError,'receipt'):ro.verify_old_journal(dbpath,key,**kwargs)
            db=sqlite3.connect(dbpath);db.execute('update pipeline set receipt=?',(json.dumps(receipt),));db.commit();db.close()
            db=sqlite3.connect(dbpath);db.execute("update execution set status='complete'");db.commit();db.close()
            with self.assertRaisesRegex(ValueError,'generic'):
                ro.verify_old_journal(dbpath,key,**kwargs)
            db=sqlite3.connect(dbpath);db.execute("update execution set status='bound-pipeline'");db.execute("update pipeline_complete_recovery set mac='bad'");db.commit();db.close()
            with self.assertRaisesRegex(ValueError,'archive MAC'):
                ro.verify_old_journal(dbpath,key,**kwargs)
            db=sqlite3.connect(dbpath);db.execute('update pipeline_complete_recovery set mac=?',(am,));db.commit();db.close()
            edge=edge_dir/'g-route-edge.json';value=json.loads(edge.read_text());value['mac']='0'*64;edge.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'edge chain'):
                ro.verify_old_journal(dbpath,key,**kwargs)

    def test_pin_exclusion_cannot_silently_drop_authenticated_old_pin(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);p=root/'p';p.write_text('data');digest=ro.sha_file(p)
            packet={'source-manifest.json':{'pins':{'p':digest}}}
            self.assertTrue(ro.verify_pin_sets(root,packet)['pins_valid'])
            result=ro.verify_pin_sets(root,packet,excluded_paths=('p',))
            self.assertFalse(result['pins_valid']);self.assertIn('p',result['missing'])

if __name__=='__main__':unittest.main()
