"""Read-only closed page selection from pinned actual decomposition DATA."""
import copy
import unittest
from pathlib import Path
from uuid import UUID

from s003_page_case import load_page_selection, CLAIM, HOST, DOMAIN, SUBJECT_ID


class PageProfile(unittest.TestCase):
    def setUp(self):
        self.selection = load_page_selection(Path(__file__).resolve().parents[2])

    def test_exact_prior_page_hypothesis_and_current_uuid(self):
        selected = self.selection
        self.assertEqual(selected.unit["atomic_child"]["claim"], CLAIM)
        self.assertEqual(str(UUID(selected.case.unit_id)), selected.case.unit_id)
        self.assertEqual(selected.case.identity(), {"host_id": HOST, "domain": DOMAIN, "subject_id": SUBJECT_ID})
        self.assertEqual(selected.unit["atomic_child"]["parent_id"], "50295244-2f77-40c0-b1b7-15bb023c5ca8")
        self.assertNotIn("subject_type", selected.unit)
        self.assertIn("page = 1", selected.check())

    def test_hypothesis_mutation_is_not_new_permission(self):
        self.selection.unit["atomic_child"]["conditions"].clear()
        with self.assertRaisesRegex(ValueError, "frozen S003"):
            self.selection.check()

    def test_writer_can_only_see_selected_unit_source_and_identity(self):
        s = self.selection
        packet = {"source": s.check(), "unit": copy.deepcopy(s.unit),
                  "chosen_domain": {"name": DOMAIN},
                  "chosen_subject": {"name": "자동완성", "identity_ref": s.case.identity()}}
        self.assertTrue(s.check_write(packet))
        packet["chosen_subject"]["identity_ref"]["subject_id"] = s.case.unit_id
        with self.assertRaises(ValueError):
            s.check_write(packet)


class SubscriptionLease(unittest.TestCase):
    def test_new_case_preserves_history_and_other_limits(self):
        from s003_page_case import subscription_lease
        prior = [{'id':str(i),'account':'subscription','model':'Luna','state':'done','seconds':1} for i in range(244)]
        snapshot = copy.deepcopy(prior)
        inherited = {'calls':42,'seconds':30000,'per_call_seconds':180}
        bound, evidence = subscription_lease(prior,inherited)
        self.assertEqual(bound,{'calls':246,'seconds':30000,'per_call_seconds':180})
        self.assertEqual(evidence['new_calls_upper'],2)
        self.assertEqual(prior,snapshot)
        self.assertEqual(inherited['calls'],42)

    def test_uncertainty_and_time_exhaustion_are_not_cleared(self):
        from s003_page_case import subscription_lease
        row={'id':'old','account':'subscription','model':'Luna','state':'reserved','seconds':1}
        with self.assertRaises(ValueError):subscription_lease([row],{'calls':42,'seconds':30000,'per_call_seconds':180})
        row['state']='done';row['seconds']=29999
        with self.assertRaises(ValueError):subscription_lease([row],{'calls':42,'seconds':30000,'per_call_seconds':180})


if __name__ == "__main__":
    unittest.main()
