"""Deterministic UNIT FIXTURES: not authentic SDK or live-PG evidence."""
import copy,json,unittest
from unittest.mock import patch
import test_semantic_correction_offline as base
import source_write_review as sw
import answer_review_adapter as read
sc,sm=base.sc,base.sm

class WriteReview(base.SemanticCorrection):
    def setup_packet(self, verdict='supported', **changes):
        self.calls=[]
        def complete(request):
            self.calls.append(request)
            env=json.loads(request['context']['messages'][0]['content'])
            value={'verdict':verdict,'premise':'grounded','identity_scope':'preserved',
                   'anchors':[{'anchor':a['anchor'],'quote':a['quote']} for a in env['data']['required_anchors']]}
            value.update(changes)
            return {'ok':True,'text':json.dumps(value),'provenance':{'provider':'fixture','model':'fixture',
                    'role':sw.ROLE,'response_id':'UNIT-NOT-LIVE','input_binding':request['inputBinding'],
                    'source_binding':request['sourceBinding']}}
        return sw.sdk_policy('host-a','fixture','fixture',complete)
    def sdk_proposal(self, policy):
        text='문은 닫힌 상태를 유지해야 한다.'
        admission=sm.review(lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else 'obligation')) for k in opts},self.unit,text,'constraint',self.source)
        provider=type('P',(),{'read_fragment':lambda _,fragment:copy.deepcopy(self.bundle)})()
        return sc.review_semantic_correction(self.row,text,'constraint',provider,
            lambda *a,**kw: self.fail('SDK selection must not fall back to numeric reviewer'),
            unit=self.unit,source=self.source,modality_admission=admission,write_review_policy=policy)
    def test_categorical_policy_uses_protected_apply_without_probability(self):
        p=self.sdk_proposal(self.setup_packet())
        self.assertNotIn('probabilities',p['evidence']['semantic_judgement'])
        self.assertEqual(self.apply(self.row,p)[0]['revision'],2)
        env=json.loads(self.calls[0]['context']['messages'][0]['content'])
        self.assertEqual(env['data']['state']['fragment']['semantic_correction']['current_identity']['kind'],'fact')
    def test_persisted_and_proposed_forms_projected_before_review(self):
        import fact_form
        self.row['private_secret'] = 'MUST-NOT-PROJECT'
        self.sdk_proposal(self.setup_packet())
        data=json.loads(self.calls[0]['context']['messages'][0]['content'])['data']
        semantic=data['state']['fragment']['semantic_correction']
        self.assertEqual(semantic['current_identity']['form'],fact_form.parse(self.row['text']))
        self.assertEqual(semantic['current_identity']['form']['kind'],'plain')
        self.assertEqual(semantic['current_identity']['form']['then'],['문은 닫힌다'])
        self.assertEqual(semantic['proposed_form'],fact_form.parse('문은 닫힌 상태를 유지해야 한다.'))
        self.assertNotIn('MUST-NOT-PROJECT',json.dumps(data))
        self.assertNotIn('version',semantic['current_identity']['form'])
    def test_unknown_or_mismatched_form_rejects_before_callback(self):
        for form in (None,{}, {'kind':'unknown','then':['문은 닫힌다']},
                     {'kind':'plain','then':['다른 내용']}):
            self.row['form']=form
            with self.assertRaisesRegex(ValueError,'persisted form'):
                self.sdk_proposal(self.setup_packet())
            self.assertEqual(self.calls,[])
    def test_source_baseline_not_wrong_predecessor_force(self):
        self.assertEqual(sw.PROMPT_VERSION,'source-write-review-prompt/2')
        for term in ('ORIGINAL SOURCE','actor-operation-target/property identity',
                     'never auto-preserve','possibly wrong predecessor',
                     'Source-supported modality/kind or claim-condition repair'):
            self.assertIn(term,sw.SYSTEM)
        self.assertNotIn('R13',sw.SYSTEM)
        self.assertNotIn('7633',sw.SYSTEM)
        self.assertFalse(sc.is_verified_correction(self.sdk_proposal(
            self.setup_packet('unsupported',identity_scope='changed'))))
    def test_unsupported_unclear_never_capability(self):
        for verdict in ('unsupported','unclear'):
            self.assertFalse(sc.is_verified_correction(self.sdk_proposal(self.setup_packet(verdict))))
    def test_wrong_anchor_identity_and_schema_rejected(self):
        for delta in ({'anchors':[{'anchor':'s0','quote':'invented'}]}, {'identity_scope':'changed'},
                      {'premise':'unclear'}, {'confidence':.99}, {'anchors':[]}):
            with self.assertRaises(ValueError):self.sdk_proposal(self.setup_packet(**delta))
    def test_read_policy_and_public_dict_rejected(self):
        for policy in (read.ReviewPolicy('host-a','fixture','fixture',lambda *a:None),
                       {'provider':'fixture','model':'fixture','scope':sw.SCOPE}):
            with self.assertRaises(ValueError):self.sdk_proposal(policy)
    def test_missing_error_wrong_provenance_no_numeric_fallback(self):
        for result in ({'ok':False}, {'ok':True,'text':'{}','provenance':{}}):
            policy=sw.sdk_policy('host-a','fixture','fixture',lambda req:result)
            with self.assertRaises(ValueError):self.sdk_proposal(policy)
    def test_default_legacy_point65_holds_and_numeric_cannot_select_sdk(self):
        self.assertFalse(sc.approved_judgement({'choice':'supported','probabilities':{'supported':.65}}))
        self.assertTrue(sc.approved_judgement({'choice':'supported','probabilities':{'supported':.90}}))
    def test_normative_default_policy_is_visible_not_lexical_retag(self):
        self.assertIn('SAME owner, property and value',sm.QUESTION)
        self.assertIn('Independently observed runtime',sm.QUESTION)
        self.assertIn('Definitions remain term',sm.QUESTION)
        for mode,kind in [('description','fact'),('obligation','constraint'),('definition','term')]:
            r=sm.review(lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else mode)) for k in opts},self.unit,'Unit fixture',kind,self.source)
            self.assertTrue(sm.require(r,self.unit,'Unit fixture',kind,self.source)['accepted'])

if __name__=='__main__':unittest.main(verbosity=2)
