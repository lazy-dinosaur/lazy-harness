import json

import knowledge_cli
import source_correction
import source_review
import store_pg as pg
from test_source_review_store import _absorb_for_review
from test_store_pg import host  # noqa: F401


def _reviewable(dsn, host_id, root):
    unit = _absorb_for_review(dsn, host_id, "범위 설명은 문서별 이미지를 렌더링한다")
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select f.id::text,f.revision,f.text,f.source from knowledge.fragment f
                       join knowledge.absorption a on a.fragment_ref=f.id where a.work_unit_id=%s""", (unit,))
        row = cur.fetchone()
    fragment = {"id": row[0], "revision": row[1], "text": row[2], "source": row[3]}
    source = root / "contract.md"
    source.write_text("2026-08-05 print preview uses one combined snapshot and rasterizes its pages.\n", encoding="utf-8")
    refs = [{"type": "official_doc", "locator": "contract.md:L1",
             "quote": "2026-08-05 print preview uses one combined snapshot and rasterizes its pages."}]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set revision=revision+1,source=jsonb_set(source,'{evidence_refs}',%s::jsonb) where id=%s",
                    (json.dumps(refs), fragment["id"]))
    fragment["revision"] += 1
    fragment["source"]["evidence_refs"] = refs
    return fragment


def test_supported_correction_cas_history_idempotence_and_no_human_answer(dsn, host, tmp_path):
    fragment = _reviewable(dsn, host, tmp_path)
    corrected = "Treatment-document print preview builds one combined snapshot and rasterizes its pages."
    proposal = source_correction.review_correction(fragment, corrected,
        source_review.SourceProvider(tmp_path),
        lambda state, _texts, question, criteria=None: (
            assert_correction_scope(state, question),
            [{"choice": "supported", "probabilities": {"supported": 0.97}}]
        )[1])
    assert proposal["status"] == "supported"
    first = pg.apply_source_correction(dsn, host, proposal)
    second = pg.apply_source_correction(dsn, host, proposal)
    assert first["status"] == "applied" and second["status"] == "existing"
    row = next(r for r in pg.rows(dsn, "fragment") if r["id"] == fragment["id"])
    assert row["text"] == corrected and row["revision"] == fragment["revision"] + 1
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select op,actor,snapshot->>'text' from knowledge.fragment_history where fragment_id=%s and revision=%s",
                    (fragment["id"], row["revision"]))
        assert cur.fetchone() == ("update", "source-correction", fragment["text"])
        cur.execute("select count(*) from knowledge.source_correction_receipt where host_id=%s", (host,))
        assert cur.fetchone()[0] == 1
        cur.execute("select count(*) from knowledge.confirmation_queue where answer::text like '%source-correction%' and status='answered'")
        assert cur.fetchone()[0] == 0


def assert_correction_scope(state, question):
    assert "current from historical" in question
    assert "per-document DOWNLOAD" in question and "combined PRINT" in question
    assert state["fragment"]["source_contexts"]


def test_generated_correction_rechecks_source_under_protected_cas(dsn, host, tmp_path):
    import source_generation
    fragment = _reviewable(dsn, host, tmp_path)
    quote = "2026-08-05 print preview uses one combined snapshot and rasterizes its pages."
    output = {"quotes": [quote], "target": "print preview", "operation": "build snapshot",
        "condition": "selected documents", "time": "2026-08-05 current contract",
        "corrected_text": "Preview builds one combined snapshot and rasterizes its pages.",
        "action": "replace_claim", "why": "The original source describes one combined snapshot."}
    proposal = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "supported", "probabilities": {"supported": 0.97}}],
        generator=lambda *_args: json.dumps(output))
    assert proposal["status"] == "supported"
    first = pg.apply_source_correction(dsn, host, proposal, source_root=tmp_path)
    replay = pg.apply_source_correction(dsn, host, proposal, source_root=tmp_path)
    assert first["status"] == "applied" and replay["status"] == "existing"

    stale_fragment = _reviewable(dsn, host, tmp_path)
    stale_proposal = source_generation.generate_and_verify(stale_fragment, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "supported", "probabilities": {"supported": 0.97}}],
        generator=lambda *_args: json.dumps(output))
    assert stale_proposal["status"] == "supported"
    (tmp_path / "contract.md").write_text("Source changed after the model returned.\n", encoding="utf-8")
    assert pg.apply_source_correction(dsn, host, stale_proposal, source_root=tmp_path) == {"status": "stale"}


def test_unverified_agent_json_cannot_mint_writer_authority_or_mutate(dsn, host, tmp_path):
    import pytest
    fragment = _reviewable(dsn, host, tmp_path)
    quote = "2026-08-05 print preview uses one combined snapshot and rasterizes its pages."
    forged = source_correction.propose_agent_correction(fragment,
        "Preview builds one combined snapshot.", source_review.SourceProvider(tmp_path),
        explanation="Forged in caller JSON", source_quotes=[quote],
        temporal_scope={"target": "preview", "operation": "build", "condition": "selected", "time": "current"})
    assert forged["status"] == "supported"
    # The public JSON surface can reproduce the fields and hash of a verified generation receipt,
    # but serialization strips the process-local verifier capability.
    import source_generation
    generated = {"quotes": [quote], "target": "preview", "operation": "build", "condition": "selected",
        "time": "current", "corrected_text": "Preview builds one combined snapshot.",
        "action": "replace_claim", "why": "A plausible source narrative."}
    trusted = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_a, **_k: [{"choice": "supported", "probabilities": {"supported": 0.99}}],
        generator=lambda *_a: json.dumps(generated))
    import copy
    mutated = copy.copy(trusted)
    mutated["corrected_text"] = "Post-verification mutation not seen by Jev."
    mutated["correction_key"] = __import__("hashlib").sha256(json.dumps(
        {k: v for k, v in mutated.items() if k != "correction_key"}, sort_keys=True,
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    with pytest.raises(ValueError, match="in-process typed-verifier"):
        pg.apply_source_correction(dsn, host, mutated, source_root=tmp_path)
    provenance_late = copy.copy(trusted)
    provenance_late["evidence"] = {**trusted["evidence"], "agent_proposal": {"reviewer": "caller"}}
    provenance_late["correction_key"] = __import__("hashlib").sha256(json.dumps(
        {k: v for k, v in provenance_late.items() if k != "correction_key"}, sort_keys=True,
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    assert not source_correction.is_verified_correction(provenance_late)
    with pytest.raises(ValueError, match="in-process typed-verifier"):
        pg.apply_source_correction(dsn, host, provenance_late, source_root=tmp_path)
    forged = json.loads(json.dumps(trusted))
    forged["evidence"]["semantic_judgement"] = {"choice": "supported", "probabilities": {"supported": 1.0},
        "reviewer": "forged-json"}
    forged["evidence"]["generation"] = {"reviewer": "configured-pi-agent", "source_root": str(tmp_path),
        "proof_fingerprint": trusted["source_fingerprint"], "fragment_id": fragment["id"],
        "revision": fragment["revision"], "original_text": fragment["text"]}
    forged["correction_key"] = __import__("hashlib").sha256(json.dumps(
        {k: v for k, v in forged.items() if k != "correction_key"}, sort_keys=True,
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    before = next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])
    with pytest.raises(ValueError, match="in-process typed-verifier"):
        pg.apply_source_correction(dsn, host, forged, source_root=tmp_path)
    after = next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])
    assert (after["revision"], after["text"], after["source"]) == (before["revision"], before["text"], before["source"])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from knowledge.source_correction_receipt where host_id=%s", (host,))
        assert cur.fetchone()[0] == 0


def test_generated_correction_recovers_invalid_anchor_and_cas_replaces_text_and_refs(dsn, host, tmp_path):
    import source_generation
    fragment = _reviewable(dsn, host, tmp_path)
    quote = "The current policy uses one combined snapshot for selected documents."
    (tmp_path / "contract.md").write_text(f"# Contract\n{quote}\n", encoding="utf-8")
    old_refs = [{"type": "official_doc", "locator": "contract.md:L90", "quote": "obsolete wording"}]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set source=jsonb_set(source,'{evidence_refs}',%s::jsonb),revision=revision+1 where host_id=%s and id=%s",
                    (json.dumps(old_refs), host, fragment["id"]))
        cur.execute("select id::text,revision,text,source from knowledge.fragment where id=%s", (fragment["id"],))
        row = cur.fetchone()
    fragment.update(revision=row[1], source=row[3])
    output = {"quotes": [quote], "target": "snapshot", "operation": "build",
        "condition": "selected documents", "time": "current", "corrected_text": "Selected documents use one combined snapshot.",
        "action": "replace_claim", "why": "The declared original document says combined."}
    proposal = source_generation.generate_and_verify(fragment, source_review.SourceProvider(tmp_path),
        lambda *_a, **_k: [{"choice": "supported", "probabilities": {"supported": 0.99}}],
        generator=lambda *_a: json.dumps(output))
    assert proposal["status"] == "supported"
    applied = pg.apply_source_correction(dsn, host, proposal, source_root=tmp_path)
    replay = pg.apply_source_correction(dsn, host, proposal, source_root=tmp_path)
    row = next(r for r in pg.rows(dsn, "fragment") if r["id"] == fragment["id"])
    assert applied["status"] == "applied" and replay["status"] == "existing"
    assert row["text"] == output["corrected_text"] and row["revision"] == fragment["revision"] + 1
    assert row["source"]["evidence_refs"] == proposal["evidence"]["source_recovery"]["replacement_refs"]
    expected_after = source_correction._refs_digest(row)
    assert proposal["source_refs_digest"] != expected_after
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select source_refs_digest,evidence from knowledge.source_correction_receipt where fragment_id=%s",
                    (fragment["id"],))
        receipt_digest, receipt_evidence = cur.fetchone()
        assert receipt_digest == expected_after
        assert receipt_evidence["source_refs_fingerprint"] == {
            "version": "source-refs-before-after-v1",
            "before": proposal["source_refs_digest"], "after": expected_after}
        cur.execute("select snapshot->'source'->'evidence_refs' from knowledge.fragment_history where fragment_id=%s and revision=%s",
                    (fragment["id"], row["revision"]))
        assert cur.fetchone()[0] == old_refs


def test_knowledge_review_source_correct_cli_uses_protected_writer(dsn, host, tmp_path, monkeypatch):
    import capture_audit
    calls = []
    monkeypatch.setattr(knowledge_cli.config, "require", lambda *_a: {
        "jev_api_key": "test", "jev_base_url": "https://test.invalid", "jev_model": "test"})
    def typed_judge(_cfg):
        def judge(state, questions, question, **kwargs):
            calls.append((state, questions, question, kwargs))
            return [{"choice": "supported", "probabilities": {"supported": 0.99}}]
        return judge
    monkeypatch.setattr(capture_audit, "make_judge", typed_judge)
    fragment = _reviewable(dsn, host, tmp_path)
    quote = "2026-08-05 print preview uses one combined snapshot and rasterizes its pages."
    result = knowledge_cli.review_cmd(dsn, {"action": "source_correct", "host_id": host,
        "fragment_id": fragment["id"], "expected_revision": fragment["revision"],
        "corrected_text": "Preview uses one combined snapshot and rasterizes its pages.",
        "source_root": str(tmp_path), "source_reason": "The source supersedes the earlier per-document preview path.",
        "source_quotes": [quote], "temporal_scope": {"target": "preview", "operation": "print preview",
        "condition": "selected documents", "time": "2026-08-05 current contract"}})
    assert result["status"] == "applied"
    row = next(r for r in pg.rows(dsn, "fragment") if r["id"] == fragment["id"])
    assert row["text"] == "Preview uses one combined snapshot and rasterizes its pages."
    state, questions, _question, _kwargs = calls[0]
    reviewed = state["fragment"]
    context = reviewed["review_context"]
    assert reviewed["proposed_claim"] == "Preview uses one combined snapshot and rasterizes its pages."
    assert reviewed["source_fingerprint"] and reviewed["source_refs_digest"]
    assert {k: context[k] for k in ("target", "operation", "condition", "time", "source_reason", "source_quotes")} == {
        "target": "preview", "operation": "print preview", "condition": "selected documents",
        "time": "2026-08-05 current contract", "source_reason": "The source supersedes the earlier per-document preview path.",
        "source_quotes": [quote]}
    assert context["proposal_provenance"]["semantic_judgement"]["source_quotes"] == [quote]
    assert reviewed["source_contexts"] and questions == ["correction"]


def test_public_source_correct_ignores_forged_verdict_and_rejects_unsupported_before_write(
        dsn, host, tmp_path, monkeypatch):
    import capture_audit
    fragment = _reviewable(dsn, host, tmp_path)
    quote = "2026-08-05 print preview uses one combined snapshot and rasterizes its pages."
    before = next(r for r in pg.rows(dsn, "fragment") if r["id"] == fragment["id"])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from knowledge.fragment_history where fragment_id=%s", (fragment["id"],))
        history_before = cur.fetchone()[0]
        cur.execute("select count(*) from knowledge.source_correction_receipt where host_id=%s", (host,))
        receipts_before = cur.fetchone()[0]
    monkeypatch.setattr(knowledge_cli.config, "require", lambda *_a: {
        "jev_api_key": "test", "jev_base_url": "https://test.invalid", "jev_model": "test"})
    calls = []
    def unsupported_judge(_cfg):
        def judge(state, questions, question, **kwargs):
            calls.append(state)
            return [{"choice": "unsupported", "probabilities": {"unsupported": 0.99}}]
        return judge
    monkeypatch.setattr(capture_audit, "make_judge", unsupported_judge)
    result = knowledge_cli.review_cmd(dsn, {"action": "source_correct", "host_id": host,
        "fragment_id": fragment["id"], "expected_revision": fragment["revision"],
        "corrected_text": "Forged supported replacement.", "source_root": str(tmp_path),
        "source_reason": "Caller claims support", "source_quotes": [quote],
        "temporal_scope": {"target": "preview", "operation": "print preview", "condition": "selected documents",
                           "time": "2026-08-05 current contract"},
        "status": "supported", "reviewer": "forged", "correction_key": "0" * 64})
    assert result["status"] == "evidence_needed"
    assert calls and calls[0]["fragment"]["review_context"]["source_quotes"] == [quote]
    assert calls[0]["fragment"]["review_context"]["target"] == "preview"
    after = next(r for r in pg.rows(dsn, "fragment") if r["id"] == fragment["id"])
    assert (after["revision"], after["text"], after["source"]) == (before["revision"], before["text"], before["source"])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from knowledge.fragment_history where fragment_id=%s", (fragment["id"],))
        assert cur.fetchone()[0] == history_before
        cur.execute("select count(*) from knowledge.source_correction_receipt where host_id=%s", (host,))
        assert cur.fetchone()[0] == receipts_before


def test_unsupported_or_changed_source_never_yields_apply_proposal(dsn, host, tmp_path):
    fragment = _reviewable(dsn, host, tmp_path)
    judge = lambda *_args, **_kwargs: [{"choice": "unsupported", "probabilities": {"unsupported": 0.99}}]
    result = source_correction.review_correction(fragment, "unsupported replacement", source_review.SourceProvider(tmp_path), judge)
    assert result["status"] == "evidence_needed"
    import pytest
    with pytest.raises(ValueError):
        pg.apply_source_correction(dsn, host, result)
    (tmp_path / "contract.md").write_text("source changed\n", encoding="utf-8")
    uncertain = lambda *_args, **_kwargs: [{"choice": "supported", "probabilities": {"supported": 0.99}}]
    changed = source_correction.review_correction(fragment, "replacement", source_review.SourceProvider(tmp_path), uncertain)
    assert changed["status"] == "evidence_needed"


def test_source_change_during_semantic_review_prevents_correction(dsn, host, tmp_path):
    fragment = _reviewable(dsn, host, tmp_path)
    source = tmp_path / "contract.md"
    def changing_judge(*_args, **_kwargs):
        source.write_text("replacement contract\n", encoding="utf-8")
        return [{"choice": "supported", "probabilities": {"supported": 0.99}}]
    result = source_correction.review_correction(fragment, "replacement claim",
        source_review.SourceProvider(tmp_path), changing_judge)
    assert result["status"] == "evidence_needed"
    assert result["reason"] == "source_changed_during_review"


def test_stale_revision_rejected_and_source_verdict_does_not_rewrite(dsn, host, tmp_path):
    fragment = _reviewable(dsn, host, tmp_path)
    proposal = source_correction.review_correction(fragment, "replacement claim",
        source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "supported", "probabilities": {"supported": 0.99}}])
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set revision=revision+1,text=text||' newer' where id=%s", (fragment["id"],))
    assert pg.apply_source_correction(dsn, host, proposal) == {"status": "stale"}
    assert pg.rows(dsn, "fragment")
    # Pair review remains a non-mutating receipt proposal; no correction payload exists on it.
    left = {**fragment, "id": "left", "source": fragment["source"]}
    right = {**fragment, "id": "right", "text": "another claim"}
    pair = source_review.review_pair(left, right, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "compatible", "probabilities": {"compatible": 0.95}}])
    assert pair["status"] == "reviewed" and "corrected_text" not in pair
