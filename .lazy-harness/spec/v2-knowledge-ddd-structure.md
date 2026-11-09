# SDD — V2 지식 모듈 DDD 전체 구조 (Task384)

## Rule digest
- Status: active
- Layer: SDD
- Scope: layer-fact
- Covers: V2 지식 모듈이 따르는 DDD 전략 설계 전체 층, 각 층의 저장 방식(저장 자리 / 연결만), 각 층을 판정하는 질문
- Aliases:
  - DDD 전체 구조
  - 지식 구조 설계
  - bounded context map
- Applies when: 도메인·주어 배치 규칙, 새 도메인 생성·겹침 판정, 도메인 위 분류나 도메인 사이 관계를 설계·구현할 때
- Must:
  - 우리 "도메인" = DDD 경계 컨텍스트, "주어" = 엔티티·애그리거트로 다룬다 (용어는 바꾸지 않는다)
  - 지식 조각은 도메인 › 주어 한 자리에만 저장하고, 그 위 분류와 도메인 사이 관계는 연결로만 둔다
  - "여러 도메인이 가져다 쓴다(uses)"와 "여러 도메인을 덮는다(covers)"를 구분한다
- Must not:
  - 같은 층에 기존 도메인을 덮는 포괄 도메인을 만들지 않는다
  - 도메인 위 분류나 관계 때문에 저장된 지식을 옮기거나 복사하지 않는다
- Related records:
  - `.lazy-harness/domain/v2-knowledge-forms.md` (Task375·377·380·381·382·383)
  - `.lazy-harness/spec/v2-knowledge-module-schema-delta.md`
  - `.lazy-harness/planning/v2-stagewise-verification-plan.md`

## 배경

사용자 지시(2026-11-07): "구조는 DDD 전체, 운영은 우리 규칙"(Task383) → "그 ddd 구조 전부다 가져오는거 아니야??" → "진행해줘". 도메인 개념은 원래 기준(경계 컨텍스트) 그대로이고, 이 문서는 DDD 전체 층과 우리 모듈의 대응을 한 곳에 정해 조각마다 규칙이 어긋나지 않게 한다.

## 층별 대응

| DDD 층 | 우리 모듈 | 저장 방식 | 판정 | 상태 |
|---|---|---|---|---|
| 도메인(사업 전체) | 문서들이 설명하는 서비스 자체 | 저장 안 함(그릇) | DDD2·DOMAIN_CRITERION 서비스 자체 문구(Task381) | 있음 |
| 하위 도메인(핵심·지원·일반) | 도메인들을 묶는 분류 | 연결만 | 벡터 top-K + Jev(+none) 선택, 용도별 질문·교정 | 없음(정리 역할 단계) |
| 경계 컨텍스트 | **도메인** | **저장 자리** | `DOMAIN_CRITERION`, 선택·소속·포함·겹침 질문 | 있음 |
| 엔티티·애그리거트 | **주어** | **저장 자리** | DDD2(hash 고정), 같은 대상 질문 | 있음 |
| 유비쿼터스 언어 | 별칭, 용어 정의(term) | 주어·용어에 붙음 | 정규화 exact 일치, 선택 후 원문 표현을 별칭으로 | 있음 |
| 공유 커널·일반 하위 도메인 | 여러 도메인이 함께 쓰는 것(공용 UI 컴포넌트 묶음 등)을 담는 별도 도메인 | 저장 자리 + 사용 관계 | DOMAIN_CRITERION 공유 문구, 겹침 질문의 uses≠covers (Task384) | 이번에 추가 |
| 컨텍스트 맵 | 도메인 사이 관계(uses 등) | 연결만 | 같은 엔진, 용도별 질문·교정 | 없음(정리 역할 단계) |

## uses ≠ covers (이번 변경의 핵심)

- run25(S003): HOLD 23 중 14개가 "새 도메인이 기존 도메인과 겹침"(`DOMAIN_OVERLAP_QUESTION` ≥.3, 예약·진료기록 .41~.79)으로 막혔고 전부 자동완성 같은 공용 입력이었다. 공용 입력은 예약·진료기록에서 쓰일 뿐 그 업무를 덮지 않는다.
- 원칙(기존 확정 Task3101과 같은 뜻): 한 기능·컴포넌트를 여러 도메인이 가져다 쓰는 것만으로는 책임이 겹치는 것이 아니다. 겹침(covers)은 제안이 기존 도메인의 업무 자체(그 대상들의 규칙·데이터·흐름)를 함께 맡을 때만이다.
- 개별 컴포넌트(예: AutocompleteInput)는 여전히 주어다. 여러 도메인이 함께 쓰는 공용 기능·컴포넌트들의 묶음은 자기 용어와 책임이 있으면 별도 도메인(공유 커널·일반 하위 도메인)이 될 수 있고, 그 이름은 묶음의 맥락 명사이지 동작 명사(검색·입력)가 아니다. 고정 예시(시험 문서와 무관): 여러 업무 화면이 함께 쓰는 공통 UI 컴포넌트 묶음 = 디자인시스템 도메인, 그 안의 Button·Modal = 주어.

## uses·covers 분리 판정 (Task387)

- 겹침(covers) 판정 뒤, 덮인다고 나온 기존 도메인마다 "그 도메인은 새 후보의 공용 기능을 가져다 쓰기만 하는가?"(uses)를 따로 묻는다.
- uses ≥.7이면 덮인 것이 아니라 컨텍스트 맵 "사용" 관계 후보로 기록하고, 다른 규칙을 통과하면 새 후보를 공유 커널 도메인으로 만들 수 있다. uses <.7이면 그대로 덮인 것으로 보고 포괄 후보 흐름(Task385)을 탄다.

## 덮음 판정 = 강한 겹침 또는 역방향 포함 (Task390)

- 겹침 ≥.3은 의심 후보일 뿐이다. 겹침 ≥.5 또는 "기존 도메인 전체가 새 후보 안의 하위 영역인가" ≥.5 일 때만 덮인 것으로 본다. 그 뒤 uses 분리(Task387)와 포괄 후보 흐름(Task385)은 그대로다.
- 기존 도메인과 거의 같은 뜻인 새 도메인이 가끔 생길 수 있고, 이는 정리 역할의 합치기가 맡는다.

## 포괄 후보 → 위 층 묶음 (Task385)

- 새 도메인 후보가 기존 도메인을 덮거나 크게 겹치면(≥.3) 같은 층 도메인으로 만들지 않고 **하위 도메인 분류 층의 묶음 후보**로 기록한다. 덮인 기존 도메인들은 그 아래 그대로 둔다(연결만).
- 조각은 덮인 기존 도메인 중 소유 엔티티가 속한 곳(소속 ≥.7)으로 넣고, 없으면 HOLD한다.
- 현재는 단계 보고서(`umbrella_candidates`)에만 모으고, 저장되는 위 층 구조는 정리 역할 단계에서 따로 승인받는다.

## 저장·연결 원칙

- 저장 자리는 도메인 › 주어 하나(단일 계층). 찾기·수정·삭제가 한 자리에서 끝난다(Task383 목표 기준).
- 하위 도메인 분류와 컨텍스트 맵 관계는 연결(상위 묶음, uses 등)으로만 두고 정리 역할이 같은 엔진으로 만든다. 저장된 지식은 옮기거나 복사하지 않는다.
- 기존 저장 지식·기존 도메인 11개(baseline-0)는 이 문서 때문에 바뀌지 않는다.

## Implementation map

- `experiments/v2-knowledge-module-runner-01/scale-04/ddd_criterion.py#DOMAIN_CRITERION` — 경계 컨텍스트 기준, 서비스 자체 제외, 소유 엔티티 기준, 공유 커널 문구(Task384)
- `scale-04/ddd_criterion.py#DDD2` — 주어(엔티티) 기준, hash 고정
- `scale-04/place_write.py#DOMAIN_OVERLAP_QUESTION` — 겹침 판정, uses≠covers(Task384); `#DOMAIN_COVERED_QUESTION/#DOMAIN_MEMBERSHIP_QUESTION/#choice_question` — 포함·소속·선택
- `scale-04/active_worker.py#PROMPTS[domain-name]` — 새 도메인 이름 짓기
- 보호: `scale-04/test_place_write_offline.py`, `test_active_worker_offline.py`, `test_numbered_domain_offline.py`, `test_stagewise_offline.py`
