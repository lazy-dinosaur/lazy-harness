import json

import source_generation
import source_review


def test_generate_and_independently_verify_supported_replacement(tmp_path):
    source = tmp_path / "contract.md"
    quote = "Current mode uses one combined snapshot."
    source.write_text(f"# Current\n{quote}\nRaster output is generated from that snapshot.\n", encoding="utf-8")
    fragment = {"id": "fragment-1", "revision": 3,
        "text": "Each document creates a separate snapshot.",
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "contract.md:L2",
            "quote": quote}]}}
    generated = {"quotes": [quote], "target": "print preview", "operation": "build snapshot",
        "condition": "selected documents", "time": "current", "corrected_text": "Print preview uses one combined snapshot.",
        "action": "replace_claim", "why": "The current contract explicitly describes one combined snapshot."}
    seen = []
    def generator(prompt, cwd):
        seen.append((prompt, cwd))
        return json.dumps(generated)
    def judge(state, texts, question, criteria=None):
        assert state["fragment"]["current_claim"] == fragment["text"]
        assert "source_contexts" in state["fragment"]
        return [{"choice": "supported", "probabilities": {"supported": 0.97}}]
    result = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path), judge, generator=generator)
    assert result["status"] == "supported"
    assert result["evidence"]["generation"]["proof_fingerprint"] == result["source_fingerprint"]
    assert result["evidence"]["generation"]["revision"] == 3
    assert result["evidence"]["semantic_judgement"]["choice"] == "supported"
    assert not __import__("pathlib").Path(seen[0][1]).exists()


def test_metadata_generation_verifies_unchanged_claim_before_rebinding_invalid_citation(tmp_path):
    import source_metadata_repair
    quote = "The current workflow preserves every selected document's original state."
    (tmp_path / "guide.md").write_text(f"# Guide\n## Current workflow\n{quote}\n", encoding="utf-8")
    fragment = {"id": "fragment-meta", "revision": 4,
        "text": "The current workflow preserves every selected document's original state.",
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "guide.md#section",
            "quote": "Guide / Current workflow / Missing"}]}}
    def judge(state, questions, question, criteria=None):
        assert questions == ["claim_support"]
        assert state["fragment"]["current_claim"] == fragment["text"]
        assert state["fragment"]["source_contexts"][0]["quote"] == quote
        return [{"choice": "supported", "probabilities": {"supported": 0.97}}]
    result = source_generation.generate_metadata_references(fragment, source_review.SourceProvider(tmp_path), judge,
        generator=lambda *_a: json.dumps({"quotes": [quote], "why": "Exact current source sentence supports the unchanged claim."}))
    assert result["status"] == "supported"
    assert result["new_refs"] == [{"type": "official_doc", "locator": "guide.md:L3", "quote": quote}]
    prepared = source_metadata_repair.prepare(fragment, result["new_refs"], tmp_path,
        expected_host="host-a", source_verification=result["semantic_verification"])
    assert prepared["claim_identity"]["text"] == fragment["text"]
    assert prepared["source_verification"]["judgement"]["choice"] == "supported"


def test_generation_recovers_declared_document_when_old_quote_anchor_is_invalid(tmp_path):
    source = tmp_path / "contract.md"
    exact = "Current policy uses the combined snapshot for every selected document."
    source.write_text(f"# Contract\n{exact}\n", encoding="utf-8")
    fragment = {"id": "fragment-1", "revision": 2, "text": "Each document gets a separate snapshot.",
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "contract.md:L99",
            "quote": "obsolete wording is no longer present"}]}}
    generated = {"quotes": [exact], "target": "snapshot", "operation": "combine",
        "condition": "selected documents", "time": "current",
        "corrected_text": "Selected documents use one combined snapshot.", "action": "replace_claim",
        "why": "The declared source document states that the snapshot is combined."}
    def judge(state, *_args, **_kwargs):
        assert state["fragment"]["source_contexts"][0]["quote"] == exact
        return [{"choice": "supported", "probabilities": {"supported": 0.98}}]
    result = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path), judge,
        generator=lambda *_args: json.dumps(generated))
    assert result["status"] == "supported"
    recovery = result["evidence"]["source_recovery"]
    assert recovery["verification"] == "unverified-original-context"
    assert recovery["replacement_refs"] == [{"type": "official_doc", "locator": "contract.md:L2", "quote": exact}]
    assert result["source_refs_digest"] == source_correction_digest(fragment["source"]["evidence_refs"])
    assert recovery["replacement_refs"] != fragment["source"]["evidence_refs"]


def source_correction_digest(refs):
    import hashlib
    return hashlib.sha256(json.dumps(refs, sort_keys=True, ensure_ascii=False,
        separators=(",", ":")).encode()).hexdigest()


def test_generation_rejects_unbound_quote_and_extra_fields(tmp_path):
    source = tmp_path / "contract.md"
    source.write_text("# Current\nThe current value is five.\n", encoding="utf-8")
    fragment = {"id": "fragment-1", "revision": 1, "text": "The value is four.",
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "contract.md:L2",
            "quote": "The current value is five."}]}}
    proposal = {"quotes": ["I made this up"], "target": "value", "operation": "read",
        "condition": "always", "time": "current", "corrected_text": "The value is five.",
        "action": "replace_claim", "why": "unsupported quote"}
    result = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("unverified generation reached Jev")),
        generator=lambda *_a: json.dumps(proposal))
    assert result == {"status": "evidence_needed", "reason": "unsupported_or_incomplete_generation"}
    proposal["quotes"] = ["The current value is five."]
    proposal["extra"] = "not allowed"
    result = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("invalid schema reached Jev")),
        generator=lambda *_a: json.dumps(proposal))
    assert result["reason"] == "generation_schema_mismatch"


def test_generation_and_typed_model_failures_are_retryable_not_conflicts(tmp_path):
    source = tmp_path / "contract.md"
    source.write_text("# Current\nThe current value is five.\n", encoding="utf-8")
    fragment = {"id": "fragment-1", "revision": 1, "text": "The value is four.",
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "contract.md:L2",
            "quote": "The current value is five."}]}}
    failed = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path), lambda *_a: [],
        generator=lambda *_a: (_ for _ in ()).throw(TimeoutError()))
    assert failed == {"status": "evidence_needed", "reason": "generation_failed", "failure": "TimeoutError"}
    valid = {"quotes": ["The current value is five."], "target": "value", "operation": "read",
        "condition": "always", "time": "current", "corrected_text": "The value is five.",
        "action": "replace_claim", "why": "The current source says five."}
    uncertain = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_a, **_k: [{"choice": "uncertain", "probabilities": {"uncertain": 0.99}}],
        generator=lambda *_a: json.dumps(valid))
    assert uncertain["status"] == "evidence_needed"
    assert "conflict" not in uncertain
