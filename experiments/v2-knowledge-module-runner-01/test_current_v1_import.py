import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "current_v1_import.py"


def h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_bundle(root: Path, version="2026-10-06T00-00-00Z", objects=None, source_root="Medivance.local"):
    bundle = root / "NEWMedivance.local" / "v2-current-v1-export" / version
    (bundle / "objects").mkdir(parents=True)
    entries = []
    objects = objects or [("docs/a.md", b"# A\nBody\n## B\nMore\n", "text/markdown")]
    for i, (orig, body, media) in enumerate(objects):
        op = f"objects/{i:02d}-{h(body)[:12]}.bin"
        (bundle / op).write_bytes(body)
        entries.append({"objectPath": op, "originalRelativePath": orig, "sourceGroup": "current-v1",
                        "sha256": h(body), "bytes": len(body), "mediaType": media,
                        "captureTime": "2026-10-06T00:00:00Z", "sourceRole": "observedsource"})
    manifest = {"schemaVersion": "v2-current-v1-export/v1", "version": version,
                "sourceIdentity": {"namespace": "current-v1", "sourceRoot": source_root,
                                   "sourceGroup": "current-v1", "currentFullSHA": "e133d217c3af44cf910de101e8654d61",
                                   "captureTime": "2026-10-06T00:00:00Z"},
                "objects": entries}
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return bundle, h((bundle / "manifest.json").read_bytes())


def make_actual_bundle(root: Path, version="v1-source-capture-test", source_root="/trusted/source"):
    bundle = root / "NEWMedivance.local" / "v2-current-v1-export" / version
    body = b"# Original\nBody\n"
    digest = h(body)
    content_ref = f"objects/sha256/{digest[:2]}/{digest[2:4]}/{digest}.utf8"
    (bundle / Path(content_ref).parent).mkdir(parents=True)
    (bundle / content_ref).write_bytes(body)
    manifest = {"schemaVersion": "medivance-v1-source-capture-manifest/1.0",
                "captureVersion": version, "namespace": "current-v1", "root": source_root,
                "createdAt": "2026-10-06T00:00:00Z",
                "objectLayout": "objects/sha256/<first2>/<next2>/<sha256>.utf8",
                "stats": {"inventoryEntries": 1, "objectsWritten": 1, "capturedBytes": len(body)},
                "inventory": [{"path": "docs/original.md", "entryKind": "file", "sourceKind": "project-document-or-linkage-evidence",
                               "ownership": "source-owned", "disposition": "captured", "reason": "fixture",
                               "contentRef": content_ref, "sha256": digest, "size": len(body),
                               "mtime": "2026-10-06T00:00:00Z"}]}
    # Tamper only the source inventory path while keeping object hashes valid, then make the self-declared receipt consistent.
    manifest["inventory"][0]["path"] = "docs/tampered.md"
    (bundle / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    mhash = h((bundle / "manifest.json").read_bytes())
    (bundle / "receipt.json").write_text(json.dumps({"manifestSha256": mhash, "stats": manifest["stats"]}), encoding="utf-8")
    return bundle, mhash


def run_cli(*args, cwd=None):
    return subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, text=True, capture_output=True)


class CurrentV1ImportTests(unittest.TestCase):
    def test_public_cli_import_structures_ambiguous_and_invalid_sources_without_promotion(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_bundle(root, objects=[
                ("docs/a.md", b"# A\nBody\n## B\nMore\n", "text/markdown"),
                ("knowledge/rules.jsonl", b'{"rule":"x"}\n', "application/jsonl"),
                ("bad/broken.json", b'{not-json', "application/json"),
                ("bin/raw.txt", b'abc\xffdef', "text/plain"),
            ])
            outroot = root / ".local/current-v1-ingestion"
            p = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                        "--expected-source-root", "Medivance.local", "--expected-namespace", "current-v1",
                        "--output-root", str(outroot))
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads((outroot / "2026-10-06T00-00-00Z" / "result.json").read_text())
            self.assertEqual(result["sourceTruthAutomatic"], 0)
            self.assertEqual(result["counts"]["manifestObjects"], 4)
            self.assertEqual(result["counts"]["eligibleCaptured"], 4)
            self.assertEqual(result["counts"]["processedEligible"], 4)
            self.assertGreaterEqual(result["counts"]["structuredNodes"], 3)
            self.assertIn("invalid-json-opaque", result["deferrals"])
            self.assertIn("invalid-utf8-opaque", result["deferrals"])
            cands = (outroot / "2026-10-06T00-00-00Z" / "candidates.jsonl").read_text()
            self.assertIn("pending-review", cands)
            self.assertIn("deferred-not-verified", cands)

    def test_rejects_tamper_wrongroot_symlink_before_writes(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_bundle(root)
            outroot = root / "out"
            (bundle / "objects" / "00-bad.bin").write_text("tamper", encoding="utf-8")
            data = json.loads((bundle / "manifest.json").read_text())
            data["objects"][0]["objectPath"] = "objects/00-bad.bin"
            (bundle / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
            mhash = h((bundle / "manifest.json").read_bytes())
            p = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                        "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(p.returncode, 2)
            self.assertFalse(outroot.exists())

            bundle2, mhash2 = make_bundle(root / "r2", source_root="Other.local")
            p2 = run_cli("import", "--bundle", str(bundle2), "--expected-manifest-sha256", mhash2,
                         "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(p2.returncode, 2)
            self.assertFalse(outroot.exists())

            bundle3, _ = make_bundle(root / "r3")
            target = root / "outside.txt"; target.write_text("outside", encoding="utf-8")
            os.remove(bundle3 / "objects" / next(p.name for p in (bundle3 / "objects").iterdir()))
            os.symlink(target, bundle3 / "objects" / "link.bin")
            data = json.loads((bundle3 / "manifest.json").read_text())
            body = target.read_bytes()
            data["objects"][0].update(objectPath="objects/link.bin", sha256=h(body), bytes=len(body))
            (bundle3 / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
            mhash3 = h((bundle3 / "manifest.json").read_bytes())
            p3 = run_cli("import", "--bundle", str(bundle3), "--expected-manifest-sha256", mhash3,
                         "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(p3.returncode, 2)
            self.assertFalse(outroot.exists())

    def test_duplicate_replay_idempotent_and_updated_version_supersedes_without_mutating_old(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            body = b"# Same\ntext\n"
            bundle, mhash = make_bundle(root, objects=[("docs/a.md", body, "text/markdown"), ("docs/copy.md", body, "text/markdown")])
            outroot = root / "out"
            first = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                            "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(first.returncode, 0, first.stderr)
            result1 = json.loads((outroot / "2026-10-06T00-00-00Z" / "result.json").read_text())
            self.assertEqual(result1["counts"]["duplicateGroups"], 1)
            self.assertEqual(result1["duplicateGroups"][0]["sourcePaths"], ["docs/a.md", "docs/copy.md"])
            before = (outroot / "2026-10-06T00-00-00Z" / "intake-ledger.jsonl").read_text()
            second = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                             "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(before, (outroot / "2026-10-06T00-00-00Z" / "intake-ledger.jsonl").read_text())

            bundle2, mhash2 = make_bundle(root, version="2026-10-07T00-00-00Z", objects=[("docs/a.md", b"# Same\nchanged\n", "text/markdown")])
            third = run_cli("import", "--bundle", str(bundle2), "--expected-manifest-sha256", mhash2,
                            "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(third.returncode, 0, third.stderr)
            result2 = json.loads((outroot / "2026-10-07T00-00-00Z" / "result.json").read_text())
            row = next(x for x in result2["inventory"] if x.get("sourcePaths") == ["docs/a.md"])
            self.assertTrue(row["supersedesReceipt"])
            self.assertEqual(before, (outroot / "2026-10-06T00-00-00Z" / "intake-ledger.jsonl").read_text())

    def test_valid_tampered_actual_manifest_is_rejected_without_trusted_import_anchors(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            bundle, mhash = make_actual_bundle(root)
            outroot = root / "out"
            verify = run_cli("verify", "--bundle", str(bundle))
            self.assertEqual(verify.returncode, 0, verify.stderr)
            self.assertEqual(json.loads(verify.stdout)["manifestSha256"], mhash)

            unbound = run_cli("import", "--bundle", str(bundle), "--output-root", str(outroot))
            self.assertEqual(unbound.returncode, 2)
            self.assertEqual(json.loads(unbound.stderr)["code"], "trusted_manifest_required")
            self.assertFalse(outroot.exists())

            anchored = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                               "--expected-source-root", "/trusted/source", "--output-root", str(outroot), "--dry-run")
            self.assertEqual(anchored.returncode, 0, anchored.stderr)
            self.assertFalse(outroot.exists())

    def test_delta_import_structures_only_ready_and_keeps_terminal_metadata(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            parent, parent_hash = make_actual_bundle(root, version="parent", source_root="/trusted/source")
            outroot = root / "out"
            p0 = run_cli("import", "--bundle", str(parent), "--expected-manifest-sha256", parent_hash,
                         "--expected-source-root", "/trusted/source", "--output-root", str(outroot))
            self.assertEqual(p0.returncode, 0, p0.stderr)
            delta = root / "delta"; delta.mkdir()
            ready = b"# Ready\nDelta body\n"
            rd = h(ready); ref = f"objects/sha256/{rd[:2]}/{rd[2:4]}/{rd}.utf8"
            (delta / Path(ref).parent).mkdir(parents=True); (delta / ref).write_bytes(ready)
            manifest = {"schemaVersion": "medivance-v1-heldunsupported-delta-manifest/1.0", "deltaVersion": "delta-v1",
                "createdAt": "2026-10-07T00:00:00Z", "parent": {"manifestSha256": parent_hash, "captureVersion": "parent",
                "selectedDisposition": "heldunsupported", "selectedCount": 3}, "authority": "per-file-stable-byte-sha256",
                "objectLayout": "objects/sha256/<first2>/<next2>/<sha256>.utf8",
                "currentProvenance": {"root": "/trusted/source", "gitHeadContext": "abc"},
                "stats": {"selectedEntries": 3, "dispositionCounts": {"supported-safe-textcaptured+structure-ready": 1,
                "linkage-only/notknowledge": 1, "safety-excluded": 1}, "knowledgeClassCounts": {"actual-knowledge-doc": 1,
                "code-config-linkage": 1}, "capturedBytes": len(ready), "objectsWritten": 1, "remainingUnprocessed": 0},
                "inventory": [{"path": "docs/ready.md", "parentDisposition": "heldunsupported", "parentReason": "x",
                "sourceKind": "project-document-or-linkage-evidence", "ownership": "owned", "entryKind": "file",
                "knowledgeClass": "actual-knowledge-doc", "disposition": "supported-safe-textcaptured+structure-ready",
                "reason": "safe_plaintext_captured_structure_ready", "size": len(ready), "mtime": "2026-10-07T00:00:00Z",
                "sha256": rd, "beforeAfterGuard": "stable_hash", "contentRef": ref},
                {"path": "ci.yml", "parentDisposition": "heldunsupported", "parentReason": "x", "sourceKind": "project-document-or-linkage-evidence",
                "ownership": "owned", "entryKind": "file", "knowledgeClass": "code-config-linkage", "disposition": "linkage-only/notknowledge",
                "reason": "linkage_only"},
                {"path": "secret.ts", "parentDisposition": "heldunsupported", "parentReason": "x", "sourceKind": "project-document-or-linkage-evidence",
                "ownership": "owned", "entryKind": "file", "knowledgeClass": "code-config-linkage", "disposition": "safety-excluded",
                "reason": "sensitive_content_pattern_no_hash_no_capture"}]}
            (delta / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            mhash = h((delta / "manifest.json").read_bytes())
            (delta / "receipt.json").write_text(json.dumps({"schemaVersion": "medivance-v1-heldunsupported-delta-receipt/1.0",
                "manifestSha256": mhash, "parentManifestSha256": parent_hash, "selectedCount": 3, "stats": manifest["stats"]}), encoding="utf-8")
            p = run_cli("import-delta", "--bundle", str(delta), "--expected-manifest-sha256", mhash,
                        "--expected-parent-manifest-sha256", parent_hash, "--expected-source-root", "/trusted/source",
                        "--output-root", str(outroot))
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads((outroot / "delta-v1" / "result.json").read_text())
            self.assertEqual(result["counts"]["deltaSelectedEntries"], 3)
            self.assertEqual(result["counts"]["eligibleCaptured"], 1)
            self.assertEqual(result["counts"]["linkageOnlyNotKnowledge"], 1)
            self.assertEqual(result["counts"]["safetyExcluded"], 1)
            self.assertEqual(len((outroot / "delta-v1" / "candidates.jsonl").read_text().splitlines()), 1)
            events = (outroot / "delta-v1" / "events.jsonl").read_text()
            self.assertIn("linkage-only/notknowledge", events)
            self.assertIn("safety-excluded", events)

    def test_external_xml_blocked_private_excluded_and_verify_cli_reports_counts(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            xml = b'<!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]><foo>&xxe;</foo>'
            bundle, mhash = make_bundle(root, objects=[("docs/x.xml", xml, "application/xml"), (".lazy-harness/secret.md", b"# no\n", "text/markdown")])
            verify = run_cli("verify", "--bundle", str(bundle), "--expected-source-root", "Medivance.local")
            self.assertEqual(verify.returncode, 0, verify.stderr)
            self.assertEqual(json.loads(verify.stdout)["objects"], 2)
            outroot = root / "out"
            imp = run_cli("import", "--bundle", str(bundle), "--expected-manifest-sha256", mhash,
                          "--expected-source-root", "Medivance.local", "--output-root", str(outroot))
            self.assertEqual(imp.returncode, 0, imp.stderr)
            result = json.loads((outroot / "2026-10-06T00-00-00Z" / "result.json").read_text())
            self.assertEqual(result["counts"]["excluded"], 1)
            self.assertIn("external-xml-entity-or-doctype-blocked", result["deferrals"])


if __name__ == "__main__":
    unittest.main()
