import copy,hashlib,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import knowledge_forms as k,place_write as pw,active_worker as aw,source_grounding as sg,writer_worker as ww

class SourceOwner(unittest.TestCase):
    def setUp(self):
        self.source='`parcel.query` returns rows.\nThe query includes:\n1. Boxes without tags.'
        self.owner={'version':1,'expression':'parcel.query','source_ranges':[[1,2]]}
        self.unit={'content':'Boxes without tags.','source_ranges':[[3,3]],'target_expression':'parcel.query','source_owner':self.owner,'host_id':'h','unit_id':'u'}
    def test_owner_requires_actual_antecedent_and_closed_shape(self):
        self.assertEqual(k.source_owner(self.owner,self.source),self.owner)
        for v in ({**self.owner,'expression':'invented'},{**self.owner,'source_ranges':[[3,3]]},{**self.owner,'authority':True}):
            with self.assertRaises(ValueError):k.source_owner(v,self.source)
    def test_unchanged_ddd_sees_source_and_cannot_reextract_operand(self):
        calls=[]
        class Ports:
            def ask(_,state,labels,question):calls.append((state,question));return [.22]
            def choose(*a):raise AssertionError('unexpected choose')
            def worker(*a):raise AssertionError('owner may not reextract to operand')
        with patch.object(pw,'search_choice',return_value=(None,[])):
            with self.assertRaisesRegex(pw.PlacementHeld,'perspective cannot'):pw.place_identity('subject',self.unit,{'name':'물류'},[],Ports(),5,document=self.source)
        self.assertEqual(calls[0][0]['source'],self.source)
        self.assertEqual(calls[0][1],pw.DDD2)
        self.assertEqual(calls[0][0]['unit']['target_expression'],'parcel.query')
    def test_worker_owner_metadata_bound_not_generated(self):
        packet={'source':self.source,'unit':self.unit,'domain':{'name':'물류','description':'운송 영역'},'existing':None}
        data=json.loads(aw.build_request('subject-name',packet,144000)['context']['messages'][0]['content'])['data']
        self.assertEqual(data['unit']['source_owner'],self.owner)
        chosen={'name':'조회API','description':'원문 API','aliases':['parcel.query']}
        data=json.loads(ww.build_request('write',{'source':self.source,'unit':self.unit,'chosen_domain':packet['domain'],'chosen_subject':chosen},144000)['context']['messages'][0]['content'])['data']
        self.assertEqual(data['unit']['source_owner'],self.owner)
    def test_original_clause_and_owner_citations_preserved(self):
        digest=hashlib.sha256(self.source.encode()).hexdigest();lines=self.source.splitlines()
        refs=[{'type':'official_doc','locator':f'v1.md#L{a}-L{b}@sha256:{digest}','quote':'\n'.join(lines[a-1:b])} for a,b in [[1,2],[3,3]]]
        fact={'source_ranges':[[3,3]],'evidence_refs':refs,'source_unit':copy.deepcopy(self.unit)}
        result={'sentence':{'status':'jev-pass','support_ranges':[[2,2]]}}
        self.assertFalse(sg.repair_citations(fact,result,self.source))
        self.assertEqual(fact['source_ranges'],[[3,3]])
        self.assertEqual(fact['evidence_refs'],refs)
        self.assertEqual(k.canonical_source(fact)['source_owner'],self.owner)

if __name__=='__main__':unittest.main()
