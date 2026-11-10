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

## P0 findings (2026-11-07, read-only, cost 0)

Recorded in the new repository's `MIGRATION.md` (commit 7b63eba):

   **P0 findings (read-only, 2026-11-07):**
   - History chain: `source_role_contract.py` imports `ExecutionReceipt` from `task314_execution.py`, which pulls 8 history
     recovery modules (`task314_*`, `task316_*`, `task317_*`, `task318_*`) into the product closure through
     `pipeline → active_worker → writer_worker → source_context_policy → source_anchor_proof → source_role_contract`.
     `task314_execution.py` also hard-codes `.local/g16-task314-D-execution-private`. Plan: move `ExecutionReceipt` into a
     neutral core module in this repository and leave the history modules in lazy-harness.
   - Host names: `medivance-g16-scale04-*` host/container ids in `local_db.py`, `prepare.py`, `pipeline.py` and
     `test_placement_decisions_offline.py`; an absolute `/home/lazydino` path in `pipeline.py`. Plan: neutral configurable
     defaults; no host name or user path in this repository.
   - Data files: product code reads only the run state `state/plan.json` at runtime; the asset `scale-04/plan.json`
     (records, questions, caps, estimates) and `prepare.py`'s inputs (`capture-01/s1b-claims-flat.json`,
     `scale-01/records.json`, `read-01/questions.json`, `baselines-64.json`, `restore-report.json`, `fragmenter/prompt-v3.md`)
     are experiment inputs/results built from host documents — none is copied. `subject-criteria-01/results2.json` (read by
     `test_placement_decisions_offline.py`) is historical judgement output — replaced by a synthetic fixture.
   - Offline test baseline in the source folder (47 files): 41 green; failing — `test_feature_subjects` 1,
     `test_hierarchy` 1, `test_jev_state_choice` 3 (`('jev','selection') != ('jev','placement')` wire label), `test_pilot_repairs` 1,
     `test_split_ground` 1; `test_extraction_provenance` is a standalone (`env -i`) test that does not collect under pytest.
     These are carried as known failures, each to be fixed or dropped with a reason, not copied as silently failing.


## Step 2 — packages/core moved (2026-11-07, user "진행해줘 제대로")

- PR #3 (draft, stacked on #2, branch `core-migration`): 95 source modules + 10 test files + `migrations/` under `packages/core` of `lazy-dinosaur/lazy-harness-knowledge`; the g16 source folder was not modified.
- Changes while moving: removed the history `ExecutionReceipt` dispatch in `source_role_contract.verified` (history modules `task314_*`…`task318_*` stay in lazy-harness); host/container ids → `knowledge-local`; worker-root guard opt-in via `LH_KNOWLEDGE_WORKER_ROOT`; user paths removed from SQL comments; `migrations/*.sha256` (lazy-harness DB application evidence) not shipped; `templates.py` schema path and the plan code-hash key follow the new layout.
- Public-repository neutralization: the host's confirmed ten-area catalog became a neutral example list; host phrases in test sentences replaced (`AI응대`→`AI상담`, `예약관리`→`주문관리`, `맥락 검색`→`문서 검색`, `예약시트`→`일정표`, `공급단위`→`포장단위`, hospital examples → customer examples); the host-derived calibration gold (`compare.py`, `compare2.py`, `results2.json`) and the host-phrase leak guard test stay in lazy-harness (the guard lists host phrases, so lazy-harness owns it and runs it over the module checkout). Generic words (예약, 채팅, 고객, …) remain as neutral examples.
- Result: `python3 -m pytest -q packages/core/tests` → 150 passed, 2 skipped (need experiment inputs → `packages/eval` with synthetic fixtures), 1 expected failure (source-folder failure `KeyError 'judgement_body'`).
- Residual resolved (user "추천대로 해줘", option A): history of `p0-structure` and `core-migration` was rewritten with `git filter-repo --replace-text` (only the MIGRATION.md P0-findings text: host id prefix, user path, lazy-harness-local directory) and force-pushed; new heads `13362b1` (p0-structure) and `198981e` (core-migration); `git log -S` finds none of those strings on either branch, tests unchanged (150 passed, 2 skipped, 1 xfailed). GitHub may keep the old unreferenced commits by SHA until its own cleanup.
- Follow-up: filter-repo also rewrote the initial commit (GitHub-signed), so both branches lost their merge base with `master` and PR #2 closed automatically and could not be reopened. Both branches were rebased onto `origin/master` (same tree) and force-pushed again: `p0-structure` `2ac9ce6`, `core-migration` `86207a0`; P0 structure PR re-opened as #4 (draft), #2 and #3 commented; host strings still absent; tests unchanged.

## Step 3 — hosts/pi split (2026-11-07, user "좋아 쭉 진행해줘")

- https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/5 (draft, stacked on PR #3, branch `hosts-pi`, commit `42226cc`): `writer_host.mjs`, `active_worker_host.mjs`, `writer_transport.py`, `active_worker_transport.py` moved to `hosts/pi/src`; the core finds them only at runtime by module name (`packages/core/src/host_defaults.py`, explicit `HostUnavailable`) or via injected `writer_factory`/`worker_factory`; dependency direction host → core only. Core tests keep a documented test-only path to `hosts/pi/src` (they drive the adapter with injected fakes) until the port contract (issue #1 P4).
- Node replay test (`test_active_worker_host_offline.mjs`) runs through `hosts/pi/tests/test_node_hosts.py` against the installed Pi runtime with Python-built packets (skipped without Pi); the writer replay test is skipped because its capture producer (`caller-capture.json`) was not found in the source folder. Core tests install process-wide offline guards, so `run-tests.sh` runs each package in its own process.
- Result: core 150 passed / 2 skipped / 1 xfailed; hosts/pi 1 passed / 1 skipped.

## Step 4 — packages/eval split, designed as sub-issue #6 (2026-11-07, user "추천대로 진행해줘")

- Sub-issue https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/6 (linked under #1): the split is a structural change, not a move. Findings (AST): `prepare.py` mixes run-scope configuration with experiment-input preparation; `pipeline.py` (967 lines, 29 functions) is used as a library by 7 core modules through 11 functions (`absorbed_unit`, `adapters`, `checked_facts`, `disposition`, `generation_packet`, `generation_report`, `generation_task`, `maintain`, `packet_model`, `readback`, `source_home`) while also holding experiment orchestration/CLI; `place_write_absorb` uses `precompute.assert_completed`, `area_catalog` uses `prepare.inputs`; `scope_home` creates run state inside the source folder.
- Order: (1) run scopes → `scopes.py` — done, PR #7 (branch `eval-scopes`, `e6e7eb1`, stacked on #5, behaviour unchanged, `prepare` re-exports); (2) move the 11 core-used functions out of `pipeline.py`; (3) cut core → `precompute`/`prepare.inputs`; (4) move experiment modules to `packages/eval` (eval → core only); (5) configurable run-state home (default `.state/`, gitignored) and experiment inputs supplied from outside the repository; (6) revive the 2 skipped tests with synthetic fixtures. Each step keeps `./run-tests.sh` green.

- Step 4.2 (user "좋아 계속"): PR #8 (branch `eval-pipeline-core`, `df34a79`, stacked on #7) moved the core-used closure of `pipeline.py` (20 names: the 10 functions core modules call plus what they pull in) into core module `generation.py` (374 lines; `pipeline.py` 967→643 lines keeps orchestration/CLI and re-imports the moved names). The 7 core modules now use `generation`; tests patch the name where it is actually looked up (`generation`, plus `pipeline` where its remaining orchestration calls a re-imported name). Tests unchanged (core 150/2 skipped/1 xfailed; hosts/pi 1/1 skipped). Remaining core → experiment edges for step 3: `generation`→`local_db` (`HOST`, `database`), `place_write_absorb`→`precompute`, `area_catalog`→`prepare.inputs`. Issue #6 checklist updated.

- Step 4.3 (user "계속"): PR #9 (`eval-core-edges`, `671dc45`) cut the last three core → experiment imports — host id → `scopes.LOCAL_HOST` (`local_db` reuses it; `database` was unused), embedding `precompute` classified as core write path (takes `parse_model` from `generation`), `area_catalog.draft` receives its document list from the experiment caller. AST: 0 core → experiment imports.
- Step 4.4: PR #10 (`eval-move`, `0a8e240`) moved `prepare`, `pipeline`, `reembed`, `calibrate`, `calibration_evidence`, `report`, `area_report`, `fresh`, `run_paid_pilot`, `local_db` to `packages/eval/src`; `packages/core/tests/test_boundaries.py` enforces core ↛ eval/host, host ↛ eval, and no pi-fabric anywhere. Six core test files exercise both core and the runner in one file, so they stay in core with a documented test-only eval path (moving whole files would break helpers other core tests import); per-test split added to #6 as step 7. Tests: core 153 passed / 2 skipped / 1 xfailed, hosts/pi 1/1 skipped, eval 1 passed. Remaining #6: step 5 configurable run-state home and outside inputs, step 6 revive 2 skipped tests with synthetic fixtures, step 7 split mixed test files.

- Step 4.5 (user "계속"): PR #11 (`eval-state-home`, `70b537d`, stacked on #10): run state no longer lives in the source tree — `safety.STATE_HOME` defaults to the gitignored `<repo>/.state` (`LH_KNOWLEDGE_STATE_HOME` overrides; run lock there too); the six modules that used `HERE` as the run home (`generation`, `scopes`, `pipeline`, `local_db`, `report`, `run_paid_pilot`) import `STATE_HOME as HERE` (attribute name kept for callers/test patches). Experiment inputs are read only through `safety.inputs_home()` = `LH_KNOWLEDGE_INPUTS` (unset → explicit error); the code directory is used only for source hashing. New `test_state_home.py` (3 tests). Tests: core 156 / 2 skipped / 1 xfailed, hosts/pi 1 / 1 skipped, eval 1. Remaining #6: step 6 (revive 2 skipped tests with synthetic fixtures), step 7 (split mixed test files).

- Step 4.6 (user "계속"): PR #12 (`eval-synthetic-inputs`, `2303424`, stacked on #11): host-corpus invariants moved out of code into the inputs folder's `manifest.json` (`expected` counts, `excluded_questions`, `pilot_ten`); `area_catalog.PILOT_TEN` removed from the core; `prepare`'s plan code-hash list now covers only files that exist (core/eval/host sources + migrations; keys stay `RUNNER`-relative so `verify_plan` is unchanged); neutral synthetic inputs in `packages/eval/tests/fixtures/inputs` revive both skipped tests, so the step-5 input paths now run end to end through `prepare.prepare`. Tests: core 159 passed / 0 skipped / 1 xfailed, hosts/pi 1 / 1 skipped, eval 1. Remaining limit: the `pipeline` run phases still run in tests with `HERE` patched to temp folders. Remaining #6: step 7 (split mixed test files).
- Host manifest needed when the experiment runs from the new repository (host data, so it stays in lazy-harness, e.g. beside the g16 inputs): `expected` = {records: 598, questions: 64, pilot_records: 55, ten_records: 10}, `excluded_questions` = R10, R15, R32, R49, R55, X-R32-R33, `pilot_ten` = R11, R21, R08, R12, R20, R03, R13, R22, R36, R05 (values from the former code constants).

- Step 4.7 (user "계속"): PR #13 (`eval-split-tests`, `ab16138`, stacked on #12) split the six mixed test files per test case — 23 experiment-runner cases (incl. the known xfail) → `packages/eval/tests/*_eval_offline.py` reusing the core case setUp/helpers (no double collection; the runner's own `HERE` patched only where needed); process-wide offline guards → `packages/core/tests/offline_guard.py` (importing `test_offline` used to drag the runner in); synthetic-input helper → `packages/eval/tests/eval_fixtures.py`; core tests patch `generation.HERE` instead of the runner's. Core `conftest.py` no longer adds `packages/eval`; `test_boundaries.py` also checks core tests import no eval module. Tests: core 138 passed, hosts/pi 1 passed / 1 skipped, eval 23 passed / 1 xfailed (total = before + 1 new boundary test). Issue #6 steps 1–7 all done (PRs #7–#13, all draft, not merged).

## Merge (2026-11-07, user "추천대로 가줘")

- Pre-merge review on a clean worktree of the top branch: tests green, no host strings, but four run-state files (`packages/core/src/state/*`, synthetic test outputs written when `generation.HERE` still pointed at `src`, committed by `git add -A` in `df34a79`) were tracked; removed in `9889f84` with ignore rules `packages/*/src/state/` and `packages/*/tests/state/`; tests no longer write there.
- PRs merged bottom-up into `master` with merge commits, retargeting each base to `master` first: #4, #3, #5, #7, #8, #9, #10, #11, #12, #13 → `master` `d60e137`; 0 open PRs. Clean-worktree check of `master`: core 138 passed, hosts/pi 1 passed / 1 skipped, eval 23 passed / 1 xfailed; no host strings; no tracked state files. Issue #6 closed (completed); issue #1 P0 checked with a summary comment. Feature branches kept (not deleted). The intermediate merge history still contains the removed synthetic state files (neutral test data).
- Next options: P1 (remaining stage verification from the new repository; needs the host manifest and inputs outside the repository), P4 (port contracts), or the thin lazy-harness consumer.

## P4 — port contracts (2026-11-07, user "좋아 쭉 진해앻줘")

- Chosen next because it is cost-free and unblocks both the thin lazy-harness consumer and the removal of the core tests' test-only `hosts/pi` path; P1 needs paid runs and a separate approval. Sub-issue https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/14 (under #1): (1) `ports.py` contracts + conformance tests, (2) remove the core tests' test-only hosts/pi path, (3) behaviour-level conformance (call writer/worker through fake transports, check results and `paid` charging), (4) decide whether the default Jev judgement implementation (`active_judgements`, direct HTTP) moves to a host so the composition layer can supply judgement.
- Step 1: PR #15 (branch `p4-port-contracts`, `f6496c3`, base `master`): `packages/core/src/ports.py` defines `model`, `encode`, `choose`, `ask`, `writer`/`worker` (`RolePort`) and the host factories, plus `check_choice`, `check_ask`, `check_vectors`, `check_role_result`, `conforms`; `place_write.probabilities`/`score` now call the shared checks (same rules and messages). Tests: core 144 (6 new contract tests), hosts/pi 3 passed / 1 skipped (2 new Pi factory conformance tests), eval 23 / 1 xfailed. Limit: Pi factory conformance is shape-level (`RolePort` callable) only — behaviour-level is step 3.

- P4 step 2 (user "계속"): PR #16 (`p4-core-tests-no-host`, `4498328`, stacked on #15) moved the three core tests that drive `active_worker_transport.make_worker` to `hosts/pi/tests/test_active_worker_adapter_offline.py`; core `conftest.py` no longer adds `hosts/pi/src`; `test_boundaries.py` also checks core tests import no host module. hosts/pi tests now use core test helpers (incl. the process-wide offline guard), so `run-tests.sh` runs the Node replay test in its own process. Tests: core 142, hosts/pi 5 + Node 1 / 1 skipped, eval 23 / 1 xfailed.
- P4 step 3: https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/17 (`p4-behaviour-conformance`, stacked on #16) adds the core-owned behaviour kit `packages/core/src/port_conformance.py` — any writer/worker implementation supplies a `make_port(paid, respond)` shim and must pass: parsed dict result with a `done` ledger row, no physical request before the ledger reservation, and a failed (uncertain) request never re-sent. The Pi `make_writer` (write/rewrite) and `make_worker` (all 6 roles) pass it; three kit self-tests prove it catches send-before-accounting and replay. The composition layer (lazy-harness, pi-fabric) can run the same kit. Tests: core 145, hosts/pi 7 + Node 1 / 1 skipped, eval 23 / 1 xfailed. Remaining #14 step 4 is a decision (where the default Jev judgement implementation lives).

- P4 step 4 (user "추천대로 가줘", option A — move the default Jev judgement implementation to a host): https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/18 (`p4-judgement-host`, stacked on #17). The six core places that performed the Jev HTTP exchange (`active_judgements.wire`, `judge_jev.make_jev_judge`, `digest_driver._jev_judge`, `worker_tools.make_ask`, `capture_audit.request_answers`/`make_judge`, `runner` CLI send) now only build the `Request` and call `host_defaults.judgement_http()` at call time: a transport installed by the composition layer (`host_defaults.install_judgement_http(send)`, urlopen shape) > the new host `hosts/jev` (`jev_http.send`) > `HostUnavailable`. Explicit `http=` injection still works. `ports.py` documents the judgement transport; `test_boundaries.py` checks those modules contain no `urlopen` and the core imports no `hosts/jev` module. Tests: core 146, hosts/pi 7 + Node 1 / 1 skipped, hosts/jev 3, eval 23 / 1 xfailed. Remaining: embedding HTTP in `embed.py` (encode port default) is still core network I/O — added to #14 as step 5.

- P4 step 5 (user "계속"): https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/19 (`p4-embedding-host`, stacked on #18): the local E5 service exchange (`embed._encode`) and the remote provider exchange (`embedding_transport.send`, httpx post + in-envelope rate-limit signal) moved to the new host `hosts/embed` (`embed_http.send`, `embed_http.remote_post`); the core builds requests and keeps validation (model echo, 1024-dim shape); `host_defaults.install_embedding_transport(local=, remote=)` lets the composition layer supply its own. `test_boundaries.py` now checks the core source has no network I/O at all (`urlopen(`, `AsyncClient(`, `client.post(`). `embedding_transport.retryable` still imports httpx lazily to classify exceptions (no I/O). Tests: core 147, hosts/pi 7 + Node 1 / 1 skipped, hosts/jev 3, hosts/embed 3, eval 23 / 1 xfailed. The real httpx path of `remote_post` is not exercised offline. Issue #14 steps 1–5 done (PRs #15–#19, draft). README/MIGRATION updated (host list, pi-fabric wording).

- P4 merge (user "추천대로 진행해줘"): pre-merge review of the top branch on a clean worktree — all suites green, no host strings, no tracked state/result files, nothing left untracked after tests. PRs #15–#19 merged bottom-up into `master` with merge commits (each base retargeted to `master` first) → `master` `b3fb737`; 0 open PRs. Clean-worktree check of `master`: core 147, hosts/pi 7 + Node 1 / 1 skipped, hosts/jev 3, hosts/embed 3, eval 23 / 1 xfailed. Issue #14 closed (completed); issue #1 P4 checked with a summary comment. Remaining phases of #1: P1 (stage re-measurement, paid), P2 (naming), P3 (organizing role), P5 (production acceptance); plus the thin lazy-harness consumer (orchestration-layer port implementations, checked with `port_conformance`).

## P2 — naming instability analysis (2026-11-07, user "좋아 쭉 진행해줘", cost 0)

- Sub-issue https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/20 (under #1). Data: run28–30 stage-2 reports (g16 `.local`), 45 domain-name proposals: 42 Korean, 3 English (`Onboarding` ×3, one created in run30 although the catalog is all-Korean). Same concept, many names inside one run: R01 activation/installation → `온보딩` ×5, `Onboarding` ×3, `단말관리` ×3, `기기관리` ×2, `병원단말관리`, `단말운영`, `설치`; S003 patient context → `환자관리` ×9 (created once), `진료` ×4, `진료운영` ×3.
- Existing but unused remedy: `Ports.area_naming_context` (Task363-N opt-in, never live-proven) gives the naming worker `catalog_names` and holds a new area whose script differs from a single-script catalog (`area_language_error` → `E_AREA_LANGUAGE`); live runs had it off, so the naming packet never saw existing names.
- Decision pending with the user (option gate): (A) turn the opt-in on by default and, instead of holding on a language mismatch, re-ask naming once with the catalog language; (B) turn it on as is (mismatch → HOLD); (C) other. Either way the real effect needs a paid re-measurement (P1).

- P2 decision A (user "추천대로 해보자 그러면 우선"): https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/21 (branch `p2-naming-language`, `00173f4` + `c0125ff`, base `master`). `Ports.area_naming_context` defaults to True, so domain naming always gets `catalog_names`; on `E_AREA_LANGUAGE` the controller re-asks `domain-name` once with `language_feedback` (worker packet accepts it only together with `catalog_names`; prompt tells the worker to rename in the catalog script) and holds only if the second name is still the wrong script (trace `language_retry` {first, error, second}). Prompt version `active-worker-prompt/8` in core and the Pi host (Node replay still passes). Tests: new `test_naming_language_offline.py` (3: default on with catalog names, wrong script re-asked once, still wrong → hold); two closed-key assertions now include `catalog_names`; one eval ambiguity case keeps naming-language checks off because its shared fixture catalog name is English. Suites: core 150, hosts/pi 7 + Node 1 / 1 skipped, hosts/jev 3, hosts/embed 3, eval 23 / 1 xfailed. Real effect on English names / name spread is unmeasured until P1. Note: live runs use the g16 experiment folder, not this repository, so P1 must run from the new repository (host manifest + inputs outside it).

- PR #21 merged (user "추천대로 해줘") after a clean-worktree review (all suites green, no host strings, no tracked state) → `master` `178f72b`.
- Where the work stands (answer to "새로운 저장소에서 우리 작업하던 상황까지 가고 있는 거지?"): the module **code** in the new repository is at or past the g16 state (all rules up to Task390 were in place before the copy; P2 adds naming changes). The **live stage runner** is not: paid runs still go through the g16 experiment-local harness `.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/roles11.py` + `role_bridge.mjs`, which import code from `experiments/v2-knowledge-module-runner-01/scale-04/` (old copy, without P2/P4 changes), use the g16 ledger/caps, the local DB and the source documents in `scale-04/v1`. To resume stage verification (P1) from the new repository, needed: (1) an inputs folder outside the repository with the host `manifest.json` (values recorded above), source documents (`v1`) and the stage-1 approved copies; (2) a runner that drives the new repository's `packages/eval` (port the roles11 accounting/caps/dry-run flow or point it at the new code); (3) the paid-run ledger and cash caps continued from the g16 SSOT; (4) a dry run before any paid call.

## P1 — stage runner in the new repository (2026-11-07, user "추천대로 해줘 우선", option A)

- The g16 runner is an experiment-local inheritance chain (`roles04`→`06`→`07`→`08`→`09`→`11` + `repair`, `coverage`; 2,136 lines) with hard-coded host scopes, budgets and ledger history, so it is not copied; its safety behaviour is re-implemented generically. Sub-issue https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/22 (under #1): (1) runner, (2) inputs folder outside the repository + dry run with the real configuration, (3) paid re-measurement after the user's cost approval (S003 stage 2 first), (4) review what the old runner had that the new one lacks (identical-request result reuse, ledger continuation, isolation channel).
- Step 1: PR #23 (branch `p1-stage-runner`, `243aea7`, base `master`): `packages/eval/src/stage_run.py` — plan check before any effect (stage, run, records, integer caps for sdk/jev_http/embedding_post/embedding_inputs, `prior_spent + run cash cap <= absolute ceiling`, paid run needs an approval reference, place needs approved extracts + base); `Broker` installs counting judgement/embedding transports via `host_defaults` and wraps writer/worker factories, checks caps and run cash (including the Jev reservation) before each attempt, charges `cost_usd` from Jev replies; dry run refuses the first provider attempt; stage 1 via `stagewise.run_extract`, stage 2 via `run_place` with the base carried record to record; outputs under `<state>/runs/<run>`. 5 offline tests. Suites: core 150, hosts/pi 7 + Node 1/1 skipped, hosts/jev 3, hosts/embed 3, eval 28 / 1 xfailed. Not yet run with the real configuration or inputs.

## Unverified ledger — draft-only, not precisely reviewed (user 2026-11-07: "모든거 초안만되고 정밀 테스트 안된것들 전부다 적어둬", then "하나씩 진행하면서 제대로 검수할꺼야 단계별로")

- Rule (user-confirmed): every item below stays marked unverified until the user reviews it stage by stage; new draft-only work is appended here and to the tracking issue https://github.com/lazy-dinosaur/lazy-harness-knowledge/issues/24 in the same turn; "tests pass" is never reported as "verified".
- PR #23 (stage runner) merged → `master` `e5fc262` before this list was written (user had approved option A).

- **Never run for real**: the new repository code has never run against real models (run28–30 used the old g16 copy); `stage_run.py` offline only, no real-config dry run yet, lacks identical-request reuse / ledger continuation / isolation channel / attempt-stop evidence / subscription limits, Jev cost read from `cost_usd` (assumed field), simplified reservation, SDK cost not counted; `hosts/jev` and `hosts/embed` (incl. the httpx `remote_post` path) only delegation-tested; the six rewired judgement sites (#18) never made a live call; default `.state` home never used by the `pipeline` run phases (tests patch `HERE`); manifest-driven `prepare` only on synthetic inputs, host manifest file not created.
- **Rules in, effect not properly measured**: placement rules Task382–390 measured only on S003/R01 (run28–30), S002 not re-measured after the last rule, upper grouping only in reports; Task389 probe gold labels were the agent's; run30 not analysed per unit; P2 naming (#20/#21, prompt /8) offline only.
- **Meaning of migration edits not reviewed**: neutralized test sentences / example area catalog (semantic equivalence unchecked); no mechanism yet for a host to supply its confirmed area list (`write_confirmed` uses the module constant); host-phrase leak guard not wired to run over the module checkout; port conformance kit exercised only against the Pi host with fake transports; `retryable` still imports httpx in core.
- **Known failures / skips**: xfail `judgement_body` KeyError; writer Node replay skipped; source-folder failures not migrated (feature_subjects, hierarchy, jev_state_choice ×3, split_ground, extraction_provenance).
- **Not built**: lazy-harness thin consumer (orchestration-layer ports + kit), P3 organizing role, CI (merges relied on local `run-tests.sh`).
- P1 step 2 (issue #22): inputs folder `/home/lazydino/dev/lazy-harness.v2-g16/.local/knowledge-inputs/` (gitignored host data: `manifest.json` with the host values, `v1/domain/{autocomplete,activation-code-taxonomy,annual-leave-deduction-policy}.md` copied with sha256 checks from `scale-04/v1`, `stage1/stage1-approved-{S003-r3,R01-r4,S002-r4}.json`, `baseline-0.json`); state home `/home/lazydino/dev/lazy-harness.v2-g16/.local/knowledge-state/` (plan `plans/p1-dry-s003.json`, place stage, S003, caps sdk 40 / jev_http 600 / embedding_post 50 / embedding_inputs 500, placeholder cash cap $0.06, prior spent 0.914855062, absolute ceiling 1.00, no approval). Real-config dry run from the new repository (`python3 -m stage_run --plan ... --dry-run`, PYTHONPATH core/eval/hosts) stopped at the first provider attempt: `DRYRUN: provider attempt refused (embedding_post)`, all counters 0, cash 0; new repository working tree stayed clean. Only the path up to the first provider attempt is verified; everything after it is still unverified (ledger #24 updated). Next (user stage-by-stage review): a paid S003 stage-2 run needs the user's cost approval within the absolute ~1.00.

- P1 step 3, first paid run of the new repository code (user "계속 진행해줘", approval 65d0b4ab): `p1-s003-paid-1`, S003 stage 2 from the r3 approved extract and `baseline-0` — 33 units, HOLD 10 (run30: 13); 12 units identical to run30, 21 changed (placed→placed 10, HOLD→placed 6, placed→HOLD 3, HOLD→HOLD reason 2). Placements: the shared autocomplete UI went into `환자관리` (created again as the only new domain) under two near-duplicate subjects `자동완성 입력` (9+1) and `자동완성` (3+1), plus `예약 / Appointment 헤더 검색` 4 and `예약 / 취소 예약 모달` 3+1. HOLD reasons: coverage .3–.7 ×8, short subject name ×1, overlap ×1. No `language_retry` fired and no English domain name; one umbrella candidate (`진료운영`). Accounting defect found (cost read from the wrong field, SSOT records the estimate ≈$0.037, cumulative ≈0.952); fix PR #25. Review points for the user: shared UI component placed into a business domain (`환자관리`) rather than a shared-kernel context; duplicate subjects for one component; `환자관리` vs existing `고객`.

- PR #25 merged after clean-worktree review (`master` `57d393a`). Review point A traced (read-only): `환자관리` was created by the FIRST S003 unit (index 0, target `autocomplete fetch`, "debounce every autocomplete fetch (default 300ms)") — the domain-name worker named the consuming business screen's context instead of the shared component's own context, even though the prompt asks for a shared-kernel name and `catalog_names` was present. Nothing stopped it: coverage max `고객` .25 (<.3), overlap max `고객` .39 (<.5), reverse containment below .5, domain criterion passed. Later autocomplete units then joined it by membership (≥.7): units 2 `자동완성/검색 input`, 5 `입력 필드`, 8 `autocomplete` → subject `자동완성 입력`. Note: baseline `설정` describes "자동완성 등 조직 운영 설정" yet scored coverage .17. Fix options pending the user: (A) a creation-time check asking whether the unit's owner entity is part of the proposed business or a shared component it only uses, re-asking naming once with that feedback (same pattern as the language re-ask); (B) leave creation as is and let the P3 organizer move such units later; (C) other.

- S003 review A implemented (user "추천대로 진행해줘"): https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/26 (branch `shared-component-naming`). New `DOMAIN_SHARED_COMPONENT_QUESTION` (neutral examples) asked after a new domain name is proposed: if the unit's owner is a shared feature/component the proposed business only uses (≥ .7, unmeasured threshold), `domain-name` is re-asked once with `shared_component_feedback`; the second name is checked again (admissibility, catalog language, same question) and held with `E_DOMAIN_SHARED_COMPONENT` if it still names a consuming business. On only in `production()` (`Ports.shared_component_check`, default False for hand-built ports). Prompt `active-worker-prompt/9` in core and the Pi host. One regression during the edit (the domain criterion briefly nested under the new check) was caught by the suite and fixed before commit. Tests: new `test_shared_component_naming_offline.py` (4); suites core 154, hosts/pi 7 + Node 1/1 skipped, hosts/jev 3, hosts/embed 3, eval 29/1 xfailed. Unverified (#24): real effect on S003, threshold, extra Jev calls per new domain. Budget note: a S003 re-measure costs ≈$0.037 and ≈$0.048 remains under the absolute 1.00.

- PR #26 merged after clean-worktree review (`master` `fb17d59`; user "추천대로 가줘"). The proposed S003 re-measure was NOT started: SSOT `paid-run-cash-caps` requires run cap ≥ expected spend + the largest single-call reservation (3-question Jev call 0.0347); S003 expected ≈$0.037 (+ the new shared-component question) → cap ≥ ≈$0.072, but only ≈$0.048 remains under the absolute 1.00 (cumulative ≈0.952 estimated). A $0.045 cap would stop after ≈$0.010 of spend (partial run). Decision pending with the user: raise the absolute ceiling, run a partial S003, or wait.

- S003 re-measure `p1-s003-paid-2` (approval 014aab1b, absolute raised to ≈1.10): stopped by the run cash cap after 20/33 units (measured $0.045390, accounting fix confirmed). On those 20 units HOLD 14 (`p1-s003-paid-1` 7, run30 11). The shared-component check ran on every new-domain proposal but **never reached the 0.7 re-ask threshold**: `환자관리` .52, `진료` .34/.50/.33, `프론트엔드` .31 — so no re-ask happened and no shared-kernel name appeared. The autocomplete units were instead held mainly by the catch-all guard (overlap ≥ .5 with `예약`/`진료기록`, e.g. `진료` covers `예약` .66, `진료기록` .54; umbrella candidate with no owning child) — they are no longer wrongly placed into `환자관리`, but nothing places them. Placed: `예약 / Appointment 헤더 검색` 1, `예약 / 취소 예약 모달` 4 (stable across runs), `예약 / 환자*` 1 (questionable). Review for the user: the shared-component question is too weak at .7 on real data (scores cluster .3–.5); options: lower/calibrate the threshold on recorded cases, reword the question, or leave shared UI to the P3 organizer; and the remaining 13 units.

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
