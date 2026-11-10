# ADR 0060 — Knowledge placement is evaluated by DDD properties and source meaning, not by expected placement

Status: accepted
Date: 2026-11-07
Layer: ADR
Related planning: `.lazy-harness/planning/v2-knowledge-module-extraction.md`, `.lazy-harness/planning/v2-stagewise-verification-plan.md`
Related SDD: `.lazy-harness/spec/v2-knowledge-ddd-structure.md`
Numbering: 0060 is this worktree's next contiguous number (doctor D03). lazy-harness main already uses 0060–0062 (and the contract session plans 0063), so this ADR is renumbered when it lands in main.

## Rule digest

- Status: active
- Layer: ADR
- Scope: host-project
- Confidence: medium
- Aliases:
  - 틀만 정한다
  - DDD 성질 평가
  - knowledge evaluation principle
- Surface terms:
  - 예상 자리와 달라도 된다
  - HOLD 감소는 품질 향상이 아니다
- Applies when:
  - judging whether a knowledge placement run, rule change or threshold change is an improvement
  - writing calibration labels, review points or acceptance criteria for the knowledge module
- Must:
  - fix only the frame (domain › subject single home, relations, explicit none/HOLD, trace) and accept a different organization than expected when it is properly organized and managed per DDD
  - judge by properties: one home per knowledge (no duplicate, no split of one concept across domains), coherent domain boundaries, stable names for the same concept, subject identity/responsibility (not name shape), stability across fixed-condition reruns, HOLD instead of a wrong placement, source meaning preserved (prohibitions, conditions, distinctions the source draws), and repairability by the organizing role (P3)
  - check meaning against the source text, not only structure
  - measure noise (fixed-condition reruns) before attributing a difference to a rule change
- Must not:
  - treat "unit X lands in domain Y" as success when Y is only the agent's expectation
  - treat a lower HOLD count as better quality
  - call a code-symbol subject name or two shared-kernel domains a violation by shape alone
  - tune thresholds on the same agent-labelled cases and report the result as accuracy

## Context

P1 paid runs (S003 paid-1..6, R01 paid-1) tuned placement rules toward the agent's expectation that shared UI must land in a shared-kernel domain; calibration labels were the agent's, and "추천대로" accepted those recommendations. The existing SDD only says a shared component bundle *may* become its own domain. The user then stated the principle: "우리는 틀만 정해두는 거고 이게 정리되는게 우리 예상과 달라도 제대로 ddd 에맞게 정리되고 관리가 잘 되기만 하면 되는거잔아". An independent review (`openai/gpt-6.1-sol`) agreed with the direction and corrected over-claims: code-symbol subjects are allowed by `ddd_criterion.py`; `디자인시스템` vs `입력환경` may be a correct boundary; meaning loss in extracted units (a `Must not:` item without its prohibition) matters more than domain names.

## Decision

Adopt the principle above as the evaluation rule for the knowledge module. Earlier "improvements" measured as HOLD reduction or expected placement are re-read as experiments, not validated quality.

## Consequences

- Next work: a source-meaning + DDD-property audit of the stored results (cost 0), fixed-condition reruns before further rule tuning (paid, budget per batch), and write → check → store → read-question evaluation on a small batch.
- The organizing role (P3) may repair coarse boundaries and provisional names, but not lost source meaning or merged distinct identities.

## Confirmation

User-confirmed: the principle statement above (2026-11-07); recording it as an ADR with an offline property check chosen via "추천대로 해줘 우선" and re-confirmed after the external review with "쭉 진행하자 그러면 이제". The property list wording is the agent's, refined by the review; the user has not reviewed each item.
