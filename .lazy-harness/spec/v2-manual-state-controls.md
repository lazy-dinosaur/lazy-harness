# SDD — V2 manual state controls

## Rule digest
- Status: active
- Layer: SDD
- Scope: layer-fact
- Confidence: high
- Aliases:
  - manual state controls
  - 단계별 수동 호출
  - 상태 제어 함수
- Applies when: a human or later actor explicitly drives one knowledge work unit step by step.
- Must: reuse existing admission/review/completion/router/digestion implementations; expose before/after state and operation result; require an explicit DSN and scope review to one unit; preserve existing evidence/completion/typed-judgement checks.
- Must not: force ledger enum values, start a daemon, choose the shared configured database implicitly, invent a new pipeline, or imply atomic rollback/model quality from a manual fixture test.

## User-confirmed purpose and scope

The user corrected runtime-integration-first work: make each state/step callable through functions or equivalent controls, start with one manually driven case, and later let an actor call the same controls. The bounded proposal was explicitly approved with “진행해 그러면 임마”. This slice adds only manual execution and observation, not persistent deployment or ingestion of the two remaining Medivance rules.

## Public API

`experiments/v2-knowledge-module-runner-01/manual_control.py` exports:
- `inspect_state(dsn, work_unit_id)` — existing snapshot plus this unit's entries, persisted routing assignments and accepted canonical id/text/revision.
- `run_step(dsn, stage, data, *, judge=None, utterance_judge=None, choose=None, confirm=None, same=None, embed_fn=None, record_producer=None, completion_producer=None, semantic_grounding=False)` — one explicit operation.
- `main(argv=None)` — the equivalent standalone CLI; it returns process status 0 for a successful operation envelope and 1 for a rejected/failed envelope.
- `STAGES`: `status`, `record`, `review`, `complete`, `route`, `digest`.

| Stage | Data | Existing implementation |
|---|---|---|
| status | work_unit_id | knowledge_cli.snapshot + bounded state queries |
| record | explicit host_id and normal public record payload; optional work_unit_id | knowledge_cli.record |
| review | work_unit_id; explicitly supplied judge | worktime_driver.run_worktime restricted to this unit's proposed entry ids |
| complete | work_unit_id, genuine user_quote and optional locator | knowledge_cli.complete |
| route | completed work_unit_id | domain_router.route_pending |
| digest | completed, explicitly routed work_unit_id; explicitly supplied judge | digest_driver.run_digestion for the persisted domains, workers=1 |

The operation envelope has `ok`, `stage`, `before`, `after`, `result`, `error`, `snapshot_error`. New admission may have `before=null`; after admission the returned unit id is the next call's id. Status is observational. `ok` concerns the invocation/envelope, not semantic acceptance: inspect the underlying result and actual after-state for held/partial/needs-review decisions. A refused completion, typed review rejection, or review preparation failure is not success. Exceptions retain their class but not raw credential-bearing text. After-state is attempted even after an operation failure; inability to observe it is explicitly unsuccessful. There is no cross-stage transaction or automatic retry/rollback promise.

There is no raw `set_state` API. Existing guards still decide legal transitions, completion sources, confirmation evidence and typed acceptance. The digest stage does not silently route first. A review invocation cannot consume another unit's proposed entries. No actor process or global timer is started.


## Trusted document composition — Task331

`record_producer` is a trusted record-only callable, never stage JSON. `source_case.SourceCase` pins exact source bytes/SHA/ranges and host/domain/existing subject UUID/current unit UUID. `document_producer` freezes one payload, requires the host to recheck current DB identity and actual normal document-review evidence, then calls the unchanged `place_write_absorb.record_unit` and public validators in their no-type context. Drift rejects before admission.

`completion_producer` is a trusted complete-only callable for the existing official-document completion path, not a fabricated user quote. Default public/CLI completion still requires genuine confirmation. `semantic_grounding=True` is a strict bool accepted only for review and supplied by trusted caller code after normal document checks. Model output/stage JSON cannot select these ports or declare its own evidence accepted.

`s003_page_case.load_page_selection` selects only the genuine retained page=1 child DATA, checks its independent HOST parent/full source and whole-unit hash, allocates the unit UUID in code and preserves the existing 검색초기화/자동완성 UUID. A hypothesis is not acceptance. Fresh writer, mandatory SDK selected-parent fidelity, typed kind/modality/Q1/Q2, record/review/normal completion/router/digester remain required.

The task-local caller bounds the case to SDK2/Jev48/logical192/vector POST4/inputs16 and900s, within unchanged cash/full-liability/seconds guards. `subscription_lease` is DATA, not permission: it carries all prior Luna calls (observed244), adds only the newly approved2 for this lease (aggregate246), preserves unresolved rows/time limits, and does not reopen the inherited legacy42 contract. Dispatch requires the actual SDK-observed user/delegation and closed source-owned caller. The exclusive marker blocks repeated default execution; same-window continuation requires zero usage, byte-identical journal, confirmed before-permit cleanup, identical owner/input/source and the ORIGINAL unexpired deadline. No clock renewal or paid/uncertain replay.

### Implementation map — document addition
- Source: `experiments/v2-knowledge-module-runner-01/source_case.py#SourceCase`, `#document_producer`; `experiments/v2-knowledge-module-runner-01/s003_page_case.py#PageSelection`, `#load_page_selection`, `#subscription_lease`.
- Protection: `experiments/v2-knowledge-module-runner-01/test_source_case.py`; `experiments/v2-knowledge-module-runner-01/test_s003_page_case.py`; changed `test_manual_control.py` callback guards.
- Caller: `.local/task330_one_case.py` is a task-local composition of existing Native SDK/Jev/ledger/document/manual functions, not a daemon or general grant issuer. It pins the actually observed SDK runtime rather than the installed CLI resolver's different version.
- Graph/cache: `kg_v2_manual_document_source_profile` in the canonical graph and derived implementation index.
- Acceptance: code/guard/preparation evidence exists; actual source SDK→canonical→search is NOT accepted yet. Tests/frozen hypotheses/pre-permit attempts do not establish real ingestion.
## Direct use

From `experiments/v2-knowledge-module-runner-01` with a deliberately selected prepared isolated database:

```python
from manual_control import run_step
recorded = run_step(dsn, "record", record_payload)  # payload includes explicit host_id
uid = recorded["after"]["work_unit_id"]
reviewed = run_step(dsn, "review", {"work_unit_id": uid}, judge=judge)
completed = run_step(dsn, "complete", {"work_unit_id": uid, "user_quote": confirmation})
routed = run_step(dsn, "route", {"work_unit_id": uid})
digested = run_step(dsn, "digest", {"work_unit_id": uid}, judge=judge)
```

Each call is independent; inspect its envelope before deliberately invoking the next one.

```sh
python3 manual_control.py status --dsn "$TEST_DSN" --unit "$UNIT_ID"
python3 manual_control.py record --dsn "$TEST_DSN" --data "$RECORD_JSON"
python3 manual_control.py review --dsn "$TEST_DSN" --unit "$UNIT_ID" --judge fixture --answers "$TYPED_RESPONSE_JSON"
python3 manual_control.py complete --dsn "$TEST_DSN" --unit "$UNIT_ID" --data '{"user_quote":"확정한다"}'
python3 manual_control.py route --dsn "$TEST_DSN" --unit "$UNIT_ID"
python3 manual_control.py digest --dsn "$TEST_DSN" --unit "$UNIT_ID" --judge fixture --answers "$TYPED_RESPONSE_JSON"
```

`--judge fixture` requires an explicit JSON object with an `answers` map and is only deterministic control-flow evidence, not a real model judgement. `--judge jev` explicitly selects the existing configured judge/identity adapters; it can call providers and is not invoked in this slice's tests. There is no implicit judge mode and no knowledge.json DB fallback. No schema, host, container or service is provisioned by this CLI. The explicit caller owns selecting an isolated database, prepared schema/host and valid evidence; this helper is not a new authorization boundary.

## Stage workspace — Task333 (remote stage operation + replay)

User-approved slice (A1 CLI + B1 stage/role): operate each stage from outside, inspect per-stage outputs, rerun from any checkpoint. `stage_workspace.py` is a thin layer over `manual_control.run_step`; it adds no pipeline, state setter or check.

- Workspace = one work unit: checkpoint lineage (pg dump + producing envelope per stage, movable `head`), recorded model calls keyed by sha256 of the exact request body (`json.dumps(body, ensure_ascii=False, allow_nan=False)`, same as the ledger `body_sha`), content-addressed vector cache, per-run dirs (`envelope.json`, `summary.json`, `calls.jsonl` hit/miss/live, `misses/`, `errors.jsonl` with tracebacks that `run_step` hides).
- Commands: `init --spec`, `show [stage|checkpoint] [--role|--call|--full]`, `log`, `restore <stage|checkpoint>`, `run <review|complete|route|digest|search> [--reuse|--live --max-jev N --max-embedding N] [--query]`, `compare A B` (UUIDs present on one side only are masked as fresh ids).
- `run` restores the head dump into an owned disposable DB, refuses if the restored unit state differs from the head envelope, runs one stage, dumps the result as a new checkpoint; a failed stage is kept as a non-head checkpoint for inspection.
- `--reuse` (default) answers only from recorded responses and blocks non-loopback Python sockets (`no_egress`); a miss fails loudly with the body saved and a structural diff against the nearest recorded body. Host transport rules must be mirrored for exact replay (G16: Jev bodies with >3 questions are partitioned, adapter `partition`).
- `--live` requires an adapter live transport and explicit per-lane budget; new calls are recorded for later zero-cost replay. G16 `live_transport` is intentionally not wired yet (returns None → `E_LIVE`); it needs the approval-bound native broker.
- Host adapter contract: `database(ws, dump, run_dir)` → `(dsn, dump_to)`, `bindings(ws, op, transport, dsn, run_dir)` → `run_step` ports, `search(...)`, `normalize(value)`, `EMBED_MODEL_ID`, `EMBED_BODY_MODEL`, optional `partition(body)`, `live_transport(...)`.
- Document evidence is not bypassed: review/complete revalidate the original HOST durable normal receipt; its 1h TTL expiry is enforced, so an expired receipt blocks review/complete replay (no reseal, no clock override).

## Implementation map
- Status: verified
- Primary file: `experiments/v2-knowledge-module-runner-01/manual_control.py` — `inspect_state`, `run_step`, `main`, `ControlError`, `STAGES`.
- Flow: explicit DSN + stage + one unit → inspect → existing stage operation → inspect → structured envelope. A later actor replaces the manual caller, not these underlying operations.
- Calls: `knowledge_cli.snapshot/record/complete`, `worktime_driver.run_worktime`, `domain_router.route_pending`, `digest_driver.run_digestion`; SQL reads only add observation.
- Stage workspace (Task333): `experiments/v2-knowledge-module-runner-01/stage_workspace.py` — `Workspace`, `Transport`, `no_egress`, `init`, `show`, `log`, `restore`, `run`, `compare`, `main`; host adapter `.local/stagectl_g16.py` — `database`, `bindings`, `search`, `partition`, `normalize`, `live_transport` (returns None); S003 spec `.local/stagectl/s003-spec.json`.
- Protection: `experiments/v2-knowledge-module-runner-01/test_manual_control.py#ManualControls`, `#exercise_one_case`.
- Cross-layer: `.lazy-harness/tests/v2-manual-state-controls.md`; existing `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` remains authoritative for stored state semantics.
- Graph: `kg_v2_manual_state_controls`; generated implementation index is derived only.

## Discovery capture / Rule placement
One primary API record; protection cases are in the TDD record, and the coordinator purpose record owns the user direction/correction. This is a narrow component interface, not a new operating policy, DB ownership rule, domain model or persistent deployment plan. Validation outcomes are recorded once in TDD, not duplicated here.
