import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import current_v1_import
import current_v1_review
from test_current_v1_import import make_actual_bundle, h


def make_actual_bundle_with_docs(root: Path, docs, version="v1-source-capture-test", source_root="/trusted/source"):
    bundle = root / "NEWMedivance.local" / "v2-current-v1-export" / version
    inventory = []
    total = 0
    for i, (path, body) in enumerate(docs):
        data = body.encode("utf-8")
        digest = h(data)
        ref = f"objects/sha256/{digest[:2]}/{digest[2:4]}/{digest}.utf8"
        (bundle / Path(ref).parent).mkdir(parents=True, exist_ok=True)
        (bundle / ref).write_bytes(data)
        total += len(data)
        inventory.append({"path": path, "entryKind": "file", "sourceKind": "project-document-or-linkage-evidence",
                          "ownership": "source-owned", "disposition": "captured", "reason": "fixture",
                          "contentRef": ref, "sha256": digest, "size": len(data), "mtime": "2026-10-06T00:00:00Z"})
    manifest = {"schemaVersion": "medivance-v1-source-capture-manifest/1.0", "captureVersion": version,
                "namespace": "current-v1", "root": source_root, "createdAt": "2026-10-06T00:00:00Z",
                "objectLayout": "objects/sha256/<first2>/<next2>/<sha256>.utf8",
                "stats": {"inventoryEntries": len(inventory), "objectsWritten": len(inventory), "capturedBytes": total},
                "inventory": inventory}
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    mhash = h((bundle / "manifest.json").read_bytes())
    (bundle / "receipt.json").write_text(json.dumps({"manifestSha256": mhash, "stats": manifest["stats"]}), encoding="utf-8")
    return bundle, mhash


class CurrentV1ReviewTests(unittest.TestCase):
    def _import_fixture(self, root: Path):
        bundle, mhash = make_actual_bundle(root, source_root="/trusted/source")
        out = root / "ingest"
        current_v1_import.import_bundle(bundle, out, expected_manifest_sha256=mhash,
            expected_source_root="/trusted/source", expected_namespace="current-v1")
        return bundle, mhash, out / "v1-source-capture-test"

    def test_guard_rejects_before_proposer_effects(self):
        with TemporaryDirectory() as td:
            root = Path(td); bundle, mhash, ingestion = self._import_fixture(root)
            calls = []
            def proposer(packet):
                calls.append(packet); return '{"candidates": []}', {"usageKnown": False, "usage": "unknown"}
            with self.assertRaises(ValueError):
                current_v1_review.run_pipeline(ingestion, bundle, root / "review",
                    expected_manifest_sha256="0" * 64, expected_source_root="/trusted/source", max_model_requests=1,
                    proposer=proposer, judge=lambda *a, **k: [])
            self.assertFalse(calls)
            self.assertFalse((root / "review").exists())

    def test_structural_coverage_and_request_cap_unknown_usage(self):
        with TemporaryDirectory() as td:
            root = Path(td); bundle, mhash, ingestion = self._import_fixture(root)
            def proposer(packet):
                return json.dumps({"candidates": [{"facet": "SDD", "claim": "Original Body", "relation": "states",
                    "source_quote": "Body", "confidence": 0.9}]}, ensure_ascii=False), {"usageKnown": False, "usage": "unknown"}
            def judge(state, texts, question, criteria=None):
                return [{"choice": "supported", "probabilities": {"supported": 1.0}} for _ in texts]
            progress = current_v1_review.run_pipeline(ingestion, bundle, root / "review", expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", max_model_requests=1, review_version="r1", proposer=proposer, judge=judge)
            self.assertEqual(progress["counts"]["candidates"], 1)
            self.assertEqual(progress["model"]["actualRequests"], 1)
            calls = list(current_v1_review.read_jsonl(root / "review" / "r1" / "model-role-calls.jsonl"))
            self.assertEqual(calls[0]["usage"], "unknown")
            self.assertFalse(calls[0]["rawOutputStored"])
            results = list(current_v1_review.read_jsonl(root / "review" / "r1" / "results.jsonl"))
            self.assertEqual(results[0]["verifiedCandidates"][0]["status"], "supported")
            payload = results[0]["verifiedCandidates"][0]
            self.assertEqual(payload["claim"], "Original Body")
            self.assertEqual(payload["source_quote"], "Body")
            self.assertEqual(current_v1_review.payload_status(payload, "Body"), "eligible_payload")
            self.assertEqual(results[0]["sourceProof"]["sourceRoot"], "/trusted/source")
            self.assertEqual(results[0]["sourceProof"]["reviewVersion"], "r1")
            self.assertEqual(results[0]["truthPromotion"], "none")
            receipts = list(current_v1_review.read_jsonl(root / "review" / "r1" / "batchreceipts.jsonl"))
            self.assertEqual(receipts[0]["verifiedCandidates"], results[0]["verifiedCandidates"])
            self.assertNotIn("Original Body", json.dumps(calls))

    def test_malformed_or_unbound_proposer_cannot_confirm_fact(self):
        with TemporaryDirectory() as td:
            root = Path(td); bundle, mhash, ingestion = self._import_fixture(root)
            def proposer(packet):
                return '{"candidates":[{"facet":"DDD","claim":"x","relation":"states","source_quote":"not in span","confidence":1}]}', {}
            progress = current_v1_review.run_pipeline(ingestion, bundle, root / "review", expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", max_model_requests=1, review_version="r2", proposer=proposer,
                judge=lambda *a, **k: [])
            results = list(current_v1_review.read_jsonl(root / "review" / "r2" / "results.jsonl"))
            self.assertEqual(results[0]["outcome"], "deferred")
            self.assertEqual(results[0]["verifiedCandidates"][0]["status"], "malformed")
            self.assertEqual(progress["counts"]["model_supported"], 0)

    def test_cap_zero_writes_real_cursor_not_complete(self):
        with TemporaryDirectory() as td:
            root = Path(td); bundle, mhash, ingestion = self._import_fixture(root)
            progress = current_v1_review.run_pipeline(ingestion, bundle, root / "review", expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", max_model_requests=0, review_version="r3", proposer=lambda p: (_ for _ in ()).throw(AssertionError()), judge=None)
            self.assertEqual(progress["stopReason"], "missing_model_request_budget_cap")
            cur = json.loads((root / "review" / "r3" / "cursor.json").read_text()) if (root / "review" / "r3" / "cursor.json").exists() else {"complete": False}
            self.assertFalse(cur.get("complete", False))

    def test_source_kind_and_claim_content_gate_actual_schema(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_actual_bundle_with_docs(root, [("docs/a.md", "# Empty\n## Real\nBody")])
            out = root / "ingest"
            current_v1_import.import_bundle(bundle, out, expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", expected_namespace="current-v1")
            calls = []
            def proposer(packet):
                calls.append(packet)
                return json.dumps({"candidates": [{"facet": "SDD", "claim": "Body", "relation": "states",
                    "source_quote": "Body", "confidence": 0.9}]}), {"usageKnown": False, "usage": "unknown"}
            progress = current_v1_review.run_pipeline(out / "v1-source-capture-test", bundle, root / "review",
                expected_manifest_sha256=mhash, expected_source_root="/trusted/source", max_model_requests=5,
                review_version="r4", proposer=proposer, judge=lambda *a, **k: [{"choice": "supported"}])
            self.assertEqual(len(calls), 1)
            self.assertEqual(progress["counts"]["structural_deferred"], 1)
            self.assertEqual(progress["counts"]["model_supported"], 1)
            receipts = list(current_v1_review.read_jsonl(root / "review" / "r4" / "batchreceipts.jsonl"))
            self.assertTrue(any(r.get("outcome") == "nonclaim_structural_terminal" for r in receipts))

    def test_review_resume_uses_cumulative_cap_without_reinvoking_paid_calls(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_actual_bundle_with_docs(root, [("docs/a.md", "# A\nBody A"), ("docs/b.md", "# B\nBody B")])
            out = root / "ingest"
            current_v1_import.import_bundle(bundle, out, expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", expected_namespace="current-v1")
            calls = []
            def proposer(packet):
                calls.append(packet["groupId"])
                return json.dumps({"candidates": []}), {"usageKnown": False, "usage": "unknown"}
            for _ in range(2):
                progress = current_v1_review.run_pipeline(out / "v1-source-capture-test", bundle, root / "review",
                    expected_manifest_sha256=mhash, expected_source_root="/trusted/source", max_model_requests=1,
                    review_version="r5", proposer=proposer, judge=lambda *a, **k: [])
            self.assertEqual(len(calls), 1)
            self.assertEqual(progress["model"]["actualRequests"], 1)
            self.assertEqual(progress["counts"]["pendingModelGroups"], 1)

    def test_review_resume_trusts_terminal_receipts_when_cursor_is_stale(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_actual_bundle_with_docs(root, [("docs/a.md", "# A\nBody A"), ("docs/b.md", "# B\nBody B")])
            out = root / "ingest"
            current_v1_import.import_bundle(bundle, out, expected_manifest_sha256=mhash,
                expected_source_root="/trusted/source", expected_namespace="current-v1")
            calls = []
            def proposer(packet):
                calls.append(packet["groupId"])
                return json.dumps({"candidates": []}), {"usageKnown": False, "usage": "unknown"}
            current_v1_review.run_pipeline(out / "v1-source-capture-test", bundle, root / "review",
                expected_manifest_sha256=mhash, expected_source_root="/trusted/source", max_model_requests=1,
                review_version="r6", proposer=proposer, judge=lambda *a, **k: [])
            (root / "review" / "r6" / "cursor.json").write_text(json.dumps({"processedGroupIds": [], "complete": False}), encoding="utf-8")
            progress = current_v1_review.run_pipeline(out / "v1-source-capture-test", bundle, root / "review",
                expected_manifest_sha256=mhash, expected_source_root="/trusted/source", max_model_requests=2,
                review_version="r6", proposer=proposer, judge=lambda *a, **k: [])
            self.assertEqual(len(calls), 2)
            self.assertEqual(progress["model"]["actualRequests"], 2)
            reviewed = [r for r in current_v1_review.read_jsonl(root / "review" / "r6" / "batchreceipts.jsonl") if r.get("status") == "reviewed"]
            self.assertEqual(len({r["groupId"] for r in reviewed}), 2)

    def test_full_quote_and_claim_are_judged_without_prefix_truncation(self):
        claim = "x" * 1100 + " unsupported tail"
        quote = "x" * 1100 + " source tail"
        def judge(state, texts, question, criteria=None):
            self.assertEqual(state["items"][0]["claim"], claim)
            self.assertEqual(json.loads(texts[0])["source_quote"], quote)
            return [{"choice": "unsupported", "probabilities": {"unsupported": 1}}]
        result = current_v1_review.verify_candidates([{"claim": claim, "source_quote": quote,
            "facet": "SDD", "relation": "states"}], quote, judge)[0]
        self.assertEqual(current_v1_review.payload_status(result, quote), "not_supported")
        self.assertEqual(result["source_quote"], quote)

    def test_legacy_hash_only_tamper_and_privacy_guards(self):
        r = current_v1_review
        p = {"claim": "body", "source_quote": "body", "facet": "SDD", "relation": "states"}
        result = r.verify_candidates([p], "body", lambda *a, **k: [{"choice": "supported"}])[0]
        legacy = {k: v for k, v in result.items() if k not in {"claim", "source_quote"}}
        self.assertEqual(r.payload_status(legacy, "body"), "payload_missing")
        self.assertEqual(r.payload_status({**result, "claim": "changed"}, "body"), "payload_hash_mismatch")
        self.assertEqual(r.payload_status(result, "different"), "quote_unbound")
        for value in ("", " " * 3, "x" * 8001, "password=private", "Bearer secret-token", "a\u0000b"):
            with self.subTest(value_length=len(value)):
                output = r.verify_candidates([{**p, "source_quote": value}], value,
                    lambda *a, **k: self.fail("invalid quote reached judge"))
                self.assertEqual(output[0]["status"], "malformed")
                self.assertNotIn("source_quote", output[0])

    def test_judge_transport_preserves_exact_text_and_does_not_retry(self):
        import capture_audit
        from io import BytesIO
        seen = []
        def http(req, timeout):
            seen.append(json.loads(req.data))
            return BytesIO(b'{"answers":{"m0":{"choice":"supported"}}}')
        cfg = {"jev_model": "fixture", "jev_base_url": "https://fixture.invalid", "jev_api_key": "fixture"}
        judge = capture_audit.make_judge(cfg, http=http, max_attempts=1, text_limit=None)
        text = "x" * 2000 + " tail"
        judge({}, [text], "item {i}", criteria={"supported": "supported"})
        self.assertEqual(seen[0]["state"]["items"][0]["text"], text)
        attempts = []
        def fail(req, timeout):
            attempts.append(1)
            raise OSError("fixture failure")
        with self.assertRaises(RuntimeError):
            capture_audit.make_judge(cfg, http=fail, max_attempts=1, text_limit=None)({}, [text], "item {i}")
        self.assertEqual(len(attempts), 1)


if __name__ == "__main__":
    unittest.main()
