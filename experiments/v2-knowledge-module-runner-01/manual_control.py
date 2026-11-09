"""Explicit, one-work-unit manual controls; later callers may use the same API."""
import argparse
import copy
import json

import knowledge_cli
import store_pg
import worktime_driver
import domain_router
import digest_driver

STAGES = ("status", "record", "review", "complete", "route", "digest")


class ControlError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def inspect_state(dsn, work_unit_id):
    """Read the unit, its entries, persisted routing, and accepted canonicals."""
    if not isinstance(dsn, str) or not dsn.strip():
        raise ControlError("E_DSN", "An explicit database connection is required")
    uid = knowledge_cli.unit_id(work_unit_id)
    state = knowledge_cli.snapshot(dsn, uid)
    with store_pg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("select entry_id::text,state::text from knowledge.ledger_entry where work_unit_id=%s order by created_at,entry_id", (uid,))
        state["entries"] = [{"entry_id": eid, "state": value} for eid, value in cur.fetchall()]
        cur.execute("""select p.entry_id::text,p.fact_index,p.host_id,p.domain
            from knowledge.digest_part p join knowledge.ledger_entry e using(entry_id)
            where e.work_unit_id=%s order by p.entry_id,p.fact_index""", (uid,))
        state["routing"] = [{"entry_id": eid, "fact_index": i, "host_id": host, "domain": domain}
                            for eid, i, host, domain in cur.fetchall()]
        cur.execute("""select distinct f.id::text,f.alias,f.domain,f.text,f.revision,f.active
            from knowledge.fragment f join knowledge.absorption a on a.fragment_ref=f.id
            join knowledge.ledger_entry e on e.entry_id=a.entry_id
            where e.work_unit_id=%s order by f.alias,f.id::text""", (uid,))
        state["canonicals"] = [{"id": fid, "alias": alias, "domain": domain, "text": text,
                                "revision": revision, "active": active}
                               for fid, alias, domain, text, revision, active in cur.fetchall()]
    return state


def run_step(dsn, stage, data, *, judge=None, utterance_judge=None,
             choose=None, confirm=None, same=None, embed_fn=None, record_producer=None,
             completion_producer=None, semantic_grounding=False):
    """Execute exactly one explicit stage and expose its before/after state.

    This is not a transaction around the underlying operations. In particular a
    failed step may have persisted receipts; after-state is still returned when
    readable. No scheduler, implicit DB configuration, raw state setter or loop.
    """
    before = after = result = error = None
    uid = None
    snapshot_error = None
    try:
        if not isinstance(dsn, str) or not dsn.strip():
            raise ControlError("E_DSN", "An explicit database connection is required")
        if stage not in STAGES:
            raise ControlError("E_STAGE", "Unknown manual stage")
        if not isinstance(data, dict):
            raise ControlError("E_INPUT", "Stage data must be an object")
        if record_producer is not None and (stage != "record" or not callable(record_producer)):
            raise ControlError("E_PRODUCER", "Producer is a record-only trusted callable, not stage JSON")
        if completion_producer is not None and (stage != "complete" or not callable(completion_producer)):
            raise ControlError("E_PRODUCER", "Completion producer is a complete-only trusted callable")
        if type(semantic_grounding) is not bool or (semantic_grounding and stage != "review"):
            raise ControlError("E_INPUT", "Semantic grounding is an explicit review-only bool")
        data = copy.deepcopy(data)
        if stage == "record" and not data.get("host_id"):
            raise ControlError("E_HOST", "Record requires an explicit host_id")
        if stage in ("review", "digest") and not callable(judge):
            raise ControlError("E_JUDGE", "This stage requires an explicitly supplied judge")
        if stage in ("status", "review", "route", "digest") and set(data) != {"work_unit_id"}:
            raise ControlError("E_INPUT", "This stage accepts only work_unit_id")
        if stage != "record" and not data.get("work_unit_id"):
            raise ControlError("E_UNIT", "This stage requires work_unit_id")
        if data.get("work_unit_id"):
            uid = knowledge_cli.unit_id(data["work_unit_id"])
            try:
                before = inspect_state(dsn, uid)
            except ValueError as exc:
                if stage != "record" or str(exc) != "unknown work_unit_id":
                    raise
        if stage == "status":
            return {"ok": True, "stage": stage, "before": before, "after": before,
                    "result": None, "error": None, "snapshot_error": None}
        if stage == "record":
            result = (record_producer(dsn, data) if record_producer is not None else
                      knowledge_cli.record(dsn, data, same=same, embed_fn=embed_fn))
            uid = result.get("work_unit_id") or uid
        elif stage == "review":
            ids = [e["entry_id"] for e in before["entries"] if e["state"] == "proposed"]
            result = (worktime_driver.run_worktime(dsn, len(ids), judge,
                      utterance_judge=utterance_judge, entry_ids=ids, semantic_grounding=semantic_grounding) if ids
                      else {"results": [], "failures": [], "status": "noop"})
        elif stage == "complete":
            result = (completion_producer(dsn, data) if completion_producer is not None else
                      knowledge_cli.complete(dsn, data))
        else:
            if before["status"] != "completed":
                raise ControlError("E_NOT_COMPLETED", "Complete the unit before routing or digestion")
            if stage == "route":
                parts = domain_router.route_pending(dsn, uid, choose, confirm, embed_fn)
                result = {"partitions": [{"host_id": host, "domain": domain} for host, domain in parts]}
            else:
                domains = sorted({part["domain"] for part in before["routing"]})
                if not domains:
                    raise ControlError("E_NOT_ROUTED", "Run the explicit route stage before digestion")
                result = {"partitions": {domain: digest_driver.run_digestion(
                    dsn, uid, judge, domain=domain, same=same, embed_fn=embed_fn, workers=1)
                    for domain in domains}}
    except ControlError as exc:
        error = {"code": exc.code, "message": str(exc)}
    except Exception as exc:
        # Driver/provider exception text may contain routing details or credentials.
        error = {"code": "E_STEP_FAILED", "type": type(exc).__name__,
                 "message": "Stage failed; inspect result and after-state"}
    if uid:
        try:
            after = inspect_state(dsn, uid)
        except Exception as exc:
            snapshot_error = {"code": "E_STATE_READ", "type": type(exc).__name__}
    rejected = isinstance(result, dict) and (result.get("ok") is False or
               bool(result.get("errors")) or bool(result.get("failures")) or
               (stage == "review" and any(row.get("state") == "rejected_input"
                                         for row in result.get("results", []))))
    return {"ok": error is None and snapshot_error is None and not rejected,
            "stage": stage, "before": before, "after": after, "result": result,
            "error": error, "snapshot_error": snapshot_error}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--dsn", required=True, help="explicit isolated database; no knowledge.json DB fallback")
    parser.add_argument("--unit", help="one work_unit_id")
    parser.add_argument("--data", default="{}", help="JSON record payload or completion evidence")
    parser.add_argument("--judge", choices=("fixture", "jev"), help="explicit judgement mode; no implicit judge selection")
    parser.add_argument("--answers", help="fixture JSON object containing typed answers; not model-quality evidence")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.data)
        if not isinstance(data, dict):
            raise ValueError("--data must be an object")
        if args.unit:
            if data.get("work_unit_id") not in (None, args.unit):
                raise ValueError("conflicting work_unit_id")
            data["work_unit_id"] = args.unit
        bindings = {}
        if args.judge == "fixture":
            response = json.loads(args.answers or "null")
            if not isinstance(response, dict) or not isinstance(response.get("answers"), dict):
                raise ValueError("fixture mode requires --answers with a typed answers object")
            bindings["judge"] = lambda packet: copy.deepcopy(response)
        elif args.judge == "jev":
            if args.answers:
                raise ValueError("--answers belongs only to fixture mode")
            import config
            import worker_tools
            cfg = config.require("jev_api_key", "jev_base_url", "jev_model")
            bindings = {"judge": digest_driver._jev_judge,
                        "choose": domain_router.make_choose(cfg),
                        "confirm": domain_router.make_confirm(cfg), "same": worker_tools.make_ask(cfg)}
        elif args.answers:
            raise ValueError("--answers requires explicit --judge fixture")
        output = run_step(args.dsn, args.stage, data, **bindings)
    except Exception as exc:
        output = {"ok": False, "stage": args.stage,
                  "error": {"code": "E_CLI_INPUT", "type": type(exc).__name__}}
    print(json.dumps(output, ensure_ascii=False, default=str))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
