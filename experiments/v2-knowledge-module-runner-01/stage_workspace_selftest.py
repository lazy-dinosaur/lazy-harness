"""Offline self-test for stage_workspace core (no DB, no docker, no provider).

Run: python3 experiments/v2-knowledge-module-runner-01/stage_workspace_selftest.py
(Not named test_* on purpose: this directory's conftest boots PG + embed services.)
"""
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_workspace as sw  # noqa: E402

UID = "381f747d-b020-5708-85bd-3b21dc1e9ad9"


def jev_body(questions, fact="F"):
    return {"model": "typesafe/jev-1.14", "state": {"candidate_fact": fact},
            "questions": {q: {"type": "noul", "criteria": {}} for q in questions}}


def jev_response(questions, value=0.9, cost=0.001):
    return {"accepted": True, "usage_cost": str(cost),
            "body": {"model": "m", "provider": "p", "usage": {"cost": cost},
                     "answers": {q: {"type": "noul", "noul": value} for q in questions}}}


def envelope(stage, status, states, canon_id=None):
    canon = [{"id": canon_id, "alias": "a-1", "domain": "d", "text": "T", "revision": 1, "active": True}] if canon_id else []
    after = {"work_unit_id": UID, "status": status, "all_entry_states": states, "routing": [], "canonicals": canon}
    return {"ok": True, "stage": stage, "before": None, "after": after, "result": {}, "error": None}


class StageWorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="stage-ws-selftest-"))
        repo = self.tmp / "repo"
        run = repo / "runs/one"
        (run / "responses").mkdir(parents=True)
        (run / "cache").mkdir()
        (run / "control.json").write_text("{}")
        steps = []
        rows = []
        for index, (stage, status, states) in enumerate(
                [("record", "active", {"proposed": 1}), ("review", "active", {"provisional": 1})]):
            steps.append(envelope(stage, status, states))
            (run / f"{stage}.dump").write_bytes(f"dump-{stage}".encode())
        self.body = jev_body(["is_new", "impact"])
        sha = sw.body_sha(self.body)
        (run / "request-jev-001.json").write_text(json.dumps({"role": "worktime-actor", "body": self.body}))
        (run / "responses" / "r1.json").write_text(json.dumps(jev_response(["is_new", "impact"])))
        rows.append({"id": "r1", "state": "reserved", "at": 0, "request": {"kind": "jev", "body_sha": sha, "role": "worktime-actor"}})
        rows.append({"id": "r1", "state": "done", "result": "responses/r1.json", "charge": 0.001,
                     "request": {"kind": "jev", "body_sha": sha, "role": "worktime-actor"}})
        (run / "trial-paid.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        (run / "steps.json").write_text(json.dumps(steps))
        (run / "artifact.json").write_text("{}")
        self.spec = {"name": "t", "repo_root": str(repo), "unit_id": UID, "adapter": "none.py",
                     "checkpoints": [{"stage": "record", "dump": "runs/one/record.dump", "steps": "runs/one/steps.json"},
                                     {"stage": "review", "dump": "runs/one/review.dump", "steps": "runs/one/steps.json"}],
                     "calls_from": ["runs/one"],
                     "artifacts": {"record": {"dir": "runs/one", "files": ["artifact.json"]}}}
        self.root = self.tmp / "ws"
        self.init = sw.init(self.root, self.spec)
        self.ws = sw.Workspace(self.root)

    def test_init_lineage_head_calls_artifacts(self):
        self.assertEqual(self.init["checkpoints"], ["c000-record", "c001-review"])
        self.assertEqual(self.ws.head()["id"], "c001-review")
        self.assertEqual(self.ws.checkpoint("record")["id"], "c000-record")
        self.assertEqual(self.init["calls"]["jev"], 1)
        self.assertEqual(self.ws.request_body(sw.body_sha(self.body)), self.body)
        self.assertEqual(sw.show(self.ws)["artifacts"], {"record": ["artifact.json"]})
        with self.assertRaises(sw.WorkspaceError):
            sw.init(self.root, self.spec)

    def test_restore_and_log(self):
        self.assertEqual(sw.restore(self.ws, "record")["head"], "c000-record")
        self.assertEqual([c["id"] for c in sw.log(self.ws) if c["head"]], ["c000-record"])
        with self.assertRaises(sw.WorkspaceError):
            sw.restore(self.ws, "digest")

    def test_replay_hit_and_miss_with_nearest_diff(self):
        run = self.root / "runs/000-review"
        run.mkdir(parents=True)
        t = sw.Transport(self.ws, run, "review")
        self.assertEqual(t.exchange("jev", self.body, "worktime-actor")["body"]["answers"]["is_new"]["noul"], 0.9)
        changed = jev_body(["is_new", "impact"], fact="G")
        with self.assertRaises(sw.ReplayMiss) as caught:
            t.exchange("jev", changed, "worktime-actor")
        self.assertEqual(caught.exception.nearest["diff"], [{"path": "$.state.candidate_fact", "a": "F", "b": "G"}])
        self.assertTrue((run / "misses" / (sw.body_sha(changed) + ".json")).exists())
        self.assertEqual(t.summary()["hits"], 1)
        self.assertEqual(t.summary()["misses"], 1)

    def test_http_routes_only_typed_jev(self):
        run = self.root / "runs/000-x"; run.mkdir(parents=True)
        t = sw.Transport(self.ws, run, "digest")
        reply = t.http(Request(sw.JEV_URL, data=json.dumps(self.body).encode(), method="POST"))
        self.assertIn("answers", json.loads(reply.read()))
        with self.assertRaises(sw.WorkspaceError):
            t.http(Request("https://example.invalid/x", data=b"{}", method="POST"))

    def test_partition_mirrors_host_split(self):
        whole = jev_body(["a", "b", "c", "d"])
        parts = [jev_body(["a", "b"]), jev_body(["c", "d"])]
        for part in parts:
            self.ws.store_call(sw.body_sha(part), kind="jev", role="r", body=part,
                               response=jev_response(list(part["questions"]), cost=0.25), stage="digest", origin="x")
        run = self.root / "runs/000-p"; run.mkdir(parents=True)
        t = sw.Transport(self.ws, run, "digest", partition=lambda body: parts if len(body["questions"]) > 3 else None)
        merged = t.exchange("jev", whole, "r")
        self.assertEqual(set(merged["body"]["answers"]), {"a", "b", "c", "d"})
        self.assertEqual(merged["body"]["usage"]["cost"], "0.50")

    def test_live_requires_transport_and_budget(self):
        run = self.root / "runs/000-l"; run.mkdir(parents=True)
        with self.assertRaises(sw.WorkspaceError):
            sw.Transport(self.ws, run, "digest", mode="live", live=None, budget={"jev": 1})
        class Live:
            calls = 0
            def exchange(self, kind, body, role):
                Live.calls += 1
                return jev_response(list(body["questions"]))
        t = sw.Transport(self.ws, run, "digest", mode="live", live=Live(), budget={"jev": 1})
        new = jev_body(["x"])
        t.exchange("jev", new, "r")
        self.assertIn(sw.body_sha(new), self.ws.calls())  # recorded for later zero-cost replay
        with self.assertRaises(sw.WorkspaceError) as caught:
            t.exchange("jev", jev_body(["y"]), "r")
        self.assertEqual(caught.exception.code, "E_BUDGET")
        self.assertEqual(Live.calls, 1)

    def test_no_egress_blocks_non_loopback(self):
        with sw.no_egress():
            with socket.socket() as sock:
                with self.assertRaises(sw.WorkspaceError):
                    sock.connect(("203.0.113.1", 443))
            with socket.socket() as sock:
                sock.settimeout(0.2)
                try:
                    sock.connect(("127.0.0.1", 9))
                except OSError:
                    pass  # refused is fine: loopback was allowed through
        self.assertIsNot(socket.socket.connect, None)

    def test_compare_masks_only_fresh_ids(self):
        a = envelope("digest", "completed", {"absorbed": 1}, "11111111-1111-1111-1111-111111111111")
        b = envelope("digest", "completed", {"absorbed": 1}, "22222222-2222-2222-2222-222222222222")
        dumps = self.tmp / "d.dump"; dumps.write_bytes(b"x")
        self.ws.add_checkpoint("digest", dumps, a, parent="c001-review", origin="x")
        self.ws.add_checkpoint("digest", dumps, b, parent="c001-review", origin="y")
        self.assertTrue(sw.compare(self.ws, "c002-digest", "c003-digest")["same"])
        self.assertFalse(sw.compare(self.ws, "c002-digest", "c003-digest", mask=False)["same"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
