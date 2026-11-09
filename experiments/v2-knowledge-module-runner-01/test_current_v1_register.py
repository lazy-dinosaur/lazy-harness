import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current_v1_import as importer
import current_v1_register as reg
import current_v1_review as review
from test_current_v1_review import make_actual_bundle_with_docs


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bundle, self.mhash = make_actual_bundle_with_docs(self.root, [("docs/reference.md", "# Contract\nRoom hint is not assigned staff.\n")])
        # Real uncertainty remains in the immutable source, not rewritten as owned.
        mp = self.bundle / "manifest.json"
        m = json.loads(mp.read_text())
        m["inventory"][0]["ownership"] = "owned-or-uncertain:project-doc-review-required"
        m["inventory"][0]["disposition"] = "captured_needs_review"
        mp.write_text(json.dumps(m))
        self.mhash = reg.digest(mp)
        (self.bundle / "receipt.json").write_text(json.dumps({"manifestSha256": self.mhash, "stats": m["stats"]}))
        importer.import_bundle(self.bundle, self.root / "ingest", expected_manifest_sha256=self.mhash, expected_source_root="/trusted/source")
        self.ingestion = self.root / "ingest/v1-source-capture-test"
        _, cs, _ = review.load_ingestion(self.ingestion)
        self.gids = list(review.group_candidates(cs))
        self.directory = self.root / "review-01"
        self.auth = {"schemaVersion": "current-v1-reference-use/v1", "host": "fixture-reference", "sourceRoot": "/trusted/source",
            "sourceVersion": "v1-source-capture-test", "manifestSha256": self.mhash, "approvedReferenceUse": "user-approved-reference",
            "truthPromotion": "none", "confidence": "candidate", "authorOwnership": "unverified",
            "paths": ["docs/reference.md"], "groupIds": self.gids, "reviewDirectory": str(self.directory)}
        self.receipt = self.root / "authorization.json"
        self.write_auth()

    def write_auth(self):
        self.receipt.write_text(json.dumps(self.auth))
        self.rhash = reg.digest(self.receipt)

    def context(self, host="fixture-reference"):
        return reg.context(self.receipt, self.rhash, self.ingestion, self.bundle, host)

    def recover(self, proposer=None):
        auth, groups = self.context()
        def default(packet):
            return json.dumps({"candidates": [{"claim": "Room hint is not assigned staff.", "source_quote": "Room hint is not assigned staff.", "facet": "SDD", "relation": "states"}]})
        calls = []
        def judge(state, texts, question, **kwargs):
            calls.append(len(texts))
            return [{"choice": "supported", "probabilities": {"supported": 1.0}} for _ in texts]
        summary = reg.recover(auth, groups, self.directory, self.rhash, proposer=proposer or default, judge=judge)
        return auth, groups, summary, calls

    def plan(self):
        auth, groups, summary, _ = self.recover()
        return reg.preview(auth, groups, self.directory / "results.jsonl", summary["resultsSha256"], self.rhash)

    def test_supported_candidate_preserves_pending_authority(self):
        plan = self.plan()
        self.assertEqual(plan["summary"]["eligibleClaims"], 1)
        source = plan["fragments"][0]["source"]
        self.assertEqual(source["truthPromotion"], "none")
        self.assertEqual(source["confidence"], "candidate")
        self.assertIn("owned-or-uncertain:project-doc-review-required", source["originalOwnership"])
        self.assertEqual(source["authorOwnership"], "unverified")

    def test_public_render_marks_candidates_and_reference_uncertainty(self):
        import worker_tools
        f = {"id": "fixture", "alias": "emr-1", "revision": 1, "kind": "fact", "domain": "emr", "seq": 1,
             "text": "Room hint", "confidence": "candidate", "reference_use": {"authorOwnership": "unverified",
             "truthPromotion": "none", "locator": "docs/reference.md:1-2"}}
        text = "\n".join(worker_tools._render([f]))
        for term in ("candidate", "user-approved-reference", "author=unverified", "truthPromotion=none", "docs/reference.md:1-2"):
            self.assertIn(term, text)

    def test_foreign_host_before_calls(self):
        with self.assertRaises(ValueError): self.context("foreign-host")

    def test_unapproved_path(self):
        self.auth["paths"] = ["docs/other.md"]
        self.write_auth()
        with self.assertRaises(ValueError): self.context()

    def test_receipt_tamper(self):
        self.receipt.write_text("{}")
        with self.assertRaises(ValueError): self.context()

    def test_snapshot_tamper(self):
        m = json.loads((self.bundle / "manifest.json").read_text())
        (self.bundle / m["inventory"][0]["contentRef"]).write_text("tampered")
        with self.assertRaises(Exception): self.context()

    def test_budget_and_replay_no_calls(self):
        auth, groups, summary, calls = self.recover()
        self.assertEqual(summary["counts"]["proposerCalls"], 1)
        self.assertEqual(summary["counts"]["judgeCalls"], 1)
        with self.assertRaises(FileExistsError):
            reg.recover(auth, groups, self.directory, self.rhash, proposer=lambda _: self.fail("paid replay"))
        with self.assertRaises(ValueError):
            reg.recover(auth, groups, self.root / "different", self.rhash)
        self.assertEqual(calls, [1])

    def test_failed_proposer_counted_without_retry(self):
        calls = []
        def fail(packet):
            calls.append(1)
            raise RuntimeError("private provider diagnostic")
        _, _, summary, judges = self.recover(fail)
        self.assertEqual(len(calls), 1)
        self.assertEqual(summary["counts"]["proposerCalls"], 1)
        self.assertEqual(judges, [])
        self.assertNotIn("private provider", (self.directory / "results.jsonl").read_text())

    def test_oldhash_unsafe_uncertain_tamper_excluded(self):
        auth, groups, summary, _ = self.recover()
        results = self.directory / "results.jsonl"
        original = json.loads(results.read_text())
        for change, reason in [(lambda c: c.pop("claim"), "payload_missing"),
                (lambda c: c.update(claim="password=secret"), "payload_invalid"),
                (lambda c: c.update(claim="different"), "payload_hash_mismatch"),
                (lambda c: c.update(status="uncertain"), "not_supported"),
                (lambda c: c.update(status="unsupported"), "not_supported")]:
            row = copy.deepcopy(original)
            change(row["verifiedCandidates"][0])
            results.write_text(json.dumps(row) + "\n")
            plan = reg.preview(auth, groups, results, reg.digest(results), self.rhash)
            self.assertEqual(plan["summary"]["eligibleClaims"], 0)
            self.assertEqual(plan["summary"]["excluded"], {reason: 1})
        with self.assertRaises(ValueError): reg.preview(auth, groups, results, summary["resultsSha256"], self.rhash)

    def test_range_and_foreign_group_fail_closed(self):
        auth, groups, _, _ = self.recover()
        results = self.directory / "results.jsonl"
        original = json.loads(results.read_text())
        for change in [lambda row: row["sourceProof"].update(lineStart=99), lambda row: row.update(groupId="foreign")]:
            row = copy.deepcopy(original)
            change(row)
            results.write_text(json.dumps(row) + "\n")
            with self.assertRaises(ValueError): reg.preview(auth, groups, results, reg.digest(results), self.rhash)


if __name__ == "__main__":
    unittest.main()
