"""Task3101 offline boundary fixtures, NEVER genuine provider/business acceptance."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import source_anchor_proof as anchors
import source_role_contract as c
import normal_source_review as n
import domain_source_review as d
import durable_role_review as durable
import area_name_policy as names
import subject_contract
from test_source_role_policies_offline import Policies


class Contracts(Policies):
    def technical(self,relation='uses',**changes):
        def complete(req):
            data=json.loads(req['context']['messages'][0]['content'])['data']
            a=next(a for a in data['anchor_catalog']['entries'] if a['start']==a['end']==3)
            start=a['quote'].index('bypass')
            value={'choice':'new','existing_name':None,'proposal':{'name':'bypass','description':'Only reusable bypass component invariants, not ownership of business use sites.',
                    'concept':{'anchor_id':a['id'],'start':start,'end':start+6,'explicit_concept':True,'cohesive_scope':True,'minimal':True,'reason':'SOURCE explicitly names the reusable component'}},
                   'area_kind':'component','valid_scope':True,'catalog_coverage':[{'name':'기존','relation':relation,'reason':'Business area uses the component, not its invariant owner'}],
                   'area_scope':'Only bypass component invariants; excludes business responsibility','anchor_ids':[a['id']]}
            value.update(copy.deepcopy(changes))
            return {'ok':True,'text':json.dumps(value),'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'OFFLINE-NOT-LIVE','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        return d.DomainReviewPolicy('h','fixture','fixture',complete,d.TECHNICAL_POLICY)
    def owned(self):
        return {**self.unit,'source_owner':{'version':1,'expression':'bypass','source_ranges':[[3,3]]}}
    def test_technical_relations_not_automatic_overlap(self):
        for relation in ('not-contains','uses','reference','topic-association'):
            policy=self.technical(relation);r=d.review(self.unit,self.source,self.cat,{},policy)
            area,new=d.consume(r,self.unit,self.source,self.cat)
            self.assertTrue(new);self.assertEqual(area['source_concept'],'bypass')
            self.assertNotIn('business_area',r['review'])
            self.assertEqual(area['area_evidence']['concept_proof']['text'],'bypass')
    def test_responsibility_duplicate_and_unknown_hold(self):
        for relation in ('contains','responsibility-overlap','unclear'):
            with self.assertRaises(ValueError):d.review(self.unit,self.source,self.cat,{},self.technical(relation))
    def test_concept_unknown_hash_span_ambiguity_blanket(self):
        cat=anchors.catalog(self.unit,self.source);a=next(a for a in cat['entries'] if a['start']==a['end']==3)
        p={'anchor_id':a['id'],'start':a['quote'].index('bypass'),'end':a['quote'].index('bypass')+6,'explicit_concept':True,'cohesive_scope':True,'minimal':True,'reason':'explicit concept'}
        for change in ({'anchor_id':'unknown'},{'start':-1},{'end':999},{'explicit_concept':False},{'cohesive_scope':False},{'minimal':False}):
            with self.assertRaises(ValueError):anchors.resolve_concept(self.unit,self.source,cat,{**p,**change})
        forged=copy.deepcopy(cat);forged['source_sha256']='0'*64
        with self.assertRaises(ValueError):anchors.resolve_concept(self.unit,self.source,forged,p)
        source='bypass bypass';unit={**self.unit,'source_ranges':[[1,1]]};cat=anchors.catalog(unit,source);a=cat['entries'][0]
        for end in (6,len(source)):
            with self.assertRaises(ValueError):anchors.resolve_concept(unit,source,cat,{**p,'anchor_id':a['id'],'start':0,'end':end})
    def test_typed_homonym_both_guard_capability_and_metadata(self):
        unit=self.owned();r=d.review(unit,self.source,self.cat,{},self.technical())
        area,_=d.consume(r,unit,self.source,self.cat)
        fact={'host_id':'h','domain':'bypass','assigned_area':'bypass','subject':'bypass','identity_ref':{'host_id':'h','domain':'bypass','subject_id':'independent-UUID'}}
        self.assertTrue(any(e['code']=='E_SUBJECT_AREA' for e in subject_contract.hierarchy_errors(fact)))
        with names.technical_names(names.TechnicalNamePolicy('h'),r,unit,self.source,self.cat):
            self.assertFalse(names.admit_name(area,'bypass',unit,self.source,False))
            self.assertTrue(names.admit_name(area,'bypass',unit,self.source,True))
            self.assertEqual(subject_contract.hierarchy_errors(fact),[])
            self.assertFalse(names.allowed_fact({**fact,'identity_ref':{**fact['identity_ref'],'host_id':'other'}}))
        self.assertFalse(names.allowed_fact(fact))
        with self.assertRaises(ValueError):
            with names.technical_names({'host_id':'h'},r,unit,self.source,self.cat):pass
        with self.assertRaises(ValueError):
            with names.technical_names(names.TechnicalNamePolicy('h'),r,self.unit,self.source,self.cat):pass
    def context_policy(self,meaning='documentary-trigger',verdict='supported'):
        def complete(req):
            data=json.loads(req['context']['messages'][0]['content'])['data'];a=next(a for a in data['anchor_catalog']['entries'] if a['start']==a['end']==3)
            value={'verdict':verdict,'coverage':dict.fromkeys(n.DIMENSIONS,'preserved'),'anchor_ids':[a['id']],'reason':'actual rules and prohibition retained; loading trigger is not IF',
                   'context_proof':[{'anchor_id':a['id'],'meaning':meaning,'reason':'exact context interpretation'}]}
            return {'ok':True,'text':json.dumps(value),'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'OFFLINE-NOT-LIVE','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        return n.NormalAdmissionPolicy('h','fixture','fixture',complete,n.CONTEXT_POLICY)
    def test_context_projection_preserves_all_source_and_real_conditions(self):
        p=self.context_policy();req=n.build_request(self.unit,'bypass MUST NOT production','constraint',self.source,p)
        data=json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source'],self.source)
        system=req['context']['systemPrompt']
        for term in ('retrieval/loading','production','hospital/active/subtype/permission/exception/business-scope','Do not blanket-ignore'):
            self.assertIn(term,system)
        r=n.review(self.unit,'bypass MUST NOT production','constraint',self.source,p)
        self.assertTrue(n.require(r,self.unit,'bypass MUST NOT production','constraint',self.source))
        with self.assertRaises(ValueError):n.review(self.unit,'same','constraint',self.source,self.context_policy('unknown'))
    def test_schema_only_changes_do_not_renew_negative(self):
        p=self.context_policy(verdict='unsupported');n.review(self.unit,'same','constraint',self.source,p)
        with patch.object(n,'CONTEXT_SCHEMA','codec-only-change'):
            with self.assertRaises(ValueError):n.review(self.unit,'same','constraint',self.source,p)


class Durability(Contracts):
    def setUp(self):
        super().setUp();self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'.local').mkdir(mode=0o700)
        self.directory=self.root/'.local'/'review-private';durable.initialize(self.root,self.directory)
        self.state={'catalog':'current11','revision':18,'source':'full-current-source','policy':'current'}
    def store(self,operation='unit-op',**kwargs):
        return durable.DurableReviewStore(self.root,self.directory,'h','trusted-host-issuer',lambda:copy.deepcopy(self.state),operation,**kwargs)
    def positive(self):
        p=replace(self.context_policy(),review_store=self.store());r=n.review(self.unit,'bypass MUST NOT production','constraint',self.source,p)
        return p,r
    def test_new_format_not_legacy_and_json_never_authority(self):
        p,r=self.positive();self.assertIs(type(r),durable.DurableReceipt);self.assertNotIn('_seal',r)
        n.require(r,self.unit,'bypass MUST NOT production','constraint',self.source)
        self.assertFalse(c.verified(json.loads(json.dumps(r))))
        with self.assertRaises(ValueError):self.store().validate(dict(r),p._reviews.request,n.ROLE)
    def test_request_role_root_source_candidate_policy_catalog_revision_tamper(self):
        p,r=self.positive();req=p._reviews.request;env=r._envelope
        for role in ('read','source-owner-hypothesis-review',d.ROLE):
            with self.assertRaises(ValueError):self.store().validate(env,req,role)
        for key in ('root','host','issuer','provider','model','request_digest','payload_digest','response_digest','semantic_digest','state'):
            changed=copy.deepcopy(env);changed['body'][key]='wrong'
            with self.assertRaises(ValueError):self.store().validate(changed,req,n.ROLE)
        for key in ('catalog','revision','source','policy'):
            old=self.state[key];self.state[key]='changed'
            self.assertFalse(c.verified(r));self.state[key]=old
        for source,sentence,kind in ((self.source+'changed','bypass MUST NOT production','constraint'),(self.source,'other candidate','constraint'),(self.source,'bypass MUST NOT production','fact')):
            with self.assertRaises(ValueError):n.require(r,self.unit,sentence,kind,source)
    def test_expiry_future_missingkey_permissions_symlink_and_legacy(self):
        p,r=self.positive()
        for change in ({'issued':int(__import__('time').time())+60},{'expires':0}):
            env=copy.deepcopy(r._envelope);env['body'].update(change)
            with self.assertRaises(ValueError):self.store().validate(env,p._reviews.request,n.ROLE)
        key=self.directory/'issuer.key';key.chmod(0o644)
        with self.assertRaises(ValueError):self.store()
        key.chmod(0o600);key.unlink()
        with self.assertRaises(FileNotFoundError):self.store()
        with self.assertRaises(ValueError):durable.initialize(self.root,self.directory)
        self.assertFalse(key.exists())
    def test_persistent_negative_and_reserved_counts_schema_not_shopping(self):
        p=replace(self.context_policy(verdict='unsupported'),review_store=self.store())
        negative=n.review(self.unit,'same','constraint',self.source,p)
        self.assertIs(type(negative),c.Receipt)
        self.assertFalse(negative['accepted'])
        with self.assertRaises(ValueError):n.require(negative,self.unit,'same','constraint',self.source)
        p2=replace(self.context_policy(),review_store=self.store())
        with self.assertRaises(ValueError):n.review(self.unit,'same','constraint',self.source,p2)
        with self.store().connect() as db:self.assertEqual(db.execute('select count(*) from reviews').fetchone()[0],1)
    def test_symlink_private_store_and_key_rejected(self):
        link=self.root/'.local'/'linked-store';link.symlink_to(self.directory,target_is_directory=True)
        with self.assertRaises(ValueError):durable.DurableReviewStore(self.root,link,'h','issuer',lambda:{},'op')
        key=self.directory/'issuer.key';target=self.root/'.local'/'moved-private-key';key.rename(target);key.symlink_to(target)
        with self.assertRaises(ValueError):self.store()
    def test_atomic_concurrent_different_operation_claims(self):
        from concurrent.futures import ThreadPoolExecutor
        p,r=self.positive();env=copy.deepcopy(r._envelope);req=copy.deepcopy(p._reviews.request)
        def claim(op):
            try:self.store(op).validate(env,req,n.ROLE,consume=True);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as pool:answers=list(pool.map(claim,['concurrent-A','concurrent-B']))
        self.assertEqual(sum(answers),1)
    def test_idempotent_operation_and_other_operation_replay(self):
        p,r=self.positive();n.require(r,self.unit,'bypass MUST NOT production','constraint',self.source)
        p2=replace(self.context_policy(),complete=lambda _:self.fail('no provider retry'),review_store=self.store())
        r2=n.review(self.unit,'bypass MUST NOT production','constraint',self.source,p2)
        n.require(r2,self.unit,'bypass MUST NOT production','constraint',self.source)
        p3=replace(p2,review_store=self.store('other-operation'))
        with self.assertRaises(ValueError):n.review(self.unit,'bypass MUST NOT production','constraint',self.source,p3)
    def test_clean_separate_process_fixture_issuance_and_consumption(self):
        code='''import json,sys
from pathlib import Path
from dataclasses import replace
from test_task3101_contracts_offline import Contracts
import normal_source_review as n
import durable_role_review as dr
case=Contracts();case.setUp();root=Path(sys.argv[1]);state={'fixture':'current'}
store=dr.DurableReviewStore(root,root/'.local/review-private','h','fixture-issuer',lambda:state,'same-fixture-operation')
p=replace(case.context_policy(),review_store=store)
if sys.argv[2]!='issue':p=replace(p,complete=lambda _:(_ for _ in ()).throw(AssertionError('provider reroll')))
r=n.review(case.unit,'fixture claim','constraint',case.source,p)
if sys.argv[2]!='issue':n.require(r,case.unit,'fixture claim','constraint',case.source)
print(json.dumps({'phase':sys.argv[2],'fixture_only':True,'type':type(r).__name__}))
'''
        for mode in ('issue','consume','consume'):
            result=subprocess.run([sys.executable,'-c',code,str(self.root),mode],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(json.loads(result.stdout)['fixture_only'])
        with self.store().connect() as db:
            self.assertEqual(db.execute('select count(*) from reviews').fetchone()[0],1)
            self.assertEqual(db.execute('select operation from reviews').fetchone()[0],'same-fixture-operation')


if __name__=='__main__':unittest.main()
