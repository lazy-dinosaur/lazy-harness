# Paid Live-Run Cash Caps

Status: accepted
Layer: SSOT
Date: 2026-11-04
Related SSOT: `.lazy-harness/ssot/project-identity.md`
Related SSOT: `.lazy-harness/ssot/rule-sources.md`
Related planning: `.lazy-harness/planning/lazy-harness-v2-direction-purpose.md`

## Rule digest

- Status: active
- Layer: SSOT
- Scope: host-project
- Aliases:
  - 현금 상한
  - 유료 실행 예산
  - paid run cash cap
  - pessimistic quote reserve
  - run budget
- Applies when:
  - proposing or freezing a cash cap, cumulative ceiling, or per-run budget for a paid live model run (SDK/Jev/embedding) in this repo's experiments
  - writing or reviewing a runner Broker `fund`/cap check that reserves a quote before an effect
- Must:
  - set each run cash cap to at least the expected spend PLUS the largest single-call pre-effect reservation of that run
  - compute a multi-question Jev call's reservation as questions-per-call x the per-question pessimistic quote (current Jev: 262144 x 0.000000042 x 1.05 = 0.011560551 per question; a 4-question call reserves about 0.046)
  - state expected spend and the reservation headroom separately when asking the user to approve a budget
  - record the real admission-stop reason (runner attempt-stop evidence) instead of guessing when a run stops before permit
  - when raising an additional-cash ceiling, raise every ledger step limit (judging/embedding/generation/maintenance) to the same approved absolute value, and report the headroom between cumulative liability and that absolute limit in the budget proposal
- Must not:
  - size a cap from the expected spend alone or from the one-question quote when the run includes multi-question calls
  - treat a cap-induced pre-permit stop as a pipeline defect or retry it without a new approved budget
- Record completion:
  - a changed quote formula, per-call question bound, or new paid lane updates this SSOT and its policy entry
- Related records:
  - `.lazy-harness/ssot/project-identity.md`
  - `.lazy-harness/planning/lazy-harness-v2-direction-purpose.md`

## User-confirmed statement

Rule placement option 1 ("추천대로 해보자 우선", 2026-11-04): promote the cash-cap lesson from a transient planning note to an operating rule, because the same budget-design error stopped live runs twice.

## Evidence

- Task352 (roles10): one-question reserve 0.011560551 + spent 0.008507652 = 0.020068 > cap 0.02 -> pre-permit stop.
- Task361 run7 and run8 (roles11): the post-registration worktime-actor Jev call bundles 3 questions -> reservation 0.034681653; spent 0.0139 + reserve > cap 0.04 (run7) and 0.0079 + reserve > cap 0.035 (run8). Confirmed by `roles11-run8/attempt-stop-000.json` ("Task354 run cash cap reached"). The Jev transport bounds a call to at most 4 questions (`ingest.Broker.exchange`), so the largest reservation is about 0.046.
- Expected spend is far smaller than the reservation (run8 actual cash 0.0079); the reservation is headroom, not a spend target.
- Task362 run9 (roles11, user-confirmed supplement 2026-11-04 "추천대로 해줘 우선은"): `attempt-stop-000.json` "step admission cap: judging"; cumulative liability 0.313505994 + quote 0.011560551 = 0.325066545 > ledger step limit 0.324963128, although the runner fund() ceiling had been raised to 0.35.

## Rule placement

- Task380 (2026-11-07, user "좋아 진행해줘" = option A, approval d58fb53f; run approval 1901977e): absolute additional-cash ceiling raised from about 0.44 to about 0.52 for the V2 stagewise stage-2 run (roles11 `stage2s003`: ceiling .445 + BASE+REMAIN .074963128 = 0.519963128; Broker raises every ledger step limit to that absolute). Run cash cap $0.12 = expected $0.07~0.09 + largest 3-question Jev reservation 0.0347; cumulative 0.394 + 0.12 = 0.514 <= 0.52.
- Task380c (2026-11-07, roles11 run23 `stage2s003c`): cap $0.06 = estimate $0.025 + one 3-question reservation 0.0347; actual spend reached $0.025684520, so the next 3-question call (0.0256845 + 0.0347 = 0.0604 > 0.06) was refused before effect (uncertain 0, liability 0.440902172). Lesson: the estimate itself is uncertain; a one-reservation margin over a tight estimate stops at the estimate. Rerun run24 (user "좋아 그렇게 진행해줘", approval 70f43c24) keeps cap $0.06 because identical judged requests are answered from the ledger/cache and only the remaining units spend; cumulative 0.441 + 0.06 = 0.501 <= 0.52.
- Task382 (2026-11-07, user "좋아 추천대로 해보자 우선", approval dc667081): absolute additional-cash ceiling raised from about 0.52 to about 0.60 (roles11 `stage2s003d`: ceiling .525 + BASE+REMAIN .074963128 = 0.599963128) to finish the S003 stage-2 remeasure after the reverse-containment fix. Run cap $0.10 = estimate about $0.045~0.06 (33 units; units after the first changed placement no longer hit the cache) + one 3-question reservation 0.0347; cumulative 0.459466492 + outside-ledger probes 0.007801248 + 0.10 = 0.567 <= 0.60. The run24 subscription SDK call 0438276881d5… (cash 0, possible-sent after native validation rejection) is carried as approved uncertainty, never resent; its unit is held.
- Task384 (2026-11-07, user "진행해줘", approval e3025389): S003 stage-2 remeasure run26 under the approved absolute ~0.60; run cap $0.083 (estimate about $0.045~0.05 + 3-question reservation 0.0347 ≈ 0.085 trimmed to fit the absolute: run25 liability 0.508549612 + outside-ledger probes 0.007801248 + 0.083 = 0.599 ≤ 0.60). If the estimate is exceeded the runner stops before effect and keeps per-unit rows.
- Task386 (2026-11-07, user "응 그렇게 해 진행해줘", approval e4f20db7): absolute additional-cash ceiling raised from about 0.60 to about 0.80 (roles11 `stage1x4`/`stage2all`: ceiling .725 + BASE+REMAIN .074963128 = 0.799963128). Chain: S002/R01 stage 1 (SDK only, cap $0.01) -> zero-flag gate -> stage 2 S003, R01, S002 with run cap $0.23 (estimate S003 ~$0.05 + R01 ~$0.06 + S002 ~$0.12 = ~$0.23; one 3-question reservation 0.0347 may stop S002 early, per-unit rows are kept). Cumulative before: 0.557013208 + outside-ledger probes 0.007801248 = 0.565; with 0.23 -> 0.795 <= 0.80.
- Task388 (2026-11-07, user "좋아 추천대로 가줘 우선은", approval dd7aa188): absolute additional-cash ceiling raised from about 0.80 to about 0.90 (roles11 `stage2sr`: ceiling .825 + BASE+REMAIN .074963128 = 0.899963128) to remeasure S003 and R01 stage 2 after the covers/uses split. Run cap $0.145 = estimate S003 ~$0.05 + R01 ~$0.06 + one 3-question reservation 0.0347; cumulative before 0.724244296 + outside-ledger probes 0.007801248 = 0.732; with 0.145 -> 0.877 <= 0.90.
- Task391 (2026-11-07, user "추천대로 진행해줘", approval 8202c089): absolute additional-cash ceiling raised from about 0.90 to about 1.00 including outside-ledger probes. roles11 `stage2sr2` ledger ceiling .9075 + BASE+REMAIN .074963128 = 0.982463128 (ledger) + outside-ledger probes 0.017537772 = 1.000000900 ≈ 1.00. Run cap $0.14: cumulative 0.834685556 + 0.017537772 = 0.852 → 0.992 ≤ 1.00. S003 first (~$0.06 with the Task390 extra question), then R01 until the run cap with the 3-question reservation 0.0347 (R01 may stop early; per-unit rows kept).
- P1 S003 stage 2 from the new repository (2026-11-07, user "계속 진행해줘" after the proposal "S003 2단계 유료 실행, 비용 상한 약 $0.06, 누적 약 0.975 ≤ 1.00", approval 65d0b4ab): first paid run of `lazy-harness-knowledge` code (stage runner `stage_run.py`, issue #22). Run cash cap $0.06 including the Jev reservation $0.0347; prior spent 0.914855062 (g16 ledger 0.897317290 + outside-ledger probes 0.017537772); absolute ceiling 1.00 unchanged (Task391). Accounting caveat (#24): the new runner charges Jev cost from each reply's `cost_usd`; local E5 embedding is not cash; SDK calls are subscription.
- P1 S003 run `p1-s003-paid-1` outcome (2026-11-07): completed; calls sdk 19, jev_http 216, embedding_post 47, embedding_inputs 63. **Actual cash unknown**: the new runner read the top-level `cost_usd` while the provider reports `usage.cost`, so it charged $0 and the $0.06 run cap was not enforced in cash (only the call caps bounded the run); raw replies were not saved, so the exact spend cannot be recomputed here. Conservative estimate from the highest earlier per-call rate (run28 $0.000162, run29 $0.000168, run30 $0.000140 per Jev call) ≈ 216 × $0.00017 = **$0.037**, charged to the cumulative as an estimate: 0.914855062 + 0.037 = **≈0.952** of the absolute 1.00 (≈$0.048 left). Defect fixed in lazy-harness-knowledge PR #25 (charge `usage.cost`, stop on unknown cost); no further paid run before that fix is reviewed and merged.
- P1 S003 re-measure (2026-11-07, user "추천대로 가줘 우선" choosing option A "절대 한도 1.00 → 1.10, S003 상한 $0.08", approval 014aab1b): absolute additional-cash ceiling raised from about 1.00 to about **1.10** (incl. outside-ledger probes and the estimated $0.037 of run `p1-s003-paid-1`). Run `p1-s003-paid-2` cap $0.08 = expected ≈$0.04 (S003 stage 2 + the new shared-component question) + the 3-question reservation 0.0347; prior spent ≈0.951855062 (estimate) → ≤ ≈1.032 ≤ 1.10. First run with the corrected `usage.cost` accounting (PR #25).
- Run `p1-s003-paid-2` outcome (2026-11-07): stopped before effect at the run cash cap after 20 of 33 S003 units ("$0.045390 + reserve $0.034700 > $0.080000"), as designed. **Measured** cash $0.045390324 from `usage.cost` (0 unknown-cost calls; PR #25 accounting works); calls sdk 19, jev_http 261, embedding_post 34, embedding_inputs 50 → ≈$0.000174 per Jev call, consistent with the $0.037 estimate for `p1-s003-paid-1`. Cumulative ≈0.951855062 + 0.045390324 = **≈0.997245** of the absolute 1.10 (≈$0.10 left). The expected ≈$0.04 for all 33 units was exceeded at 20 units (more Jev calls per unit: the new shared-component question plus more umbrella/uses checks).
- Shared-component question calibration probe (2026-11-07, user "추천대로 해줘" choosing option A "기록된 실제 사례로 질문 문구·기준값을 오프라인 소량 측정, 비용 거의 안 듦", approval d3bcd3b0): ≈33 recorded (unit, proposed-domain) pairs × 2 question variants × 2 repeats ≈ 132 one-question Jev calls through the production `make_ask` path and the stage-runner Broker; expected ≈$0.023 (≈$0.000174/call) + one-question reservation 0.011560551 → probe cap $0.036; cumulative ≈0.997245 → ≤ ≈1.033 ≤ the absolute 1.10. Labels are the agent's (shared component vs business-owned) and are reported as such.
- Shared-component calibration probe outcome: 136 one-question Jev calls, **measured** $0.009235548 (0 unknown-cost calls, no stop); cumulative ≈0.997245386 + 0.009235548 = **≈1.006481** of the absolute 1.10 (≈$0.094 left). Result file `.local/stagewise/shared-q-probe-result.json`.
- S003 full re-measure after the calibrated shared-component question (2026-11-07, user "추천대로 가줘 우선" choosing option A "PR #27 병합 후 S003 전체 재측정, 절대 한도 1.20, 상한 약 $0.09", approval 4fb99346): absolute additional-cash ceiling raised from about 1.10 to about **1.20**. Run `p1-s003-paid-3` cap $0.09 = expected ≈$0.055 (33 units at ≈$0.000174/Jev call incl. the shared-component question) + the 3-question reservation 0.0347; prior spent ≈1.006480934 (two measured runs + one estimate + probes) → ≤ ≈1.096 ≤ 1.20.
- Run `p1-s003-paid-3` outcome: stopped after 20 s on the first unit — the calibrated shared-component question fired and the `domain-name` re-ask reached the Pi host, which rejected the new `shared_component_feedback` key (`E_WORKER_INPUT`); the runner stopped as uncertain with the reservation retained (no resend). Measured cash $0.00045591 (sdk 2, jev_http 3, embedding_post 2). Cumulative ≈1.006480934 + 0.00045591 = **≈1.006937** of the absolute 1.20. Host fix: lazy-harness-knowledge https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/28. The same approval (4fb99346, cap $0.09) covers the rerun.
- Run `p1-s003-paid-4` outcome (same approval 4fb99346): stopped before effect at the run cash cap after 24 of 33 units ("$0.055497 + reserve $0.034700 > $0.090000"). Measured $0.055496952 (0 unknown-cost calls); sdk 36, jev_http 320, embedding_post 41, embedding_inputs 57 (re-asks add one naming call + one judgement each). Cumulative ≈1.006936844 + 0.055496952 = **≈1.062434** of the absolute 1.20 (≈$0.138 left). No further paid run until the user decides the next design step.
- S003 full re-measure with the second pass (2026-11-07, user "추천대로 가줘 우선" choosing option A "PR #29 병합, 절대 한도 1.20 → 1.35, 상한 $0.16으로 S003 전체를 2차 배치 켜고", approval 0157001a): absolute additional-cash ceiling raised from about 1.20 to about **1.35**. Run `p1-s003-paid-5` cap $0.16 = expected ≈$0.076 (33 units at the paid-4 rate) + ≈$0.04 (re-placing ≈18 held units once) + the 3-question reservation 0.0347 (≈$0.151, rounded up); prior spent ≈1.062433796 → ≤ ≈1.222 ≤ 1.35.
- Run `p1-s003-paid-5` outcome (approval 0157001a): **completed** all 33 units within the cap. Measured $0.096724278 (0 unknown-cost calls); sdk 70, jev_http 558, embedding_post 48, embedding_inputs 64. Cumulative ≈1.062433796 + 0.096724278 = **≈1.159158** of the absolute 1.35 (≈$0.19 left).
- S003 re-measure after the coverage-band fix (2026-11-07, user "추천대ㅗ로 진행해줘" choosing option A "PR #30 병합, S003 전체 2차 배치 재측정, 상한 $0.15, 지금 한도 안", approval f54113de): absolute ceiling unchanged at about 1.35. Run `p1-s003-paid-6` cap $0.15 = expected ≈$0.10 (paid-5 measured $0.0967 + one membership question per coverage-band case) + the 3-question reservation 0.0347 (≈$0.135, rounded up); prior spent ≈1.159158074 → ≤ ≈1.309 ≤ 1.35.
- Run `p1-s003-paid-6` outcome (approval f54113de): **completed** all 33 units within the cap. Measured $0.073545906 (0 unknown-cost calls); sdk 63, jev_http 451, embedding_post 48, embedding_inputs 64. Cumulative ≈1.159158074 + 0.073545906 = **≈1.232704** of the absolute 1.35 (≈$0.117 left).
- R01 re-measure on the new code (2026-11-07, user "추천대로가줘" choosing option A "S003 마무리, S002·R01 중 하나를 새 코드로 재측정, 남은 예산 약 $0.117로 하나만"; approval d0865e5f): R01 chosen (32 units ≈ S003's 33; S002 has 76 units ≈ $0.17 and does not fit). Absolute ceiling unchanged at about 1.35. Run `p1-r01-paid-1` cap $0.11 = expected ≈$0.075 (paid-6 S003 measured $0.0735 for 33 units) + the 3-question reservation 0.0347; prior spent ≈1.232704 → ≤ ≈1.343 ≤ 1.35.
- Run `p1-r01-paid-1` outcome (approval d0865e5f): **completed** all 32 units within the cap. Measured $0.037344846 (0 unknown-cost calls); sdk 29, jev_http 294, embedding_post 55, embedding_inputs 66. Cumulative ≈1.232703980 + 0.037344846 = **≈1.270049** of the absolute 1.35 (≈$0.08 left). The user-requested external review by `openai/gpt-6.1-sol` (2026-11-07, user "sol 로 짆ㅇ해줘 openai-codex 말고 openai/gpt-6.1 이런식일꺼야") is an agent review, not a knowledge paid run, and is outside this ledger.
- Fixed-condition repeat runs (2026-11-07, user "추천대로 가보자" choosing option A "절대 한도 1.55, S003 2회·R01 2회, 실행 상한 S003 $0.11·R01 $0.06, 차례로, 예상의 1.5배를 넘으면 중단"; approval d3ff7d0a): absolute ceiling raised from about 1.35 to about **1.55**. Fixed conditions: knowledge `f382e0c` (prompt /11), approved extracts S003 r4 / R01 r5, `baseline-0`, unit order, second pass on. Runs in order `p1-s003-rep-1` ($0.11), `p1-r01-rep-1` ($0.06), `p1-s003-rep-2` ($0.11), `p1-r01-rep-2` ($0.06) — each cap ≈1.5× the last measured spend (S003 paid-6 $0.0735, R01 paid-1 $0.0373) and ≥ expected + the 0.0347 reservation for S003 (R01: expected 0.037 + 0.0347 = 0.072 > 0.06, accepted by the user as the 1.5× stop); prior spent ≈1.270049 (incl. the paid-1 estimate) + 0.34 = ≤ ≈1.61 by caps, but the chain stops at the first run that does not complete, and the actual expected total ≈$0.22 → ≈1.49 ≤ 1.55. Each plan carries prior_spent = previous cumulative so the runner refuses any run whose cap would exceed 1.55.
- Run `p1-s003-rep-1` outcome (approval d3ff7d0a): **stopped by the run cash cap** during the second pass after all 33 first-pass units: measured $0.075455436 (0 unknown-cost, 0 uncertain calls); sdk 40, jev_http 423, embedding_post 44, embedding_inputs 60; the next call's 0.0347 reserve would have exceeded $0.11. The remaining three repeat runs were not started (driver stops at the first non-completed run). Cumulative ≈1.270048826 + 0.075455436 = **≈1.345504** of the absolute 1.55 (≈$0.20 left). The cap was sized from paid-6 (old extract); it did not fit this run.
- First-pass-only pure repeats (2026-11-07, user "추천대로 해줘" choosing option A "1차 배치만 같은 조건 2회, 회당 약 $0.08, 상한 회당 $0.12, R01 제외, 남은 예산 안"; approval 3419d2f3): absolute ceiling unchanged at about 1.55. Runs `p1-s003-first-2`, `p1-s003-first-3` (knowledge `f382e0c`, prompt /11, S003 r4, baseline-0, second pass **off**), cap $0.12 each ≥ expected ≈$0.08 (rep-1 first pass ≈$0.075) + 0.0347 reservation; prior ≈1.345504262; each plan carries the running cumulative so the runner refuses a cap beyond 1.55; expected total ≈$0.16 → ≈1.51.
- Runs `p1-s003-first-2` / `p1-s003-first-3` outcome (approval 3419d2f3): both **completed**; measured $0.055059018 (sdk 44, jev_http 328, embedding_post 46, inputs 62) and $0.069150018 (sdk 40, jev_http 389, embedding_post 45, inputs 61); 0 unknown-cost, 0 uncertain calls. Cumulative ≈1.345504262 + 0.124209036 = **≈1.469713** of the absolute 1.55 (≈$0.08 left; includes the paid-1 estimate).
- Rule: paid-run cash cap >= expected spend + largest single-call reservation (multi-question Jev = questions x per-question quote).
- Scope: host-project (this repo's paid experiment runners).
- Primary record: this SSOT; operating-rule entry `paid-run-cash-cap-reserve` in `.lazy-harness/ssot/policies.json`.
- Why not AGENTS.md: AGENTS.md is the framework behavior entrypoint, not a host cost rule store.
- Why not local notes: the next session and other runners must apply the same rule.
- Confirmation: user-confirmed.

## Implementation map

- Status: `partial` (rule recorded; runners apply it by construction, no automatic enforcement)
- Primary files:
  - `.lazy-harness/ssot/policies.json` — `paid-run-cash-cap-reserve` operating-rule entry.
  - `/home/lazydino/dev/lazy-harness.v2-g16/.local/g16-p6-minlive/unit1-local-operator-01/task306-actual-coverage-01/roles11.py` — `BUDGETS` caps, `Broker.fund` (run cash cap check), `Broker.attempt` (attempt-stop evidence).
  - `/home/lazydino/dev/lazy-harness.v2-g16/.local/g16-p6-minlive/unit1-local-operator-01/operator_control.py#Price.upper` — per-question pessimistic quote.
  - `/home/lazydino/dev/lazy-harness.v2-g16/.local/g16-p6-minlive/unit1-local-operator-01/task294-ingestion-01/ingest.py#Broker._attempt` — reservation = quote.max_cost, 4-question bound in `exchange`.
  - `/home/lazydino/dev/lazy-harness.v2-g16/.local/g16-p6-minlive/unit1-local-operator-01/task294-ingestion-01/ingest.py#Broker.__init__` — `b.Ledger(..., {judging,embedding,generation,maintenance: BASE+REMAIN+.25})` = 0.324963128 absolute per-step limit, hard-coded to the Task294 ceiling; a runner fund() ceiling alone does not raise it.
  - `.../task306-actual-coverage-01/roles11.py#Broker.__init__` — raises every ledger step limit to BASE+REMAIN+plan CEILING (Task364: 0.439963128), never lower.
- Cross-layer links:
  - Planning: `.lazy-harness/planning/lazy-harness-v2-direction-purpose.md` (Task352, Task361 run7/run8)
