"""Task353 contracts: atomic v3 one-force children, force-aware modality, sibling placement sharing. Offline only."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import atomic_source_decomposition as a
import source_anchor_proof as proof
import source_modality as sm
import place_write as p

SOURCE='# Rule\nMust not:\n- reuse bypass in production\nThe bypass code is 03080614.'
UNIT={'host_id':'h','unit_id':'parent','content':'reuse bypass in production','target_expression':'bypass','source_ranges':[[3,3]]}


class AtomicForce(unittest.TestCase):
    def child(self,**over):
        cat=proof.catalog(UNIT,SOURCE);ids={r['start']:r['id'] for r in cat['entries']}
        row={'claim':'bypass must not be reused in production','target_expression':'bypass','owner_anchor_id':ids[3],
             'anchor_ids':[ids[2],ids[3]],'conditions':[],'definition':False,'force':'prohibition','derivation':'selected negation'}
        row.update(over);return row

    def materialize(self,children,version=3):
        cat=proof.catalog(UNIT,SOURCE)
        return a.materialize(UNIT,SOURCE,{'status':'complete','reason':'r','children':children},cat,binding='b',provenance={},version=version)

    def test_v3_prompt_declares_single_force_and_documentary_trigger(self):
        self.assertEqual((a.SCHEMA_VERSION,a.PROMPT_VERSION),('source-atomic-child-json/3','source-atomic-child-prompt/3'))
        for text in ('EXACTLY ONE normative force','NEVER mix forces','NEVER an IF antecedent','1..12 children','"force"'):
            self.assertIn(text,a.SYSTEM)
        self.assertNotIn('"force"',a.V2_SYSTEM)
        self.assertIn('MAY',a.SYSTEM)

    def test_v3_child_carries_force(self):
        dec=self.materialize([self.child()])
        self.assertEqual(dec['type'],'source-linked-atomic-children/v3')
        self.assertEqual(dec['children'][0]['atomic_child']['force'],'prohibition')

    def test_missing_unknown_or_inconsistent_force_is_rejected(self):
        row=self.child();missing={k:v for k,v in row.items() if k!='force'}
        for bad in (missing,{**row,'force':'mixed'},{**row,'force':'obligation,prohibition'},{**row,'force':'definition'},{**row,'definition':True}):
            with self.assertRaises(ValueError):self.materialize([bad])
        self.materialize([{**row,'force':'definition','definition':True}])

    def test_v3_cap_is_twelve_and_v2_shape_is_unchanged(self):
        row=self.child()
        rows=[{**row,'claim':'c%d'%i} for i in range(12)];self.assertEqual(len(self.materialize(rows)['children']),12)
        with self.assertRaises(ValueError):self.materialize(rows+[{**row,'claim':'c12'}])
        v2={k:v for k,v in row.items() if k!='force'}
        dec=self.materialize([v2],version=2)
        self.assertEqual(dec['type'],'source-linked-atomic-children/v2');self.assertNotIn('force',dec['children'][0]['atomic_child'])
        with self.assertRaises(ValueError):self.materialize([v2]+[{**v2,'claim':'c%d'%i} for i in range(8)],version=2)


class ForceAwareModality(unittest.TestCase):
    def run_review(self,force,mode,kind):
        unit={**UNIT,'atomic_child':{'force':force}} if force else dict(UNIT)
        def choose(name,state,criteria):
            if name=='fidelity':return {'supported':1.,'mismatch':0.,'uncertain':0.}
            return {k:(1. if k==mode else 0.) for k in criteria}
        return sm.review(choose,unit,'sentence',kind,SOURCE)

    def test_declared_force_must_match_modality(self):
        self.assertTrue(self.run_review('prohibition','prohibition','constraint')['accepted'])
        self.assertFalse(self.run_review('obligation','prohibition','constraint')['accepted'])
        self.assertFalse(self.run_review('description','obligation','constraint')['accepted'])
        self.assertTrue(self.run_review(None,'obligation','constraint')['accepted'])
        self.assertEqual(self.run_review('prohibition','prohibition','constraint')['expected_force'],'prohibition')


class PlacementSharing(unittest.TestCase):
    def unit(self,child,owner='bypass',parent='P'):
        return {**UNIT,'target_expression':owner,'atomic_child':{'parent_id':parent,'child_id':child,'source_sha256':'s'}}

    def test_sibling_reuses_success_only_while_chosen_exists(self):
        share=p.PlacementShare();calls=[]
        def place(kind,unit,domain,catalog,ports,k,document=None):
            calls.append(unit['atomic_child']['child_id']);return {'chosen':{'name':'area','description':'d'},'searches':[1]}
        cat=[{'name':'area','description':'d'}]
        first=p.shared_place_identity(share,'domain',self.unit('c1'),None,cat,None,5,place=place)
        second=p.shared_place_identity(share,'domain',self.unit('c2'),None,cat,None,5,place=place)
        self.assertEqual(calls,['c1']);self.assertEqual(second['shared_from'],'c1');self.assertNotIn('shared_from',first)
        self.assertEqual(share.reused,[{'kind':'domain','child_id':'c2','from':'c1'}])
        p.shared_place_identity(share,'domain',self.unit('c3'),None,[],None,5,place=place)
        p.shared_place_identity(share,'domain',self.unit('c4',owner='other'),None,cat,None,5,place=place)
        p.shared_place_identity(share,'domain',self.unit('c5',parent='Q'),None,cat,None,5,place=place)
        p.shared_place_identity(share,'subject',self.unit('c6'),{'name':'area'},cat,None,5,place=place)
        self.assertEqual(calls,['c1','c3','c4','c5','c6'])

    def test_holds_and_non_children_are_never_shared(self):
        share=p.PlacementShare();calls=[]
        def held(kind,unit,domain,catalog,ports,k,document=None):
            calls.append(1);raise p.PlacementHeld('held',{'x':1})
        for child in ('c1','c2'):
            with self.assertRaises(p.PlacementHeld):p.shared_place_identity(share,'domain',self.unit(child),None,[],None,5,place=held)
        self.assertEqual(len(calls),2);self.assertEqual(share.rows,{})
        ok=lambda *x,**y:{'chosen':{'name':'n'}}
        p.shared_place_identity(share,'domain',dict(UNIT),None,[{'name':'n'}],None,5,place=ok)
        self.assertEqual(share.rows,{})
        self.assertIsNone(p.PlacementShare.key('domain',dict(UNIT),None))



class WriterKeyTerms(unittest.TestCase):
    def test_writer_prompt9_keeps_source_key_terms_verbatim(self):
        import writer_worker as ww
        self.assertEqual(ww.PROMPT_VERSION,'unit-writer-prompt/9')
        self.assertIn('번역하지 말고 원문 표기 그대로',ww.SYSTEM)
        self.assertIn('bearer credential',ww.SYSTEM)


class AtomicSubjectV4(unittest.TestCase):
    def test_v4_is_default_and_states_subject_not_producer(self):
        self.assertEqual(a.DEFAULT_VERSION,4)
        schema,prompt,system=a.PROTOCOLS[4]
        self.assertEqual((schema,prompt),('source-atomic-child-json/3','source-atomic-child-prompt/4'))
        self.assertIn('DDD SUBJECT',system);self.assertIn('NOT in target_expression',system)
        import ddd_criterion
        self.assertTrue(system.endswith(ddd_criterion.DDD_FOR_AUTHOR))
        self.assertEqual(ddd_criterion.criterion_sha(),ddd_criterion.CALIBRATED_SHA256)
        self.assertTrue(system.startswith(a.SYSTEM))

    def test_v4_request_and_materialize_keep_one_force_contract(self):
        req=a.build_request(UNIT,SOURCE,a.AtomicDecompositionPolicy('h','p','m',lambda r:None))
        env=json.loads(req['context']['messages'][0]['content'])
        self.assertEqual((req['schemaVersion'],env['promptVersion']),('source-atomic-child-json/3','source-atomic-child-prompt/4'))
        row=AtomicForce.child(AtomicForce())
        dec=a.materialize(UNIT,SOURCE,{'status':'complete','reason':'r','children':[row]},proof.catalog(UNIT,SOURCE),binding='b',provenance={},version=4)
        self.assertEqual(dec['type'],'source-linked-atomic-children/v4');self.assertEqual(dec['children'][0]['atomic_child']['force'],'prohibition')
        with self.assertRaises(ValueError):
            a.materialize(UNIT,SOURCE,{'status':'complete','reason':'r','children':[{k:v for k,v in row.items() if k!='force'}]},proof.catalog(UNIT,SOURCE),binding='b',provenance={},version=4)


if __name__=='__main__':unittest.main()
