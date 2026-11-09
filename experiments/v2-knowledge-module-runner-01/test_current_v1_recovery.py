import json
from collections import Counter
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).parent))
import current_v1_recovery as full
import current_v1_register as reg


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.auth = {'host':'fixture-med', 'sourceRoot':'/trusted', 'sourceVersion':'v1',
                     'manifestSha256':'a'*64, 'reviewDirectory':str(self.root/'job'),
                     'roleCaps':{'proposer':4244,'judge':4244}}
        self.g = {'candidateIds':['c1'], 'sourceInputIDs':['docs/a.md'], 'classification':'project_document_or_linkage',
                  'sourceDocFP':'b'*64, 'ownership':['uncertain']}
        self.span = {'text':'Room hint is nullable.', 'sourcePath':'docs/a.md','lineStart':1,'lineEnd':1,'sourceQuoteHash':'c'*64}
        self.calls = Counter()
    def proposer(self, packet):
        self.calls['proposer'] += 1
        return json.dumps({'candidates':[{'claim':'Room hint is nullable.','source_quote':'Room hint is nullable.','facet':'SDD','relation':'states'}]})
    def judge(self, *args, **kwargs):
        self.calls['judge'] += 1
        return [{'choice':'supported','probabilities':{'supported':1.0}}]
    def runjob(self, selected):
        return full.run(self.auth, selected, set(), 'd'*64, proposer=self.proposer, judge=self.judge)
    def test_first20_scale_and_restart_zero_calls(self):
        selected = {f'group-{i:024d}':(self.g,self.span) for i in range(21)}
        result = self.runjob(selected)
        self.assertEqual(result['recoveryUsed'], {'proposer':25,'judge':24})
        self.assertEqual(full.load(self.root/'job/first20.json')['measuredGroups'],20)
        before = dict(self.calls)
        self.runjob(selected)
        self.assertEqual(dict(self.calls),before)
        plan = full.group_plan(self.auth, selected, self.root/'job','d'*64)
        self.assertEqual(len(plan['fragments']),21)
        self.assertTrue(all(f['source']['confidence']=='candidate' for f in plan['fragments']))
    def test_ambiguous_reservation_is_consumed_no_replay(self):
        job = self.root/'job'; job.mkdir(); gd = job/'group-1'; gd.mkdir()
        full.reserve(gd,'group-1','proposer',Counter(full.SEED))
        result = self.runjob({'group-1':(self.g,self.span),'group-2':(self.g,self.span)})
        self.assertEqual(self.calls, {'proposer':1,'judge':1})
        self.assertEqual(result['recoveryUsed']['proposer'],6)
        self.assertEqual(full.load(gd/'results.jsonl')['status'],'deferred')
    def test_judge_ambiguity_keeps_payload(self):
        gd=self.root/'g'; gd.mkdir()
        full.atomic(gd/'proposed.json', {'candidates':full.safe_proposals(json.loads(self.proposer({}))['candidates']), 'durations':{},'profile':'fixture'})
        full.reserve(gd,'g','judge',Counter(full.SEED))
        row=full.recover_group(self.auth,'g',self.g,self.span,gd,Counter(full.SEED),self.proposer,self.judge)
        self.assertTrue(row['proposedPayloadRetained']); self.assertEqual(row['status'],'deferred')
        self.assertEqual(self.calls['judge'],0)
    def test_caps_do_not_reset(self):
        counts=Counter({'proposer':4244,'judge':4244})
        for role in counts:
            with self.assertRaises(ValueError): full.reserve(self.root,'g',role,counts)
        self.assertEqual(counts['proposer'],4244)
    def test_writer_exclusive(self):
        with full.writer(self.root/'job'):
            with self.assertRaises(BlockingIOError):
                with full.writer(self.root/'job'): pass
    def test_scope_mismatch_blocks_before_calls(self):
        self.runjob({})
        self.auth['roleCaps']={'proposer':9999,'judge':4244}
        with self.assertRaises(ValueError): self.runjob({'g':(self.g,self.span)})
        self.assertFalse(self.calls)
    def test_private_fields_not_persisted(self):
        self.assertNotIn('claim',full.safe_proposals([{'claim':'password=private'}])[0])
    def test_full_receipt_wrong_caps_before_source(self):
        receipt=self.root/'auth.json'
        full.atomic(receipt, {'recoveryScope':'full-old-model-groups','roleCaps':{'proposer':9999,'judge':4244}})
        with patch.object(reg.review,'guard_first',side_effect=AssertionError('source accessed')):
            with self.assertRaises(ValueError): reg.context(receipt,reg.digest(receipt),'absent','absent','fixture')
    def test_full_scope_cannot_use_pilot_recover(self):
        with self.assertRaises(ValueError): reg.recover({'recoveryScope':'full-old-model-groups'},{},self.root/'bad','d'*64)
        self.assertFalse((self.root/'bad').exists())

if __name__=='__main__': unittest.main()
