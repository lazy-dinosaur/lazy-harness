"""Offline selected-claim/context partition; synthetic receipts are not approval."""
import copy
import json
import unittest
from dataclasses import replace
import source_context_policy as context
import source_anchor_proof as proof
import source_role_contract as c
import normal_source_review as n
from writer_worker import digest


class Partition(unittest.TestCase):
    def setUp(self):
        self.source = '# Contract\n\n## Rule digest\n- Status: active\n- Layer: DDD\n- Scope: layer-fact\n- Applies when:\n  - loading this record\n- Must:\n  - IF active THEN require permission; never bypass\n\n## Business Applies when\n- Applies when: a real business antecedent\n'
        self.parent = dict(host_id='h',unit_id='parent',content='require permission',target_expression='component',source_ranges=[[10,10]])
        self.raw = {**self.parent, 'unit_id':'raw', 'atomic_child':dict(parent_id='parent',child_id='child',parent_ranges=[[10,10]],claim='hypothesis',conditions=[],anchors=c.anchors(self.source,[[10,10]]))}
        self.policy = proof.RetainedChildPolicy('h',lambda:copy.deepcopy(self.parent),digest(self.parent),proof.source_sha(self.source))
        self.raw = proof.bind_retained_child(self.raw,self.source,self.policy)
        self.unit = {**self.parent,'unit_id':'correction','source_ranges':[[10,10],[8,8],[13,13]],'correction_provenance':{'raw_unit':self.raw}}

    def test_partition_keeps_full_provenance_business_and_Must(self):
        before=copy.deepcopy(self.unit)
        result=context.partition_correction(self.unit,self.source,self.policy)
        self.assertEqual(result['source_ranges'],[[10,10],[13,13]])
        self.assertEqual(result['documentary_context_ranges'],[[8,8]])
        self.assertEqual(result['correction_provenance'],self.unit['correction_provenance'])
        self.assertEqual(result['selected_context_partition']['original_unit'],before)
        self.assertEqual(self.unit,before)
        self.assertNotIn('atomic_child',result)

    def test_mixed_range_rejects_not_splits(self):
        self.unit['source_ranges']=[[10,10],[8,10]]
        with self.assertRaisesRegex(ValueError,'mixed'):context.partition_correction(self.unit,self.source,self.policy)

    def test_nonstandard_unknown_and_forged_parent_HOLD(self):
        for source in (self.source.replace('## Rule digest','## Business digest'),self.source.replace('- Must:','unexpected nesting')):
            with self.assertRaises(ValueError):context.documentary_field_lines(source)
        with self.assertRaises(ValueError):context.partition_correction(self.unit,self.source,replace(self.policy,parent_binding='forged'))
        with self.assertRaises(ValueError):context.partition_correction(self.unit,self.source,{})
        self.unit['source_ranges']=[[8,8]]
        with self.assertRaises(ValueError):context.partition_correction(self.unit,self.source,self.policy)

    def test_business_anchor_guard_and_old_receipt_still_reject(self):
        result=context.partition_correction(self.unit,self.source,self.policy)
        with self.assertRaisesRegex(ValueError,'selected source coverage missing'):
            c.check_anchors(self.source,c.anchors(self.source,[[10,10]]),result['source_ranges'])
        with self.assertRaises(ValueError):n.require({'accepted':True},result,'unchanged','constraint',self.source)

    def test_same_journal_retains_old_invalid_distinct_material_scope(self):
        calls=[]
        def complete(req):
            calls.append(req)
            data=json.loads(req['context']['messages'][0]['content'])['data']
            ids=[a['id'] for a in data['anchor_catalog']['entries'] if [a['start'],a['end']] in [[10,10],[13,13]]]
            value={'verdict':'supported','coverage':dict.fromkeys(n.DIMENSIONS,'preserved'),'anchor_ids':ids,'reason':'OFFLINE fixture',
                   'context_proof':[{'anchor_id':ids[0],'meaning':'normative-rule','reason':'OFFLINE fixture'}]}
            return {'ok':True,'text':json.dumps(value),'provenance':dict(provider='fixture',model='fixture',role=req['role'],response_id='fixture',input_binding=req['inputBinding'],source_binding=req['sourceBinding'])}
        policy=n.NormalAdmissionPolicy('h','fixture','fixture',complete,n.CONTEXT_POLICY)
        for _ in range(2):
            with self.assertRaises(ValueError):n.review(self.unit,'unchanged','constraint',self.source,policy)
        self.assertEqual(len(calls),1)
        result=context.partition_correction(self.unit,self.source,self.policy)
        receipt=n.review(result,'unchanged','constraint',self.source,policy)
        self.assertTrue(receipt['accepted'])
        self.assertEqual(len(calls),2)
        self.assertEqual(len(policy._reviews._entries),2)
        data=json.loads(receipt['request']['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source'],self.source)
        self.assertEqual(data['unit']['selected_context_partition']['original_unit'],self.unit)
        with self.assertRaises(ValueError):n.require(receipt,self.unit,'unchanged','constraint',self.source)
        changed=copy.deepcopy(result);changed['selected_context_partition']['context_type']='protocol-only-fabrication'
        with self.assertRaisesRegex(ValueError,'context type drift'):
            n.review(changed,'unchanged','constraint',self.source,policy)
        self.assertEqual(len(calls),2)
        transport=copy.deepcopy(result)
        transport['unit_id']='new transport'
        transport['selected_context_partition']['original_unit']['unit_id']='new transport'
        with self.assertRaisesRegex(ValueError,'prior semantic review retained'):
            n.review(transport,'unchanged','constraint',self.source,policy)
        self.assertEqual(len(calls),2)


if __name__=='__main__':unittest.main()
