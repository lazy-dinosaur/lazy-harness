# SDD — CURRENT V1 Whole-Corpus Candidate Ingestion

## Fresh full-corpus semantic digestion CLI

`current_v1_semantic.py prepare --request PATH --request-sha256 SHA` authenticates a fresh root/job/dataset/cap request and materializes immutable normalized original-source batches. Missing original bundles yield `blocked-plan.json` only, never an executable receipt. `validate|run --receipt PATH --receipt-sha256 SHA` binds source/plan/implementation hashes. `preview|import|embed|readback --receipt ... --results PATH --results-sha256 SHA` additionally binds a frozen result snapshot; DB effects require `--baseline-sha256 SHA` from the read-only `baseline` command. `dogfood` additionally requires `--tasks PATH --tasks-sha256 SHA` with exact business/host task evidence and baseline binding.

Fresh caps are4244 PER role, separate from old receipts. Source parents, exact span offsets/hashes and all candidate mappings are planned; no one-call-per-candidate design. Source18000chars, complete packet/judge100000chars, output48000chars, at most16 atomic claims+2 relationship mappings+1 coverage question/page, up to4 continuation pages/batch. Every actual Jev call is one <=19-item, no-retry/no-clipping request. Complete claims/relations and full source-coverage closure are independently judged; uncertain outcomes stay charged and never automatically replay. Existing5350 paid generated payloads are supplied as reuse evidence, not source-reference counts. Large structured parents/unsafe sources remain explicit incomplete dispositions, never truncated summaries.

Supported relationship endpoint mappings are persisted as generated fragment provenance through existing registration, not blindly mapped to the DB's conflict/supersession relation enum. Candidate semantics, original role/ownership/time/state and `truthPromotion=none` survive normal readback. Main owns real paid/DB/vector execution. Protection and actual blocker/count evidence: `.lazy-harness/tests/current-v1-semantic-digestion.md`. Implementation: `semantic_plan.py#prepare`, `current_v1_semantic.py#run`, `#preview`, `#dogfood`; existing `current_v1_host_knowledge.py#register` accepts only the additional guarded `semantic-reference` domain.

## Full recovery controller

`current_v1_recovery.py validate|run --receipt PATH --receipt-sha256 HASH --ingestion DIR --bundle DIR --host EXACT` reuses the registration context and payload preview. Full receipts bind all exact old model-result IDs, old results digest, original source manifest, immutable pilot receipt/result hashes, host, and full job directory. Caps are fixed 4244 per role including pilot 4/3. Old review budget is never modified. The pilot `recover` entry rejects full scope.

The controller holds one exclusive file lock across effects, fsyncs atomic per-role reservations before invocation, preserves safe returned structured proposals before verification and typed judge receipts before result construction. Unknown paid outcomes stay charged and are never retried; unrelated groups continue. Per-group immutable result digest keeps DB provenance stable as the job grows. Existing candidate registration and exact-ID ctx-v1 backfill perform <=250-group checkpoints (first at20); pilot13 are never regenerated/re-embedded. First20 timing and progress are private nonsecret artifacts; billing remains unknown. No new DB schema/provider/global config. Implementation/protection and terminal acceptance are in the existing ingestion TDD full recovery capsule.


Status: active
Date: 2026-10-06
Layer: SDD
Related: `.lazy-harness/spec/platform/document-resource-ingestion.md`, `.lazy-harness/ssot/v2-knowledge-module-source-authority.md`, `.lazy-harness/tests/current-v1-candidate-ingestion.md`

## Public full-host source-reference consumer

`current_v1_host_knowledge.py validate|preview|apply|embed --receipt PATH --receipt-sha256 SHA --ingestion DIR --bundle DIR --host EXACT [--coverage-output .local/PATH]` consumes original frozen host records, not lost generated claims. Its derived `current-v1-host-reference/v1` receipt binds the parent full-recovery receipt, exact root/version/manifest, all four immutable intake hashes, and every captured host source fingerprint/path. Original MODEL review receipts and source tags are immutable. `source_kind_eligibility(..., approved_host_reference=True)` is invocation-scoped; the old MODEL eligibility default does not change.

`context` authenticates before effects. `source_units` preserves Markdown prose/sections, whole XML/JSON parents and top-level JSONL records. Inspected conflict-event envelopes with identical incoming content/status/target/existing version share a reference parent while retaining all occurrence metadata and source hashes; the incoming object remains historical/conflicted, not a graph winner. Unsupported semantic graph schemas remain source-structured opaque references with an explicit mapping reason and zero typed relation promotion. Unsafe paths/bodies/XML entities and mixed ownership remain held with metadata-only reasons. No source graph rewrite occurs.

`preview` produces coverage per source document, normalized body/quotes, parent/source IDs, origin/review state, original ownership, observed time/snapshot and candidate confidence. Explicit source-authored status is evidence, not verifier truth. Retrieval units (including bounded continuations) and source parent counts are not unique confirmed facts. It uses the existing pinned multilingual E5 tokenizer runtime locally to preserve contiguous text ranges without truncation, then the existing configured e5-large provider for vectors. `register` writes a disjoint UUID/domain `host-reference` into the existing fragment schema, with exact host binding, locks and conflict refusal. `embed_missing` invokes existing `store_pg.backfill_embeddings` in scoped 64-unit commits, missing/stale only, `ctx-v1`; no proposer/verifier is needed. No new schema/provider/global config or author authority is introduced.

Implementation map: `experiments/v2-knowledge-module-runner-01/current_v1_host_knowledge.py#context`, `#source_units`, `#tokenize_units`, `#preview`, `#register`, `#embed_missing`, `#main`; `current_v1_review.py#source_kind_eligibility`; `worker_tools.py#_attach_domain` and `#_render` carry source origin/role/review/snapshot through normal `knowledge_cli.py#tools` search. Public `knowledge_search` already exposes `host_id` in `pi-extension/knowledge.ts`; no registration claim is inferred from this document alone. Protection: `test_current_v1_host_knowledge.py#HostKnowledgeTests`. Actual results belong to the existing TDD acceptance capsule.

## Rule digest

- Status: active
- Layer: SDD
- Scope: host-project
- Aliases:
  - CURRENT V1 candidate ingestion
  - Medivance current-v1 import
  - frozen V1 export import
  - whole-corpus pending candidate pass
- Applies when:
  - a user-authorized immutable `NEWMedivance.local/v2-current-v1-export/<version>` bundle is handed to this host for V2 candidate import
- Must:
  - validate manifest hash, source identity, root/path containment, object bytes, object SHA-256, symlink escape, and private exclusions before any append
  - store every eligible captured source as pending local candidate evidence with immutable provenance and exact counts
  - distinguish `captured`, `structured`, and `semantic confirmed`; imported candidates are not verified facts
  - preserve old MIG/ledger/source-proof schemas and write no DB rows, no confirmed fragments, and no upstream/source files
- Must not:
  - infer or browse an actual Medivance source root, sibling repo, network, DB, MCP, model, or product source
  - fake `source_proof` fields, answer old questions, or promote framework/private docs as Medivance business canon
- Record completion:
  - importer CLI/API/schema or guarded behavior changes update this SDD and the paired TDD record
- Related records:
  - `.lazy-harness/spec/platform/document-resource-ingestion.md`
  - `.lazy-harness/ssot/v2-knowledge-module-source-authority.md`

## Public API

- CLI verify: `python3 experiments/v2-knowledge-module-runner-01/current_v1_import.py verify --bundle <path> [--expected-manifest-sha256 <sha256>] [--expected-source-root <exact recorded root>] [--expected-namespace current-v1] [--expected-version <version>]` (write-free inspection; expected guards may be omitted for untrusted inspection).
- CLI import: `python3 experiments/v2-knowledge-module-runner-01/current_v1_import.py import --bundle <path> --expected-manifest-sha256 <caller-trusted sha256> --expected-source-root <caller-trusted exact recorded root> --output-root .local/current-v1-ingestion [--expected-namespace current-v1] [--expected-version <version>]`
- CLI review overlay: `python3 experiments/v2-knowledge-module-runner-01/current_v1_review.py run --ingestion <.local/current-v1-ingestion/version> --source-bundle <trusted export bundle> --expected-manifest-sha256 <sha256> --expected-source-root <exact recorded root> [--expected-parent-manifest-sha256 <sha256>] [--output-root .local/current-v1-review] [--review-version <id>] [--max-model-requests N]`. It is append-only, guard-first, does not rewrite first-pass artifacts, and `N=0` completes structural classification/accountability while leaving semantic model groups pending.
- CLI delta import: `python3 experiments/v2-knowledge-module-runner-01/current_v1_import.py import-delta --bundle <heldunsupported-delta> --expected-manifest-sha256 <sha256> --expected-parent-manifest-sha256 <parent sha256> --expected-source-root <exact root> --output-root .local/current-v1-ingestion`. It validates the trusted parent binding and existing local parent first-pass result, imports only the delta version, queues only `supported-safe-textcaptured+structure-ready` sources, and records linkage/tool/human/safety terminal metadata without semantic promotion.
- Supported source manifest schemas: actual `medivance-v1-source-capture-manifest/1.0`, delta `medivance-v1-heldunsupported-delta-manifest/1.0`, and legacy fixture `v2-current-v1-export/v1`.
- Python API:
  - `source_verified(bundle, **expected)` validates without writes.
  - `import_bundle(bundle, output_root, **expected)` validates first, then atomically writes local artifacts.

## Versioned intake schema

Output root: `.local/current-v1-ingestion/<version>/`.

- `result.json`: sanitized summary with `schemaVersion=current-v1-candidate-ingestion/v1`, source identity, counts, duplicate groups, artifact paths, deferrals, and `sourceTruthAutomatic=0`.
- `intake-ledger.jsonl`: append-equivalent version ledger rows keyed by deterministic `receiptId`, `sourceDocFP`, all original source paths, object paths, observed source role, source group, capture time, manifest SHA, uncertain disposition, and optional `supersedesReceipt`.
- `candidates.jsonl`: deterministic pending review candidate nodes with `candidateId`, section/path metadata, `bodyFP`, `sourceDocFP`, `scopeVersion`, `originalSource`, and `promotion=deferred-not-verified`.
- `references.jsonl`: exact structural parent links only; semantic links are not confirmed.
- `events.jsonl`: held/opaque/error events with stable event IDs.

## Guard semantics

- The importer reads only the exact `--bundle` directory, its `manifest.json`, declared sidecars, and declared object refs; there is no source-root discovery.
- Actual manifest schema must be `medivance-v1-source-capture-manifest/1.0`; legacy fixture schema `v2-current-v1-export/v1` is retained only for local regression fixtures. The recorded source root must match the optional expected value exactly, even when it is an absolute provenance string.
- `receipt.json` and `officialInspect` sidecars are hash/stat checked when declared.
- Import requires caller-trusted `expected_manifest_sha256` and `expected_source_root` before any artifact planning/writes; a self-consistent manifest/receipt inside the bundle is not a trusted anchor. Verify-only inspection remains write-free and may run without trusted anchors.
- All captured manifest objects are hash/byte/path/layout validated before any output file is written. A tamper, symlink, path escape, wrong root, wrong namespace, wrong version, missing import trust anchor, or handoff hash mismatch exits with effects 0.
- Private/framework/generated paths are dispositioned as `excluded` after hash validation and are counted.
- Invalid, binary, unsupported, and external-entity XML inputs are dispositioned as `held` opaque evidence; they do not fail the whole pass.
- Duplicate exact content is represented as one captured document with all source paths preserved. A later version for the same source path appends a new receipt with `supersedesReceipt`; prior bytes stay unchanged.

## Implementation map

- `experiments/v2-knowledge-module-runner-01/current_v1_import.py`
  - `_require_import_trusted_anchors` — import-only write boundary guard requiring caller-trusted manifest hash and source root before validation output planning.
  - `load_and_validate_bundle` — fail-closed manifest/object/root/path/hash/symlink/source-identity validation for full, delta, and legacy manifests.
  - `source_verified` — public mechanical source verification API used by the CLI `verify` command.
  - `import_bundle` — all-first validation, deterministic inventory/candidate/reference/event generation, atomic local artifact write for full first-pass bundles.
  - `import_delta_bundle` — trusted parent-bound append-only import of heldunsupported delta bundles; terminal linkage/tool/human/safety rows are preserved as metadata and only structure-ready rows become candidates.
  - `parse_structural`, `md_sections`, `json_nodes` — deterministic structural capture for Markdown/XML/JSON/JSONL/plain text delta formats without executing content.
- `experiments/v2-knowledge-module-runner-01/current_v1_review.py`
  - append-only review/organization overlay for imported candidates; validates trusted source bundle/manifest/root before proposer/verifier calls, groups exact candidate duplicates, resumes from terminal receipts as well as cursor to avoid paid-call replay after an interrupted wave, distinguishes structural classification from semantic support, records usage as known only when provider metadata exists, and writes progress/cursor/receipts under `.local/current-v1-review/<version>/`.
- `experiments/v2-knowledge-module-runner-01/test_current_v1_import.py`
  - unittest fixture coverage for CLI import, guard failures with effects 0, duplicate/replay/version supersession, XML entity blocking, private exclusions, invalid/opaque deferrals, and count invariants.
- `experiments/v2-knowledge-module-runner-01/test_current_v1_review.py`
  - guard-first review overlay regression for tampered/unbound source rejection before proposer effects, request-cap cursor behavior, usage-unknown preservation, raw-output exclusion, and malformed/unbound proposer output not becoming confirmed facts.
- `experiments/v2-knowledge-module-runner-01/brief.py` / `source_generation.py`
  - configured Pi adapter now preserves provider usage metadata when present and reports unavailable usage as unknown; source generation carries that metadata without fabricating token/cost fields.
- Local artifact target:
  - `.local/current-v1-ingestion/<version>/` is ignored by git and is the only write target for actual handoff imports; `.local/current-v1-review/<version>/` is an append-only derived review overlay.

## Source symbol map

| Symbol | File | Role |
|---|---|---|
| `source_verified` | `experiments/v2-knowledge-module-runner-01/current_v1_import.py` | public write-free mechanical proof of source bundle validity |
| `import_bundle` | same | end-to-end local candidate import after full validation |
| `import_delta_bundle` | same | append-only parent-bound heldunsupported delta import |
| `load_and_validate_bundle` | same | guard boundary; all rejection paths happen before writes |
| `parse_structural` | same | structural-only node extraction with pending-review disposition |
| `CurrentV1ImportTests` | `experiments/v2-knowledge-module-runner-01/test_current_v1_import.py` | guarded fixture behavior matrix |
| `run_pipeline` | `experiments/v2-knowledge-module-runner-01/current_v1_review.py` | append-only structural/model review overlay runner |
| `normalize_reply` | `experiments/v2-knowledge-module-runner-01/current_v1_review.py` | backward-compatible model reply/usage adapter for review calls |
| `CurrentV1ReviewTests` | `experiments/v2-knowledge-module-runner-01/test_current_v1_review.py` | guard-first review overlay and usage/cursor regression |

## Layer completeness

| Layer | Independent semantic delta | Judgment |
|---|---|---|
| DDD | No | No Medivance domain/business fact is promoted; source roles are observed provenance only. |
| BDD | No | No product/user-visible behavior changes; this is a local importer CLI. |
| SSOT | No | Existing V2 source-authority SSOT remains the authority boundary; this SDD adds an import API, not a new root owner. |
| TDD | Yes | Paired regression record covers guarded import behavior. |

## Evidence

- Source hash: `bcd27bc1bcd578f9feca7c0bb83e96f674b6e3b61a2fd7786409039eb33617f2` for `current_v1_import.py` after import trusted-anchor hardening.
- Test hash: `469d7746bcf080858d8faf0f0178eee48fdf871df575404794360b06d6490024` for `test_current_v1_import.py` after adding valid-tamper/unbound regression.
- Focused tests: `python3 -m unittest experiments/v2-knowledge-module-runner-01/test_current_v1_import.py -v` → 5 tests OK.
- Compile/static/current check: `python3 -m py_compile ... && git diff --check -- ... && .lazy-harness/bin/lazy check` → OK.
- Actual import artifact: `.local/current-v1-ingestion/v1-source-capture-20261006T221053Z/result.json` sha256 `6339c0b96aa9e59b142defa2821f2d5b096637987a18f44d7265a345e804db3d`, manifest sha256 `9e34f92306d1d62bb2b6fb45cb3c00718553ce2a0b6378975ccdded2351b9a0b`, receiptFP `575f39b246507087103298e8cea9e19ffcc7a03e7d93a30675e7eac58ed56396`.
- Actual public verify/dry-run closeout: trusted bundle `/home/lazydino/dev/medivance/.local/v2-current-v1-export/v1-source-capture-20261006T221053Z/`, expected source root `/home/lazydino/dev/medivance`, verify counts 2075 inventory / 1537 objects / 1534 unique objects / 71632563 bytes; import `--dry-run` returned same 89684 pending candidates, 16245 pending parent-section links, `sourceTruthAutomatic=0`, and no artifact hash changed.
- Actual first pass counts: inventory 2075; captured eligible 1537; processed eligible 1537; unique objects 1534; structured documents 1532; structured nodes/queued uncertain 89684; links 16245; held 327; excluded 210; framework-context 1; source bytes 71632563; errors 0.
- Delta-capable importer source hash: `3355979eadaf79ac8310d7e5d015546bd9dcb9fbfcd4a61a41c3a463cb72bfa1` for `current_v1_import.py`; review overlay source hash: `11a1a08bb552772758eaa7bd003801e8f1295eaaf5ffd48c24d477d62b765692` for `current_v1_review.py`; usage adapter hashes `brief.py` `cdfb8ef614ace1c406a2514dbc5faf3813d7682feb69870ae0958b600e89b8e6`, `source_generation.py` `89ce227ff8bc6ab873abf09399c9e06fde7a4b9109320def0db746b322cb4cc3`; review test hash `fa6c87ecff80b1afc7983a5e363555f7c0d541b447dd5641b5a09829ec82e72d`; import test hash `9c98d8bf26d4791930087b071d781b4820cac6b31b895a55e860c47841fec9ff`.
- Actual review overlay artifact: `.local/current-v1-review/v1-source-capture-20261006T221053Z-review-actual-02/progress.json` sha256 `2531e179c2e723342f9407c5dd19eb55adc942b3352b63c1253cb9972525ff21`; cursor sha256 `349753ff8400e0b012149cf3e1d6be6c0e7bdd137599d9fe2f923182ace08d85`; approval receipts sha256 `84c95775e64c96ce635ebe4b4b7d59c9169606867277ed1c618a3266ecc94d23`.
- Actual review overlay final counts under user-confirmed cumulative cap 4244: 89684 candidate IDs terminal / 0 remaining; 87102 groups processed / 0 remaining; all 1532 candidate source documents covered by terminal candidate IDs; 85434 structurally deferred candidate IDs (84781 source-class/not-business + 653 nonclaim structural terminal); 4244 configured proposer calls; 4242 reviewed model groups; typed Jev verifier statuses 4247 supported / 390 uncertain / 263 unsupported / 197 malformed; 2 source-error candidate IDs; no pending model groups, no truth promotion; stop reason `complete`. Provider usage retained cost metadata only (`cost_usd` total observed 0.8118340600000021); token fields absent remain unknown; Jev cost remains unknown.
- Resume replay guard fix evidence: `current_v1_review.py` now seeds `processed` from terminal `batchreceipts.jsonl` rows as well as `cursor.json`, so an interrupted wave with appended reviewed/deferred rows but stale cursor does not resend paid completed groups; focused `test_current_v1_review.py` added `test_review_resume_trusts_terminal_receipts_when_cursor_is_stale` and `python3 -m unittest experiments/v2-knowledge-module-runner-01/test_current_v1_review.py -v` ran 7 tests OK.
- Actual heldunsupported delta import: trusted bundle `/home/lazydino/dev/medivance/.local/v2-current-v1-export/v1-heldunsupported-delta-20261007T002446Z/`, manifest sha256 `564a403511a62d7ca250d4ea3d2cf1b45a0799f9c7ee11bb974141533d7d744a`, parent manifest sha256 `9e34f92306d1d62bb2b6fb45cb3c00718553ce2a0b6378975ccdded2351b9a0b`, result `.local/current-v1-ingestion/v1-heldunsupported-delta-20261007T002446Z/result.json` sha256 `5f0fad82fd313d17d459a346d669bf6bde1dd34b9dcfaab7b244e29627368b4a`.
- Delta counts: 327 selected; 16 structure-ready eligible documents became 161 pending structural candidates with 145 parent-section links; 301 linkage-only/notknowledge, 1 requires-tool, 2 needs-human/private-excluded, and 7 safety-excluded rows were preserved as terminal metadata; remaining unprocessed 0; sourceTruthAutomatic 0.
- Actual delta review overlay: `.local/current-v1-review/v1-heldunsupported-delta-20261007T002446Z-review-actual-01/progress.json` sha256 `2ae50e164b46ae420f15b384cb2d2ebdaa32677639c6d7531c039f3cf83f0b6a`; 161 groups processed, 159 structurally deferred, 2 configured proposer calls on project-document HTML sources, 0 supported semantic candidates, stop reason `complete`, no canonical promotion.

## Discovery capture

- Captured vs structured vs semantic-confirmed are separate states.
- Whole-corpus first pass completion means eligible captured sources were processed and dispositioned; it does not mean all source facts are absorbed into V2 semantic memory.

## Approved persistent candidate integration — payload audit

The user approved registering eligible saved source-supported claims as `candidate`, followed by existing scoped embeddings and portable retrieval. This is not human/business truth promotion. The earlier interpretation that the store requires `confirmed` was incorrect: `migrations/0001_apply_form.sql` defines `fragment_confidence` as `confirmed|candidate|contested`; its default does not prohibit explicitly storing `candidate`. `migrations/0002_search_and_cost.sql#knowledge.search_fragments` and `knowledge.expand_group` expose stored confidence and do not filter candidates out. No schema/staging-table change is justified by that default or the canonical-store comment.

A read-only audit of the supplied `v1-source-capture-20261006T221053Z-review-actual-02` artifacts found a separate payload gap, not a confidence conflict:

- `results.jsonl` SHA-256 `82cd557ea154cec34ca46a04ba5b56d68f8423f4185afe6499c3efe045432a9c`: 4242 group rows; 4247 supported, 390 uncertain, 263 unsupported, 197 malformed outputs.
- All 4247 supported outputs have `claimHash`, `quoteHash`, `facet`, `relation`, `status`, and `verifier`, but **zero** retain `claim`, `text`, `source_quote`, `quote`, or `proposal`.
- `current_v1_review.py#verify_candidates` hashes and discards proposal claim/quote strings; `run_pipeline` persists those hash-only verified outputs. `model-role-calls.jsonl` explicitly records `rawOutputStored=false`.
- Existing first-pass `candidates.jsonl` contains original structural text, not the generated reviewed claims. A streaming exact-hash recovery probe over 89684 candidates found only 5 unique supported claim hashes matching their linked original candidate text or individual lines (4234 distinct supported claim hashes overall). This is not exhaustive substring recovery and does not establish quote binding, ownership eligibility, or registration eligibility for those 5. Do not treat the original span as the reviewed claim or attach a different text to its claim hash.
- Original ingestion hashes: candidates `51af31fcc3fea7f51155088b1722648d91ea3f2f96ca203d4d1352e83923ca9b`; references `50eb369a5d886f01f4f9dcfcf84155f0b273c1f3518dafaf5ba8ea556af2577e`; ledger `9bdab54cac627abc14c077c56b20d4d8850052464a7c689eda1234532fa2131b`; result `6339c0b96aa9e59b142defa2821f2d5b096637987a18f44d7265a345e804db3d`. These artifacts were read only.

Acceptance ledger for this attempt: confidence semantics verified; saved payload audit performed; trusted bundle revalidation/host ownership/registration, public preview/apply/idempotence, embeddings/vector readback, oracle retrieval, and isolated-config portability **not executed**. No DB, proposer, verifier, embedding or retrieval-model calls were made. No integration implementation or completed cross-PC result is claimed. Exact hash-matching claim/quote payload must be available before these saved verdicts can be used as registration evidence; source-text substitution or regeneration is not implicitly approved. Existing cap and artifact immutability remain unchanged.

Discovery capture: this is a bounded evidence capsule in the existing primary ingestion contract, not a new truth-promotion rule or a prohibition on searchable candidates. The audit adds no public API, source symbol, graph edge, product behavior or configuration. The existing Implementation map points to the verified review writer; store/search symbol references above document the corrected confidence interpretation.


## Scoped reference candidate registration API

The original importer remains local-only. The separately approved consumer `current_v1_register.py` accepts `recover|validate|preview|apply|embed`, with required `--receipt`, `--receipt-sha256`, `--ingestion`, `--bundle`, `--host`. Recovery additionally requires the receipt's exclusive `--review-dir`; other commands require `--results` and separately trusted `--results-sha256`. No credential/DSN CLI flag is added. Existing private V2 config owns the runtime DB target, provider/model and dimensions; local DB targets are rejected for this remote pilot.

A receipt authorizes reference use for exact snapshot root/version/manifest, paths, group IDs and host, not source authorship. The source-authority SSOT owns that distinction. Receipt/results digests and snapshot bytes are validated before DB/model effects. Only complete safe supported claim+exact-quote payloads with matching hashes, claimFP and source proof can be registered. Old hash-only, malformed, uncertain, unsupported, unapproved/foreign/tampered inputs are excluded or rejected. No confirmed-only gate, schema migration, global configuration override or original-document edit is introduced.

Recovery reserves proposer/judge calls before each invocation, at most 50 each, with no automatic retry or directory replay; existing configured proposer and one-attempt Jev transport are reused. Results preserve normalized text, verifier proof, source range/version/ownership and model profile without raw output. `preview` is write-free; `apply` uses host-scoped locking and stable fragment IDs, refusing conflicting existing rows. Explicit candidate confidence, original ownership uncertainty, approved reference-use receipt hash and truthPromotion:none are persisted in existing `knowledge.fragment.source`. Fragment history remains owned by existing triggers. `embed` uses existing scoped `backfill_embeddings(..., variant="ctx-v1", fragment_ids=...)`, matching normal public retrieval's variant; no subject work or global backfill.

Implementation map delta: `experiments/v2-knowledge-module-runner-01/current_v1_register.py#context`, `#recover`, `#preview`, `#register`, `#main`; `worker_tools.py#_attach_domain` / `#_render` expose candidate confidence and bounded reference provenance in normal public search. Protection: `test_current_v1_register.py#RegistrationTests`. Primary acceptance capsule is the paired ingestion TDD; authority delta is `.lazy-harness/ssot/v2-knowledge-module-source-authority.md`. Generated indexes remain derived/non-authoritative.

## Portable source delivery API

For the user-approved cross-PC deliverable, `portable_source.py build --output NEW.tar.gz` packages only its explicit runtime/docs/placeholder allowlist, not the repo or corpus. `verify --bundle FILE --sha256 TRUSTED_HASH` checks archive and per-file/source-delta hashes; `extract --bundle FILE --sha256 TRUSTED_HASH --destination NEW_DIRECTORY` validates before writing and rejects links/traversal/unexpected members/overwrites. `SOURCE-MANIFEST.json` binds git base revision, current file SHA-256/size, base SHA-256, added/modified/unchanged classification, and aggregate sourceDigest. SHA-256 is integrity against a separately trusted digest, not publisher authentication.

`portable_probe.py --host EXACT_HOST [--vector]` requires an explicit private `LH_KNOWLEDGE_CONFIG`, checks host equality/registration and remote target binding, reports count/revision/model/dimension metadata plus the actual public CLI domain readback without credentials or corpus text. Optional vector query is not claim verification, passage generation or oracle correctness. Pi CLI path is resolved relative to the loaded extension, not the author's checkout. Public `knowledge_search`/`more`/`brief` names and config precedence remain unchanged. Installation uses module `INSTALL.md` read-only path; no root v1 installer, migrations or systemd units are included or run. Evidence and limitations live in the paired TDD portable follow-up.

## Structured review payload persistence (approved bounded recovery repair)

The user subsequently approved fixing payload loss plus a NEW at-most-50-source-group recovery/vector pilot, with at most 50 proposer groups and 50 corresponding judge invocations, immutable original corpus/old reviews, explicit candidate confidence and unchanged truthPromotion:none. This supersedes the earlier audit's lack of regeneration approval; it does not grant authority to uncertain/private sources.

New review results/receipts persist bounded structured `claim` and EXACT `source_quote`, their SHA-256 values, verifier choice/probabilities, per-claim `claimFP`, and source proof (root/version/manifest/document/span/review/ownership). Raw provider output and private prompts remain unlogged. Claims are bounded to 4000 characters, quotes 8000, relations 120; at most 16 proposals per group. Empty, unbound, unsafe or malformed payloads cannot receive supported payload status. Both review and configured Jev HTTP transport receive the entire accepted strings, never a verified prefix with unchecked tails.

`payload_status(candidate, span)` preserves compatibility with old hash-only rows as `payload_missing`; only matching complete source-supported payload can return `eligible_payload`. That result is not source-authority or host-registration approval. `line_span` rejects an empty trusted span instead of substituting untrusted candidate text and hashes the actual capped span. `capture_audit.make_judge(..., max_attempts=1, text_limit=None)` is used only by this review entrypoint; unrelated callers retain prior defaults.

Implementation map delta: `current_v1_review.py#safe_payload_text`, `#payload_status`, `#verify_candidates`, `#line_span`, `#run_pipeline`, `#make_judge_from_config`; `capture_audit.py#make_judge`; protected by `test_current_v1_review.py#CurrentV1ReviewTests`. Primary evidence, ownership blocker and incomplete remote/vector acceptance are in `.lazy-harness/tests/current-v1-candidate-ingestion.md#payload-loss-repair-and-bounded-recovery-checkpoint`.

