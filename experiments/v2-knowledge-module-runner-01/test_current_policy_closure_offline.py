"""Approved C/atomic projection binding; fixtures never confer live authority."""
import copy,json,unittest
from dataclasses import replace
from unittest.mock import patch
import normal_source_review as n
from test_source_role_policies_offline import Policies

class CurrentPolicy(Policies):
    def test_actual_child_projection_preserves_raw_source_and_hypotheses(self):
        child=self.decomposition()['children'][0]
        p=n.NormalAdmissionPolicy('h','fixture','fixture',lambda _:None,n.ATOMIC_CONTEXT_POLICY)
        req=n.build_request(child,'candidate','constraint',self.source,p)
        data=json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source'],self.source)
        self.assertEqual(data['unit'],child)
        self.assertEqual(data['atomic_review_contract']['review_subject'],child['atomic_child']['claim'])
        self.assertIn('ALL required children',data['atomic_review_contract']['parent_completeness'])
        self.assertIn('not whether this one child covers every parent consequence',req['context']['systemPrompt'])
        self.assertEqual(data['context_interpretation']['semantic_policy'],n.CONTEXT_POLICY)
    def test_policy_identity_not_protocol_label_controls_attempt(self):
        child=self.decomposition()['children'][0];calls=[]
        def complete(req):
            calls.append(req);data=json.loads(req['context']['messages'][0]['content'])['data'];a=data['anchor_catalog']['entries'][0]['id']
            v={'verdict':'unsupported','coverage':dict.fromkeys(n.DIMENSIONS,'preserved'),'anchor_ids':[a],'reason':'fixture immutable negative'}
            if 'context_interpretation' in data:v['context_proof']=[{'anchor_id':a,'meaning':'normative-rule','reason':'fixture'}]
            return {'ok':True,'text':json.dumps(v),'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'UNIT','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        old=n.NormalAdmissionPolicy('h','fixture','fixture',complete)
        contextual=replace(old,semantic_policy=n.CONTEXT_POLICY);atomic=replace(old,semantic_policy=n.ATOMIC_CONTEXT_POLICY)
        # One same-owned journal: no deletion, reset, or positive import.
        object.__setattr__(contextual,'_reviews',old._reviews);object.__setattr__(atomic,'_reviews',old._reviews)
        for p in (old,contextual,atomic):self.assertFalse(n.review(child,'same','constraint',self.source,p)['accepted'])
        self.assertEqual(len(calls),3)
        with patch.object(n,'CONTEXT_SCHEMA','protocol-only/999'):
            with self.assertRaisesRegex(ValueError,'prior semantic review'):n.review(child,'same','constraint',self.source,atomic)
        self.assertEqual(len(calls),3)
        self.assertFalse(n.review(child,'same','constraint',self.source,atomic)['accepted'])
    def test_nonchild_cannot_opt_into_child_projection(self):
        p=n.NormalAdmissionPolicy('h','fixture','fixture',lambda _:None,n.ATOMIC_CONTEXT_POLICY)
        with self.assertRaisesRegex(ValueError,'atomic child'):n.build_request(self.unit,'x','constraint',self.source,p)

if __name__=='__main__':unittest.main()
