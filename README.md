# Lazy-Harness

AI-first development harness that turns project knowledge, decisions, behavior, tests, and recovery rules into a living framework.

> Status: standalone source-of-truth repository extracted from Medivance dogfooding, with framework self-test and host sync validation passing.

## What this repo is

`lazy-harness` is a portable `.lazy-harness/` framework body plus project-local operating rules for AI coding agents.
It is designed so an agent must consult the host's records before changing code, then preserve newly confirmed knowledge as structured records.

Core goals:

- **Context-first work**: DDD, SDD, BDD, TDD, ADR, and SSOT records guide every change.
- **Progressive knowledge graph**: conversations and implementation discoveries become candidate records, then confirmed graph-backed knowledge.
- **Regression resistance**: fixes require regression registration and protection evidence.
- **Portable host sync**: the canonical framework in this repository syncs into real host projects such as Medivance.
- **Pi-first runtime**: Pi is the stable primary runtime; OMP uses the same package core as an Experimental integration.

## Repository layout

```text
.
├── AGENTS.md                 # Root agent policy, mirrors lazy-harness behavior rules
├── README.md                 # GitHub-facing project overview
├── package.json              # Minimal package metadata and test hook
├── src/                      # Small fixture/source surface for framework tests
├── tests/                    # Test fixtures for lazy-harness behavior
└── .lazy-harness/            # Canonical framework body, source of truth
    ├── AGENTS.md             # Installed host agent instructions
    ├── README.md             # Full framework documentation
    ├── framework/            # Framework contract and principles
    ├── decisions/            # ADRs and retained decision history
    ├── domain/               # DDD records
    ├── spec/                 # SDD records and platform specs
    ├── behavior/             # BDD scenarios
    ├── tests/                # TDD plans and mappings
    ├── ssot/                 # Single-source-of-truth records
    ├── knowledge/            # Progressive knowledge graph stores
    ├── manifests/            # Init/sync manifests and skills
    ├── hooks/                # Lifecycle and git hooks
    ├── scripts/              # Doctor, self-test, sync, trigger tooling
    └── schemas/              # JSON/XML schemas
```

## Source-of-truth rule

Framework development happens in a source checkout of this repository. The checkout can live anywhere on each computer.

Dogfooding hosts, for example `/path/to/host/.lazy-harness`, are installed copies.
Do not treat host copies as source. Update them via `lazy-sync` from the source checkout or `lazy update`.

## Install into a host project

This repository is public and the installer is intentionally generic and secret-free.

## Cross-platform prerequisites

Install these before running the installer on a new computer:

- macOS: Bash is already available; install Git and Python 3 with Xcode Command Line Tools/Homebrew, then install Bun.
  ```bash
  xcode-select --install  # if git is missing
  brew install git python@3
  curl -fsSL https://bun.sh/install | bash
  ```
- Debian/Ubuntu:
  ```bash
  sudo apt-get update && sudo apt-get install -y git python3 curl unzip
  curl -fsSL https://bun.sh/install | bash
  ```
- Fedora:
  ```bash
  sudo dnf install -y git python3 curl unzip
  curl -fsSL https://bun.sh/install | bash
  ```
- Arch:
  ```bash
  sudo pacman -S git python curl unzip
  curl -fsSL https://bun.sh/install | bash
  ```

The installer checks `git`, `bun`, and `python3` before mutating the target. Pi/OMP integration additionally requires the chosen agent binary (`pi` or `omp`) on `PATH`; Google ADC MCP imports require `gcloud` only for `authProviderType: "google_credentials"` bridges.

From the target project's git root:

```bash
curl -fsSL https://raw.githubusercontent.com/lazy-dinosaur/lazy-harness/main/install.sh | bash
```

Or from a local checkout:

```bash
./install.sh --target /path/to/host
```

Useful options:

```bash
./install.sh --target /path/to/host --dry-run
./install.sh --target /path/to/host --force
./install.sh --target /path/to/host --skip-hooks
./install.sh --target /path/to/host --source /path/to/lazy-harness --force
```

The installer keeps a persistent framework source clone at `~/.cache/lazy-harness/source` by default. That lets future `lazy-sync` operations know which source checkout the host was installed from.

After framework installation, `lazy init` or `lazy agent activate` creates private project-local Pi/OMP activation pointers and Pi skill settings. Pi is the stable primary runtime; OMP remains Experimental. Jcode integration is decommissioned by ADR 0059.

### Monitoring (optional)

Monitoring is **off by default**. Installation prepares its pinned Git submodule and runs
`bun install --frozen-lockfile` at the source root and in `vendor/lazy-harness-monitoring`
before package registration; it never enables observe or grants a model budget.
Existing clones can be repaired with `git submodule update --init --recursive vendor/lazy-harness-monitoring`
and the two frozen installs, or by rerunning `lazy pi install`. Dry-runs only preview preparation.
The Pi extension remains loadable without monitoring files/dependencies. Explicit observe with
an unavailable module stays off with one notice and `/monitoring status` reason
`monitoring_module_unavailable` plus a repair hint.

After approving observe and its budget, run **from the host project**, never a shared/upstream checkout:
```bash
lazy monitoring enable --dry-run
lazy monitoring enable
lazy monitoring config
# In Pi: /reload, then /monitoring status
# Later: lazy monitoring disable, then /reload
```
Pi also offers `/monitoring enable` and `/monitoring disable` with the same defaults/validation and
an explicit reload reminder (never auto-reloads). Enable admits existing ownership + ADR 0062 records,
skipping missing defaults with a notice. Non-lazy-harness host projects automatically select from their
own direct `.lazy-harness/ssot/*.md` and `.lazy-harness/decisions/*.md` records when no defaults or
explicit `--doc` are selected (also with `--no-default-docs` alone), using the global catalog limits.
If none qualify, enable refuses with `no_catalog_documents` and writes nothing. Add a small UTF-8
record under those directories or pass `--doc PATH`. After updating an existing empty catalog, run
`lazy monitoring enable --force`, review its diff, then `/reload`. Empty catalogs remain off and
make zero classifier calls; runtime never silently expands an existing project catalog.
Default reservations: 100 calls, concurrency 1, queue 2,
1,000,000 tokens, USD 0.05. The command itself makes no model calls; observation after reload can spend
within that budget. Use repeated `--doc PATH`, `--no-default-docs`, `--calls N`, `--usd X`, or
`--read-format F` to customize. Existing files require `--force` after reviewing the displayed diff.
Read format detects the hashline package in Pi settings, otherwise uses plain Pi read text.
Manual-file fallback: see the [SDD configuration contract](.lazy-harness/spec/platform/monitoring-thin-consumer.md#configuration-manual-file-fallback).

**Per-session status:** `/monitoring status --save` immediately saves a private snapshot for the
current Pi session. Observe mode also saves at input boundaries (at most once per 60 seconds) and
best-effort on shutdown. Snapshots are outside Git (0600 files / 0700 directory), retained for
14 days with at most 16 session files; old `status-latest.json` is read only as legacy/session-unknown.
`lazy monitoring report` shows a **Sessions** breakdown plus at most eight recent snapshots and the
all-session sample summary. Session windows, counters and budgets are independent; budgets are
**per session**, so totals scale with open sessions. The project daily log cap remains shared.
Reports use sample-local `s-1..N` labels by default, not session hashes; `--show-identifiers` explicitly
adds eight-character session hash prefixes. Package HEAD distinguishes stale-code samples.

### Global monitoring allowlist (macOS/Linux)

Instead of creating per-project files with `lazy monitoring enable`, explicitly allowlist projects:

```bash
lazy monitoring enable --global --project /absolute/path/to/project --dry-run
lazy monitoring enable --global --project /absolute/path/to/project
# --project without a value uses the current host root:
lazy monitoring enable --global --project
lazy monitoring config
# In each open Pi project: /reload, then /monitoring status
lazy monitoring disable --global --project /absolute/path/to/project
# Remove the entire global file (shows it first):
lazy monitoring disable --global
```

**Consent:** conversation excerpts of allowlisted projects are sent to **OpenRouter Jev** during
judgement after reload. Enable/config/status themselves make no model calls. Budgets are **per
session**, not a global account cap: totals scale with open sessions. First global enable prints this notice.

Global config is `$XDG_CONFIG_HOME/lazy-harness/monitoring.json`, falling back to
`~/.config/lazy-harness/monitoring.json` (file 0600, directory 0700). Bare CLI `enable --global`
creates/updates defaults only; it does not enroll any project. Adding/removing allowlist entries preserves
other projects and defaults; replacing defaults requires `--force` after reviewing the diff.
`--all --i-understand` explicitly enables all projects; `all` is false by default. A project cannot be
excluded while `all:true`; remove the global file first. Global mode never writes project files.

At startup, a project `.lazy-harness/monitoring-attach.json` **wins entirely**, even if off or invalid.
Otherwise, only realpath-matching allowlisted roots (or explicit `all:true`) use global defaults.
The automatic catalog considers direct `.lazy-harness/ssot/*.md` and `decisions/*.md`, preferring
`## Rule digest`, then smaller files, then path. It admits no symlinks, at most 16 documents,
8 KiB each and 12 KiB total; no eligible documents means off with `no_catalog_documents` and no calls.
Use a project file for a custom catalog. Config shows source, membership, selected paths/bytes and validation;
Pi status adds `configSource` (`project | global | off`) and `configReason`.

In Pi, `/monitoring enable --global` and `/monitoring disable --global` add/remove **only the current
project** and remind you to `/reload`; they never reload automatically. Per-project `/monitoring enable`
and `/monitoring disable` remain available. Removing a project override can reveal an existing global opt-in.

Status distinguishes installation from readiness: `attached` means the composition is installed
and not closed; `paused` marks a pre-boundary fence; `rebuilding` means a fresh pipeline is needed
or retired work is still draining. `ready = attached && !paused && !rebuilding`. Immediately after
compaction, attached can remain true while ready is false until a valid next frame rebuilds.
These fields are metadata only, not a guarantee of available classifier budget.

**Report results (macOS/Linux):** run `/monitoring status --save` in Pi, then
`lazy monitoring report --issue` from the host project. Review first with
`lazy monitoring report --issue --dry-run` (no GitHub calls). Collection makes zero model calls;
only the explicit `--issue` submits metadata to GitHub. Reports default to a salted host label,
numbered document aliases, byte sizes/layers, generic paths and short session hashes.
`--show-identifiers` warns and restores identifying metadata; with `--issue` it also requires
`--i-understand-public`. Never paste auth.json, keys or conversation text.
Use `--out "$HOME/monitoring-report.md"` for a private file outside any Git worktree.

See the [macOS checklist](packages/lazy-harness-pi/README.md#macos-monitoring-checklist)
and the [canonical monitoring contract](.lazy-harness/spec/platform/monitoring-thin-consumer.md)
for activation, budget and privacy limits. No model calls are part of installation.

## Update an installed host

After installation, update a host from the public `main` branch with:

```bash
cd /path/to/host
.lazy-harness/bin/lazy update
```

For day-to-day use, this is the command to remember. It refreshes the cached source checkout, syncs `.lazy-harness/`, and checks or repairs Pi/OMP activation while preserving host memory.

Useful update options:

```bash
.lazy-harness/bin/lazy update --dry-run
.lazy-harness/bin/lazy update --force
.lazy-harness/bin/lazy update --ref main
.lazy-harness/bin/lazy update --source /path/to/lazy-harness --force
```

Use `--force` when the host marker is behind/divergent but you intentionally want to apply the latest framework. `lazy update` still preserves Category B institutional memory such as domain/spec/behavior/test/decision/SSOT records.

### Repair a partial install

If `.lazy-harness/` exists but Pi/OMP activation pointers or shared package surfaces are missing, run:
```bash
cd /path/to/host
curl -fsSL https://raw.githubusercontent.com/lazy-dinosaur/lazy-harness/main/install.sh | bash -s -- --force
```

Local dogfooding from a checkout:

```bash
/path/to/lazy-harness/install.sh --target /path/to/host --source /path/to/lazy-harness --force
```

## Quick validation

Run the primary framework gates from the repo root:

```bash
python3 .lazy-harness/scripts/doctor.py --profile smoke
python3 .lazy-harness/scripts/self-test.py --scope framework
```

Expected smoke output includes:

```text
lazy-harness doctor ok (smoke, scope=framework)
```

## Sync into a host project

Example dogfooding sync into another host:

```bash
cd /path/to/host
bun /path/to/lazy-harness/.lazy-harness/scripts/lazy-sync.ts \
  --from /path/to/lazy-harness \
  --target /path/to/host \
  --force
.lazy-harness/bin/lazy test
```

For a reviewed rollout that must leave host `knowledge/*.jsonl` byte-identical, add `--skip-knowledge-seeds` to `lazy sync`/`lazy-sync.ts`. Other Category A files and capability/policy seeds still sync, and the source marker still advances. For the first such rollout from a pre-flag host, invoke the updated source-checkout `lazy-sync.ts` directly (as above) because the old host parser does not recognize the new option; dry-run first, then repeat without `--dry-run`.

The sync manifest intentionally includes important explanation and instruction documents such as:

- `.lazy-harness/AGENTS.md`
- `.lazy-harness/README.md`
- `.lazy-harness/framework/framework-contract.md`
- progressive knowledge graph plan/spec/SSOT/schema files

These documents are part of the product contract, not optional extras.

## Progressive knowledge graph direction

The current design keeps human-readable layer documents and adds machine-readable graph stores:

- `.lazy-harness/knowledge/candidates.jsonl`
- `.lazy-harness/knowledge/graph-drafts.jsonl`
- `.lazy-harness/knowledge/graph.jsonl`

Canonical graph writes require confirmation. Candidate/draft capture may be automatic, but confirmed project knowledge should be traceable, typed, and conflict-aware.

See:

- `.lazy-harness/plans/progressive-knowledge-graph-pipeline.md`
- `.lazy-harness/spec/platform/progressive-knowledge-graph.md`
- `.lazy-harness/ssot/knowledge-graph-storage.md`
- `.lazy-harness/decisions/0028-progressive-knowledge-graph-backbone.md`

## Agent runtime support

Pi is the stable primary Lazy-Harness runtime. OMP remains Experimental through the shared `packages/lazy-harness-pi` core and separate wrapper UX. Active Jcode integration was removed by ADR 0059; historical records remain available to explain the earlier adapter work and the runtime-neutral improvements retained from it.

## Development notes

- Do not push host-only institutional memory back into this framework repo unless it belongs to the reusable framework.
- Keep `AGENTS.md`, README files, integration docs, schemas, specs, and manifests in sync when behavior changes.
- Run focused validation after code or framework changes.
- Do not delete legacy worktrees or host data without explicit confirmation.

## License

Private/internal unless a license is added later.
