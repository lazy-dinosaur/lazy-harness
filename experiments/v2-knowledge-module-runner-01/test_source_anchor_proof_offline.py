"""Proof-v2 deterministic guards, NOT SDK semantic accuracy."""
import copy,json,unittest
import source_anchor_proof as p
import atomic_source_decomposition as a
import normal_source_review as n
import source_role_contract as c
import source_modality as sm
from test_source_role_policies_offline import Policies

class ProofV2(Policies):
    def test_unknown_id_hash_byte_text_and_current_binding(self):
        cat=p.catalog(self.unit,self.source);i=cat['entries'][0]['id']
        self.assertEqual(p.resolve(self.unit,self.source,cat,[i])[0]['quote'],'# Rule')
        with self.assertRaises(ValueError):p.resolve(self.unit,self.source,cat,['unknown'])
        for key,value in [('sha256','bad'),('byte_text','changed'),('byte_start',2)]:
            bad=copy.deepcopy(cat);bad['entries'][0][key]=value
            with self.assertRaises(ValueError):p.resolve(self.unit,self.source,bad,[i])
        with self.assertRaises(ValueError):p.resolve(self.unit,self.source+'\nnew',cat,[i])
        with self.assertRaises(ValueError):p.resolve({**self.unit,'content':'new sibling'},self.source,cat,[i])
    def test_unique_exact_only_not_fuzzy_or_first_ambiguous(self):
        self.assertEqual(p.unique_quote(self.source,'Must not:')['start'],2)
        for source,quote in [('same\nsame','same'),('line','lin'),('line','Line')]:
            with self.assertRaises(ValueError):p.unique_quote(source,quote)
    def test_utf8_byte_offsets_exact_source_hash(self):
        source='한글\r\nOwner owns rule\r\n';u={**self.unit,'source_ranges':[[1,2]]}
        cat=p.catalog(u,source)
        for row in cat['entries']:
            self.assertEqual(source.encode()[row['byte_start']:row['byte_end']].decode(),row['byte_text'])
        p.checked_catalog(u,source,cat)
    def test_wider_interval_is_context_not_parent_semantics(self):
        cat=p.catalog(self.unit,self.source,[self.source]);wide=next(r for r in cat['entries'] if r['end']==5 and r['start']==1)
        self.assertEqual(p.resolve(self.unit,self.source,cat,[wide['id']])[0]['quote'],self.source)
        child=self.decomposition()['children'][0]
        # Genuine categorical selected-parent mismatch still blocks source-true sibling.
        coverage=dict.fromkeys(n.DIMENSIONS,'preserved');coverage['selected_parent']='mismatch'
        receipt=n.review(child,'independent baseline claim','constraint',self.source,self.normal('unsupported',coverage=coverage,anchors=c.anchors(self.source,[[1,5]])))
        self.assertFalse(receipt['accepted'])
    def test_scope_shift_and_fallback_may_must_mismatch_hold(self):
        child=self.decomposition()['children'][0]
        for dimension in ('scope','modality','selected_parent','owner'):
            coverage=dict.fromkeys(n.DIMENSIONS,'preserved');coverage[dimension]='mismatch'
            r=n.review(child,'IF no hireDate THEN MUST fallback','constraint',self.source,self.normal('unsupported',coverage=coverage))
            with self.assertRaises(ValueError):n.require(r,child,'IF no hireDate THEN MUST fallback','constraint',self.source)
    def test_v1_invalid_raw_is_new_derived_proof_not_valid_response(self):
        req=c.request(a.ROLE,'old/1','old/1','old DATA',a.AtomicDecompositionPolicy('h','fixture','fixture',None),{'parent':self.unit,'source':self.source})
        raw={'ok':True,'text':json.dumps({'status':'complete','reason':'selected prohibition','children':[{'claim':'bypass must not be reused','target_expression':'bypass','owner_ranges':[[1,1]],'anchors':[{'start':1,'end':1,'quote':'- reuse bypass in production'}],'conditions':[],'definition':False}]}),
             'provenance':{'input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        before=copy.deepcopy(raw);r=a.from_v1(self.unit,self.source,raw,req)
        self.assertEqual(raw,before);self.assertFalse(r['audit']['original_response_valid'])
        self.assertEqual(r['audit']['steps'][0]['resolved_anchors'][0]['start'],3)
        self.assertEqual(r['host_parent_identity']['anchors'],c.anchors(self.source,[[3,3]]))
        with self.assertRaises(ValueError):a.from_v1(self.unit,self.source+'changed',raw,req)
    def test_all_children_no_duplicate_inflation_and_dedup_reference(self):
        dec=self.decomposition();child=dec['children'][0]
        row={'unit':child,'outcome':'canonical-deduplicated-reference','canonical':[['reference','id']]}
        self.assertTrue(a.parent_coverage(dec,[row]));self.assertFalse(a.parent_coverage(dec,[row,row]))
        dec['children'].append({**child,'unit_id':'another'})
        self.assertFalse(a.parent_coverage(dec,[row]))
    def test_host_lineage_separate_and_owner_not_parent_equality(self):
        child=self.decomposition()['children'][0]
        self.assertIn('HOSTDATA',child['atomic_child']['host_parent_identity']['origin'])
        bad=copy.deepcopy(child);bad['atomic_child']['host_parent_identity']['source_sha256']='old'
        with self.assertRaises(ValueError):n.build_request(bad,'claim','constraint',self.source,self.normal())
    def test_even_supported_jev_requires_sdk_parent_derivation(self):
        child=self.decomposition()['children'][0]
        choose=lambda role,state,opts:{k:float(k==('supported' if role=='fidelity' else 'prohibition')) for k in opts}
        receipt=sm.review(choose,child,'bypass must not be reused','constraint',self.source,normal_policy=self.normal())
        self.assertIsNotNone(receipt['fidelity']['sdk_review'])
        sm.require(receipt,child,'bypass must not be reused','constraint',self.source)
        receipt['fidelity']['sdk_review']=None
        with self.assertRaises(ValueError):sm.require(receipt,child,'bypass must not be reused','constraint',self.source)

if __name__=='__main__':unittest.main()
