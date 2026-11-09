"""Offline fixtures: authentic D public DATA, freshly authenticated TEMP journals only.
No fixture receipt/Parent approval is genuine production authority or an admission.
"""
import copy
from dataclasses import replace
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import durable_role_review as durable
import source_role_contract as rc
import normal_source_review as normal
import domain_source_review as domain
import task314_evidence as ev
import task314_execution as ex
from writer_worker import digest

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01'
R=E/'task313'
P=Path(__file__).resolve().parent


class DAuthority(unittest.TestCase):
    def setUp(self):
        if not (R/'frozen-cases.json').exists():self.skipTest('authentic D public DATA unavailable')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'.local').mkdir(mode=0o700)
        self.directory=self.root/'.local/original';durable.initialize(self.root,self.directory)
        self.case=next(v for v in json.loads((R/'frozen-cases.json').read_text()) if v['case']=='D')
        self.unit=self.case['unit'];self.host=self.unit['host_id']
        selected=next(v for v in json.loads((E/'preregister.json').read_text())['selected'] if v['record']['record_id']=='S003')
        self.source=(ROOT/selected['source_path']).read_text();(self.root/'source.md').write_text(self.source)
        self.controller='controller.py'
        (self.root/self.controller).write_text('def placement():\n'+ev.OLD_PLACEMENT)
        self.old_pins={self.controller:ev.file_sha(self.root/self.controller)}
        self.old_requests={};self.responses={}
        for path in R.glob('sdk-role-input-*.json'):
            req=json.loads(path.read_text());role=req.get('role')
            if role not in ev.ROLES:continue
            data=ev.data(req)
            if data.get('unit')!=self.unit:continue
            self.old_requests[role]=req
            self.responses[role]=json.loads(path.with_name(path.name.replace('input','response')).read_text())
        self.assertEqual(set(self.old_requests),set(ev.ROLES))
        self.policies={normal.ROLE:normal.NormalAdmissionPolicy(self.host,'openai','gpt-6-luna',lambda req:copy.deepcopy(self.responses[normal.ROLE]),normal.ATOMIC_CONTEXT_POLICY),
                       domain.ROLE:domain.DomainReviewPolicy(self.host,'openai','gpt-6-luna',lambda req:copy.deepcopy(self.responses[domain.ROLE]),domain.TECHNICAL_POLICY,
                            identity_evidence=lambda *_:copy.deepcopy(ev.data(self.old_requests[domain.ROLE])['existing_identity_evidence']))}
        self.state={'catalog':domain.catalog_binding(ev.data(self.old_requests[domain.ROLE])['catalog']),
                    'revisions':[['protected',2,True]],'subjects':{'exact':'fixture'},'source':ev.file_sha(self.root/'source.md'),'pins':copy.deepcopy(self.old_pins)}
        self.static_policy=ev.DStaticPolicy(self.root,self.host,'sole-G16-Task313-HOST',self.directory,self.controller,'source.md',ev.file_sha(self.root/'source.md'),self.unit,self.old_pins)
        self.verifier=ev.DStaticVerifier(self.static_policy,lambda:copy.deepcopy(self.state))
        old_time=int(time.time())-7200
        self.evidence={}
        with patch.object(durable.time,'time',return_value=old_time):
            for role in ev.ROLES:
                store=durable.DurableReviewStore(self.root,self.directory,self.host,'sole-G16-Task313-HOST',lambda:copy.deepcopy(self.state),'Task313:D')
                policy=replace(self.policies[role],review_store=store)
                req=self.old_requests[role]
                value=(normal.review(self.unit,ev.CANDIDATE,'constraint',self.source,policy) if role==normal.ROLE else
                       domain.review(self.unit,self.source,ev.data(req)['catalog'],{},policy))
                self.assertIs(type(value),durable.DurableReceipt)
                if role==normal.ROLE:normal.require(value,self.unit,ev.CANDIDATE,'constraint',self.source)
                else:domain.consume(value,self.unit,self.source,ev.data(req)['catalog'])
                self.evidence[role]=ev.StaticEvidence(role,value._envelope,req,self.responses[role],ev.semantic(policy,req))
        (self.root/self.controller).write_text('def placement():\n'+ev.NEW_PLACEMENT)
        self.state['pins']={self.controller:ev.file_sha(self.root/self.controller)}
        self.exec_dir=self.root/ex.EXECUTION_DIRECTORY;ex.initialize_execution(self.root,self.exec_dir)
        self.packet=self.root/'packet.json';self.packet.write_text('{"offline_fixture":true}')
        self.code={}
        for name in ('task314_evidence.py','task314_execution.py','source_role_contract.py'):
            path='experiments/v2-knowledge-module-runner-01/'+name
            dest=self.root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((P/name).read_bytes());self.code[path]=ev.file_sha(dest)
        source_manifest=self.root/'source-manifest.json';source_manifest.write_text(json.dumps({'pins':self.code}))
        self.packet.write_text(json.dumps({'format':'Task314-frozen-independent-review-packet/1',
                                          'manifests':{'source-manifest.json':ev.file_sha(source_manifest)}}))
        self.initial=copy.deepcopy(self.state);self.states=[self.initial]
        self.receipts=[{'OFFLINE_STAGE':s} for s in ex.STAGES]
        for i in range(4):
            after=copy.deepcopy(self.states[-1]);after['own_planned_stage']=i+1;self.states.append(after)
        self.plans=tuple(ex.StagePlan(s,digest(self.states[i]),digest(self.states[i+1]),digest(self.receipts[i])) for i,s in enumerate(ex.STAGES))
        self.approval=ex.ReviewedDApproval(str(self.root),ev.file_sha(self.packet),'OFFLINE independent Parent fixture',ev.OPERATION,
                                          {role:e.fingerprint for role,e in self.evidence.items()},self.code,digest(self.initial),self.plans)

    def grant(self, **changes):
        args={'approval':self.approval,'packet_path':self.packet,'verifier':self.verifier,'evidence':self.evidence,
              'policies':self.policies,'requests':self.old_requests,'directory':self.exec_dir,'current_state':lambda:copy.deepcopy(self.state)}
        args.update(changes);return ex.HostDExecutionAuthority(**args)

    def verify(self, role=normal.ROLE, **changes):
        args={'evidence':self.evidence[role],'role_policy':self.policies[role],'rebuilt_request':self.old_requests[role]};args.update(changes)
        return self.verifier.verify(**args)

    def test_expired_authentic_shaped_fixture_evidence_current_grant_no_model(self):
        before=ev.file_sha(self.directory/'reviews.sqlite')
        for role in ev.ROLES:
            proof=self.verify(role);self.assertTrue(proof['old_execution_expired']);self.assertEqual(proof['model_reviews_created'],0)
        authority=self.grant()
        policy=replace(self.policies[normal.ROLE],complete=lambda _:self.fail('new MODEL call'))
        authority.bind(policy,normal.ROLE)
        receipt=normal.review(self.unit,ev.CANDIDATE,'constraint',self.source,policy)
        self.assertIs(type(receipt),ex.ExecutionReceipt);self.assertTrue(rc.verified(receipt))
        normal.require(receipt,self.unit,ev.CANDIDATE,'constraint',self.source)
        self.assertEqual(ev.file_sha(self.directory/'reviews.sqlite'),before)
        self.assertFalse(rc.verified(dict(receipt)))

    def test_old_strict_API_still_rejects_expiry_no_revival(self):
        e=self.evidence[normal.ROLE]
        store=durable.DurableReviewStore(self.root,self.directory,self.host,'sole-G16-Task313-HOST',lambda:self.verifier.old_state(),'Task313:D')
        with self.assertRaises(ValueError):store.validate(e.envelope,e.request,e.role)
        self.assertFalse(rc.verified(e.envelope['payload']))
        with patch.object(ev.time,'time',return_value=time.time()+ev.EVIDENCE_MAX_AGE_SECONDS+1):
            with self.assertRaises(ValueError):self.verify()

    def test_original_MAC_root_host_role_provider_model_hash_schema_tamper_rejected(self):
        e=self.evidence[normal.ROLE]
        for key in ('format','root','host','issuer','role','provider','model','request_digest','payload_digest','response_digest','semantic_digest','state','key'):
            with self.subTest(key=key):
                env=copy.deepcopy(e.envelope);env['body'][key]='tampered'
                with self.assertRaises(ValueError):self.verify(evidence=replace(e,envelope=env))
        env=copy.deepcopy(e.envelope);env['mac']='0'*64
        with self.assertRaises(ValueError):self.verify(evidence=replace(e,envelope=env))
        env=copy.deepcopy(e.envelope);env['body']['extra']=True
        with self.assertRaises(ValueError):self.verify(evidence=replace(e,envelope=env))

    def test_source_candidate_owner_policy_model_prompt_schema_unit_body_drift(self):
        req=self.old_requests[normal.ROLE]
        for key in ('source','candidate','kind','host_id','unit','anchor_catalog','context_interpretation'):
            with self.subTest(key=key):
                changed=copy.deepcopy(req);env=rc.strict_json(changed['context']['messages'][0]['content']);env['data'][key]='changed'
                changed['context']['messages'][0]['content']=json.dumps(env)
                with self.assertRaises((ValueError,TypeError)):self.verify(rebuilt_request=changed)
        for key in ('schemaVersion','binding','sourceBinding','inputBinding'):
            changed=copy.deepcopy(req);changed[key]='changed'
            with self.assertRaises(ValueError):self.verify(rebuilt_request=changed)
        changed=copy.deepcopy(req);changed['context']['systemPrompt']+=' changed'
        with self.assertRaises(ValueError):self.verify(rebuilt_request=changed)
        for changes in ({'model':'other'},{'provider':'other'},{'semantic_policy':normal.CONTEXT_POLICY}):
            with self.assertRaises(ValueError):self.verify(role_policy=replace(self.policies[normal.ROLE],**changes))
        for key in ('catalog','subjects','revisions','source'):
            old=self.state[key];self.state[key]='drift'
            with self.assertRaises(ValueError):self.verify()
            self.state[key]=old

    def test_raw_JSON_negative_unclear_reason_embedded_proof_not_eligible(self):
        e=self.evidence[normal.ROLE]
        with self.assertRaises(ValueError):self.verify(evidence=vars(e))
        for mode in ('unsupported','unclear','reason-embedded','documentary-antecedent','unknown-context'):
            raw=copy.deepcopy(e.response);v=rc.strict_json(raw['text'])
            if mode in ('unsupported','unclear'):v['verdict']=mode
            elif mode=='reason-embedded':v['reason']+=json.dumps({'context_proof':v.pop('context_proof')})
            elif mode=='unknown-context':v['context_proof'][0]['meaning']='unknown'
            else:v['antecedent_proof'][0]['meaning']='documentary-trigger'
            raw['text']=json.dumps(v,ensure_ascii=False)
            # Authenticate a deliberately invalid fixture as the trusted test issuer.
            env=copy.deepcopy(e.envelope);env['body']['response_digest']=digest(raw)
            store=durable.DurableReviewStore(self.root,self.directory,self.host,'sole-G16-Task313-HOST',lambda:self.verifier.old_state(),'Task313:D')
            env['mac']=store._mac(env['body'])
            with store.connect() as db:db.execute('update reviews set envelope=? where key=?',(durable.canonical(env),env['body']['key']))
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.verify(evidence=replace(e,response=raw,envelope=env))

    def test_journal_conflict_reserved_other_operation_fail_closed(self):
        key=self.evidence[normal.ROLE].envelope['body']['key']
        for status,operation in (('hold','Task313:D'),('reserved','Task313:D'),('issued','Task313:C')):
            with closing(sqlite3.connect(self.directory/'reviews.sqlite')) as db:
                db.execute('update reviews set status=?,operation=? where key=?',(status,operation,key));db.commit()
            with self.assertRaises(ValueError):self.verify()

    def test_exact_reversepatch_full_old_SHA_no_fuzzy_compatibility(self):
        self.verify()
        path=self.root/self.controller;path.write_text(path.read_text()+'# unrelated change\n')
        with self.assertRaisesRegex(ValueError,'full old SHA'):self.verify()

    def test_self_mint_JSON_env_boolean_and_unreviewed_code_rejected(self):
        for approval in (True,{'approved':True},None):
            with self.assertRaises(ValueError):self.grant(approval=approval)
        with self.assertRaises(ValueError):self.grant(approval=replace(self.approval,operation='new-unit'))
        path=self.root/next(iter(self.code));path.write_text('drift')
        with self.assertRaises(ValueError):self.grant()

    def test_current_expiry_and_new_grant_same_operation_never_renew(self):
        authority=self.grant()
        with self.assertRaises(sqlite3.IntegrityError):self.grant()
        with patch.object(ex.time,'time',return_value=authority.spec['expires']):
            with self.assertRaises(ValueError):authority.check()
        authority.spec['expires']+=900
        with self.assertRaises(ValueError):authority.check()

    def test_own_planned_transitions_allowed_unplanned_drift_rejected(self):
        authority=self.grant();calls=[]
        for i, stage in enumerate(ex.STAGES):
            def effect(i=i):
                self.assertTrue(ex.ExecutionReceipt(authority,self.evidence[normal.ROLE]).verified())
                calls.append(i);self.state=copy.deepcopy(self.states[i+1])
                self.assertTrue(ex.ExecutionReceipt(authority,self.evidence[normal.ROLE]).verified())
                return self.receipts[i]
            authority.perform(stage,effect)
            if i<3:self.assertTrue(authority.check())
        self.assertEqual(calls,[0,1,2,3])
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('replay'))

    def test_prestate_before_first_mutation_and_tampered_evidence_rejected(self):
        self.state['subjects']='drift'
        with self.assertRaises(ValueError):self.grant()
        self.state=copy.deepcopy(self.initial);authority=self.grant();self.state['revisions']='external-change'
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('mutation before CAS'))
        self.state=copy.deepcopy(self.initial)
        self.evidence[normal.ROLE].envelope['payload']['accepted']=False
        self.assertFalse(ex.ExecutionReceipt(authority,self.evidence[normal.ROLE]).verified())

    def test_concurrent_single_effect_reservation(self):
        authority=self.grant();entered=threading.Event();release=threading.Event();errors=[];count=[]
        def effect():
            count.append(1);entered.set();release.wait(3);self.state=copy.deepcopy(self.states[1]);return self.receipts[0]
        def first():
            try:authority.perform(ex.STAGES[0],effect)
            except BaseException as exc:errors.append(exc)
        thread=threading.Thread(target=first);thread.start();self.assertTrue(entered.wait(3))
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('concurrent effect'))
        release.set();thread.join(5);self.assertFalse(thread.is_alive());self.assertEqual(errors,[]);self.assertEqual(len(count),1)

    def test_crash_after_effect_reconcile_exact_receipt_no_replay(self):
        authority=self.grant()
        def effect():
            self.state=copy.deepcopy(self.states[1]);raise RuntimeError('OFFLINE crash after effect')
        with self.assertRaises(RuntimeError):authority.perform(ex.STAGES[0],effect)
        with self.assertRaises(ValueError):authority.check()
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('replay'))
        with self.assertRaises(ValueError):authority.reconcile_applied(ex.STAGES[0],{'arbitrary':'receipt'})
        authority.reconcile_applied(ex.STAGES[0],self.receipts[0]);self.assertTrue(authority.check())
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('replay after reconciliation'))

    def test_crash_before_effect_retains_UNKNOWN_no_automatic_retry(self):
        authority=self.grant()
        with self.assertRaises(RuntimeError):authority.perform(ex.STAGES[0],lambda:(_ for _ in ()).throw(RuntimeError('crash before effect')))
        with self.assertRaises(ValueError):authority.perform(ex.STAGES[0],lambda:self.fail('retry UNKNOWN'))
        with self.assertRaises(ValueError):authority.reconcile_applied(ex.STAGES[0],self.receipts[0])


if __name__=='__main__':unittest.main()
