# SSOT — V2 runtime database target binding

Status: active
Layer: SSOT

## Rule digest
- Status: active
- Layer: SSOT
- Scope: host-project
- Aliases:
  - runtime database target binding
  - RuntimeDBContext
- Applies when: a V2 CLI or callback factory selects a database target and downstream source-review, metadata-repair, correction, hint, queue, or receipt callbacks may run.
- Must: bind one explicit runtime target at entry; pass the same immutable `RuntimeDBContext` through callbacks; keep that binding independent of later config reloads/mutation; validate parsed endpoint identity before any connector/model call; redact connection details from errors/provenance.
- Must not: fall back to global/private `config.load()` after a caller-selected target exists; infer/resolve hosts with DNS; permit `hostaddr`, service routing, multihost targets, or environment redirection to silently change the target; hardcode pilot host/port/database globally.

## Contract

The private V2 `knowledge.json` / environment config remains the default owner of `db_url`. An invocation may instead explicitly supply a DSN. Entry code binds that selected target once into the frozen `runtime_db.RuntimeDBContext`; the context stores the DSN privately, the parsed endpoint identity, and a non-secret provenance label. Callback factories require that context and freeze it into their closure. A callback context and its caller must be the same context object; missing or mismatched bindings fail before model/driver use.

Endpoint parsing uses the installed libpq/psycopg parser for keyword conninfo and URL parsing for PostgreSQL URLs. Endpoint identity is parsed (host, port, database, user), never substring-matched and never compared using credential text. Host, port, database, and user must be explicit; libpq/URL defaults are rejected rather than treated as a concrete route. `hostaddr`, service-based routing, multihost targets, and any ambient PGHOST/PGHOSTADDR/PGPORT/PGDATABASE/PGUSER/PGSERVICE/PGSERVICEFILE routing are rejected at bind and rechecked at tick/reviewer/model/writer boundaries. `RuntimeDBContext` validates its endpoint against its own DSN during direct construction, so a supplied label cannot disagree with the connector target. No DNS preflight or connection is performed by binding.

## Implementation map
- `experiments/v2-knowledge-module-runner-01/runtime_db.py#RuntimeDBContext` / `bind_runtime_db` — offline parser and immutable binding.
- `experiments/v2-knowledge-module-runner-01/poller.py#tick` / `configured_source_reviewer` — validates and shares one callback context; callback configuration is a frozen snapshot.
- `experiments/v2-knowledge-module-runner-01/knowledge_cli.py#main` / `review_cmd` — explicit `--dsn` runtime choice propagates to review helpers.
- `experiments/v2-knowledge-module-runner-01/test_runtime_db_isolation_offline.py` — installs connector/socket/process guards before project imports and tests synthetic target routing, mutability, CLI handoff, and fail-closed parsing.

## Parent131 fixed experimental alias ownership (Source-only)

User-confirmed §33 adds only `pilot-area-10-unit1-current` to the existing exact-owned unit-first prototype support. Storage map: home=`experiments/v2-knowledge-module-runner-01/scale-04/pilot-area-10-unit1-current`, host=`medivance-g16-scale04-pilot-area-10-unit1-current`, container=`lh-g16-scale04-pilot-area-10-unit1-current-local`; raw inputs remain the source `scale-04/v1` root and unchanged PILOT_TEN. These are declared paths, **not created resources**. Explicit existing prior-cash input, started-state immutability, exact state-plan digest and localhost DSN remain mandatory; alias is not a fresh cash allocation. Frozen scopes/ledger/SDK/auth/run5 remain read-only. RuntimeDBContext general target semantics above are unchanged; no new default DB/env/config key or remote permission.

Implementation map delta: `experiments/v2-knowledge-module-runner-01/scale-04/prepare.py#PRIOR_REQUIRED_SCOPES/#prepare/#source_home` → `scale-04/local_db.py#database/#_owned_unit_first_plan/#apply_unit_first_schema` (same runner prefix). Protection=`scale-04/test_isolated_scope_offline.py#CurrentAlias`; cross-layer=Planning §33, `.lazy-harness/tests/v2-active-absorption-contracts.md`, existing schema-delta SDD; graph/index=`kg_g16_current_unit1_source_phase1`. Only these support/test/local evidence surfaces may change; real provisioning/admission/ingress stays Todo135/Parent-owned and unapproved. Standard not started in Phase1.

## Boundaries
- This invocation-only binding does not alter private config defaults or authorize any remote/pilot access, migration, rollback, or write.
- The incident's external database state remains UNKNOWN; existing incident evidence is retained read-only.
- Full regression is deferred because the normal fixture runner launches Docker/database/network services; the standalone guarded offline test is the only runtime test in this repair.
