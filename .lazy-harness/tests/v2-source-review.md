# TDD — V2 source-grounded contradiction review

Status: active
Layer: TDD

## Rule digest
- Status: active
- Layer: TDD
- Scope: host-project
- Applies when: this host's V2 knowledge-module source-review pathway is being implemented, tested, or reviewed.
- Applies when: contradiction scanning, pending canon review, frozen-import source binding, source-review receipt persistence, or bounded normal-poller execution scope changes.
- Must: bind restricted normal-poller work to an immutable invocation scope containing admitted roots, namespace, root/source fingerprints, and verified dependencies; fail closed before candidate processing when scope is missing or inconsistent. Preserve original locators; validate exact quote/context and content fingerprint under an explicitly authorized host root/binding; bind verdicts to host-scoped fragment IDs/revisions and source-reference digests; keep source/model receipts distinct from human answers; keep unavailable/stale evidence internal and retryable; preserve host isolation, lock/CAS, and append-only receipts; separate claim correction, metadata-only repair, and hint resolution; generate only bounded source-grounded proposals and independently type-verify replacements; re-review the current source-bound pair when either active revision changes. For lineage materialization, preserve original root selectors separately from resolved current rows, aggregate only canonical-identical BEFORE-states while retaining every history provenance row, and require a unique exact contiguous receipt chain with current terminal-reference proof.
- Must not: infer source roots/mappings, read siblings/URLs, convert quote validity into semantic support, auto-merge subjects, let a pair verdict rewrite a fact, let a source hint forge user approval or merge authority, silently treat frozen imports as live, or bypass the separate typed replacement verifier.

- Aliases:
  - V2 source review
  - source-grounded contradiction review
- Surface terms:
  - 원본 근거 검토
  - source-reference binding

## Regression cases
1. Explicit original-locator → snapshot binding works only when the manifest, packet, snapshot, and expected SHA-256 are valid and root-contained; original locator remains unchanged and origin is `frozen-import`.
2. Missing/corrupt/ambiguous citation, changed snapshot, invalid manifest, remote locator, and root escape fail closed.
3. Typed semantic judgment receives both identities/revisions/text/source contexts; uncertainty remains `evidence_needed`; source review emits no user quote/approval.
4. Receipt persistence is host-scoped, revision/source-reference-digest CAS protected, append-only, and idempotent; a concurrent fragment change returns stale.
5. Existing pending canon questions are not exposed until a fresh source review classifies them. Non-conflict source verdicts close only with source-origin evidence; a fresh genuine conflict remains a human question.
6. Same subject words do not merge entities; existing contradiction/default-exception/declared-alias behavior stays protected.
7. A supported correction uses exact source quotes and explicit target/operation/condition/time, checks source stability around judgment, CASes fragment text/revision/source references, appends old/new history and an idempotent source-correction receipt, and never writes a human answer.
8. Source-backed exception qualification may resolve a complementary/different-target/historical hint without changing fragments; alias qualification may establish distinct subjects, but a same-subject finding remains pending as `same_subject_merge_required` until the protected human merge workflow.
9. When an active fragment revision changes, the prior contradiction question is re-reviewed against the current pair. A current non-conflict can resolve the old question; a current genuine conflict cannot reuse the stale question/revision receipt.
10. Conjunctive claims are decomposed before opposition analysis. Genuine conflict requires bound opposing assertions on the same target, operation, condition, time, and authority; procedure-vs-current-status, broad summary-vs-conjuncts, and different output modes are not genuine conflicts.
11. MIG01 #2269 preserves both exact legacy references: the first is an exact contiguous truncated quote and succeeds; the second uses a sibling-heading-as-parent breadcrumb and fails closed, causing the original bundle to fail. Verified `source_checks` additionally authorize exact line-543 quotes; the original frozen refs remain unchanged for audit.
12. Metadata-only citation repair accepts verified replacement refs while claim text/identity/human status remain unchanged; rejects claim/subject/basis/approval edits, wrong host/root, forged actor, changed source, stale revision/old refs, partial or invalid replacement bundles; preserves old refs/proof in append-only history/receipt and is idempotent. M06 #2269 regression demonstrates the real sibling-heading failure and verified replacement quotes.
13. Per-host source authority is explicit, absolute, host-matched and manifest-root-contained; no binding means no normal source provider, and CLI overrides remain atomic.
14. Generated correction output rejects extra schema keys, unbound quotes, incomplete target/operation/condition/time, unsupported or unchanged claim text, changed source proof, and typed-judge uncertainty; generation/model failures remain retryable and cannot become genuine conflict or user approval.
15. Normal poller obtains configured authority for the exact default host; other host IDs fail closed. No SearchProvider original-source discovery is added. Normal-poller hint qualification is covered by focused actual-entry tests and the retained isolated pilot; pilot evidence is distinct from fixture proof and does not mean the 315 baseline is fully resolved.
16. Generated correction proposals re-read source proof and bind it to current fragment ID/revision/text. The protected writer rereads the exact source context under host/fragment CAS; a changed source returns stale without mutation, and a successful replay returns the original receipt.
17. Invalid citation anchors may recover only from the already-declared same document or exact frozen manifest identity. Citation-only repair requires every old quote to map uniquely; generated correction must independently pass typed Jev and atomically update replacement refs plus claim under CAS/history.
18. The JSON knowledge-review caller cannot mint correction-writer authority by supplying a supported verdict, valid quote, current revision, fabricated generation fields, or recomputed receipt hash. Only a proposal carrying the current process's fresh typed-verifier capability reaches the protected writer; public CLI correction performs a separate server-side verifier call.
19. Repeated exact locators for the same declared document are deduplicated before the bounded original-context budget is applied; the queue cursor advances through unresolved questions in stable order, wraps safely, and records per-question status/reason without turning failure into conflict.
20. Normal poller telemetry records question/fragment IDs, request stage, typed choice/status, and failure class only; it excludes source text/quotes and reports token usage unavailable when the existing adapter does not return it.
21. The public `knowledge_cli.review_cmd(action=source_correct)` sends exact current/proposed text, both complete source contexts, source fingerprint/reference digest, revision, and explicit target/operation/condition/time/quotes/reason through the real server-side typed-verifier callback before invoking the protected writer. Caller-supplied `status`, reviewer, semantic verdict, and receipt key cannot substitute for the fresh result; unsupported/uncertain or source-invalid outcomes produce no fragment/history/receipt write.
22. A successfully issued process-local correction capability binds its full payload. Post-verification mutation, including late caller provenance injection with a recomputed public correction key, is rejected before SQL; trusted public CLI provenance is included in verifier input before capability issuance. Generated and legacy verified paths retain their independent typed check and protected CAS.
23. Normal-poller source-hint callbacks reread both current fragments and both source contexts, map only typed `canon_exception` / `alias_conflict` choices to existing protected outcomes, preserve source/model/reader failures as internal pending evidence, close no genuine conflict, and keep same-subject alias findings pending for human merge. The normal tick uses a bounded persisted cursor/attempt map; repeat processing creates no duplicate receipt or additional fact changes.
24. Invalid declared line/quote/breadcrumb guards return stable sanitized codes; exact declared original context remains readable as `unverified-original-context`, without filename, parent, or sibling search. Exact unique quote rebinding remains separate from semantic approval.
25. Normal hint recovery first attempts exact unique quote rebinding through the protected metadata-only writer, reloads both current fragments after any revision change, then retries typed hint review. Claim-changing recovery uses only the existing bounded generator, independent typed verifier, and protected CAS; failure stays internal.
26. A prior `same_subject_merge_required` receipt never short-circuits current source review. Repeated fresh same-subject evidence remains human-required without duplicate receipts; when current source becomes unreadable, the queue remains pending and reports internal `evidence_needed`, not human-ready.
## Regression 29 — Source-required poller recheck gate (offline)

- `poller.tick(require_source_review=True)` requires a contradiction judge; missing judge fails before any DB connection.
- The actual tick passes its invocation-scoped requirement into `store_pg.recheck_contradictions` and still dispatches the existing `source_review_pending` path.
- In guarded mode, generic recheck excludes pending/open canon questions. Without the flag, the legacy query eligibility is unchanged; there is no global receipt requirement.
- The current-source review writer's revision/source-reference validation, append-only receipt, CAS, positive non-conflict closure, and genuine-conflict human boundary remain the existing protected contract.
- Standalone `test_source_review_gate_offline.py` installs socket/process/model/driver guards and tests actual tick dispatch, guarded-vs-legacy query selection, current compatible-receipt closure, genuine-conflict retention, stale revision rejection, and missing-judge preconnect failure with in-memory DB fakes. Four tests pass; all transport/process/driver/model counters remain zero. It does not access or reconcile historical pilot rows or exercise the live receipt writer/CAS.

## Layer completeness matrix
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No business vocabulary or domain rule is introduced. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` defines source-review, metadata-only citation repair, correction, source-hint, recheck, receipt, and human-authority boundaries; exact-quote/parent-chain semantics remain unchanged. |
| BDD | Yes | `.lazy-harness/behavior/v2-automatic-source-reabsorption.md` defines automatic recovery, generated correction, and normal-poller source-hint behavior; the baseline is fully accounted for but only partially resolved. |
| SSOT | Yes | V2 `knowledge.json` gains an optional exact-host `source_authorities` binding; it does not change shared/production configuration. |

## Implementation map
- Status: `needs-review` (guarded generic-recheck exclusion and actual `tick(require_source_review=True)` dispatch pass the standalone offline regression; source-qualified historical reconciliation and retained-pilot validation are not established)
- Primary files:
  - `experiments/v2-knowledge-module-runner-01/source_evidence.py` — root-bound sources, explicit frozen-import/hash validation, and declared-document-only context recovery with deterministic exact-quote coordinates.
  - `experiments/v2-knowledge-module-runner-01/test_source_evidence.py#test_mig01_2269_real_breadcrumb_and_citations_fail_then_verified_quotes_pass` — preserves the two original refs, reproduces their distinct failures against the minimal M06 heading hierarchy, and proves exact recovered quotations.
  - `experiments/v2-knowledge-module-runner-01/source_review.py` — typed pair review and source-quote-bound agent adjudication.
  - `experiments/v2-knowledge-module-runner-01/source_correction.py` — source-supported claim-changing correction proposal.
  - `experiments/v2-knowledge-module-runner-01/source_generation.py#generate_and_verify` — generated replacement, exact declared-document recovery, and independent typed verification.
  - `experiments/v2-knowledge-module-runner-01/config.py#source_authority`, `poller.py#configured_source_reviewer` — explicit source authority and normal-poller citation-rebind/correction orchestration.
  - `experiments/v2-knowledge-module-runner-01/execution_scope.py#ExecutionScope` — immutable cohort roots, exact question linkage, and current-question fingerprint revalidation.
  - `experiments/v2-knowledge-module-runner-01/poller.py#tick` / `main` — propagates invocation-only scope across normal poller phases and exposes `--execution-scope-ledger`; legacy calls without scope remain unrestricted.
  - `experiments/v2-knowledge-module-runner-01/store_pg.py#source_review_pending` / `source_review_historical_pending` / `source_hint_pending` / `recheck_contradictions` — scoped selectors and pre-effect root revalidation.
  - `experiments/v2-knowledge-module-runner-01/store_pg.py#backfill_embeddings` / `backfill_subject_embeddings` — exact admitted fragment/subject selectors.
  - `experiments/v2-knowledge-module-runner-01/poller.py#tick` — passes the invocation's source-review requirement into generic contradiction recheck before scheduling the existing source-review queue.
  - `experiments/v2-knowledge-module-runner-01/source_metadata_repair.py` / `store_pg.py#apply_source_metadata_repair` — protected source-proven citation-only repair; it never edits claim text.
  - `experiments/v2-knowledge-module-runner-01/store_pg.py` — append-only receipt, correction, hint, and current-revision CAS writers; gated reader.
  - `experiments/v2-knowledge-module-runner-01/knowledge_cli.py`, `pi-extension/knowledge.ts` — concrete CLI/Pi entry points (`review` / `knowledge_review` action `metadata_repair`); no standalone MCP server is present.
  - `experiments/v2-knowledge-module-runner-01/migrations/0015_source_review_receipt.sql`, `0016_source_correction.sql`, `0017_source_hint_resolution.sql`, `0018_source_metadata_repair.sql` — isolated additive receipt schemas.
- Key symbols:
  - `review_pair` / `review_pair_from_agent` (`source_review.py`) — pair evidence and same-scope adjudication.
  - `review_correction` / `propose_agent_correction` (`source_correction.py`) — stable source + explicit correction scope; `VerifiedCorrection` is the process-local writer capability.
  - `record_source_review_receipt`, `source_review_pending`, `apply_source_correction`, `apply_source_metadata_repair`, `resolve_source_hint`, `review_list` (`store_pg.py`) — guarded DB/read paths.
  - `review_cmd` (`knowledge_cli.py`) / `knowledge_review` (`pi-extension/knowledge.ts`) — public `source_correct` performs a fresh separate typed verifier call before the protected writer.
- Flow: caller root/bindings → exact source validation → pair/correction judgment or citation-only proof → host/revision/source CAS → append-only receipt/history → gated reader or parent-hint resolution. Metadata repair never changes claim text or represents quote validity as semantic approval.
- Tests / protection: existing `test_source_evidence.py` (including MIG01 #2269 original-vs-verified citation regression), `test_source_metadata_repair.py`, `test_source_review.py`, `test_source_review_store.py`, `test_source_correction.py`, `test_source_hint_resolution.py`, `test_contradiction_resolution.py`, `test_default_exception.py`, and `test_declared_alias.py`; new `test_source_authority.py`, `test_source_generation.py`, `test_poller_source_authority.py`, and standalone guard-first `test_source_review_gate_offline.py`. The offline regression exercises the actual source-required tick entry and the store recheck SQL's guarded-vs-legacy eligibility without a live DB/model/socket/process; it does not reconcile historical pilot rows. `test_source_hint_resolution.py` covers repeated current source review at the human-merge boundary and unreadable-source gating; `test_source_evidence.py#test_invalid_citation_keeps_typed_failure_and_declared_context_recovery` covers typed guard and unverified original-context recovery.
- Ownership boundaries: isolated host-scoped V2 pilot only; no shared/production DB or other-host migration. Same-subject merge and human approval remain protected workflows.
- Cross-layer links: SDD `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`; BDD `.lazy-harness/behavior/v2-automatic-source-reabsorption.md` has an independent normal-poller behavior delta; DDD no independent delta; SSOT source-root ownership has no new delta.
- Machine index: existing graph ids `kg_v2_source_correction_runtime_20261005`, `kg_v2_source_hint_runtime_20261005`, `kg_v2_source_review_recheck_20261005`, `kg_v2_source_correction_tdd_20261005`, `kg_v2_source_hint_normal_poller_20261007`, `kg_v2_source_hint_pair_typed_20261007`, `kg_v2_source_hint_store_cas_20261007`, `kg_v2_public_source_correction_cli_20261007`; add/update the graph and generated implementation index only after the changed normal hint path is fully validated.

## Evidence boundary

The recovery regression `test_invalid_citation_keeps_typed_failure_and_declared_context_recovery` passes: an invalid declared line citation returns `source_line_range_invalid`, while the exact declared original document can still be read as unverified context and a replacement quote maps to an exact coordinate. The changed-path focused run passed 29 tests across source evidence, source review, and normal-poller authority. The normal hint-recovery wiring has not yet been validated against the retained pilot. Historical pilot evidence remains 80 normal ticks (06–85), raw 315-case accounting, 57 queue-answered and 258 pending; q2411 has no source-review receipt and is not source-verified. Current read-only identity preflight reached only the specified retained container/database. Its current private config has no `medivance-mig01` source-authority binding, and the known local root candidates fail to resolve sampled declared locators. No pilot retries/writes were run: historical `SourceEvidenceError` attempts remain unclassified until the exact approved frozen-source root/manifest binding is recovered.
Focused tests prove fixture-level root/hash validation, typed-result separation, forged-writer rejection, isolated DB receipt CAS/idempotence, source-correction history and replay, current-revision recheck, hint qualification without fact mutation, metadata-only citation repair/history/replay, duplicate-document bounded recovery, and contradiction/hint cursor fairness. The final pilot readback is `.local/mig01/normal-poller-readback-09.json`; typed hint evidence and exact-replay evidence are in `.local/mig01/normal-poller-hint-evidence-audit.json` and `.local/mig01/normal-poller-idempotence-readback.json`. It accounts for all 315 baseline cases, with 57 answered and 258 pending; 17 audited typed hint receipts comprise 14 complementary and 3 distinct-subject outcomes, while q95 is separately same-subject/human-merge-required. The four newer pending IDs 5022, 5023, 5024, and 5026 are outside the baseline. All 15 frozen-source hashes remain unchanged. The approved 315-case pilot is not fully resolved; this does not complete the 372-row migration, authorize shared/production DB changes or other hosts, or permit subject merging.

## Layer completeness — 2026-10-05 pilot correction
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business rule was added. |
| SDD | Yes | Updated the V2 source-correction, metadata-only citation repair, hint-resolution, current-revision recheck, and receipt contracts. |
| BDD | Yes | The linked BDD owns automatic source reabsorption and generated correction behavior; contradiction correction is partially exercised through normal polling, but source hints and the full pilot remain incomplete. |
| SSOT | Yes | Optional per-host source-root/manifest bindings live only in the V2 private config namespace; no shared config/DB ownership changed. |

## Regression 27 — Runtime DB target cannot drift across callbacks (2026-10-08)

- When an explicit runtime DSN differs from synthetic configured config, source-review/generation/metadata/hint/queue/receipt callbacks must share the caller's immutable runtime context; they must not reload/fallback to `config.load()["db_url"]`.
- A public `knowledge_cli review --dsn ...` passes that same context through `review_cmd`; changing the original config mapping after factory creation cannot redirect callbacks.
- Missing context, endpoint mismatch, malformed/multihost target, `hostaddr`, service routing, ambient PGHOST/PGHOSTADDR/PGPORT/PGDATABASE/PGUSER/PGSERVICE/PGSERVICEFILE, or incomplete host/port/database/user endpoint fails before driver/model use. Compare parsed endpoint identity, not URL substrings or credential text; direct context construction must reject an endpoint inconsistent with its DSN. No DNS preflight.
- The standalone suite installs socket connect/connect_ex/create_connection/getaddrinfo, subprocess Popen, and PostgreSQL driver-connect guards before project imports; calls use spies/in-memory outcomes only. No SQL fixture/migration or model/API call is permitted.
- Incident evidence: `.local/mig01/normal-poller-source-retry-04.json` records q384 reaching supported proposal generation/typed verification, then `UndefinedTable`; code trace identifies the callback's protected writer path as the exception stage. Historical helper source was not found in local repository search, so classify this as the one-off diagnostic's explicit-pilot/global-config split, not a demonstrated defect in all normal ticks. The exact caller script/input remains unverified. Do not infer that earlier normal ticks reached the external endpoint.

## Layer completeness — runtime DB isolation repair
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No business vocabulary/rule delta. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` adds the immutable runtime callback-context and CLI target contract. |
| BDD | No | No user-visible workflow behavior change; automatic migration remains incomplete. |
| SSOT | Yes | `.lazy-harness/ssot/v2-runtime-db-binding.md` owns invocation/config target selection and prohibits callback fallback. |

Implementation map delta: `runtime_db.py#RuntimeDBContext` / `bind_runtime_db`; `poller.py#tick` / `configured_source_reviewer`; `knowledge_cli.py#main` / `review_cmd`; `test_runtime_db_isolation_offline.py` is the standalone guarded regression.

Validation boundary: standalone guarded offline suite only. Standard/full regression is deferred because `conftest.py` starts Docker/PostgreSQL and an embedding HTTP service, outside offline approval. No cached/full-green claim. Historical evidence and external database state are not changed or asserted.

### Regression 31 — Immutable invocation-scoped normal poller (offline)

- `ExecutionScope` is immutable and bound to namespace, parsed dataset endpoint fingerprint, approved root questions, exact question/fragment dependencies, source-manifest fingerprint, and root-baseline fingerprint; ordinary production calls without a scope retain legacy unrestricted behavior.
- The approved-cohort loader derives roots from the existing ledger and current namespace-linked rows; it does not grant sibling work-unit or entry processing. Missing/empty/duplicate cohort roots, wrong namespace/dataset, or stale root identity fail closed; a root with absent/ambiguous pair dependencies remains in baseline accounting but is excluded from every model/writer selector and counted as blocked.
- The actual public `poller.tick(..., execution_scope=...)` carries one scope through historical-review, recheck, source-review, and hint selectors; question identity/reason and exact fragment dependencies are revalidated after model review and before protected effects. Scoped rescan/global-neighbor scan is not run without complete admitted comparison dependencies; queued work remains queued.
- Fragment/subject embedding selectors are constrained to IDs derived from admitted roots. Scoped digestion/worktime is empty unless separately admitted root work-unit/entry IDs exist. Scope uses an invocation-specific retry-state path, preserving unrelated ordinary poller hints (including q120).
- Guard-first offline tests exercise immutable membership, actual normal tick selector propagation with in-memory fakes, scoped embedding selectors, no global scan/rescan, and missing-scope rejection before connection/model. Socket/process/driver/model counters remain zero; this is not retained-pilot execution.

### Layer completeness — execution-scope propagation
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business rule delta. |
| SDD | Yes | The normal-poller invocation/API/CLI execution-scope contract is a distinct contract; scope is not a persistent config field. |
| BDD | No | No user-visible behavior delta; cohort-limited internal pilot processing is recorded by TDD/planning evidence. |
| SSOT | No | Existing source-authority and runtime DB bindings remain unchanged; scope is invocation-only. |

Implementation map delta: `execution_scope.py#ExecutionScope` / `from_pilot_ledger` / `revalidate_current_question`; `poller.py#tick` / `main` / `configured_source_reviewer`; `store_pg.py#source_review_pending` / `source_review_historical_pending` / `source_hint_pending` / `recheck_contradictions` / `backfill_embeddings` / `backfill_subject_embeddings`; `test_execution_scope_offline.py`.

## Regression 28 — Ambient libpq defaults and forged context labels fail closed (offline)

- Bind rejects connection strings that omit host, port, database, or user rather than treating URL/libpq defaults as the selected endpoint. Keyword conninfo and URL service/hostaddr/multihost routes remain rejected.
- Bind and later tick/reviewer/model/writer boundaries reject ambient PGHOST, PGHOSTADDR, PGPORT, PGDATABASE, PGUSER, PGSERVICE, or PGSERVICEFILE routing. Late PGPORT/PGDATABASE mutation stops tick/reviewer before connector, model, or writer invocation.
- Direct `RuntimeDBContext` construction cannot pair a selected DSN with an independently forged endpoint tuple; endpoint is re-derived and compared. Frozen context continues passing the original explicit DSN, including credentials, to a fake connector; an explicit production-shaped endpoint remains usable and is checked from the connector's actual argument.
- Extend the standalone guard-first suite with incomplete-endpoint/default negatives, keyword-environment cases, late environment mutation, constructor inconsistency, actual fake connector argument, and reviewer pre-callback behavior. Preserve the seven preexisting tests. All network/process/DB/model counters must remain zero; no external DB state is implied.
- In `poller.py#configured_source_reviewer.recover_metadata_claim`, recheck the frozen runtime target after a supported generated/verified metadata proposal and before the follow-up store read/metadata writer. The standalone test must exercise this callback through fake generator/verifier and writer spies: post-model PGHOSTADDR mutation fails with zero metadata-writer calls; no-mutation recovery writes only through a fake writer with the selected context DSN. Keep the existing correction-branch guard and the unsupported arbitrary-process-mutator limitation unchanged.

### Regression 30 — Historical answer source-proof eligibility and preservation (offline)

- In source-required mode, generic contradiction rechecks require an append-only receipt for the active current fragment pair and exact current revisions; legacy mode keeps its original selector.
- Answered/resolved historical rows with missing or stale pair proof are cursor-eligible for a fresh source review through `source_review_historical_pending`; a non-conflict receipt adds proof without rewriting the historical answer/status/history.
- A fresh source-grounded genuine conflict creates an ordinary pending question at the current fragment revisions via the protected host lock/CAS path; it does not edit the old answer or fabricate a user receipt. Missing/stale/reader/model failures remain nonterminal evidence-needed outcomes.
- Guard-first offline tests cover historical eligibility, preserved answered rows, conflict follow-up creation, and current-receipt gating. Six tests passed; socket/process/driver/model calls remain zero. This is not live DB validation.

### Layer completeness — historical source-required reconciliation
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No new domain vocabulary or business rule. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` adds current-revision proof eligibility and historical answer-preserving reconciliation contract. |
| BDD | Yes | `.lazy-harness/behavior/v2-automatic-source-reabsorption.md` now specifies source revalidation of historical answered rows and a fresh pending question only for proven current conflict. |
| SSOT | No | No configuration, schema, or ownership change. |

Implementation map delta: `poller.py#tick` invokes bounded `store_pg.source_review_historical_pending` before generic recheck and preserves a persisted cursor; `store_pg.py#source_review_historical_pending` validates current fragments, writes through `record_source_review_receipt`, and creates only ordinary pending follow-ups for fresh genuine conflicts. `recheck_contradictions` requires current-pair/current-revision source proof only when its invocation flag is set; legacy selector remains unchanged. `test_source_review_gate_offline.py` guards those boundaries.

## Layer completeness — runtime endpoint-default repair
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No business vocabulary or domain rule delta. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` now requires fully explicit parsed endpoints and late environment checks at callback boundaries. |
| BDD | No | No user-visible flow delta; the pilot remains incomplete. |
| SSOT | Yes | `.lazy-harness/ssot/v2-runtime-db-binding.md` now prohibits ambient/default route selection and caller-forged endpoint labels. |

Implementation map delta: `runtime_db.py#_endpoint` / `RuntimeDBContext.__post_init__` / `assert_environment`; `poller.py#tick` / `configured_source_reviewer`; `test_runtime_db_isolation_offline.py#RuntimeDBIsolationOffline`. Full/standard suite remains deferred.

## Regression 32 — Retained MIG01 cohort-scoped normal tick and callback dependencies

- The approved ledger contains 315 roots; the invocation admits 313 with exact question/fragment dependencies and fails closed on 2 roots with unproven dependencies. q702 is admitted with exact dependencies. The two blocked roots remain in baseline accounting and no phase may process them.
- SQL selectors bind the second `ANY` array parameter to the column's exact `uuid[]`/`bigint[]` type. Guarded execution tests check scoped selectors, and live read-only identity checks are against only the retained loopback MIG01 target.
- A callback operating on one fragment (correction or citation repair) proves that fragment is a member of the captured question pair, then revalidates the entire captured pair and current question linkage before its protected effect. A singleton is not itself treated as a complete pair.
- Bounded normal tick artifacts: `.local/mig01/normal-poller-scope-preflight-02.json`, `.local/mig01/normal-poller-resume-scoped-01.json`, `.local/mig01/normal-poller-resume-scoped-02.json`, and final targeted readback `.local/mig01/normal-poller-scope-readback-05.json`. Three actual bounded invocations followed preflight: the first exited with `UndefinedFunction` and no phase artifact; after explicit SQL array casts, the second tick's source callbacks returned `ValueError`, then the singleton callback contract was corrected. The third tick returned 0 units/entries, 0 rechecks, 1 embedding unit, 1 historical source review, 1 source review, and 4 source-hint attempts; no global scan/rescan was scheduled by the scoped invocation.
- Third-tick outcomes stayed conservative: q389 and q317 received protected source corrections; q316 had two protected citation-only repairs; q317 had one citation-only repair; q394 remained pending on an unmatched/ambiguous section breadcrumb; q548/q549 remained pending on semantic uncertainty; q316's hint did not resolve in that tick: the reviewer returned a receipt for post-repair revisions, but the store compared it with pre-callback revisions. `source_hint_pending` now reloads the host-scoped current pair before receipt matching and still delegates final CAS to the protected writer; an integration regression covers revision rebinding during review. Pending/answered cohort counts remained unchanged. Readback found current-revision correction receipts for q389's pair and q317's correction, and current-revision citation-repair receipts for q316/q317. These receipt types are distinct: absence of a current source-review receipt alone does not establish absence of correction or metadata-repair proof. q403 also has a correction receipt matching current revision; q495/q2411 have matching current metadata-repair receipts. q120 was not queried or selected.
- Cohort counts after readback: 315 total roots, 313 admitted, 2 blocked; 114 exception pending, 14 exception answered; 90 contradiction pending, 36 resolved and 6 superseded; 52 alias pending and 3 answered. The two blocked exception roots account for the difference between admitted-only and 315-root counts. This is partial execution, not full 315-case resolution.
- Focused offline suites after the final code fix: scope 5/5, source-review gate 6/6; py_compile passed. Final `lazy check` after record/graph updates passed (47/47). The integration regression for reviewer-side revision rebinding was added to `test_source_hint_resolution.py` but not run because it invokes the Docker/HTTP fixture stack, outside the offline boundary. Full standard regression remains deferred; no external DB was accessed. q120's pre-existing state and tick03 were preserved; scope retry state is invocation-specific.

### Layer completeness — scoped retained-pilot resumption
| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No new business vocabulary/rule. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` adds exact array parameter typing and full-pair revalidation for a single-fragment callback. |
| BDD | No | No independent user-visible flow delta; partial internal pilot execution is captured here. |
| SSOT | No | No target/config/ownership change. |

Implementation map delta: `execution_scope.py#ExecutionScope.from_pilot_ledger` / `revalidate_current_question`; `poller.py#configured_source_reviewer` singleton membership and full-pair revalidation; `poller.py#tick` scoped embeddings and retry-state isolation; `store_pg.py#_current_source_hint_pair` / `source_hint_pending` reload current revisions before receipt matching and retain protected CAS; typed UUID/BIGINT `ANY` predicates and scoped selectors; `test_execution_scope_offline.py` / `test_source_review_gate_offline.py` / `test_source_hint_resolution.py#test_normal_hint_accepts_receipt_for_pair_rebound_during_review`. Standard validation remains deferred.

## Regression 33 — Citation-only hint-pair rebind and post-tick lineage stop

- Guard-first offline `test_source_hint_rebind_offline.py` runs the normal `store_pg.source_hint_pending` path with driver/socket/process/model guards installed before project imports. A reviewer that citation-only revises the pair and returns a fresh typed receipt for the reloaded current revisions is admitted to the protected-writer spy; a semantic claim mutation paired with the old receipt remains `evidence_needed` with no writer; scope revalidation failure after callback prevents the writer. Three tests pass; all protected counters remain zero.
- A fresh retained-local pre-readback `.local/mig01/normal-poller-scope-readback-07.json` captured 315 roots, 313 admitted, 2 blocked, and q316 pending with no hint receipt. The approved normal entry then ran once as `.local/mig01/normal-poller-resume-scoped-03.json`: 0 units/entries, 1 embedding, 0 rechecks; historical review 1, source review 1, source hint 4. q316 was not selected; hint attempts were q570/q605/q632/q638. The existing 12-generation/8-typed-verification counts belong to the previous tick, not this invocation; current adapter token usage is unknown.
- The next normal invocation was stopped before poller processing because its immutable-scope preflight no longer matched. Fresh read-only readbacks `.local/mig01/normal-poller-scope-readback-10.json` and `-11.json` still account for all 315 roots but now admit 312 and block 3: q591 lacks its second (right) exact alias/text fragment dependency; q632 and q3414 lack their first (left) exact alias/text dependency. Each queue reason has alias/text/with/with_text keys and only one current exact side match; reason fingerprints are in readback-11. q632's prior tick reports `source_correction_applied`; this is a scope-lineage adapter/system block after a protected source correction, not a new user decision or evidence of a human conflict. Do not widen the allowlist or continue live ticks until lineage remains provable without mutable-text guessing.
- Final readback-11 status counts: 315 raw = 90 contradiction pending + 36 resolved + 6 superseded; 114 exception pending + 14 answered; 52 alias pending + 3 answered. q316 remains pending, exact pair admitted, 2 current metadata-repair receipts, no source-hint receipt. q317 has one current-revision correction receipt (not a current revision+refs match) and one metadata-only receipt; q389 has two correction receipts matching current revision but zero matching current refs; q403 has one correction receipt matching current revision+refs; q495 and q2411 each have one metadata-only receipt (q495 superseded, q2411 answered). These are proof-type/count facts, not automatic question-resolution or full-citation claims. q394's earlier unmatched/ambiguous breadcrumb and q548/q549's semantic uncertainty remain prior specific telemetry classifications; this turn did not re-read their V1 source spans, so source-level conflict classification is unverified.
- No q120 query/read/alter, out-of-scope phase, external DB probe, or global scan occurred. Scope retry state was invocation-specific. The failed next preflight produced no tick artifact/effects. External DB state is UNKNOWN.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain term/rule change. |
| SDD | No | No public API/contract change this batch. The mutable-text lineage limitation is captured as a tested execution blocker, not silently broadened. |
| BDD | No | No visible behavior delta. |
| SSOT | No | No config/ownership change. |

Implementation map delta: `store_pg.py#source_hint_pending` / `_current_source_hint_pair`; new guard-first `test_source_hint_rebind_offline.py#HintRebindOffline`; retained normal entry `poller.py#tick`; lineage readback uses `execution_scope.py#ExecutionScope.from_pilot_ledger`. Status: partial/system-blocked; no pilot completion claim.

## Regression 34 — CAS-lineage materialization and restricted pair resolution (offline)

- `lineage_scope.py#materialize_snapshot` derives a separate immutable snapshot from the original 315-root ledger. Its read-only provider contract requires unique history match, exact selector/before-claim fingerprint, same FID through CAS receipt, before/after revisions and claim/reference fingerprints, current refs, typed verification, and explicit source authority. It rejects summary-only proof, ambiguous history, broken chains, and snapshots overwritten at the same path. The original ledger is read-only.
- `ExecutionScope#pair_for_question` exposes only captured pair membership. Restricted `store_pg.source_hint_pending` resolves current rows by those IDs, bypassing mutable selector alias/text; current active rows, typed receipt freshness, complete-pair revalidation, and protected writer remain required. Historical/source contradiction selectors continue to verify the root's exact pair before review. Unrestricted no-scope selector behavior remains unchanged.
- `test_lineage_scope_offline.py` and `test_source_hint_rebind_offline.py` install network/process/driver/model guards and cover valid CAS materialization, forged/ambiguous/wrong-chain/wrong-authority rejects, immutable snapshots, corrected selector-independent hint review, stale semantic receipt rejection, and scope rejection. This fixture proof does not imply semantic freshness from membership or authorize live DB/model/poller work.
- Actual SQL trace `.local/mig01/cas-lineage-readonly-trace.json` is a summary projection, not a row-level provider result. It lacks the current root-question fingerprint, before/after claim/ref fingerprints, unique-history row identity payload, receipt old-claim fingerprint, and typed-verification/source-authority row fields; therefore it cannot itself materialize an admitted snapshot. This remains fail-closed for integration.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule delta. |
| SDD | Yes | Restricted scope now has a root-to-current FID pair resolver and immutable snapshot/provider contract; public scope admission still needs a complete row-level projection. |
| BDD | No | No user-visible behavior delta; integration remains blocked pending exact projection. |
| SSOT | No | No config, schema, or ownership delta. |

Implementation map delta: `lineage_scope.py#materialize_snapshot`; `execution_scope.py#ExecutionScope.from_materialized_snapshot` / `pair_for_question`; `store_pg.py#source_hint_pending`; tests `test_lineage_scope_offline.py#LineageScopeOffline` / `test_source_hint_rebind_offline.py#HintRebindOffline`. Trace fingerprinted separately in `.local/mig01/lineage-materialization-attempt.json`. No implementation-index generator exists in `.lazy-harness/scripts` or CLI; cache not hand-edited.

## Regression 35 — Actual row projection must not promote stale receipt refs

- The approved loopback read-only transaction confirmed current identity and inspected only the authorized 315-root baseline context and the three lineage roots' linked rows. Actual fields came from `confirmation_queue.reason`, `fragment_history.snapshot`, current `fragment`, and `source_correction_receipt` (`old_revision`, `new_revision`, `old_text`, `source_refs_digest`, `origin`, `evidence.semantic_judgement`, and `evidence.source_contexts`); no SQL write occurred.
- For q591, q632, and q3414, the raw DB rows establish 3 same-FID CAS chains, typed `supported` judgements, and frozen-import context with the expected manifest fingerprint. q632 and q3414 current refs match the receipt refs digest; q591 current refs do not (`receipt source_refs_digest` differs from current `fragment.source.evidence_refs` fingerprint). The receipt's old-claim/CAS linkage does not prove current source refs. No semantic-current proof is inferred from that receipt.
- `.local/mig01/lineage-row-projection.json` stores only sanitized IDs, row keys, fingerprints, typed-choice facts and current-ref match outcomes; `.local/mig01/lineage-materialization-result.json` records fail-closed outcome. Original ledger and prior attempt/trace are unchanged. No materialized snapshot, scoped tick, or normal DB write was performed; the three-root read is not a 315-root materialization.
- `lineage_scope.materialize_snapshot` now requires actual typed-choice/probability and structured frozen-import authority evidence rather than boolean summary flags; source refs must match the current refs fingerprint. Guarded regression rejects stale refs, weak/invalid typed judgement and malformed authority. Focused lineage test 2/2 and py_compile pass. Full provider-to-materializer-to-normal-pair integration and normal tick remain unverified and blocked; no claim of pilot progress/completion.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | Yes | `lineage_scope.py#materialize_snapshot` now validates structured typed-verification/source-authority facts and current refs rather than summary booleans. |
| BDD | No | No user-visible flow change; normal pilot did not run. |
| SSOT | No | No configuration, schema, or ownership change. |

Implementation map delta: `lineage_scope.py#materialize_snapshot`; `test_lineage_scope_offline.py#LineageScopeOffline`; actual read-only projection artifacts `.local/mig01/lineage-row-projection.json` and `.local/mig01/lineage-materialization-result.json`. Scope remains blocked by q591's actual current-reference mismatch and by absence of a complete 315-root provider projection/materialization.

## Regression 36 — SQL row provider preserves complete root coverage (2026-10-08)

- `lineage_row_provider.py#PostgresLineageRowProvider.load` binds only the 315 question IDs from the byte-hash-checked unchanged approved ledger, verifies exact database role/namespace, and reads queue reason, exact selector/current rows, unique matching history snapshots, and same-FID source-correction receipts in one `SET TRANSACTION READ ONLY` transaction followed by rollback. It does not enumerate namespace fragment bodies, invoke poller/model/writers, or query q120.
- Projection retains all 315 roots and both selectors, classifies unchanged exact current dependencies separately from CAS descendants, and carries missing/ambiguous selector/history/receipt rows as explicit blocked reasons. It never borrows receipt refs or fabricates CAS fields. Stored refs use the existing `source_correction._refs_digest` JSON semantics; current root-reason fingerprint matches `ExecutionScope.from_pilot_ledger`.
- Fake-DB integration test: `test_lineage_row_provider_offline.py` installs socket/process guards before imports, confirms one connection/read-only rollback, maps direct dependencies plus a same-FID typed CAS descendant and explicit blocked roots, then calls the actual materializer. It fails closed at required row-level fields for an explicit blocked root; on otherwise complete direct rows the next exact constraint is `history_match_count == 1` plus same-FID CAS/revision/receipt and typed-source-authority for every side. Direct unchanged dependencies correctly have no fictional CAS receipt. This is a concrete API mismatch, not missing DB rows. The materializer cannot encode explicit blocked/direct-only roots while producing one partial immutable snapshot; do not weaken it or hide blockers.
- Actual retained-loopback run artifact `.local/mig01/cohort-row-provider-result.json` contains all 315 roots / 520 selector sides, 745 scoped statements, root fingerprints, current source/claim refs, typed-source receipt fields, table/column provenance, input and source/test/canonical hashes; no claim text, credential, DSN, or snapshot bytes. It reports 476 direct unchanged sides, 33 exact same-FID CAS chains (14 current-ref matched, 19 stale-ref), and 83 blocked roots. Current statuses are 256 pending / 59 answered; no status was changed.
- Blocked roots, with exact recorded reasons: unsupported alias/subject selector shape (55): 95, 316, 317, 548, 549, 642, 643, 671, 982, 983, 984, 985, 1022, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1329, 1369, 1682, 2612, 2968, 2969, 3148, 3230, 3231, 3294, 3295, 3296, 3319, 3320, 3321, 3322, 3323, 3324, 3325, 3326, 3327, 3328, 3844, 3889, 3890, 3891, 3981, 3982, 4241, 4496, 4497, 4498, 4578, 4579, 4844; ambiguous history/CAS join (11): 133, 134, 148, 403, 833, 3376, 3399, 3618, 4487, 4488, 4490; current refs differ from receipt proof (18): 389, 556, 591, 702, 790, 799, 3332, 3366, 3367, 3370, 3376, 3744, 3895, 3918, 3932, 4374, 4630, 4633. q3376 has both ambiguity and refs mismatch, hence 84 reason incidences / 83 blocked roots.
- q591 exact right FID `f43fbe9b-00ef-4a04-a1cb-621d35d10aee`: unique old-claim history revision 1 -> current revision 2; receipt `240f8832-6a17-4fc6-886c-9b4c853e51d9`; stored before/receipt refs FP `911d866c…` versus actual current refs FP `6f3043d3…` (mismatch); typed `supported` 0.94, frozen-import manifest `55c52c6f…`, source FP `e530b390…`. It remains explicitly blocked; no receipt refs copied into current DB/FP. q632 FID `7a65694a-0359-4630-aed7-f0814747fe5c`: revision 2→3, receipt `a5972036-40c1-4dbc-9967-9c4be4fd49c2`, refs match `86eec8e6…`, typed supported 0.96. q3414 FID `b90aaa4c-0fcc-48b5-92c6-79e4aacf16b4`: revision 1→2, receipt `1c61fe87-1c94-48fb-9884-4f760bd874ed`, refs match `c8d7dd6f…`, typed supported 0.96. Both are independent FIDs and current refs are not semantic-freshness verdicts.
- Materializer rejects at the first explicit blocked projection with `lineage provider projection missing required row-level fields`; exact current contract additionally requires `history_match_count == 1`, same history/receipt/current FID, matching before/after CAS revisions and old-claim FP, typed support and frozen-import source authority for every side. It cannot represent explicit blocked roots or direct unchanged dependencies (no CAS) in a partial snapshot. No weakening was made. Snapshot false; no normal poller/model/SQL writes; original ledger and root 315 denominator unchanged.
- New focused validation: `python -m unittest test_lineage_row_provider_offline -v` passed 1/1; `python -m py_compile lineage_row_provider.py test_lineage_row_provider_offline.py` and `git diff --check` passed; `.lazy-harness/bin/lazy check` passed (52/52). Existing prior 6/2 suites were not rerun. Standard/full validation remains deferred.
- Validation forensic boundary: the previously reported standard command ended at the 240s tool timeout; no standard/full command was rerun here. Root `.lazy-harness/logs/validations.jsonl` has no matching run27 / `27d777` record. `.local/mig01/audit12/final-standard-validation.txt` is a regular 312-byte artifact (SHA-256 `baa1b811…`), but read-only reads did not complete within 120s; therefore whether static-only hung or full test/fixture steps began is UNVERIFIED. `.local/mig01/final-validation-20261005.log` records a different successful 131s standard run and is not evidence for run27. Fixture effects and non-target/external effects are UNKNOWN; no zero-effects claim is made. No process kill, Docker action, cleanup, or retry was attempted.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No vocabulary or business-rule delta. |
| SDD | Yes | Concrete read-only SQL provider row mapping and the inability of `materialize_snapshot` to represent direct/blocked roots are API-contract facts. |
| BDD | No | No user-visible behavior delta; no snapshot/poller execution is authorized here. |
| SSOT | No | No DB/config/ownership change. |

Implementation map delta: `lineage_row_provider.py#PostgresLineageRowProvider.load` / `resolve_root` / `_correction_receipt`; `test_lineage_row_provider_offline.py#FakeDBIntegration`; actual artifact `.local/mig01/cohort-row-provider-result.json` when available. Provider completion does not imply materializer acceptance, q591 freshness, snapshot creation, or live resumption.

## Regression 37 — Provider DTO and existing materializer acceptance (offline)

- The public call chain is `PostgresLineageRowProvider.load(proof)` → `PostgresLineageRowProvider.materialize(ledger, proof, output)` → existing `lineage_scope.materialize_snapshot` → unchanged `ExecutionScope.from_materialized_snapshot`; it remains read-only provider input and local snapshot output only.
- Provider maps actual queue row identity/reason to `current_question`; fragment/history rows to `history` and `current_claim`; actual current `source.evidence_refs` to `current_refs`; and the matching source-correction row's CAS, old-claim FP, typed judgement and frozen-import authority to `cas_receipt`, `typed_verification`, and `source_authority`. Fingerprints use the provider's established canonical SHA-256/JSON helpers. Direct unchanged sides have zero history and explicit null receipt/typed/source-authority; no fictional CAS evidence is created.
- Materializer validates direct identity/revision/claim/ref invariants separately from CAS-descendant history/receipt/typed-authority invariants. Blocked roots remain explicit failures with their source reason; missing DTO keys report exact `sides[].<key>` paths. It does not downgrade absent proof or bypass q591's current refs mismatch (`911d…` receipt vs `6f30…` current).
- New fake end-to-end test covers original public provider→adapter→materializer with a direct root and valid structured CAS, plus stale refs, ambiguous history, wrong question root and missing-field rejection. Guarded test has zero actual socket/process effects and uses only injected fake connection; no model/driver path is called. It does not materialize retained actual scope or claim live admission.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` now specifies the explicit provider DTO and direct-vs-CAS proof variants accepted by the existing materializer. |
| BDD | No | No user-visible behavior change; no actual snapshot or poller run. |
| SSOT | No | No config, ownership, or database change. |

Implementation map delta: `lineage_row_provider.py#PostgresLineageRowProvider.materialize` → `lineage_scope.py#materialize_snapshot` → `execution_scope.py#ExecutionScope.from_materialized_snapshot`; guarded by `test_lineage_row_provider_offline.py#FakeDBIntegration.test_original_public_provider_to_adapter_to_materializer_accepts_direct_and_cas`. Actual retained artifact remains 315 accounted / 83 blocked; q591 remains semantic-proof blocked; no actual snapshot was written.

## Regression 38 — Current retained provider/materializer boundary (2026-10-08)

- Current public `load(proof)` ran once against the exact retained loopback target, with the byte-verified immutable 315-root ledger, prior read-only proof, and 15-frozen-input manifest binding. It used one connection, one read-only transaction/rollback, exact root selectors only: 315 queue roots, 520 selector sides, 745 statements. No SQL writes, poller/model/writer, q120, or source-model generation.
- Actual load exposed a DTO defect on selector-mapping-blocked roots: their projection omitted `current_question`, so `materialize_snapshot` failed early at `provider projection lacks exact current-question identity/fingerprint`. Provider now binds the same current root identity/fingerprint on this blocked path. A focused fake regression verifies identity survives and the existing materializer reports the actual explicit blocked reason. No DTO or materializer contract was broadened.
- After that mechanical fix, a fresh current provider run again projected 315/315 roots and invoked the public provider `materialize` method. It failed closed with the exact predicate `root 95 is explicitly blocked: ['selector_mapping:question lacks an exact fragment identity or alias-and-claim selector', ...]`. The all-315 materializer cannot emit a snapshot while retaining these blocked roots; no scope loader or restricted pair behavior probe ran. Snapshot absent; `ExecutionScope.from_materialized_snapshot` and public pair/resolver probes are not claimed.
- Current accounting: 232 lineage-projected roots, 83 blocked roots, 476 direct-unchanged sides (zero history/CAS required), 33 CAS descendants (14 current-ref matches, 19 stale), 89 history rows, 65 receipt rows. The 83 roots group as 55 alias-conflict selector-shape blocks, 11 ambiguous history rows, and 18 current-refs-vs-receipt-proof blocks; q3376 overlaps ambiguity and stale refs. Full explicit root IDs and reasons are in `.local/mig01/current-provider-materialization-result-02.json`.
- The 55 actual blocked case kinds are `alias_conflict`; the provider's exact existing selector predicate finds neither exact fragment identity nor alias-and-claim pair. This does not establish that a current fragment is missing. For the 11 ambiguous-history roots, the retained scoped row projection records two candidate history rows but one distinct FID and one distinct revision each; this is repeated same-FID/same-revision history ambiguity, not a valid multi-revision CAS chain or distinct-FID ambiguity. Do not guess/select a row. No unsupported kind or fabricated aliases were introduced.
- q632 and q3414 CAS descendants each pass current ref equality and carry their exact receipt IDs, typed supported probabilities (0.96 each), and frozen-import authority; their companion direct sides have no history/receipt/typed authority. q591 remains blocked: receipt/history refs fingerprint `911d866c…` versus actual current refs `6f3043d3…`, typed supported 0.94 does not cure freshness. A metadata-only receipt transition was not queried in this provider slice; no semantic proof inferred.
- The first attempted current run artifact is `.local/mig01/current-provider-materialization-result.json` and predates the blocked-root identity fix; preserve it as historical attempt. The current post-fix artifact is `.local/mig01/current-provider-materialization-result-02.json`. Both retain full baseline accounting, target/input/source hashes, blocked IDs/reasons and current q591/q632/q3414 facts; neither contains credentials or claim/evidence text. The original ledger, old evidence, receipts and snapshots were not overwritten.
- Validation after the mechanical fix: focused `test_complete_direct_root_coverage_is_not_dropped_and_is_blocked_by_existing_api` passed 1/1; `.lazy-harness/bin/lazy check` passed 52/52. No unchanged suites rerun. Pilot remains held, zero SQL writes/model/ticks; prior standard-timeout effects remain UNKNOWN.

## Regression 39 — Alias-root mapping and duplicate history row guard

- `_selector_sides` now distinguishes alias-conflict subject-root fields from fragment IDs. `PostgresLineageRowProvider.load` resolves only the exact declared alias+subject source fragment using the existing normal source-hint resolver and its declared latest-active fallback; the other exact subject uses the normal latest-active-fragment selector. No alias fuzzy match, all-namespace inventory, candidate admission, or SQL write is added.
- The public fake provider test carries the actual question payload through alias-root selectors and verifies exact subject-root candidate IDs reach the DTO. Missing or ambiguous roots remain explicitly blocked.
- History de-duplication collapses only complete identical returned row tuples. A different `history_id` or row payload remains independently considered and can still block. No claim is made that retained 11 rows are duplicates or that CAS-before-reference evidence uniquely binds one row; live query required and not performed.
- Guard-first focused new regression run: 2 tests passed; socket/process/database/model effects all zero. `py_compile` and `git diff --check` passed. This does not include a fresh current 315-root provider run, metadata/citation-only receipt query, immutable snapshot, loader, or pair/phase selector probe. q591 remains stale-reference/semantic-proof blocked.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule delta. |
| SDD | Yes | Alias-root selectors and exact history-row identity behavior are documented in `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`; public all-roots materializer contract unchanged. |
| BDD | No | No user-visible or normal poller behavior was executed or changed. |
| SSOT | No | No config, ownership, database, or credential change. |

Implementation map delta: `experiments/v2-knowledge-module-runner-01/lineage_row_provider.py#_selector_sides` / `#PostgresLineageRowProvider.load`; protected by `test_lineage_row_provider_offline.py#FakeDBIntegration.test_alias_conflict_uses_authoritative_subject_alias_root_candidates` and exact-row duplicate assertions in `#test_complete_direct_root_coverage_is_not_dropped_and_is_blocked_by_existing_api`. New evidence capsule: `.local/mig01/alias-scope-history-binding-result.json`. The previous actual result remains 315 projected / 83 blocked, with exact materializer failure on root 95; it is prior to this provider change and not refreshed evidence.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | No | No public contract change; provider now supplies the current-root identity required by the existing materializer even when a root is blocked. |
| BDD | No | No user-visible behavior delta; no snapshot/poller execution. |
| SSOT | No | No configuration, schema, ownership, or database change. |

Implementation map delta: `lineage_row_provider.py#PostgresLineageRowProvider.load` blocked-root projection → existing `lineage_scope.py#materialize_snapshot`; regression `test_lineage_row_provider_offline.py#FakeDBIntegration.test_complete_direct_root_coverage_is_not_dropped_and_is_blocked_by_existing_api`; current actual evidence `.local/mig01/current-provider-materialization-result-02.json`.

## Regression 40 — Fresh alias/history provider and q591 metadata-transition audit

- The current public provider ran once against the approved retained loopback target using the unchanged ledger SHA-256 `7cd97055…`, exact `medivance-mig01` namespace, prior read-only trace, and the 15-frozen-input manifest. Credential capture was private in the same Python process and passed as explicit `psycopg2.connect(**kwargs)`; one connection only. An initial `psycopg` import failed (`ModuleNotFoundError`), then installed `psycopg2` was used; the actual run succeeded. No DSN/secret was emitted, persisted, hashed, or passed to a model.
- Fresh projection: all 315 roots / 630 selectors, 1,075 scoped statements, 531 direct dependencies, 33 CAS descendants, 89 queried history rows, 65 receipt rows, 83 blocked roots. Alias patch advanced the 55 former alias-selector-shape roots past selector mapping; they now remain blocked downstream where exact source/history/CAS proof is missing. The artifact records exact blocked question IDs/reasons but does not persist the resolved candidate FID list for those 55 roots; therefore per-root alias FID/namespace proof is not complete in the capsule.
- Existing exact-row de-dup did not clear the 11 ambiguous-history roots (133, 134, 148, 403, 833, 3376, 3399, 3618, 4487, 4488, 4490). They remain explicitly ambiguous; this result does not persist each row ID/full canonical tuple/fingerprint or prove a unique CAS-before binding. Do not arbitrarily choose/dedupe. The other blocked groups are 55 downstream alias/history roots and 18 stale-current-ref roots; q3376 overlaps ambiguity and stale refs.
- The existing materializer was called once and rejected at the exact current predicate: `root 95 is explicitly blocked: ['missing_selector_history', ...]`. No immutable snapshot, loader, selector probe, tick, model, or writer call followed; all 315 remain denominator and blockers were not removed. The pilot remains incomplete.
- Narrow q591 read on the same connection queried the actual `knowledge.source_metadata_repair_receipt` (14 columns), q591, and exact FID `f43fbe9b-00ef-4a04-a1cb-621d35d10aee`. Fragment is present in the correct host at revision 2. Metadata-only receipt rows: **0** (transition absent). Current refs FP `6f3043d3…`; correction receipt `240f8832-6a17-4fc6-886c-9b4c853e51d9` is revision 1→2 with typed `supported` 0.94 and stored refs FP `911d866c…`, still mismatched. No semantic proof promotion. q120 was not queried.
- New sanitized actual artifact: `.local/mig01/verified-driver-current-scope-result.json`. It records fresh hashes, blocker reasons, q591 actual receipt/table outcome, one-connection/read-only guards, and no SQL writes. Because it omits the 55 resolved FIDs and the 11 full history-row fingerprints, those exact binding audits remain incomplete and must not be represented as verified.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or rule delta. |
| SDD | No | No public API/contract change; the audit exercised existing provider/materializer contracts. |
| BDD | No | No user-visible flow or normal poller execution. |
| SSOT | No | No ownership/config/credential change. |

Implementation map delta: unchanged `lineage_row_provider.py#_selector_sides` / `PostgresLineageRowProvider.load` / `_correction_receipt`, `lineage_scope.py#materialize_snapshot`, and `execution_scope.py#ExecutionScope.from_materialized_snapshot`; protected by `test_lineage_row_provider_offline.py`. Actual evidence: `.local/mig01/verified-driver-current-scope-result.json`. Current-materializer status: blocked; exact alias FID list and per-row history identity/fingerprint proof remain outstanding.

## Regression 41 — Resolved alias selector and canonical CAS-chain lineage

- `_selector_sides` preserves the alias-conflict root's declared routing alias/subject separately from the resolved current fragment selector. The exact normal resolver remains: declared alias+subject source row, else latest active row in that exact namespace+subject; other side latest active row for exact subject. After resolution, direct-current validation binds the complete current row (FID, namespace, subject, active, storage alias, text) and does not require storage alias == root routing alias. Original root reason/fingerprint remains unchanged; no ledger, DB alias, claim, or receipt is rewritten.
- Actual q95 resolution captured left `347cec72-7a15-49a8-a981-ce9aa97da1ee` / subject `313c5d57-c3b3-4912-876d-edb91085c3a3`, declared `saveDirectWriteRowsInTransaction`, stored alias `treatment-document-102`; right `24619395-7bd0-4c80-b3f4-510726fcd166` / subject `e3ff91fe-96a3-4952-a54c-9d0a8299e0ca`, fallback stored alias `treatment-document-3962`. Both exact subject-alias lookups returned zero; both are `direct_unchanged`, not fabricated history. q316 declared `Qron8FAT7dOWHi1S2Qtjq8:10818:66663`, left FID `3e320ac8-0523-480c-b115-14fe5b98d72a` / subject `7d706daf-36b0-44b4-a791-7a3a83c00f31` / stored alias `treatment-document-188`; right FID `a36b9ec5-180b-4831-953d-f57a5cd8f6d4` / subject `4d3d21b0-b069-4ed0-849d-6dc53b977703` / stored alias `treatment-document-292`. Its declared alias join returned zero; both latest-active exact-subject rows are direct current. Public `ExecutionScope.pair_for_question("316")` is protected offline; the actual restricted current-pair SELECT is captured in the evidence capsule.
- History identity groups only equal complete snapshots for the same FID, namespace, subject, snapshot revision, claim, refs, authority and CAS-before state; every contributing `history_id`/envelope revision remains provenance. Each `cas_descendant` requires one exact per-revision source-authorized edge and verifies contiguous revisions, old/new text fingerprints, every intermediate snapshot/ref fingerprint, current terminal claim/refs and frozen-import typed proof. Distinct BEFORE-states, forks, missing/skipped edges, wrong root/FID/subject, inactive row and terminal ref drift stay blocked; metadata-only proof is not semantic promotion.
- Guard-first regressions: `test_lineage_row_provider_offline.py#FakeDBIntegration.test_real_q95_q316_alias_root_shapes_allow_storage_alias_mismatch_and_pair_hint` exercises exact q95/q316 root payload shape, both unrelated storage aliases, zero alias joins, and public pair resolution. `test_lineage_scope_offline.py#LineageScopeOffline.test_exact_contiguous_multihop_cas_chain_passes_and_fork_skip_missing_edge_fail` proves a valid two-edge chain and rejects skip/fork/wrong-FID/unknown-verification; duplicate before-state history retains all provenance. Focused provider/materializer suites passed 9/9; py_compile passed.
- Narrow actual-row evidence and full 315 accounting: `.local/mig01/alias-resolved-selector-cas-chain-result.json` (credential-free; source/test/canonical hashes). It records every alias-resolved FID/subject, all 11 history-root tuples/provenance/chain receipt IDs, q591 metadata-repair rows queried by exact host+FID before digest filtering, q316 current-pair SELECT, materializer/loader outcome, and all remaining blockers. Snapshot only exists if the existing full-scope API validates all roots.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | Yes | Selector-resolution DTO and verified contiguous CAS-chain DTO/materializer contract changed; see `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`. |
| BDD | No | No normal poller/user-visible behavior ran or changed. |
| SSOT | No | No configuration, schema, ownership, or credential change. |

Implementation map delta: `lineage_row_provider.py#_selector_sides` / `PostgresLineageRowProvider.load` / `#_correction_receipt` / `#materialize`; `lineage_scope.py#materialize_snapshot`; existing `execution_scope.py#ExecutionScope.from_materialized_snapshot` / `#pair_for_question`; protected by the two named focused tests above.


## Regression 37 — Isolated post-final-guard readonly verification (2026-10-08)

- New local runner `.local/mig01/run-post-final-guard-readonly.py` invoked the unchanged current `PostgresLineageRowProvider.load → materialize → ExecutionScope` path against the approved loopback target and unchanged 315-root ledger. Provider/source hash: `af29603346f6c1702ed929b6d7d272c7ba8fcb280d866b14b56475a694edfa3e`; ledger: `7cd97055229f6a872c25243b67ca5514197e6429dd259a0b024bf422582c0464`.
- Artifact `.local/mig01/post-final-guard-readonly-result.json`: 315 roots / 630 sides; 586 direct, 44 CAS, 59 receipts, 104 history rows, 18 blocked roots; 948 read-only statements, one connection, explicit rollback. No q591 metadata query (suppressed at the isolated cursor boundary), no q316 pair probe (snapshot was not valid), poller/model/writer calls, SQL writes, or snapshot.
- Materializer's exact first rejection: `root 389 is explicitly blocked: ['current_refs_do_not_match_receipt_proof', 'current_refs_do_not_match_receipt_proof']`. Blocked IDs: 389, 556, 591, 702, 790, 799, 3332, 3366, 3367, 3370, 3376, 3744, 3895, 3918, 3932, 4374, 4630, 4633. This is a current fail-closed outcome, not permission to drop roots. The previously reported offline q95 identity and q316 pair checks and static 52/52 are not live SQL evidence; q95/q316 were not independently re-probed here.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain change. |
| SDD | No | No API/contract change; isolated runner adapts the audit harness only. |
| BDD | No | No user-visible behavior change. |
| SSOT | No | No config/ownership change. |

Discovery capture: transient verification evidence recorded in this TDD; no separate SDD, BDD, SSOT, or graph update.

## Regression 42 — Source-correction receipt pre/post digest guard (offline)

- Standalone guard-first `experiments/v2-knowledge-module-runner-01/test_source_correction_receipt_offline.py` imports with socket/process/driver guards and inert model/provider stubs, then exercises the actual public `store_pg.apply_source_correction` method through fake driver/connection/cursor rows.
- It proves replacement refs use the old row/proposal `source_refs_digest` as the CAS precondition while persisting `source_correction_receipt.source_refs_digest` from the POST-write stored refs. Receipt evidence carries `source_refs_fingerprint.version = source-refs-before-after-v1`, `before = old/proposal digest`, and `after = stored refs digest`; unchanged refs make before/after equal.
- It also covers stale precondition as no update/insert, receipt-insert failure rollback after the fragment update attempt, invalid FID and unsupported semantic-scope negatives before driver connection. Guard counters remain zero; no Docker, DB, network, subprocess, model, or integration fixture is used.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | Yes | `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` now states PRE-CAS proposal digest versus POST-write receipt digest and the versioned before/after evidence fields. |
| BDD | No | No user-visible flow or normal poller behavior changed. |
| SSOT | No | No config, schema ownership, database target, or credential change. |

Implementation map delta: `store_pg.py#apply_source_correction` public writer; `source_correction.py#VerifiedCorrection` / `seal_verified_correction` capability guard; protected by `test_source_correction_receipt_offline.py#SourceCorrectionReceiptOffline`. Focused command: `python3 experiments/v2-knowledge-module-runner-01/test_source_correction_receipt_offline.py` (5/5).

## Regression 43 — Legacy PRE-digest source-correction receipt recovery to strict 315 scope

- `lineage_row_provider.py#_legacy_replacement_refs_proof` derives a versioned `legacy-source-correction-post-refs-v1` proof only from an existing accepted source-correction payload: typed `supported` probability ≥ 0.9, frozen-import manifest authority, receipt source fingerprint, and replacement refs whose locator/quote/type exactly appear in stored source contexts. It does not trust the current row, root membership, or old receipt digest alone.
- `lineage_scope.py#materialize_snapshot` now validates both the stored PRE/CAS refs digest (`receipt_source_refs_digest`) and semantic POST refs proof (`source_refs_fingerprint`) through each contiguous CAS edge. Legacy missing payload, wrong refs, wrong authority, unsupported judgement, wrong root/FID, skipped chain, and stale terminal refs still fail closed.
- Guard-first focused regressions: `test_lineage_row_provider_offline.py` 6/6 and `test_lineage_scope_offline.py` 3/3 passed; `py_compile` and `git diff --check` passed. No network/process/model effects in the focused suites.
- Actual retained-loopback recovery used `.local/mig01/receipt-recovery-18-row-evidence.json` as read evidence (rows hash `414d9ad1c9ccf5375b75b29f3420513792d2d31f5a5b81f6318f3558b58d4893`) and then ran the public provider/materializer once via `.local/mig01/run-source-receipt-recovery.py`. Result: `.local/mig01/source-receipt-recovery-result.json`, immutable snapshot `.local/mig01/source-receipt-recovery-snapshot.json` (`820820f2130cd8e02b0d7a5291e0510707c5abf6a08ea36579fc3e735d99ea4d`), 315/315 projected, 0 blocked, 586 direct sides, 44 CAS sides, 315 loaded pairs; q316 pair resolved to the two approved FIDs. One read-only connection/rollback path; no SQL writes, poller, writer, model, q120, or normal tick.
- The 18 previously stale roots are preserved in the denominator and now materialize through direct unchanged companion sides plus legacy-derived CAS proof where applicable. q3376's already-valid 1→2→3 chain remains valid; no DB receipt field, old ledger, raw evidence, or prior artifacts were overwritten.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | Yes | The provider/materializer proof schema now distinguishes stored PRE/CAS refs from semantic POST refs and exposes versioned legacy derivation proof. |
| BDD | No | No user-visible or normal poller behavior ran; this is an admission/proof recovery boundary. |
| SSOT | No | No config, database ownership, credential, schema, or source-authority change. |

Implementation map delta: `lineage_row_provider.py#_legacy_replacement_refs_proof` / `#_correction_receipt` / `PostgresLineageRowProvider.load`; `lineage_scope.py#materialize_snapshot`; `execution_scope.py#ExecutionScope.from_materialized_snapshot`; focused tests `test_lineage_row_provider_offline.py#FakeDBIntegration.test_original_public_provider_to_adapter_to_materializer_accepts_direct_and_cas` and `test_lineage_scope_offline.py#LineageScopeOffline`. Actual evidence: `.local/mig01/source-receipt-recovery-result.json` and `.local/mig01/source-receipt-recovery-snapshot.json`.

## Regression 44 — Strict 315 normal-poller resumption from validated lineage sidecar

- The validated recovery snapshot was bound to the existing public `ExecutionScope.from_pilot_ledger` sidecar path `.local/mig01/normal-poller-baseline-315-ledger.json.lineage-snapshot.json` without overwriting the original ledger or `.local/mig01/source-receipt-recovery-snapshot.json`. The sidecar internal snapshot SHA-256 is `820820f2130cd8e02b0d7a5291e0510707c5abf6a08ea36579fc3e735d99ea4d`; the byte hash of the JSON file is distinct because it includes the embedded digest field.
- A fresh strict preflight admitted all 315 roots, 431 fragments, and 0 blocked dependencies under `ExecutionScope.version = normal-poller-scope-v1`, source manifest `55c52c6f…`, and root baseline fingerprint `121d132d…`. q316 resolved to FIDs `3e320ac8-0523-480c-b115-14fe5b98d72a` and `a36b9ec5-180b-4831-953d-f57a5cd8f6d4`.
- Ten bounded normal source-required ticks then ran through the normal `poller.tick` entry with one immutable scope version per tick. Aggregate stages: 10 historical attempts, 10 source-review attempts, 40 source-hint attempts, 10 scoped embedding batches, 0 generic rechecks, 0 failed stages. Results included 2 historical compatible receipts, 3 resolved hint receipts, and 2 current same-subject/human-merge-required hint receipts; 53 attempts remained evidence-needed. Adapter token usage was unavailable from the configured adapter.
- q316 now has a current-pair source-hint receipt with outcome `same_subject_merge_required`; it remains pending and is not auto-resolved. q394 was reread in the current source-review path and stayed evidence-needed on unmatched/ambiguous breadcrumb plus unsupported/no-change proposal outcomes. q548 and q549 were live hint-reviewed and stayed `semantic_uncertain`. q495 and q2411 remain metadata-only/current-proof facts, not fresh semantic completion.
- Current readback after the ten ticks: 315 roots / 315 admitted / 0 blocked; raw statuses are 90 pending contradictions, 36 resolved contradictions, 6 superseded contradictions, 111 pending exceptions, 17 answered exceptions, 52 pending aliases, and 3 answered aliases. Current proof accounting found 5 questions with current source-review receipt, 22 with current source-hint receipt, 32 with current correction revision+refs proof, 15 with current metadata-repair proof, and 68 with any current source proof. These counts are proof-type facts only and do not complete the pilot.
- New sanitized evidence: `.local/mig01/normal-strict315-preflight-01.json`, `.local/mig01/normal-strict315-resume-tick-01.json` … `-10.json`, `.local/mig01/normal-strict315-readback-01.json`, and `.local/mig01/normal-strict315-resume-result.json`. All artifacts avoid DSN/credential/source text. q120 was not queried; no out-of-scope SQL, model configuration change, original-ledger rewrite, or raw-artifact rewrite occurred.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No domain vocabulary or business-rule change. |
| SDD | No | The public scope sidecar API and poller contract were reused unchanged; only a local harness flag was added to avoid overwriting an old preflight artifact. |
| BDD | No | No user-visible behavior change; this is bounded retained-pilot execution evidence. |
| SSOT | No | No config, ownership, source-authority, schema, or credential change. |

Implementation map delta: `.local/mig01/normal-poller-resume.py#main` accepts `--preflight-output` so strict315 preflight evidence can coexist with older preflight artifacts; `execution_scope.py#ExecutionScope.from_pilot_ledger` consumed the validated sidecar; `poller.py#tick` executed the normal scoped phases. Focused validation: `python3 -m py_compile .local/mig01/normal-poller-resume.py` passed; `.lazy-harness/bin/lazy check` passed (53/53). Full standard remains deferred; fixture/external effects outside the scoped loopback run are not claimed.

## Regression 45 — Pi SDK native extension loader syntax repair

- Public Pi SDK loading of `experiments/v2-knowledge-module-runner-01/pi-extension/knowledge.ts` failed before registration with `ParseError: Unexpected token, expected ","` at `knowledge.ts:99:1082`; the cause was an unescaped JSON example inside the double-quoted `knowledge_record.description` string (`aliases: ["POST /v3/shipments"]`). Because parsing stopped at module load, `knowledge_search`, `knowledge_brief`, `knowledge_more`, and `knowledge_status` registered zero names in the actual `DefaultResourceLoader` / `createAgentSession` path.
- The fix is syntax-only: the embedded example quotes are escaped. No default host, source authority, DB target, namespace, promotion/proposer, model, brief behavior, or tool execution semantics changed. The known private config state remains blocked for Med source/DB authority; this repair only lets the extension load.
- New focused regression `experiments/v2-knowledge-module-runner-01/pi-extension/knowledge-loader.test.ts` covers both the parser and the real public SDK loader. It uses an isolated temp agent dir, `SessionManager.inMemory`, explicit Med cwd `/home/lazydino/dev/medivance`, and the actual extension file. It creates no prompt and executes no knowledge tool; model calls and DB calls are zero. The checked names are exactly the read-surface registry targets: `knowledge_search`, `knowledge_brief`, `knowledge_more`, and `knowledge_status`.
- Focused validation: `bun test experiments/v2-knowledge-module-runner-01/pi-extension/knowledge-loader.test.ts` passed 2/2. Runtime summary artifact: `.local/pi-sdk-extension-loader-test-qzHWUl/registration-summary.json`. The requested prior capture path `.local/medivance-v2-query-pilot-20261007/runtime-capture.json` was searched for inside this V2 root with native `find` and was not present; no sibling Med artifact search was performed.

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No business vocabulary or domain rule change. |
| SDD | No | No API/tool contract, source-authority, or runtime DB contract change; only invalid TypeScript syntax was corrected. |
| BDD | No | No user-visible workflow or normal-poller behavior change. |
| SSOT | No | No config, namespace, DB, source-root, or ownership value changed. |

Implementation map delta: `experiments/v2-knowledge-module-runner-01/pi-extension/knowledge.ts#knowledge_record.description` is the corrected source string; `experiments/v2-knowledge-module-runner-01/pi-extension/knowledge-loader.test.ts` protects parsing and real SDK loader registration through `DefaultResourceLoader` and `createAgentSession`. Graph rows: `kg_v2_pi_extension_loader_syntax_20261007`, `kg_v2_pi_extension_loader_test_20261007`. Generated implementation index was not hand-edited; it remains derivable from source/graph when the canonical generator applies.
