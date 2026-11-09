"""Task370 offline: host code evidence collection and code-consistency review contract (fake model)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'scale-04'))
import source_code_evidence as ev
import code_consistency_review as cr

SOURCE = ('# DDD: leave\n## Rule digest\n- Must:\n  - only when hireDate is absent may accrual fall back\n'
          '## Implementation map\n- `src/main/utils/annualLeave.ts`\n  - `accrued(...)` computes months\n'
          '- Related records:\n  - `.lazy-harness/behavior/leave-modal.md`\n- outside `../etc/passwd.ts`\n')
CODE = 'export function accrued(b, c, h) {\n  if (!h) return months(b, c);\n  return Math.min(months(h, c), 11);\n}\n'


class Evidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); root = Path(self.tmp.name)
        self.host = root / 'host'; (self.host / 'src/main/utils').mkdir(parents=True)
        (self.host / 'src/main/utils/annualLeave.ts').write_text(CODE)
        (self.host / 'src/renderer').mkdir(parents=True); (self.host / 'src/renderer/Modal.tsx').write_text('x\n')
        self.v1 = root / 'v1'; (self.v1 / 'behavior').mkdir(parents=True)
        (self.v1 / 'behavior/leave-modal.md').write_text('- `src/renderer/Modal.tsx`\n- `src/missing/Gone.ts`\n')

    def tearDown(self):
        self.tmp.cleanup()

    def collect(self, **kw):
        return ev.collect(SOURCE, self.v1, self.host, commit_fn=lambda r: 'abc123', **kw)

    def test_only_referenced_files_inside_host_root(self):
        e = self.collect()
        self.assertEqual([f['path'] for f in e['files']], ['src/main/utils/annualLeave.ts', 'src/renderer/Modal.tsx'])
        self.assertEqual(e['host_commit'], 'abc123'); self.assertEqual(e['related_records'], ['behavior/leave-modal.md'])
        self.assertNotIn('../etc/passwd.ts', e['referenced'])
        self.assertEqual(self.collect(max_files=1)['files'][0]['id'], 'F1')
        with self.assertRaises(ValueError): ev.collect(SOURCE, self.v1, self.host / 'nope', commit_fn=lambda r: 'x')

    def test_code_refs_resolve_exact_lines(self):
        e = self.collect()
        self.assertEqual(ev.resolve_code_refs(e, ['F1:L2'])[0]['quote'], '  if (!h) return months(b, c);')
        self.assertEqual(e['files'][0]['symbols'], ['accrued'])
        for bad in (['F1:L9'], ['F3:L1'], ['F1:L2-L2'], ['L2'], ['F1:L2', 'F1:L2']):
            with self.assertRaises(ValueError): ev.resolve_code_refs(e, bad)

    def review(self, answer):
        e = self.collect(); calls = []
        def complete(req):
            calls.append(req)
            return {'ok': True, 'text': json.dumps(answer), 'provenance': {'provider': 'p', 'model': 'm', 'role': req['role'],
                    'input_binding': req['inputBinding'], 'source_binding': req['sourceBinding'], 'response_id': 'r1'}}
        unit = {'host_id': 'h', 'target_expression': 'employee', 'content': 'c', 'atomic_child': {'claim': 'fallback', 'conditions': [], 'force': 'permission'}}
        return cr.review(unit, SOURCE, 'Q1/Q2 held', e, cr.CodeConsistencyPolicy('h', 'p', 'm', complete)), calls

    def test_verdict_mapping_and_evidence(self):
        base = {'answer': 'fallback has no cap', 'doc_refs': ['L4'], 'code_refs': ['F1:L2'], 'reason': 'r'}
        out, calls = self.review({**base, 'verdict': 'agree'})
        self.assertEqual(out['outcome'], 'resolve'); self.assertEqual(out['code_evidence'][0]['file'], 'src/main/utils/annualLeave.ts')
        data = json.loads(calls[0]['context']['messages'][0]['content'])['data']
        self.assertTrue(data['code_files'][0]['lines'].startswith('L1 export')); self.assertEqual(data['host_commit'], 'abc123')
        self.assertEqual(data['code_files'][0]['excerpt_spans'], [[1, 4]])
        self.assertEqual(self.review({**base, 'verdict': 'code-only', 'doc_refs': []})[0]['outcome'], 'conflict')
        self.assertEqual(self.review({**base, 'verdict': 'disagree'})[0]['outcome'], 'conflict')
        self.assertEqual(self.review({**base, 'verdict': 'doc-only', 'code_refs': []})[0]['outcome'], 'resolve')
        self.assertEqual(self.review({'verdict': 'neither', 'answer': '', 'doc_refs': [], 'code_refs': [], 'reason': 'silent'})[0]['outcome'], 'hold')

    def test_missing_evidence_or_bad_refs_fail_closed(self):
        base = {'answer': 'a', 'doc_refs': ['L4'], 'code_refs': ['F1:L2'], 'reason': 'r'}
        for bad in ({**base, 'verdict': 'agree', 'code_refs': []}, {**base, 'verdict': 'agree', 'answer': ''},
                    {**base, 'verdict': 'agree', 'code_refs': ['F1:L99']}, {**base, 'verdict': 'maybe'}, {**base, 'verdict': 'agree', 'extra': 1}):
            with self.assertRaises(ValueError): self.review(bad)


class ResolutionMeaning(unittest.TestCase):
    def test_resolution_changes_semantic_unit_only_when_present(self):
        import source_role_contract as c
        unit = {'content': 'c', 'target_expression': 't', 'source_ranges': [[1, 1]]}
        self.assertNotIn('migration_resolution', c.semantic_unit(unit))
        res = {'verdict': 'agree', 'answer': 'a', 'doc_evidence': [], 'code_evidence': [], 'host_commit': 'x'}
        self.assertNotEqual(c.semantic_unit({**unit, 'migration_resolution': res}), c.semantic_unit(unit))
        self.assertEqual(c.semantic_unit({**unit, 'migration_resolution': res})['migration_resolution'], res)


if __name__ == '__main__':
    unittest.main()
