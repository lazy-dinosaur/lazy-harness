import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import knowledge_forms as k,write_contract as wc,store,active_worker as aw,writer_worker as ww,place_write as pw
from subject_contract import unit_first_metadata

class DefinitionForm(unittest.TestCase):
    def setUp(self):
        self.form={'kind':'definition','version':1,'term':'Context retrieval'}
    def test_closed_declaration_not_classifier(self):
        for bad in ({},'definition',{**self.form,'owner':'invented'},{**self.form,'version':True},{**self.form,'kind':'entity'}):
            with self.assertRaises(ValueError):k.declaration(bad)
        self.assertEqual(k.errors({'subject':'legacy'}),[])
    def test_identity_stable_and_host_domain_bound(self):
        sid=k.identity('h','d',self.form)
        self.assertEqual(sid,k.identity('h','d',{**self.form,'term':'context  retrieval'}))
        self.assertNotEqual(sid,k.identity('other','d',self.form))
        self.assertNotEqual(sid,k.identity('h','other',self.form))
    def test_canonical_source_and_public_read(self):
        fact={'knowledge_form':self.form,'subject':'Context retrieval','fact':'Context retrieval는 답변 전 맥락을 복구하는 활동이다.','aliases':[],'evidence_refs':[{'type':'official_doc','locator':'v1.md#L11','quote':'Context retrieval is activity'}]}
        fragment={'id':'uuid','host_id':'h','domain':'d','revision':2,'text':fact['fact'],'source':k.canonical_source(fact)}
        fragment['source']['evidence_refs']=fact['evidence_refs']
        self.assertEqual(k.read(fragment)['definition'],fact['fact'])
        self.assertEqual(k.read(fragment)['revision'],2)
        self.assertEqual(k.read(fragment)['citations'],fact['evidence_refs'])
        self.assertTrue(k.errors({**fact,'evidence_refs':[]}))
        self.assertTrue(k.errors({**fact,'subject':'invented owner'}))
    def test_worker_bound_form_and_no_generated_form(self):
        unit={'content':'Context retrieval is recovering context before edits.','target_expression':'Context retrieval','source_ranges':[[1,1]],'knowledge_form':self.form}
        packet={'source':unit['content'],'unit':unit,'domain':{'name':'하네스','description':'탐색 영역'},'existing':None}
        req=aw.build_request('subject-name',packet,144000)
        data=json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['unit']['knowledge_form'],self.form)
        old=copy.deepcopy(packet);old['unit'].pop('knowledge_form')
        self.assertNotEqual(req['inputBinding'],aw.build_request('subject-name',old,144000)['inputBinding'])
        extracted={'content':unit['content'],'target_expression':unit['target_expression'],'source_ranges':[[1,1]]}
        self.assertEqual(aw.parse_output(json.dumps({'items':[extracted]}),'extract')['items'],[extracted])
        with self.assertRaises(ValueError):aw.parse_output(json.dumps({'items':[unit]}),'extract')
    def test_entity_criterion_and_form_specific_term_check(self):
        import ddd_criterion
        ddd_criterion.assert_calibrated()
        self.assertIn('역할·상태',ddd_criterion.DDD2)
        unit={'content':'A term is a meaning.','target_expression':'A term','source_ranges':[[1,1]],'host_id':'h','unit_id':'u','knowledge_form':{'kind':'definition','version':1,'term':'not in source'}}
        with self.assertRaises(pw.PlacementHeld):pw.place_identity('subject',unit,{'name':'d'},[],None,5,document=unit['content'])
    def test_shape_rejects_malformed_form(self):
        self.assertTrue(wc.fact_shape({'knowledge_form':{'kind':'definition'}},wc.Contract.PUBLIC_V1))

if __name__=='__main__':unittest.main()
