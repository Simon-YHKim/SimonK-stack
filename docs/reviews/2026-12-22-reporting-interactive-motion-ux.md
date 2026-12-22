# 리포팅 스킬 인터랙티브 UX · 설명적 모션 고도화 노트 (`html-default-output` · `simonk-report` · `completion-report`)

- **작성일**: 2026-12-22 (KST)
- **배경**: 두 실전 워크스페이스에서 검증된 상호보완적 UI/UX·모션 그래픽 원칙을 `SimonK-stack` 리포팅 스킬에 통합 반영합니다.
  - **동작분석(`Motion-Anal` · `mcc-interview-builder`)**: 팀원에게 배포·회수하는 **Lv4 인터랙티브 수집·판단 도구형**
  - **Computer Use 데이터 분석(`FS_AMR` 비주얼 보고서)**: 비전공자도 1분 안에 이해하는 **Lv3 비주얼 스토리텔링 · 모션 시뮬레이션 보고서형**

---

## 1. 이 PR에서 바로 반영한 항목 (`SimonK-stack` 내부)

1. **`skills-src/html-default-output` (`1.1.0 → 1.2.0`)**
   - **설명적 모션 & 인터랙티브 UX 5대 패턴 공식화**: 장식용 무한 애니메이션(AI slop)은 금지하되, 이해와 의사결정을 돕는 패턴을 Lv2~Lv4 표준으로 승격 — ① `As-Is ↔ To-Be` 전후 전환 모션, ② 순수 CSS `@keyframes`(`dashFlow` 흐름·`pulseRing` 병목 강조) + 인라인 SVG 타임라인/공간 도면 + 레이어 ON/OFF·호버 툴팁, ③ 시계열 구간 스포트라이트 버튼, ④ 슬라이더 및 **비용/단계 프리셋 + 개별 과제 체크박스형 What-If 시뮬레이터**(선택 실행계획 Markdown 복사), ⑤ 차트↔상세 연동 하이라이트.
   - **3가지 바닥선 고정**: 외부 라이브러리·무거운 `requestAnimationFrame` 루프 없이 인라인 SVG + CSS + 바닐라 JS 단일 파일, `@media (prefers-reduced-motion: reduce)` 존중, `@media print` / `no-js` 정적 최종 프레임 보장.
   - **비주얼 스토리텔링 리포트 구조 (Lv2~Lv3)**: `1줄 결론 → 그래픽/모션/실제 캡처 → 요약 카드 → 접이식 상세 표(<details>)` 리듬 공식, 대칭 Hero KPI(5+1 비대칭 금지), 비전공자용 30초 핵심 용어 미니 카드, 5개+ 섹션 좌측 고정 Scroll-Spy 목차, 실제 화면 캡처 Base64 임베드 + 어노테이션 + Lightbox 확대 갤러리(홀수 장 마지막 카드 와이드 배치).
   - **Simple is the Best**: `"~할 필요 없습니다. 버튼만 클릭하면..."` 같은 AI 자기설명·사용법 해설 카피 금지.
   - **검토·수집 표준 구조 (Lv4)**: 좌측 근거(무손실 전문 스크롤 박스 + Focus+Context 차트 + `As-Is → To-Be`) / 우측 판단(빠른 칩 + 직접 입력 탈출구), 다건(10건+) 랜딩 목록(검색·필터·진행률·`localStorage` 이어하기), 폭 이원화(`720px` 문서형 vs `1120~1280px` 비교/인터랙티브형).
   - **회수 채널 확장 · 데이터 경계 · 실렌더 시각 QA**: 다건용 구조화 `CSV / JSON` 다운로드(수식 인젝션 방어 + 스키마 검증), git 추적 빈 템플릿 vs git 미추적 로컬 실데이터 팩 분리, 데스크톱/모바일 2뷰포트 체크 + 실제 브라우저 구간 캡처 기반 **KPI 대칭 · SVG/축/배지 라벨 겹침 0건 · 홀수 카드 균형** 시각 QA.

2. **`skills-src/simonk-report` (`1.1.0 → 1.2.0`) & `templates/report.html`**
   - 기존 S등급 바닥선(요약/상세 탭, 메모 사이드바, 복사 폴백, `no-js` 가독성, 44px 터치 타깃, 다크모드, 오프라인 단일 파일)을 100% 유지하면서:
     - 설명적 순수 CSS+SVG 모션(`dashFlow`/`pulseRing`/토글/스포트라이트/프리셋+체크박스 What-If), 에디토리얼 리듬, Base64 캡처+Lightbox, Scroll-Spy 목차 확장 기준 명시
     - `.container.wide` (`1120px`), `.scroll-box`(긴 로그·근거 원문 절단 금지, 인쇄 시 자동 확장), `@media (prefers-reduced-motion: reduce)` 및 절제된 탭 전환(`panelFade 140ms`) 추가
     - 2뷰포트(`375px` / `1280px`) 오버플로 + KPI 대칭·SVG 라벨 겹침 시각 QA + 기밀 경계 점검 명시

---

## 2. 외부 플러그인 저장소(`SimonKCore`) 후속 반영 권고: `completion-report`

`completion-report` 스킬은 `SimonK-stack` 내부(`skills-src/`)가 아니라 외부 플러그인 입력 저장소 `SimonKCore`(`distribution/plugin-inputs.v1.json`)에서 관리됩니다. 다음 `SimonKCore` 업데이트 시 아래 4가지를 함께 맞추면 전체 리포팅 체계의 규칙 충돌이 해소됩니다.

1. **`"애니메이션 불필요"` 및 `"JS ~10줄 제한"` 완화**:
   - 장식성 무한 애니메이션만 금지하고, `As-Is ↔ To-Be` 전환 모션 · Focus+Context 클릭 연동 · What-If 슬라이더 같은 **설명적 모션/인터랙션**을 허용(외부 의존 0 + `prefers-reduced-motion` + 인쇄 정적 폴백 조건).
2. **KO/EN 2언어 + 쉬운/전문가 4변형(`easy·ko / easy·en / expert·ko / expert·en`) 기본 OFF(요청 시 옵션화)**:
   - 현재 `simonk-report`(전역 §6 한국어 단일)와 충돌하며, 매 보고서마다 4변형을 강제하면 토큰 낭비와 불필요한 설명 과잉을 유발함. 기본은 사용자 언어 단일 + 간결 요약/상세 점진 공개로 두고, 다국어·쉬운 설명 토글은 명시적 요청 시에만 활성화 권장.
3. **차트 가이드 확장**:
   - `bar / line / donut` 외에 `As-Is → To-Be` 전후 비교 카드와 전체 흐름 속 대상 강조(Focus+Context) 타임라인 패턴 추가.
4. **원문 절단 금지 & 폭 이원화**:
   - 상세 근거에 문자열 절단 대신 `.scroll-box` 사용, 비교/차트 보고서 시 `1120px` 와이드 레이아웃 허용.
