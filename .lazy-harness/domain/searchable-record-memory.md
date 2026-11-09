# DDD — Searchable Record Memory

Status: accepted
Date: 2026-06-06
Layer: DDD
Related PRD: `.lazy-harness/prd/searchable-record-context-retrieval-prd.md`
Related BDD: `.lazy-harness/behavior/llm-owned-record-retrieval.md`
Related SDD: `.lazy-harness/spec/platform/search-read-debt-contract.md`
Related SSOT: `.lazy-harness/ssot/cli-tool-boundary.md`

## Rule digest

- Status: active
- Layer: DDD
- Scope: framework-global
- Aliases:
  - 검색 가능 기억
  - record memory
  - 기억 장치 용어
- Applies when:
  - defining searchable record memory terminology
  - defining `## Index header` or record-authored retrieval metadata
  - deciding whether code, cache, or LLM/searcher owns retrieval meaning
- Must:
  - treat records as canonical memory and generated caches as rebuildable aids
  - treat Record Index Header fields as record-authored search cues
  - keep meaning, priority, ambiguity, gate, and next-action decisions with the LLM/searcher after real evidence reads
  - distinguish storage/searchability metadata from semantic authority
  - treat map/read evidence as instruction-scoped: a new accepted mid-turn steer makes prior-instruction evidence stale for later actions
- Must not:
  - define Index Header as a raw-user-message query interface
  - define cache hits as proof that a record/source/test was read
  - use metadata names that imply required-read or confidence decisions unless the LLM/searcher has read real evidence
- Record completion:
  - changes to terms below update DDD, BDD, SDD, TDD, PRD/tasks/plan, and graph links together.

## Ubiquitous language

| Term | Meaning | Not this |
|---|---|---|
| Searchable Record Memory | The durable `.lazy-harness` record system made easier for an LLM/searcher to rediscover through stable terms, implementation maps, graph links, and optional deterministic caches. | A RAG service, classifier, or lifecycle query backend. |
| Record-authored metadata | Metadata written inside canonical records, such as aliases, surface terms, source/test hints, graph ids, and future `## Index header` fields. | Generated judgement about the current user request. |
| Record Index Header | A planned record section that stores compact record-authored metadata for searchability. | A command, ranking system, or required-read selector. |
| Record Map | A read-only CLI overview/drill-down helper (`lazy map --overview`, then repeated `lazy map <feature-id|record-path|graph-id|source-path>` on concrete nodes copied from the map) that surfaces whole record/feature/graph structure before node selection and then lists nearby record/source/test/graph candidates. | Proof that evidence was read, a semantic query engine, ranking authority, or a lifecycle classifier. |
| LLM-owned retrieval | The process where the LLM/searcher performs root-bound search/read, inspects records/source/tests, then decides relevance and ambiguity. | Code-owned candidate selection from raw user text. |
| Semantic authority | The authority to decide intent, meaning, priority, required reads, risk, gate, or next action. In this framework, that authority belongs to the LLM/searcher plus canonical evidence, not deterministic helper code. | Deterministic parsing, validation, cache generation, or evidence bookkeeping. |
| Deterministic cache | A rebuildable cache derived from already-authored records/source/graph data. | Canonical memory or proof of read evidence. |
| Instruction-scoped evidence | Root-bound map/read evidence collected after the latest user-instruction boundary. A non-extension mid-turn steer starts a new evidence epoch for later actions. | A user-text classifier, command allowlist, or claim that the earlier evidence became false. |

## Frozen host source-reference semantics

For the approved V2 Med consumer, `source_reference` denotes normalized source prose/sections; `source_structured` denotes preserved source-authored structured parents or opaque legacy records, not generated claims. Neither implies recovered lost model output, independent Jev support, verified authorship, current validity or business truth. `reviewStatus` reports that origin/review state separately from candidate confidence. Source-authored statuses (including historical `confirmed` or `active`) are retained as claimed metadata and quotes; `currentTruth=unverified` and `truthPromotion=none` remain explicit. Historical/conflicting knowledge is not meaningless or automatically discarded. A retrieval continuation is a storage/vector unit, not an additional independent fact; exact conflict occurrences may share a source parent without erasing their history.

Implementation map: `experiments/v2-knowledge-module-runner-01/current_v1_host_knowledge.py#source_units` and `#preview` preserve these distinctions; `worker_tools.py#_attach_domain` / `#_render` expose them through normal public search. Protection: `test_current_v1_host_knowledge.py#HostKnowledgeTests`. Contract/source authority: `.lazy-harness/spec/platform/current-v1-candidate-ingestion.md`, `.lazy-harness/ssot/v2-knowledge-module-source-authority.md`.

## Domain invariants

1. Canonical memory lives in records and source/test evidence, not generated caches.
2. Record Index Header improves findability, not authority.
3. A cache may list metadata but must not answer, “what does this user mean?”
4. LLM/searcher may use metadata as a starting point only after reading real records/source/tests.
5. Conflicting candidate meanings require an option gate, not automatic ranking.
6. Missing host knowledge converges into the right layer only after source evidence and/or user confirmation.
7. Evidence gathered for an earlier instruction cannot authorize mutation after a mid-turn steer; the agent must produce fresh root-bound evidence for the steered instruction.

## Implementation map

- Status: `verified`
- Primary files:
  - `.lazy-harness/domain/searchable-record-memory.md` — defines the domain terms and invariants for searchable record memory.
  - `.lazy-harness/behavior/llm-owned-record-retrieval.md` — records the expected agent/searcher behavior that uses these terms.
  - `.lazy-harness/scripts/record-map.ts` — read-only Record Map implementation that emits cue-only overview and drill-down candidates.
  - `.lazy-harness/bin/lazy` — exposes `lazy map` and `lazy record-index` commands.
  - `.lazy-harness/planning/searchable-record-context-retrieval-tasks.md` — schedules DDD/BDD/SDD/TDD layer package tasks.
  - `.lazy-harness/prd/searchable-record-context-retrieval-prd.md` — product requirements for searchable record memory.
- Key symbols:
  - `buildRecordMap` (`.lazy-harness/scripts/record-map.ts`) — builds cue-only feature/record/graph overview from canonical records and graph rows.
  - `buildRecordIndex` (`.lazy-harness/scripts/record-index.ts`) — supplies deterministic record-authored metadata cache used by Record Map.
- Flow:
  1. DDD defines what “searchable record memory” and “semantic authority” mean.
  2. BDD describes how agents behave when metadata exists or conflicts.
  3. `lazy map --overview` shows the whole structure before concrete node selection.
  4. Repeated `lazy map <feature-id|record-path|graph-id|source-path>` calls list candidate records/source/tests/graph ids as navigation cues only.
  5. The agent reads all relevant actual records/source/tests and option-gates unresolved ambiguity.
  6. When a non-extension mid-turn steer changes the active instruction boundary, the adapter invalidates prior evidence for later actions until fresh post-steer map/read evidence exists.
- Tests / protection:
  - `.lazy-harness/tests/record-index-header.md` protects the no-semantic-query invariant and map drill-down output.
  - Existing `.lazy-harness/scripts/self-test.py` protects deleted helper absence and static search/read debt.
- Cross-layer links:
  - BDD: `.lazy-harness/behavior/llm-owned-record-retrieval.md`
  - SDD: `.lazy-harness/spec/platform/search-read-debt-contract.md`
  - SDD: `.lazy-harness/spec/platform/pre-response-rule-context.md`
  - TDD: `.lazy-harness/tests/pre-action-search-evidence-guard.md`
  - SSOT: `.lazy-harness/ssot/cli-tool-boundary.md`
  - Planning: `.lazy-harness/planning/searchable-record-context-retrieval-tasks.md`
  - SDD: `.lazy-harness/spec/platform/record-index-header.md`
- Machine index:
  - graph ids: `kg_searchable_record_memory_defines_domain`, `kg_llm_owned_retrieval_behaves_from_domain`, `kg_pi_steer_evidence_epoch_impl_20260713`
  - generated index key: pending until index generator exists

## Layer completeness impact

- DDD: this record supplies terminology and invariants.
- BDD: `.lazy-harness/behavior/llm-owned-record-retrieval.md` supplies behavior scenarios, including post-steer evidence freshness.
- SDD: `.lazy-harness/spec/platform/search-read-debt-contract.md` defines the generic evidence epoch contract; `record-index-header.md` cites these terms.
- TDD: `.lazy-harness/tests/pre-action-search-evidence-guard.md` and Pi package regression coverage protect post-steer re-arming; `record-index-header.md` tests metadata authority boundaries.
- SSOT: `.lazy-harness/ssot/cli-tool-boundary.md` remains the boundary for code/tool authority.
- ADR: needed only if a future naming/cache trade-off cannot be resolved by existing SSOT.

## Rule placement

- Rule: searchable record memory terms and semantic-authority boundaries are domain vocabulary.
- Scope: framework-global
- Primary record: `.lazy-harness/domain/searchable-record-memory.md`
- Why not SDD only: the terms apply before any specific component contract.
- Why not `.jcode`: shared framework behavior, not local/private wiring.
- Confirmation: user-corrected on 2026-06-06 that DDD/BDD must be included before SDD/TDD-only planning.
