"""Actual R12 multilingual citation regression; no new model or DB effects."""
import copy,hashlib,json,unittest
from pathlib import Path
import source_grounding as g
ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'.local/g16-p6-minlive/unit1-local-operator-01/r12-positive-03/owned-unit1-job-_16xl778/result.json'
@unittest.skipUnless(DATA.is_file(),'host-local actual03 evidence is not distributed')
class SourceUnitCitations(unittest.TestCase):
 def original(self):
  v=json.loads(DATA.read_text())['values'];fact=copy.deepcopy(v['fact']);fact.update(fact.pop('source_reference_history')[-1]);return v,fact
 def test_actual_translation_keeps_exact_source_unit_not_numeric_alias_line(self):
  v,fact=self.original();result=copy.deepcopy(v['checked']);self.assertEqual(result['sentence']['support_ranges'],[[12,12]])
  self.assertFalse(g.repair_citations(fact,result,v['text']))
  self.assertEqual(fact['source_ranges'],[[34,34]]);self.assertEqual(result['sentence']['support_ranges'],[[34,34]])
  self.assertEqual(result['sentence']['citation_status'],'preserved-source-unit')
  self.assertEqual(fact['source_unit']['source_ranges'],[[34,34]])
 def test_tampered_quote_does_not_get_source_unit_preservation(self):
  v,fact=self.original();fact['evidence_refs'][0]['quote']='not original';result=copy.deepcopy(v['checked']);g.repair_citations(fact,result,v['text']);self.assertNotEqual(result['sentence']['citation_status'],'preserved-source-unit')
 def test_failed_Q1_never_preserves_or_repairs(self):
  v,fact=self.original();before=copy.deepcopy(fact);result=copy.deepcopy(v['checked']);result['sentence']['status']='held';self.assertFalse(g.repair_citations(fact,result,v['text']));self.assertEqual(fact,before)
 def test_legacy_without_source_unit_keeps_existing_locator_behavior(self):
  v,fact=self.original();fact.pop('source_unit');result=copy.deepcopy(v['checked']);self.assertTrue(g.repair_citations(fact,result,v['text']));self.assertEqual(fact['source_ranges'],[[12,12]])
if __name__=='__main__':unittest.main()
