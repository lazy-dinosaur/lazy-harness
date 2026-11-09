import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from dataclasses import replace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current_v1_host_knowledge as host
import current_v1_import as intake
import current_v1_register as reg
import current_v1_review as review
from test_current_v1_review import make_actual_bundle_with_docs


def split(units):
    return [[(0, len(u['text']))] for u in units]


class HostKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bundle, _ = make_actual_bundle_with_docs(self.root, [('.lazy-harness/ssot/room.md',
            '# Room\n\n## Rule digest\n- Status: historical\n- Layer: SSOT\nRoom primaryTherapistId is nullable, a user-changeable hint, not assignedStaffId.\n')])
        p = self.bundle / 'manifest.json'
        m = json.loads(p.read_text())
        for r in m['inventory']:
            r.update(sourceKind=host.HOST_KIND, ownership=host.HOST_OWNER, disposition='captured_needs_review')
        p.write_text(json.dumps(m))
        mh = reg.digest(p)
        (self.bundle / 'receipt.json').write_text(json.dumps({'manifestSha256': mh, 'stats': m['stats']}))
        intake.import_bundle(self.bundle, self.root / 'intake', expected_manifest_sha256=mh, expected_source_root='/trusted/source')
        self.ingestion = self.root / 'intake/v1-source-capture-test'
        parent = {'host': 'fixture-reference', 'sourceRoot': '/trusted/source', 'sourceVersion': 'v1-source-capture-test', 'manifestSha256': mh}
        self.parent = self.root / 'parent.json'
        self.parent.write_text(json.dumps(parent))
        self.auth = {**parent, 'schemaVersion': 'current-v1-host-reference/v1', 'approvedReferenceUse': 'user-approved-reference',
            'authorOwnership': 'unverified', 'truthPromotion': 'none', 'confidence': 'candidate', 'originKind': 'source_reference',
            'parentReceipt': str(self.parent), 'parentReceiptSha256': reg.digest(self.parent),
            'documents': {r['sha256']: [r['path']] for r in m['inventory']},
            'intakeHashes': {n: reg.digest(self.ingestion / n) for n in host.ARTIFACTS}}
        self.receipt = self.root / 'auth.json'
        self.save()

    def save(self):
        self.receipt.write_text(json.dumps(self.auth))
        self.rh = reg.digest(self.receipt)

    def context(self):
        return host.context(self.receipt, self.rh, self.ingestion, self.bundle, 'fixture-reference')

    def plan(self, docs=None):
        a, d, _ = self.context()
        return host.preview(a, docs or d, self.rh, splitter=split)

    def test_source_reference_not_generated_or_confirmed(self):
        plan = self.plan()
        self.assertEqual(plan['summary']['coveredDocuments'], 1)
        f = plan['fragments'][0]
        self.assertIn('primaryTherapistId', f['text'])
        s = f['source']
        self.assertEqual(s['originKind'], 'source_reference')
        self.assertEqual(s['reviewStatus'], 'source_reference')
        self.assertEqual(s['confidence'], 'candidate')
        self.assertEqual(s['truthPromotion'], 'none')
        self.assertEqual(s['validity']['currentTruth'], 'unverified')
        self.assertIn('historical', s['evidence_refs'][0]['quote'])
        self.assertNotIn('verifier', s)
        self.assertNotIn('claimFP', s)
        self.assertEqual(plan, self.plan())

    def test_reference_eligibility_is_scoped_not_model_authority(self):
        row = {'sourceKinds': [host.HOST_KIND], 'ownership': [host.HOST_OWNER]}
        self.assertFalse(review.source_kind_eligibility(row)[0])
        self.assertTrue(review.source_kind_eligibility(row, approved_host_reference=True)[0])
        row['sourceKinds'].append('lazy-harness-framework-or-context')
        self.assertFalse(review.source_kind_eligibility(row, approved_host_reference=True)[0])

    def test_receipt_host_root_version_inventory_and_intake_guards(self):
        original = copy.deepcopy(self.auth)
        for key, value in [('host', 'foreign-host'), ('sourceRoot', '/foreign'), ('sourceVersion', 'wrong'),
                           ('documents', {}), ('truthPromotion', 'confirmed'), ('intakeHashes', {})]:
            self.auth = {**original, key: value}
            self.save()
            with self.assertRaises(ValueError): self.context()
        self.auth = original
        self.save()
        self.receipt.write_text('{}')
        with self.assertRaises(ValueError): self.context()

    def test_manifest_and_snapshot_tamper(self):
        m = json.loads((self.bundle / 'manifest.json').read_text())
        (self.bundle / m['inventory'][0]['contentRef']).write_text('fake ownership and claim')
        with self.assertRaises(ValueError): self.context()

    def test_mixed_framework_or_fake_owner_held(self):
        _, docs, _ = self.context()
        fp, obs = next(iter(docs.items()))
        for change in ({'ownership': 'verified-by-model'}, {'source_kind': 'lazy-harness-framework-or-context'},
                       {'original_relative_path': '.lazy-harness/.env'}):
            plan = self.plan({fp: [replace(obs[0], **change)]})
            self.assertEqual(plan['fragments'], [])
            self.assertEqual(plan['summary']['heldDocuments'], 1)

    def test_private_body_never_stored(self):
        _, docs, _ = self.context()
        fp, obs = next(iter(docs.items()))
        plan = self.plan({fp: [replace(obs[0], body=b'# Private\npassword=not-safe')]})
        self.assertFalse(plan['fragments'])
        self.assertNotIn('not-safe', json.dumps(plan))

    def test_malicious_xml_no_external_read(self):
        _, docs, _ = self.context()
        fp, obs = next(iter(docs.items()))
        plan = self.plan({fp: [replace(obs[0], original_relative_path='.lazy-harness/spec/unsafe.xml',
             body=b'<!DOCTYPE x [<!ENTITY x SYSTEM "file:///secret">]><x>&x;</x>')]})
        self.assertFalse(plan['fragments'])
        self.assertEqual(plan['coverage'][0]['reason'], 'unsafe-xml-entity')

    def test_opaque_graph_keeps_body_no_relation_promotion(self):
        _, docs, _ = self.context()
        fp, obs = next(iter(docs.items()))
        body = json.dumps({'id': 'legacy', 'status': 'confirmed', 'source': 'a', 'target': 'b', 'relation': 'unknown-schema'})
        plan = self.plan({fp: [replace(obs[0], original_relative_path='.lazy-harness/knowledge/graph.jsonl', body=body.encode())]})
        self.assertEqual(plan['summary']['typedRelations'], 0)
        s = plan['fragments'][0]['source']
        self.assertEqual(s['originKind'], 'source_structured')
        self.assertEqual(s['confidence'], 'candidate')
        self.assertEqual(s['evidence_refs'][0]['quote'], body)

    def test_conflict_dedup_preserves_all_event_provenance(self):
        _, docs, _ = self.context()
        fp, obs = next(iter(docs.items()))
        row = dict(id='a', event='conflict', status='held', detectedAt='yesterday', targetPath='graph.jsonl',
                   idKey='id', conflictingId='x', existingHash='old', incomingHash='new', incoming={'rule': 'candidate'})
        body = '\n'.join(json.dumps({**row, 'id': str(i), 'detectedAt': str(i)}) for i in range(3))
        plan = self.plan({fp: [replace(obs[0], original_relative_path='.lazy-harness/knowledge/graph.jsonl.conflicts.jsonl', body=body.encode())]})
        self.assertEqual(len(plan['fragments']), 1)
        self.assertEqual(len(plan['fragments'][0]['source']['occurrences']), 3)
        self.assertIn('not current or verified', plan['fragments'][0]['text'])

    def test_no_truncated_splitter_allowed(self):
        a, docs, _ = self.context()
        with self.assertRaises(ValueError):
            host.preview(a, docs, self.rh, splitter=lambda units: [[(0, 2)] for u in units])

    def test_scoped_embeddings_idempotent_no_old_fragment_ids(self):
        plan = self.plan()
        import embed, store_pg
        with patch.object(host, 'register', return_value={'new': 0}), patch.object(embed, 'PROVIDER', 'openrouter'), \
                patch.object(embed, 'MODEL_ID', 'intfloat/multilingual-e5-large@openrouter'), \
                patch.object(store_pg, 'backfill_embeddings', return_value=0) as backfill:
            runtime = type('Runtime', (), {'dsn': 'private-in-memory'})()
            self.assertEqual(host.embed_missing(runtime, plan)['generatedVectors'], 0)
            self.assertEqual(backfill.call_args.kwargs['fragment_ids'], [f['id'] for f in plan['fragments']])
            self.assertEqual(backfill.call_args.kwargs['variant'], 'ctx-v1')

    def test_public_render_source_role_and_review(self):
        import worker_tools
        f = self.plan()['fragments'][0]
        s = f['source']
        f.update(alias='host-reference-1', revision=1, domain='host-reference', seq=1, kind='fact', confidence='candidate',
                 reference_use={**s, 'locator': s['evidence_refs'][0]['locator']})
        output = '\n'.join(worker_tools._render([f]))
        for term in ('source_reference', host.HOST_KIND, 'currentTruth=unverified', 'candidate', 'author=unverified'):
            self.assertIn(term, output)


if __name__ == '__main__':
    unittest.main()
