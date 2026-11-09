"""Task372 offline: opt-in placement scope for the domain review (document-only related v1 records)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'scale-04'))
import domain_source_review as dr
import source_code_evidence as sce


class PlacementScope(unittest.TestCase):
    def test_related_scope_reads_titles_and_digest_scope(self):
        with tempfile.TemporaryDirectory() as d:
            v1 = Path(d); (v1 / 'behavior').mkdir()
            (v1 / 'behavior/appointment-header-patient-search.md').write_text('# Appointment header patient search\n\n## Rule digest\n\n- Status: active\n- Scope: host-project\n- Aliases:\n  - AppointmentSearch\n- Applies when:\n  - changing the shared Appointment header search for reservation or treatment sheets\n- Must:\n  - x\n')
            out = sce.related_scope('see `.lazy-harness/behavior/appointment-header-patient-search.md`', v1)
            self.assertEqual(out[0]['title'], 'Appointment header patient search')
            self.assertIn('AppointmentSearch', out[0]['scope']); self.assertIn('reservation or treatment sheets', out[0]['scope'])
            self.assertNotIn('Must', out[0]['scope'])

    def test_protocol_and_request_are_opt_in(self):
        base = dr.DomainReviewPolicy('h', 'p', 'm', lambda r: None, dr.TECHNICAL_POLICY)
        self.assertEqual(dr.protocol(base)[1], dr.TECHNICAL_PROMPT)
        scoped = dr.DomainReviewPolicy('h', 'p', 'm', lambda r: None, dr.TECHNICAL_POLICY, placement_scope=lambda u, s: [])
        schema, prompt, system = dr.protocol(scoped)
        self.assertEqual(prompt, dr.TECHNICAL_PROMPT + dr.SCOPE_SUFFIX); self.assertTrue(system.endswith(dr.SCOPE_GUIDANCE))
        with self.assertRaises(ValueError):
            dr.protocol(dr.DomainReviewPolicy('h', 'p', 'm', lambda r: None, dr.SEMANTIC_POLICY, placement_scope=lambda u, s: []))


class CodePlacement(unittest.TestCase):
    def test_conflict_hold_reason(self):
        self.assertEqual(dr.hold_reason({'area_scope': 'PLACEMENT-CONFLICT: doc 자동완성 vs code 예약 screens/Appointment/x.tsx'}),
                         'placement conflict: doc 자동완성 vs code 예약 screens/Appointment/x.tsx')
        self.assertEqual(dr.hold_reason({'area_scope': 'unclear'}), 'SDK domain uncertainty HOLD')

    def test_code_locations_compact_and_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            host = Path(d) / 'host'; v1 = Path(d) / 'v1'
            f = host / 'src/screens/Appointment/components/AppointmentSearch.tsx'; f.parent.mkdir(parents=True)
            f.write_text('\n'.join('line %d' % i for i in range(1, 40)))
            v1.mkdir(); before = f.read_bytes()
            out = sce.code_locations('see `src/screens/Appointment/components/AppointmentSearch.tsx`', v1, host, commit_fn=lambda r: 'c0')
            self.assertEqual(out['host_commit'], 'c0')
            self.assertEqual(out['files'][0]['path'], 'src/screens/Appointment/components/AppointmentSearch.tsx')
            self.assertLessEqual(len(out['files'][0]['excerpt'].splitlines()), 8)
            self.assertEqual(f.read_bytes(), before)

    def test_code_requires_scope(self):
        pol = dr.DomainReviewPolicy('h', 'p', 'm', lambda r: None, dr.TECHNICAL_POLICY, placement_code=lambda u, s: {'host_commit': 'c', 'files': []})
        unit = {'host_id': 'h', 'source_ranges': [[1, 1]], 'content': 'c', 'target_expression': 't'}
        with self.assertRaises(ValueError):
            dr.build_request(unit, 'x', [], None, pol)


if __name__ == '__main__':
    unittest.main()
