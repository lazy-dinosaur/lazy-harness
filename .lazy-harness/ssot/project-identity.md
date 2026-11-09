# Project Identity and Working Context

Status: accepted
Layer: SSOT
Date: 2026-05-14

## Rule digest

- Status: active
- Layer: SSOT
- Scope: host-project
- Aliases:
  - 프로젝트 정체성
  - 이 repo 뭐지
  - dogfood host
  - 소유권 경계
  - upstream downstream
- Applies when:
  - user asks about this checkout's project identity, goal, source-of-truth, or ownership boundary
  - interpreting ambiguous screenshots/transcripts shown during harness tuning
  - deciding whether work belongs to the framework source vs a downstream host (Medivance/PWA/homepage)
  - choosing commit/release conventions in this repo
- Must:
  - treat this checkout as the standalone lazy-harness framework source-of-truth repo
  - interpret ambiguous evidence as lazy-harness agent/runtime behavior, not an unrelated product UI bug, unless redirected
  - classify Medivance dogfood findings (framework-general vs host-specific vs needs cross-host vs no action) before generalizing
- Must not:
  - edit downstream host (Medivance) source records or code from the V2 knowledge pipeline; SOURCE ambiguity stays a correct HOLD and is handed to the host owner
  - apply downstream Medivance commit/release-note or hospital-user-facing conventions to commits here
  - commit manual downstream host registry edits, or push/release/delete worktrees, without explicit confirmation
- Record completion:
  - user-confirmed ownership/source-of-truth corrections converge into this SSOT or a more specific SSOT
- Related records:
  - `.lazy-harness/decisions/0024-ai-first-framework-redesign.md`
  - `.lazy-harness/decisions/0032-user-correction-ownership-ssot-convergence.md`
  - `.lazy-harness/decisions/0027-standalone-source-of-truth-repository.md`
  - `.lazy-harness/decisions/0059-pi-primary-jcode-decommission.md`
## User-confirmed statement

This checkout is the standalone `lazy-harness` framework source-of-truth repo.

The primary project goal in this workspace is to build, tune, and validate the lazy-harness framework itself, including its record-first behavior, lifecycle hooks, prompts, rule grammar, and host-sync/integration assets.

When the user shows screenshots, transcripts, or short ambiguous references during this work, interpret them first as evidence about lazy-harness agent behavior and harness tuning, not as a request to fix an unrelated product UI, unless the user explicitly redirects the task.

## Scope

- Current host: `/home/lazydino/dev/lazy-harness`
- Framework product: lazy-harness
- Runtime support: Pi is stable primary; OMP is Experimental; active Jcode integration is decommissioned by ADR 0059.
- Host installs such as `/home/lazydino/dev/medivance/.lazy-harness` are downstream installed copies, not the source of truth.
- Dogfooding feedback loop: build and change the lazy-harness framework in this source checkout, sync it into downstream hosts such as `/home/lazydino/dev/medivance`, observe normal-use results there, then bring those results back here to improve the framework. Medivance telemetry is evidence for framework quality; it is not the source of truth and should not shift framework ownership away from this repo.

## Commit and downstream-tooling boundary

- This checkout is **not** the Medivance product repo. Do not apply downstream Medivance commit/release-note conventions, hospital-user-facing `User-note` language, or `Internal-only` trailer requirements to commits in this lazy-harness source repository unless the user explicitly asks for that downstream convention.
- If a runtime-local skill or overlay from a downstream host is accidentally loaded while working in `/home/lazydino/dev/lazy-harness`, treat it as non-canonical for this source repo when it conflicts with this SSOT.
- Commit messages in this source repo should describe framework behavior, tests, records, sync, hooks, or harness integration in lazy-harness terms. Downstream host phrasing such as “병원 직원 화면/동작” is out of scope for lazy-harness framework commits.

## Allowed work in this host

- Update lazy-harness framework records, prompts, hooks, scripts, specs, ADRs, SSOT, tests, and generated/reference assets.
- Add or refine rules that govern how agents discover host-specific rules from records.
- Improve Pi/OMP runtime integration when the change belongs to the framework.

## Forbidden work without explicit confirmation

- Treat a screenshot/transcript shown during harness tuning as a standalone app/UI bug and switch projects without confirming.
- Modify downstream host application behavior as if it were the framework source of truth.
- Push, release, delete worktrees, or perform irreversible host mutations without explicit user confirmation.

## Rule/documentation model

Lazy-harness uses this split:

- `AGENTS.md` = grammar: stable framework-level instructions for when/how agents search, ask, and record.
- `.lazy-harness/{domain,spec,behavior,tests,decisions,ssot}/` = vocabulary: host-specific facts, contracts, decisions, scenarios, and source-of-truth records.
- Runtime-local transport and personal workflow overlays are non-canonical; shared rules belong in `.lazy-harness` records.

Project-specific rules should normally be records, not hardcoded into the shared grammar, unless they are generic enough to apply to every lazy-harness install.

## 2026-11-04 V2 knowledge pipeline: downstream SOURCE ownership and ambiguity HOLD

Status: accepted
Confirmation: user-confirmed (Rule placement option 1, "우선 추천대로 해보자")

Operational rule:

- The V2 knowledge pipeline (`lazy-harness.v2-g16` experiments) only READS downstream host material (Medivance records under `scale-04/v1/**`, `/home/lazydino/dev/medivance` code). It never edits those records or that code.
- When SOURCE text is ambiguous (e.g. permission vs obligation, or which branch a cap governs), a HOLD is the correct outcome. The pipeline must not force admission by reinterpreting, relabelling, or silently repairing the source.
- Code may be read (read-only, path from lazy-harness records) to establish what the host actually implements; that evidence is recorded in lazy-harness planning/records, and any clarification or defect fix belongs to the host owner.
- Reason: Medivance is a downstream host that owns its domain records and implementation; editing it from this repo would mix ownership and hide genuine source ambiguity.

Case evidence (2026-11-04): Medivance `domain/annual-leave-deduction-policy.md` (S002) L26 says the missing-hireDate fallback "may" apply while L48 says it is "use[d]", and the 11-month cap sentence placement is ambiguous; `src/main/utils/annualLeave.ts#getAccruedMonthsSinceBaseline` applies no cap to the fallback, which may conflict with Labor Standards Act Art. 60(2). The NORMAL reviewer held the child twice with flipping reasons; HOLD kept; nothing in Medivance edited. Planning: `.lazy-harness/planning/lazy-harness-v2-direction-purpose.md` Task360.

Rule placement:

- Rule: V2 pipeline does not edit downstream host SOURCE; ambiguous SOURCE -> HOLD + host-owner hand-off.
- Scope: host-project (ownership boundary).
- Primary record: this SSOT.
- Why not AGENTS.md: AGENTS.md is the framework behavior entrypoint, not a host ownership store.
- Why not local notes: team/next-session must follow this boundary.
- Confirmation: user-confirmed.
- Companion decision (same gate, option 1): the paid-run cash-cap lesson first stayed transient-plan (Task352); SUPERSEDED 2026-11-04 by user-confirmed promotion after a second occurrence -> `.lazy-harness/ssot/paid-run-cash-caps.md` + policy `paid-run-cash-cap-reserve`.

User correction 2026-11-04 (V2 truth checks): "내용의 진위를 제대로 판별을 못하겠어서그래?? ... 실제 앱 코드랑 앱에 있는 v1 지식을 참고하면 되잖아". When a V2 pipeline question is about host truth (which area/subject a concept belongs to, whether a source claim is current), the agent first reads the host's own evidence read-only - the Medivance app code (`/home/lazydino/dev/medivance`) and its v1 `.lazy-harness` records - and derives the answer from that evidence; it asks the user only when code and records conflict or are silent. It still never edits Medivance. Reason: the host already encodes its ontology in code layout and v1 records; asking the user for what the host evidence answers wastes their time.

Rule placement (V2 truth checks): Rule = consult host code + v1 records before asking; Scope = host-project; Primary record = this SSOT; Why not AGENTS.md = host-specific evidence sources; Why not local notes = next sessions must follow it; Confirmation = user-corrected.

## Implementation map

- Status: `verified`
- Primary files:
  - `.lazy-harness/AGENTS.md` — shared framework grammar that requires record-first search and user-correction convergence.
  - `.lazy-harness/decisions/0024-ai-first-framework-redesign.md` — defines `AGENTS.md = grammar, record = vocabulary`.
  - `.lazy-harness/decisions/0032-user-correction-ownership-ssot-convergence.md` — requires user corrections about host role/source-of-truth to converge into records.
  - `.lazy-harness/ssot/project-identity.md` — this SSOT record.
- Key symbols:
  - `§2.5 사용자 정정 수렴 규칙` (`.lazy-harness/AGENTS.md`) — operational rule that triggered this record.
  - `AGENTS.md = Grammar` (`.lazy-harness/decisions/0024-ai-first-framework-redesign.md`) — rule/documentation split.
- Flow:
  1. User corrects the agent: current work is harness tuning and this project goal is lazy-harness framework creation.
  2. Agent records that project identity in SSOT before continuing with tuning advice.
  3. Future agents read this record before interpreting ambiguous screenshots/transcripts or project goals.
- Tests / protection:
  - `.lazy-harness/scripts/self-test.py`
  - `python3 .lazy-harness/scripts/doctor.py --profile smoke`
- Ownership boundaries:
  - Owner/upstream: `/home/lazydino/dev/lazy-harness`
  - Primary dogfooding feedback host: `/home/lazydino/dev/medivance`
  - This host may change: framework grammar, records, hooks, scripts, specs, ADRs, SSOT, tests, generated/reference assets.
  - This host must not change without explicit confirmation: downstream app behavior, releases/pushes, destructive worktree/database operations.
  - Commit/tooling boundary: downstream Medivance commit/release-note rules are not canonical in this source repo and must not introduce hospital-user-facing language into lazy-harness commits.
- Cross-layer links:
  - ADR: `.lazy-harness/decisions/0024-ai-first-framework-redesign.md`
  - ADR: `.lazy-harness/decisions/0032-user-correction-ownership-ssot-convergence.md`
  - SDD: `.lazy-harness/spec/platform/implementation-map-standard.md`
- Machine index:
  - graph ids: `kg_ssot_project_identity_lazy_harness_source`, `kg_ssot_project_identity_context_interpretation`
  - generated index key: `pending until implementation-index generator exists`

## 2026-05-31 correction — do not manually patch downstream dogfood host registries

Status: accepted
Confirmation: user-corrected

User correction:

```text
When evaluating Medivance dogfood evidence for Capability Registry gaps, the target work is to modify the lazy-harness framework source, not to commit manual registry edits inside the Medivance downstream host.
```

Operational rule:

- `/home/lazydino/dev/medivance` is dogfood evidence and an installed downstream copy.
- Do not commit direct Medivance `.lazy-harness/ssot/capabilities.json` edits as the solution to framework Capability Registry gaps unless the user explicitly asks for a downstream host patch.
- Capability gaps discovered from Medivance should be converted into source-repo framework improvements in `/home/lazydino/dev/lazy-harness`, such as better candidate detection, auto-confirmation/promotion policy, resolver coverage, CLI ergonomics, tests, or syncable framework records.
- Medivance may be used after source changes for sync-and-validate dogfooding only.

## Implementation map

- Status: `verified`
- Primary files:
  - `.lazy-harness/ssot/project-identity.md` — downstream/source ownership boundary.
  - `.lazy-harness/planning/capability-registry-implementation-plan.md` — Capability Registry evaluation and follow-up source work.
  - `/home/lazydino/dev/medivance/.lazy-harness/ssot/capabilities.json` — downstream host registry, evidence target only unless explicitly requested.
- Flow:
  1. Agent evaluates Medivance dogfood evidence.
  2. If gaps are found, agent implements or plans source lazy-harness changes in this repo.
  3. Agent syncs source to Medivance only for validation/dogfooding, not as the primary commit target.
- Tests / protection:
  - `.lazy-harness/scripts/self-test.py`
  - `python3 .lazy-harness/scripts/doctor.py --profile smoke`
  - Medivance sync/dogfood validation only after source changes.
- Cross-layer links:
  - Planning: `.lazy-harness/planning/capability-registry-implementation-plan.md`
  - ADR: `.lazy-harness/decisions/0032-user-correction-ownership-ssot-convergence.md`

## 2026-06-04 correction — framework scope is not Medivance-only

Status: accepted
Confirmation: user-corrected

User correction:

```text
lazy-harness is a framework, not a Medivance-only tool. Even when Medivance is the primary dogfood evidence source, framework decisions must not be optimized only for Medivance.
```

Operational rule:

- `/home/lazydino/dev/medivance` can be the **primary dogfood evidence host** when it has the most normal-use telemetry.
- `/home/lazydino/dev/medivance-pwa`, `/home/lazydino/dev/medivance-homepage`, and future installed hosts remain required cross-checks for portability and generic-host behavior.
- A finding from Medivance may justify a framework change only after it is classified as one of:
  1. framework-general behavior,
  2. host-specific policy that belongs in the downstream host record,
  3. dogfood-only evidence requiring more cross-host validation,
  4. no framework action.
- Do not convert Medivance-specific runtime, app, release, database, package-script, or workflow assumptions into shared lazy-harness defaults without explicit generalization evidence or user approval.
- For lifecycle compare triage, analyze Medivance as the high-volume primary signal, but include PWA compare rows and homepage/public-install smoke/D07 findings in the readiness judgement.

## Implementation map

- Status: `verified`
- Primary files:
  - `.lazy-harness/ssot/project-identity.md` — framework-vs-downstream ownership boundary and this correction.
  - `.lazy-harness/planning/lifecycle-compare-dogfood-handoff.md` — lifecycle compare inspection workflow that requires both Medivance and PWA checks while keeping Medivance primary.
  - `.lazy-harness/decisions/0027-standalone-source-of-truth-repository.md` — standalone framework source-of-truth extraction decision.
- Flow:
  1. Use Medivance telemetry to discover framework gaps because it has the most volume.
  2. Classify the gap before implementing: framework-general vs host-specific vs needs more cross-host evidence vs no action.
  3. Confirm or test portability against secondary installed hosts before promoting the change into shared framework defaults.
- Tests / protection:
  - `.lazy-harness/bin/lazy test --scope framework`
  - `.lazy-harness/bin/lazy lifecycle-parity --format=md --fail-on-mismatch`
  - downstream host smoke checks after sync/public install.
- Cross-layer links:
  - Planning: `.lazy-harness/planning/lifecycle-compare-dogfood-handoff.md`
  - ADR: `.lazy-harness/decisions/0027-standalone-source-of-truth-repository.md`

## Rule placement

- Rule: Medivance is a high-volume dogfood evidence host, not the product target or framework source of truth; framework changes must be generalized or explicitly scoped before becoming shared lazy-harness defaults.
- Scope: framework-global source-of-truth / downstream ownership boundary.
- Primary record: `.lazy-harness/ssot/project-identity.md`.
- Why not AGENTS.md: this is a source/dogfood ownership boundary, not universal grammar text for every installed host.
- Why not `.jcode`: this is shared framework source policy, not private local Jcode-only workflow.
- Confirmation: user-confirmed.

## Discovery capture

- DDD: none.
- SDD: lifecycle compare and package-health changes discovered from Medivance must be classified before becoming shared contracts.
- BDD: downstream host behavior evidence remains required for portability.
- TDD: future Medivance-derived framework changes need cross-host regression/protection when generalized.
- ADR: no new ADR yet; use option gate if a Medivance-only finding is proposed as framework-global default.
- SSOT: updated here with the framework-vs-Medivance dogfood boundary.
- Planning: dogfood triage should continue to use Medivance primary plus secondary host cross-checks.
