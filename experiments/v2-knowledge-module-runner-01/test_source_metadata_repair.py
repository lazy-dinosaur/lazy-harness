import copy
import hashlib
import json
from pathlib import Path

import pytest

import knowledge_cli
import source_evidence
import source_metadata_repair as repair
import store_pg as pg
from test_source_correction import _reviewable
from test_store_pg import host  # noqa: F401


def _proof_refs(root):
    return [
        {"type": "official_doc", "locator": "M06.md:L5", "quote":
         "The user selected the correction: weekly previous/next navigation must visit every existing month-local bucket in order (`1~7`, `8~14`, ..., final partial bucket), cross to the adjacent month's final/first bucket, and still stop at the current bucket."},
        {"type": "official_doc", "locator": "M06.md:L5", "quote":
         "Independent review found that the legacy `±7 days` arrow skipped short month-end buckets such as June 29~30."},
    ]


def _fixture(dsn, host, root):
    fragment = _reviewable(dsn, host, root)
    source = root / "M06.md"
    line = ("Independent review found that the legacy `±7 days` arrow skipped short month-end buckets such as June 29~30. "
            "The user selected the correction: weekly previous/next navigation must visit every existing month-local bucket in order "
            "(`1~7`, `8~14`, ..., final partial bucket), cross to the adjacent month's final/first bucket, and still stop at the current bucket. "
            "The date transition helpers live in a pure module so Vitest executes the boundary behavior instead of relying only on source strings.")
    source.write_text("## 2026-07-12 future-date cutoff amendment\n### Implementation map\nmap\n### Weekly bucket traversal correction\n" + line + "\n", encoding="utf-8")
    old_refs = [
        {"type": "official_doc", "locator": "M06.md", "quote": line[:400]},
        {"type": "official_doc", "locator": "M06.md#section", "quote": "Implementation map / Weekly bucket traversal correction"},
    ]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set source=jsonb_set(source,'{evidence_refs}',%s::jsonb),revision=revision+1 where id=%s",
                    (json.dumps(old_refs), fragment["id"]))
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select id::text,host_id,alias,domain,seq,text,keywords,kind::text,group_id,revision,active,
                    confidence::text,source,valid_from,superseded_at,subject_id::text from knowledge.fragment where id=%s""",
                    (fragment["id"],))
        fragment = pg._row(cur)
    return fragment, old_refs


def _proposal(fragment, root, refs=None):
    return repair.prepare(fragment, refs or _proof_refs(root), root, expected_host=fragment["host_id"])


def test_metadata_only_repair_preserves_claim_history_and_replays_idempotently(dsn, host, tmp_path):
    fragment, old_refs = _fixture(dsn, host, tmp_path)
    before = copy.deepcopy(fragment)
    proposal = _proposal(fragment, tmp_path)
    first = pg.apply_source_metadata_repair(dsn, host, proposal, source_root=tmp_path)
    replay = pg.apply_source_metadata_repair(dsn, host, proposal, source_root=tmp_path)
    assert first["status"] == "applied" and replay["status"] == "existing"
    after = next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])
    assert after["text"] == before["text"] and after["domain"] == before["domain"]
    assert after["kind"] == before["kind"] and after["active"] == before["active"]
    assert after["source"]["evidence_refs"] == _proof_refs(tmp_path)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select op,actor,snapshot->>'text',snapshot->'source'->'evidence_refs' from knowledge.fragment_history where fragment_id=%s and revision=%s",
                    (fragment["id"], after["revision"]))
        op, actor, claim, refs = cur.fetchone()
        assert (op, actor, claim) == ("update", repair.ACTOR, before["text"])
        assert refs == old_refs
        cur.execute("select actor,evidence->'old_refs',evidence->'new_refs',claim_identity_hash from knowledge.source_metadata_repair_receipt where repair_id=%s",
                    (first["repair_id"],))
        actor, saved_old, saved_new, identity_hash = cur.fetchone()
        assert actor == repair.ACTOR and saved_old == old_refs and saved_new == _proof_refs(tmp_path)
        assert identity_hash == proposal["claim_identity_hash"]
        cur.execute("select count(*) from knowledge.confirmation_queue where status='answered' and answer::text like '%metadata-repair%'")
        assert cur.fetchone()[0] == 0


def test_metadata_repair_rejects_claim_subject_basis_human_and_wrong_host_changes(dsn, host, tmp_path):
    fragment, _ = _fixture(dsn, host, tmp_path)
    proposal = _proposal(fragment, tmp_path)
    for field, value in (("text", "changed claim"), ("subject", "other subject"), ("basis", "other basis"),
                         ("human_status", "approved")):
        tampered = copy.deepcopy(proposal)
        tampered["claim_identity"][field] = value
        with pytest.raises(ValueError):
            repair.validate_proposal(tampered, host=host, fragment=fragment, host_root=tmp_path)
    with pytest.raises(ValueError, match="host or source root"):
        repair.validate_proposal(proposal, host="wrong-host", fragment=fragment, host_root=tmp_path)
    other_root = tmp_path / "other"
    other_root.mkdir()
    with pytest.raises(ValueError, match="host or source root"):
        repair.validate_proposal(proposal, host=host, fragment=fragment, host_root=other_root)


def test_metadata_repair_rejects_bad_replacement_partial_bundle_source_drift_and_stale_cas(dsn, host, tmp_path):
    fragment, _ = _fixture(dsn, host, tmp_path)
    bad = _proof_refs(tmp_path)
    bad[1] = {"type": "official_doc", "locator": "M06.md:L5", "quote": "invented"}
    with pytest.raises(source_evidence.SourceEvidenceError):
        repair.prepare(fragment, bad, tmp_path, expected_host=host)
    partial = _proof_refs(tmp_path)[:1]
    with pytest.raises(source_evidence.SourceEvidenceError, match="every existing reference"):
        repair.prepare(fragment, partial, tmp_path, expected_host=host)
    proposal = repair.prepare(fragment, _proof_refs(tmp_path), tmp_path, expected_host=host)
    # A changed source invalidates the proof before apply; no claim/citation mutation occurs.
    (tmp_path / "M06.md").write_text("changed source\n", encoding="utf-8")
    assert pg.apply_source_metadata_repair(dsn, host, proposal, source_root=tmp_path)["status"] == "stale"
    assert next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])["text"] == fragment["text"]


def test_metadata_repair_stale_revision_cas_has_no_side_effect(dsn, host, tmp_path):
    fragment, _ = _fixture(dsn, host, tmp_path)
    proposal = _proposal(fragment, tmp_path)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set revision=revision+1 where host_id=%s and id=%s",
                    (host, fragment["id"]))
    assert pg.apply_source_metadata_repair(dsn, host, proposal, source_root=tmp_path) == {"status": "stale"}
    row = next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])
    assert row["text"] == fragment["text"] and row["source"]["evidence_refs"] == fragment["source"]["evidence_refs"]


def test_metadata_repair_rejects_fake_human_origin_forged_actor_and_stale_old_refs(dsn, host, tmp_path):
    fragment, _ = _fixture(dsn, host, tmp_path)
    with pytest.raises(source_evidence.SourceEvidenceError):
        repair.prepare(fragment, [{"type": "user_utterance", "locator": "session/fake", "quote": "approved"}],
                       tmp_path, expected_host=host)
    proposal = _proposal(fragment, tmp_path)
    forged = copy.deepcopy(proposal)
    forged["actor"] = "user"
    with pytest.raises(ValueError, match="trusted source metadata-repair proposal"):
        pg.apply_source_metadata_repair(dsn, host, forged, source_root=tmp_path)
    stale = copy.deepcopy(fragment)
    stale["source"]["evidence_refs"] = []
    with pytest.raises(ValueError, match="old claim/source"):
        repair.validate_proposal(proposal, host=host, fragment=stale, host_root=tmp_path)


def test_metadata_repair_cli_and_pi_registrations_are_exposed():
    base = Path(__file__).parent
    cli = (base / "knowledge_cli.py").read_text(encoding="utf-8")
    pi = (base / "pi-extension/knowledge.ts").read_text(encoding="utf-8")
    assert '"review"' in cli and 'if action == "metadata_repair"' in cli
    assert '"review"' in cli[cli.index("COMMANDS ="):]
    assert 'Type.Literal("metadata_repair")' in pi and "new_evidence_refs" in pi
    assert 'name: "knowledge_review"' in pi


def test_metadata_repair_cli_uses_protected_writer_and_mig01_sibling_quotes(dsn, host, tmp_path):
    fragment, old_refs = _fixture(dsn, host, tmp_path)
    result = knowledge_cli.review_cmd(dsn, {"action": "metadata_repair", "host_id": host, "source_host": host,
        "fragment_id": fragment["id"], "expected_revision": fragment["revision"], "source_root": str(tmp_path),
        "new_evidence_refs": _proof_refs(tmp_path)})
    assert result["status"] == "applied"
    row = next(row for row in pg.rows(dsn, "fragment") if row["id"] == fragment["id"])
    assert row["text"] == fragment["text"] and row["source"]["evidence_refs"] == _proof_refs(tmp_path)
    assert old_refs[1]["quote"] == "Implementation map / Weekly bucket traversal correction"
