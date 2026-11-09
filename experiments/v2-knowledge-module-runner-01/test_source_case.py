"""Source-bound document producer guards; no model/provider or DB is selected."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from source_case import SourceCase, document_producer


class DocumentProducer(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.path = Path(self.home.name) / "source.md"
        self.path.write_text("synthetic SOURCE line\n", encoding="utf-8")
        self.case = SourceCase(str(self.path), hashlib.sha256(self.path.read_bytes()).hexdigest(),
                               ((1, 1),), "owned-host", "owned-domain",
                               "1e0bec73-3c27-4aee-9e54-095509c25320",
                               "49f18b43-f606-4414-9319-a6845a128cb3")
        self.fact = {"fact": "synthetic fact", "domain": self.case.domain,
                     "subject_id": self.case.subject_id, "identity_ref": self.case.identity(),
                     "source_ranges": [[1, 1]]}
        self.record = Mock(return_value={"entry_id": "entry", "work_unit_id": self.case.unit_id})
        self.verify = Mock(return_value=True)
        self.check = Mock(return_value=[])
        self.record_unit = Mock(side_effect=lambda unit, fact, record, host, check:
                                record(self.case.payload(fact), fixed_subject=True,
                                       assigned_area=host, trusted_identity_refs=[fact["identity_ref"]]))

    def producer(self):
        return document_producer(self.case, self.fact, record_unit=self.record_unit,
                                 record=self.record, check=self.check, verify=self.verify)

    def test_existing_producer_and_server_options_are_preserved(self):
        result = self.producer()("explicit-dsn", self.case.payload(self.fact))
        self.assertEqual(result["entry_id"], "entry")
        self.verify.assert_called_once_with("explicit-dsn", self.case, self.fact)
        self.assertTrue(self.record.call_args.kwargs["fixed_subject"])
        self.assertEqual(self.record.call_args.kwargs["trusted_identity_refs"], [self.case.identity()])

    def test_source_drift_stops_before_record(self):
        admit = self.producer()
        self.path.write_text("changed SOURCE\n")
        with self.assertRaisesRegex(ValueError, "source case bytes"):
            admit("explicit", self.case.payload(self.fact))
        self.record_unit.assert_not_called()

    def test_payload_drift_stops_before_verification(self):
        admit = self.producer()
        changed = self.case.payload(self.fact)
        changed["facts"][0]["fact"] = "different"
        with self.assertRaisesRegex(ValueError, "payload drift"):
            admit("explicit", changed)
        self.verify.assert_not_called()
        self.record_unit.assert_not_called()

    def test_identity_and_range_drift_are_not_normalized(self):
        for key, value in (("domain", "other"), ("subject_id", self.case.unit_id),
                           ("identity_ref", {}), ("source_ranges", [[1, 2]])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.case.payload({**self.fact, key: value})

    def test_verification_failure_is_not_admission(self):
        self.verify.return_value = False
        with self.assertRaisesRegex(ValueError, "not verified"):
            self.producer()("explicit", self.case.payload(self.fact))
        self.record_unit.assert_not_called()

    def test_source_is_rechecked_after_verification(self):
        admit = self.producer()
        payload = self.case.payload(self.fact)
        def changed(*_):
            self.path.write_text("changed by concurrent writer\n")
            return True
        self.verify.side_effect = changed
        with self.assertRaisesRegex(ValueError, "source case bytes"):
            admit("explicit", payload)
        self.record_unit.assert_not_called()

    def test_original_fact_is_not_mutated_by_admission(self):
        import copy
        original = copy.deepcopy(self.fact)
        self.producer()("explicit", self.case.payload(self.fact))
        self.assertEqual(self.fact, original)

    def test_callable_ports_cannot_be_json_flags(self):
        with self.assertRaises(ValueError):
            document_producer(self.case, self.fact, record_unit=self.record_unit,
                              record=self.record, check=self.check, verify={"approved": True})


if __name__ == "__main__":
    unittest.main()
