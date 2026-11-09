"""Deterministic SDK review port safety; no real models or effect authority."""
import copy,json,unittest
from unittest.mock import patch
import answer_evidence as ae
import answer_evidence_review as rv
import answer_review_adapter as ar
import worker_tools as wt
from test_answer_evidence_review_offline import proof,answers
from test_answer_evidence_offline import row

class Adapter(unittest.TestCase):
    def flow(self,output=None,*,pair='support',verdict='insufficient',prove=proof,missing=False):
        sent=[];reviewed=[]
        def request(body):
            sent.append(body)
            return {'m0':{'type':'choice','choice':pair if 'cases' in body['state'] else verdict}}
        def complete(request):
            reviewed.append(request)
            return {'ok':True,'text':json.dumps(output if output is not None else {'verdict':'support','anchor':'s0','premise':'grounded','output_quotes':[{'anchor':'s0','quote':'canonical'}]}),
                    'provenance':{'provider':'test-sdk','model':'reader','response_id':'test-response','input_binding':request['inputBinding'],'source_binding':request['sourceBinding']}}
        policy=ar.ReviewPolicy('host','test-sdk','reader',None) if missing else ar.sdk_policy('host','test-sdk','reader',complete)
        result=ae.assess_batch([{'question':'question','pool':[row()]}],request,'prior-jev',review_proof=prove,review_policy=policy)[0]
        return result,sent,reviewed
    def test_conflict_only_and_explicit_sdk_provenance(self):
        result,sent,reviewed=self.flow()
        self.assertEqual(len(sent),2);self.assertEqual(len(reviewed),1)
        self.assertEqual(result['status'],'supported');self.assertEqual(result['set_verdict'],'insufficient')
        self.assertEqual(result['review']['provenance']['provider'],'test-sdk')
        self.assertEqual(result['review']['model'],'reader');self.assertFalse(result['answer_text_generated'])
        data=json.loads(reviewed[0]['context']['messages'][0]['content'])['data']
        self.assertEqual(set(data),{'state','questions','output_schema'});self.assertNotIn('expected',str(data))
        self.assertIn('fallible DATA',str(data))
        _,sent,reviewed=self.flow(verdict='support');self.assertEqual(len(sent),2);self.assertEqual(reviewed,[])
    def test_missing_callback_or_proof_never_falls_back_to_jev(self):
        for kw in ({'missing':True},{'prove':None},{'prove':lambda p:[]}):
            result,sent,reviewed=self.flow(**kw);self.assertTrue(result['defer']);self.assertEqual(len(sent),2);self.assertEqual(reviewed,[])
    def test_malformed_schema_anchor_quote_polarity_defers(self):
        good={'verdict':'support','anchor':'s0','premise':'grounded','output_quotes':[{'anchor':'s0','quote':'canonical'}]}
        for bad in [{},{**good,'answer':'forbidden'},{**good,'anchor':'s99'},{**good,'anchor':'r0'},{**good,'output_quotes':[]},{**good,'output_quotes':[{'anchor':'s0','quote':'absent'}]}]:
            result,sent,reviewed=self.flow(bad);self.assertTrue(result['defer']);self.assertEqual(len(sent),2);self.assertEqual(len(reviewed),1)
    def test_false_prior_cannot_force_positive(self):
        out={'verdict':'insufficient','anchor':'none','premise':'unclear','output_quotes':[]}
        result,_,_=self.flow(out);self.assertTrue(result['defer']);self.assertEqual(result['support_ids'],['x'])
    def test_source_current_recheck(self):
        n=[0]
        def drift(p):n[0]+=1;return proof(p) if n[0]==1 else []
        result,_,_=self.flow(prove=drift);self.assertTrue(result['defer']);self.assertEqual(result['review']['reason_code'],'source_changed_during_review')
    def test_host_policy_public_read_binding(self):
        with self.assertRaises(ValueError):wt.read_answer_evidence_batch('dsn','foreign',['q'],None,'test',review_policy=ar.ReviewPolicy('host','sdk','reader',None))
        with self.assertRaises(ValueError):ar.bound({'host_id':'host'},'host')
    def test_provenance_mismatch_and_api_failure_defer(self):
        for complete in [lambda r:{'ok':True,'text':'{}','provenance':{}},lambda r:{'ok':False}]:
            policy=ar.sdk_policy('host','sdk','reader',complete)
            result=rv.review_disagreement('q',[row()],{'x':'support'},'insufficient',None,'prior',prove=proof,policy=policy)
            self.assertEqual(result['source_ids'],[]);self.assertIn('error_type',result)
    def test_duplicate_json_rejected(self):
        body={'questions':{'m0':{'criteria':ae.CRITERIA},'anchor':{'criteria':{'s0':'s','none':'n'}},'check':{'criteria':rv.CHECKS}}}
        with self.assertRaises(ValueError):ar.parse_output('{"verdict":"support","verdict":"insufficient"}',body)

if __name__=='__main__':unittest.main()
