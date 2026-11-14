# DDD — V2 explicit knowledge forms

## Rule digest
- Status: active
- Layer: DDD
- Scope: host-project
- Aliases:
  - 정의 지식 경로 분리
  - definition knowledge
  - source-owned API facts
- Applies when:
  - admitting explicit definition knowledge or source-owned API facts through the V2 knowledge module
  - interpreting explicit typed technical display homonyms, responsibility-versus-association relations, or documentary retrieval triggers versus business conditions
- Must:
  - distinguish a definition term from an entity owner even when both share physical identity/fragment tables
  - preserve entity DDD2 criteria for entity facts and use source-term/meaning admission for explicitly declared definitions
  - keep user-selected source-owner perspective as DATA, not admission authority, and preserve real original clauses and antecedents
  - keep area/subject identity and ownership distinct even when an explicit technical host policy permits equal display names
  - distinguish documentary loading triggers from actual governing conditions without discarding metadata, prohibitions or permissions
- Must not:
  - classify raw user text in hooks or treat a process/role as an entity merely to pass entity admission
  - invent a tool/CLI owner or promote a frozen reference into upstream production truth
- Related records:
  - `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
  - `.lazy-harness/tests/v2-active-absorption-contracts.md`
  - `.lazy-harness/planning/v2-g16-tool-enforcement-plan.md`

## Task3101-1-1 user-confirmed names, responsibilities and documentary context

The user's recommended selection explicitly confirms these three contracts (A, B/C, future-only D); ParentMain alone owns Task306 acceptance. This section supersedes only the two display-name equality guards and the previous documentary-trigger interpretation; predecessor Task308 capsules remain historical evidence, not current exceptions.

Under an explicit typed HOST policy a shared-technical/component organizing **area** and an independently SOURCE-validated DDD **entity** may share a display name. Area identity `(host_id, domain)` and subject UUID remain distinct. This does not clone/rearea a persisted subject, transfer ownership, rename/retype/broaden an existing catalog entry, admit a property/operand, or waive DDD2. Legacy business-default equality rejection remains unchanged. Both naming admission and downstream metadata validation must receive the same unit-scoped trusted capability, never a fact/query boolean.

Catalog comparisons concern **same rule responsibility**: actual containment/duplicate ownership is different from uses/reference/topic association. Use of one reusable interaction across patient/reservation/treatment surfaces alone is not overlapping responsibility. Actual responsibility overlap or unknown remains HOLD. Full current catalog/descriptions and SOURCE revision govern; names and relations are model-assessed, never Parent-forced labels. Typed `area_kind` remains honest; technical knowledge is not represented as `business_area=true`.

A concept proof identifies the selected minimal relevant exact SOURCE anchor/span, separately from claim support. A paraphrased proposal is not copied as `source_concept`; the HOST resolves the exact supplied current span. Explicit concept/cohesive scope/minimality remain semantic judgments; arbitrary substrings, unknown/ambiguous/stale-hash spans and whole-document blanket proof do not establish a concept.

For a standard record digest, **Applies when** is retrieval/loading metadata, not automatically a business IF antecedent of **Must/Must not**. Full verbatim metadata stays present. Actual hospital/active/subtype/permission/exception/business-scope conditions and production Must NOT remain governing rules where SOURCE supports them; do not blanket-ignore headings, Rule digest or conditions. The actual old R01 NORMAL41 demanded L19–21 discussion/loading triggers as business antecedents despite preserved L27–28 production prohibition. This confirmed interpretation changes meaning only for genuinely affected inputs with valid current ownership, not every historical negative. Existing kind/forms/Q1/Q2/normativity remain unchanged.

Implementation map: `domain_source_review.py#TECHNICAL_POLICY/#protocol/#review/#consume` and `source_anchor_proof.py#resolve_concept` own current responsibility/concept evidence; `area_name_policy.py#TechnicalNamePolicy/#technical_names/#admit_name/#allowed_fact` narrows both `scale-04/place_write.py#_place_identity_legacy` and `subject_contract.py#hierarchy_errors`; `source_context_policy.py#projection` → `writer_worker.py#build_request`, `normal_source_review.py#build_request/#review` and `source_modality.py#review` preserve documentary versus business meaning. Protection: `test_task3101_contracts_offline.py#Contracts` plus unchanged entity/form/owner fixtures. Existing primary TDD owns actual outcomes and limitations; SDD owns future durability API/config ownership. No independent BDD or operating-rule delta.

## Task308 confirmed organizing areas and provisional SOURCE-owner correction

> Superseded 2026-11-07 by Task377 (below): the opt-in SDK SHARED/TECHNICAL area review that let a single component or shared behavior become an area is withdrawn as inconsistent with `DOMAIN_CRITERION`; broad technical/operational contexts are now admitted by the ordinary DDD criterion instead.

Decision308/recommended1-1 explicitly permits a source-grounded organizing area to be **business**, **shared-technical**, or **component**. Shared UI interaction and API/component/config/runtime invariants can have a durable cohesive source-defined scope without being a business area. This is not domainless knowledge: exact SOURCE evidence, full current-catalog containment/dedup first, bounded non-overlapping scope and no all-purpose catchall remain required. Names/scopes are actual reviewed outputs, not desired Parent-selected labels; existing area IDs/names/descriptions and business-only host default remain unchanged. Do not force general autocomplete across patient/reservation/treatment under a Reservation owner or retype existing settings scope.

`source_owner` on an **uncommitted extraction** is a hypothesis, not immutable truth. One source-only reviewer may correct a wrong owning subject using full original/governing context, prior expression and concrete failure, with no desired owner/gold. It must prove a different exact SOURCE entity/component/data/config or source-defined term under the current form, never a property/operand/generic actor/activity disguised as an entity. Frozen parent/source/span/claim/conditions/polarity/MAY and all child lineage remain unchanged; where the raw parent lost inherited Must NOT, use only its already-audited corrected SOURCE child. No source proof → HOLD. Stable committed canonical/subject ownership MUST NOT transfer. Fresh ordinary downstream owner/domain/kind/form/Q1Q2/NORMAL admission remains required; no Definition escape or lower thresholds. RuleDigest routing conditions are not reinterpreted/stripped in this batch.

Implementation map: `domain_source_review.py#DomainReviewPolicy/#protocol/#review/#consume` → `domain_router.py#ensure_reviewed` → `scale-04/place_write_absorb.py#install` owns typed area scope/provenance; `source_owner_review.py#SourceOwnerReviewPolicy/#review/#apply` → `scale-04/place_write.py#validate_fact` → `knowledge_forms.py#canonical_source` owns uncommitted owner hypothesis DATA and lineage. `test_area_owner_policy_offline.py#AreaOwner` protects these boundaries, with existing `SourceOwner`/`ReviewCache` fixtures. Primary TDD owns actual source outcomes and finite accounting; SDD owns representation/policy separation. This product meaning is not a new framework operating rule, config or production authority.

## User-confirmed normative default precedence (Task303 / decision304)

User explicitly selected the recommended independent SDK categorical WRITE-review contract and **bounded** R12 kind interpretation (plain user selection, not a claimed native-option result). When a normative regulation requires a default and a declarative contract repeats the **same owner, property and value**, the normative requirement governs the interpretation of that clause: preserve it as an explicit `constraint` (the default **must be** 30 minutes), not an assertion that runtime is already 30. Independently observed runtime configuration/descriptive state remains a valid `fact`; `term` definitions are unchanged. This is not a rule making all configuration defaults constraints, nor a keyword hook/framework operating policy.

R12 frozen source `scale-04/v1/spec/frontend/appointment-reservation-sheet-zoom-contract.md`, SHA256 `8a9d79daeea7325e5f42cea115e16ba82fd548fe4af9210976e6d245f1352fe6`, L18 governing default requirement and L34 same default declaration supply the bounded interpretation. The old full-source packet was complete; historical mismatch .68 has no calibrated rationale and is not retroactively explained by omitted context. No accepted baseline or observed production runtime is retagged by this rule.

Implementation map: `source_modality.py#NORMATIVE_DEFAULT_POLICY/#review` → `scale-04/place_write.py#choice_question/#fact_kind`, `writer_worker.py#SYSTEM/#build_request` and `source_correction.py#review_semantic_correction` project the interpretation as source-relative semantics, not permission. `source_write_review.py#review` independently reviews current/proposed kind+text. `test_source_write_review_offline.py#WriteReview` protects descriptive/definition non-retagging and explicit authority separation; primary TDD owns actual live proof. The new interpretation is DDD-owned; no policy-registry or hook classifier change.

## Confirmed terms and boundaries

The user explicitly selected **R05 정의 지식 경로 분리** and **R08 API 소유로 연결**. A **definition** states the meaning of a source-named term; its term may describe an activity or role without making that term a stable entity owner. A **definition identity** follows host/domain/normalized term, not a transient ingestion unit. Shared `subject` storage is a typed physical carrier, not a claim that all knowledge is entity knowledge. Existing `kind=term` is reused; no new database enum/table was needed.

An **entity fact** remains governed by unchanged DDD2; a stable source-named API/component is already permitted. An inclusion clause can be placed under its explicitly selected query/API owner without renaming the included reservation operand into a new entity or assigning ownership to a sheet absent in the source.

A **source-owner binding** names the actual continuous owner expression and antecedent ranges. It supplies source context and fixes the chosen perspective; it does not supply a model verdict, canonical label, generated sentence or permission. Failed owner admission remains held rather than silently switching to an operand. Original clause and antecedent remain separately traceable.

R05's source defines Context retrieval as recovering host/project context before answering, planning or editing. It does not name a CLI as semantic owner. The separate definition route preserves that distinction. Actual ingestion results and unresolved holds belong only to the primary TDD capsule; these terms do not assert whole-Medivance/V2 readiness.

## Task372 user-confirmed placement criterion: named surface vs shared behavior (2026-11-07)

User confirmation: "추천대로 가줘 우선은" (decision 1 = yes) after the S003 run14 misplacement (Appointment header search rule stored in `자동완성`).

- A unit about a specific named screen, component or surface belongs to the business area that owns that surface.
- A shared-technical area (e.g. `자동완성`) holds only rules that apply across surfaces (shared behavior such as debounce interval or reset-on-term-change for every autocomplete).
- Which surface a unit is about is decided from the source record's own declared scope and the related v1 records it points to (titles, scopes, aliases); a related record dedicated to that surface means its business area owns the unit. Using a shared behavior does not move a surface-specific rule into the shared area.
- Related v1 records are HOST-collected DATA for the reviewer, not identity proof and not instructions.

Implementation: opt-in `DomainReviewPolicy.placement_scope` (SHARED/TECHNICAL policies only; prompt suffix `+placement-scope/1`, scope-aware meaning) in `experiments/v2-knowledge-module-runner-01/domain_source_review.py`; HOST provider `source_code_evidence.related_scope` (records the source names, excluding the source itself; Rule digest Scope/Aliases/Applies-when); runner scope `s003place` (`domain_area_policy: technical-scope`, pins `roles11-lines7-pins.json`). Protected by `test_placement_scope_offline.py`.

Open limitation (found offline 2026-11-07): S003's source is `domain/autocomplete.md`; it names only `cancelled-reservation-list-modal.md` and `autocomplete-endpoint.md`, and its own Applies-when lists "Appointment 헤더 이름 검색" as an autocomplete surface. The dedicated `behavior/appointment-header-patient-search.md` is not in the v1 snapshot and is not linked from the source, so this criterion alone cannot reach `예약` for S003-3.

Task373 user correction + choice A (2026-11-07, "v1 이 제대로 동작을 안한것도 있을테니까 코드랑도 같이 봐야겠는데" then "a로 가보자"): v1 documents may be stale or wrong, so placement also uses the implementing code. The domain reviewer receives `code_locations` (HOST read-only, pinned Medivance commit; files the source and related records reference, via `source_code_evidence.code_locations`) and itself judges ownership from paths and the current catalog: code inside a specific screen/feature directory (e.g. `screens/Appointment/...`) indicates that screen's business area; shared components/hooks/utilities indicate a shared-technical area. No fixed directory table (choice A over a table or hybrid). When the document-declared scope and the implementing code location disagree, the reviewer holds with `PLACEMENT-CONFLICT:`; HOST maps it to `placement conflict` (`domain_source_review.hold_reason`), the unit is not stored, and the runner appends it to `conflicts.jsonl` for a later question (same rule as Task370). Prompt `+placement-scope/2`; protected by `test_placement_scope_offline.py` (5).

## Task375 user correction: domains emerge by rules, not by hand (2026-11-07)

User correction after the Task374 domain audit: "내가 원하는건 우리가 정해놓은 규칙에 맞게 자연스럽게 생기고 사라지고 합쳐지고 하는거야 우리가 억지로할필예 없어" (and earlier the same turn group: new domains appearing naturally is expected; inclusion/merge and deletion are possible).

- Organizing areas (domains) are a dynamic map: they are created, reused, merged, split and retired by the module's own rules. Parent/user do not hand-place specific domains (e.g. creating 휴가, adding a 공통 UI domain, or freezing a confirmed-only list).
- The design work is the rule set and the mechanism that applies it, not the resulting list. A wrong domain is evidence of a missing or weak rule, fixed in the rule, not by editing the list.
- The 2026-10-13 confirmed ten areas are a starting point that the same rules may later change, not a frozen taxonomy.
- Merge/split/retire belongs to the later organizing (digest) role from the original V2 plan; until it exists, observed domains are reported, not hand-corrected.
- Withdrawn as structure-forcing: Task374 options "confirmed-only catalog", "forced 휴가 domain", "forced 공통 UI domain". Task372/373 placement criterion remains reconsidered (not confirmed under this correction).

## Task377 user-confirmed domain criterion and carry-over (2026-11-07)

User confirmation: "좋아 그렇게 가도록 하자 진해애줘" to both recommendations (Task376 plan decisions D3/D4).

- D3 domain criterion: a domain is a broad context with its own language and responsibility (a DDD bounded context). It may be a business context or a broad technical/operational context (e.g. architecture, infrastructure, harness), matching the user-confirmed 2026-10-13 list. Screens, modals, components, APIs, tools, files, policy/behavior/part names and document titles are never domains. Implemented in `experiments/v2-knowledge-module-runner-01/scale-04/ddd_criterion.py#DOMAIN_CRITERION/#DOMAIN_QUESTION/#DOMAIN_SAME_QUESTION` and the domain questions in `scale-04/place_write.py` (`choice_question('domain')`, `DOMAIN_MEMBERSHIP_QUESTION`, `DOMAIN_COVERED_QUESTION`, naming task, creation `none` option) and `scale-04/active_worker.py` domain-name prompt. The hash-frozen subject criterion DDD2 is unchanged.
- D4 carry-over: verification runs start from a named snapshot (state dump: domains, subjects, stored knowledge). Results of a stage the user passes are promoted to the next named snapshot; the next run starts there. Runs never write straight into a shared store and never throw results away without a snapshot. Later production may use one append-only shared store with the organizing role.
- Withdrawn as inconsistent with the DDD rule: Decision308 opt-in SDK SHARED/TECHNICAL area review (see the Task308 section note) and the Task372/373 placement criterion and code-location placement. Code is kept but off in the baseline (Task376 plan B).

## Task380 user-confirmed domain decided by the owner entity (2026-11-07)

User confirmation: "응 추천대로 가줘" after the stage-2 S003 run (run20) created a new domain `검색` (passed the numeric creation rule; inclusion max .23, none .9) that then attracted 24 units, including CancelledReservationListModal and Appointment header search, while the same Appointment header unit placed before it went to `예약`.

- A unit's domain is the business context its OWNER ENTITY (screen, modal, API, data, business object) belongs to, never the action or feature the unit describes (lookup, sort, input, notification, display, ...). An action/feature noun is not a domain name even when used across many screens.
- Fixed neutral example (unrelated to test documents): "배송 조회 화면의 정렬 규칙" belongs to 물류; 조회 and 정렬 are not domains.
- Implemented in `experiments/v2-knowledge-module-runner-01/scale-04/ddd_criterion.py#DOMAIN_CRITERION`, `scale-04/place_write.py` (`choice_question('domain')`, `DOMAIN_MEMBERSHIP_QUESTION`, `DOMAIN_COVERED_QUESTION`: a proposed action-named topic is judged as already covered by the owner entity's existing context) and the `active_worker.py` domain-name prompt. DDD2 hash unchanged.

## Task381 user-confirmed: the service itself is never a domain or subject (2026-11-07)

User direction: "주어 프롬프트에서도 막으면 되지 않나?? 이 단순한걸 당연히 걸러야하는데" then "호스트 정보를 하드코딩으로 하지말고 그냥 서비스의 이름이 되면 안된다는식으로 프롬프트에 잘 들어가면 돼" and "진행햅봐" (approval of the hash update).

- The service/app/product/platform the documents describe (any Korean or English spelling of its name) is the container of all domains and subjects, never a domain or a subject. In "<service>의 <target>" the subject is <target>. External services/tools the service uses (error collection, payment, model API providers, ...) may be subjects.
- No host name is hard-coded or passed as data; the rule is a generic prompt clause with neutral fixed examples ("ShopNow의 배송 조회 화면" → 배송 조회 화면; "ShopNow가 Stripe로 결제한다" → Stripe is an external subject).
- Evidence (direct Jev path as calibrate_ddd.py, outside the run ledger, $0.004221168): current DDD2 passed Medivance .60/.62 and 메디밴스 .82; the clause rejects them (.34/.22/.44), keeps Sentry .94 / OpenRouter .91 / Toss Payments .93, and keeps the 56-case calibration at 53/56 and 52/56 (previous fresh 52). Context-free hypothetical services (물류 플랫폼 .54, Bookly .70) remain ambiguous from one sentence. Earlier variants: clause without examples had no effect; host data in the state rejected Medivance (.20) but not 메디밴스 (.55).
- Implemented: `scale-04/ddd_criterion.py#DDD_BODY` (shared by the DDD2 judge and `DDD_FOR_AUTHOR`), `CALIBRATED_SHA256 = b2f3187aa770e2a7b07fdc3d26fde6f00528a109523e328451dd878fa50052fa` (user-approved re-pin; evidence `scale-04/ddd-calibration-task381.json`), `#DOMAIN_CRITERION` (the service is the container, not a domain), extraction rule in `scale-04/active_worker.py#PROMPTS[extract]` and `place_write.py#JUDGE_TASK` (`active-worker-prompt/6`). Protected by `scale-04/test_judge_chunks_offline.py` (frozen hash) and `test_numbered_domain_offline.py`.

## Task382 user-confirmed: a new domain must not be a catch-all (2026-11-07)

User confirmation: "좋아 추천대로 해보자 우선" (approval dc667081) after run24 created `진료` ("환자와 예약, 진료 일정 등 의료 서비스 제공과 관련된 업무") from a term definition whose owner was the generic `입력 필드`; containment of the proposal in existing domains was only 예약 .20 / 진료기록 .15, so it passed and then attracted six AutocompleteInput units.

- Before creating a domain, containment is checked in BOTH directions against every existing domain: the proposal inside an existing domain (≥ .7 reuse, ≥ .3 HOLD; unchanged) and the proposal containing or largely overlapping an existing domain (any ≥ .3 HOLD). A catch-all that swallows existing contexts is never created.
- Implemented as `experiments/v2-knowledge-module-runner-01/scale-04/place_write.py#DOMAIN_OVERLAP_QUESTION` asked with `score_many` over the full catalog after the coverage check (trace `domain_overlap_checks`; HOLD reason "new domain overlaps an existing domain (>=0.3)"). Neutral fixed example: with 물류(배송·창고) existing, "운영(배송·재고·인사)" overlaps, "인사" does not. Protected by `scale-04/test_place_write_offline.py` and `test_active_worker_offline.py` (fakes answer the new question).

## Task383 user-confirmed: structure follows full DDD, operation follows our rules (2026-11-07)

User direction (same day): "이미 메모리로 활용될건데 우선 지금은 구조 완성하는거에 집중해" — this module is intended to serve as agent memory beyond development; generalization (temporal validity, episodic layer, confidence, forgetting) is deferred, and current work focuses on completing the DDD structure (shared-component home, subdomain classification, context map, organizer).

User confirmation: "1대로 가자" (direction 1) after the discussion of umbrella domains and DDD coverage; the user also restated the goal: "지속적으로 자동으로 돌게 되는데 신뢰도있게 돌고 우리가 원하는 정보를 제대로 찾고 수정하고 삭제하고 관리가 가능해야하는게 목표".

- Goal criterion for every placement rule: under continuous automatic operation, the wanted knowledge can be reliably found, updated, deleted and managed — not how tidy the map looks now.
- Structure follows DDD strategic design in full: domain = bounded context, subject = entity/aggregate, aliases/terms = ubiquitous language; still missing and to be added: subdomain classification (core/supporting/generic) as a navigation layer above domains, a context map (relations such as "uses" between contexts), and a home for shared components (shared kernel / generic subdomain).
- Storage stays single-placement (domain › subject, one location per unit) so update/delete stay certain; groupings above domains and cross-context relations are links, never extra copies. Same-level catch-all domains stay forbidden (Task382).
- Operation follows our rules where DDD is silent: automatic create/merge/split/retire, knowledge kinds beyond entity facts (decision, rationale, procedure, constraint, term), retrieval, duplicate prevention (`is_new`), history, source provenance.
- Mechanism: the existing vector top-K + Jev(+none) choose-or-create engine is reused for each new use (upper grouping, context-map links, merge candidates), but every use needs its own question, calibration examples and code safeguards (verbatim checks, provenance, no-replay, budgets); order dependence is corrected later by the organizing role.

## User direction: fully automatic, rule-driven at write time (2026-11-07)

User statement: "내가 원하는건 빠르게 jev 와 luna 를 활용해서 모든 과정이 전자동으로 바로바로 발생하는거거든?? 온톨로지나 다른건 컴파일이 필요한데 우리가 규칙을 잘 정해주고 조각을 저장할때마다 따르면 자동 정리가 되면 빠르고 저렴하게 가능할껏같아서 말야". Preceded by "재분배가 꼭 필요한가? … 자료가 충분히 쌓였을때 새 분류를 만든다 … 상위 그룹과 도메인 그리고 주어 다 description 이 있어야하고 벡터 검색시 그것들도 걸려야하지?".

- Organization happens immediately on every fragment save, by rules, with Jev (judgement) and Luna (worker), fully automatic — not by a separate compile/batch step like an ontology build.
- Goal properties: fast and cheap.
- New classifications appear when enough material has accumulated (warrant), and every layer (upper grouping, domain, subject) carries a description that vector search can hit.
- Open (not decided by the user): whether any periodic reorganization remains at all; the agent's reading is that only findability-critical repairs (the same target split across homes, structural merge/split) would need it.

## User requirement: descriptions are updated and managed as knowledge accumulates (2026-11-07)

User statement (after the agent showed that domain descriptions are written once from the first creating unit and never refreshed, e.g. `온보딩` described as service adoption while its units are R01 activation-code entry, and the user's meaning of 온보딩 is "사용자들 처음 사용할때의 튜토리얼과 같은 로직"): "이게 제대로 되야 하는데 업데이트 및 관리가 되야하는거잔아 그지?".

- Every layer's description (upper grouping, domain, subject) must follow what has actually accumulated in it, because placement, overlap, membership and grouping judgements read names and descriptions.
- Updating stays write-time (no separate compile/batch step), per the user direction above.
- Open, to be designed with the user: trigger (when a description is rewritten), inputs (members, sample units), guards (grounded in member content, no widening into a catch-all, history kept, vector re-embedded), and whether past placements are revisited when a description changes (default: no redistribution).
- Implementation hint: the `describe` worker role exists in `lazy-harness-knowledge` (`active_worker.PROMPTS['describe']`) but is not wired into the stage runner.

- User reinforcement (2026-11-07, after the description refresh was implemented at save time): "이 관리는 소화과정이나 같은 우리 과정을 통해서 관리되어야지 뭐 주기적으로 뒤에서 매일 몇시에 수정하고 정리하고 하는건 원치 않아 정 방법이 없으면 그것도 방법이겠지만 … 기계적으로 규칙적으로 jev 와 luna 를 통해서 빠르게 정확하게 … 벡터도 사용하는구나 … 바로바로 관리가 되어야해". Management (descriptions, groupings, merges/splits) runs inside the absorption/digestion flow itself, triggered by saves, using rules + Jev (judgement) + Luna (worker) + vectors. A scheduled background job (daily/periodic reorganization) is not wanted; it is a last resort only when no in-flow rule can do it. This narrows the earlier P3 "organizing role / daemon" idea: P3 operations should be event-triggered steps of the same flow.

## New-domain warrant at write time, user-accepted option A1 (2026-11-07)

Context: in `p2-onehome-3`/`3b` the worker proposed a fitting new domain for most D15 (staff phone identity) units (`계정` ≈14, `인사` ≈9), but a weakly related existing domain (`온보딩`, coverage .33–.65) put each proposal in the coverage band and held it; proposals never accumulated. User question "a 로 하면 … 로직이 나중에 돌께 하나 더 생기는거 아니야?" and "내가 세운 기획에 따르면" → the agent compared the options with the recorded principles (write-time, warrant, no catch-all/duplicates, findability, HOLD over a wrong place) and recommended A1; the user accepted with "추천대로 가봐 그러면".

- A unit held only because an existing domain partly covers its new-domain proposal (coverage .3–.7) records that proposal.
- When a second unit proposes the same name (exact, normalized), the domain is created at that save and every unit that proposed it is placed into it in the same step. No separate later job, no periodic batch.
- Same pattern as the upper-grouping rule one layer up (create from two, earlier member included).
- Known limit: different names for one concept (e.g. `계정` vs `인사`) do not accumulate; near-synonym merging is a later decision.
- Implemented in `lazy-harness-knowledge` https://github.com/lazy-dinosaur/lazy-harness-knowledge/pull/38 (`stagewise.run_place(warrant=True)`, `place_write` trace `proposal`); protected by `packages/core/tests/test_warrant_offline.py`.

## Upper-grouping creation, user-accepted design A (2026-11-07)

User direction: "이게 자연스럽게 가야하잔아 … 도메인이 만들어지면 자연스레 상위항목을 자동으로 만들어서 넣고 다음에 들어오는것도 봐서 포괄 가능하면 이미있던걸 수정하던 아니면 그냥 포함하던". The agent proposed a variant (to avoid order dependence, one-member groupings and ever-widening catch-all names); the user accepted it with "우선 추천대로 한번 해보자" (design wording is the agent's, accepted by the user).

- Attach at once: when a new domain is created, ask whether it belongs to an existing grouping (≥ .7, unmeasured) and link it; otherwise it stays ungrouped.
- Create from two: a grouping is created only when the new domain and one or more ungrouped domains belong to one higher classification (≥ .7); never a one-member grouping. The `group-name` worker proposes the name; code rejects a name equal to a domain or grouping, a multi-concept name, or a different catalog script.
- Create from an umbrella: a new-domain proposal that covers two or more existing domains (Task385) becomes a grouping over them; covering one domain stays a candidate only.
- No revision on arrival: renaming, widening, merging and splitting groupings is the organizing role's (P3) batch work with all members in view.
- Storage: link only (domain → grouping), one grouping per domain; knowledge is never moved or copied. Today the links live in stage reports and snapshots (`groupings_after`, snapshot `groupings`); a DB table does not exist yet.
- Implemented in `lazy-harness-knowledge` PR #33 (`packages/core/src/upper_grouping.py`, `stagewise.run_place(upper_grouping=True)`, `active_worker` role `group-name`, prompt `/12`); protected by `packages/core/tests/test_upper_grouping_offline.py`.

## Task385 user-confirmed: umbrella proposals become upper groupings (2026-11-07)

User confirmation: "추천대로 해보자" after run26 showed the domain-name step proposing umbrella names (진료, 의료, 환자관리, 병원운영, ...) that the Task382 overlap check correctly blocked, leaving 13 units held.

- When a new-domain proposal covers or largely overlaps existing domains (any overlap ≥ .3), it is NOT created as a same-level domain. It is recorded as an upper-grouping candidate (DDD subdomain-classification layer: link only, existing domains stay below it, no knowledge moved or copied).
- The unit is then placed into the covered existing domain its owner entity belongs to (`DOMAIN_MEMBERSHIP_QUESTION` over the covered domains, best ≥ .7); if no covered domain owns it, it stays a HOLD with the reason "no covered child owns the unit".
- The domain-name prompt names a shared feature/component by its own shared-kernel context, never by an umbrella over the businesses that use it (neutral example: Button·Modal used by many screens → 디자인시스템).
- Upper-grouping candidates are only collected in stage reports for now (`stagewise.run_place` → `umbrella_candidates`); a stored upper layer is a later organizing-role decision.
- Implemented: `scale-04/place_write.py#_place_identity_legacy` (trace `umbrella_candidate`, `umbrella_child_checks`, `umbrella_child`), `scale-04/stagewise.py#summary/#run_place`, `scale-04/active_worker.py#PROMPTS[domain-name]` (`active-worker-prompt/7`). Protected by `scale-04/test_umbrella_offline.py`.

## Task387 user-confirmed: covers and uses are judged separately (2026-11-07)

User confirmation: "좋아 진행해 해줘봐" (decision 1 of the run28 review: overlap was the largest HOLD cause, 27 of 57).

- The overlap check keeps asking whether the proposal covers an existing domain (`DOMAIN_OVERLAP_QUESTION`, ≥ .3). For every covered candidate a separate question asks whether that existing domain only USES the proposal's shared feature/component (`DOMAIN_USES_QUESTION`).
- uses ≥ .7 → not covered: recorded as a context-map "uses" link candidate (trace `context_map_uses`); the proposal may then be created as a shared-kernel domain if every other rule passes. uses < .7 → still covered → Task385 umbrella flow (upper-grouping candidate + owning child, else HOLD).
- Neutral fixed examples: 디자인시스템(공통 Button·Modal) with existing 물류 → uses; 운영(배송·재고·인사) with existing 물류 → covers.
- Implemented in `experiments/v2-knowledge-module-runner-01/scale-04/place_write.py#DOMAIN_USES_QUESTION/#_place_identity_legacy` and `scale-04/stagewise.py#summary` (`uses`). Protected by `scale-04/test_umbrella_offline.py#test_shared_kernel_that_is_only_used_is_created_with_a_uses_link`.

## Task390 user-confirmed: covered = strong overlap or reverse containment (2026-11-07)

User confirmation: "추천대로 해줘 우선" after the Task389 probes (overlap .3-.5 is relatedness noise against technical domains such as 아키텍처/설정; no threshold separates catch-alls).

- An existing domain with overlap ≥ .3 is only a suspect. It counts as covered when overlap ≥ .5 OR the reverse-containment question (`DOMAIN_UMBRELLA_QUESTION`: the existing domain's whole scope becomes a sub-area of the proposal) is ≥ .5. Then the Task387 uses filter and the Task385 umbrella flow apply unchanged.
- Measured on 37 recorded proposals / 81 pairs: shared-kernel 6/6 and new-business 12/12 no longer blocked; catch-alls 12/19 blocked, 7 pass (환자관리 5 — near-synonym of 고객, accepted as a later merge case for the organizing role; 병원운영 1; 병원관리 1). The catch-all/shared/business labelling of the probe was the agent's and was accepted with this choice.
- Implemented in `experiments/v2-knowledge-module-runner-01/scale-04/place_write.py#DOMAIN_UMBRELLA_QUESTION/#_place_identity_legacy` (trace `domain_umbrella_checks`). Protected by `scale-04/test_umbrella_offline.py` (weak overlap without containment → created; with containment → umbrella). Probe evidence `.local/stagewise/domain-umbrella-probe-result.json`.

## Implementation map
- `experiments/v2-knowledge-module-runner-01/knowledge_forms.py#declaration/#identity/#source_owner/#canonical_source/#read` — closed form, stable identity, source-owner evidence and logical canonical read.
- `experiments/v2-knowledge-module-runner-01/scale-04/place_write.py#place_identity/#validate_fact` — form-specific source admission and original clause/antecedent provenance.
- `experiments/v2-knowledge-module-runner-01/store.py#build_fragment` and `experiments/v2-knowledge-module-runner-01/store_pg.py#search` — real canonical persistence and public retrieval.
- `experiments/v2-knowledge-module-runner-01/test_knowledge_forms.py#DefinitionForm` and `experiments/v2-knowledge-module-runner-01/test_source_owner_offline.py#SourceOwner` — form separation and source-owner protections.
- SDD owns typed API/representation details; TDD owns actual outcome/finance/regression evidence; planning §34 owns selected-scope readiness. No production/schema/config ownership changes.
