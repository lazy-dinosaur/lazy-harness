# Pi 1.7 frame-gap and report privacy evidence

2026-11-30; user approved both now. Synthetic offline evidence only, not live macOS qualification.
Original received reports were not opened/copied; only the user-supplied content-free failure facts
were used. No project identifiers, conversations or real catalog data enter these records.

## Root cause and falsifiable trace

Host `installMonitoringPhase1` forwarded every scoped callback with `await handler(event, ctx)`.
Even awaiting undefined yields. `attachPiFrames` intentionally delivers the latest retained source
frame synchronously; the host violated that transaction boundary. Minimal deterministic trace:

1. message_update A: observer records cursor k; forwarding awaits undefined.
2. ui_prompt_start B: observer records cursor k+1; forwarding awaits undefined.
3. A resumes attach: latest frame is B, not A -> halt(missing_source_frame).
4. Another resume can deliver a later cursor -> material window source_gap.
5. Old host stop closed the observer/composition for the remaining session.

The committed concurrent-event regression failed before the fix (attached=false); with atomic
forwarding it sees all 242 frames. Dropped capture/delivery regressions separately prove next-input
rebuild, one incident row, counters and lifetime classifier budget retention. No fabricated frames.
Diagnostic observer queue overflow cannot itself remove retained source frames: attachment reads
frames, not async consumer outcomes. With a synchronous no-op diagnostic consumer, the 1000 ms
worker timer is not a source-snapshot timeout. Unknown events have no installed observer/attach
handler and do not advance the source cursor. Snapshot/payload unavailability remains visible and
now fences/rebuilds rather than permanently closing the session.

## Reproducible SDK audit

Scratch `/tmp/pi17-sdk-audit`: npm pack @earendil-works/pi-coding-agent@1.7.0 and @1.5.0;
extracted archives under v17/v15. Separate npm installs with --ignore-scripts and package-lock.json
at scratch root (1.7) and sdk15 (1.5) resolve transitive dependencies without repository lock edits.
Docs/extensions.md and dist/core/extensions/types.d.ts were diffed directly.

- No relevant event-name or event-payload-shape additions/removals between 1.5 and 1.7.
- Request order unchanged: context -> context_with_system -> before_provider_headers ->
  before_provider_request -> after_provider_response -> streaming message events.
- Tool call/execution/progress/result ordering unchanged; message_update keeps message plus
  assistantMessageEvent (text_delta etc.). Session_start/reload, compaction terminal events and
  ui_prompt_start/end surfaces are unchanged. Reload replaces the extension instance normally.
- after_provider_response documentation now explicitly includes error/retry HTTP responses;
  not in-stream errors or WebSocket transport, with provider-dependent coverage.
- UI blockedKind/blocked-overlay semantics, Markdown transformer surface/options/types, internal
  event-bus error reporting, read streaming operations and RPC idle shutdown docs changed; these
  are not source-frame shape changes. before_provider_request docs clarify incremental payloads.

Real SDK probe reused module `hosts/pi/test/support/real-sdk.ts` in scratch, with explicit SDK
imports, InMemoryCredentialStore, refresh/network disabled, fauxProvider text/tool responses,
production installMonitoringPhase1 wired to a fake classifier registry, temporary catalog/settings,
and a throwing global fetch. No network provider or real model was invoked. Traffic includes tool
progress/results, streaming, multiple turns, queued steer/followUp, actual ExtensionRunner
concurrent message_update/ui events, compaction terminal events and session.reload().

| SDK / Fabric | Before reload | Reload | Network attempts / real model calls |
| --- | --- | --- | --- |
| Pi 1.7 / none | attached, 372 frames, 6 fake judgements, 0 gaps/errors; compaction success | attached, no SDK errors | 0 / 0 |
| Pi 1.5 / none | attached, 372 frames, 6 fake judgements, 0 gaps/errors; compaction success | attached, no SDK errors | 0 / 0 |
| Pi 1.7 / installed pi-fabric 0.135.2 | loaded, attached, 370 frames, 6 fake judgements, 0 gaps/errors | attached, no SDK errors | 0 / 0 |

Fabric was loaded through its declared extension-bootstrap.js with hostSdkLoader bound to the
scratch 1.7 SDK. Its real compaction hook cancelled the synthetic model compaction; the probe
observed session_compact_failed and resumed cleanly. This is cancellation/coexistence proof,
not proof of successful Fabric-generated compaction or a real interactive macOS UI.

A scratch negative-control index restored the old await and terminal halt callback (all other
imports resolved to isolated source); the same actual Pi 1.7 runner failed with reason
missing_source_frame after 110 accepted frames / 5 fake judgements. Fixed probe: 372 frames,
6 judgements, continued attachment. The concurrency trigger is not claimed exclusive to 1.7.

## Validation

- Monitoring module unchanged at 973c975; bun test: 1021 pass, 0 fail; bun run typecheck green.
- Host focused monitoring tests, capture, Reader SDK, Pi/Bun typechecks, full self-test,
  record-lint and changed-file check are required before publication; final command totals are
  reported in the PR and delivery response, not inferred from process completion.
- No new dependencies, repository lockfile edits, module source changes or pin changes.
- No merge, issue creation/edit or commands with cwd in either shared source checkout.
- Private-by-default synthetic report tests cover salted host/title, aliases, sizes/layers,
  generic root/log/output labels, truncated hashes, opt-in warning and public-consent refusal.

Discovery capture: existing SDD/TDD/planning/graph own the durable delta. Rule placement: no new
operating policy. Direct inspection used instead of Reader due to the zero-real-model-call constraint.
