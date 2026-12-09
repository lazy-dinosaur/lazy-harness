# Graph Legacy-Schema Migration

Status: complete for legacy-schema and missing-path candidates (batches 1-4, 2026-11-14)
Date: 2026-11-14
Skill: `packages/lazy-harness-pi/skills/lazy-graph-migrate/SKILL.md`
Graph: `.lazy-harness/knowledge/graph.jsonl`

## Rule digest

- Status: active
- Layer: Planning
- Scope: host-project
- Applies when:
  - continuing the guided migration of legacy-schema or missing-path rows in `.lazy-harness/knowledge/graph.jsonl`
- Must:
  - judge each row by whether its fact is still true and useful, verified against source; never by age or key shape
  - append only (new row + same-id supersede marker); never rewrite or delete graph lines
  - get user approval per batch before applying; commit only the graph and this plan record

## Scope

`lazy graph-hygiene --migration-plan` (2026-11-14): 797 rows, 37 legacy-schema rows, 25 active rows with missing host paths, 0 removed-framework refs, 107 record-body jcode mentions (detection only, not edited here).
KEEP rows stay untouched and keep appearing as shape-only candidates; the count does not drop for them.

## Batch log

### Batch 1 (user "추천대로 해줘", 2026-11-14) — lines 15, 16, 17, 195, 196, 198, 199, 200

| Line | Id | Verdict | Evidence |
|---|---|---|---|
| 15 | `kg_sdd_analysis_discovery_capture_gate` | KEEP | helper exists; called by `on-response-completed.sh` |
| 16 | `kg_helper_analysis_discovery_capture_self_test` | KEEP | `self-test.py#check_analysis_discovery_capture_helper` exists |
| 17 | `kg_manifest_sync_analysis_discovery_capture_gate` | KEEP | `init-categories.json` line 224 lists the SDD |
| 195 | `kg_search_provider_paths_protected_by_self_test` | KEEP | `RECORD_DIRS` and the self-test function exist |
| 196 | `kg_sdd_pre_response_context_implemented_by_hook` | CONVERT → `kg_sdd_pre_response_context_implemented_by_hook_pi` | link still true; the Pi extension runs the hook (`index.ts` line 1117), "Jcode wrapper" wording stale after ADR 0050 |
| 198 | `kg_message_received_hook_protected_by_self_test` | KEEP | `check_message_received_hook_context_injection` exists |
| 199 | `kg_sdd_response_rule_audit_spec` | KEEP | SDD active and still defines the journal/audit |
| 200 | `kg_response_rule_audit_journal_impl` | SUPERSEDE | hook is pointer-only and writes no surfaced digest rows; SDD Must reads the journal only from explicit digest/dogfood paths |

Status after batch 1: knowledge PR #63 merged; before it, lazy-harness PR #62 fixed `lazy-check.py check_graph_ids` to accept a same-id supersede trail (it flagged every repeated id, unlike graph-hygiene and the SDD).

### Batch 2 (user "추천대로 해줘", 2026-11-14) — lines 201-205, 207-211: all KEEP, no graph change

| Line | Id | Evidence |
|---|---|---|
| 201 | `kg_response_rule_audit_hook_chain` | `on-response-completed.sh` calls `check-response-rule-audit.py` |
| 202 | `kg_response_rule_audit_shadow_chain` | `lifecycle-check.py` `HELPERS` lists the helper |
| 203, 204 | `kg_response_rule_audit_tdd_record`, `kg_response_rule_audit_self_test` | `check_response_rule_audit_from_surfaced_digest` exists |
| 205, 207 | `kg_phase5_rule_action_boundary_superseded`, `kg_phase5_legacy_boundary_noop` | no-op helper with `main` exists |
| 208 | `kg_phase5_adr0039_superseded` | ADR 0039 and 0041 both exist |
| 209-211 | phase 5 rule lifecycle rows | `check_rule_action_boundary_legacy_no_project_policy` exists |

### Batch 3 (user "추천대로 진행해줘", 2026-11-14, approved as proposed) — lines 212-217, 247, 248, 295-303, 643, 644: all KEEP

| Lines | Evidence |
|---|---|
| 212 | both helpers exist (action-boundary shim → response audit) |
| 213-217 | guidance-ladder SDD has `## Hard-stop promotion criteria` (line 64); `hard-stop-promotion-audit.py`, `check_guidance_ladder_hard_stop_promotion` exist; manifest lists the SDD (line 494) |
| 247, 248 | manifest lists `tests/response-rule-audit.md`; the self-test exists |
| 295-297 | `project-navigation.md`, `feature-navigation.xml`, `record-index.ts`, `check_source_feature_navigation_phase3` exist |
| 298, 299 | context-tier SDD and `check_context_tier_manifest_phase4` exist |
| 300-303 | evidence-capsule SDD, template, `check_evidence_capsule_standard_phase5`, `lazy-evidence-capsule` in `capabilities.json` exist |
| 643, 644 | `pi-agent-package.md`, README macOS/Linux dependency lines; `install.sh` `require_command git` (lines 122-182) |

After batch 3 every legacy-schema candidate has a verdict (35 candidates remain listed by shape: 33 KEEP + the 2 superseded ids are retired). Next: the 25 missing-path rows (FIX / ADD / SUPERSEDE).

### Batch 4 (user "추천대로 진행해줘", 2026-11-14, applied as proposed) — 25 missing-path warnings on 21 active rows

| Group | Lines | Finding | Verdict |
|---|---|---|---|
| A anchor | 714, 718, 728, 729, 730, 731, 759, 760, 765 | `links[].target` is `file#symbol`; the file AND the symbol exist. `graph-hygiene.ts extractPaths` checks the whole string incl. `#symbol` as a path (false positive) | KEEP rows; fix `graph-hygiene.ts` to strip a `#anchor` before the existence check (+ self-test) |
| B command | 648, 649 | `evidence[].path` holds a CLI command (`lazy pi install --dry-run ...`, `lazy agent activate ...`); `pi-package.ts` (install --local/--global) and `agent-activate.ts` (.pi/.omp APPEND_SYSTEM.md) exist | CONVERT: same fact, evidence as `{type: command, command, path: <script>}` + same-id supersede marker |
| C jcode | 694, 695, 697, 699, 700, 703, 706, 708, 713 | links to `jcode-adapter.ts`, `jcode-package.ts`, `check-agent-model-routing.py` — removed by ADR 0050; `tests/jcode-agent-adapter.md` and `tests/jcode-typed-review-routing.md` are `retired-history`; `check_jcode_agent_adapter` no longer in self-test | SUPERSEDE (reason: ADR 0050 Pi/OMP-only runtime removed the Jcode adapter) |
| D artifact | 739 | `evidence[].path` = `.pi-subagents/artifacts/7bd36fb6_reviewer_0_output.md`, a transient reviewer artifact never kept in the repo; the row object (`.lazy-harness/evidence/dedicated-reader-runtime-v1-20260906.md`) and other evidence remain | CONVERT: keep the review quote with a non-path ref (`pi-subagents reviewer 7bd36fb6, artifact not retained`) |

Note: 24 `kg_jcode*` ids exist; only the 9 above point at removed paths. The other jcode rows are outside this batch (no path issue) and stay for a later per-row review.

Applied: lazy-harness PR #66 (`graph-hygiene.ts` checks the file part of `file#symbol`; group A false positives gone). Graph rows: CONVERT 648 → `kg_pi_omp_global_bootstrap_default_20260623_v2`, 649 → `kg_pi_omp_project_activation_command_20260623_v2`, 739 → `kg_reader_adversarial_static_closure_20260907_v2` (each old id gets a same-id supersede marker); SUPERSEDE the 9 Jcode adapter rows citing ADR 0050. Result: missing-path warnings 25 → 0 in the source checkout, duplicate ids 0, superseded trails 14.

## Remaining (not in this migration)

- 33 KEEP legacy-shape rows keep appearing as shape-only candidates (by design; shape alone is not a reason to churn).
- 15 other `kg_jcode*` rows without path problems: per-row review later.
- 107 record-body jcode mentions: manual per-case body review (detection only).
