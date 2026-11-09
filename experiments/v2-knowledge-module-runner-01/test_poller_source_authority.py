import json
import os

import config
import poller
import store_pg as pg
from test_store_pg import host  # noqa: F401


# configured_source_reviewer now requires an explicit runtime DB binding (runtime_db.bind_runtime_db, offline parse only).
OFFLINE_DSN = "postgresql://postgres:localtest@127.0.0.1:5432/postgres"


def _reviewer(cfg, dsn=OFFLINE_DSN, **kw):
    import runtime_db
    return poller.configured_source_reviewer(cfg, runtime_db.bind_runtime_db(dsn, provenance="explicit-test"), **kw)


def test_normal_poller_uses_exact_configured_host_binding(tmp_path, monkeypatch):
    root = tmp_path / "host-source"
    root.mkdir()
    text = "The registered project source remains within this host."
    (root / "guide.md").write_text("# Source\n" + text + "\n", encoding="utf-8")
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": "host-a", "source_authorities": {
        "host-a": {"root": str(root)}}}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    monkeypatch.setattr("capture_audit.make_judge", lambda _cfg: lambda *_a, **_k:
        [{"choice": "compatible", "probabilities": {"compatible": 0.95}}])
    reviewer = _reviewer(config.load())
    assert reviewer is not None
    ref = {"type": "official_doc", "locator": "guide.md:L2", "quote": text}
    left = {"id": "left", "revision": 1, "text": "The host source remains local.", "source": {"evidence_refs": [ref]}}
    right = {"id": "right", "revision": 2, "text": "The registered project source is local.", "source": {"evidence_refs": [ref]}}
    assert reviewer("host-a", left, right)["status"] == "reviewed"
    assert reviewer("host-b", left, right) == {"status": "evidence_needed", "reason": "source_root_host_mismatch"}


def test_normal_source_reviewer_generates_and_sends_verified_correction_to_protected_writer(tmp_path, monkeypatch):
    root = tmp_path / "bound-source"
    root.mkdir()
    quote = "The current policy uses one combined snapshot."
    (root / "policy.md").write_text(f"# Policy\n{quote}\n", encoding="utf-8")
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": "host-a", "source_authorities": {"host-a": {"root": str(root)}}}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    outputs = []
    def verifier(state, _questions, question, criteria=None):
        if "Compare the two canonical claims" in question:
            choice = "genuine_conflict"
        else:
            choice = "supported"
        return [{"choice": choice, "probabilities": {choice: 0.98}}]
    def generator(_prompt, _cwd):
        return json.dumps({"quotes": [quote], "target": "snapshot", "operation": "build",
            "condition": "all selected documents", "time": "current",
            "corrected_text": "The current policy uses one combined snapshot.",
            "action": "replace_claim", "why": "The declared source says combined."})
    def writer(dsn, host, proposal, **kwargs):
        outputs.append((dsn, host, proposal, kwargs))
        return {"status": "applied"}
    reviewer = _reviewer(config.load(), generator=generator, verifier=verifier,
        correction_writer=writer)
    ref = {"type": "official_doc", "locator": "policy.md:L2", "quote": quote}
    left = {"id": "left", "revision": 1, "text": "Each document gets a separate snapshot.", "source": {"evidence_refs": [ref]}}
    right = {"id": "right", "revision": 1, "text": "The current policy uses one combined snapshot.", "source": {"evidence_refs": [ref]}}
    result = reviewer("host-a", left, right)
    assert result == {"status": "evidence_needed", "reason": "source_correction_applied", "correction_status": "applied"}
    assert len(outputs) == 1 and outputs[0][1] == "host-a"
    assert outputs[0][2]["evidence"]["semantic_judgement"]["choice"] == "supported"
    kinds = [event["kind"] for event in reviewer.telemetry]
    assert kinds == [
        # current pipeline re-reads both sides' source proof before generating a correction
        "pair-review", "typed-verification", "source-proof-read", "source-proof-read",
        "proposal-generation", "typed-verification", "proposal-result"], kinds
    assert all("quotes" not in event and "text" not in event for event in reviewer.telemetry)
    assert reviewer("host-b", left, right)["reason"] == "source_root_host_mismatch"


def test_configured_normal_reviewer_qualifies_source_hints_with_both_current_source_contexts(tmp_path, monkeypatch):
    root = tmp_path / "hint-source"
    root.mkdir()
    left_quote = "The default route retains the chosen target."
    right_quote = "The exception route retains a different target under the stated condition."
    (root / "guide.md").write_text("# Guide\n" + left_quote + "\n" + right_quote + "\n", encoding="utf-8")
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": "host-a", "source_authorities": {
        "host-a": {"root": str(root)}}}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    captured = []
    def verifier(state, questions, question, criteria=None, **kwargs):
        captured.append((state, questions, question, criteria))
        choice = "complementary" if state.get("hint_kind") == "canon_exception" else "distinct_subject"
        return [{"choice": choice, "probabilities": {choice: 0.97}}]
    monkeypatch.setattr("capture_audit.make_judge", lambda _cfg: verifier)
    reviewer = _reviewer(config.load())
    assert reviewer is not None and callable(reviewer.review_hint)
    refs = [
        {"type": "official_doc", "locator": "guide.md:L2", "quote": left_quote},
        {"type": "official_doc", "locator": "guide.md:L3", "quote": right_quote},
    ]
    left = {"id": "left", "revision": 4, "text": "Default target remains selected.",
            "source": {"evidence_refs": [refs[0]]}}
    right = {"id": "right", "revision": 7, "text": "Under the exception condition, another target remains selected.",
             "source": {"evidence_refs": [refs[1]]}}
    exception = reviewer.review_hint("host-a", "canon_exception", left, right, question_id=42)
    alias = reviewer.review_hint("host-a", "alias_conflict", left, right, question_id=43)
    assert exception["status"] == "reviewed" and exception["hint_outcome"] == "complementary", exception
    assert alias["status"] == "reviewed" and alias["hint_outcome"] == "distinct_subject", alias
    for state, questions, _question, _criteria in captured:
        assert state["left"]["text"] == left["text"] and state["right"]["text"] == right["text"]
        assert state["left"]["source_contexts"] and state["right"]["source_contexts"]
        assert questions in (["canon_exception"], ["alias_conflict"])
    assert reviewer.review_hint("host-b", "canon_exception", left, right)["reason"] == "source_root_host_mismatch"


def test_normal_tick_dispatches_configured_source_hints_through_default_entry(dsn, tmp_path, monkeypatch):
    root = tmp_path / "source"
    root.mkdir()
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": "host-a", "source_authorities": {
        "host-a": {"root": str(root)}}}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    reviewer = _reviewer(config.load(), dsn, verifier=lambda *_a, **_k: [])
    assert reviewer and reviewer.review_hint
    monkeypatch.setattr(poller, "_candidates", lambda *_a: ([], []))
    monkeypatch.setattr(poller, "_prune", lambda *_a: None)
    monkeypatch.setattr(poller.store_pg, "unscanned", lambda *_a: [])
    monkeypatch.setattr(poller.store_pg, "recheck_contradictions", lambda *_a, **_k: {"rechecked": 0, "failed": 0})
    monkeypatch.setattr(poller.store_pg, "source_review_pending", lambda *_a, **_k: {"attempted": []})
    monkeypatch.setattr(poller.store_pg, "rescan_fragments", lambda *_a, **_k: {"rescanned": 0, "failed": 0})
    calls = []
    monkeypatch.setattr(poller.store_pg, "source_hint_pending", lambda _dsn, callback, **kwargs:
        calls.append((callback, kwargs)) or {"attempted": [], "cursor_wrapped": False})
    monkeypatch.setattr(poller, "_runnable_scans", lambda *_a: [])
    result = poller.tick(dsn, lambda *_a: {}, max_units=1, window=1, state=tmp_path / "state.json",
        contra_judge=lambda *_a: [], source_reviewer=reviewer, require_source_review=True,
        runtime_db=reviewer.runtime_db)  # the tick must use the reviewer's exact binding
    assert len(calls) == 1 and calls[0][0] == reviewer.review_hint
    assert result["source_hint"]["attempted"] == []


def test_public_normal_poller_once_runs_source_hint_through_real_store_and_configured_authority(
        dsn, host, tmp_path, monkeypatch, capsys):
    from test_source_hint_resolution import _pair_with_pending_hint
    quote = "The source identifies the same scoped behavior for this pair."
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception", quote)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        # The fixture DB/host is shared across this module; isolate this public poller probe so
        # older pending hints cannot consume its one-item fair cursor slot.
        cur.execute("update knowledge.confirmation_queue set status='answered',answered_at=now() "
                    "where confirmation_id<>%s and status='pending' and rule_id=any(%s)",
                    (qid, ["canon_exception", "alias_conflict"]))
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select alias,text from knowledge.fragment where id=any(%s::uuid[]) order by id",
                    ([r["id"] for r in rows],))
        pair = cur.fetchall()
        cur.execute("update knowledge.confirmation_queue set reason=%s::jsonb where confirmation_id=%s",
                    (json.dumps({"alias": pair[0][0], "text": pair[0][1], "with": pair[1][0], "with_text": pair[1][1]}), qid))
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": host, "source_authorities": {host: {"root": str(tmp_path)}}}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    loaded_cfg = config.load()
    monkeypatch.setattr(config, "require", lambda *_a: {**loaded_cfg, "db_url": dsn, "jev_api_key": "test",
        "jev_base_url": "https://test.invalid", "jev_model": "test"})
    monkeypatch.setattr(config, "apply_embed_env", lambda _cfg: None)
    monkeypatch.setattr("capture_audit.make_judge", lambda _cfg: lambda state, *_a, **_k:
        [{"choice": "complementary", "probabilities": {"complementary": 0.99}}]
        if state.get("hint_kind") == "canon_exception" else
        [{"choice": "compatible", "probabilities": {"compatible": 0.99}}])
    import sys
    monkeypatch.setattr(sys, "argv", ["poller.py", "--once", "--max-units", "1", "--window", "1",
        "--state", str(tmp_path / "poller-state.json")])
    poller.main()
    output = json.loads(capsys.readouterr().out)
    assert output.get("source_hint", {}).get("resolved") == 1 and output.get("source_hint", {}).get("attempted", [{}])[0].get("question_id") == qid, list(output.keys())
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, answer = cur.fetchone()
        assert status == "answered" and answer["by"] == "source_review"
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 1
        cur.execute("select id::text,revision,text from knowledge.fragment where id=any(%s::uuid[])",
                    ([r["id"] for r in rows],))
        assert len(cur.fetchall()) == 2


def test_normal_poller_has_no_implicit_source_authority(tmp_path, monkeypatch):
    cfg_file = tmp_path / "knowledge.json"
    cfg_file.write_text(json.dumps({"default_host": "host-a"}))
    os.chmod(cfg_file, 0o600)
    monkeypatch.setenv(config.PATH_ENV, str(cfg_file))
    assert _reviewer(config.load()) is None
