"""Offline fake-model tests. No DB/network/model/download effects are permitted."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent))
import semantic_plan as plan
import current_v1_semantic as sem
import current_v1_import as intake
from test_current_v1_import import make_bundle


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cwd = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, self.cwd)
        for target in ('socket.create_connection', 'subprocess.run'):
            p = patch(target, side_effect=AssertionError('external effect forbidden'))
            p.start(); self.addCleanup(p.stop)
        self.bundle, mh = make_bundle(self.root, source_root='/trusted', objects=[
            ('docs/a.md', b'# Rules\nRoom is nullable.\nPool depends on room.\n', 'text/markdown')])
        intake.import_bundle(self.bundle, self.root / 'intake', expected_manifest_sha256=mh, expected_source_root='/trusted')
        ingestion = next((self.root / 'intake').iterdir())
        version = json.loads((ingestion / 'result.json').read_text())['manifest']['version']
        parent = self.root / 'parent.json'
        parent_hash = plan.immutable(parent, {'host': 'fixture-med', 'sourceRoot': '/trusted'})
        self.request = {'schemaVersion': plan.SCHEMA, 'root': str(self.root), 'host': 'fixture-med', 'sourceRoot': '/trusted',
                        'roleCaps': {'proposer': 4244, 'judge': 4244}, 'limits': plan.LIMITS,
                        'truthPromotion': 'none', 'approvedReferenceUse': 'user-approved-reference',
                        'confidence': 'candidate', 'authorOwnership': 'unverified',
                        'parentReceipt': str(parent), 'parentReceiptSha256': parent_hash,
                        'jobDirectory': str(self.root / '.local/job'), 'paidResults': [],
                        'datasets': [{'ingestion': str(ingestion), 'bundle': str(self.bundle), 'version': version,
                                      'manifestSha256': mh, 'intakeHashes': {n: plan.registration.digest(ingestion/n) for n in plan.ARTIFACTS}}]}
        self.request_hash = plan.immutable(self.root / 'request.json', self.request)
        self.prepared = plan.prepare(self.root/'request.json', self.request_hash)
        self.rh = self.prepared['receiptSha256']
        self.receipt, self.plan = plan.context(self.root/'.local/job/receipt.json', self.rh)
        self.calls = {'proposer': 0, 'judge': 0}

    def proposer(self, packet, directory):
        self.calls['proposer'] += 1
        return json.dumps({'claims': [
            {'key':'c1', 'claim':'Room is nullable.', 'source_quote':'Room is nullable.', 'facet':'SDD', 'relation':'states'},
            {'key':'c2', 'claim':'Pool depends on room.', 'source_quote':'Pool depends on room.', 'facet':'SDD', 'relation':'states'}],
            'relations':[{'src':'c2','dst':'c1','type':'depends-on','claim':'Pool depends on room.',
                          'source_quote':'Pool depends on room.','facet':'SDD','relation':'depends-on'}], 'complete':True})

    def judge(self, state, texts, question, **kwargs):
        self.calls['judge'] += 1
        self.assertLessEqual(len(texts), 20)
        self.assertIn('Room is nullable.', state['source'])
        return [{'choice':'supported'} for _ in texts]

    def runjob(self, **kwargs):
        return sem.run(self.receipt, self.plan, self.rh, proposer=kwargs.get('proposer', self.proposer), judge=kwargs.get('judge', self.judge))

    def preview(self, result):
        return sem.preview(self.receipt, self.plan, self.rh, result['resultsPath'], result['resultsSha256'])

    def test_atomic_claims_relations_accounting_and_resume(self):
        result = self.runjob()
        proposed = self.preview(result)
        self.assertEqual(len(proposed['fragments']), 2)
        self.assertEqual(proposed['summary']['candidateDispositions'], {'covered_by_semantic_result': len(self.plan['candidates'])})
        self.assertEqual(proposed['fragments'][0]['source']['originKind'], 'generated_semantic')
        self.assertTrue(proposed['fragments'][0]['source']['semanticRelations'])
        self.assertTrue(proposed['summary']['semanticAccountingComplete'])
        self.assertFalse(proposed['summary']['wholeComplete'])
        self.runjob()
        self.assertEqual(self.calls, {'proposer':1, 'judge':1})

    def test_unknown_outcome_no_automatic_replay(self):
        def failure(*args):
            self.calls['proposer'] += 1
            raise TimeoutError()
        result = self.runjob(proposer=failure)
        self.runjob()
        self.assertEqual(self.calls, {'proposer':1, 'judge':0})
        self.assertFalse(self.preview(result)['fragments'])

    def test_coverage_judge_independent_of_generator(self):
        def judge(state, texts, question, **kwargs):
            return [{'choice':'supported'} for _ in texts[:-1]] + [{'choice':'uncertain'}]
        # Distinct claims on subsequent pages are required; defer rather than silently
        # collapsing repeated claims generated by this intentionally bad fake.
        result = self.runjob(judge=judge)
        self.assertEqual(result['roleUsage']['judge'], 1)
        proposed = self.preview(result)
        self.assertEqual(len(proposed['fragments']), 2)
        self.assertFalse(proposed['summary']['semanticAccountingComplete'])

    def test_role_cap_and_reservation_before_call(self):
        directory = self.root/'.local/job/probe'
        with self.assertRaises(ValueError): sem.reserve(self.root/'.local/job', directory, {}, 'judge', {'judge':4244})
        self.assertFalse(directory.exists())
        def check(packet, directory):
            self.assertTrue((directory/'proposer-reservation.json').exists())
            return self.proposer(packet,directory)
        self.runjob(proposer=check)

    def test_immutable_hash_and_outside_root_guards(self):
        with self.assertRaises(ValueError): plan.immutable(self.root/'request.json', {})
        with self.assertRaises(ValueError): plan.local(self.root, self.root.parent/'outside')
        (self.root/'escape').symlink_to(self.root/'request.json')
        with self.assertRaises(ValueError): plan.local(self.root,self.root/'escape')
        with self.assertRaises(ValueError): plan.context(self.root/'.local/job/receipt.json', '0'*64)
        self.assertEqual(self.calls, {'proposer':0,'judge':0})

    def test_missing_original_never_uses_candidate_snippets(self):
        request = {**self.request, 'datasets': [{**self.request['datasets'][0], 'bundle': str(self.root/'absent')}]}
        actual = plan.build_plan(request, self.request_hash)
        self.assertTrue(actual['blockers'])
        self.assertFalse(actual['batches'])
        self.assertEqual(set(c['reason'] for c in actual['candidates']), {'original_bundle_missing_inside_root'})
        self.assertIsNone(actual['summary']['privacyHeldDocuments'])

    def test_structured_parent_and_lossless_text_limits(self):
        text = ('a'*8999+'\n')*5
        spans, reason = plan.source_ranges(text, '.md')
        self.assertIsNone(reason)
        self.assertEqual(''.join(text[a:b] for a,b in spans), text)
        spans, reason = plan.source_ranges(json.dumps({'data':'x'*19000}), '.json')
        self.assertEqual(reason,'structured_parent_input_limit')
        self.assertFalse(spans)
        self.assertEqual(plan.source_ranges('<!DOCTYPE x><x/>','.xml')[1], 'unsafe_xml_entity')

    def test_framework_not_excluded_or_business_truth(self):
        self.assertEqual(plan.role('lazy-harness-framework-or-context'), 'framework-context')
        self.assertEqual(plan.role('lazy-harness-host-knowledge-record'), 'host-operational')
        # The manifest, not a model, owns these role assignments.
        self.plan['batches'][0]['sourceRole'] = 'framework-context'
        result = self.runjob()
        proposed = self.preview(result)
        self.assertEqual(proposed['fragments'][0]['source']['sourceRole'],'framework-context')
        self.assertEqual(proposed['fragments'][0]['source']['truthPromotion'],'none')

    def test_unbound_quote_and_relation_rejected(self):
        data = json.loads(self.proposer({},None))
        data['claims'][0]['source_quote'] = 'invented'
        with self.assertRaises(ValueError): sem.checked_proposal(data,self.plan['batches'][0])
        data = json.loads(self.proposer({},None)); data['relations'][0]['src']='absent'
        with self.assertRaises(ValueError): sem.checked_proposal(data,self.plan['batches'][0])

    def test_preview_tamper_rejected(self):
        result = self.runjob()
        p = next((self.root/'.local/job/pages').glob('*/*/judge.json'))
        p.write_text('{}')
        with self.assertRaises(ValueError): self.preview(result)

    def test_existing_register_and_readback_consumer(self):
        proposed = self.preview(self.runjob())
        db = MagicMock(spec=['dsn', 'assert_environment']); db.dsn = 'fixture'
        cur = MagicMock()
        # registration first selects host then exact ids; no updates/deletes permitted.
        cur.fetchone.return_value = ('/trusted',)
        cur.fetchall.return_value = []
        connection = MagicMock()
        connection.__enter__.return_value.cursor.return_value.__enter__.return_value = cur
        import store_pg, worker_tools
        with patch.object(store_pg,'connect',return_value=connection), patch.object(store_pg,'next_seq',return_value=1):
            result = sem.host_store.register(db,proposed,apply=True)
            self.assertEqual(result['new'],2)
            sql = ' '.join(str(call) for call in cur.mock_calls).lower()
            self.assertNotIn('delete from',sql); self.assertNotIn('update knowledge',sql)
            self.assertIn('semantic-reference',sql)
        rendered = worker_tools._render([{'id':f['id'],'text':f['text'],'domain':'semantic-reference',
                  'seq':i,'alias':f'semantic-reference-{i}','kind':'fact','confidence':'candidate',
                  'reference_use': {'originKind':'generated_semantic','sourceRole':f['source']['sourceRole'],
                                    'truthPromotion':'none','authorOwnership':'unverified'}} for i,f in enumerate(proposed['fragments'])])
        self.assertIn('generated_semantic','\n'.join(rendered))
        self.assertIn('Room is nullable.','\n'.join(rendered))

    def test_readback_and_two_task_whole_completion_requires_preservation(self):
        proposed = self.preview(self.runjob())
        # Assign the two fixture claims to distinct task roles for the oracle test.
        proposed['fragments'][0]['source']['sourceRole'] = 'med-business-reference'
        proposed['fragments'][1]['source']['sourceRole'] = 'host-operational'
        db = MagicMock(spec=['dsn','endpoint','assert_environment']); db.dsn='fixture'; db.endpoint=('fixture',1,'db','user')
        before = {'host':'fixture-med','endpointFingerprint':plan.fingerprint(db.endpoint),
                  'fragments':{str(i):'unchanged' for i in range(25989)}, 'vectors':{}, 'history':{}, 'receiptSha256':self.rh}
        bp = self.root/'.local/job/protected-db.json'; bh = plan.immutable(bp,before)
        tasks = {'receiptSha256':self.rh,'baselinePath':str(bp),'baselineSha256':bh,'tasks':[]}
        for i,f in enumerate(proposed['fragments']):
            tasks['tasks'].append({'taskId':str(i),'sourceRole':f['source']['sourceRole'],'question':'Which constraint applies?',
                'evidence':[{'fragmentId':f['id'],'claimSha256':sem.review.sha256_text(f['text']),
                             'quoteSha256':f['source']['evidence_refs'][0]['sourceQuoteHash']}]})
        tp=self.root/'.local/job/tasks.json'; th=plan.immutable(tp,tasks)
        observed={'exactIds':[f['id'] for f in proposed['fragments']], 'registered':{'new':0},'vectors':2,
                  'rendered':'\n'.join(f['text'] for f in proposed['fragments']), 'renderSha256':'fixture'}
        with patch.object(sem,'readback',return_value=observed),patch.object(sem,'protected_snapshot',return_value=before):
            self.assertTrue(sem.dogfood(db,self.receipt,proposed,tp,th)['wholeComplete'])
        after={**before,'fragments':{**before['fragments'],'0':'changed'}}
        with patch.object(sem,'readback',return_value=observed),patch.object(sem,'protected_snapshot',return_value=after):
            self.assertFalse(sem.dogfood(db,self.receipt,proposed,tp,th)['wholeComplete'])


if __name__ == '__main__': unittest.main()

