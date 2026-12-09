# Graph Legacy-Schema Migration

Status: in progress (batch 1 applied)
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

Next: batch 2 = lines 202-215 (response audit chain, phase 5/6 rule lifecycle rows), then the remaining legacy rows, then the 25 missing-path rows.
