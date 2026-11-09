import json
import uuid

import knowledge_cli
import source_review
import store_pg as pg
from test_source_review_store import _absorb_for_review
from test_store_pg import host  # noqa: F401


def _pair_with_pending_hint(dsn, host_id, tmp_path, rule_id, quote):
    marker = uuid.uuid4().hex[:8]
    units = [_absorb_for_review(dsn, host_id, f"범위 설명은 항목 {marker}-{n}을 다룬다") for n in (1, 2)]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select f.id::text,f.alias,f.revision,f.text,f.source,a.entry_id::text,a.fact_index
                       from knowledge.fragment f join knowledge.absorption a on a.fragment_ref=f.id
                       where a.work_unit_id=any(%s::uuid[]) and a.decision::text='absorbed' order by f.id""", (units,))
        rows = pg._rows(cur)
    source_file = tmp_path / "source.md"
    source_file.write_text(quote + "\n", encoding="utf-8")
    refs = [{"type": "official_doc", "locator": "source.md:L1", "quote": quote}]
    for row in rows:
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set revision=revision+1,source=jsonb_set(source,'{evidence_refs}',%s::jsonb) where id=%s",
                        (json.dumps(refs), row["id"]))
        row["revision"] += 1
        row["source"]["evidence_refs"] = refs
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason)
                       values (%s,%s,%s,%s) returning confirmation_id""",
                    (rows[0]["entry_id"], rows[0]["fact_index"], rule_id,
                     # the scan writes the pair as alias/text (store_pg canon_exception producer), not as ids
                     json.dumps({"alias": rows[0]["alias"], "text": rows[0]["text"],
                                 "with": rows[1]["alias"], "with_text": rows[1]["text"]})))
        qid = cur.fetchone()[0]
    return qid, rows


def test_source_resolves_complementary_exception_hints_without_human_answer(dsn, host, tmp_path):
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception",
        "The source identifies the same scoped behavior for this pair.")
    data = {"action": "source_hint", "host_id": host, "question_id": qid,
        "left_fragment_id": rows[0]["id"], "right_fragment_id": rows[1]["id"],
        "left_revision": rows[0]["revision"], "right_revision": rows[1]["revision"],
        "source_root": str(tmp_path), "source_verdict": "compatible", "outcome": "complementary",
        "source_reason": "Exact source supports both scoped facts without a user decision.",
        "source_quotes": {"left": ["The source identifies the same scoped behavior for this pair."],
                          "right": ["The source identifies the same scoped behavior for this pair."]}}
    first = knowledge_cli.review_cmd(dsn, data)
    replay = knowledge_cli.review_cmd(dsn, data)
    assert first["status"] == "resolved" and replay["status"] == "existing"
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, answer = cur.fetchone()
        assert status == "answered" and answer["by"] == "source_review" and "quote" not in answer
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 1
        cur.execute("select id::text,revision,text from knowledge.fragment where id=any(%s::uuid[])",
                    ([r["id"] for r in rows],))
        after = {r[0]: (r[1], r[2]) for r in cur.fetchall()}
        assert all(after[r["id"]] == (r["revision"], r["text"]) for r in rows)


def test_normal_hint_accepts_receipt_for_pair_rebound_during_review(dsn, host, tmp_path):
    quote = "The source identifies the same scoped behavior for this pair."
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception", quote)
    def reviewer(source_host, kind, left, right, question_id=None):
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set revision=revision+1 where host_id=%s and id=any(%s::uuid[])",
                        (source_host, [left["id"], right["id"]]))
        rebound = [{**left, "revision": left["revision"] + 1}, {**right, "revision": right["revision"] + 1}]
        return source_review.review_hint_pair(kind, rebound[0], rebound[1],
            source_review.SourceProvider(tmp_path),
            lambda *_a, **_k: [{"choice": "complementary", "probabilities": {"complementary": 0.98}}],
            question_id=question_id)
    result = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    assert result["resolved"] == 1 and result["attempted"][0]["status"] == "resolved", result
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select revision from knowledge.fragment where id=any(%s::uuid[]) order by id",
                    ([row["id"] for row in rows],))
        assert [row[0] for row in cur.fetchall()] == [row["revision"] + 1 for row in rows]


def test_alias_qualification_never_merges_and_same_entity_stays_pending(dsn, host, tmp_path):
    quote = "The source identifies the same scoped behavior for this pair."
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "alias_conflict", quote)
    data = {"action": "source_hint", "host_id": host, "question_id": qid,
        "left_fragment_id": rows[0]["id"], "right_fragment_id": rows[1]["id"],
        "left_revision": rows[0]["revision"], "right_revision": rows[1]["revision"],
        "source_root": str(tmp_path), "source_verdict": "different_target", "outcome": "distinct_subject",
        "source_reason": "Exact source evidence identifies distinct source entities.",
        "source_quotes": {"left": [quote], "right": [quote]}}
    result = knowledge_cli.review_cmd(dsn, data)
    assert result["status"] == "resolved"
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, answer = cur.fetchone()
        assert status == "answered" and answer["outcome"] == "distinct_subject"
        cur.execute("select generation from knowledge.subject_generation where host_id=%s", (host,))
        before = cur.fetchone()
        qid2, more = _pair_with_pending_hint(dsn, host, tmp_path, "alias_conflict", quote)
        blocked = knowledge_cli.review_cmd(dsn, {"action": "source_hint", "host_id": host, "question_id": qid2,
            "left_fragment_id": more[0]["id"], "right_fragment_id": more[1]["id"],
            "left_revision": more[0]["revision"], "right_revision": more[1]["revision"],
            "source_root": str(tmp_path), "source_verdict": "compatible", "outcome": "same_subject_merge_required",
            "source_reason": "The source supports a same-subject finding, but merge authority remains user-protected.",
            "source_quotes": {"left": [quote], "right": [quote]}})
        assert blocked["status"] == "merge_required"
        cur.execute("select status from knowledge.confirmation_queue where confirmation_id=%s", (qid2,))
        assert cur.fetchone()[0] == "pending"
        cur.execute("select generation from knowledge.subject_generation where host_id=%s", (host,))
        assert cur.fetchone() == before


def test_normal_alias_hint_rechecks_current_source_before_human_boundary(dsn, host, tmp_path):
    from test_declared_alias import _absorb
    quote = "The source identifies the same scoped behavior for these subjects."
    texts = ["Adapter alpha retains the scoped route.", "Adapter beta retains the scoped route."]
    units = [_absorb(dsn, host, text, f"Adapter {name}") for text, name in zip(texts, ("alpha", "beta"))]
    source_file = tmp_path / "source.md"
    source_file.write_text(quote + "\n", encoding="utf-8")
    refs = [{"type": "official_doc", "locator": "source.md:L1", "quote": quote}]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select f.id::text,f.revision,f.text,f.source,f.subject_id::text,a.entry_id::text,a.fact_index
                       from knowledge.fragment f join knowledge.absorption a on a.fragment_ref=f.id
                       where a.work_unit_id=any(%s::uuid[]) and a.decision::text='absorbed' order by f.id""", (units,))
        rows = pg._rows(cur)
    assert len(rows) == 2
    for row in rows:
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set source=jsonb_set(source,'{evidence_refs}',%s::jsonb),revision=revision+1 where id=%s",
                        (json.dumps(refs), row["id"]))
        row["revision"] += 1
        row["source"]["evidence_refs"] = refs
    alias = "declared-alias-" + uuid.uuid4().hex
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("insert into knowledge.subject_alias(host_id,alias,subject_id,kind,source_fragment_id,source_revision) "
                    "values (%s,%s,%s,'declared',%s,%s)",
                    (host, alias, rows[0]["subject_id"], rows[0]["id"], rows[0]["revision"]))
        cur.execute("insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason) values (%s,%s,'alias_conflict',%s) returning confirmation_id",
                    (rows[0]["entry_id"], rows[0]["fact_index"], json.dumps({"alias": alias,
                     "subject_id": rows[0]["subject_id"], "other_id": rows[1]["subject_id"]})))
        qid = cur.fetchone()[0]
        cur.execute("select generation from knowledge.subject_generation where host_id=%s", (host,))
        generation_before = cur.fetchone()
    calls = []
    def reviewer(_source_host, kind, left, right, question_id=None):
        return source_review.review_hint_pair(kind, left, right, source_review.SourceProvider(tmp_path),
            lambda state, questions, _text, **_kwargs: (calls.append(state),
                [{"choice": "same_subject", "probabilities": {"same_subject": 0.99}}])[1],
            question_id=question_id)
    first = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    second = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    assert first["human_required"] == 1 and first["resolved"] == 0, first
    assert second["human_required"] == 1 and second["resolved"] == 0 and len(calls) == 2, second
    (tmp_path / "source.md").unlink()
    third = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    assert third["evidence_needed"] == 1 and third["human_required"] == 0 and len(calls) == 2, third
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, answer = cur.fetchone()
        assert status == "pending" and answer is None
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 1
        cur.execute("select generation from knowledge.subject_generation where host_id=%s", (host,))
        assert cur.fetchone() == generation_before


def test_normal_hint_source_failure_stays_pending_for_internal_retry(dsn, host, tmp_path):
    quote = "The source identifies the same scoped behavior for this pair."
    qid, _rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception", quote)
    (tmp_path / "source.md").unlink()
    calls = []
    def reviewer(_host, kind, left, right, question_id=None):
        return source_review.review_hint_pair(kind, left, right, source_review.SourceProvider(tmp_path),
            lambda *_a, **_k: calls.append(True), question_id=question_id)
    result = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    assert result["evidence_needed"] == 1 and result["resolved"] == 0
    assert result["attempted"][0]["status"] == "evidence_needed" and calls == []
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        assert cur.fetchone() == ("pending", None)
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 0


def test_normal_hint_version_change_during_judgement_is_stale_and_not_closed(dsn, host, tmp_path):
    quote = "The source identifies the same scoped behavior for this pair."
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception", quote)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select alias,text from knowledge.fragment where id=any(%s::uuid[]) order by id",
                    ([r["id"] for r in rows],))
        pair = cur.fetchall()
        cur.execute("update knowledge.confirmation_queue set reason=%s::jsonb where confirmation_id=%s",
                    (json.dumps({"alias": pair[0][0], "text": pair[0][1], "with": pair[1][0], "with_text": pair[1][1]}), qid))
    def reviewer(_host, kind, left, right, question_id=None):
        proposal = source_review.review_hint_pair(kind, left, right, source_review.SourceProvider(tmp_path),
            lambda *_a, **_k: [{"choice": "complementary", "probabilities": {"complementary": 0.99}}],
            question_id=question_id)
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set revision=revision+1 where id=%s", (left["id"],))
        return proposal
    result = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    # current code re-reads the pair after review; a version change is reported as stale or evidence_needed --
    # either way the question stays pending and no receipt is written (asserted below)
    assert result["resolved"] == 0 and result.get("stale", 0) + result.get("evidence_needed", 0) == 1, result
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        assert cur.fetchone() == ("pending", None)
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 0


def test_normal_source_hint_pending_uses_typed_review_and_protected_writer(dsn, host, tmp_path):
    quote = "The source identifies the same scoped behavior for this pair."
    qid, rows = _pair_with_pending_hint(dsn, host, tmp_path, "canon_exception", quote)
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select alias,text from knowledge.fragment where id=any(%s::uuid[]) order by id",
                    ([r["id"] for r in rows],))
        pair = cur.fetchall()
        cur.execute("update knowledge.confirmation_queue set reason=%s::jsonb where confirmation_id=%s",
                    (json.dumps({"alias": pair[0][0], "text": pair[0][1], "with": pair[1][0], "with_text": pair[1][1]}), qid))
    source_file = tmp_path / "source.md"
    reviewed = []
    def reviewer(source_host, kind, left, right, question_id=None):
        return source_review.review_hint_pair(kind, left, right,
            source_review.SourceProvider(tmp_path),
            lambda state, questions, _text, **_kwargs: (
                reviewed.append((state, questions)),
                [{"choice": "complementary", "probabilities": {"complementary": 0.98}}])[1],
            question_id=question_id)
    result = pg.source_hint_pending(dsn, reviewer, limit=1, host=host)
    assert result["attempted"][0]["question_id"] == qid
    assert result["resolved"] == 1 and result["human_required"] == 0, result
    assert len(reviewed) == 1 and reviewed[0][0]["left"]["source_contexts"]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, answer = cur.fetchone()
        assert status == "answered" and answer["by"] == "source_review"
        cur.execute("select count(*) from knowledge.source_hint_receipt where confirmation_id=%s", (qid,))
        assert cur.fetchone()[0] == 1
        cur.execute("select id::text,revision,text from knowledge.fragment where id=any(%s::uuid[])",
                    ([r["id"] for r in rows],))
        assert len(cur.fetchall()) == 2
