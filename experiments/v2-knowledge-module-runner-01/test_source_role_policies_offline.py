"""Deterministic contract fixtures only, not provider semantic accuracy."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import source_role_contract as c
import normal_source_review as n
import domain_source_review as d
import atomic_source_decomposition as a
import source_write_review as w
import source_modality as sm
import place_write as p
import writer_worker as ww
import active_worker as aw
import active_judgements as aj
import fact_form

class Policies(unittest.TestCase):
    def setUp(self):
        self.source='# Rule\nMust not:\n- reuse bypass in production\nIF baseline exists THEN keep entitlement.\nOnly without hireDate MAY use elapsed months.'
        self.unit={'host_id':'h','unit_id':'parent','content':'reuse bypass in production','target_expression':'bypass','source_ranges':[[3,3]]}
        self.cat=[{'name':'기존','description':'an unrelated business area','aliases':[]}]
        self.calls=[]
    def callback(self,value):
        def complete(req):
            self.calls.append(req)
            value_out=copy.deepcopy(value)
            if req['role'] in (n.ROLE,d.ROLE) and 'anchors' in value_out:
                data=json.loads(req['context']['messages'][0]['content'])['data']
                try:
                    checked=c.check_anchors(data['source'],value_out.pop('anchors'))
                    starts=[i for a in checked for i in range(a['start'],a['end']+1)]
                    value_out['anchor_ids']=[a['id'] for a in data['anchor_catalog']['entries'] if a['start']==a['end'] and a['start'] in starts]
                except ValueError:value_out['anchor_ids']=['unknown']
            else:value_out=value
            return {'ok':True,'text':json.dumps(value_out),'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'UNIT-NOT-LIVE','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        return complete
    def normal(self,verdict='supported',**changes):
        v={'verdict':verdict,'coverage':dict.fromkeys(n.DIMENSIONS,'preserved'),'anchors':c.anchors(self.source,[[2,2],[3,3]]),'reason':'source condition/negation preserved'};v.update(changes)
        return n.NormalAdmissionPolicy('h','fixture','fixture',self.callback(v))
    def domain(self,choice='new',**changes):
        v={'choice':choice,'existing_name':None,'proposal':{'name':'보안','description':'bypass production handling business area','source_concept':'bypass'},'business_area':True,'catalog_coverage':[{'name':'기존','relation':'not-contains','reason':'unrelated scope'}],'area_scope':'source-supported business area','anchors':c.anchors(self.source,[[3,3]])};v.update(changes)
        return d.DomainReviewPolicy('h','fixture','fixture',self.callback(v))
    def test_normal_supported_receipt_never_probability(self):
        r=n.review(self.unit,'bypass must not be reused','constraint',self.source,self.normal())
        self.assertTrue(n.require(r,self.unit,'bypass must not be reused','constraint',self.source))
        self.assertNotIn('probabilities',r)
        with self.assertRaises(ValueError):n.require(json.loads(json.dumps(r)),self.unit,'bypass must not be reused','constraint',self.source)
    def test_normal_unsupported_and_unclear_hold(self):
        for v in ('unsupported','unclear'):
            r=n.review(self.unit,'positive reuse','fact',self.source,self.normal(v))
            with self.assertRaises(ValueError):n.require(r,self.unit,'positive reuse','fact',self.source)
    def test_normal_coverage_anchor_and_mutation_rejected(self):
        for delta in ({'coverage':dict.fromkeys(n.DIMENSIONS,'mismatch')},{'anchors':[{'start':3,'end':3,'quote':'invented'}]},{'confidence':.99}):
            with self.assertRaises(ValueError):n.review(self.unit,'claim','constraint',self.source,self.normal(**delta))
        r=n.review(self.unit,'claim','constraint',self.source,self.normal());r['accepted']=False
        self.assertFalse(c.verified(r))
    def test_read_write_domain_admission_authorities_separate(self):
        wrong=w.sdk_policy('h','fixture','fixture',lambda _:self.fail('must not call'))
        for call in (lambda:n.build_request(self.unit,'claim','constraint',self.source,wrong),lambda:d.build_request(self.unit,self.source,self.cat,{},wrong),lambda:a.build_request(self.unit,self.source,wrong)):
            with self.assertRaises(ValueError):call()
        with self.assertRaises(ValueError):n.build_request(self.unit,'claim','constraint',self.source,self.domain())
    def test_domain_current_catalog_and_duplicate(self):
        r=d.review(self.unit,self.source,self.cat,{},self.domain())
        self.assertTrue(d.consume(r,self.unit,self.source,self.cat)[1])
        fresh=self.cat+[{'name':'보안','description':'now current','aliases':[]}]
        with self.assertRaises(ValueError):d.consume(r,self.unit,self.source,fresh)
        with self.assertRaises(ValueError):d.review(self.unit,self.source,[{**self.cat[0],'aliases':['보안']}],{},self.domain())
    def test_domain_every_catalog_scope_and_area_required(self):
        for delta in ({'catalog_coverage':[]},{'business_area':False},{'catalog_coverage':[{'name':'기존','relation':'unclear','reason':'not proven'}]}):
            with self.assertRaises(ValueError):d.review(self.unit,self.source,self.cat,{},self.domain(**delta))
    def test_domain_existing_valid_scope_preferred(self):
        policy=self.domain('reuse-existing',existing_name='기존',proposal=None,business_area=False,catalog_coverage=[{'name':'기존','relation':'contains','reason':'scope contains selected claim'}])
        r=d.review(self.unit,self.source,self.cat,{},policy)
        self.assertFalse(d.consume(r,self.unit,self.source,self.cat)[1])
    def test_default_numeric_branch_unconfigured_and_no_callback(self):
        ports=p.Ports(None,lambda _:[],None,None)
        with self.assertRaises(p.PlacementHeld):p.resolve_ambiguous_domain(self.unit,self.source,self.cat,ports,{})
        self.assertEqual(self.calls,[])
    def test_fidelity_disagreement_only_and_kind_guard_remains(self):
        choose=lambda role,state,opts:{k:float(k==('mismatch' if role=='fidelity' else 'prohibition')) for k in opts}
        r=sm.review(choose,self.unit,'bypass must not be reused','constraint',self.source,normal_policy=self.normal())
        self.assertTrue(sm.require(r,self.unit,'bypass must not be reused','constraint',self.source))
        self.assertEqual(r['fidelity']['probabilities']['mismatch'],1)
        r2=sm.review(choose,self.unit,'bypass must not be reused','fact',self.source,normal_policy=self.normal())
        with self.assertRaises(ValueError):sm.require(r2,self.unit,'bypass must not be reused','fact',self.source)
    def decomposition(self):
        import source_anchor_proof as proof
        cat=proof.catalog(self.unit,self.source);ids={r['start']:r['id'] for r in cat['entries']}
        child={'claim':'bypass must not be reused in production','target_expression':'bypass','owner_anchor_id':ids[3],'anchor_ids':[ids[2],ids[3]],'conditions':['prohibition from heading'],'definition':False,'force':'prohibition','derivation':'restores governing selected negation'}
        return a.decompose(self.unit,self.source,a.AtomicDecompositionPolicy('h','fixture','fixture',self.callback({'status':'complete','reason':'all selected meaning retained','children':[child]})))
    def test_atomic_heading_negation_provenance_and_parent_coverage(self):
        dec=self.decomposition();child=dec['children'][0]
        self.assertEqual(child['content'],self.unit['content'])
        self.assertIn([2,2],child['source_owner']['source_ranges'])
        self.assertFalse(a.parent_coverage(dec,[]))
        row={'unit':{**child,'unit_id':'fresh-runtime-id'},'outcome':'canonical-requery-vectors-verified','canonical':[['absorbed','id']]}
        self.assertTrue(a.parent_coverage(dec,[row]))
        self.assertFalse(a.parent_coverage(dec,[row,{**row,'unit':{**row['unit'],'atomic_child':{**child['atomic_child'],'child_id':'extra'}}}]))
    def test_single_if_invariant_and_permission_not_new_grammar(self):
        self.assertTrue(fact_form.check('IF A THEN B IF C THEN D'))
        self.assertFalse(fact_form.check('IF A THEN B'))
        self.assertIn('MAY',a.SYSTEM)
    def test_actual_writer_and_typed_projection_keep_atomic_context(self):
        child=self.decomposition()['children'][0]
        ident={'name':'bypass','description':'source bypass','aliases':[],'subject_id':'s','identity_ref':{'host_id':'h','domain':'보안','subject_id':'s'}}
        req=ww.build_request('write',{'source':self.source,'unit':child,'chosen_domain':{'name':'보안','description':'source security'},'chosen_subject':ident},144000)
        data=json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['unit']['atomic_child'],child['atomic_child'])
        state=aj.state_projection('selection',{'unit':child})
        self.assertEqual(state['unit']['atomic_child'],child['atomic_child'])
        self.assertEqual(aw.project(child,aw.UNIT)['atomic_child'],child['atomic_child'])

if __name__=='__main__':unittest.main()
