import hashlib

import pytest

import source_evidence


def test_reads_exact_citation_context_and_fingerprints_source(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    source = root / "docs" / "policy.md"
    source.parent.mkdir()
    source.write_text("before\nconfirmed rule\nafter\n", encoding="utf-8")
    ref = {"type": "official_doc", "locator": "docs/policy.md:L2", "quote": "confirmed rule"}

    result = source_evidence.read_reference(root, ref)

    assert result["line_start"] == result["line_end"] == 2
    assert "1: before" in result["context"] and "3: after" in result["context"]
    assert result["fingerprint"] == hashlib.sha256(source.read_bytes()).hexdigest()


def test_section_locator_requires_exact_heading_breadcrumb_and_returns_bounded_section(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "spec.md").write_text("# Contract title\n\n## Rule digest\n\nMust preserve this rule.\n\n## Next\nignored\n", encoding="utf-8")
    result = source_evidence.read_reference(root, {"type": "official_doc", "locator": "spec.md#section",
        "quote": "Contract title / Rule digest"})
    assert result["reference_mode"] == "section_heading"
    assert "Must preserve this rule." in result["context"] and "ignored" not in result["context"]
    with pytest.raises(source_evidence.SourceEvidenceError, match="breadcrumb"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "spec.md#section",
            "quote": "Contract title / Missing section"})


def test_breadcrumb_uses_real_parent_chain_with_scoped_unique_child(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "source.md").write_text(
        "# Root\n## Parent\n### Child\ninside\n## Other\n### Child\nwrong parent\n",
        encoding="utf-8")
    result = source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md#section",
        "quote": "Root / Parent / Child"})
    assert result["line_start"] == 3
    assert "inside" in result["context"] and "wrong parent" not in result["context"]
    other = source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md#section",
        "quote": "Root / Other / Child"})
    assert "wrong parent" in other["context"] and "inside" not in other["context"]


def test_breadcrumb_duplicate_parent_titles_resolve_by_child_and_reject_wrong_parent(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "source.md").write_text(
        "# Root\n## Duplicate\n### First\nfirst body\n## Duplicate\n### Second\nsecond body\n",
        encoding="utf-8")
    result = source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md#section",
        "quote": "Root / Duplicate / Second"})
    assert "second body" in result["context"] and "first body" not in result["context"]
    with pytest.raises(source_evidence.SourceEvidenceError, match="uniquely"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md#section",
            "quote": "Root / Missing / Second"})


def test_breadcrumb_duplicate_full_path_and_section_quote_fail_closed(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "source.md").write_text(
        "# Root\n## Parent\n### Child\none\n## Next\ntwo\n# Root\n## Parent\n### Child\nthree\n",
        encoding="utf-8")
    ref = {"type": "official_doc", "locator": "source.md#section", "quote": "Root / Parent / Child"}
    with pytest.raises(source_evidence.SourceEvidenceError, match="uniquely"):
        source_evidence.read_reference(root, ref)
    (root / "source.md").write_text("# Root\n## Parent\n### Child\nallowed\n## Next\noutside\n", encoding="utf-8")
    ref["quote"] = "Root / Parent / Child"
    result = source_evidence.read_reference(root, ref)
    assert "outside" not in result["context"]


def test_rejects_missing_or_invalid_citations(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "source.md").write_text("two\nother\ntwo\n", encoding="utf-8")
    with pytest.raises(source_evidence.SourceEvidenceError, match="not present"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md:L2", "quote": "two"})
    with pytest.raises(source_evidence.SourceEvidenceError, match="ambiguous"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "source.md", "quote": "two"})


def test_rejects_parent_traversal_and_remote_fetch(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (tmp_path / "outside.md").write_text("outside", encoding="utf-8")
    with pytest.raises(source_evidence.SourceEvidenceError, match="outside the host root"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "../outside.md", "quote": "outside"})
    with pytest.raises(source_evidence.SourceEvidenceError, match="remote source"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "https://example.test/a", "quote": "a"})


def test_user_utterance_is_verbatim_but_not_fabricated():
    result = source_evidence.read_reference(".", {
        "type": "user_utterance", "locator": "session/turn-4", "quote": "사용자가 확인한 원문"})
    assert result["context"] == result["quote"]
    with pytest.raises(source_evidence.SourceEvidenceError):
        source_evidence.read_reference(".", {"type": "user_utterance", "locator": "session/turn-4", "quote": " "})


def test_explicit_frozen_import_binding_preserves_locator_and_checks_manifest_hash(tmp_path):
    import json

    root = tmp_path / "authorized-host"
    root.mkdir()
    snapshot = root / "snapshots" / "source.md"
    snapshot.parent.mkdir()
    snapshot.write_text("approved source context\n", encoding="utf-8")
    digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    packet = root / "imports" / "batch.json"
    packet.parent.mkdir()
    packet.write_text(json.dumps({"source_map": [{"original": "project/docs/source.md",
        "snapshot": "snapshots/source.md", "sha256": digest}]}), encoding="utf-8")
    manifest = root / "imports" / "manifest.json"
    manifest.write_text(json.dumps({"batches": [{"packet": "imports/batch.json"}]}), encoding="utf-8")

    bindings = source_evidence.load_import_bindings(root, "imports/manifest.json")
    result = source_evidence.read_reference(root, {"type": "official_doc",
        "locator": "project/docs/source.md:L1", "quote": "approved source context"}, bindings=bindings)

    assert result["locator"] == "project/docs/source.md:L1"
    assert result["origin"] == "frozen-import"
    assert result["resolved_path"] == "snapshots/source.md"
    assert result["fingerprint"] == digest
    assert result["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()


def test_import_binding_rejects_changed_snapshot_and_root_escape(tmp_path):
    import json

    root = tmp_path / "authorized-host"
    root.mkdir()
    source = root / "snapshot.md"
    source.write_text("original\n", encoding="utf-8")
    outside = tmp_path / "outside.md"
    outside.write_text("outside\n", encoding="utf-8")
    packet = root / "packet.json"
    manifest = root / "manifest.json"
    def write_manifest(snapshot_path, expected):
        packet.write_text(json.dumps({"source_map": [{"original": "upstream/doc.md",
            "snapshot": str(snapshot_path), "sha256": expected}]}), encoding="utf-8")
        manifest.write_text(json.dumps({"batches": [{"packet": "packet.json"}]}), encoding="utf-8")
    write_manifest("snapshot.md", hashlib.sha256(source.read_bytes()).hexdigest())
    bindings = source_evidence.load_import_bindings(root, "manifest.json")
    source.write_text("changed\n", encoding="utf-8")
    with pytest.raises(source_evidence.SourceEvidenceError, match="fingerprint changed"):
        source_evidence.read_reference(root, {"type": "official_doc", "locator": "upstream/doc.md:L1",
            "quote": "changed"}, bindings=bindings)
    write_manifest(str(outside), hashlib.sha256(outside.read_bytes()).hexdigest())
    with pytest.raises(source_evidence.SourceEvidenceError, match="escapes"):
        source_evidence.load_import_bindings(root, "manifest.json")
    manifest.write_text("{corrupt", encoding="utf-8")
    with pytest.raises(source_evidence.SourceEvidenceError, match="invalid"):
        source_evidence.load_import_bindings(root, "manifest.json")


def test_mig01_2269_real_breadcrumb_and_citations_fail_then_verified_quotes_pass(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    source = root / "M06.md"
    source.write_text(
        "## Implementation map\nold duplicate heading\n"
        "## 2026-07-12 future-date cutoff amendment\n"
        "### Implementation map\nmap details\n"
        "### Weekly bucket traversal correction\n"
        "Independent review found that the legacy `±7 days` arrow skipped short month-end buckets such as June 29~30. "
        "The user selected the correction: weekly previous/next navigation must visit every existing month-local bucket in order "
        "(`1~7`, `8~14`, ..., final partial bucket), cross to the adjacent month's final/first bucket, and still stop at the current bucket. "
        "The date transition helpers live in a pure module so Vitest executes the boundary behavior instead of relying only on source strings.\n",
        encoding="utf-8")

    bindings = {"medivance/.lazy-harness/spec/frontend/treatment-document-management-modal-contract.md": {
        "path": "M06.md", "expected_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "origin": "frozen-import", "manifest_sha256": "fixture-manifest"}}
    # These are the two original 2269 citation inputs, including the invalid synthetic breadcrumb.
    old_refs = [
        {"type": "official_doc", "quote": "Independent review found that the legacy `±7 days` arrow skipped short month-end buckets such as June 29~30. The user selected the correction: weekly previous/next navigation must visit every existing month-local bucket in order (`1~7`, `8~14`, ..., final partial bucket), cross to the adjacent month's final/first bucket, and still stop at the current bucket. The date transition helpers live in a p",
         "locator": "medivance/.lazy-harness/spec/frontend/treatment-document-management-modal-contract.md"},
        {"type": "official_doc", "quote": "Implementation map / Weekly bucket traversal correction",
         "locator": "medivance/.lazy-harness/spec/frontend/treatment-document-management-modal-contract.md#section"},
    ]
    # The first old quote is an exact contiguous (but truncated) excerpt; the false parent
    # breadcrumb is the reference that makes the original bundle fail closed.
    old_quote = source_evidence.read_reference(root, old_refs[0], bindings=bindings)
    assert old_quote["reference_mode"] == "verbatim_quote"
    assert old_quote["line_start"] == old_quote["line_end"] == 7
    with pytest.raises(source_evidence.SourceEvidenceError, match="uniquely"):
        source_evidence.read_reference(root, old_refs[1], bindings=bindings)
    with pytest.raises(source_evidence.SourceEvidenceError, match="uniquely"):
        source_evidence.read_fragment_sources(root, {"evidence_refs": old_refs}, bindings=bindings)

    # The verified audit source_checks use exact source text. Do not rewrite the frozen old refs here.
    verified_refs = [
        {"type": "official_doc", "locator": "medivance/.lazy-harness/spec/frontend/treatment-document-management-modal-contract.md", "quote":
         "The user selected the correction: weekly previous/next navigation must visit every existing month-local bucket in order (`1~7`, `8~14`, ..., final partial bucket), cross to the adjacent month's final/first bucket, and still stop at the current bucket."},
        {"type": "official_doc", "locator": "medivance/.lazy-harness/spec/frontend/treatment-document-management-modal-contract.md", "quote":
         "Independent review found that the legacy `±7 days` arrow skipped short month-end buckets such as June 29~30."},
    ]
    actual = [source_evidence.read_reference(root, ref, bindings=bindings) for ref in verified_refs]
    assert [item["line_start"] for item in actual] == [7, 7]
    assert all(item["line_end"] == 7 for item in actual)
    assert all(item["reference_mode"] == "verbatim_quote" for item in actual)


def test_invalid_citation_keeps_typed_failure_and_declared_context_recovery(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "policy.md").write_text("# Policy\nCurrent claim is scoped to the active record.\n", encoding="utf-8")
    source = {"evidence_refs": [{"type": "official_doc", "locator": "policy.md:L90", "quote": "obsolete citation"}]}
    with pytest.raises(source_evidence.SourceEvidenceError) as error:
        source_evidence.read_fragment_sources(root, source)
    assert error.value.code == "source_line_range_invalid"
    recovered = source_evidence.read_declared_original_contexts(root, source)
    assert recovered["verification"] == "unverified-original-context"
    assert "Current claim is scoped" in recovered["evidence"][0]["context"]
    refs = source_evidence.literal_quote_references(recovered["evidence"], ["Current claim is scoped to the active record."])
    assert refs[0]["locator"] == "policy.md:L2"


def test_declared_original_multiline_quote_coordinates_revalidate_exact_range(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    text = "# Policy\nThe first clause is bounded.\nThe second clause is exact.\n# Other\n"
    (root / "policy.md").write_text(text, encoding="utf-8")
    source = {"evidence_refs": [{"type": "official_doc", "locator": "policy.md:L80-L81",
        "quote": "stale quote"}, {"type": "official_doc", "locator": "policy.md#section",
        "quote": "another stale quote"}]}
    contexts = source_evidence.read_declared_original_contexts(root, source)["evidence"]
    assert len(contexts) == 1  # duplicate coordinates for one declared document count once toward the context bound
    quote = "The first clause is bounded.\nThe second clause is exact."
    refs = source_evidence.literal_quote_references(contexts, [quote])
    assert refs[0]["locator"] == "policy.md:L2-L3"
    verified = source_evidence.read_reference(root, {k: v for k, v in refs[0].items() if not k.startswith("_")})
    assert verified["line_start"] == 2 and verified["line_end"] == 3
    assert quote in "\n".join(line.split(": ", 1)[-1] for line in verified["context"].splitlines())


def test_fragment_bundle_fails_closed_when_any_citation_is_unavailable(tmp_path):
    root = tmp_path / "host"
    root.mkdir()
    (root / "source.md").write_text("supported\n", encoding="utf-8")
    source = {"evidence_refs": [
        {"type": "official_doc", "locator": "source.md:L1", "quote": "supported"},
        {"type": "code_test", "locator": "missing.py:1", "quote": "unavailable"},
    ]}
    with pytest.raises(source_evidence.SourceEvidenceError):
        source_evidence.read_fragment_sources(root, source)
    with pytest.raises(source_evidence.SourceEvidenceError, match="unsupported source provenance"):
        source_evidence.read_fragment_sources(root, {"evidence_refs": [
            {"type": "ai_inference", "locator": "memory", "quote": "unsupported"}]})
