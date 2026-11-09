"""Task358 P1: source-lines/1 input for NORMAL review. Offline fixtures only, not provider semantic accuracy."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import source_role_contract as c
import source_anchor_proof as proof
import atomic_source_decomposition as a
import normal_source_review as n

SOURCE='# Rule\nApplies when: touching bypass code\nMust not:\n- reuse bypass in production\nThe bypass code is 03080614.'
UNIT={'host_id':'h','unit_id':'parent','content':'reuse bypass in production','target_expression':'bypass','source_ranges':[[4,4]]}


def child():
    cat=proof.catalog(UNIT,SOURCE);ids={r['start']:r['id'] for r in cat['entries']}
    row={'claim':'bypass must not be reused in production','target_expression':'bypass','owner_anchor_id':ids[4],
         'anchor_ids':[ids[3],ids[4]],'conditions':[],'definition':False,'force':'prohibition','derivation':'selected negation'}
    return a.materialize(UNIT,SOURCE,{'status':'complete','reason':'r','children':[row]},cat,binding='b',provenance={})['children'][0]


class ResolveLines(unittest.TestCase):
    def test_canonical_refs_resolve_complete_lines(self):
        self.assertEqual(proof.resolve_lines(SOURCE,['L4']),[{'start':4,'end':4,'quote':'- reuse bypass in production'}])
        self.assertEqual(proof.resolve_lines(SOURCE,['L3-L4'])[0]['quote'],'Must not:\n- reuse bypass in production')
        self.assertEqual(proof.numbered('a\nb'),'L1 a\nL2 b\n')

    def test_invented_or_noncanonical_refs_are_rejected(self):
        for bad in ([],['L0'],['L6'],['L4','L4'],['4'],['l4'],['L4-L4'],['L4-L3'],['L01'],[' L4'],[4],'L4',['L3-L9']):
            with self.assertRaises(ValueError):proof.resolve_lines(SOURCE,bad)


class NormalSourceLines(unittest.TestCase):
    def setUp(self):
        self.calls=[]

    def policy(self,answer=None,fmt=proof.LINES_FORMAT,semantic=n.ATOMIC_CONTEXT_POLICY):
        def complete(req):
            self.calls.append(req)
            return {'ok':True,'text':json.dumps(answer or {}),'provenance':{'provider':'p','model':'m','role':req['role'],
                    'input_binding':req['inputBinding'],'source_binding':req['sourceBinding'],'response_id':'r%d'%len(self.calls)}}
        return n.NormalAdmissionPolicy('h','p','m',complete,semantic,input_format=fmt)

    def data(self,req):
        return json.loads(req['context']['messages'][0]['content'])['data']

    def test_request_sends_source_once_without_catalog_copies(self):
        unit=child();req=n.build_request(unit,'bypass는 production에서 재사용해서는 안 된다.','constraint',SOURCE,self.policy())
        data=self.data(req);text=json.dumps(data,ensure_ascii=False)
        self.assertEqual((req['schemaVersion'],json.loads(req['context']['messages'][0]['content'])['promptVersion']),(n.LINES_SCHEMA,n.LINES_PROMPT))
        self.assertEqual(data['source_lines'],proof.numbered(SOURCE));self.assertNotIn('source',data)
        self.assertNotIn('anchor_catalog',text);self.assertNotIn('raw_child_hypothesis"',text)
        for k in ('host_parent_identity','anchors'):self.assertNotIn(k,data['unit']['atomic_child'])
        # Task359 regression: runner guards compute semantic_unit from request DATA unit.
        self.assertEqual(c.semantic_unit(data['unit']),c.semantic_unit(unit))
        self.assertIn('parent_hypothesis',data);self.assertIn('host_parent_identity',data)
        sp=req['context']['systemPrompt'];self.assertIn('source_lines refs',sp);self.assertNotIn('anchor_catalog',sp)
        # Task359 run4 regression: no placeholder text the model can copy into a ref value.
        self.assertIn('"anchor_ids":["L26","L19-L21"]',sp);self.assertIn('"anchor_id":"L26"',sp);self.assertIn('ONLY the bare token',sp)
        self.assertNotIn('source_lines ref L<n>',sp);self.assertNotIn('"source_lines ref"',sp)
        old=n.build_request(unit,'x','constraint',SOURCE,self.policy(fmt=n.ANCHOR_FORMAT))
        size=lambda r:len(r['context']['messages'][0]['content'])
        self.assertLess(size(req),size(old)/2)
        self.assertIn('anchor_catalog',self.data(old))

    def test_line_refs_resolve_to_bound_evidence_and_bad_refs_hold(self):
        unit=child();cov={k:'preserved' for k in n.DIMENSIONS}
        good={'verdict':'supported','coverage':cov,'anchor_ids':['L3-L4'],'reason':'Must not heading governs',
              'context_proof':[{'anchor_id':'L2','meaning':'documentary-trigger','reason':'loading trigger'},
                               {'anchor_id':'L3-L4','meaning':'normative-rule','reason':'prohibition'}]}
        receipt=n.review(unit,'bypass는 production에서 재사용해서는 안 된다.','constraint',SOURCE,self.policy(good))
        self.assertTrue(receipt['accepted'])
        self.assertEqual(receipt['review']['anchors'],[{'start':3,'end':4,'quote':'Must not:\n- reuse bypass in production'}])
        self.assertEqual(receipt['review']['context_proof'][0]['anchor']['quote'],'Applies when: touching bypass code')
        # Task361 live: `L3-L3` is the same single line and is normalized, not rejected.
        same=n.review(unit,'same-line variant','constraint',SOURCE,self.policy({**good,'anchor_ids':['L4-L4'],'context_proof':[{'anchor_id':'L2-L2','meaning':'documentary-trigger','reason':'t'},{'anchor_id':'L3-L4','meaning':'normative-rule','reason':'p'}]}))
        self.assertEqual(same['review']['anchors'],[{'start':4,'end':4,'quote':'- reuse bypass in production'}])
        self.assertEqual(proof.canonical_ref('L7-L7'),'L7');self.assertEqual(proof.canonical_ref('L7-L9'),'L7-L9');self.assertEqual(proof.canonical_ref('L9-L7'),'L9-L7')
        for bad in (['L99'],['anchor-id-from-old-catalog'],['L4','L4'],['source_lines ref L4'],['L4','L4-L4']):
            with self.assertRaises(ValueError):
                n.review(unit,'other sentence %s'%bad,'constraint',SOURCE,self.policy({**good,'anchor_ids':bad}))

    def test_reviewer_antecedents_have_text_only_no_polarity_marker(self):
        # Task360-A live regression: polarity 'neg' was read as an operator negating the condition text.
        sentence='IF `hireDate`가 없다 THEN bypass는 production에서 재사용해서는 안 된다.'
        req=n.build_request(child(),sentence,'constraint',SOURCE,self.policy())
        items=self.data(req)['candidate_antecedents']
        self.assertTrue(items);self.assertTrue(all(set(i)=={'condition_id','role','text'} for i in items))
        self.assertIn('judge negation from that text as written',req['context']['systemPrompt'])
        self.assertEqual(json.loads(req['context']['messages'][0]['content'])['promptVersion'],'normal-source-fidelity-prompt/7')
        old=self.data(n.build_request(child(),sentence,'constraint',SOURCE,self.policy(fmt=n.ANCHOR_FORMAT)))['candidate_antecedents']
        self.assertIn('polarity',old[0])

    def test_empty_antecedent_proof_without_candidate_antecedents_is_absent(self):
        unit=child();cov={k:'preserved' for k in n.DIMENSIONS}
        ans={'verdict':'supported','coverage':cov,'anchor_ids':['L3-L4'],'reason':'r','antecedent_proof':[],
             'context_proof':[{'anchor_id':'L3-L4','meaning':'normative-rule','reason':'p'}]}
        self.assertTrue(n.review(unit,'empty-proof sentence','constraint',SOURCE,self.policy(ans))['accepted'])
        with self.assertRaises(ValueError):
            n.review(unit,'nonempty-proof sentence','constraint',SOURCE,self.policy({**ans,'antecedent_proof':[{'condition_id':'c0','anchor_ids':['L3'],'meaning':'business-condition','reason':'x'}]}))

    def test_recommended_policy_resolves_per_unit_end_to_end(self):
        rec=n.recommended_policy('h','p','m',lambda r:None)
        req=n.build_request(child(),'x','constraint',SOURCE,rec)
        env=json.loads(req['context']['messages'][0]['content'])
        self.assertEqual((req['schemaVersion'],env['promptVersion']),(n.LINES_SCHEMA,n.LINES_PROMPT))
        self.assertIn('atomic_review_contract',env['data']);self.assertIn('source_lines',env['data'])
        plain=n.build_request(dict(UNIT),'x','constraint',SOURCE,rec)
        self.assertNotIn('atomic_review_contract',json.loads(plain['context']['messages'][0]['content'])['data'])

    def test_lines_format_requires_context_policy_and_known_format(self):
        with self.assertRaises(ValueError):n.build_request(child(),'x','constraint',SOURCE,self.policy(semantic=n.SEMANTIC_POLICY))
        with self.assertRaises(ValueError):n.build_request(child(),'x','constraint',SOURCE,self.policy(fmt='free-text'))

    def test_default_format_is_unchanged(self):
        # Task366 (A1): dataclass defaults stay historical; recommended_policy() is the AUTO configuration.
        self.assertEqual(n.NormalAdmissionPolicy('h','p','m',lambda r:None).input_format,n.ANCHOR_FORMAT)
        auto=n.recommended_policy('h','p','m',lambda r:None)
        self.assertEqual((auto.semantic_policy,auto.input_format),(n.AUTO_POLICY,n.AUTO_FORMAT))
        self.assertEqual(n.resolve_policy(auto,child()),(n.ATOMIC_CONTEXT_POLICY,proof.LINES_FORMAT))
        self.assertEqual(n.resolve_policy(auto,dict(UNIT)),(n.CONTEXT_POLICY,proof.LINES_FORMAT))
        legacy=n.NormalAdmissionPolicy('h','p','m',lambda r:None,n.SEMANTIC_POLICY)
        self.assertEqual(n.resolve_policy(legacy,child()),(n.SEMANTIC_POLICY,n.ANCHOR_FORMAT))


if __name__=='__main__':unittest.main()
