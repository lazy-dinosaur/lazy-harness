"""Deterministic transport/admission regressions, not model semantic accuracy tests."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).parent/'scale-04'))
import source_modality as sm
import active_judgements as aj
import place_write as pw

class Modality(unittest.TestCase):
    def setUp(self):
        self.unit={'content':'Store gate policy', 'target_expression':'Gate', 'source_ranges':[[3,3]]}
        self.source='# Gate\nRequired behavior:\nThe gate must remain closed.\n'
    def receipt(self, mode, sentence='Gate must remain closed.', kind='constraint'):
        def choose(role,state,options):
            self.assertIn(role,('fidelity','modality')); self.assertEqual(state['source'],self.source)
            self.assertEqual(state['unit']['source_ranges'],[[3,3]])
            return {k:float(k==('supported' if role=='fidelity' else mode)) for k in options}
        return sm.review(choose,self.unit,sentence,kind,self.source)
    def test_wrong_mode_fact_fails_before_record(self):
        record=Mock()
        r=self.receipt('mismatch','Gate is closed.','fact')
        with self.assertRaisesRegex(ValueError,'E_SOURCE_MODALITY'):
            sm.require(r,self.unit,'Gate is closed.','fact',self.source);record()
        record.assert_not_called()
    def test_normative_constraint_valid_and_binding_drift_rejected(self):
        r=self.receipt('obligation');sm.require(r,self.unit,'Gate must remain closed.','constraint',self.source)
        for text,kind,source in [('Gate is closed.','constraint',self.source),('Gate must remain closed.','fact',self.source),('Gate must remain closed.','constraint',self.source+'drift')]:
            with self.assertRaises(ValueError):sm.require(r,self.unit,text,kind,source)
    def test_description_and_definition_not_forced_to_constraint(self):
        for mode,kind,text in [('description','fact','Gate is blue.'),('definition','term','Gate means an access barrier.')]:
            r=self.receipt(mode,text,kind);sm.require(r,self.unit,text,kind,self.source)
    def test_structural_kind_mismatch_even_when_model_claims_obligation(self):
        r=self.receipt('obligation','Gate is closed.','fact')
        with self.assertRaises(ValueError):sm.require(r,self.unit,'Gate is closed.','fact',self.source)
    def test_antecedent_and_full_source_survive_native_projection(self):
        state={'unit':self.unit,'source':self.source,'sentence':'Gate must remain closed.', 'written_kind':'constraint','modality_version':sm.VERSION}
        body=aj.bind_body('selection',{'model':'jev','state':state,'questions':{'m0':{'type':'choice','instructions':sm.QUESTION,'criteria':sm.CRITERIA}}})
        aj.verify_body(body);self.assertEqual(body['state']['source'],self.source)
        self.assertEqual(body['state']['written_kind'],'constraint')
        self.assertIn('antecedents',body['questions']['m0']['instructions'])
    def test_unit_or_missing_receipt_drift_rejects(self):
        r=self.receipt('obligation');unit=copy.deepcopy(self.unit);unit['source_ranges']=[[2,3]]
        for receipt,u in [(None,self.unit),(r,unit)]:
            with self.assertRaises(ValueError):sm.require(receipt,u,'Gate must remain closed.','constraint',self.source)
    def test_kind_receives_source_and_runs_separate_modality_role(self):
        seen=[]
        def choose(role,state,opts):
            seen.append((role,state));return {k:float(k==({'kind':'constraint','fidelity':'supported','modality':'obligation'}[role])) for k in opts}
        answer={'fact':'Gate must remain closed.'};result=pw.fact_kind(type('P',(),{'choose':staticmethod(choose)})(),self.unit,answer,source=self.source)
        self.assertEqual(result['choice'],'constraint');self.assertEqual([r for r,s in seen],['kind','fidelity','modality'])
        self.assertEqual(seen[0][1]['source'],self.source)
        sm.require(answer['_source_modality'],self.unit,answer['fact'],'constraint',self.source)
    def test_exact_task306_scope_loss_blocks_before_record_despite_old_modality_pass(self):
        source=(Path(__file__).parent/'scale-04/v1/domain/annual-leave-deduction-policy.md').read_text()
        unit={'content':source.splitlines()[5],'source_ranges':[[6,6]],'target_expression':'annual leave balance'}
        bad='휴가는 APPROVED 상태에서는 연차 잔여 일수를 감소시키고 신청 시점의 PENDING 상태에서는 감소시키지 않는다.'
        good='IF 휴가는 활성 상태다 AND 휴가의 하위 유형은 연차 차감 대상이다 AND 휴가의 상태는 APPROVED다 THEN 휴가는 연차 잔여 일수를 차감해야 한다.'
        record=Mock()
        def judged(sentence,kind,mode,fidelity):
            def choose(role,state,options):
                self.assertEqual(state['source'],source)
                body=aj.bind_body('selection',{'model':'jev','state':state,'questions':{'f':{'type':'choice','instructions':pw.choice_question(role),'criteria':options}}})
                aj.verify_body(body)
                self.assertEqual(body['state']['source_structure']['selected'][0]['quote'],unit['content'])
                return {k:float(k==(fidelity if role=='fidelity' else mode)) for k in options}
            return sm.review(choose,unit,sentence,kind,source)
        old_pass=judged(bad,'fact','description','mismatch')
        with self.assertRaises(ValueError):sm.require(old_pass,unit,bad,'fact',source);record()
        record.assert_not_called()
        # Mocked judgments test transport/admission, NOT semantic accuracy; real pair is separately probed.
        accepted=judged(good,'constraint','obligation','supported')
        sm.require(accepted,unit,good,'constraint',source)
        self.assertIn('only from active',source)
    def test_invalid_probability_vector_rejects(self):
        with self.assertRaises(ValueError):sm.review(lambda *a:{'obligation':float('nan')},self.unit,'Gate closes.','fact',self.source)

if __name__=='__main__':unittest.main()
