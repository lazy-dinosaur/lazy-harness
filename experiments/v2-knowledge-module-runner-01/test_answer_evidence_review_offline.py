"""Deterministic review safety contracts; actual accuracy is a separate frozen run."""
import copy
import unittest
from unittest.mock import patch
import answer_evidence as ae
import answer_evidence_review as rv
import worker_tools as wt
from test_answer_evidence_offline import row


def proof(pool):
    return [{**copy.deepcopy(r), 'revision': 1, 'originals': [{'quote': 'canonical', 'locator': 'test-only',
              'context': 'canonical', 'fingerprint': 'test-only-fingerprint'}]} for r in pool]


def answers(verdict='support', anchor='s0', check='grounded'):
    return {k: {'type': 'choice', 'choice': v} for k,v in [('m0', verdict), ('anchor', anchor), ('check', check)]}


class DisagreementReview(unittest.TestCase):
    def run_flow(self, pair='support', verdict='insufficient', reply=None, prove=proof):
        sent = []
        def request(body):
            sent.append(copy.deepcopy(body))
            if 'cases' in body['state']: return {'m0': {'type':'choice','choice':pair}}
            if 'sets' in body['state']: return {'m0': {'type':'choice','choice':verdict}}
            if isinstance(reply, Exception): raise reply
            return reply if reply is not None else answers()
        result = ae.assess_batch([{'question':'requested property?', 'pool':[row()]}], request, 'test', review_proof=prove)[0]
        return result, sent

    def test_exact_trigger_and_no_call_for_normal_or_empty(self):
        for roles, verdict, trigger in [({},'insufficient',False), ({'x':'insufficient'},'support',False),
                ({'x':'support'},'support',False), ({'x':'refute'},'refute',False),
                ({'x':'support'},'insufficient',True), ({'x':'support'},'refute',True),
                ({'x':'refute'},'support',True), ({'x':'support','y':'refute'},'support',True)]:
            self.assertEqual(rv.conflict(roles,verdict),trigger)
        result, sent = self.run_flow(verdict='support')
        self.assertEqual(len(sent),2); self.assertFalse(result['review']['triggered'])
        self.assertTrue(result['sufficient'])

    def test_review_overrides_only_with_original_anchor_preserves_prior(self):
        result, sent = self.run_flow()
        self.assertEqual(len(sent),3); self.assertEqual(len(sent[-1]['questions']),3)
        self.assertEqual(result['set_verdict'],'insufficient')
        self.assertEqual(result['status'],'supported'); self.assertEqual(result['source_ids'],['x'])
        self.assertEqual(result['review']['reason_code'],'validated_review_anchor')
        self.assertEqual(result['citations'],[{'id':'x','source':row()['source']}])
        self.assertIn('fallible DATA',str(sent[-1])); self.assertNotIn('expected',str(sent[-1]))

    def test_prior_labels_cannot_force_positive(self):
        for reply in [answers('insufficient','none','unclear'), answers('support','none'), answers(check='unclear'), answers('support','r0'), answers('refute','s0'),
                      answers(anchor='outside-pool'), {}, RuntimeError('unreachable')]:
            result, sent = self.run_flow(reply=reply)
            self.assertTrue(result['defer']); self.assertEqual(result['source_ids'],[])
            self.assertEqual(result['support_ids'],['x']); self.assertEqual(len(sent),3)

    def test_refutation_is_not_always_insufficient(self):
        result,_ = self.run_flow(pair='support',verdict='refute',reply=answers('refute','r0'))
        self.assertEqual(result['status'],'refuted'); self.assertEqual(result['set_verdict'],'refute')

    def test_missing_invalid_quote_id_revision_proof_never_calls(self):
        for bad in [None, lambda p: [], lambda p: [{**proof(p)[0],'id':'foreign'}],
                    lambda p: [{**proof(p)[0],'revision':None}], lambda p: [{**proof(p)[0],'originals':[]}],
                    lambda p: [{**proof(p)[0],'originals':[{'quote':'absent','context':'canonical'}]}]]:
            result,sent = self.run_flow(prove=bad)
            self.assertTrue(result['defer']); self.assertEqual(len(sent),2)

    def test_source_recheck_rejects_drift(self):
        count = [0]
        def drift(pool):
            count[0]+=1
            return proof(pool) if count[0]==1 else []
        result,_=self.run_flow(prove=drift)
        self.assertTrue(result['defer']); self.assertEqual(result['review']['reason_code'],'source_changed_during_review')

    def test_public_read_and_search_share_helper_api_safe_defer(self):
        def req(body):
            if 'cases' in body['state']: return {'m0':{'type':'choice','choice':'support'}}
            if 'sets' in body['state']: return {'m0':{'type':'choice','choice':'insufficient'}}
            raise RuntimeError('unreachable')
        with patch.object(wt.store_pg,'search',return_value=[row()]), patch.object(wt,'_answer_pool',side_effect=lambda d,h,p:p), patch.object(wt,'_answer_review_proof',side_effect=lambda d,h,p,a:proof(p)):
            result=wt.read_answer_evidence_batch('dsn','host',['q'],req,'test')[0]['answer_evidence']
        self.assertTrue(result['defer']); self.assertTrue(result['review']['attempted'])

if __name__=='__main__': unittest.main()
