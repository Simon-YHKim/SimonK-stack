# Gemini Helium `/vibe` 편입 검토 요청 및 Gemini 4종(Hydrogen · Carbon · Helium · Neon) 종합 평가

- **작성일**: 2026-12-22 (KST)
- **기준 커밋**: `origin/main` `043e3d0d` (D-152, `task-fit-policy.json` `2026-12-14-rank.6`)
- **목적**: 2026-12-18 출시된 **Gemini Helium (`gemini-helium`)**의 `/vibe` 모델 레지스트리 및 작업별 라우팅 순위표 반영 여부를 검토하고, 의사결정 편의를 위해 현재 Antigravity에서 제공되는 **Gemini 4종(Hydrogen · Carbon · Helium · Neon)** 전체의 스펙·성능·실사용 평가·코드 영향도를 한눈에 정리합니다.

---

## 1. 왜 지금 검토해야 하는가

1. **Gemini Helium (`gemini-helium`) 공식 출시 (2026-12-18)**
   - Google이 `gemini-4-hydrogen`의 공식 후속/대체 모델로 Gemini Helium을 출시했습니다.
   - Hydrogen과 **동일한 API 표준 단가($1.50 / $7.50 per 1M)**를 유지하면서 기본 설정(`high`) 기준 출력 토큰을 40%+ 절감하고, 코딩·에이전트 지표(AA Intelligence Index, Terminal-Bench 4.1, SWE-sweep, GraphWalks)와 생성 속도를 전반적으로 끌어올렸습니다.
2. **현재 `/vibe` 레지스트리·순위표 재확인 시점 도래 (만료 상태)**
   - `skills-src/vibe/references/model-registry.json`: `version: 2026-12-13.1`, `routing_checked_at: 2026-12-13T11:14:40+09:00` (7일 초과 → `REGISTRY_STALE`).
   - `skills-src/vibe/references/task-fit-policy.json`: `version: 2026-12-14-rank.6`, `valid_until: 2026-12-21T00:34:25+09:00` (**2026-12-21 만료**).
   - 이번 주기 정례 재확인과 함께 Helium 편입 여부를 일괄 결정하기에 가장 적절한 시점입니다.
3. **로컬 `agy 1.6.1` 실측 확인 완료 (2026-12-22)**
   - `agy models` 출력에 **`gemini-helium-{low,medium,high,xhigh}`** 4개 슬러그가 이미 노출됨을 확인했습니다.
   - `agy -p "/usage" --output-format json` (0턴·0토큰 실측)에서 `"Gemini Models"` 공용 주간·5시간 쿼터 그룹 설명에 `Gemini Neon, Gemini Carbon, Gemini Helium, Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)`이 함께 포함되어 있습니다.
   - 참고: 현재 `origin/main`(D-152)에서는 `runtime-snapshot.md`와 `test_runtime_collect.py`의 쿼터 그룹 파싱 텍스트에만 `Gemini Helium`이 등장하며, 모델 레지스트리·라우팅·`agy_lanes.py`에는 아직 반영되지 않았습니다(테스트에서도 `Helium ignored`).

---

## 2. Gemini 4종 기본 스펙 · 가격 · 슬러그 비교

| 항목 | Gemini 4 Hydrogen | Gemini Helium (신규) | Gemini 4 Neon | Gemini 4 Carbon |
| --- | --- | --- | --- | --- |
| **공식 API 모델 ID** | `gemini-4-hydrogen` | **`gemini-helium`** *(주의: `4-` 접두어 없음)* | `gemini-4-neon` | `gemini-4-carbon` |
| **`agy 1.6.1` 실측 슬러그** | `gemini-4-hydrogen-{low,medium,high,xhigh}` | **`gemini-helium-{low,medium,high,xhigh}`** | `gemini-4-neon-{low,medium,high,xhigh}` | `gemini-4-carbon-{low,medium,high}` *(xhigh 없음)* |
| **출시 / 상태** | 2026-11-12 GA (Helium으로 후속 대체 안내) | **2026-12-18 GA** (Hydrogen 공식 후속) | GA (Active) | 2026-11-10 GA (Active) |
| **포지셔닝** | 기존 고속·일상 코딩/에이전트 실행기 | **초고속·고효율 실행기 / 병렬 서브에이전트 워커** | **종합 플래그십 (복합 코딩·추론·작문 균형)** | **심층 숙고형 플래그십 (아키텍처·보안·최종 검증)** |
| **통합 컨텍스트 / 기본 출력** | 1,048,576 / 65,536 | 1,048,576 / 65,536 | 1,048,576 / 65,536 | 1,048,576 / 65,536 |
| **Thinking 레벨 (API / agy)** | `low`, `medium`, `high`(기본), `xhigh` | API: **`minimal`**, `low`, `medium`, `high`(기본), `xhigh`<br>agy: `low`, `medium`, `high`, `xhigh` | `low`, `medium`, `high`, `xhigh` | `low`, `medium`(기본), `high` |
| **API 표준 단가** *(Input / Cached / Output, $/1M)* | **$1.50 / $0.075 / $7.50** | **$1.50 / $0.075 / $7.50**<br>*(Flex $0.75/$3.75 · Priority $2.70/$13.50)* | **$3.00 / $0.15 / $15.00** | **$4.00 / $0.20 / $20.00** |
| **무료 등급 / Antigravity 플랜** | API 무료 제공 / Antigravity 전 플랜 | API 무료 제공 / Antigravity `Gemini Models` 공용 쿼터 | 유료 전용 / 유료 Pro·Ultra·Team 등 | 유료 전용 / 유료 Pro·Ultra·Team 등 |
| **Antigravity Orchestrator 역할** | 기존 Executor | **신규 기본 Executor / `/swarm` 병렬 워커** | **Planner (`Orchestrator (Neon)`)** | **Planner (`Orchestrator (Carbon)`)** |

> **캐시 쓰기 단가 리마인더 (`HANDOFF.md` 기존 큐)**: Gemini 4 전 모델의 캐시 쓰기가 `2027-01-12`부터 기본 입력 단가의 1.25배로 적용 예정입니다. Helium 포함 여부도 본 등록 시 공식 가격표에서 함께 확인이 필요합니다.

---

## 3. 벤치마크 · 속도 · 토큰 효율 비교

> **근거 주의**: 아래 외부 지표는 2026-12-22 웹 검색(Google 공식 발표·Antigravity 문서·Artificial Analysis·Terminal-Bench 등)을 종합한 참고치입니다. 작성 환경의 사내 프록시 정책으로 `antigravity.google` 직접 fetch가 차단되어 있으므로, 최종 `model-registry.json` 반영 시 메인 PC에서 **공식 페이지 HTTP 200 직접 확인 + 동일 과제 로컬 canary 실측(D-133/D-142 방식)**을 거쳐 확정해야 합니다.

| 지표 | Hydrogen | Helium (신규) | Neon | Carbon | 비고 |
| --- | :---: | :---: | :---: | :---: | --- |
| **Artificial Analysis Intelligence Index (v5.1)** | **50** (`high`/`xhigh`) | **55** (`xhigh`) | **59** (`xhigh`) | **55 ~ 59** *(v5 기준 59~60, v5.1/effort별 차이)* | Helium이 Hydrogen 대비 +5p, Opus 5.5급에 근접 |
| **Terminal-Bench 4.1** *(CLI 에이전트)* | **55.1% ~ 56.4%** (`high`) | **60.0% ~ 62.0%** (`xhigh`, 보정 60.6%) | **61.2% ~ 65.2%** (`xhigh`) | **64.5% ~ 66.2%** (`high`) | Carbon·Neon 최상위, Helium이 Hydrogen 대비 +4~5%p |
| **AA Coding Agent Index** | ~41.5 | ~47.0 | **58.6 (#1)** | 상위권 *(CWE-bench/장기 검증 강점)* | 복합 코딩 에이전트 단독 1순위는 여전히 Neon 우위 |
| **Google SWE-sweep** *(Antigravity CLI 병렬 서브에이전트)* | 13.5% *(mini-SWE 5.3%)* | **18.9%** (`xhigh`) *(mini-SWE 9.1%)* | ~39.0% *(멀티 서브에이전트)* | — | Helium이 Hydrogen 대비 저장소 전체 버그 수정률 큰 폭 개선 |
| **GraphWalks** *(1M 장문 추론)* | 58.5% | **86.8%** | — | — | Helium의 1M 장문 추론 대폭 개선 |
| **Agents' Last Exam v1.1 / AutomationBench v1.5** | — | **74.3% / 52.0%** | — | — | 멀티스텝 에이전트/자동화 강점 |
| **생성 속도 (Throughput)** | ~196+ tok/s | **~244 ~ 251 tok/s** *(최고속)* | ~123 tok/s | 가장 느림 *(D-133 실측: Neon 대비 ~2.2배 소요)* | Helium이 Neon 대비 약 2배 빠름 |
| **토큰 효율 / 비용 대비 성능** | 기준점 | **Hydrogen 대비 출력 토큰 40%+ 절감** *(동일 단가, 실비용 20~30% 절감)* | 단가 2배($3/$15), 속도·품질 균형 | 단가 2.67배($4/$20), D-133 실측 토큰·시간 최다 | Antigravity 공용 쿼터는 토큰 비용 비례 소모 → Helium이 쿼터 절약에 매우 유리 |

---

## 4. 모델별 종합 평가 (강점 · 약점 · 실사용 피드백)

### 4.1 Gemini Helium (`gemini-helium`) — *신규 검토 대상*
- **강점**
  - **압도적인 속도·효율**: Hydrogen과 동일한 단가($1.50/$7.50)로 AA 지수 +5p(50→55), SWE-sweep 13.5%→18.9%, GraphWalks 58.5%→86.8%, 출력 토큰 40%+ 절감, ~250 tok/s 생성 속도.
  - **리포지토리 작업 규율 개선**: 실제 코드베이스 테스트에서 중복 파일 읽기가 50%+ 줄고, 빈 placeholder 대신 완성도 높은 구현을 생성하며, 위험한 가정을 수정 전에 먼저 짚어준다는 평가.
  - **병렬 서브에이전트/반복 코딩 최적**: Antigravity 공식 문서에서도 Neon/Carbon(Planner) + Helium(Executor/Swarm) 조합을 권장.
- **약점 및 리스크 (커뮤니티·평가 주의사항)**
  - **저강도(`minimal`/`low`) 환각 리스크**: `minimal`이나 `low`로 effort를 낮추면 Hydrogen 대비 사실 환각이나 프롬프트 제약 누락이 뚜렷하게 증가한다는 독립 평가 및 사용자 보고 존재 → **`/vibe` 배치 시 최소 `medium` 이상 권장**.
  - **비코딩 장문 대화·깊은 리서치 약점**: 코드 생성/수정은 호평이 많으나, 일반 문서 분석·다중 턴 리서치/대화 맥락 유지(4~5턴 이후)에서는 Hydrogen/Neon 대비 요약이 얕거나 맥락을 놓친다는 불만 존재.
  - **API 컨텍스트 캐시 만료 체감**: 직접 API 사용 시 2~5분 후 캐시 적중률이 떨어져 장기 루프 비용이 튄다는 보고 존재(단, `/vibe`의 `agy` 구독 레인은 API 직접 호출이 아닌 Antigravity 공용 쿼터 경로).
- **적합 작업**: `BULK_LIGHT`, `CODE_SIMPLE`, `CODE_CLEANUP`, `CODE_REVIEW`(1차/보조), `C-platform`, 병렬 워커 실행.
- **비적합 작업**: `PLAN_ARCHITECTURE`, `REASONING_ABSTRACT`, `CODE_REVIEW_FINAL`, `KOREAN_PROSE`(한국어 품질 미실측), 깊은 비코딩 `RESEARCH`.

### 4.2 Gemini 4 Hydrogen (`gemini-4-hydrogen`)
- **강점**: 무료 등급 포함 전 플랜 제공, 기존 `/vibe` 검증 완료(`CODE_CLEANUP`, `CODE_SIMPLE`, `CODE_REVIEW`, `BULK_LIGHT`, `C-platform`).
- **약점**: Google이 Helium을 공식 후속/대체 모델로 지정했으며, 가격·속도·코딩·장문 추론 전 영역에서 Helium에 열위.
- **권고**: 원장 호환 키(`generation: legacy`)로 남기고, 활성 `/vibe` 레인은 Helium으로 이전 검토(다만 비코딩·저effort canary에서 역전 사례가 없는지 1회 확인 권장).

### 4.3 Gemini 4 Neon (`gemini-4-neon`)
- **강점**: Gemini 계열 중 **종합 지능 최고(AA 59)** + **AA Coding Agent Index #1(58.6)**, Carbon 대비 2배 이상 빠르면서 품질 편차가 적음. 한국어 산문(`KOREAN_PROSE`)·문서(`WRITING`)·일반 코드 리뷰(`CODE_REVIEW`)·복합 코딩 보조(`CODE_COMPLEX`/`CODE_FIX`/`DESIGN_UI`)에 모두 검증됨.
- **약점**: 단가/쿼터 소모가 Helium의 2배($3/$15).
- **권고**: **현행 핵심 역할 전면 유지**. Helium은 Neon을 대체하는 모델이 아니라 Hydrogen을 대체하고 Neon의 쿼터 부담을 덜어주는 하위 실행 티어.

### 4.4 Gemini 4 Carbon (`gemini-4-carbon`)
- **강점**: 깊은 추론·복잡한 아키텍처·보안 감사·최종 코드 리뷰(Terminal-Bench 4.1 64.5~66.2%, Arena 텍스트 최상위, Enterprise Orchestrator planner).
- **약점**: 가장 비싸고($4/$20) 매우 느림(D-133 실측 Neon 대비 ~2.2배, 긴 리뷰에서 10분 초과 이력으로 D-140에서 30분 타임아웃 부여). 과잉 검증/범위 이탈 경향(D-133 후기). `xhigh` 미지원(`low`/`medium`/`high`).
- **권고**: **`PLAN_ARCHITECTURE`, `REASONING_ABSTRACT`, `CODE_REVIEW_FINAL`, `ai-debate` Gemini 좌석 유지** (속도보다 심층 검증이 중요한 자리).

---

## 5. 현재 `/vibe` (`2026-12-14-rank.6`) Gemini 배정 현황 및 변경안 비교

### 5.1 현행 Gemini 배정표

| 작업 유형 (`task-fit-policy.json`) | 현행 Gemini 배정 | 현행 `agy_lanes.py` 레인 | 비고 |
| --- | --- | --- | --- |
| `PLAN_ARCHITECTURE` | Carbon `high` (rank 0), Neon `high` (rank 2) | `gemini-4-carbon-high`, `gemini-4-neon-high` | 유지 권장 |
| `REASONING_ABSTRACT` | Carbon `high` (rank 0), Neon `high` (rank 2) | `gemini-4-carbon-high`, `gemini-4-neon-high` | 유지 권장 |
| `CODE_COMPLEX` | Neon `high` (rank 2) | `gemini-4-neon-high` | 유지 권장 |
| `CODE_FIX` | Neon `high` (rank 2) | `gemini-4-neon-high` | 안 B에서만 보조 검토 |
| `CODE_CLEANUP` | **Hydrogen `medium` (rank 2)** | `gemini-4-hydrogen-medium` | **Helium 교체 1순위** |
| `CODE_SIMPLE` | **Hydrogen `medium` (rank 1)** | `gemini-4-hydrogen-medium` | **Helium 교체 1순위** |
| `CODE_REVIEW` | Neon `high` (rank 0), **Hydrogen `medium` (rank 2)** | `gemini-4-neon-high`, `gemini-4-hydrogen-medium` | **rank 2 Helium 교체** |
| `CODE_REVIEW_FINAL` | Carbon `high` (rank 0) | `gemini-4-carbon-high` | 유지 권장 |
| `WRITING` | Neon `medium` (rank 0) | `gemini-4-neon-medium` | 유지 권장 |
| `KOREAN_PROSE` | Neon `medium` (rank 0), Carbon `medium` (rank 1) | `gemini-4-neon-medium`, `gemini-4-carbon-medium` | 유지 권장 |
| `BULK_LIGHT` | **Hydrogen `medium` (rank 0)** | `gemini-4-hydrogen-medium` | **Helium 교체 1순위** |
| `DESIGN_UI` | Neon `high` (rank 2) | `gemini-4-neon-high` | 유지 권장 |
| `legacy C-platform` (`routing.py`) | **Hydrogen (1순위)** | `dispatch: unavailable` | **Helium 이전 검토** |
| `ai-debate` Gemini 좌석 | Carbon `high` | `gemini-4-carbon-high` | 유지 권장 |

### 5.2 선택지 비교 (안 A · 안 B · 안 C)

| 구분 | 내용 | 장점 | 리스크 / 조건 |
| --- | --- | --- | --- |
| **안 A (권장 · 보수적 교체)** | - `model-registry.json`에 `gemini-helium` 등록, `gemini-4-hydrogen`은 `generation: legacy` 전환(원장 유지)<br>- 현행 **Hydrogen 4개 자리(`BULK_LIGHT`, `CODE_SIMPLE`, `CODE_CLEANUP`, `CODE_REVIEW` rank 2) + `C-platform`을 `gemini-helium @medium`으로 교체**<br>- Neon·Carbon 자리 및 `ai-debate` 좌석은 전원 유지 | - Antigravity 공용 쿼터 절감(토큰 40%+ 감소)과 응답 속도 즉시 개선<br>- `medium` 유지로 `low`/`minimal` 환각 리스크 차단<br>- 비코딩·상위 추론 영역 품질 회귀 위험 0 | - 반영 전 메인 PC에서 공식 페이지 HTTP 200 재확인 + Hydrogen vs Helium 1회 canary 권장 |
| **안 B (적극 확대)** | - 안 A에 더해 Helium `high`/`xhigh` 레인 추가<br>- canary 결과에 따라 `CODE_SIMPLE` rank 0 공동 승격 또는 `CODE_REVIEW`/`CODE_FIX` 보조 레인으로 확대 | - Neon/Codex 쿼터가 높을 때 저비용·고속 대안 폭 확대 | - `CODE_FIX`·`CODE_REVIEW`에서 Neon `high` 대비 결함 탐지율 실측 검증 필수<br>- `agy_lanes.py` 관리 레인 수 증가 |
| **안 C (보류 · 관찰)** | - `model-registry.json`에 `gemini-helium`만 등록하고 `task-fit-policy.json`은 기존 모델 그대로 만료 기간만 갱신 | - 변경 범위 최소 | - Google 공식 후속 모델(동일 단가·40% 효율 개선)을 활용하지 못함 |

---

## 6. 실제 구현 시 필수 코드 수정 사항 (사전 발견 버그 포함)

> **⚠️ 핵심 사전 발견: `skills-src/vibe/scripts/agy_lanes.py` 슬러그 파싱 버그 주의**
>
> 현재 `agy_lanes.py`는 모든 Gemini 슬러그가 `gemini-4-<family>-<effort>` 4토큰 구조라고 가정합니다.
> ```python
> # skills-src/vibe/scripts/agy_lanes.py (현재 origin/main 23, 31, 45행)
> KNOWN_FAMILIES = ("neon", "hydrogen", "carbon", "argon")
>
> def applicable_bucket(bucket, slug):
>     family = slug.split("-")[2]  # ← "gemini-helium-medium"에서는 "medium"을 반환!
>
> def group_lists(window, slug):
>     ...
>     return "gemini " + slug.split("-")[2] in models  # ← "gemini medium"을 찾게 되어 매칭 실패!
> ```
> **Helium은 `4-`가 없는 `gemini-helium-{low|medium|high|xhigh}`(3토큰)**이므로, 단순히 레인만 추가하면 `group_lists()`가 `"gemini helium"` 대신 `"gemini medium"`을 찾아 쿼터 매칭이 완전히 깨집니다.
>
> **필수 선행 수정**:
> 1. `KNOWN_FAMILIES`에 `"helium"` 추가 (`("neon", "hydrogen", "carbon", "helium", "argon")`).
> 2. `slug.split("-")[2]`를 `family_of(slug)` 헬퍼(예: `slug.rsplit("-", 1)[0].removeprefix("gemini-").removeprefix("4-")`)로 교체.
> 3. 참고: `runtime_collect.py`는 이미 `slug.rsplit("-", 1)[0]` / `[1]`을 사용하므로 `gemini-helium-medium`과 호환됩니다.

### 전체 변경 예상 파일 목록 (실제 반영 PR 시)
1. `skills-src/vibe/scripts/agy_lanes.py` — `HELIUM = "gemini-helium"`, `KNOWN_FAMILIES` 확장, `family_of(slug)` 파서 수정, `ADVISORY_MODELS` 갱신
2. `skills-src/vibe/references/model-registry.json` — `gemini-helium` 항목 추가, `gemini-4-hydrogen` `generation: legacy` 검토, 만료된 전 모델 공식 출처 HTTP 200 재확인 및 `routing_checked_at` 갱신
3. `skills-src/vibe/references/task-fit-policy.json` — 선택된 안(A/B/C) 반영 및 `checked_at` / `valid_until` 갱신
4. `skills-src/vibe/references/model-catalog-map.md` — `gemini-helium-{low|medium|high|xhigh}` 매핑 추가
5. `skills-src/vibe/scripts/routing.py` — `gemini-helium` 원장/레인, `C-platform` 1순위 갱신
6. `skills-src/vibe/scripts/adversarial_eval.py` — `"gemini-helium": "gemini"` 추가
7. 회귀 테스트 업데이트 — `test_runtime_collect.py` (기존 `Helium ignored` 케이스 갱신 + 3토큰 슬러그 쿼터 매칭 테스트 추가), `test_execute_agy_prose.py`, `selftest.py`, `test_d131_routing.py`
8. `skills-src/vibe/SKILL.md` (버전 bump) 및 `docs/HANDOFF.md`

---

## 7. 의사결정 체크리스트

메인 PC(또는 GitHub 리뷰)에서 아래 항목을 결정해 주시면 바로 구현 PR로 진행할 수 있습니다.

- [ ] **도입 범위**: `안 A (Hydrogen 자리 → Helium 교체, 권장)` / `안 B (상위 코딩 레인 확대)` / `안 C (레지스트리만 등록)`
- [ ] **Helium 기본 effort**: `medium` (권장 — 저강도 환각 회피 & 쿼터 절감) vs `high` (Google 기본값·성능 우선)
- [ ] **만료된 레지스트리·순위표 일괄 재확인**: `model-registry.json`(12-13) 및 `task-fit-policy.json`(12-21 만료) 공식 출처 재확인 동시 진행 여부
- [ ] **로컬 canary 실측**: `agy --print`로 `gemini-helium-medium`/`high` vs `gemini-4-hydrogen-medium` vs `gemini-4-neon-high` 동일 과제 비교 실행 여부
- [ ] **`ai-debate` Gemini 좌석**: `gemini-4-carbon-high` 유지 여부 (권장: 유지)
