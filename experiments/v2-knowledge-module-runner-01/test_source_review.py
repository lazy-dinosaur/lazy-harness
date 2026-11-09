import source_review


def _fragment(root, name, text):
    source = root / name
    source.write_text(text + "\n", encoding="utf-8")
    return {"id": name, "revision": 1, "text": text,
            "source": {"evidence_refs": [{"type": "official_doc", "locator": name + ":L1", "quote": text}]}}


def test_semantic_review_uses_both_contexts_and_returns_source_origin_not_human_approval(tmp_path):
    left = _fragment(tmp_path, "left.md", "receipt retries resume the recorded operation")
    right = _fragment(tmp_path, "right.md", "purged projection identities must not reactivate")
    seen = []
    def judge(state, texts, question, criteria=None):
        seen.append((state, texts, question, criteria))
        return [{"choice": "different_target", "probabilities": {"different_target": 0.95}}]

    receipt = source_review.review_pair(left, right, source_review.SourceProvider(tmp_path), judge)

    assert receipt["status"] == "reviewed" and receipt["verdict"] == "different_target"
    assert receipt["origin"] == "live-root" and receipt["confidence"] == 0.95
    assert receipt["left_id"] == "left.md" and receipt["right_id"] == "right.md"
    assert receipt["left_revision"] == receipt["right_revision"] == 1
    assert receipt["left_source_fingerprint"] == source_review.SourceProvider(tmp_path).read_fragment(left)["fingerprint"]
    assert "source_contexts" in seen[0][0]["left"] and "source_contexts" in seen[0][0]["right"]
    assert seen[0][3] == source_review.SOURCE_REVIEW_CRITERIA
    assert "human" in seen[0][2] and not receipt.get("decision")


def test_semantic_uncertainty_or_missing_source_stays_evidence_needed(tmp_path):
    left = _fragment(tmp_path, "left.md", "same named concept, one operation")
    right = _fragment(tmp_path, "right.md", "same named concept, another operation")
    uncertain = lambda *_args, **_kwargs: [{"choice": "compatible", "probabilities": {"compatible": 0.55}}]
    result = source_review.review_pair(left, right, source_review.SourceProvider(tmp_path), uncertain)
    assert result["status"] == "evidence_needed"
    assert result["reason"] == "semantic_uncertain"
    absent = source_review.review_pair(left, {**right, "source": {"evidence_refs": []}},
        source_review.SourceProvider(tmp_path), uncertain)
    assert absent["status"] == "evidence_needed"


def test_source_change_during_semantic_review_is_not_receipted(tmp_path):
    left = _fragment(tmp_path, "left.md", "original source claim")
    right = _fragment(tmp_path, "right.md", "other source claim")
    def racing_judge(*_args, **_kwargs):
        (tmp_path / "left.md").write_text("changed source claim\\n", encoding="utf-8")
        return [{"choice": "genuine_conflict", "probabilities": {"genuine_conflict": 0.99}}]

    result = source_review.review_pair(left, right, source_review.SourceProvider(tmp_path), racing_judge)
    assert result["status"] == "evidence_needed"
    assert result["reason"] == "source_changed_during_review"


def test_agent_source_review_requires_bound_quotes_and_same_scope_for_genuine_conflict(tmp_path):
    left = _fragment(tmp_path, "left.md", "Historical staff controls keep all and former outside ordinary five-row limit.")
    right = _fragment(tmp_path, "right.md", "Historical staff controls keep all and former outside ordinary five-row limit.")
    provider = source_review.SourceProvider(tmp_path)
    common = {"left": ["Historical staff controls keep all and former outside ordinary five-row limit."],
              "right": ["Historical staff controls keep all and former outside ordinary five-row limit."]}
    compatible = source_review.review_pair_from_agent(left, right, provider, verdict="compatible",
        explanation="The broad statement entails both conjuncts; the claims can both be true.", source_quotes=common)
    assert compatible["status"] == "reviewed" and compatible["verdict"] == "compatible"
    assert compatible["evidence"]["judgement"]["reviewer"] == "source-grounded-agent"
    invalid = source_review.review_pair_from_agent(left, right, provider, verdict="genuine_conflict",
        explanation="opposites", source_quotes=common, opposed_assertions={"left": "missing", "right": "missing"},
        same_scope={"target": "x", "operation": "y", "condition": "z", "time": "t", "authority": "a"})
    assert invalid["status"] == "evidence_needed"


def test_and_decomposition_accepts_the_historical_staff_summary_and_both_conjuncts(tmp_path):
    source = "Historical staff controls keep all/former outside the ordinary five-row scroll limit.\n"
    (tmp_path / "staff.md").write_text(source, encoding="utf-8")
    ref = {"type": "official_doc", "locator": "staff.md:L1", "quote": source.strip()}
    left = {"id": "left", "revision": 1,
        "text": "Historical staff controls keep all/former outside the ordinary five-row scroll limit.",
        "source": {"evidence_refs": [ref]}}
    right = {"id": "right", "revision": 1,
        "text": "Historical staff controls keep all outside the ordinary five-row scroll limit AND keep former outside that limit.",
        "source": {"evidence_refs": [ref]}}
    receipt = source_review.review_pair_from_agent(left, right, source_review.SourceProvider(tmp_path),
        verdict="compatible", explanation="The summary entails both conjuncts.", source_quotes={"left": [source.strip()], "right": [source.strip()]})
    assert receipt["status"] == "reviewed" and receipt["verdict"] == "compatible"


def test_procedure_and_unapproved_current_status_are_compatible(tmp_path):
    planned = "Initial backfill occurs under separate approval immediately before the compatible desktop update."
    status = "Initial backfill remains unapproved and has not occurred."
    (tmp_path / "plan.md").write_text(planned + "\n" + status + "\n", encoding="utf-8")
    left = {"id": "plan", "revision": 1, "text": planned,
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "plan.md:L1", "quote": planned}]}}
    right = {"id": "status", "revision": 1, "text": status,
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "plan.md:L2", "quote": status}]}}
    receipt = source_review.review_pair_from_agent(left, right, source_review.SourceProvider(tmp_path),
        verdict="compatible", explanation="One is a rollout procedure; the other is the current rollout status.",
        source_quotes={"left": [planned], "right": [status]})
    assert receipt["status"] == "reviewed" and receipt["verdict"] == "compatible"


def test_genuine_conflict_requires_exact_opposition_and_identical_scope_axes(tmp_path):
    left_claim = "The same preview always renders each selected document separately."
    right_claim = "The same preview never renders each selected document separately."
    (tmp_path / "a.md").write_text(left_claim + "\n", encoding="utf-8")
    (tmp_path / "b.md").write_text(right_claim + "\n", encoding="utf-8")
    left = {"id": "a", "revision": 1, "text": left_claim,
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "a.md:L1", "quote": left_claim}]}}
    right = {"id": "b", "revision": 1, "text": right_claim,
        "source": {"evidence_refs": [{"type": "official_doc", "locator": "b.md:L1", "quote": right_claim}]}}
    scope = {"target": "same preview", "operation": "render selected documents", "condition": "same selection",
             "time": "current contract", "authority": "same source authority"}
    receipt = source_review.review_pair_from_agent(left, right, source_review.SourceProvider(tmp_path),
        verdict="genuine_conflict", explanation="Opposite assertions at identical scope.",
        source_quotes={"left": [left_claim], "right": [right_claim]},
        opposed_assertions={"left": left_claim, "right": right_claim}, same_scope=scope)
    assert receipt["status"] == "reviewed" and receipt["verdict"] == "genuine_conflict"
    incomplete = source_review.review_pair_from_agent(left, right, source_review.SourceProvider(tmp_path),
        verdict="genuine_conflict", explanation="Opposite assertions.", source_quotes={"left": [left_claim], "right": [right_claim]},
        opposed_assertions={"left": left_claim, "right": right_claim}, same_scope={"target": "same preview"})
    assert incomplete["status"] == "evidence_needed"


def test_source_review_requires_conjunct_decomposition_and_same_scope_opposition():
    question = source_review.SOURCE_REVIEW_QUESTION
    assert "decompose" in question and "every component" in question
    assert "same target, operation" in question and "condition, time, and authority" in question
    assert "can be true together" in question and "entails the narrower claim" in question


def test_same_subject_words_never_create_entity_merge_authority(tmp_path):
    left = _fragment(tmp_path, "left.md", "Subject X performs procedure A")
    right = _fragment(tmp_path, "right.md", "Subject X has rollout status B")
    receipt = source_review.review_pair(left, right, source_review.SourceProvider(tmp_path),
        lambda *_args, **_kwargs: [{"choice": "compatible", "probabilities": {"compatible": 0.91}}])
    assert receipt["verdict"] == "compatible"
    assert "subject_merge" not in receipt and "merged_subject" not in receipt
