# BDD — V2 Automatic Source Reabsorption and Correction

Status: active
Layer: BDD
Related SDD: `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
Related TDD: `.lazy-harness/tests/v2-source-review.md`
Related Planning: `.lazy-harness/planning/v2-knowledge-module-open-gaps.md`

## Rule digest

- Status: active
- Layer: BDD
- Scope: host-project
- Aliases:
  - V2 automatic source reabsorption
  - source-backed migration
- Surface terms:
  - 원본 문서 재흡수
  - 자동 소스 재검토
- Applies when:
  - normal automatic digestion processes claims that depend on project source/context
  - citation proof fails, source-backed claims need correction, or a user question might otherwise be raised about an unresolved item
- Must:
  - re-read and reabsorb the v1 original context before asking a human about an unresolved item
  - for a semantic HOLD (area/subject ambiguity, source ambiguity, reviewer uncertainty; not technical failures), after the v1 re-read also read the latest host code that the v1 records reference (read-only, commit-bound provenance); when document and code agree, resolve with both as evidence; when they disagree, keep it as a conflict for the human
  - keep source proof, generated correction proposals, independent semantic verification, protected correction, and human approval distinct; preserve unresolved evidence and history
  - use only explicit host-bound source roots/manifests; retain live-root versus frozen-import provenance and fail closed on missing/mismatched authority
- Must not:
  - treat source-fetch/binding/generation/model failure as proof of conflict, synthesize user approval, merge identities, or claim authority to execute code
- Record completion:
  - confirmed changes to this product behavior update this BDD; implementation progress remains in the linked planning record
- Related records:
  - `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
  - `.lazy-harness/tests/v2-source-review.md`
  - `.lazy-harness/planning/v2-knowledge-module-open-gaps.md`

## Confirmed user requirements

The planning record preserves these exact user quotes:

- “소화로직에 이걸 제대로 추가해서 제대로 완료해야해 알지?? 자동으로 프로젝트 마이그래이션이 되야지 안그래??”
- '좋아 그리고 이미 문서화 되어있는거니까 제대로 흡수 안된건 v1 문서를 뒤지면서 재흡수를 시도해봐야지 그지?? 그리고도 안되면 그건 이제 충돌로서 남겨두고 나중에 나에게 물어보면 되는거고 그지??'

The selected placement is user-confirmed choice 1: V2 product behavior in BDD. Placement alone did not authorize implementation. Later explicit execution approval is captured in the linked planning record. The latest user-selected parent option 1 additionally authorizes the generic per-host source-authority/config binding and generated correction-proposal seam, with separate typed verification, normal-poller orchestration, and only the bounded isolated pilot scope. It does not authorize a new vendor/model brand, business-rule choice, database/schema change outside that isolated pilot, deployment, a full migration, merges, or shared/production writes.

## Scenarios

### Scenario 1 — Normal digestion automatically follows the verified-source recovery path

Given normal automatic digestion is processing source-dependent project claims
And a citation or source/context proof needs recovery
When digestion encounters the item
Then it recovers and verifies the source proof and context
And an invalid citation is repaired only through the protected metadata-only path when the claim itself is unchanged
And any replacement proposal is generated from freshly read, authorized source context with exact source quotes, proof fingerprints, fragment revision/text, target, operation, conditions, and time
And the existing separate typed semantic verifier validates both replacement and source before any protected writer
And it semantically reviews the supported claim in its conditions, time, entity, and scope
And it applies only source-supported claim corrections or false-hint resolutions through their protected paths
And it redigests/checkpoints and rechecks the result so replay is idempotent and interruption can resume
But the automatic end-to-end wiring is not verified by this behavior record.

### Scenario 2 — Original v1 context is reabsorbed before a human question

Given an item remains unresolved or appears to conflict with existing knowledge
And its original v1 document/context is available
When the normal digestion recovery path reaches the question decision
Then it rereads the original v1 context and attempts reabsorption before asking a human
And it rechecks the claim against that reabsorbed context
And only an actual remaining opposition or protected human-only decision is exposed for later human review.
And an already-answered historical contradiction with missing or stale current source proof is freshly source-reviewed without rewriting its answer or history
And only a fresh source-grounded genuine conflict creates a new ordinary pending human question at current claim revisions
But missing/stale source, adapter, parser, or model evidence remains internal and does not reopen a human question.

### Scenario 3 — Unavailable evidence is not a proven conflict

Given a source cannot currently be fetched, verified, or bound
When source review cannot complete
Then the item remains internally unresolved with its available proof and history retained for retry/resume
And a source-fetch, binding, generation, or model failure alone is retained as internal retry evidence, not a semantic conflict or user approval
And no human question is fabricated from missing evidence.

### Scenario 4 — Reabsorption still cannot resolve the item

Given the original v1 context has been reread and reabsorption/recheck still leaves a genuine unresolved opposition
When the item is retained for human review
Then its source proof and reabsorption/review history remain available
And the later human question is grounded in that retained evidence
But no retry count, schedule, new state enum, or provider/source-coordinate policy is implied.

### Scenario 5 — Protected actions remain human-only

Given source review finds genuine opposition or an identity decision requiring protected merge authority
When the item reaches that boundary
Then it is retained for a human decision
And source evidence or a model verdict does not become a human answer or approval
And no entity merge happens automatically.

### Scenario 6 — Source-supported repairs stay narrowly scoped

Given citation metadata is wrong but the claim is otherwise unchanged
When replacement source proof is verified
Then the protected metadata-only repair changes citation metadata only and preserves the old proof/history
But when claim meaning is wrong, a separate source-supported correction path is required
And neither path treats quote validity alone as semantic support or approval.

### Scenario 7 — Invalid hint citations still recover the declared original context

Given a normal exception/alias hint pair has a malformed or stale quote/range in a declared source document
When normal source-hint review runs
Then it reads only the exact declared document even though citation validation failed
And attempts unique exact-coordinate metadata rebinding before any typed hint judgment
And reloads both current fragments after a protected repair
And uses the existing generated proposal plus separate typed verifier only if claim meaning itself needs correction
But an unavailable binding/document, ambiguous quote, uncertain judgment, or stale CAS remains internal retry evidence.

## Confirmed implementation status

Requirement: **confirmed**. Implementation: **partial**. Normal contradiction review attempts exact declared-document recovery, separate generated/typed-verified correction, and protected CAS; bounded normal poller batches use persisted cursors/attempt maps for contradictions and hints. Eighty additional ordinary `poller.py --once` ticks (06–85) ran against the retained isolated MIG01 pilot. Final readback individually accounts for all 315 baseline cases: 57 answered and 258 pending (92 contradictions, 114 exceptions, 52 aliases). Of the answered cases, q2411 was resolved by an earlier recheck without a source-review receipt and is not source-verified; q3870 is linked to a correction receipt and recheck. One pending alias (q95) is explicitly same-subject/human-merge-required; the other 257 pending cases remain retryable/internal. Thus baseline accounting is complete, but the approved 315-case resolution pilot is not. Evidence and boundaries are in `.local/mig01/normal-poller-readback-09.json` and planning §12i.6.

## Implementation map

- Status: `needs-review` (typed citation guard and declared-context recovery regression pass; normal hint recovery was wired but is not yet validated on the retained pilot; raw 315-case accounting does not establish source-qualified completion)
- Primary files:
  - `experiments/v2-knowledge-module-runner-01/source_review.py` — existing source-grounded pair review building block.
  - `experiments/v2-knowledge-module-runner-01/source_metadata_repair.py` — existing citation-only repair preparation; not normal-digestion wiring proof.
  - `experiments/v2-knowledge-module-runner-01/source_correction.py` — existing source-supported correction proposal building block.
  - `experiments/v2-knowledge-module-runner-01/source_generation.py` — bounded generated proposal, declared-original-document recovery, unique literal quote rebinding, then separate typed correction verification.
  - `experiments/v2-knowledge-module-runner-01/config.py#source_authority` — explicit host-keyed V2 source-root/manifest binding.
  - `experiments/v2-knowledge-module-runner-01/poller.py#configured_source_reviewer` — configured host authority, metadata-only rebind attempt, generated correction path, and sanitized per-case model-I/O telemetry.
  - `experiments/v2-knowledge-module-runner-01/poller.py#tick` / `store_pg.py#source_review_pending` / `store_pg.py#source_hint_pending` — persisted fair bounded contradiction and hint cursors/attempt states; `configured_source_reviewer.review_hint` now attempts exact declared-context quote rebinding, protected metadata repair, fragment reload, and the existing proposal/typed-verifier correction path before hint review.
  - `experiments/v2-knowledge-module-runner-01/store_pg.py#apply_source_correction` — protected CAS rechecks fresh original/replacement source proofs; recovered corrections update source refs and claim in one revision/history write. `apply_source_metadata_repair` remains a separate claim-preserving path.
  - `experiments/v2-knowledge-module-runner-01/knowledge_cli.py` and `experiments/v2-knowledge-module-runner-01/pi-extension/knowledge.ts` — existing review entry points; not proof of automatic end-to-end digestion.
  - `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` — current source-review, repair, correction, hint, and recheck contract.
  - `.lazy-harness/tests/v2-source-review.md` — verified regression pointers and pilot evidence boundary.
- Key symbols:
  - `source_review.review_pair` / `review_pair_from_agent` — source-bound semantic review building blocks.
  - `source_correction.review_correction` / `propose_agent_correction` — source-supported correction proposal building blocks.
  - `source_generation.generate_and_verify` — generative proposal with exact source-proof/scope, declared-origin recovery, and independent Jev verification.
  - `store_pg.source_review_pending`, `apply_source_metadata_repair`, `apply_source_correction`, `source_hint_pending`, `resolve_source_hint` — protected operations; normal contradiction correction/rebinding and source-hint qualification are wired, without automatic same-subject merge.
- Flow:
  1. Explicit per-host source authority and normal-poller contradiction review now have code paths; CLI source-root overrides remain available.
  2. The normal configured contradiction reviewer rebinds citations only when each old exact quote has one literal coordinate in a declared source document; otherwise it attempts bounded generated correction, independently typed verification, and protected correction CAS. Model/source failure remains evidence-needed.
  3. Contradiction and source-hint reviews checkpoint bounded cursors and attempt outcomes. Eighty additional ordinary normal-poller ticks exercised the retained isolated pilot. Final baseline readback: 57 answered, 258 pending (92 contradictions, 114 exceptions, 52 aliases); q95 remains human-merge-required and q2411 is not source-verified. Semantic discovery still delegates only to the declared SearchProvider; local original-document recovery is locator/manifest-bound deterministic reading, not semantic search.
  4. Human opposition/merge boundaries remain protected; unavailable evidence stays unresolved rather than becoming a conflict.
- Tests / protection:
  - `experiments/v2-knowledge-module-runner-01/test_source_evidence.py#test_invalid_citation_keeps_typed_failure_and_declared_context_recovery` — typed citation guard plus unverified original-context recovery; current retained-pilot retry remains unverified.
  - `experiments/v2-knowledge-module-runner-01/test_source_metadata_repair.py` — metadata-only repair protection.
  - `experiments/v2-knowledge-module-runner-01/test_source_review.py` and `test_source_review_store.py` — source review and receipt/recheck protection.
  - `experiments/v2-knowledge-module-runner-01/test_source_correction.py#test_generated_correction_rechecks_source_under_protected_cas` — generated replacement writer rechecks exact source proof under CAS; replay and stale-source outcomes are covered.
  - `experiments/v2-knowledge-module-runner-01/test_source_generation.py` and `test_source_authority.py` — new proposal-verification and explicit root/host binding protection.
  - `experiments/v2-knowledge-module-runner-01/test_poller_source_authority.py` — normal-entry binding and host mismatch behavior.
  - `experiments/v2-knowledge-module-runner-01/test_source_hint_resolution.py` — hint qualification without automatic merge; pilot typed-receipt verification/idempotent replay is in `.local/mig01/normal-poller-hint-evidence-audit.json` and `.local/mig01/normal-poller-idempotence-readback.json`.
  - `.lazy-harness/tests/v2-source-review.md` — current regression contract and bounded pilot evidence.
- Ownership boundaries: Existing migrations/pilot behavior are isolated V2 experiment scope. Placement alone did not authorize implementation; later execution approval and selected parent option 1 are captured in planning §12i.2. No shared/production writes, full 916 migration, subject merge, deployment, commit, or push are authorized.
- Cross-layer links:
  - SDD: `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
  - TDD: `.lazy-harness/tests/v2-source-review.md`
  - Planning: `.lazy-harness/planning/v2-knowledge-module-open-gaps.md`
  - SSOT: `.lazy-harness/ssot/v2-knowledge-module-source-authority.md` owns the newly approved per-host private source-root binding.
  - DDD: no independent delta.
- Graph: implementation is partial, not end-to-end complete. `kg_v2_source_authority_generation_20261006`, `kg_v2_source_authority_generation_tdd_20261006`, `kg_v2_generated_correction_source_cas_20261006`, `kg_v2_source_hint_normal_poller_20261007`, `kg_v2_source_hint_pair_typed_20261007`, `kg_v2_source_hint_store_cas_20261007`, and `kg_v2_public_source_correction_cli_20261007` map the reviewed implementation seams. The graph does not imply that all 315 cases are resolved.

## Rule placement

- Rule: normal automatic digestion must recover and verify source/context, perform protected citation repair and source-grounded semantic review/correction, reabsorb original v1 context before human questions, and retain unresolved evidence safely.
- Scope: layer-fact
- Primary record: `.lazy-harness/behavior/v2-automatic-source-reabsorption.md`
- Why not AGENTS.md: this is V2 product workflow behavior, not universal agent grammar.
- Why not local notes: this is cross-session V2 product behavior, not an individual Pi/OMP preference.
- Confirmation: user-confirmed choice 1, V2 product behavior BDD.

## Discovery capture

- DDD: no independent delta; no new domain vocabulary or invariant was promoted.
- BDD: this remains the primary canonical record for the confirmed V2 product behavior.
- SDD: `.lazy-harness/spec/v2-knowledge-module-schema-delta.md` now specifies the approved source-provider/config binding and generated correction proposal/verifier interface.
- TDD: `.lazy-harness/tests/v2-source-review.md` adds focused regressions and retains the final pilot boundary: all 315 cases are accounted for, but only 57 are answered and 258 remain pending.
- ADR: no new design trade-off is recorded.
- SSOT: `.lazy-harness/ssot/v2-knowledge-module-source-authority.md` owns the independent per-host private source-root binding delta.
- Planning: `.lazy-harness/planning/v2-knowledge-module-open-gaps.md` preserves the chronological approval and implementation backlog.

## Code-informed resolution of uncertain migration items (user-confirmed 2026-11-04)

User: "마이그래이션할때 확실하지 않은게 나오면 문서와 최신코드를 보고 반영하도록 하면 되겠는데", then "추천대로 가자 우선은" for the three decisions below. This is a requirement, not implementation or execution approval.

Scenario: a migrated unit ends in a semantic HOLD.

1. Scope: only semantic HOLDs (area/subject ambiguity, source ambiguity, reviewer uncertainty). Technical failures (schema, caps, transport) are excluded.
2. Resolution order: re-read the full v1 source and related v1 records (existing rule) -> read the latest host code that those records reference (Implementation map files, files named by related v1 records), read-only, at the host main HEAD, recording commit and file hashes as provenance.
3. Outcomes: document and code give the same answer -> resolve and store with both as evidence; the document alone answers -> resolve; document and code disagree -> keep as a conflict for the human (records are intent, code is reality; either may be wrong - e.g. S002 fallback cap, S003 header-search scope); neither answers -> keep the HOLD.
4. Code scope: only files referenced by the documents; no repository-wide search.
5. Unchanged: the host (Medivance) is never edited; stored knowledge keeps document location and code commit provenance.

Evidence that motivated it: Task369 (lazy-harness planning) - S003 v1 claims (header search scoped to sheet+day, 300ms debounce) differ from current `AppointmentSearch.tsx` (whole-sheet search, 200ms); S002 fallback has no 11-month cap in `annualLeave.ts`.
