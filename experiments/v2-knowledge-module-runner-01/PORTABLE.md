# Portable source delivery (existing remote corpus, read-only)

A clone/install does **not** carry this checkout's uncommitted implementation. Transfer the source archive plus its SHA-256 through your approved file-transfer channel. This is not a release/push, DB migration, corpus export or deployment of a service. No physical second-PC test is implied.

## Build here

```sh
python3 experiments/v2-knowledge-module-runner-01/portable_source.py build --output /ABS/NEW/knowledge-runtime.tar.gz
```

The builder refuses to overwrite. Save its printed SHA-256 independently from the archive. `SOURCE-MANIFEST.json` records HEAD, each file's exact SHA-256/size, base revision hash, added/modified/unchanged delta and the aggregate sourceDigest. SHA-256 proves integrity against the independently supplied expected digest, not publisher authenticity. The archive bytes are deterministic for identical source bytes and base revision.

Explicit allowlist: runtime Python import closure, relocated Pi extension, public README/INSTALL/this procedure, transfer/probe tools and placeholder config only. No `.git`, `.env`, `.local`, snapshots, review results, Med corpus, private config, credentials, tests, caches, migration scripts, service templates or model files are included. Do not tar the checkout or copy your home/config directory.

## Receive and verify before executing

```sh
# Substitute the independently received digest and actual archive filename.
printf '%s  %s\n' '<EXPECTED_SHA256>' 'knowledge-runtime.tar.gz' | sha256sum -c -
mkdir knowledge-runtime-new
# Only after trusted checksum verification; the producer allowlists regular file members.
tar -xzf knowledge-runtime.tar.gz -C knowledge-runtime-new
cd knowledge-runtime-new
python3 portable_source.py verify --bundle ../knowledge-runtime.tar.gz --sha256 '<EXPECTED_SHA256>'
```

For a trusted existing copy of `portable_source.py`, its `extract --bundle ... --sha256 ... --destination NEW_DIRECTORY` verifies before writing and rejects traversal, symlinks, duplicates, unexpected files and overwrites. Never execute an unverified received verifier as an authenticity check.

## Existing installer path, without services/migrations

Use `INSTALL.md` §1 (Python 3.12+ and an already installed `psycopg` or `psycopg2`) and §3 config. For remote embeddings no model download, Docker, systemd or new service is needed. Do **not** run root v1 `install.sh`, migrations, poller, backup restore, or systemd setup for this read-only use. Pi CLI and provider login are optional unless using the Pi tools/brief writer; they are not bundled.

```sh
umask 077
# New private file OUTSIDE the transferred source archive; do not overwrite an existing config.
( set -C; cat knowledge.example.json > ../knowledge.private.json )
chmod 600 ../knowledge.private.json
# Edit the file privately using your editor: existing remote DSN/key, exact registered corpus host.
# Never put credentials into command arguments, shell history, logs or this source directory.
export LH_KNOWLEDGE_CONFIG="$(cd .. && pwd)/knowledge.private.json"
# Clear ambient overrides so this explicit new config is actually used.
unset LH_KNOWLEDGE_DB_URL LH_KNOWLEDGE_DEFAULT_HOST TYPESAFE_API_KEY TYPESAFE_BASE_URL LH_JEV_MODEL LH_EMBED_PROVIDER LH_EMBED_URL LH_EMBED_MODEL_DIR
python3 portable_probe.py --host '<EXACT_REGISTERED_CORPUS_HOST>'
# Optional single configured query embedding; no passage generation or claim verification:
python3 portable_probe.py --host '<EXACT_REGISTERED_CORPUS_HOST>' --vector
```

Keep `embed.provider` identical to the source PC. Compare `embeddingModel`, current embedding dimensions and `revisionFingerprint` between PCs; differing models/dimensions do not prove vector portability. A zero-row or fallback result is not vector success. An existing unrelated host is not the recovered Med host; do not relabel it. Until a Med host is actually registered, the source bundle delivers the implementation, NOT a completed Med recovery.

## Normal public reads

```sh
printf '%s\n' '{"host_id":"<EXACT_REGISTERED_CORPUS_HOST>","question":"예약 담당자 구분은?","queries":["primaryTherapistId assignedStaffId"]}' | python3 knowledge_cli.py search
# Use the actual search_id returned above, within the same private cache/config context:
printf '%s\n' '{"search_id":"<RETURNED_SEARCH_ID>","domain":"<RETURNED_DOMAIN>"}' | python3 knowledge_cli.py more
# Existing Pi loader; extension resolves knowledge_cli.py relative to its own installed file:
pi -e "$PWD/pi-extension/knowledge.ts"
```

Search/brief may invoke existing configured retrieval/Jev profiles and spend provider credits; they do not authorize re-digestion. Set a private `LH_KNOWLEDGE_PLAN_DIR` if isolating search/more caches. Do not distribute those caches. `knowledge_brief` additionally needs the already configured Pi proposer login. The current bundle is a source-delivery checkpoint: recovery registration/vector-oracle acceptance must be reported separately, never inferred from successful installation.
