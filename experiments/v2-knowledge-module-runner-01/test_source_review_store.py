import json
import uuid

import digest_driver
import source_review
import store_pg as pg
from test_store_pg import fixture, host, judgement  # noqa: F401 (fixture)


def _absorb_for_review(dsn, host_id, text):
    body = judgement(host_id, text=text)
    body["facts"][0]["subject"] = "범위 설명"
    entry = pg.register(dsn, body)
    pg.batch(dsn, 1, {entry["entry_id"]: [fixture(text=text)]}, entry_ids=[entry["entry_id"]])
    pg.complete(dsn, body["work_unit_id"])
    result = digest_driver.run_digestion(dsn, body["work_unit_id"],
        lambda packet: {"answers": fixture(text=packet["state"]["candidate_fact"])["answers"]})
    assert result["status"] == "absorbed", result
    return body["work_unit_id"]


def test_source_pending_rechecks_current_revision_before_resolving_old_question(dsn, host, tmp_path):
    units = [_absorb_for_review(dsn, host, f"범위 설명은 현재 문구 {n}이다") for n in (1, 2)]
    source = tmp_path / "current.md"
    quote = "The current contract supports both revised claims in their stated scope."
    source.write_text(quote + "\n", encoding="utf-8")
    refs = [{"type": "official_doc", "locator": "current.md:L1", "quote": quote}]
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select f.id::text,f.revision,f.text,f.source,a.entry_id::text,a.fact_index
                       from knowledge.fragment f join knowledge.absorption a on a.fragment_ref=f.id
                       where a.work_unit_id=any(%s::uuid[]) and a.decision::text='absorbed' order by f.id""", (units,))
        rows = pg._rows(cur)
    for row in rows:
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set source=jsonb_set(source,'{evidence_refs}',%s::jsonb),revision=revision+1 where id=%s",
                        (json.dumps(refs), row["id"]))
        row["revision"] += 1
        row["source"]["evidence_refs"] = refs
    left, right = rows
    reason = {"alias": left["id"], "text": left["text"], "id": left["id"], "rev": left["revision"],
              "with": right["id"], "with_text": right["text"], "with_id": right["id"], "with_rev": right["revision"]}
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason,resolution) values (%s,%s,'canon_contradiction',%s,'open') returning confirmation_id",
                    (left["entry_id"], left["fact_index"], json.dumps(reason)))
        qid = cur.fetchone()[0]
        cur.execute("insert into knowledge.confirmation_queue(entry_id,fact_index,rule_id,reason,resolution) values (%s,%s,'canon_contradiction',%s,'open') returning confirmation_id",
                    (left["entry_id"], left["fact_index"] + 1, json.dumps(reason)))
        qid2 = cur.fetchone()[0]
        cur.execute("update knowledge.fragment set revision=revision+1,text=text||' current' where id=%s", (left["id"],))
    def reviewer(_host, current_left, current_right):
        return source_review.review_pair_from_agent(current_left, current_right, source_review.SourceProvider(tmp_path),
            verdict="compatible", explanation="The source confirms coexistence at the current revision.",
            source_quotes={"left": [quote], "right": [quote]})
    result = pg.source_review_pending(dsn, reviewer, host=host, question_ids=[qid, qid2], limit=1, after_id=0)
    next_result = pg.source_review_pending(dsn, reviewer, host=host, question_ids=[qid, qid2], limit=1,
        after_id=result["last_id"])
    assert result["last_id"] == qid and next_result["last_id"] == qid2
    assert result["reviewed"] == 1 and result["resolved"] == 1 and result["stale"] == 0
    assert next_result["reviewed"] == 1 and next_result["resolved"] == 1 and next_result["stale"] == 0
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select status,resolution,answer::jsonb from knowledge.confirmation_queue where confirmation_id=%s", (qid,))
        status, resolution, answer = cur.fetchone()
        assert (status, resolution) == ("answered", "resolved")
        assert answer["receipt_id"] and "quote" not in answer
        cur.execute("select left_revision from knowledge.source_review_receipt where receipt_id=%s", (answer["receipt_id"],))
        assert cur.fetchone()[0] == left["revision"] + 1


def test_source_receipt_is_host_scoped_revision_checked_and_idempotent(dsn, host, tmp_path):
    unit_left = _absorb_for_review(dsn, host, "범위 설명은 300자다")
    unit_right = _absorb_for_review(dsn, host, "범위 설명은 1000자다")
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("""select f.id::text as id, f.revision, f.text, f.source from knowledge.fragment f
                       join knowledge.absorption a on a.fragment_ref=f.id
                       where a.work_unit_id=any(%s::uuid[]) and a.decision::text='absorbed'""",
                    ([unit_left, unit_right],))
        fragments = [dict(zip([column.name for column in cur.description], row)) for row in cur.fetchall()]
    assert len(fragments) == 2
    left, right = fragments
    docs = []
    for n, fragment in enumerate((left, right)):
        path = tmp_path / f"source-{n}.md"
        quote = f"supported claim {n}"
        path.write_text(quote + "\n", encoding="utf-8")
        refs = [{"type": "official_doc", "locator": path.name + ":L1", "quote": quote}]
        with pg.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("update knowledge.fragment set source=jsonb_set(source,'{evidence_refs}',%s::jsonb),revision=revision+1 where id=%s",
                        (json.dumps(refs), fragment["id"]))
        docs.append(path)
    current = [r for r in pg.rows(dsn, "fragment") if r["id"] in {left["id"], right["id"]}]
    lrow, rrow = current
    proposal = source_review.review_pair(lrow, rrow, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "compatible", "probabilities": {"compatible": 0.97}}])

    first = pg.record_source_review_receipt(dsn, host, proposal)
    second = pg.record_source_review_receipt(dsn, host, proposal)
    assert first["status"] == "recorded" and second["status"] == "existing"
    assert len(pg.source_review_receipts(dsn, host)) == 1
    # A same-input re-review may supersede a mistaken semantic verdict: retain the old receipt,
    # but allow a different typed verdict under a distinct idempotency key.
    corrected_verdict = source_review.review_pair(lrow, rrow, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "genuine_conflict", "probabilities": {"genuine_conflict": 0.96}}])
    assert corrected_verdict["receipt_key"] != proposal["receipt_key"]
    superseding = pg.record_source_review_receipt(dsn, host, corrected_verdict)
    assert superseding["status"] == "recorded" and superseding["verdict"] == "genuine_conflict"
    assert {r["verdict"] for r in pg.source_review_receipts(dsn, host)} == {"compatible", "genuine_conflict"}
    assert pg.record_source_review_receipt(dsn, str(uuid.uuid4()), proposal)["status"] == "stale"
    with pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("update knowledge.fragment set text=text || ' changed',revision=revision+1 where id=%s", (lrow["id"],))
    assert pg.record_source_review_receipt(dsn, host, proposal)["status"] == "stale"
    assert len(pg.source_review_receipts(dsn, host)) == 2
