"""Task312 fixtures are not semantic acceptance."""
import copy,json,sys,unittest
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'scale-04'))
import atomic_hypothesis_projection as a
import source_anchor_proof as p
import source_role_contract as c
import normal_source_review as n
import writer_worker as w
import existing_source_identity as e
import place_write

class Seams(unittest.TestCase):
 def setUp(self):
  self.source='# Sample\n## Rule digest\n- Status: active\n- Layer: DDD\n- Scope: layer-fact\n- Applies when:\n  - loading this record\n- Must:\n  - debounce every fetch (default 300ms)\n- Must not:\n  - reuse bypass in production\n\n## Real rules\nIF search changes THEN reset page.\nOnly without hireDate MAY use elapsed months.'
  self.parent={'host_id':'h','unit_id':'parent','content':'debounce every fetch (default 300ms)','target_expression':'fetcher','source_ranges':[[9,9]]}
  self.raw={**copy.deepcopy(self.parent),'unit_id':'child','atomic_child':{'parent_id':'parent','child_id':'frozen-child','parent_ranges':[[9,9]],'claim':'When loading this record, every fetch MUST debounce (default 300ms).','conditions':['loading this record'],'anchors':c.anchors(self.source,[[7,7],[9,9]])}}
  self.lineage=p.RetainedChildPolicy('h',lambda:copy.deepcopy(self.parent),w.digest(self.parent),p.source_sha(self.source))
  self.raw=p.bind_retained_child(self.raw,self.source,self.lineage)
  self.policy=a.AtomicHypothesisPolicy(self.lineage,w.digest(self.raw),1,'When loading this record, ',((7,7),))
 def normalized(self):return a.project(self.raw,self.source,self.policy)
 def test_raw_parent_owner_hash_and_SOURCE_unchanged(self):
  result=self.normalized();self.assertEqual(result[a.KEY]['raw_unit'],self.raw);self.assertEqual(result['atomic_child'],self.raw['atomic_child']);self.assertEqual(result['content'],self.parent['content'])
  self.assertEqual(a.effective(result,self.source)['claim'],'every fetch MUST debounce (default 300ms).')
  self.assertEqual(a.identity(result,self.source)['source_sha256'],p.source_sha(self.source))
 def test_real_if_MAY_MustNOT_suffix_not_stripped(self):
  for suffix in ('IF search changes THEN reset page.','Only without hireDate MAY use elapsed months.','bypass MUST NOT be reused in production.'):
   raw=copy.deepcopy(self.raw);raw['atomic_child']['claim']=self.policy.documentary_prefix+suffix
   result=a.project(raw,self.source,replace(self.policy,raw_binding=w.digest(raw)));self.assertEqual(a.effective(result,self.source)['claim'],suffix)
 def test_mixed_unknown_nonstandard_HOLD(self):
  for ranges in (((7,9),),((13,13),),((11,11),)):
   with self.assertRaises(ValueError):a.project(self.raw,self.source,replace(self.policy,documentary_ranges=ranges))
  raw=copy.deepcopy(self.raw);raw['atomic_child']['conditions'].append('active hospital')
  with self.assertRaises(ValueError):a.project(raw,self.source,replace(self.policy,raw_binding=w.digest(raw)))
  result=self.normalized();result[a.KEY]['condition_roles'][0]['role']='unknown'
  with self.assertRaises(ValueError):a.identity(result,self.source)
 def test_one_child_not_parent_whole(self):
  with self.assertRaises(ValueError):a.project(self.raw,self.source,replace(self.policy,required_children=3))
  with self.assertRaises(ValueError):a.project(self.raw,self.source,{})
 def test_lineage_hash_selection_effective_forgery_HOLD(self):
  for mutate in (lambda u:u['atomic_child'].update(source_sha256='bad'),lambda u:u.update(content='unrelated')):
   raw=copy.deepcopy(self.raw);mutate(raw)
   with self.assertRaises(ValueError):a.project(raw,self.source,replace(self.policy,raw_binding=w.digest(raw)))
  result=self.normalized();result[a.KEY]['effective']['claim']='different fact'
  with self.assertRaises(ValueError):a.identity(result,self.source)
  with self.assertRaises(ValueError):a.identity(self.normalized(),self.source+' drift')
 def test_normal_writer_effective_separate_from_raw(self):
  unit=self.normalized();policy=n.NormalAdmissionPolicy('h','fixture','fixture',lambda _:None,n.ATOMIC_CONTEXT_POLICY)
  req=n.build_request(unit,'candidate','constraint',self.source,policy);data=json.loads(req['context']['messages'][0]['content'])['data']
  self.assertEqual(data['atomic_review_contract']['review_subject'],a.effective(unit,self.source)['claim']);self.assertEqual(data['unit']['atomic_child'],self.raw['atomic_child']);self.assertEqual(data['source'],self.source)
  named={'name':'fetcher','description':'component','aliases':[]}
  req=w.build_request('write',{'unit':unit,'source':self.source,'chosen_domain':named,'chosen_subject':named},144000)
  self.assertIn('effective_normalized_unit',json.loads(req['context']['messages'][0]['content'])['data'])
  with self.assertRaises(ValueError):n.build_request(unit,'candidate','constraint',self.source,replace(policy,semantic_policy=n.CONTEXT_POLICY))
 def test_transport_cannot_renew_semantic_negative(self):
  unit=self.normalized();calls=[]
  def callback(req):
   calls.append(req);data=json.loads(req['context']['messages'][0]['content'])['data'];anchor=data['anchor_catalog']['entries'][0]['id']
   value={'verdict':'unsupported','coverage':dict.fromkeys(n.DIMENSIONS,'mismatch'),'anchor_ids':[anchor],'reason':'fixture negative','context_proof':[{'anchor_id':anchor,'meaning':'normative-rule','reason':'fixture'}]}
   return {'ok':True,'text':json.dumps(value),'provenance':{'provider':'fixture','model':'fixture','role':req['role'],'response_id':'fixture','input_binding':req['inputBinding'],'source_binding':req['sourceBinding']}}
  policy=n.NormalAdmissionPolicy('h','fixture','fixture',callback,n.ATOMIC_CONTEXT_POLICY)
  self.assertFalse(n.review(unit,'candidate','constraint',self.source,policy)['accepted'])
  changed=copy.deepcopy(unit);changed['unit_id']='new';changed[a.KEY]['raw_unit']['unit_id']='new'
  self.assertEqual(a.identity(changed,self.source),a.identity(unit,self.source))
  with self.assertRaisesRegex(ValueError,'prior semantic review'):n.review(changed,'candidate','constraint',self.source,policy)
  self.assertEqual(len(calls),1)
 def test_existing_ordinary_lookup_and_forced_crossdomain_negative(self):
  domain={'name':'technical'};row={'name':'code','subject_id':'real','area':'technical','aliases':[]};ordinary={'chosen':row,'new':False,'searches':[{'query_kind':'target-expression'}]}
  with patch.object(place_write,'place_identity',return_value=ordinary) as call:
   result=e.resolve(self.raw,domain,[row],object(),5,self.source,legacy_place=call);self.assertTrue(result['existing_source_identity']['ordinary_lookup']);self.assertEqual(call.call_args.args[0],'subject')
  for chosen in ({**row,'subject_id':'forced'},{**row,'area':'other'}):
   with patch.object(place_write,'place_identity',return_value={'chosen':chosen,'new':False}):
    with self.assertRaises(place_write.PlacementHeld):e.resolve(self.raw,domain,[chosen] if chosen['subject_id']=='real' else [row],object(),5,self.source,legacy_place=place_write.place_identity)

if __name__=='__main__':unittest.main()
