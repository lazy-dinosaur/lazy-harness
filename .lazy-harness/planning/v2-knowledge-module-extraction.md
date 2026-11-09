# Planning — V2 knowledge module extraction to its own repository

## Rule digest

- Status: active
- Layer: Planning
- Scope: host-project
- Confidence: medium
- Aliases:
  - 지식 모듈 분리
  - lazy-harness-knowledge
- Applies when:
  - moving the V2 knowledge module out of `experiments/v2-knowledge-module-runner-01/` into its own repository
  - managing knowledge-module work through issues and PRs
- Must:
  - move only source, tests and the fixtures those tests need; keep records and evidence in lazy-harness `.lazy-harness/`
  - keep the whole module repository pi-fabric-free (no pi-fabric in any package.json); the module owns its port contracts and conformance tests with fakes, and the pi-fabric implementation lives in lazy-harness (composition layer), which alone pins pi-fabric
  - keep each migration step's own tests green before the next step
  - show the repository/issue drafts to the user before creating anything on GitHub
- Must not:
  - commit experiment result data (run outputs, raw model responses, DB dumps, `.local/**`)
  - force-add the ignored experiment tree
- Related records:
  - main root `.lazy-harness/ssot/project-identity.md` (2026-11-07 correction — modules live in separate repositories)
  - `.lazy-harness/planning/v2-stagewise-verification-plan.md`
  - `.lazy-harness/domain/v2-knowledge-forms.md`
  - `.lazy-harness/spec/v2-knowledge-ddd-structure.md`
  - `.lazy-harness/ssot/paid-run-cash-caps.md`

## Purpose and confirmation

...zy-dinosaur/lazy-harness-monitoring`: umbrella issue #1 with phases, PR #2 `Refs #1` with Summary / Decisions / Verification). "좋아 그렇게 제대로 진행해줘" accepted the proposed path with the recommended choices: ~~private repository~~ → corrected to a **public repository** (host-derived test sources stay out; neutral/synthetic fixtures only) and **start the extraction now**, moving the remaining stage verification into the new repository's issues. Creating the GitHub repository and issues still waits for the user to ...

## Repository and umbrella issue (created 2026-11-07, user "좋아 진행해줘 얼른")

- Repository: https://github.com/lazy-dinosaur/lazy-harness-knowledge (auto-initialized; created private, switched to **public** the same day on user correction "비공개 말고 오픈으로 해줘야지" — host-derived sources S002/S003/R01 are never committed there and copied fixtures must be neutral/synthetic; real-host measurement stays in lazy-harness).
- Umbrella issue #1: https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/1 — phases P0–P5 as drafted below (P4 = module port contracts + fake conformance tests; pi-fabric implementation is lazy-harness work).
- Local clone: `/home/lazydino/dev/lazy-harness-knowledge` (default branch `master`; repo-local git identity copied from lazy-harness commits). P0 draft PR (branch `p0-structure`, commit `5fecc11`: README layers/boundaries, MIGRATION.md order, .gitignore keeping result data out): https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/2

## P0 inventory (read-only, cost 0)

Python import closure from `scale-04/place_write.py`, `stagewise.py`, `active_worker.py`, `pipeline.py` and the 8 green offline test files, resolved over the runner root, `scale-04/`, `subject-criteria-01/`, `fragmenter/` (AST, `/tmp/lh-closure.py`):

- 113 modules, about 1.5 MB: runner root 72, `scale-04/` 38, `subject-criteria-01/` 2, `fragmenter/` 1.
- Non-Python assets referenced: `scale-04/writer_host.mjs`, `active_worker_host.mjs`, `migrations/0001_knowledge_init.sql`, `fragmenter/prompt-v3.md`, `scale-04/plan.json` (320K), `scale-04/baselines-64.json`, `scale-04/restore-report.json`, `capture-01/s1b-claims-flat.json` (540K), `scale-01/records.json` (132K), `read-01/questions.json`, `subject-criteria-01/results2.json`.
- Open P0 questions (to settle in P0, not guessed): which of the referenced JSON files are test fixtures versus experiment results (results stay out); whether history-specific modules pulled into the closure (`task314_*`, `task316_*`, `task317_*`, `task318_*`) are still needed by the product path or only by old recovery tests; the roughly 38 pre-existing stale offline failures recorded in the stage plan; `scale-04/` is currently gitignored so its code history is not in git.

## Target layout (same shape as monitoring)

| Path | Owns | From |
|---|---|---|
| `packages/core` | placement and judgement engine, criteria, store contracts | `scale-04/place_write*.py`, `ddd_criterion.py`, `stagewise.py` core parts, root `store*.py`, `knowledge_forms.py`, `domain_router.py`, `subject_*`, … (exact list from the P0 closure) |
| `hosts/pi` | Pi model transport only | `scale-04/writer_host.mjs`, `active_worker_host.mjs`, `active_worker_transport.py`, `writer_transport.py` |
| (none in the module repo) | pi-fabric implementation of the module ports lives in lazy-harness, not here | — |
| `packages/eval` | stage verification, probes, calibration | `stagewise.py` runner parts, `calibrate*.py`, probes under `.local/stagewise/*_probe*.py` (code only) |
| `migrations`, `deploy` | DB schema, deployment | same folders |

Python is the module's language; the toolchain differs from the TypeScript monitoring repo.

## Migration order (each step keeps its own tests green)

1. P0 — create the private repository, settle the inventory questions, copy `packages/core` with its offline tests; the 8 green bundles stay green.
2. `hosts/pi` transport and its offline tests.
3. `packages/eval` (stage runner and probes, code only; run outputs stay in lazy-harness `.local`).
4. lazy-harness keeps a thin consumer; the experiment folder stops being the source of truth.

## Umbrella issue #1 draft

Title: `[Knowledge] 실사용 신뢰도 확보: 이전·기준선 → 단계별 검증 → 정리 역할 → Fabric 연결 → 실사용 수용`

- P0 이전과 기준선: 저장소 구조, 코드 목록, 초록 시험 통과, 기존 stale 실패 분류.
- P1 남은 단계별 검증: run30 분석(S003 HOLD 13/33, R01 13/32), 주어 단계 점검(`흐름`·`미리보기` 같은 일반어 주어), 포함 .3~.7 애매 구간.
- P2 이름 짓기 흔들림: `Onboarding`/`온보딩` 언어·이름 변동, 포괄 이름 제안.
- P3 정리 역할: 합치기·나누기·위 층 묶음 저장(첫 사례 `휴가` 갈라짐, `환자관리`↔`고객`).
- P4 모듈 포트 계약 확정 + 가짜 구현 적합성 시험(여기) / pi-fabric 구현은 lazy-harness 쪽 작업.
- P5 실사용 수용 기준과 측정(비용 한도는 lazy-harness SSOT `paid-run-cash-caps.md`).

PRs reference `Refs #1` and do not close it before P5.

## Discovery capture / Rule placement

- Scope transient-plan for the step plan and drafts; the durable boundaries (separate repositories, Fabric-free core, issue/PR management, no committed experiment results) are in the main root `project-identity.md` SSOT.
