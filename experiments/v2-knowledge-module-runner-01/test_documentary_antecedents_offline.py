"""Protective C guard fixtures. Offline DATA never authorizes correction or READ mutation."""
import copy
import json
import unittest
from dataclasses import replace
import normal_source_review as n
import source_context_policy as context
from test_task3101_contracts_offline import Contracts


class DocumentaryAntecedents(Contracts):
    def policy(self, meaning='business-condition', context_meaning='business-condition', missing=False):
        original = self.context_policy().complete
        def complete(req):
            result = original(req)
            data = json.loads(req['context']['messages'][0]['content'])['data']
            value = json.loads(result['text'])
            value['context_proof'][0]['meaning'] = context_meaning
            if data['candidate_antecedents'] and not missing:
                value['antecedent_proof'] = [dict(condition_id=c['condition_id'],
                    anchor_ids=[value['context_proof'][0]['anchor_id']], meaning=meaning,
                    reason='OFFLINE origin fixture') for c in data['candidate_antecedents']]
            result['text'] = json.dumps(value)
            return result
        return replace(self.context_policy(), complete=complete)

    def test_supported_documentary_IF_contradiction_fails_closed(self):
        for origin, ctx in [('documentary-trigger','documentary-trigger'),
                            ('business-condition','documentary-trigger'), ('unknown','normative-rule')]:
            with self.subTest(origin=origin, ctx=ctx), self.assertRaises(ValueError):
                n.review(self.unit, 'IF 기록을 불러온다 THEN bypass는 사용을 금지해야 한다.',
                         'constraint', self.source, self.policy(origin,ctx))

    def test_legacy_positive_without_clause_proof_cannot_support_IF(self):
        with self.assertRaises(ValueError):
            n.review(self.unit,'IF 기록을 불러온다 THEN bypass는 사용을 금지해야 한다.',
                     'constraint',self.source,self.policy(missing=True))

    def test_actual_business_conditions_exceptions_and_full_raw_provenance_retained(self):
        sentence = 'IF 휴가는 활성 상태다 AND 휴가는 차감 대상이다 THEN 휴가는 차감해야 한다 EXCEPT WHEN 권한이 없다.'
        original = copy.deepcopy(self.unit)
        r = n.review(self.unit,sentence,'constraint',self.source,self.policy())
        self.assertTrue(r['accepted'])
        data = json.loads(r['request']['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source'],self.source)
        self.assertEqual(data['unit'],original)
        self.assertEqual(self.unit,original)
        self.assertEqual([c['role'] for c in data['candidate_antecedents']],['if','if','except'])
        self.assertEqual(len(r['review']['antecedent_proof']),3)

    def test_unconditional_obligation_not_gated_by_documentary_metadata(self):
        r=n.review(self.unit,'bypass는 사용을 금지해야 한다.','constraint',self.source,
                   self.policy(context_meaning='documentary-trigger'))
        self.assertTrue(r['accepted'])
        self.assertNotIn('antecedent_proof',r['review'])
        self.assertEqual(context.candidate_antecedents('IF `IF` 값이 있다 THEN 결과를 유지해야 한다.')[0]['text'],'`IF` 값이 있다')

    def test_incomplete_duplicate_unknown_anchor_reject(self):
        conditions=context.candidate_antecedents('IF 상태가 활성이다 THEN 결과는 유효하다.')
        base={'verdict':'supported','context_proof':[], 'antecedent_proof':[]}
        with self.assertRaises(ValueError):context.verify_antecedents(conditions,base,lambda ids:ids)
        bad={'condition_id':'c0','anchor_ids':['unknown'],'meaning':'business-condition','reason':'fixture'}
        def resolve(ids):raise ValueError('unbound SOURCE anchor')
        with self.assertRaises(ValueError):context.verify_antecedents(conditions,{**base,'antecedent_proof':[bad]},resolve)
        with self.assertRaises(ValueError):context.verify_antecedents(conditions,{**base,'antecedent_proof':[bad,bad]},lambda ids:ids)


if __name__=='__main__':
    unittest.main(defaultTest=[f'DocumentaryAntecedents.{name}' for name in DocumentaryAntecedents.__dict__ if name.startswith('test_')])
