"""Manual controls: isolated unit scope, observable failures, and one real PG case.

Run stdlib tests directly, without unrelated conftest embedding/server fixtures.
exercise_one_case(dsn) is explicitly called only by an owned disposable-PG probe.
"""
import test_session_guard  # fail closed before application imports
import contextlib
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import embed
import manual_control as control
import store_pg

UID = "49f18b43-f606-4414-9319-a6845a128cb3"


def state(status="active", entry_state="proposed", routed=False):
    return {"work_unit_id": UID, "status": status,
            "entries": [{"entry_id": "owned-entry", "state": entry_state}],
            "routing": [{"domain": "manual"}] if routed else [], "canonicals": []}


class ManualControls(unittest.TestCase):
    def test_direct_inspection_requires_explicit_database(self):
        for dsn in (None, "", "   "):
            with self.subTest(dsn=dsn), patch.object(control.knowledge_cli, "snapshot") as snapshot:
                with self.assertRaises(control.ControlError) as raised:
                    control.inspect_state(dsn, UID)
                self.assertEqual(raised.exception.code, "E_DSN")
                snapshot.assert_not_called()

    def test_document_completion_is_trusted_code_not_a_fake_user_quote(self):
        producer = unittest.mock.Mock(return_value={"status": "completed"})
        with patch.object(control, "inspect_state", side_effect=[state(entry_state="provisional"), state("completed", "eligible")]), \
             patch.object(control.knowledge_cli, "complete") as public_complete:
            out = control.run_step("explicit", "complete", {"work_unit_id": UID}, completion_producer=producer)
        self.assertTrue(out["ok"])
        public_complete.assert_not_called()
        producer.assert_called_once_with("explicit", {"work_unit_id": UID})

    def test_completion_producer_is_not_json_or_another_stage(self):
        for stage, producer in (("complete", {"approved": True}), ("status", lambda *_: {})):
            with patch.object(control, "inspect_state") as inspect:
                out = control.run_step("explicit", stage, {"work_unit_id": UID}, completion_producer=producer)
                self.assertEqual(out["error"]["code"], "E_PRODUCER")
                inspect.assert_not_called()

    def test_document_review_passes_existing_semantic_grounding_flag(self):
        with patch.object(control, "inspect_state", return_value=state()), \
             patch.object(control.worktime_driver, "run_worktime", return_value={"results": [], "failures": []}) as review:
            out = control.run_step("explicit", "review", {"work_unit_id": UID}, judge=lambda _: {}, semantic_grounding=True)
        self.assertTrue(out["ok"])
        self.assertIs(review.call_args.kwargs["semantic_grounding"], True)
        for stage, value in (("status", True), ("review", "true")):
            out = control.run_step("explicit", stage, {"work_unit_id": UID}, judge=lambda _: {}, semantic_grounding=value)
            self.assertEqual(out["error"]["code"], "E_INPUT")

    def test_record_can_use_trusted_document_producer(self):
        payload = {"host_id": "owned-host", "work_unit_id": UID, "facts": []}
        producer = unittest.mock.Mock(return_value={"work_unit_id": UID, "entry_id": "owned-entry"})
        with patch.object(control, "inspect_state", side_effect=[ValueError("unknown work_unit_id"), state()]), \
             patch.object(control.knowledge_cli, "record") as public_record:
            out = control.run_step("explicit", "record", payload, record_producer=producer)
        self.assertTrue(out["ok"])
        producer.assert_called_once_with("explicit", payload)
        public_record.assert_not_called()
        self.assertEqual(out["after"]["work_unit_id"], UID)

    def test_producer_cannot_be_json_or_used_for_other_stage(self):
        for stage, producer in (("record", {"trusted": True}), ("status", lambda *_: {})):
            with patch.object(control, "inspect_state") as inspect:
                out = control.run_step("explicit", stage, {"host_id": "h", "work_unit_id": UID}, record_producer=producer)
                self.assertFalse(out["ok"])
                self.assertEqual(out["error"]["code"], "E_PRODUCER")
                inspect.assert_not_called()

    def test_unknown_stage_has_no_database_access(self):
        with patch.object(control, "inspect_state") as inspect:
            out = control.run_step("explicit", "force-state", {})
            self.assertEqual(out["error"]["code"], "E_STAGE")
            inspect.assert_not_called()

    def test_explicit_database_host_unit_and_judge(self):
        for dsn, stage, data, code in [
            ("", "status", {"work_unit_id": UID}, "E_DSN"),
            ("explicit", "record", {}, "E_HOST"),
            ("explicit", "complete", {}, "E_UNIT"),
            ("explicit", "review", {"work_unit_id": UID}, "E_JUDGE"),
            ("explicit", "status", {"work_unit_id": UID, "host_id": "sibling"}, "E_INPUT"),
        ]:
            with self.subTest(stage=stage, code=code), patch.object(control, "inspect_state") as inspect:
                self.assertEqual(control.run_step(dsn, stage, data)["error"]["code"], code)
                inspect.assert_not_called()

    def test_review_is_scoped_to_only_this_units_proposed_entries(self):
        before = state()
        before["entries"].append({"entry_id": "already-done", "state": "absorbed"})
        judge = lambda packet: {}
        with patch.object(control, "inspect_state", side_effect=[before, state(entry_state="provisional")]), \
             patch.object(control.worktime_driver, "run_worktime", return_value={"results": [], "failures": []}) as review:
            out = control.run_step("explicit", "review", {"work_unit_id": UID}, judge=judge)
        self.assertTrue(out["ok"])
        self.assertEqual(review.call_args.kwargs["entry_ids"], ["owned-entry"])
        self.assertEqual(review.call_args.args, ("explicit", 1, judge))
        self.assertEqual(out["before"]["entries"][0]["state"], "proposed")
        self.assertEqual(out["after"]["entries"][0]["state"], "provisional")

    def test_digest_does_not_implicitly_route(self):
        with patch.object(control, "inspect_state", return_value=state("completed")), \
             patch.object(control.domain_router, "route_pending") as route, \
             patch.object(control.digest_driver, "run_digestion") as digest:
            out = control.run_step("explicit", "digest", {"work_unit_id": UID}, judge=lambda _: {})
        self.assertEqual(out["error"]["code"], "E_NOT_ROUTED")
        route.assert_not_called()
        digest.assert_not_called()

    def test_route_requires_completion(self):
        with patch.object(control, "inspect_state", return_value=state()), \
             patch.object(control.domain_router, "route_pending") as route:
            out = control.run_step("explicit", "route", {"work_unit_id": UID})
        self.assertEqual(out["error"]["code"], "E_NOT_COMPLETED")
        route.assert_not_called()

    def test_typed_review_rejection_is_not_success(self):
        rejected = {"results": [{"entry_id": "owned-entry", "state": "rejected_input",
                                "facts": [{"errors": [{"code": "E_ANSWER"}]}]}], "failures": []}
        with patch.object(control, "inspect_state", side_effect=[state(), state(entry_state="rejected_input")]), \
             patch.object(control.worktime_driver, "run_worktime", return_value=rejected):
            out = control.run_step("explicit", "review", {"work_unit_id": UID}, judge=lambda _: {})
        self.assertFalse(out["ok"])
        self.assertEqual(out["after"]["entries"][0]["state"], "rejected_input")
        self.assertEqual(out["result"]["results"][0]["facts"][0]["errors"][0]["code"], "E_ANSWER")

    def test_refused_completion_is_not_success(self):
        with patch.object(control, "inspect_state", return_value=state()), \
             patch.object(control.knowledge_cli, "complete", return_value={"ok": False, "errors": [{"code": "E_CONFIRM"}]}):
            out = control.run_step("explicit", "complete", {"work_unit_id": UID, "user_quote": "맞지?"})
        self.assertFalse(out["ok"])
        self.assertEqual(out["result"]["errors"][0]["code"], "E_CONFIRM")

    def test_exception_exposes_after_state_without_leaking_exception_text(self):
        with patch.object(control, "inspect_state", side_effect=[state(), state("completed")]), \
             patch.object(control.knowledge_cli, "complete", side_effect=RuntimeError("password=do-not-print")):
            out = control.run_step("explicit", "complete", {"work_unit_id": UID, "user_quote": "확정한다"})
        self.assertFalse(out["ok"])
        self.assertEqual(out["after"]["status"], "completed")
        self.assertNotIn("password", json.dumps(out))

    def test_after_state_read_failure_is_not_success(self):
        with patch.object(control, "inspect_state", side_effect=[state(), RuntimeError("hidden")]), \
             patch.object(control.knowledge_cli, "complete", return_value={"status": "completed"}):
            out = control.run_step("explicit", "complete", {"work_unit_id": UID, "user_quote": "확정한다"})
        self.assertFalse(out["ok"])
        self.assertEqual(out["snapshot_error"]["code"], "E_STATE_READ")

    def test_cli_requires_explicit_database(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            control.main(["status", "--unit", UID])
        self.assertEqual(raised.exception.code, 2)

    def test_cli_forwards_fixture_and_one_unit(self):
        with patch.object(control, "run_step", return_value={"ok": True}) as run, \
             contextlib.redirect_stdout(io.StringIO()) as output:
            code = control.main(["review", "--dsn", "explicit", "--unit", UID,
                                 "--judge", "fixture", "--answers", '{"answers": {}}'])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output.getvalue())["ok"])
        self.assertEqual(run.call_args.args, ("explicit", "review", {"work_unit_id": UID}))
        self.assertEqual(run.call_args.kwargs["judge"]({}), {"answers": {}})

    def test_cli_rejects_conflicting_unit_without_dispatch(self):
        with patch.object(control, "run_step") as run, contextlib.redirect_stdout(io.StringIO()) as output:
            code = control.main(["status", "--dsn", "explicit", "--unit", UID,
                                 "--data", '{"work_unit_id": "different"}'])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(output.getvalue())["ok"])
        run.assert_not_called()


def exercise_one_case(dsn):
    """Real normal stage calls, fixed typed judgements/vectors, one owned test host."""
    host = "manual-control-test-" + str(uuid4())
    with store_pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("insert into knowledge.host(host_id,name,repo_locator) values (%s,%s,'local-test')", (host, host))
    answers = {"is_new": {"type": "noul", "noul": .96},
               "is_supported": {"type": "choice", "choice": "supported", "probabilities": {
                   "supported": .97, "contradicted": .01, "insufficient": .01, "none_or_uncertain": .01}},
               "durability": {"type": "choice", "choice": "durable_fact", "probabilities": {
                   "durable_fact": .97, "transient_progress": .01, "explanation_only": .01, "none_or_uncertain": .01}},
               "impact": {"type": "choice", "choice": "changes_decisions", "probabilities": {
                   "changes_decisions": .97, "reference_only": .01, "no_future_use": .01, "none_or_uncertain": .01}}}
    digest_questions = []
    def judge(packet):
        assert set(packet["questions"]) <= set(answers), "fixture must cover current seeded question keys"
        if "existing_records_excerpt" in packet["state"] and set(packet["questions"]) != set(answers):
            digest_questions.append(sorted(packet["questions"]))
        return {"answers": {k: answers[k] for k in packet["questions"]}}
    vector = [1.0] + [0.0] * 383  # fixed synthetic local-test space; not model output
    encode = lambda texts: [list(vector) for _ in texts]
    trace = []
    with patch.object(control.knowledge_cli.config, "load", return_value={}), \
         patch.object(embed, "encode_query", return_value=list(vector)), \
         patch.object(embed, "encode_queries", side_effect=encode), \
         patch.object(embed, "encode_passages", side_effect=encode), tempfile.TemporaryDirectory() as cwd:
        body = {"host_id": host, "partition_key": "manual", "cwd": cwd,
                "facts": [{"operation": "add", "kind": "fact", "subject": "alpha", "fact": "alpha",
                           "subject_type": "기능", "subject_description": "manual의 alpha는 수동 상태 제어를 검증하는 합성 테스트 기능이다.",
                           "reason": "synthetic manual-control probe", "evidence_source": "user_confirmed",
                           "evidence_refs": [{"type": "user_utterance", "locator": "test/manual-control", "quote": "alpha"}]}]}
        first = control.run_step(dsn, "record", body)
        assert first["ok"], first
        uid = first["after"]["work_unit_id"]
        assert first["before"] is None and first["after"]["all_entry_states"] == {"proposed": 1}
        trace.append(first)
        early = control.run_step(dsn, "route", {"work_unit_id": uid})
        assert not early["ok"] and early["error"]["code"] == "E_NOT_COMPLETED"
        reviewed = control.run_step(dsn, "review", {"work_unit_id": uid}, judge=judge)
        assert reviewed["ok"] and reviewed["after"]["all_entry_states"] == {"provisional": 1}, reviewed
        trace.append(reviewed)
        completed = control.run_step(dsn, "complete", {"work_unit_id": uid, "user_quote": "확정한다", "locator": "test/manual-control"})
        assert completed["ok"] and completed["after"]["status"] == "completed", completed
        assert completed["after"]["all_entry_states"] == {"eligible": 1}
        trace.append(completed)
        routed = control.run_step(dsn, "route", {"work_unit_id": uid})
        assert routed["ok"] and len(routed["after"]["routing"]) == 1, routed
        trace.append(routed)
        digested = control.run_step(dsn, "digest", {"work_unit_id": uid}, judge=judge)
        assert digested["ok"] and digested["after"]["all_entry_states"] == {"absorbed": 1}, digested
        assert len(digested["after"]["canonicals"]) == 1
        assert digested["after"]["canonicals"][0]["text"] == "alpha"
        # Digestion only filters duplicates: it re-asks is_new against the fresh canon excerpt and reuses the
        # worktime durability/impact/is_supported answers (digest_driver._judge_digestion).
        assert digest_questions == [["is_new"]], digest_questions
        trace.append(digested)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = control.main(["status", "--dsn", dsn, "--unit", uid])
        cli = json.loads(output.getvalue())
        assert code == 0 and cli["after"]["canonicals"][0]["text"] == "alpha"
    return {"host_id": host, "work_unit_id": uid,
            "trace": [{"stage": r["stage"], "before": (r["before"] or {}).get("all_entry_states"),
                       "after": r["after"]["all_entry_states"], "routing_count": len(r["after"]["routing"]),
                       "canonical_count": len(r["after"]["canonicals"])} for r in trace],
            "canonical": digested["after"]["canonicals"][0], "cli_status_verified": True,
            "fixed_judgements_and_vectors_not_model_quality_evidence": True}


if __name__ == "__main__":
    unittest.main()
