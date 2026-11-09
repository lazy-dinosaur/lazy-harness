"""Task308 deterministic boundaries, not live SOURCE acceptance."""
import copy,json,unittest
from dataclasses import replace
from unittest.mock import patch
import source_owner_review as o
import domain_source_review as d
import normal_source_review as n
import source_role_contract as c
from test_source_role_policies_offline import Policies

class AreaOwner(Policies):
    def shared(self,**changes):
        value={'choice':'new','existing_name':None,'proposal':{'name':'보안','description':'bounded source bypass component invariants','source_concept':'bypass'},
            'area_kind':'shared-technical','valid_scope':True,'catalog_coverage':[{'name':'기존','relation':'not-contains','reason':'unrelated scope'}],
            'area_scope':'bypass component invariants only; excludes unrelated runtime configuration','anchors':c.anchors(self.source,[[3,3]])}
        value.update(changes)
        return d.DomainReviewPolicy('h','fixture','fixture',self.callback(value),d.SHARED_POLICY)
    def test_shared_positive_and_bound_kind_scope_provenance(self):
        policy=self.shared();receipt=d.review(self.unit,self.source,self.cat,{},policy)
        chosen,new=d.consume(receipt,self.unit,self.source,self.cat)
        self.assertTrue(new);self.assertEqual(chosen['area_evidence']['area_kind'],'shared-technical')
        self.assertEqual(chosen['area_evidence']['host_semantic_policy'],d.SHARED_POLICY)
        data=json.loads(receipt['request']['context']['messages'][0]['content'])['data']
        self.assertEqual(data['host_semantic_policy'],d.SHARED_POLICY)
        self.assertNotIn('business_area',receipt['review'])
    def test_unknown_unbounded_overlap_and_business_default_negative(self):
        for delta in ({'area_kind':'unknown'},{'valid_scope':False},{'catalog_coverage':[{'name':'기존','relation':'overlaps','reason':'partial collision'}]}):
            with self.assertRaises(ValueError):d.review(self.unit,self.source,self.cat,{},self.shared(**delta))
        shared=self.shared();legacy=replace(shared,area_policy=d.SEMANTIC_POLICY)
        with self.assertRaises(ValueError):d.review(self.unit,self.source,self.cat,{},legacy)
    def test_only_domain_semantic_policy_change_grants_new_review(self):
        policy=self.domain('hold',proposal=None,business_area=False)
        d.review(self.unit,self.source,self.cat,{},policy)
        shared=self.shared();object.__setattr__(policy,'area_policy',d.SHARED_POLICY);object.__setattr__(policy,'complete',shared.complete)
        self.assertEqual(d.review(self.unit,self.source,self.cat,{},policy)['review']['choice'],'new')
        normal=self.normal('unsupported');n.review(self.unit,'same','constraint',self.source,normal)
        with patch.object(n,'SCHEMA_VERSION','codec/999'):
            with self.assertRaises(ValueError):n.review(self.unit,'same','constraint',self.source,normal)
        self.assertEqual(len(normal._reviews._entries),1)
    def owner_fixture(self,**changes):
        source='`quotaConfig` owns the limit.\nIF baseline exists THEN MAY keep limit.'
        unit={'host_id':'h','unit_id':'frozen-parent','content':source.splitlines()[1],'source_ranges':[[2,2]],'target_expression':'limit',
              'source_owner':{'version':1,'expression':'limit','source_ranges':[[1,1]]}}
        calls=[];committed=[False]
        def complete(req):
            calls.append(req);data=json.loads(req['context']['messages'][0]['content'])['data']
            ids={a['start']:a['id'] for a in data['anchor_catalog']['entries'] if a['start']==a['end']}
            value={'verdict':'corrected','expression':'quotaConfig','owner_class':'config','owner_anchor_id':ids[1],'anchor_ids':[ids[1],ids[2]],'reason':'SOURCE explicitly assigns property to quotaConfig'}
            value.update(changes)
            return {'ok':True,'text':json.dumps(value),'provenance':{'provider':'fixture','model':'fixture','role':o.ROLE,'response_id':'OFFLINE','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
        policy=o.SourceOwnerReviewPolicy('h','fixture','fixture',complete,lambda _:not committed[0])
        return source,unit,policy,calls,committed
    def test_uncommitted_exact_owner_only_and_material_normal_key(self):
        source,unit,policy,calls,_=self.owner_fixture()
        receipt=o.review(unit,source,{'DDD2':.08},policy);corrected=o.apply(receipt,unit,source,policy)
        self.assertEqual(corrected['target_expression'],'quotaConfig')
        for key in ('unit_id','content','source_ranges'):self.assertEqual(corrected[key],unit[key])
        self.assertNotEqual(c.semantic_unit(unit),c.semantic_unit(corrected))
        self.assertNotIn('accepted',receipt)
        with self.assertRaises(ValueError):o.review(corrected,source,{'DDD2':.12},policy)
        self.assertEqual(len(calls),1)
    def test_absent_source_same_owner_unknown_hold_and_no_reroll(self):
        for changes in ({'expression':'invented'},{'expression':'limit'},{'owner_class':'unknown'}):
            source,unit,policy,calls,_=self.owner_fixture(**changes)
            for _ in range(2):
                with self.assertRaises(ValueError):o.review(unit,source,{'DDD2':.08},policy)
            self.assertEqual(len(calls),1)
        source,unit,policy,calls,_=self.owner_fixture(verdict='hold',expression=None,owner_anchor_id=None,owner_class='unknown')
        receipt=o.review(unit,source,{'DDD2':.08},policy)
        with self.assertRaises(ValueError):o.apply(receipt,unit,source,policy)
    def test_committed_owner_transfer_rejected_before_and_after_review(self):
        source,unit,policy,calls,committed=self.owner_fixture();committed[0]=True
        with self.assertRaises(ValueError):o.review(unit,source,{'DDD2':.08},policy)
        self.assertEqual(calls,[]);committed[0]=False
        receipt=o.review(unit,source,{'DDD2':.08},policy);committed[0]=True
        with self.assertRaises(ValueError):o.apply(receipt,unit,source,policy)
        with self.assertRaises(ValueError):o.apply(json.loads(json.dumps(receipt)),unit,source,policy)
    def test_operand_still_fails_ordinary_ddd_and_read_write_not_owner_policy(self):
        import place_write as pw
        source,unit,policy,_,_=self.owner_fixture()
        class Ports:
            def ask(self,*args):return [.08]
        with patch.object(pw,'search_choice',return_value=(None,[])):
            with self.assertRaisesRegex(pw.PlacementHeld,'perspective cannot'):pw.place_identity('subject',unit,{'name':'보안'},[],Ports(),5,document=source)
        with self.assertRaises(ValueError):o.build_request(unit,source,{'DDD2':.08},self.normal())
    def test_historical_negative_can_only_import_hold_not_permission(self):
        policy=self.normal();req=n.build_request(self.unit,'same','constraint',self.source,policy)
        meaning=[n.SEMANTIC_POLICY,c.semantic_unit(self.unit),'same','constraint',self.source]
        policy._reviews.retain_hold(policy,req,meaning,'historical unsupported34 / supported36 conflict retained')
        with self.assertRaisesRegex(ValueError,'historical conservative HOLD'):n.review(self.unit,'same','constraint',self.source,policy)
        self.assertEqual(self.calls,[])

if __name__=='__main__':unittest.main()
