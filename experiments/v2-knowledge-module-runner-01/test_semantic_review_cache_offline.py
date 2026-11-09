"""Offline anti-shopping and shared anchor protocol guards, not semantic acceptance."""
import copy,json,unittest
from unittest.mock import patch
import source_role_contract as c
import normal_source_review as n
import domain_source_review as d
from test_source_role_policies_offline import Policies

class ReviewCache(Policies):
    def policy(self, values):
        count=[]
        def complete(req):
            count.append(req)
            v=copy.deepcopy(values[min(len(count)-1,len(values)-1)])
            data=json.loads(req['context']['messages'][0]['content'])['data']
            if isinstance(v,dict):
                v['anchor_ids']=[a['id'] for a in data['anchor_catalog']['entries'] if a['start']==a['end']==3]
            return {'ok':True,'text':json.dumps(v) if isinstance(v,dict) else v,'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'UNIT','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        return n.NormalAdmissionPolicy('h','fixture','fixture',complete),count
    def verdict(self, label):
        return {'verdict':label,'coverage':dict.fromkeys(n.DIMENSIONS,'preserved'),'reason':'fixture source review'}
    def test_unsupported_then_supported_one_call_no_authority(self):
        policy,calls=self.policy([self.verdict('unsupported'),self.verdict('supported')])
        for _ in range(2):
            receipt=n.review(self.unit,'same candidate','constraint',self.source,policy)
            with self.assertRaises(ValueError):n.require(receipt,self.unit,'same candidate','constraint',self.source)
        self.assertEqual(len(calls),1)
    def test_material_change_distinct_review(self):
        policy,calls=self.policy([self.verdict('unsupported'),self.verdict('supported')])
        self.assertFalse(n.review(self.unit,'positive reuse','constraint',self.source,policy)['accepted'])
        self.assertTrue(n.review(self.unit,'must not reuse','constraint',self.source,policy)['accepted'])
        self.assertEqual(len(calls),2)
    def test_schema_only_and_runtime_uuid_do_not_clear_rejection(self):
        policy,calls=self.policy([self.verdict('unsupported'),self.verdict('supported')])
        n.review(self.unit,'same','constraint',self.source,policy)
        with patch.object(n,'SCHEMA_VERSION','protocol-only/999'):
            with self.assertRaisesRegex(ValueError,'prior semantic review'):n.review(self.unit,'same','constraint',self.source,policy)
        with self.assertRaisesRegex(ValueError,'prior semantic review'):n.review({**self.unit,'unit_id':'new transport uuid'},'same','constraint',self.source,policy)
        self.assertEqual(len(calls),1)
    def test_malformed_retained_no_retry_or_serialized_authority(self):
        policy,calls=self.policy(['{malformed',self.verdict('supported')])
        for _ in range(2):
            with self.assertRaises(ValueError):n.review(self.unit,'same','constraint',self.source,policy)
        self.assertEqual(len(calls),1)
        self.assertEqual(next(iter(policy._reviews._entries.values()))['raw_response']['text'],'{malformed')
    def test_domain_atomic_parent_coordinates_not_fabricated_support(self):
        child=self.decomposition()['children'][0]
        policy=self.domain(anchors=c.anchors(self.source,[[2,2]]))
        r=d.review(child,self.source,self.cat,{},policy)
        self.assertEqual(r['review']['anchors'],c.anchors(self.source,[[2,2]]))
        self.assertNotIn(c.anchors(self.source,[[3,3]])[0],r['review']['anchors'])
        with self.assertRaises(ValueError):d.consume(json.loads(json.dumps(r)),child,self.source,self.cat)
    def test_domain_hold_not_rerolled(self):
        p=self.domain('hold',proposal=None,business_area=False)
        for _ in range(2):
            r=d.review(self.unit,self.source,self.cat,{},p)
            with self.assertRaises(ValueError):d.consume(r,self.unit,self.source,self.cat)
        self.assertEqual(len(self.calls),1)
    def test_role_unknown_ids_reject(self):
        for run in (lambda:n.review(self.unit,'claim','constraint',self.source,self.normal(anchors=[{'start':3,'end':3,'quote':'invented'}])),lambda:d.review(self.unit,self.source,self.cat,{},self.domain(anchors=[{'start':3,'end':3,'quote':'invented'}]))):
            with self.assertRaises(ValueError):run()

if __name__=='__main__':unittest.main()
