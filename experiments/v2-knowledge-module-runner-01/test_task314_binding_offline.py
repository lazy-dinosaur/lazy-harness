"""Changed integration surface only. TEMP authorities are NOT actual Parent grants.
Actual zero-egress ordinary source trace lives in task314/bound*/actual-callchain.json.
"""
import copy
from dataclasses import replace
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
import threading
import time
import unittest
from unittest.mock import patch

from test_task314_authority_offline import DAuthority
import task314_pipeline as p
import task314_evidence as ev
import task314_execution as ex
import normal_source_review as nr
import source_role_contract as rc
from writer_worker import digest


class Binding(unittest.TestCase):
    setUp=DAuthority.setUp
    def authority(self, **changes):
        approval=p.BoundApproval(str(self.root),ev.file_sha(self.packet),'OFFLINE independent fixture',
                   {r:e.fingerprint for r,e in self.evidence.items()},self.code,digest(self.state),int(time.time())+900,'1')
        def delta(phase,before,after):
            a={k:v for k,v in after.items() if k!='own'};b={k:v for k,v in before.items() if k!='own'}
            if a!=b or after.get('own',0) not in (before.get('own',0),before.get('own',0)+1):raise ValueError('unplanned write set')
        args=dict(approval=approval,verifier=self.verifier,evidence=self.evidence,policies=self.policies,
                  requests=self.old_requests,directory=self.exec_dir,snapshot=lambda:copy.deepcopy(self.state),validate_delta=delta)
        args.update(changes);return p.PipelineAuthority(**args)
    def effect(self,a,phase):
        def write():self.state['own']=self.state.get('own',0)+1;return {'actual_fixture_receipt':self.state['own']}
        return a.effect(phase,write,lambda r:r)

    def test_real_phase_sequence_not_four_fake_callbacks(self):
        self.assertEqual(p.PHASES,('namespace','record','worktime','complete','route','actor','canonical'))
        import inspect
        source=inspect.getsource(p.bind_pipeline)
        for symbol in ('m.process','x.absorb','x.wd','x.pg','x.dr','x.dd','resume10.actor_for','g.BASE_PLACE','g.BASE_KIND'):
            self.assertIn(symbol,source)

    def test_no_raw_selfmint_or_missing_static_proof(self):
        with self.assertRaises(ValueError):self.authority(approval={})
        bad=self.evidence.copy();bad[nr.ROLE]=replace(bad[nr.ROLE],response={'fake':True})
        with self.assertRaises(ValueError):self.authority(evidence=bad)

    def test_actual_edge_receipt_snapshot_and_no_replay(self):
        a=self.authority();self.effect(a,'namespace')
        edge=rc.strict_json((self.exec_dir/'namespace-edge.json').read_text())
        self.assertEqual(edge['body']['after'],digest(self.state));self.assertIn('actual_fixture_receipt',edge['body']['effect'])
        with self.assertRaises(ValueError):self.effect(a,'namespace')
        with self.assertRaises((ValueError,sqlite3.IntegrityError)):self.authority()

    def test_partial_crash_pending_not_repeatable(self):
        a=self.authority()
        def crash():self.state['own']=1;raise RuntimeError('applied, receipt absent')
        with self.assertRaises(RuntimeError):a.effect('namespace',crash,lambda r:r)
        with self.assertRaises(ValueError):a.check()
        with self.assertRaises(ValueError):self.effect(a,'namespace')
        self.assertFalse((self.exec_dir/'namespace-edge.json').exists())

    def test_reconcile_only_MACed_actual_PG_state_edge(self):
        a=self.authority()
        original=a.reconcile
        with patch.object(a,'reconcile',side_effect=RuntimeError('crash after signed edge')):
            with self.assertRaises(RuntimeError):self.effect(a,'namespace')
        edge=rc.strict_json((self.exec_dir/'namespace-edge.json').read_text())
        forged=copy.deepcopy(edge);forged['body']['after']='0'*64
        with self.assertRaises(ValueError):original('namespace',forged)
        original('namespace',edge)
        with self.assertRaises(ValueError):original('namespace',edge)

    def test_concurrent_phase_reservation_CAS(self):
        a=self.authority();entered=threading.Event();finish=threading.Event();errors=[]
        def write():entered.set();finish.wait(2);self.state['own']=1;return {'applied':1}
        def first():
            try:a.effect('namespace',write,lambda r:r)
            except Exception as e:errors.append(str(e))
        thread=threading.Thread(target=first);thread.start();self.assertTrue(entered.wait(2))
        with self.assertRaises(ValueError):self.effect(a,'namespace')
        finish.set();thread.join(3);self.assertFalse(thread.is_alive());self.assertEqual(errors,[])

    def test_own_transition_does_not_revoke_NORMAL_fidelity(self):
        a=self.authority();policy=replace(self.policies[nr.ROLE],complete=lambda _:self.fail('new MODEL'))
        a.bind(policy,nr.ROLE)
        def write():
            self.state['own']=1
            receipt=nr.review(self.unit,ev.CANDIDATE,'constraint',self.source,policy)
            self.assertIs(type(receipt),ex.ExecutionReceipt);nr.require(receipt,self.unit,ev.CANDIDATE,'constraint',self.source)
            return {'own_materialization':1}
        a.effect('namespace',write,lambda r:r)
        self.assertTrue(rc.verified(nr.review(self.unit,ev.CANDIDATE,'constraint',self.source,policy)))

    def test_unplanned_catalog_transition_rejected(self):
        a=self.authority()
        def corrupt():self.state['catalog']='outside-approved-own-effect';return {}
        with self.assertRaises(ValueError):a.effect('namespace',corrupt,lambda r:r)
        with self.assertRaises(ValueError):a.check()

    def test_external_drift_before_first_effect(self):
        a=self.authority();self.state['subjects']='drift'
        with self.assertRaises(ValueError):self.effect(a,'namespace')

    def test_source_body_mismatch_rejected_after_bind(self):
        a=self.authority();policy=self.policies[nr.ROLE];a.bind(policy,nr.ROLE)
        with self.assertRaises(ValueError):nr.review(self.unit,ev.CANDIDATE+'X','constraint',self.source,policy)

    def test_frozen_CODE_drift_rejected_before_effect(self):
        a=self.authority();path=self.root/next(iter(self.code));path.write_text('drift')
        with self.assertRaises(ValueError):self.effect(a,'namespace')

    def test_readonly_final_after_write_expiry_within_physical(self):
        a=self.authority()
        for phase in p.PHASES:self.effect(a,phase)
        with patch.object(p.time,'time',return_value=a.write_end+1):
            a.final_read_check()
            with self.assertRaises(ValueError):a.check()
        with patch.object(p.time,'time',return_value=a.physical_end+1):
            with self.assertRaises(ValueError):a.final_read_check()

    def test_unknown_phase_never_calls_effect(self):
        a=self.authority()
        with self.assertRaises(ValueError):a.effect('fake',lambda:self.fail('effect'),lambda r:r)

    def test_observation_body_model_question_tamper_no_fallback(self):
        root=Path(__file__).resolve().parents[2];original=root/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/task313'
        def no_read(_):self.fail('unbound raw result')
        bank=p.ObservationBank(root,original,None,no_read)
        with self.assertRaises(p.Boundary):bank.result({'kind':'jev','body_sha':'0'*64})
        with self.assertRaises(ValueError):bank.name('domain-name',{})

    def test_unsigned_grant_cannot_dispatch(self):
        key=self.root/'host.key';key.write_bytes(b'x'*32);grant=self.root/'grant.json';grant.write_text('{"body":{},"mac":"bad"}')
        with self.assertRaises(ValueError):p.external_approval(self.root,self.packet,grant,key)

    def test_literal_raw_JSON_receipt_never_verified(self):
        a=self.authority();receipt=ex.ExecutionReceipt(a,self.evidence[nr.ROLE])
        self.assertTrue(rc.verified(receipt));self.assertFalse(rc.verified(dict(receipt)))

    def test_generic_and_bound_API_share_one_operation_primary_key(self):
        DAuthority.grant(self)
        with self.assertRaises(sqlite3.IntegrityError):self.authority()

if __name__=='__main__':unittest.main()
