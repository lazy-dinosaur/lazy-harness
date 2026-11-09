import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import active_judgements as aj

class TypedPartition(unittest.TestCase):
    def test_all_independent_questions_same_source_rebound(self):
        raw={'model':'m','state':{'source':'antecedent and original clauses','source_start_line':1,'checks':{'x':{'sentence':'claim','excluded_names':['API']}}},'questions':{f'q{i}':{'type':'noul','instructions':f'independent{i}','criteria':['yes']} for i in range(7)}}
        body=aj.bind_body('grounding',raw,template='original-template',original=raw);before=copy.deepcopy(body)
        parts=aj.partition_body(body,3)
        self.assertEqual([len(p['questions']) for p in parts],[3,3,1])
        self.assertEqual({k:v for p in parts for k,v in p['questions'].items()},body['questions'])
        states=[{k:v for k,v in p['state'].items() if k!='workerContract'} for p in parts]
        self.assertTrue(all(s==states[0] for s in states))
        self.assertEqual(body,before)
        for p in parts:
            aj.verify_body(p)
            self.assertEqual(p['state']['workerContract']['template'],'original-template')
            self.assertEqual(p['state']['workerContract']['sourceBinding'],body['state']['workerContract']['sourceBinding'])
        self.assertEqual(len({p['state']['workerContract']['inputBinding'] for p in parts}),3)
    def test_small_no_mutation_or_new_quote(self):
        raw={'model':'m','state':{'source':'raw'},'questions':{'q':{'type':'noul','instructions':'q','criteria':['yes']}}}
        body=aj.bind_body('grounding',raw)
        self.assertIs(aj.partition_body(body)[0],body)
    def test_tampered_parent_and_bad_bounds_fail_closed(self):
        raw={'model':'m','state':{'source':'raw'},'questions':{'q':{'type':'noul','instructions':'q','criteria':['yes']}}}
        body=aj.bind_body('grounding',raw)
        with self.assertRaises(ValueError):aj.partition_body(body,True)
        body['state']['source']='tampered'
        with self.assertRaises(ValueError):aj.partition_body(body)

if __name__=='__main__':unittest.main()
