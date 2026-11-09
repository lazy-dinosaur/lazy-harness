# v2 설치·런타임 설정 현황과 설치형 계획

## Rule digest

- Status: draft
- Layer: planning
- Scope: host-project
- Aliases:
  - v2 install
  - knowledge.json
  - OpenRouter 키 설정
  - 설치형 v2
- Applies when:
  - v2 지식 모듈(Jev·임베딩·DB)을 다른 PC에 설치하거나 키·DB 연결을 바꿀 때
  - v2 install.sh/README 를 설치형으로 고칠 때
- Must:
  - 키·DB 비밀번호는 git 에 넣지 않고 knowledge.json(600) 한 곳을 정본으로 둔다(아래 미결정 Q1 확정 전까지는 현황 유지)
  - 설치 절차를 바꾸면 이 문서의 현황표를 같이 갱신한다
- Must not:
  - 키 값·DB 비밀번호를 기록·커밋·출력하지 않는다(앞 6자·해시만)
- Related records:
  - `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
  - `.lazy-harness/planning/v2-knowledge-module-open-gaps.md`

## 1. 현재 실제 구성 (2026-10-05 이 PC 실측, 값은 비공개)

**키는 OpenRouter 키 하나**(sk-or-…, sha256 앞 8자 4522a0e4)이고, 같은 값이 세 곳에 저장돼 있다:

| 저장 위치 | 항목 | 누가 읽나 |
|---|---|---|
| `~/.config/lazy-harness-v2/knowledge.json` (권한 600, git·dotfiles 밖) | `jev.api_key`, `jev.base_url=https://openrouter.ai/api`, `jev.model=~typesafe/jev-latest`, `embed.provider=openrouter`, `db_url`(Supabase 서울 pooler, 비밀번호 포함), `default_host=lazy-harness-v2` | v2 runner 의 `config.py` — systemd 서비스(digester/backup)는 이것만 씀 |
| `~/.config/fish/apikeys.fish` (`config.fish:122` 에서 source, git 밖) | `TYPESAFE_API_KEY`, `TYPESAFE_BASE_URL`(=openrouter), `OPENROUTER_API_KEY`, `OPENROUTER_API_KEY_FREE` | fish 에서 실행한 runner 스크립트(환경변수가 knowledge.json 보다 우선), Pi 의 pi-jev 확장(`/login jev` 없음 → `TYPESAFE_API_KEY`) |
| `~/.pi/agent/auth.json` | openrouter 등 Pi 모델 프로바이더 로그인 | Pi 본체 모델 호출(v2 runner 와 무관) |

- 사용 흐름: `config.py` 가 값마다 **환경변수 → knowledge.json → 기본값** 순으로 결정. 매핑 `TYPESAFE_API_KEY→jev.api_key`, `TYPESAFE_BASE_URL→jev.base_url`, `LH_JEV_MODEL→jev.model`, `LH_KNOWLEDGE_DB_URL→db_url`, `LH_EMBED_PROVIDER/URL/MODEL_DIR→embed.*`, `LH_KNOWLEDGE_CONFIG`=설정 파일 경로.
- Jev 판정: `digest_driver.py` 등이 jev_api_key/base_url/model 로 OpenRouter 호출. 임베딩: `embed.py:96` 이 같은 jev 키·주소로 OpenRouter `intfloat/multilingual-e5-large` 호출(provider=openrouter). 로컬 e5-small 서비스 `lhv2-embed` 는 provider=local 일 때만 필요 → 현재 꺼져 있어도 정상.
- DB: 정본은 원격 Supabase `lazy-harness-knowledge`(ref ukqvtvbvpwdyyltjjclm, ap-northeast-2, Lazydino 조직 Pro) — Session pooler(IPv4, 5432; 이 PC 는 IPv6 없음), 스키마 `knowledge`·`rules`, 마이그레이션 0001~0014 적용 확인(2026-10-05, MCP 읽기 SQL), pgvector 0.8.2. 스키마 변경은 Supabase MCP `supabase_lazydino` 로. 이관 적재 스크립트(`.local/mig01/load*.py`)만 환경변수로 일회용 로컬 컨테이너를 덮어씀.
- 키를 바꿀 때는 위 세 곳(knowledge.json, apikeys.fish 의 TYPESAFE_/OPENROUTER_)을 모두 바꿔야 한다.

## 2. 다른 PC 에서 같은 세팅에 필요한 것 (현재는 전부 수동)

1. v2 저장소 clone만으로 uncommitted 구현은 전달되지 않는다. 사용자가 확인한 cross-PC acceptance에 따라 `experiments/v2-knowledge-module-runner-01/PORTABLE.md`의 allowlisted source bundle을 별도로 전달한다. release/push 없이 정확한 dirty runtime bytes + source delta manifest를 검증한다.
2. Python 3 + `psycopg`(3) 또는 `psycopg2` — requirements 파일 없음. `pytest`(테스트). CLI: `pg_dump`(backup.py), `docker`(일회용 DB·backup 일부), `git`.
3. 기존 개인 설정을 번들에 복사하지 않는다. 공개 `knowledge.example.json`을 기반으로 새 mode-600 설정을 소스 디렉터리 밖에 만들고 기존 remote DSN/key와 정확한 corpus host를 비공개로 입력한다. `LH_KNOWLEDGE_CONFIG`로 선택하며 provider/globalcfg는 변경하지 않는다.
4. (fish 를 쓰면) `apikeys.fish` 에 TYPESAFE_*/OPENROUTER_* — 없으면 knowledge.json 만 쓰므로 runner 는 동작, pi-jev 는 `/login jev` 또는 `TYPESAFE_API_KEY` 필요.
5. DB: 같은 Supabase 를 쓰면 접속만, 새 DB 면 `migrations/` 를 순서대로 적용(pgvector 필요).
6. systemd user 유닛: `runner/deploy/lhv2-{digester.service,digester.timer,backup.service,backup.timer,embed.service}` 를 경로 수정 후 `~/.config/systemd/user/` 에 복사·enable. 현재 이 PC 는 digester.timer·backup.timer active, embed inactive.
7. provider=local 로 갈 때만 `~/.local/share/lazy-harness-v2/e5-small`(모델+uv venv, onnxruntime 1.23.2·tokenizers 0.22.2·numpy 2.3.5, sha256 고정).

**설치 정본 = `experiments/v2-knowledge-module-runner-01/INSTALL.md`** (에이전트용 단계별 설치, 각 단계 check 포함). 2026-10-05 보강: Supabase 프로젝트·Session pooler, embed.provider=openrouter 기본(단계 2 생략), default_host, 0009~0014 마이그레이션(원격 적용 확인), 같은 DB 쓰는 두 번째 PC 경로, Pi 쪽 키(§7 pi-jev·fish apikeys.fish·auth.json), backup 유닛 제거. 이 문서는 현황·결정 질문만 두고 절차는 INSTALL.md 를 따른다.

**공백**: v2 루트 `install.sh`(230줄)·`README.md` 는 v1 하네스 설치 내용뿐이라 INSTALL.md 를 가리키지 않는다(설치형 Q3 에서 결정). 이전 v1 이름공간 파일 `~/.config/lazy-harness/knowledge-db.env`(600) 가 남아 있으나 v2 코드는 읽지 않는다(삭제 여부 미결정).

## Portable source delivery — confirmed cross-PC acceptance

사용자 정정: 로컬 uncommitted 구현은 clone/install에 포함되지 않는다. 따라서 코드 전달 artifact가 cross-PC acceptance의 일부이며 release/push가 아니다. 원본 Med snapshot/review payload, `.env`, 개인 config/DSN/credential, `.local` 전체 복사는 금지한다. 기존 installer 정본은 여전히 module `INSTALL.md`; root v1 `install.sh`는 이 경로에 사용하지 않는다. 읽기 전용 두 번째 PC에서는 service/poller/migration을 실행하지 않는다.

### Implementation map

- `experiments/v2-knowledge-module-runner-01/portable_source.py#build` / `#verify` / `#extract`: 48-file exact allowlist, AST local-import closure guard, deterministic tar.gz, HEAD + per-file base/current SHA-256 delta manifest, safe fresh-directory extraction.
- `portable_probe.py#probe`: 명시적 새 config와 exact host로 existing remote DB의 read-only count/revision/embedding metadata + normal `knowledge_cli.py domain` readback. 출력은 corpus text/DSN 없이 요약만.
- `pi-extension/knowledge.ts`: CLI 경로는 설치된 extension 파일 기준 `new URL('../knowledge_cli.py', import.meta.url)`로 결정한다. 기존 author checkout 절대경로 의존 제거.
- `PORTABLE.md`, `INSTALL.md`, `README.md`, `knowledge.example.json`: 공개 전달/검증/새 설정/normal search·more·Pi 사용 경로.
- 보호 테스트: `test_portable_source.py#PortableSourceTests`; primary evidence: `.lazy-harness/tests/current-v1-candidate-ingestion.md#portable-source-delivery-follow-up`.

Rule placement: 별도 operating rule/policy를 신설하지 않고 기존 설치 현황 record에 사용자가 확인한 전달/소유권 경계를 누적한다. 같은 원격 corpus 읽기 테스트는 physical second-PC 또는 Med 복구 완료를 뜻하지 않는다.

## 3. 설치형 결정 질문 (미결정 — 사용자에게 물을 것)

- Q1 키 정본: knowledge.json 하나로 통일(fish 의 TYPESAFE_* 제거) / 환경변수 우선 유지 / OS 키링.
- Q2 DB: 사용자별 Supabase 프로젝트 / 로컬 docker Postgres(볼륨) / 둘 다 선택.
- Q3 설치 방식: `install.sh` 대화형(키·DB URL 입력→knowledge.json 생성→migrations→systemd) / Pi 패키지 설치 시 자동 / 수동 문서만.
- Q4 Python 의존성 고정: requirements/pyproject + uv venv 로 고정할지.
- Q5 임베딩 기본값: openrouter(키 필요, 설치 가벼움) / local e5-small(오프라인, 모델 다운로드).

## 4. 이관 임시 DB 백업 (2026-10-05 수행)

일회용 컨테이너는 `--rm`·볼륨 없음이라 멈추면 데이터가 사라진다 — 일일 `lhv2-backup` 은 knowledge.json 의 정본 DB 만 백업하므로 포함 안 됨. 그래서 수동 백업:

- `~/.local/share/lazy-harness-v2/backups/mig01/lh-mig01-load-202610051109.dump`(43MB), `lh-mig01-load2-202610051109.dump`(68MB), pg_dump -Fc, 디렉터리 700·파일 600, `pg_restore -l` 로 각 33개 테이블 데이터 확인.
- 컨테이너 접속(스크립트 `.local/mig01/load2.py` 와 동일): 이미지 `public.ecr.aws/supabase/postgres:17.6.1.134`, 사용자 postgres / 비밀번호 `localtest`(로컬 전용 일회용), load2 = 127.0.0.1:33490, load = 127.0.0.1:33489.
- 복원: 같은 이미지로 새 컨테이너를 띄우고 `docker exec -i <name> pg_restore -U postgres -d postgres --clean --if-exists < <dump>`.
