# SimonK-stack 세션 인수인계

## Latest — 2026-12-23 08:50 / Opus·Sonnet 5.6 와 Gemini Helium 이 앞 세대 자리를 받고, 만료된 순위표·레지스트리를 다시 확인 (D-153, vibe 2.47.0)

갱신 시각: 2026-12-23 08:50 KST · 갱신자: Claude Code(Opus 5.5, coding-infra 세션). Simon: "깃허브 푸시 내용들을 확인하고 스킬을 최신화 및 디벨롭 해줘."

- **푸시 확인**: main 은 043e3d0(D-152) 그대로. 열린 PR #249(Gemini Helium 검토, 선택지 A)·#250(html-default-output·simonk-report 1.2.0) 은 CI 초록이라 이 브랜치에 병합했다. 순위표 rank.6 은 12-21, 경로 모델의 확인 시각은 12-20, Claude 포함 사실도 12-20 에 끝나 /vibe 의 모든 후보가 REGISTRY_STALE 이었다.
- **재확인**(08:05~08:06 KST, 모델 호출 0회): Google 79건 일치 68·다름 3·확인 불가 8 / Anthropic 80건 68·3·9 / OpenAI·xAI 54건 51·1·2. 새 모델 Opus 5.6·Sonnet 5.6(12-21)·Gemini Helium(12-18). 레지스트리 2026-12-23.1, 순위표 2026-12-23-rank.7(12-30 08:05:53 KST 까지).
- **배정**: 순위·effort 그대로 세대만 바꿨다. Opus 5.5 12자리 → 5.6, Sonnet 5.5 6자리 → 5.6, Hydrogen 4자리 → Helium(agy 레인 `gemini-helium-medium`, C-platform 첫 자리). Orca 레인은 5.6 canary 전까지 5.5 정식 ID 를 보낸다.
- **별칭 버전 묶음**: Agent `opus`·`sonnet` 은 Claude Code 2.1.354 부터 5.6 이다(실측: 2.1.353 세션은 5.5, 2.1.356 세션은 5.6). `claude_host.ALIAS_VERSIONS` 가 버전 범위 밖 별칭을 하위 에이전트 후보에서 뺀다.
- **canary**: 결함 6개 리뷰·숨은 시험 12개 구현에서 Opus/Sonnet 5.6·5.5, Helium·Hydrogen medium 모두 6/6·12/12. 과제가 작아 품질 차이는 재지 못했다.
- **검증**: vibe 시험 678 OK, 저장소 시험 58/58 파일, selftest 288/0, run_ci 148 PASS, 변이 7개 모두 잡음(빠졌던 Opus 5.6 Computer Use 자리 시험 추가). Codex(GPT-6.3 Astra xhigh) 독립 리뷰 2건 모두 반영(긴 숫자 버전의 ValueError · 별칭 매핑 시험 공백), 되돌리면 시험이 실패한다.

### 다음 작업 큐
- PR → CI → dist 승인 → 머지 → main dist → `update-local.ps1 … -Apply -Selftest`.
- 2026-12-30 08:05 전: 레지스트리·순위표 재확인(7일 창).
- Orca 레인 5.5 → 5.6: Orca canary(launch.requested == launch.effective) 후 별도 변경.
- PR #250 의 리뷰 문서가 공개 저장소에 작업 공간 이름(FS_AMR·Motion-Anal·mcc-interview-builder)을 적었다 — Simon 확인.

## 2026-12-13 11:35 / GPT-6.3 Astra 가 Astra 자리를 모두 맡는다 + 순위표·레지스트리 재확인 (D-142, vibe 2.34.0 · ai-debate 0.2.11)

갱신 시각: 2026-12-13 11:35 KST · 갱신자: Claude Code(Opus 5.5, coding-infra 세션). Simon: "vibe 스킬 관련 해서, gpt 업데이트 가 있어. 확인하고 배정하자. 그리고 배정현황 리프토를 HTML로 보여줘."

- **확인**: OpenAI 12-11 GPT-6.3 Astra(`gpt-6.3-astra`) 출시. 공식 모델 페이지 effort low~max, persistent reasoning 은 effort 를 비우는 별도 모드(최대 24h), 단가 6.2 Astra 와 같음($8/$0.40/$40). Codex 0.177.3 번들 카탈로그 기본 모델(minimal 0.177.0) → 이 PC codex-cli 0.177.4, 계정 목록(prolite)에 있음. 6.3 Sol 없음.
- **canary**(codex exec read-only xhigh, 빈 폴더, 같은 과제): 블라인드 리뷰 6/6 vs 6/6, SemVer 73/73 vs 73/73, 라인 밸런싱 6 vs 6. 6.3 이 44.2초·출력 1,395 토큰, 6.2 가 59.2초·2,006 토큰. 셸 명령 0. 첫 실행은 stdin 대기로 멈춰 `< /dev/null` 로 다시 돌림.
- **배정**: 순위표 8행(PLAN·REASONING·CODE_COMPLEX·RESEARCH·AGENTIC·DESIGN_UI·VISION·CODE_REVIEW_FINAL) rank 0 @xhigh, legacy B·A-verify 1순위·C 폴백·인가 게이트·생성물 게이트 폴백·코디네이터·Computer Use·image_gen 드라이버 → 6.3. `gpt-6.2-astra` 는 WITHDRAWN(원장 키). `persistent` → HARNESS_MODES. ai-debate OpenAI 좌석 6.3(좌석 argv canary 정답 23).
- **만료 해소**: rank.1 창이 12-12 22:42:24 에 끝나 전부 situational·REGISTRY_STALE 이었다. 출처 27개 재확인(첫 응답 11:14:40, 전부 200): 일치 121·불일치 4(전부 Argon — deprecated·도입가 만료, 정정)·확인불가 5. 창 2026-12-13 11:14:40 ~ 12-20 11:14:40.
- **agy 1.5.30**: 자동 업데이트로 수집기가 Gemini 레인 전부 거부(usage-contract-unverified) → `/usage` 실측(0턴·0토큰·0초·같은 구조, Gemini 주간 0%) 후 허용 목록에 추가. 패치 수집기로 Carbon·Hydrogen·Neon·초안 도구 2개 확인.
- **Claude 호스트**: Opus 5.5 포함 사실(claude_host.INCLUDED_MODELS)도 7일이 지나 MODEL_INCLUSION_UNVERIFIED → model-config 재확인(11:14:41, 같은 문장) 후 날짜 갱신. 실측 계획: 호스트 15% vs Gemini 0% 라 읽기 전용 행은 균형 규칙으로 Gemini, AGENTIC·DESIGN_UI·VISION 은 호스트 Opus.
- **검증**: vibe 시험 568 OK, selftest 287/0, ai-debate 112 OK, validate_skill 0/0, run_ci 145 PASS. 새 가드 시험(persistent 제외·6.2 순위 없음·철회·코디네이터·legacy) 변이 5개 모두 잡음. Python 이 CRLF 로 쓴 18개 파일을 LF 로 되돌림(`/skills-src/** -text` 라 .py 는 정규화 안 됨).

### 다음 작업 큐
- PR → CI → dist 승인(RELEASE.json) → 머지 → main dist → `update-local.ps1 … -Apply -Selftest`.
- 2026-12-20 11:14 전: 레지스트리·순위표 재확인.
- 2027-01-12: Gemini 4 캐시 쓰기 1.25배 — 레지스트리 cache_write 채우기.
- Grok: 중앙 계획기 후보 없음(그대로).

## 2026-12-06 12:20 / /vibe 벤더 사용량 균형 — 같은 순위 안에서 덜 쓴 벤더 먼저 (D-141, vibe 2.33.0)

갱신 시각: 2026-12-06 12:20 KST · 갱신자: Claude Code(Opus 5.5, coding-infra 세션). Simon: "바이브 스킬의 모델 사용을 한번더 검토해줘. 벤더별로 사용량이 비슷하게 사용될수 있도록. 밸런쓰 맞춰서 쓸수 있게 조정해줘."

- **원인**: `orchestrate.pick_route` 가 같은 순위를 (rank, scale 순서, 점수) 로 골라 small 단계 동점은 전부 현재 세션(Claude 호스트)으로 갔다. 12:03 읽기 전용 수집: Claude 35% · Codex 10% · Gemini 주간 13%/5시간 53% · Grok `rpc-error`.
- **수리**: 같은 순위 안에서 사용량이 가장 적은 후보와 10%p(`BALANCE_TOLERANCE_PCT`) 안의 후보만 남긴 뒤 scale 순서·점수. situational 도 가장 싼 경로 안에서 같은 규칙. legacy 모델은 균형 기준이 아님(D-91). 넘긴 후보 = `selection.usage_balance`.
- **순위표 2026-12-06-rank.1**: AGENTIC·CODE_REVIEW_FINAL 의 Fable·Opus → 0, REASONING_ABSTRACT 의 Opus → 0. RESEARCH 를 뺀 모든 LLM 행이 0순위 벤더 2개 이상, Gemini 행은 그 작업을 받는 agy 레인 필수(둘 다 시험으로 고정). 창은 그대로(12-12 22:42:24).
- **리뷰 반영**: Codex(PR #226)가 DESIGN_UI Neon 은 경로가 없다고 지적(agy 레인 없음·vision 없음) → 뺌. 실측 후보로 계획을 돌려 RESEARCH 의 Claude 도 호스트에 research 능력이 없어 못 간다는 것을 확인 → 되돌림.
- **실측 계획 확인**: 오늘 후보(호스트 + agy 3개, 시각만 시험 시계로 이동)로 호스트 35%/Gemini 53% → 호스트, Gemini 는 usage_balance 에 기록. 호스트 70% → Gemini(PLAN·REASONING·CODE_REVIEW_FINAL).
- **검증**: vibe CI 시험 전부 OK, selftest 286/0, validate_skill 0/0. 새 시험 2개 + 고정 시험 갱신, 변이 6개 모두 잡음.

### 다음 작업 큐
- 머지 뒤: main dist run → `update-local.ps1 … -Apply`.
- Grok: 중앙 계획기에 검증된 후보 없음(CLI 모델 목록은 메타데이터뿐) + 오늘 수집 `rpc-error`. xAI 를 균형에 넣으려면 Grok CLI 포함·계정 결속 증거 수집기가 먼저다.
- 2026-12-12 22:42 전: 레지스트리·순위표 재확인.

## 2026-12-06 10:28 / agy Carbon-high 리뷰 print 상한 30분 + 호스트 transcript 줄 나누기 (D-140, vibe 2.32.1)

갱신 시각: 2026-12-06 10:28 KST · 갱신자: Claude Code(Opus 5.5, coding-infra 세션). 계기: motion-anal-83 결함 보고(CODE_REVIEW_FINAL carbon-high 3회 AGY_PRINT_FAILED, 10분 print timeout).

- **원인(실측)**: 멈춤이 아니라 긴 생각. 6줄 브리프 carbon-high 121초(생각 5,690) vs neon-high 23초(1,192). 29KB 공개 코드 브리프 carbon-high agy 612초·생각 45,847·출력 57,024토큰. 실패 대화의 마지막 모델 단계는 진행 중(status 6)·추론 약 20KB.
- **수리**: `execute_agy_prose.PRINT_TIMEOUT_SECONDS = {"gemini-4-carbon-high": 1800}`(나머지 600). 벽시계 상한 = argv `--print-timeout` + 60초(`wall_timeout`). 영수증에 `print_timeout_s`. 1회 전송·재시도 없음 그대로.
- **덤**: 같은 29KB 리뷰가 `claude_host.read_tail` 의 `splitlines()` 문제를 짚음 — U+2028·U+2029·NEL 에서 줄이 잘려 최신 턴을 건너뛸 수 있었다. `\n` 으로만 나눈다.
- **검증**: 새 시험 3개, 변이 5개 모두 잡음(타임아웃 표 비우기·벽시계 고정값·음수 상한·splitlines 복원 등).

### 다음 작업 큐
- 머지 뒤: main dist run → `update-local.ps1 … -Apply` → motion-anal-83 에 설치 태그 전달(Carbon 최종 리뷰 다시 가능).
- Carbon-high 가 30분 상한에서도 넘기면 CODE_REVIEW_FINAL 의 Carbon 자리 또는 brief 크기 상한을 Simon 과 정한다.

## 2026-12-06 09:06 / Claude 호스트 경로가 Orca 채팅 탭(entrypoint orca)도 받는다 (D-139, vibe 2.32.0)

갱신 시각: 2026-12-06 09:06 KST · 갱신자: Claude Code(Opus 5.5, coding-infra 세션). Simon: "권장안 으로 작업 진행해" (D-138 후속 보고의 선택지 2)

- **원인**: D-138 설치 뒤 Motion-Anal 세션이 Orca 채팅 탭(`CLAUDE_CODE_ENTRYPOINT=orca`)에서 `--host claude` 를 돌려 `host-not-interactive`(종료 2). 수집기가 `cli`·`claude-desktop` 만 받았다.
- **수리**: `claude_host.HOST_ENTRYPOINTS = INTERACTIVE_ENTRYPOINTS | {"orca"}` — 프로세스 env 와 transcript 최신 턴 둘 다 이 목록으로 본다. `sdk-cli`(-p)·`sdk-ts`·`sdk-py` 는 그대로 거부. 관측에 `entrypoint` 를 싣고 후보 증거에 실제 값을 적는다. ai-debate `--host-session` 허용 목록은 그대로.
- **근거**: support 15036540(SDK·-p 별도 크레딧 전환 보류, 플랜 로그인이면 구독 한도). D-138 게이트가 막던 이유는 -p 의 Fable 무동의 과금인데 Fable 은 포함 표 밖이라 `MODEL_INCLUSION_UNVERIFIED`. Motion-Anal transcript 실측: 최신 main-chain 턴 entrypoint orca·Opus 5.5·xhigh·requestedModel 일치.
- **검증**: 새 시험 1개(orca 통과·Fable 미포함·sdk-cli/sdk-ts/sdk-py/빈 값/대문자/유사 이름 거부·증거 문자열), 변이 4개 모두 잡음.

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply` → Motion-Anal 세션(motion-anal-83)에 설치 태그 전달, 그 세션이 Orca 채팅 탭에서 `--host claude` 수집·재계획.
- 2026-12-12 22:42 전: 레지스트리·순위표와 `claude_host.INCLUDED_MODELS`(checked_at 2026-12-05 23:41) 재확인.

## 2026-12-05 23:45 / Claude 호스트 세션 증거 수집기 + 벤더별 모델 최신화 (D-138, vibe 2.31.0)

갱신 시각: 2026-12-05 23:45 KST · 갱신자: Claude Code(Opus 5.5, coding-infra-d2 세션). Simon: "계획기 차단은 무슨말이야? 문제를 해결해줘. 권장안대로 1번 진행해.. 그리고 하는김에 벤더별 모델 최신화 해서 업데이트 하자." (D-137 보고의 선택지 1)

- **원인**: 계획기는 `transport=host` 후보를 받을 수 있었지만 만드는 곳이 없었다. 그래서 Claude 3종이 `NOT_OFFERED` 였고, CODE_FIX 같은 쓰기 단계는 Sol(증거 pending·CLI 쓰기 불가)·Neon(agy 읽기 전용)까지 막혀 경로가 없었다.
- **수리**: `skills-src/vibe/scripts/claude_host.py` + `runtime_collect.py --host claude`. 근거는 로컬뿐 — `claude auth status`(claude.ai firstParty·플랜), 이 세션 transcript 의 최신 main-chain 턴(모델·effort·entrypoint, 15분 이내), `CLAUDE_EFFORT`(공식 env-vars 문서), AI Usage Widget 브리지의 statusLine `rate_limits`(같은 config dir 키), API 키 env 이름. 포함 표는 Opus 5.5 만(model-config "Pro, Max, Ultra, Team, Enterprise … defaults to Opus 5.5", 7일 만료). Fable 은 별도 주간 한도가 `rate_limits` 에 안 보여 제외, Sonnet·Haiku 는 플랜 포함 문구 없음.
- **모델 최신화**: 4사 공식 목록 재확인(23:37) — 새 모델 없음. xAI 문서가 docs.grok.com 으로 301 영구 이전 → `model_registry.py` 호스트 허용 + `x_*` 출처 6개 교체(23:39 전부 200). 레지스트리 `2026-12-05.2`(사실 값 불변).
- **검증**: 새 시험 9개(ClaudeHostTests: 브리지 키 실값, 쓰기 단계 배정, 실패 사유 표시, 신원 실패 11종, 서브에이전트 무시, 리셋=미관측, 강도·티어, 포함 만료). 이 세션 실측 수집 → `claude-host-session ok`(Opus 5.5·xhigh·API 폴백 없음). Motion-Anal 원 요청 재계획 → `status ready`: fix = `claude:host:claude-opus-5-5`(ranked rank 0), review = `agy:gemini-4-hydrogen-low`(ranked rank 0).
- **한계**: 호스트 후보는 그 세션 안에서만 유효(host_ref = 세션 해시). Opus 계열 별도 한도가 있는 플랜이면 그 값은 statusLine 에 없다(errors 문서상 도달 시 차단, 과금 아님). `model_watch.py` xAI 소스(x.ai/news→spacexsi.com) `ValueError` 는 그대로.
- **기록 정정**: 2026-06-15 의 `claude -p`·Agent SDK 별도 크레딧 전환은 Anthropic 이 보류했다(support 15036540 "We've paused …"). 플랜 로그인 상태면 `-p`·SDK 도 구독 한도를 쓴다. 단 `-p` 의 Fable 요청은 동의 없이 usage credits 로 과금된다(model-config).

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply` → 설치본으로 `--host claude` 수집·재계획(ready 확인) → Motion-Anal 세션에 결과 전달.
- 2026-12-12 22:42 전: 레지스트리·순위표 재확인(D-137 절차). 같은 때 `claude_host.INCLUDED_MODELS` 사실(checked_at 2026-12-05 23:41)도 다시 읽는다 — 7일 지나면 Opus 호스트 경로가 `MODEL_INCLUSION_UNVERIFIED` 로 막힌다.
- 후보: `model_watch.py` xAI 소스 교체(docs.grok.com release-notes), Sonnet·Haiku 플랜 포함 근거 확인, Codex 레인 증거(선택지 2).

## 2026-12-05 22:55 / 레지스트리·순위표 만료(REGISTRY_STALE) → 출처 재확인 후 창 갱신 (D-137, vibe 2.30.5)

갱신 시각: 2026-12-05 22:55 KST · 갱신자: Claude Code(Opus 5.5, Motion-Anal 세션). Simon: "바이브 계획기가 왜 blocked 인거야? 이거 풀어줘." (D-136 다음 차단)

- **발견**: D-136 설치 뒤에도 Motion-Anal 의 CODE_REVIEW 단독 계획이 blocked. 모든 후보가 `REGISTRY_STALE`(경로 모델 10개 `routing_checked_at` 이 7일을 넘김), 선택은 `situational RANKING_EXPIRED`(rank.2 창 12-05 12:22:07 끝). agy 레인의 `MODEL_UNAVAILABLE`·`AGY_BRIEF_UNSUPPORTED` 는 그 연쇄였다.
- **재확인(D-134 절차)**: 하위 에이전트 3개가 출처 24개를 웹만 읽음(첫 요청 22:42:24, 전부 200) → 일치 150 · 불일치 7 · 확인불가 20. 불일치는 빈 값·예고 변경뿐: Carbon 정가 전환($4/$0.20/$20), Neon·GPT-6.2 Sol·Astra 가격 채움, Opus 캐시 쓰기 note. 레지스트리 `2026-12-05.1`, 순위표 `2026-12-05-rank.1`(행 그대로, 창 2026-12-12 22:42:24 까지).
- **검증**: vibe 테스트 550 OK, run_ci 145 PASS. 이 브랜치 스크립트로 같은 요청을 다시 계획 → `status ready`, CODE_REVIEW = `agy:gemini-4-hydrogen-low`(selection ranked rank 0, policy 2026-12-05-rank.1, 구독 사용량 30%).
- **관측**: agy 1.5.25 목록에 `gemini-4-argon-*` 없음(Orchestrator (Argon) 만 남음). Antigravity 소비자 요금제에서 Argon 제거, Enterprise 에만 남음. Gemini API 는 12-15 부터 Argon → Carbon 리다이렉트. xAI 문서는 docs.grok.com 으로 301(출처 주소는 허용 목록 때문에 그대로).
- **남은 차단(이 PR 밖, Simon 결정 필요)**: ① Codex 레인 — 수집기가 `generation-probe`·`model-billing`·`model-quota-binding`·`task-policy` 를 pending 으로 둔다. 직접 CLI 연결은 verify_of·쓰기 노드를 받지 않는다. ② 호스트(Claude) — 요금 포함·사용량·추론 강도 증거가 없다.

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply` → 설치본으로 같은 요청 재계획(ready 확인).
- 2026-12-12 22:42 전: 레지스트리·순위표 재확인(D-137 절차, 하위 에이전트 3개 · 출처 24개).
- agy 업데이트마다 허용 목록 추가가 필요하다. 버전을 고정하지 않는 계약으로 바꿀지는 Simon 결정 전까지 그대로 둔다.

## 2026-12-05 22:08 / agy 1.5.25 자동 업데이트로 agy 레인 재차단 → 허용 목록 추가 (D-136, vibe 2.30.4)

갱신 시각: 2026-12-05 22:08 KST · 갱신자: Claude Code(Opus 5.5, Motion-Anal 세션). Simon: "바이브 계획기가 왜 blocked 인거야? 이거 풀어줘."

- **발견**: Motion-Anal 세션의 /vibe 계획(run motionanal-pr18-261205)이 blocked. 첫 원인은 agy 가 1.5.25 로 올라가(11-29 는 1.5.19) 설치본 수집기가 `usage-contract-unverified` 를 내 agy 레인 전부를 막은 것이다. 다른 벤더 코드 리뷰(Neon high CODE_REVIEW 자문)도 그래서 없었다.
- **수리**: 1.5.25 `/usage`(PowerShell, 빈 폴더) = `num_turns` 0·토큰 0·`duration_seconds` 0·status SUCCESS, `command.data.groups` 구조 동일 → `AGY_USAGE_VERSIONS` 와 테스트 목록에 1.5.25 추가. 1.5.25 를 넣은 임시 사본 수집기: antigravity ok, agy 레인 5개 available. Gemini 주간 70% 남음. vibe 테스트 550 OK, run_ci 145 PASS.
- **남은 차단(이 PR 밖)**: ① 순위표 rank.2·레지스트리 창이 12-05 12:22 에 끝나 모든 작업이 situational(아래 큐의 재확인을 못 함). ② Codex 레인: 수집기가 `generation-probe`·`model-billing`·`model-quota-binding`·`task-policy` 를 pending 으로 두고, 직접 CLI 연결은 verify_of·쓰기 노드를 받지 않는다. ③ 호스트(Claude): 요금 포함·사용량·추론 강도 증거가 없다. ②③은 증거 수집과 연결의 설계 작업이고 Simon 결정이 필요하다.

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply` → 설치본 수집기 antigravity ok 확인.
- 레지스트리·순위표 재확인(창 만료됨, D-134 절차).
- agy 업데이트마다 허용 목록 추가가 필요하다. 버전을 고정하지 않는 계약으로 바꿀지는 Simon 결정 전까지 그대로 둔다.

## 2026-11-29 08:36 / agy 1.5.19 자동 업데이트로 agy 레인 재차단 → 허용 목록 추가 (D-135, vibe 2.30.2)

갱신 시각: 2026-11-29 08:36 KST · 갱신자: Claude Code(Opus 5.5). Simon: "argon도 역할이 있을텐데... 너무 뺀거 아니야? 그리고 최종 작업까지 한거야?"

- **발견**: 08:32 점검에서 agy 가 1.5.19 로 올라가 있었다(11-28 은 1.5.18). 설치본 `runtime_collect.LocalBackend().collect("antigravity")` 가 `usage-contract-unverified` → 한국어 초안·Gemini 자문 레인이 전부 막혀 있었다. 이틀 연속 같은 고장이다.
- **수리**: 1.5.19 `/usage`(PowerShell, 빈 폴더) = `num_turns` 0·토큰 0·`duration_seconds` 0, `command.groups` 구조 동일 → `AGY_USAGE_VERSIONS` 와 테스트 목록에 1.5.19 추가. Gemini 주간 62% 남음.
- **Argon 재확인**: `agy models` 에 `gemini-4-argon-low/medium/high` 가 아직 있다. `antigravity.google/docs/models` 의 Argon 항목은 "Leaving on Nov 30" 이고 이미 숨김 처리돼 있다. D-133 의 네 자리 이전(Carbon)은 그대로 둔다. 잃은 것은 속도(D-133 평가 합계 Argon 511초 · Carbon 1143초)와, Simon 블라인드 선호(Argon 2:1)가 Carbon 으로는 검증되지 않았다는 점이다.

- **이행**: PR #219 머지 512ed67 → dist 1.1019.0(ed812af9) → 설치 `20261129-vibe-2302-512ed67`(selftest 286/0·104/0). 설치본 수집기 antigravity ok.
- **후속(2.30.3)**: 수집기 실패가 보고에 안 보였다(JSON `error_code` 에만 남음). SKILL.md 에 "실패한 surface 와 `error_code` 를 보고 첫 줄에" 한 줄을 넣었다. 버전 고정 게이트는 그대로다.

### 다음 작업 큐
- 2.30.3 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply`.
- 12-01 이후: agy 목록에서 Argon·3.8 Flash 가 실제로 빠졌는지 확인.
- 12-05 12:22 전: 레지스트리·순위표 재확인.
- agy 업데이트마다 허용 목록 추가가 필요하다. 버전을 고정하지 않는 계약으로 바꿀지는 Simon 결정 전까지 그대로 둔다.

## 2026-11-28 15:30 / 권장 후속 전부: 허브 원격 이전·지침 3파일·ai-debate GPT 좌석·레지스트리 갱신 (D-134, vibe 2.30.1 · ai-debate 0.2.10)

갱신 시각: 2026-11-28 15:30 KST · 갱신자: Claude Code(Opus 5.5). Simon: "옳은 깃허브는 simonkstack 이잖아. 거기에 해야지. comm-hub는 지웠어. 그리고 권장사항 모두 진행해." → 허브 방식 질문에 "허브 전체를 hub 브랜치로".

- **허브 원격**: `E:\Coding Infra\AI Infra\Communication` origin = 이 레포. `remote.origin.fetch` = `+refs/heads/hub:refs/remotes/origin/master`, `remote.origin.push` = `refs/heads/master:refs/heads/hub`, `branch.master.merge` = `refs/heads/hub`. 그래서 hub-backup·watchdog·score 는 그대로 `origin/master` 를 본다. 4,580 커밋 push(공개). 전체 이력 키 패턴 검사 0건(logcat "task-" 오탐 1). `hub` 브랜치에는 워크플로가 없어 Actions 가 돌지 않는다.
- **루트 지침**: `E:\Coding Infra` CLAUDE.md·AGENTS.md·GEMINI.md §21 의 한국어 산문 = Neon medium(대체 Carbon medium), 윤문 기본 = Gemini 초안. 고치기 전 사본 `_archive/instructions-261128-d133/`.
- **ai-debate 0.2.10**: OpenAI 좌석 `gpt-6.2-astra` @xhigh. canary 1회(이 좌석 argv, 6초, 정답, 배너 model gpt-6.2-astra · reasoning effort xhigh, Codex 사용량 64%).
- **레지스트리 2026-11-28.2 · 순위표 rank.2**: 경로 모델 10개 출처 28개 재확인(12:22:07, 전부 200) → grok-4.7 별칭·Hydrogen 요금제 문구만 바뀜. 창 2026-12-05 12:22:07 까지.

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -Apply`.
- 12-01 이후: agy 목록에서 Argon·3.8 Flash 가 실제로 빠졌는지 확인(키는 원장용으로 남김).
- 12-05 12:22 전: 레지스트리·순위표 재확인.
- grok CLI 메타데이터 RPC 가 오류다(사용량 확인 불가) — grok 레인을 쓰기 전에 원인 확인.

## 2026-11-28 09:44 / Gemini 4 Argon 자리를 Carbon 으로 (D-133, vibe 2.30.0 · ai-debate 0.2.9)

갱신 시각: 2026-11-28 09:44 KST · 갱신자: Claude Code(Opus 5.5). Simon: "새 모델을 평가한 뒤에 스킬에 반영, 깃허브 반영, 이 컴퓨터 설치." PR #217.

- **왜**: Antigravity 모델 표가 Gemini 4 Argon·3.8 Flash·GPT-OSS-120b·Claude 4.6 의 2026-11-30 제거를 알린다. D-131 의 Argon 네 자리(추론 2차 의견·최종 리뷰·설계 보조·한국어 초안 대체)와 ai-debate Gemini 좌석이 12-01 부터 갈 곳이 없었다.
- **결정**: Carbon high = REASONING_ABSTRACT·CODE_REVIEW_FINAL rank 0, PLAN_ARCHITECTURE rank 1. Carbon medium = KOREAN_PROSE 대체. ai-debate Gemini 좌석 = `gemini-4-carbon-high`. Neon 1순위·Hydrogen·GPT-6.2·Claude 는 그대로. 근거 [D-133](../skills-src/vibe/references/d133-carbon-routing.md).
- **실측**: 과제 6개(정답 기계 채점) × Carbon·Argon·Neon, 실행기와 같은 `agy --print` argv 18회 → 셋 다 27/27. Carbon 1143초·출력 95k 토큰(Argon 511초·41k, Neon 492초·53k). Gemini 주간 17.8% → 24.3%. 스크래치 `carbon-eval/`(세션 임시 폴더).
- **곁 수리**: agy 가 1.5.18 로 자동 업데이트돼 `runtime_collect` 가 모든 agy 경로를 `usage-contract-unverified` 로 막고 있었다. 1.5.18 `/usage` 0턴·0토큰 실측 뒤 허용 목록에 추가.
- **11-28 08:47 설치 보충**: D-131(2.29.0) 은 11-24 승인 뒤 이 PC 에 설치되지 않은 채였다 → `20261128-vibe-2290-99b89fe` 로 설치(selftest 286/0·104/0). 허브 DECISIONS.md 에 D-131 줄이 없다(로컬 허브는 D-130 까지, 원격 comm-hub 는 "Repository not found").

### 다음 작업 큐
- 머지 뒤: main dist run 확인 → `update-local.ps1 -PluginPins …plugin-pins-261116 -PhysicalSkills 'ai-debate,careful,freeze,guard,unfreeze' -Apply` → 설치 확인.
- 12-01 00:00 전: 순위표·레지스트리 재확인(창 끝). Argon·3.8 Flash 가 agy 목록에서 실제로 빠졌는지 확인.
- ai-debate OpenAI 좌석은 아직 `gpt-6-astra`(D-101) — D-131 의 6.2 전환 범위 밖이었다. 바꾸려면 canary 1회와 함께.
- 루트 `E:\Coding Infra\CLAUDE.md` §21 의 "한국어 산문 → gemini-4-argon-high" 문장은 D-131/D-133 와 다르다(이 레포 밖, 3파일 동기화 대상).

## D-131 candidate · 2026-11-24 · vibe 2.29.0

GPT-6.2 Sol/Astra 병렬 배정, Gemini 4 세 모델의 구독용 agy 경로와 한국어 초안 정책을 갱신했다.
정책 기간, 근거, 반대 후기 및 게시 전 조건은 [D-131 결정 후보](../skills-src/vibe/references/d131-model-routing.md)에 있다.
2026-11-24 사용자 승인 원문은 “이 PC에 설치, 빌드 승인 + PR 병합, ~/.codex/AGENTS.md §9-1 교체”다.
승인한 5개 플러그인 빌드의 소스는 `f880bac359f65426bd86d16ede62c571af6860d1`이며, LF 체크아웃에서 생성한 로컬 배포 영수증 1.998.0을 사용했다. Claude content SHA-256은 `69667957c9678be910d0f073356f4069f1ce6d9b737a1ed2aeeaf8dfd83a38c5`, Codex content SHA-256은 `2ab944e855a01c9075bdb7f646df140e1f11ab2bda1233c5cc6c3302439dea10`이다.
승인값과 두 digest는 `distribution/dist-publish.allow`에 고정했다. 코디네이터가 PR 생성·병합과 전역 §9-1 변경을 맡는다. 병합 통지 뒤 작업자가 최신 main을 이 PC에 설치하고 selftest와 agy 링크 6개를 확인한다.


## 2026-11-16 07:55 / GPT-6.1 Sol 리서치·에이전트 1순위 + Codex CLI 레인 수리 (D-130, vibe 2.28.0)

갱신 시각: 2026-11-16 07:55 KST · 갱신자: Claude Code(Opus 5.5). Simon: "codex 리셋됐으니 검토해." → 짝 실측 보고 → "너가 발견한것을 포한해서 진행하자. 머지까지 진행해줘." 허브 D-130(6b7a8a93).

- **실측 근거**: 과제 8개 · xhigh · 읽기 전용 · 빈 폴더 · 블라인드 채점 — 점수 동일, 시간 Sol +6%(279.5 vs 262.8초), 출력 토큰 +28%. 공식 한도표(learn.chatgpt.com/docs/pricing, 07:0x 재확인) Plus·Standard Business 5시간 Astra 5-45 · Sol 15-160 메시지.
- **결정(D-130)**: 순위표 rank.2 — RESEARCH·AGENTIC = `gpt-6.1-sol`@xhigh → fable → opus(Astra 는 같은 Codex 한도라 폴백에서 뺌). 나머지 행 · 코디네이터 · 두 보안 게이트 · CLASS_LANES 기본 채움 · `codex_exec_argv` 는 Astra 그대로.
- **구현**: `routing.WITHDRAWN_LANE_SCOPES`(Sol = research-deep·terminal-ci-git 만 LANE_WITHDRAWN 면제) · `EFFORT_PINNED` Sol xhigh · `orchestrate.OWNER_LANE_TASKS`(CLI·Orca 후보를 작업 유형으로 한 번 더 좁힘 — research-deep 에 기획·글쓰기 단계도 있다) · 순위표 검증기는 그 두 행에서만 Sol 허용.
- **곁 발견 → 수리**: 이 PC 의 `codex exec` 는 성공한 턴에도 `error` 타입 경고 항목(훅 timeout clamp · skills context budget 초과)을 낸다. `execute_codex_cli.parse_result` 가 그래서 실제 실행을 전부 `CODEX_TOOL_OR_EVENT_UNVERIFIED` 로 거부하고 있었다. argv 에 `--disable hooks --disable apps --disable plugins` 추가, 파서는 엄격 그대로. 새 argv 1회 canary: Sol·Astra 둘 다 parse OK.
- **정정**: 보고 때 "2.7만 토큰은 스킬 때문"이라 했는데 실측하니 스킬 몫은 약 1천 토큰이다. 나머지는 Codex 자체 지시·도구·프로필 AGENTS.md(13.6KB)라 이번 변경 범위 밖.
- **리뷰·배포**: PR #212 CI 전부 통과 · Codex 리뷰 a99c06a 지적 0 · 배포 승인 source a99c06a content f7b523c2… Codex 5db35482…(PR 빌드 run 43767512800 RELEASE.json, 미리보기 1.995.0).

### 다음 작업 큐
- 머지 뒤: main 게시 run 확인 → `update-local.ps1 -Apply` 설치 → 허브 D-130 AMEND.
- 1주일 selection 기록으로 Sol 단계 품질 확인, 11-23 00:08 전 레지스트리 + 순위표 valid_until 재확인(그때 Sol 재판단).
- Orca 경로의 Sol canary 는 다시 돌리지 않았다(10-12 D-98 기록뿐) — Orca 로 Sol 을 띄우기 전에 1회.
- 그 밖에는 아래 03:30 블록 큐 그대로.

## 2026-11-16 03:30 / /vibe 화면 작업: Grok Bot 다음 로컬 Playwright·Chrome·Computer Use (D-129, vibe 2.27.0)

갱신 시각: 2026-11-16 03:30 KST · 갱신자: Claude Code(Opus 5.5). Simon: "혹시 computer use, chrome use, playwrite 자동설치 등에 대해 검토된거 있어?" → "grok bot 사용 여건이 안될경우 진행하려는 거야. grok bot은 vibe-bot 이거 아니야?"(맞다). 허브 D-129(9648d04d). PR #211.

- **결정(D-129)**: COMPUTER_USE 순위 = Grok Bot(vibe-bot) 0 → Playwright headless 1 → Claude in Chrome 2 → Computer Use 3. Bot 후보가 전부 막힐 때만 `runtime.gui_tools` 를 본다(handoff `host-gui`, 디스패치 없음). D-93 그대로.
- **게이트**: login·payment = Bot 전용 · submit/publish/delete/settings = `confirm_each`(Simon 채팅 확인) · Playwright = headless+isolated+포인터 잠금 가드, `signed_in` 불가 · Chrome/Computer Use = interactive 만 · 고정 surface 유지 · 리뷰어 벤더 분리 · 호스트 후보는 `assess_candidate` 그대로(가용·레지스트리 만료·모델 포함 과금·D-74 85%·품질 하한, $0) · 경로 유효시간 ≤ 호스트 valid_until.
- **자동설치**: 새 `scripts/collect_gui_tools.py`(MCP 등록·config·Chromium 완료 표시+실행 파일 확인, Claude 호스트만 검증). 이 PC 에서 `--install` 로 가드 `~/.claude/playwright-pointer-guard.js` + initScript 추가, 백업 `playwright-mcp.config.json.bak-20261116022940`. MCP 는 `@playwright/mcp@latest` 미고정(보고만).
- **리뷰**: Codex 5회(지적 3·3·3·2 → 867fd53 에서 0). 마지막 수정은 호스트 검사를 손으로 베낀 코드 대신 `assess_candidate` 하나로 합친 것(simple is the best).
- **D-127·D-128 마무리(같은 세션)**: PR #210 머지 d4fec0d · main 게시 run 43740943482 성공 · 설치 20261116-vibe-2260-d4fec0d · 허브 AMEND 6d94369d.

### 다음 작업 큐
- Simon: Playwright MCP 버전 고정(`@playwright/mcp@latest` → 검토한 버전) 여부.
- 11-23 00:08 전: 레지스트리 + 순위표 valid_until 재확인.
- 그 밖에는 아래 02:30 블록 큐 그대로.

## 2026-11-16 02:30 / /vibe 작업별 순위표 기본 배정 + simple is the best (D-127·D-128, vibe 2.26.0)

갱신 시각: 2026-11-16 02:30 KST · 갱신자: Claude Code(Opus 5.5). Simon: "상황별, 작업별, 작업 스케일별 매번 판단하는것을 단순화… 기본적으로 지금 배정할 작업별 순위를 따라서… 리스트 중에 없거나 usage로 인한 꼬임이 발생할때는 상황별 판단" · "코딩하는 놈한테는 simple is the best" · "깃허브상에 이용자가 많은 스킬이 있다면 그걸 응용하자". 허브 D-127(cea51b17) · D-128(77ad29f3). PR #210.

- **D-127**: `references/task-fit-policy.json` = schema 2 active 순위표(18개 유형 중 GUI 뺀 17개, 창 2026-11-16 01:50 ~ 11-23 00:08:40). 계획기가 게이트 뒤 가장 싼 경로들 안에서 순위 최고를 고르고 단계에 `selection` 을 남긴다. 표 밖 · 창 밖 · 순위 후보 전부 막힘 = `situational`(예전 점수 + 호스트 판단). 도구 막힘 → `fallback_task_type`(KOREAN_PROSE → KOREAN_DOC). 새 `scale`(small = 현재 세션 먼저, large = 워커 먼저). SKILL.md 표는 `scripts/sync_task_ranking.py` 생성물. `shadow_task_fit` 폐지. routing.py Orca 레인 표는 그대로.
- **D-128**: CODE_COMPLEX·SIMPLE·NEW·FIX 단계에 `principles`(SIMPLE_RULES)가 작업 의도로 붙고 Orca 과제 본문과 직접 CLI 프롬프트(`execute_cli.render_spec`, Codex 리뷰 지적으로 추가)까지 간다. 새 유형 `CODE_CLEANUP`(writes · 리뷰 · 품질 3 · 동작 보존 · 이번 실행 변경 파일 범위 · 리네임/이동/삭제 = 자동 머지 정지). `CODE_REVIEW` 는 REVIEW_RULES. 응용 출처(설치 없음): Karpathy 지침(MIT ★233k) · Anthropic code-simplifier(Apache-2.0) · cyclomatic-complexity-skill(Apache-2.0 ★409).
- **검토 판단(Simon 이 물은 정리 역할)**: 기능 코더가 정리까지 하면 diff 확대 · 에이전트 간 파일 경합 · 배송 정지 조건 충돌 → 분리했다. scale: large 코딩 뒤 CODE_CLEANUP 하나.
- **리뷰**: Codex 6751b34 지적 1(P2, CLI 로 principles 미전달) → 9105ae0 에서 고침 · 재리뷰 지적 0.
- **D-126 마무리(같은 세션)**: PR #209 머지 a2883e5 · main 게시 성공 · 이 PC 설치 20261116-vibe-2250-a2883e5 · 루트 CLAUDE/AGENTS/GEMINI §21 한국어 산문 줄 동기화 · 허브 AMEND df60977f.

### 다음 작업 큐
- 11-23 00:08 전: 레지스트리 + 순위표(valid_until) 같이 재확인. 표가 만료되면 모든 유형이 situational 이 된다.
- Simon: 보고서(https://claude.ai/artifact/F4ahYmdBQPTwMKagXhn9YQ) P3(C-realtime 분리) · P4(A-verify 보조 Gemini) 결정. P6 은 D-101 위반이라 철회했다.
- 그 밖에는 아래 01:50 블록 큐 그대로.

## 2026-11-16 01:50 / /vibe 한국어 산문 = Gemini 4 Argon (D-126, vibe 2.25.0)

갱신 시각: 2026-11-16 01:50 KST · 갱신자: Claude Code(Opus 5.5). Simon: "진행해"(D-107 을 /vibe 안으로 가져오자는 권고). 허브 6d3a4561(D-126). PR #209.

- **결정(D-126)**: 새 작업 유형 `KOREAN_PROSE`(공지·안내문·윤문·짧은 카피) → `kind=prose` → `scripts/execute_agy_prose.py` 가 `agy --print` 1회(`gemini-4-argon-high`, plan·sandbox·`--disable-slash-commands`) → 필수 review 단계가 수치·고유명사·날짜를 브리프와 대조. `KOREAN_DOC`(보고서·기술 문서)은 그대로 LLM 레인.
- **게이트**: D-74 사용량만. agy 1.5.9 무턴 `/usage` 계약(num_turns 0, 토큰 0)에서 Pro 는 Argon 버킷, Ultra 는 `gemini-*` 버킷. 85% 이상·미측정·오래된 관측이면 거부(종료 3). `--not-confidential` 없으면 보내지 않는다(회사 기밀 금지). 재전송 없음.
- **실측**: 사무실 공지 1건 47초(Argon 27초, 입력 27,016 토큰), Argon 주간 2.73% → 3.19%, 사실 전부 브리프와 일치. Orca `antigravity` 워커 `--model gemini-4-argon-high` 1회 배달 정답(run_f057f8196b72 · ctx_f0d8e02318b3) — D-28 #12 재현 안 됨. 일반 Gemini Orca 레인은 바꾸지 않았다.
- **곁들임**: `AGY_CLI_DISABLE_AUTO_UPDATE=true`(agy 는 `1` 을 무시). model-router 0.2.7 이 새 유형을 반영.
- **배포 승인**: source `5c2e372`, content `41b544b9…`, Codex `4e7c0440…`(PR 빌드 run 43736243932 RELEASE.json, 미리보기 1.976.0). Codex 리뷰(5c2e372): 지적 0.
- **조사 보고서**: 모델별 코딩 밖 강점 지도 https://claude.ai/artifact/F4ahYmdBQPTwMKagXhn9YQ — 제안 P1~P6(이미지 모델 확인·C-realtime 분리·Gemini 사실 대조 보조 등)은 Simon 결정 대기.

### 다음 작업 큐
- Simon: 보고서 제안 P3(C-realtime 분리)·P4(A-verify 보조 Gemini)·P6(GPT Terra·Luna 재개 여부) 결정.
- Codex 리셋(11-17 17:48) 뒤: image_gen 1장으로 실제 이미지 모델(2.6 여부) 확인 + PR #198 `@codex review`(D-122).
- 그 밖에는 아래 00:50 블록 큐 그대로.

## 2026-11-16 00:50 / /vibe 벤더별 최신 모델 (D-125, vibe 2.24.0)

갱신 시각: 2026-11-16 00:50 KST · 갱신자: Claude Code(Opus 5.5). Simon: "/vibe 스킬에 대해 벤더별 최신 업데이트를 진행하고, 여론을 조사해서 적절한 모델을 선정하고 푸시 머지 진행해줘". 허브 3f22d128(D-125). PR #208.

- **결정(D-125)**: B·A-verify·coding 2순위 `claude-fable-5-1` → `claude-fable-5-2` · C-realtime 1순위 `grok-4.6` → `grok-4.7` · C-platform 1순위 `gemini-3.8-flash` → `gemini-4-hydrogen`. 옛 키는 원장 호환용. GPT 는 `gpt-6-astra` @xhigh 그대로(D-101 — GPT-6.1 Terra 는 중간 등급). Opus·Sonnet·Haiku 5.5·코디네이터·두 보안 게이트·ai-debate Gemini 좌석(Argon) 그대로.
- **레지스트리 `2026-11-16.1`**(만료 2026-11-23 00:08:40 KST): `claude-fable-5-2`·`gpt-6.1-terra`·`gemini-4-hydrogen`·`gemini-4-carbon` 등록. 바뀐 제공사 사실은 `fable` 별칭(5.1 → 5.2) 하나. task-fit `2026-11-16-shadow.1`(순위 그대로). 10-28 만료 뒤 18일 동안 사실이 낡은 상태였다.
- **canary**: `claude-fable-5-2` Orca run `run_f057f8196b72` · `ctx_49c52654b156`(requested == effective, 세션 기록 모델 일치, 정답). ⚠ 세션 기록 entrypoint `sdk-ts` — Orca 새 에이전트 탭 설정이 채팅이면 Claude 워커가 Agent SDK 로 뜨고 Anthropic 은 별도 월 SDK 크레딧으로 센다(이 1회 정가 약 $0.88). `gemini-4-hydrogen` agy --print 1회 정답. `grok-4.7` 미실시.
- **사용량(11-16 00:14)**: Codex 96%(리셋 11-17 17:48) · Grok 100%(~11-20 12:38) · Claude 주간 11%·fableWeekly 0% · Gemini 98% 남음.
- **배포**: main 의 five-plugin-dist publish 는 11-11 부터 `content-not-approved` 로 실패 중이었다(승인은 릴리스 브랜치 2.23.1 내용). 이 PR 에 승인 커밋(`chore(release): approve the D-125 build`)을 넣었다 — source `bedc759`, content `1a9cd0aa…`, Codex `b79e9820…`(PR 빌드 run 43731296919 의 RELEASE.json, 미리보기 버전 1.972.0). Codex 리뷰(bedc759): 지적 0 · 👍.

### 다음 작업 큐
- Simon: Orca 의 새 에이전트 탭을 터미널로 둘지(Claude 워커를 대화형 구독 한도로) 결정.
- `grok-4.7` canary — Grok 리셋(11-20 12:38) 뒤. Orca 도움말이 이제 Grok·Antigravity `--model` 을 받는다고 적으니 `dispatch` 를 바꿀지는 그 canary 뒤에 본다.
- D-122 catch-up: PR #198 에 `@codex review`(Codex 리셋 뒤 — 이번에도 못 했다).
- 레지스트리 다음 재확인: 2026-11-23 00:08 KST 전.
- 그 밖에는 아래 10-24 16:50 블록 큐 그대로.

## 2026-10-25 08:50 / /cso 실행기 빌드 (VS 2022 Build Tools, E 드라이브)

갱신 시각: 2026-10-25 08:50 KST · 갱신자: Claude Code(Opus 5.5). Simon: "e 드라이브에 빌드 도구 설치해줘". 레포 코드 변경 없음.

- **빌드 도구**: Visual Studio 2022 Build Tools 17.14.42 + C++ 워크로드(권장 포함)를 `E:\Program Files\Microsoft Visual Studio\2022\BuildTools` 에 설치. 공유 구성요소(`Shared`)와 패키지 캐시(`Packages`)도 같은 폴더 아래. MSVC 14.44.35207 · Windows SDK 10.0.26100. winget(설치 관리자 해시 확인) 3분 20초, UAC 1회. 용량 E 4.6GB, C 약 1.8GB(Windows Kits 1.67GB 는 위치를 바꿀 수 없음).
- **/cso 실행기**: `python scripts/install_runtime.py --clone --apply --force`(main 6b668db, 1분 7초) → `cso launcher: built`. `gstack-cso-launcher.exe --version` = 3.0.0(ABI 3), `.gstack-cso-generation` 해시 = 코어 SHA-256(`86b4fcee…`). /cso 는 더 이상 '평가 안 됨'으로 끝나지 않는다.
- **doctor**(이 레포 대상): static-snapshot ready. 스캐너 6종(gitleaks·osv·semgrep·zizmor·trivy·schemathesis)과 로컬 격리는 Linux Docker 엔진이 없어 missing → 보고서는 대개 '부분(partial)'. Docker 는 설치하지 않았다(라이선스·WSL2 조건이 있어 Simon 이 고를 일).
- 10-24 블록의 "머지 뒤 update-local 반영 확인"은 10-24 18:0x 에 끝났다(후보 `20261024-vibe-2220-6b668db`, selftest 283/0·104/0, 허브 D-121 AMEND).

### 다음 작업 큐
- 아래 10-24 16:50 블록 큐에서 update-local 항목을 뺀 나머지 그대로.

## 2026-10-24 16:50 / /vibe 이미지 생성 = Codex image_gen (D-121) · /cso 빌드 도구 답변

갱신 시각: 2026-10-24 16:50 KST · 갱신자: Claude Code(Opus 5.5). Simon: "빌드 도구가 뭔데? 이미지 생성은 codex 그냥 시켜. 막지마." 허브 a70780cc(D-121).

- **D-121(Simon 지시)**: vibe 2.22.0. `IMAGE_GENERATION` 이 제공자 $0 하드캡 계약(D-32) 때문에 늘 막히던 것을 풀고, Codex 내장 `image_gen` 으로 보낸다. 막는 조건은 D-74 사용량 게이트만(ChatGPT 로그인 · 계정 확인 · codex 사용량 85% 미만 · 한도 미도달).
  - `runtime_collect.py` 가 `image_tools` 에 `codex:image_gen`(전송 `codex-image`)을 넣고, `orchestrate.py` 의 `assess_codex_image_tool` 이 판정한다. host-image(D-32) 경로는 선택지로 남는다.
  - 새 실행기 `skills-src/vibe/scripts/execute_codex_image.py --prompt-file <brief> --out <절대 .png> [--transparent]`: 보내기 직전 사용량 재확인 → `codex exec`(gpt-6-astra@xhigh, workspace-write, 임시 폴더) 1회 → 롤아웃의 `image_gen.generation` 기록에서 PNG 저장 + `<name>.receipt.json`. 재전송 없음. 종료 0/2/3/4.
  - 실측: canary(직접 `codex exec`) 25초 · 사용량 41% → 42%. 실행기 끝까지 1회 44초 · 45% → 45%(입력 135,774 토큰, Codex 가 사용자 훅·스킬 목록을 그대로 읽어 입력이 큼).
  - 테스트: `test_execute_codex_image.py` 17 · `test_orchestrate.py` 162 · `test_runtime_collect.py` 41 · `test_run_state.py` 67 · CLI 어댑터 2종 · model-router 통합 9 전부 통과. 스킬 품질 게이트 145개 PASS, vibe 검증 0 오류 0 경고.
- **/cso 빌드 도구(답변만)**: CSO 실행기는 Visual Studio 2022 C++ 빌드 도구(C++ 워크로드)가 있어야 빌드된다. 이 PC 에는 없어서 /cso 는 '평가 안 됨'. 설치는 Simon 이 고를 일(아래 10-21 블록의 명령 그대로).

### 다음 작업 큐
- 머지 뒤 `scripts/windows/update-local.ps1 -Apply` 로 이 PC vibe 2.22.0 반영 확인.
- 외부 스킬 `aldegad/sprite-gen` 의 '참고만' 사유 중 "vibe 이미지 게이트 우회"는 D-121 로 없어졌다. 설치는 여전히 Simon 동의가 필요(D-119).
- 그 밖에는 아래 10-24 13:30 블록 큐 그대로.

## 2026-10-24 13:30 / 예약 점검(D-98·D-99 Grok catch-up · grok-4.7 canary · D-105) · 외부 스킬 5종 검토

갱신 시각: 2026-10-24 13:30 KST · 갱신자: Claude Code(Opus 5.5). Simon: 10-18 예약 작업("남은것까지 진행") + "계속 이어서 진행해. 그리고 … 링크 스킬들도 검토해줘". 허브 b99ba254. 레포 코드 변경 없음.

- **Grok catch-up**(사용량 78%): D-98 은 OBJECT → 오케스트레이터 타이브레이크. 배치(gpt-6.1-sol 핀)는 D-101·D-102 가 이미 대체했고, 지적한 조건(심은 결함 canary 의 비어 있지 않은 출력, 자동 승격 없음, 두 경로 모두 active 모델)은 현행 구현이 지킨다. D-99 는 ACCEPT. 둘 다 FINAL(catch-up), DECISIONS AMEND 기록.
- **grok canary**(Orca run `run_f057f8196b72`, `--model`·`--effort` 없이 워커 1개, 도구 금지 한 줄 응답): launch 요청·실제 모두 model `None`, 워커 argv 는 `--permission-mode bypassPermissions` 뿐. grok 세션 기록 `current_model_id grok-4.7` · effort xhigh · usage `grok-4.7-build`(`-fast` 아님) · 한 줄 답에 입력 64,407 토큰. worker-stop 뒤 PID 소멸 확인. → Orca grok 워커는 CLI 기본값(grok-4.7)으로 뜨므로 C-realtime 1순위 `grok-4.6` 표기와 실제 실행 모델이 다르다. 레인 이전은 레인 변경이라 하지 않았다.
- **Codex 카탈로그**(10-24 13:09 수신): Daybreak 별칭 priority 11 · upgrade 없음 · 새 cyber 모델 없음 → 보안 게이트 핀 그대로(D-102).
- **D-105 승격 조건**: agy 인증서 경로 증명 시도 없음. D-105 이후 열린 토론 0건이라 Argon 좌석 실사용 계측 0/5. B 재검토 조건 미충족.
- **레지스트리**: 10-21 재확인분(`2026-10-21.1`, 만료 2026-10-28 21:32 KST)이 예약 작업의 10-25 기한을 이미 채웠다.
- **외부 스킬 5종 검토**(설치 0, 하위 에이전트가 클론을 읽기만 함; 보고 페이지 https://claude.ai/artifact/P4SMaVMNh3tscV6gc9EMb7 , 비공개):
  - `donchitos/claude-code-game-studios` — 아이디어만 이식. 스킬 74·에이전트 49·bash 훅 15(이벤트 8종)·상시 약 34K자. 엔진 버전 레퍼런스와 단계 게이트(gate-check)만 `phase4-game-orchestrator` 로.
  - `aldegad/sprite-gen` — 참고만. 기본 생성 경로(codex image_gen)는 vibe `orchestration.md` 가 $0 조건으로 막아 둔 경로이고(자동충전 OFF 도 요청별 상한이 아니다), description 이 일반 이미지 요청까지 잡아 그 게이트를 우회한다. 생성 없는 로컬 도구(cutout·slice·atlas)는 2nd-B 상태 에셋 작업 때 다시 본다.
  - `gamedev-skills/awesome-gamedev-agent-skills` — 참고만. 실제로는 스킬 76 + 라우터 1의 플러그인 마켓(훅 0). 게임을 시작하면 엔진 하위 플러그인 하나만(web-engines 약 2.8K자) 업스트림에서 별도 설치.
  - `leonxlnx/taste-skill` — 아이디어만 이식. `simon-design-first` 와 트리거·흐름이 충돌하고 자체 블라인드 평가 5라운드 중 4번 무스킬보다 낮다. 인벤토리 + 경쟁사 테스트 → design-first, 헤드라인 2줄·여백 규칙 → design-review.
  - `juliusbrussee/caveman` — 아이디어만 이식. 로컬 `skills-src/caveman`(1.0.0)은 mattpocock 경유 옛판이고 "약 75%" 주장을 들고 있다. 업스트림 자체 측정은 "Answer concisely." 대비 −3%. 업스트림 훅 출력에 에이전트용 권유 문구(`src/hooks/caveman-activate.js:608`)와 기본 켜진 사용 통계 전송이 있다.

### 다음 작업 큐
- 이식 PR(각각 skill-gen-agent 검증): ① `caveman` — v4 규칙 5개(부정어·조사 보존, 약어/화살표 금지, 채팅 밖 평문, 질문은 완문) + 꼬리 블록 예외, 75% 주장·HTML 절 삭제 ② `simon-design-first`·`design-review` — taste 규칙 3개(design-first 변경은 quick 토론 대상) ③ `phase4-game-orchestrator` — 엔진 버전 레퍼런스·단계 게이트·에셋 매니페스트(게임 착수 때 해도 됨).
- C-realtime 레인 `grok-4.6` → `grok-4.7` 이전 — quick 토론 또는 Simon 지시.
- 레지스트리 다음 재확인: 2026-10-28 21:32 KST 전.
- Simon: Claude Code 재시작 · claude.ai gstack 업로드 35개 삭제 · 카드 5(10-21 블록 그대로).
- 그 밖에는 아래 10-21 22:34 블록 그대로.

## 2026-10-21 22:34 / 레지스트리 주간 재확인(#193) · 안전 스킬 상태 `~/.simonk/state`(#194) · gstack 2단계 보류(D-120)

갱신 시각: 2026-10-21 22:34 KST · 갱신자: Claude Code(Opus 5.5). Simon: "지금 너가 하면 되는거 아니야?"(남은 일 처리). 허브 D-120.

- **#193 머지 6a40a66**: 레지스트리 `2026-10-21.1`, checked_at 2026-10-21 21:32:46(Codex 모델 캐시, 가장 이른 근거) → **만료 2026-10-28 21:32:46 KST**. 공개 49페이지 HTTP 200, 사실 267필드 전부 일치(전엔 미확인 2), 바뀐 사실 0, 레인·순위 변경 0. 새로 관찰만: Claude Mythos 5.1, xAI `grok-build-0.1`, Grok Voice 3.0. vibe 2.21.1.
- **#194 머지 16abde4**: careful 0.2.7·freeze 0.2.8·guard 0.2.4·unfreeze 0.2.2·investigate 1.0.2 의 상태 기본값 `${CLAUDE_PLUGIN_DATA:-$HOME/.simonk/state}`. 옛 `~/.gstack/freeze-dir.txt` 경계는 새 경계가 없을 때 계속 지키고(닫힌 쪽), unfreeze 가 둘 다 지운다. careful 은 옛 규칙도 더해서 읽는다. `~/.gstack` 은 만들지 않는다. 플러그인 투영 출력은 그대로. Codex 지적 1건(옛 slug 캐시) 수정.
- **이 PC**: update-local → 후보 `20261021-vibe-2211-16abde4`(276초), selftest 283/0·104/0, careful·freeze·guard·unfreeze 교체. `investigate` 는 D-68 대로 설치 대상이 아니라 설치본(1.0.0, 옛 gstack 판)이 그대로이고 쓰면 `~/.gstack` 을 다시 만들 수 있다 — 바꾸려면 D-68 재토론.
- **D-120**: gstack 2단계(`gstack-*` 약 1,700곳·`GSTACK_*` 429곳 개명)는 보류 — 동작 변화 없고 업스트림 갱신마다 충돌. Simon 이 원하면 연다.
- Simon 이 직접: `Harrness Eng/external` 4폴더와 보관 폴더 `skill-cleanup-261021` 삭제(되돌리기 불가).

### 다음 작업 큐
- Simon: Claude Code 재시작(HyperFrames 0.8.183 적용 + claude.ai 에서 뺀 플러그인 사본 122항목이 사라지는지 확인) · claude.ai gstack 업로드 35개 삭제 · 카드 5.
- 레지스트리 다음 재확인: 2026-10-28 21:32 KST 전.
- 남은 흔적(선택): `Harrness Eng/external/Legacy-open-cowork`(6월 사본), 옛 SimonK-stack 작업 폴더 63개의 `external/`.
- /cso: VS2022 C++ 빌드 도구가 있어야 함(쓸 때만).

## 2026-10-21 21:05 / vendored 외부 stack 5종 은퇴(#190) · /vibe 밖 스킬 연결(#191) · 이 PC 정리

갱신 시각: 2026-10-21 21:05 KST · 갱신자: Claude Code(Opus 5.5). Simon: "omo, omc 플러그인 인가 스킬인가 … 전부 지우고 싶어" + 정리표 v5 선택 + "남은 스킬들을 vibe 스킬이 오케스트레이션 또는 자동사용이 잘 되게 셋팅해줘". 허브 D-119.

- **SimonKCore#8 → 6f86006**: 플러그인 기반에서 `omc-upgrade`·`omo-upgrade`·`openharness-upgrade`·`opencowork-upgrade`·`designmd-upgrade` 제거(55 → 50). 고정된 플러그인 기반에 남아 있으면 `plugin_only_out_of_scope` 정확성 검사로 빌드가 멈추므로, 소스에서 뺄 때는 플러그인 레포 PR → `distribution/plugin-inputs.v1.json` 재고정이 한 묶음이다.
- **#190 머지 b4c7518**: `external/` 3개(4,667파일)·upgrade 스킬 5·`scripts/upgrade-vendor.sh` 제거, SimonKCore 재고정, 참조·개수 정리(skills-src 141, 5플러그인 186, core 59, Codex판 181), `stack-update` 2.0.1. CI 7/7, Codex 지적 0.
- **#191 머지 49a5fbf**: vibe 2.21.0 `scripts/host_roots.py`(읽기 전용) — Claude Code는 `~/.claude/skills` + `settings.json` 에서 켜진 플러그인의 `installed_plugins.json` `installPath/skills`, Codex는 `.agents/skills`·`.codex/skills`·`.codex/skills/.system`. 경로 목록은 저장하지 않는다. 설치 후보 안에서 도는 기본 catalog 는 5플러그인(186)만 보므로, 밖 스킬이 필요하면 이 출력을 `--root` 로 넘긴다. Codex 지적 4건(P2) 전부 수정·테스트.
- **이 PC**: update-local `-PluginPins %TEMP%/sk-plugin-pins-261021` → 후보 `20261021-vibe-2210-49a5fbf`, selftest vibe 283/0 · vibe-bot 104/0, stack-update 교체. 실측: host_roots 3경로 → inventory complete · 이상 0 · 밖 스킬 32 · 같은 이름 중복 0.
- **정리(삭제 아님, `~/.claude/_archive/skill-cleanup-261021/MOVED.md`)**: npm `oh-my-claude-sisyphus` 4.14.1 제거 · `~/.simon-stack`(vendor 5) · 설치된 upgrade 스킬 5 + `~/.agents/skills` 심링크 5 + `~/.claude/scripts/upgrade-vendor.sh` · HyperFrames 개인 사본 11·Codex 중복 11(플러그인 core-skills 0.7.109 → 0.8.183) · flow-debugger Stop 훅 해제 + 훅 파일·Codex·agents 사본. claude.ai `morning` 끔.
- 루트 CLAUDE/AGENTS/GEMINI §21 에 'SimonK-stack 밖 스킬 자동 사용' 한 줄, INFRA-MAP §1.3, 위키 omc·omo `status: deprecated`.

### 다음 작업 큐
- Simon: `E:\Coding Infra\Harrness Eng\external\` 의 oh-my-claudecode·oh-my-openagent·OpenHarness·open-cowork(약 430MB)는 `Legacy-` 이름 바꾸기가 '접근 거부'로 실패했다(원인 미확인, 6월 TradingAgents 도 같은 증상). 재부팅 뒤 탐색기에서 이름을 바꾸거나 직접 지운다.
- 옛 SimonK-stack 작업 폴더 63개에 `external/` 사본이 남아 있다(git 체크아웃). 작업 폴더 정리 때 함께 사라진다.
- `npx skills` 의 `lastSelectedAgents` 에 codex 가 있어 HyperFrames 를 다시 받으면 `~/.codex/skills` 중복이 돌아올 수 있다.
- 그 밖에는 아래 05:20 블록 그대로(gstack Phase 2, 안전 스킬 상태 이전, /cso 빌드 도구, claude.ai gstack 업로드 35개 삭제).

## 2026-10-21 05:20 / gstack 완전 통합(#188) · 런타임 `~/.simonk/runtime` · 옛 설치 보관

갱신 시각: 2026-10-21 05:20 KST · 갱신자: Claude Code(Opus 5.5). Simon: "simonk stack에 통합 마저 해주고, gstack의 흔적을 지워줘." + 선택 4개(런타임 이식 후 원본 보관 · 원본 읽기는 이 작업 동안만 · `~/.gstack` 통째 보관 · 쓸모 있는 새 스킬만 이식). 허브 D-117(+AMEND 9ec20903).

- **#188 머지 525f42b**: CI 7/7, Codex 리뷰 9라운드 38스레드 전부 수정·해결. gstack 출신 스킬 정본 = `skills-src/`(목록 `skills-src/VENDORED.md`, 43개). 신규 9(pr-review·make-pdf·diagram·document-generate·scrape·context-save·context-restore·test-audit·deslop-shared-libs) + open-browser. gstack-upgrade 제거, spec 제외(플러그인 전용 spec과 충돌).
- **런타임** `~/.simonk/runtime` = `python scripts/install_runtime.py --apply [--force]`(Windows 래퍼 `scripts/windows/install-runtime.ps1`). 고정 커밋 40자 정확 일치 → `git archive` → 홈 기준 경로만 치환 → VENDORED 스킬 덧씌우기 → `bun install --frozen-lockfile` + 빌드 → 필수 도구 확인 → 교체 → 설정 확인(실패 시 이전 런타임 복구). 상태 `~/.simonk/state`. 옛 원본은 보관됐으니 재설치는 `--clone`. CI 검사: `test_install_runtime.py`(17) · `test_runtime_refs.py`(2).
- **이 PC**: update-local 49개 교체·신규(`-PluginPins` 필수, 이번엔 `%TEMP%/sk-plugin-pins-188`), vibe 후보 `20261021-vibe-2201-525f42b` verify ok · Stop 훅 → 런타임 경로 · 37경로 → `~/.claude/_archive/gstack-261021`(1.61GB, 삭제 아님) · 루트 CLAUDE/AGENTS/GEMINI·INFRA-MAP gstack 문구 0 · claude.ai gstack 업로드 35개 끔. 보관 뒤 browse·설정·Stop 훅·slug 단독 동작 확인.
- CSO 실행기: 이 PC는 Visual Studio 2022 C++ 워크로드가 없어 빌드 안 됨 → /cso 는 '평가 안 됨'(설치기가 이유를 출력). 업스트림도 같은 조건부 빌드.

### 다음 작업 큐
- Simon: claude.ai '내가 만듦'의 꺼진 gstack 업로드 35개 삭제는 직접(사용자 지정 → Skills → 각 항목 메뉴 → 삭제). 보관 폴더 `~/.claude/_archive/gstack-261021` 은 필요 없다고 판단되면 직접 지움.
- Phase 2: 런타임 내부 `gstack-*` 스크립트·`GSTACK_*` env 이름 정리(설치기 치환 + 스킬 문서).
- 안전 스킬 5종(careful·freeze·guard·unfreeze·investigate)의 `$HOME/.gstack` → `~/.simonk/state` 이전(안전 투영 `plugin_bundle.py` 갱신 PR 필요).
- /cso 를 쓰려면 VS2022 Build Tools(C++ 워크로드) 설치 후 SimonK-stack 폴더에서 `python scripts/install_runtime.py --clone --apply --force`.
- 그 밖에는 아래 00:50 블록 그대로(카드 5, 안 쓴 스킬 정리).

## 2026-10-21 00:50 / claude.ai 설정 반영(카드 v7 1~4, Claude in Chrome) · 안 쓴 스킬·플러그인 조사

갱신 시각: 2026-10-21 00:50 KST · 갱신자: Claude Code(Opus 5.5). Simon: "진행해줘" → "이거는 보안때문에 로그인이 안된다. 내가 내 chrome에 띄워놨으니 chrome use를 써서 진행하자" → "내 이력을 확인해서 안쓴지 3개월이 넘는 플러그인/ 스킬들을 리스트업 해줘."

- 임시 프로필 Playwright 창(포트 없음)은 claude.ai 로그인이 보안 차단돼 접었다. Simon 의 Chrome + Claude in Chrome 으로 진행했다. `/chrome` 을 세션 중간에 켜면 도구가 붙지 않아 `claude --chrome --resume <세션>` 으로 다시 열었다.
- 카드 1: 앱 ZIP 4개 업로드(내가 만듦 35→39, 보안 검사 통과). 카드 3: gstack 스킬 25개 끔(새로고침 뒤 꺼짐 25 · 켜짐 14 = 남길 10 + 새 4).
- 카드 2: 프로필 지침 칸 v8.1.4(+표현 5줄) → v8.1.8. 칸 sha256 앞 12자 `a58d16a579d1` = `instructions/out/claude-ai_§0-6+§8-9.md`, 새로고침 뒤 재확인. 이전 내용은 로컬에 백업(해시 일치).
- 카드 4: claude.ai 플러그인 화면에는 Disable 이 없고, 상세 화면 스위치가 곧 '내 목록에서 제거'다. Simon 승인 뒤 6개(Sales·Human Resources·Finance·Marketing·Brand Voice·Operations) 제거. 복구는 플러그인 탐색에서 '추가'. 계정 커넥터 연결은 영향 없음.
- 실측: 새 대화 "사내 공지 초안" → Skills: humanize-korean, "앱 런칭 모션그래픽" → Skills: simon-motion-reference. 프로필(📌 채팅 제목 · 레인 말투) 적용 확인. 허브 D-116.
- 업로드한 계정 스킬은 Claude Code 에도 `anthropic-skills:<이름>` 으로 보인다.

### 다음 작업 큐
- Simon: 카드 5 — 승인 폴더를 연결한 대화에서 '📌 채팅 제목' 규칙이 몇 번 나오는지(1 이면 성공).
- 안 쓴 지 3개월 넘은 스킬·플러그인 목록(claude.ai 대화 209개 + 이 PC 기록) → Simon 이 고르면 정리.
- 그 밖에는 아래 10-19 10:45 블록 그대로(ai-debate amend 경로, Codex D-5 타이브레이크, Grok catch-up, 변환기 P2 3건, 레지스트리 재확인 10-25 09:19 전).

## 2026-10-19 10:45 / 모션그래픽 레퍼런스 스킬 · 리뷰 후속(v8.1.8 · ZIP 변환기) · catch-up 8건

갱신 시각: 2026-10-19 10:45 KST · 갱신자: Claude Code(Opus 5.5). Simon: "진행" → "모션그래픽 작업시 아래의 주소를 참고하게 할수 있을까? 스킬화 하던지 해서. 자동 사용 이라든가. https://prompt-motion.com/"

- **#184 `simon-motion-reference` 1.0.0**(f64804e, 허브 D-114): 모션그래픽·코드 렌더 영상 요청이면 prompt-motion.com 태그·항목·가이드 글에서 레퍼런스 2~3개를 링크·만든 사람과 함께 보여 주고, 도구 하나·비트맵·스틸을 정한 뒤 AI 티 줄이기 규칙으로 만든다. 사이트 신호 `use=reference`·`ai-train=no` 라 원문 복사 금지, 항목의 `npx skills add` 는 승인 전 설치 금지. 소유 SimonKDesign(디자인 22→23, 5플러그인 183, Codex판 178, skills-src 138). 이 PC: `update-local.ps1 -PhysicalSkills …,simon-motion-reference -Apply -Selftest` → 후보 `20261019-vibe-2200-f64804e`, selftest 283/0·104/0.
- **#183 지침 v8.1.8**(fffffff): #182 Codex P2 3건 — §9 첫 줄 '실제로 불러온 뒤 따른다', design-first 는 화면·UI·랜딩만, §6 강등에서 요약 그림 1장 유지. sha256 `7354408a1329`, claude.ai 사본 10,715자. `--apply` 백업 `CLAUDE.md.bak_261019_1001`.
- **#185 ZIP 변환기**(e970329): #181 Codex P2 5건 + 재리뷰 7건(출력 폴더·비밀 파일·실행 비트·주석·compatibility·복잡한 이동 값 원문 보존). 테스트 9→21. 앱 ZIP 4개 재빌드(내용 불변, 헤더만 변경). 남은 P2 3건(흐름 리스트 축약 매핑·JSON 미지원 YAML 이스케이프·`|+` 끝 빈 줄)은 실제 스킬에 없는 형태라 보류.
- **catch-up 8건**(허브 D-115): Codex 가 연 토론의 Claude 좌석을 이 세션이 채움(ACCEPT 7 · D-5 OBJECT → Codex 타이브레이크 요청 4133684b). `record --amend` 가 `agents/codex/*` 에 붙어 Single-Writer 와 충돌 — ai-debate 수정 후보.
- claude.ai 설정 화면은 Grok Bot 에 넘기지 않음(공용 클라우드 머신에 계정 로그인 = 커넥터·대화 노출).

### 다음 작업 큐
- Simon(카드 v7 https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2): ① ZIP 4개 업로드(이미 3개 올렸으면 simon-motion-reference 만) ② 프로필에 v8.1.8 사본(성공 신호 sha256 `7354408a1329`) ③ gstack 스킬 25개 끄기 ④ 플러그인 6개 Disable.
- 확인: claude.ai 에서 "공지 초안 써줘" → humanize-korean, "런칭 모션그래픽 만들어줘" → simon-motion-reference 가 불리는지.
- ai-debate: 다른 벤더 기록에 대한 amend 는 자기 outbox 로(수정 후보). Codex D-5 타이브레이크, Grok catch-up 8건(Grok 402, ~10-23 이후).
- ZIP 변환기 보류 P2 3건 — 실제 스킬에 그 형태가 생기면 처리.
- 그 밖에는 아래 12:04 블록 그대로(레지스트리 재확인 10-25 09:19 전).

## 2026-10-19 01:54 / 지침 v8.1.7: claude.ai 전용 §9 '상황 → 스킬' 3줄 + 앱 업로드 ZIP

갱신 시각: 2026-10-19 01:54 KST · 갱신자: Claude Code(Opus 5.5). Simon: "프로필을 늘리는 형태로 하면 손해니까, 00경우 00스킬 사용 이런식으로 하면 어때?" → "진행해줘".

- §9 '〔claude.ai에서만〕 스킬' 신설(claude.ai 사본에만): 한국어 글(메일·공지·문서) 작성·윤문 → humanize-korean · 흔한 기능·화면 → simon-design-first · 반복 요청인데 맞는 스킬 없음 → skill-creator 제안. 앱 스킬 설명 원문이 이미 덮는 스킬(docx·xlsx·pptx·pdf·deep-research·schedule·built-in-browser·karpathy-guidelines·plan-*)은 적지 않았다(허브 D-111·D-112).
- §8-8 '스킬은 쓰기 전 `/`로 로드됐는지 확인한다'를 §9 첫 줄로 합쳤다(§9 = 표 1개, 규칙 회계 0). Q-261019-07: §6 S 필수의 그래픽 줄을 '요약 탭에 그림 1장 + 길면 표·차트'로 바꿨다(줄 교체).
- 사본 이름 `claude-ai_§0-6+§8` → `claude-ai_§0-6+§8-9`(git mv). `split.py` 는 §9 를 claude.ai 사본에만 배정하고, 머리말 조사(§9는)를 맞춘다.
- `split.py --verify` 통과(sha256 `8478c8ba0eb3` · 불일치 0 · 절 구성 OK · 기준선 초과 0). claude.ai 사본 10,491 → 10,681자. 머지 뒤 `--apply`.
- 앱 업로드 ZIP: PR #181 `scripts/claude_app_skill_zip.py`(frontmatter 를 앱 허용 키로 정리). 산출물·재생성 스크립트는 레포 밖 `E:\Coding Infra\Harrness Eng\claude-app-skills\`(`build.ps1`, `dist\*.zip` 3개). humanize-korean 은 외부 스킬이고 라이선스 파일이 없어 앱판 SKILL.md(`overrides\`, 보조 에이전트 작성·호스트 검토)를 공개 레포에 넣지 않는다.

### 다음 작업 큐
- Simon(카드 https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2): ① ZIP 3개 업로드 ② 프로필에 v8.1.7 사본 붙이기(성공 신호 sha256 `8478c8ba0eb3`) ③ gstack 스킬 25개 끄기 ④ 플러그인 6개 Disable.
- 확인: 업로드 뒤 claude.ai 대화에서 "공지 초안 써줘" → humanize-korean 이 불리는지. 안 불리면 §9 줄이나 설명을 고친다.
- 그 밖에는 아래 12:04 블록 그대로.

## 2026-10-18 23:22 / 지침 v8.1.6: 본문에는 지시만 남김

갱신 시각: 2026-10-18 23:22 KST · 갱신자: Claude Code(Opus 5.5). Simon: "기능적인것만 명시하도록 수정하자. 불필요한 표기는 모두 삭제해."

- §0~§8 본문에서 이력·날짜·버전 표기, 출처 표기, 근거만 설명하는 문장, 절 사이 관계 메모, '미확인 — 실사용으로 채울 것' 같은 유지보수 메모를 지웠다(35곳). 지시와 근거가 한 문장에 섞인 곳은 지시만 남겼다.
- §8-8 '/compact·/clear·Rewind 미확인 — 8-4 PROGRESS.md로 대비' 줄은 8-4 와 같은 내용이라 지웠다(규칙 −1). claude.ai 사본에서 읽을 수 없던 '§7과 같은 무간섭 순서'는 '사용자 화면을 점유하지 않는 방법부터'로 바꿨다.
- 단일본 머리말 유지 규칙에 "본문(§0~§8)에는 지시만 쓴다 — 이력·근거는 변경 로그에"를 더했다. 머리말과 변경 로그는 어느 사본에도 실리지 않는다.
- `split.py --verify` 통과(sha256 `f79d6df97602`). claude.ai 사본 11,250자 → 10,491자. 머지 뒤 `--apply`.

### 다음 작업 큐
- claude.ai 프로필에 v8.1.6 사본 전체를 다시 붙이기(Simon). 카드 https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2 , 성공 신호 = 둘째 줄 `sha256 f79d6df97602`.
- 파일 작업 대화에서 '📌 채팅 제목' 규칙 개수 묻기(카드 2). 1 이면 정상.
- 그 밖에는 아래 12:04 블록 그대로.

## 2026-10-18 23:12 / 지침 v8.1.5: §8 조건 이름 'Cowork 작업' → '파일 작업', Q-261018-01 해소

갱신 시각: 2026-10-18 23:12 KST · 갱신자: Claude Code(Opus 5.5). Simon: "일반 대화랑 cowork 이 합쳐졌는데 나눌 필요 있어?" → "안된게 있으면 너가 해줘".

- 판단: 사본 구분(claude.ai / Claude Code)과 §8 조건은 유지한다. §8 은 앱이 아니라 "승인 폴더의 실제 파일을 직접 바꾸는가"로 켜지는 파일 안전 규칙이라서다. 이름만 'Cowork 작업'에서 '파일 작업'으로 바꿨다(머리말·§0-1 표·§3-1·§6·§8, `split.py` 의 사본 머리말 문구). §6 세션 목록과 §8-2 HANDOFF 갱신자에서 `Cowork` 는 `claude.ai` 로 합쳤다.
- Q-261018-01 해소(Simon 위임): §8-8 "Git 파이프라인(§7)은 리포가 아니면 적용하지 않는다"를 지웠다. §8 이 실리는 claude.ai 사본에는 §7 이 없고, git 은 §8-2 가 이미 Claude Code 로 넘긴다. v8.1.4 의 +1 과 상쇄해 규칙 회계 0.
- `split.py --verify` 통과(단일본 sha256 `71072f5a0067` · 불일치 0 · 절 구성 OK · 기준선 초과 0). 머지 뒤 `--apply` 로 `~/.claude/CLAUDE.md` 교체.
- 참고: 23:01 에 누군가 v8.1.4 그대로 `--apply` 를 다시 돌렸다(백업 `CLAUDE.md.bak_261018_2301`, 내용 차이 0줄). 이름 변경은 그때 원본에 없었다.

### 다음 작업 큐
- claude.ai 프로필에 v8.1.5 사본 전체를 다시 붙이기(Simon). 붙여넣기 카드 https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2 갱신됨. 성공 신호 = 둘째 줄 `sha256 71072f5a0067`.
- 파일 작업 대화에서 '📌 채팅 제목' 규칙 개수 묻기(카드 2, 10-04 이후 미확인). 1 이면 정상.
- 그 밖에는 아래 12:04 블록 그대로.

## 2026-10-18 22:32 / 지침 v8.1.4: §1-1 말투 '레인' 머지(PR #177, v8.1.3 번호 충돌 해소)

갱신 시각: 2026-10-18 22:32 KST · 갱신자: Claude Code(Opus 5.5). Simon: "머지 ㄱ".

- PR #177(다른 세션, 13:34 KST)이 §1-1 '말투 — 레인'(+47줄)을 v8.1.3 으로 달았는데, #178(D-107 포인터)이 먼저 머지돼 변경 로그가 충돌했다. main 을 PR 브랜치에 병합하고 레인 항목을 v8.1.4 로 바꿨다. 두 변경 모두 단일본에 들어 있다.
- `split.py` 로 사본 2개를 다시 만들었고 `--verify` 통과(단일본 sha256 `097ab5c6c649` · 불일치 0 · 절 구성 OK · 기준선 초과 0). 머지 뒤 `split.py --apply` 로 `~/.claude/CLAUDE.md` 를 교체한다(백업 자동).
- claude.ai 프로필: 13:07 에 §1-1 초안을 손으로 먼저 붙였지만, 그 뒤 51676b9 가 예시 머리줄(발췌 표시)과 인계 줄(§7·§8 우선)을 고쳤다. 프로필을 `instructions/out/claude-ai_§0-6+§8.md` 전체로 다시 붙여야 저장소와 같아진다.
- Codex 리뷰 P2 3건 중 2건은 51676b9 에서 반영했다. 남은 1건은 규칙 회계 +1 이다(유지 규칙 "규칙을 늘릴 때는 하나를 지운다").

### 다음 작업 큐
- Q-261018-01 (이월 1회 · 최초 26-10-18 13:34): §1~§8 에서 지울 규칙 1개를 Simon 이 정한다. 안 정하면 유지 규칙이 깨진 채로 다음 버전의 회계 기준이 없다. 정해지면 단일본에서 지우고 재생성 → `--verify` → PR → `--apply`.
- claude.ai 프로필 다시 붙이기(Simon, 위 사본 전체).
- 그 밖에는 아래 12:04 블록 그대로.

## 2026-10-18 21:24 / 지침 v8.1.3: 전역 §7 이 한국어 산문 규칙(D-107)의 정본 위치를 가리킨다

갱신 시각: 2026-10-18 21:24 KST · 갱신자: Claude Code(Opus 5.5). Simon: "고고"(D-107 을 `E:\Coding Infra` 밖 세션에도 닿게 하자는 제안에 대한 답).

- D-107 규칙은 12:50 에 `E:\Coding Infra` 의 CLAUDE.md·AGENTS.md·GEMINI.md 21절에 들어갔다(git 밖 파일, 사전 사본 `_archive/instructions-261018-d107/`). 그 폴더 밖 Claude Code 세션(예: `E:\2ndB`)에는 닿지 않았다.
- 단일본 v8.1.3: §7 첫 줄에 조건부 참조 한 구절을 붙였다 — 작업별 모델·도구 배정의 정본은 `E:\Coding Infra\CLAUDE.md` 21절이고, 한국어 산문을 쓰기 전에 그 절을 읽는다. 규칙 본문은 복사하지 않았다(§0-2). 새 규칙 줄 0.
- `split.py --verify` 통과(sha 불일치 0 · 절 구성 OK · 끊긴 참조 기준선 유지). 머지 뒤 `split.py --apply` 로 `~/.claude/CLAUDE.md` 를 교체한다(백업 자동).
- claude.ai 사본은 머리말 sha 한 줄만 바뀌었다. 본문이 같아서 다시 붙이지 않아도 된다.

### 다음 작업 큐
- 바뀐 것 없음(아래 12:04 블록 그대로).

## 2026-10-18 12:04 / D-106 코딩 분리(Sonnet 단순 · Opus xhigh 복잡) · D-107 한국어 글은 Argon 초안 · dist 1.867.0

갱신 시각: 2026-10-18 12:04 KST · 갱신자: Claude Code(Opus 5.5). Simon: "sonnet5.5는 간단한 코딩에 써야 하는거 아니야? 복잡한 코딩은 opus5.5 xhigh가 해야지." · "argon은 한국어 글쓰기에 적용하는건 어때?"

- **D-106**(#175, Simon 지시): vibe 2.20.0. D-103 이 Sonnet 을 복잡한 코딩 쪽에 둔 것을 바로잡았다.
  - 코딩 레인 `claude-opus-5-5` → `claude-fable-5-1` → `claude-sonnet-5-5`(Sonnet 은 단순 코딩 단계용으로 허용 목록 끝).
  - `routing.PROCESS_EFFORTS`: 코딩 공정의 Opus 기본 effort xhigh(다른 공정의 Opus 는 사다리 high/max 그대로). `effort_for`·`validate_effort`·`dispatch_argv`·`run_dispatch` 가 공정을 받는다.
  - 중앙 계획기 `OWNER_TASK_EFFORTS`: CODE_COMPLEX 의 Opus 는 cli·orca 에서 xhigh 만(호스트 세션은 묶지 않음).
  - task-fit `shadow.4`: CODE_COMPLEX = Opus xhigh 0순위 · Astra xhigh 1순위, CODE_SIMPLE = Sonnet medium 0순위 · Opus medium 1순위(Haiku 는 코딩 레인이 없어 뺌). A 클래스·WRITING 그대로.
- **D-107**(1단, Simon 블라인드 비교 근거): 한국어 산문(공지·안내·윤문·짧은 카피)은 호스트 세션이 `gemini-4-argon-high` 초안을 agy 로 받아 사실만 대조해 낸다. 블라인드 3과제: 공지 → Argon, 주간보고 단락 → Opus, 윤문 → Argon. 보고서·기술 문서는 당분간 Claude. /vibe 레인은 아니다(D-105 그대로).
- **dist 1.867.0**(`164a9b3`). 이 PC 후보 `20261018-vibe-2200-0f718bb`(selftest 283/0 · 104/0, 미리보기 current).

### 다음 작업 큐(바뀐 것만)
- Grok catch-up·4.7 canary: Grok 402, 리셋 ~2026-10-23 12:38 KST. one-shot 예약 10-23 12:47(이 세션에서만 유효).
- D-107 계측: 두 초안을 보여 준 경우 Simon 의 선택을 누적, 10건 뒤 재검토.
- 레지스트리 재확인: 2026-10-25 09:19 KST 전.

## 2026-10-18 10:22 / 예약 점검: Grok 402 로 catch-up 연기 · Daybreak 카탈로그 그대로

갱신 시각: 2026-10-18 10:22 KST · 갱신자: Claude Code(Opus 5.5). 10-13 에 걸어 둔 예약 작업(Simon "남은것까지 진행")을 처리했다. 코드 변경 없음.

- **Grok catch-up·4.7 canary**: 못 했다. 10:20 `seats` 에서 Grok 이 402(리셋 ~2026-10-23 12:38 KST)다. 09:11 에는 92% 로 READY 였는데 오전 토론 R1 두 번 뒤 402 가 됐다. 10-23 12:47 one-shot 예약(이 세션에서만 유효)을 다시 걸었다.
- **클라우드 봇 워크북 D-93 Relay 과제**: 보내지 않았다. 봇 사용량을 기계로 읽을 근거가 없고(위젯 Bot 행은 화면 캡처로만 보인다) 15분 안에 확보할 수 없었다.
- **레지스트리 재확인**: 오전에 끝냈다(`2026-10-18.1`, 만료 2026-10-25 09:19 KST, #172).
- **Codex 카탈로그**: `gpt-daybreak-blue-latest` 는 upgrade 없이 그대로(우선순위 11), 새 cyber 모델 없음. 고정 레인 이전 없음.
- **토론 Codex 좌석 모델**: 10-18 두 토론은 `gpt-6-astra` xhigh. 10-15 Codex 가 연 토론 `dbt-261015-021749` 는 "GPT-6"(자기 신고)만 남았고, 같은 시각 Codex 세션은 모두 `gpt-6-astra` 였지만 그 세션을 특정하지 못했다.
- **새로 본 것**: `catchup` 목록에 PROVISIONAL 토론 27건이 결석 좌석의 catch-up 을 기다린다. 그중 Claude 좌석 UNKNOWN 8건(10-06 다수 · `dbt-261015-021749`)은 Claude 세션이 직접 답할 수 있다. 이번 예약 범위 밖이라 손대지 않았다.

## 2026-10-18 10:17 / D-103 Sonnet 재진입 · D-105 Argon 등록(레인 없음) · dist 1.860.0

갱신 시각: 2026-10-18 10:17 KST · 갱신자: Claude Code(Opus 5.5). Simon: "gemini에서 argon 사용 가능해. 다시 검토 해봐. sonnet은 사용하는걸로 설정하자."

### 어디까지 왔나
- **D-103**(#172, Simon 지시, 토론 없음): vibe 2.19.0. 코딩 레인 `claude-opus-5-5` → `claude-sonnet-5-5` → `claude-fable-5-1`. task-fit `2026-10-18-shadow.3` 에서 Sonnet 5.5 가 CODE_COMPLEX high · WRITING medium 1순위로 돌아왔다. AA 재측정이 아니라 소유자 지시다. 매일 AA 감시 예약은 지웠다.
- **D-104 → D-105**(Argon, 4벤더 토론 두 번): 첫 토론(B, 실행기 + C-platform 1순위)은 내가 근거에서 "모든 /vibe 실행기는 코디네이터 인증서 없이는 돌지 않는다"를 빼서 나왔다. 사실을 넣어 다시 연 토론이 D-105(FINAL 4/4, A, 확신도 92)다.
  - 레지스트리 `2026-10-18.1`(만료 2026-10-25 09:19 KST)에 `gemini-4-argon` 등록, `routing.py` 레인은 없다.
  - ai-debate 0.2.8: Gemini 좌석 기본값 `gemini-4-argon-high`. agy 1.4.1 이 `gemini-3.1-pro` 를 0턴에 거부해 옛 기본값으로는 좌석이 답할 수 없었다.
  - 승격 조건: agy 인증서 경로 증명(초과 과금 없음 · API 키 폴백 없음 · 0턴 /usage) + 예정된 실제 토론 최대 5건 계측 → 그다음 B. A-verify 는 고난도 canary 뒤.
- Argon canary(10-18, 합성 n=1): 화면 녹화 검토는 코드 4개 · 심은 결함 2개 모두(34k 토큰, 41.5초), 심은 주장 10개는 10/10(Astra xhigh 도 10/10, 96.8초).
- **dist 1.860.0**(`62b9f07`, Claude `f812e5c8…` · Codex `4f6257e4…`). 이 PC 후보 `20261018-vibe-2190-839b368`(selftest 282/0 · 104/0, problems 0, 미리보기 current).

### 알고 넘어갈 한계
- /vibe 의 어떤 레인도 코디네이터 인증서 없이는 자동 실행되지 않는다. 레인 변경을 토큰 절감으로 설명할 때는 이걸 먼저 적는다.
- agy print 모드 심판 호출 한 번이 답을 쓴 뒤 자식 프로세스 때문에 끝나지 않아 그 트리만 끝냈다(토론은 재호출로 마침).
- task-fit 의 D-90 노트 한 구절이 AA 원문과 방향이 반대였다(D-103 노트에서 바로잡음, 원문 노트는 기록으로 둠).
- CI 가 돌리지 않는 테스트 13건 실패는 그대로다.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | Grok catch-up: `dbt-261012-124530`(D-98) · `dbt-261012-124540`(D-99) | Grok 95% 미만일 때(10-18 09:11 에 92%) | 의무 |
| B | grok-4.6 → 4.7 레인 canary | A 와 같이 | 1단 |
| C | agy 인증서 경로 확인(Antigravity 초과 과금 · API 폴백 여부) | 다음 Argon 논의 전 | 1단 |
| D | ai-debate Gemini 좌석(Argon) 실전 계측 최대 5건(시간 · 길이 · 근거 누락) | 다음 토론부터 | 1단 |
| E | 클라우드 봇 워크북 D-93 Relay 과제 | 봇 사용량 증거 확보 시 | 1단 |
| F | 레지스트리 재확인 | 2026-10-25 09:19 KST 전 | 1단 |

Simon 몫: "astra 말고는"에 Daybreak 포함 여부, Codex `service_tier = "priority"`, Codex Daybreak 하드웨어 키 안내.

## 2026-10-13 00:20 / D-102: 게이트 폴백 gpt-6-astra@xhigh 확정 · dist 1.854.0

갱신 시각: 2026-10-13 00:20 KST · 갱신자: Claude Code(Opus 5.5). Simon: "권장안대로 진행해"(10-12 17:07 보고에서 오케스트레이터가 (나)를 권했다).

### 어디까지 왔나
- **D-102**(#170, Simon 판정, 토론 없음): vibe 2.18.0. registry 2026-10-12.3과 task-fit 정책은 그대로다.
  - 생성물 게이트의 고정 배정은 `gpt-daybreak-blue-latest@xhigh` 그대로다. 그 레인이 설 수 없을 때만 `gpt-6-astra@xhigh`가 맡는다(`FIXED_FALLBACKS`).
  - 계획기는 게이트 단계에 제시된 Daybreak Orca 후보가 전부 가용성 사유(`GATE_UNAVAILABLE_REASONS`)로 거부됐을 때만 단계에 `gate_fallback`을 남긴다. 그 기록이 있을 때만 레인 표가 `FIXED_LANE_OVERRIDDEN`과 `G1_SEC_SAME_MODEL`을 내지 않는다.
  - packaged registry 경로에서는 그래서 지금 게이트가 `gpt-6-astra`로 간다(2.17.0에서는 막혀 있었다). 설치본에서 두 게이트 계획이 ready로 나오는 것을 확인했다.
  - 게이트 후보에는 Daybreak를 항상 넣는다(카탈로그에서 사라졌으면 `available: false`). 빼면 폴백이 열리지 않고 계획이 막힌다.
  - G1, 계획기의 Daybreak 차단, $0·G5·인증서 게이트는 그대로다. Simon이 먼저 말한 Opus 폴백은 채택하지 않았다(코딩과 같은 모델이 자기 산출물을 검사하게 된다).
  - 직접 Codex CLI 경로: 철회 GPT 5개는 `MODEL_WITHDRAWN_BY_OWNER`, astra의 xhigh 밖 effort는 `EFFORT_PINNED_BY_OWNER`. 호스트 세션 자신의 모델은 제한하지 않는다.
  - astra 게이트 canary: Orca `run_3607f8833d7e` · `ctx_56f442610119` · 10-12 23:26 KST. 요청 모델과 실제 모델 일치, 같은 결함 4개 샘플에 `GATE: BLOCK`과 CWE-89·78·22·502, 오탐 0. 심은 샘플 1건이다.
- **dist 1.854.0**(abc7b73). 이 PC 후보 `20261013-vibe-2180-ee13556`(selftest 282/0 · 104/0, problems 0).
- 같이 정한 것(오케스트레이터 판단, 허브 D-102에 기록): 계획기의 Daybreak 차단은 풀지 않는다 · "astra 말고는"의 예외는 Daybreak 게이트 한 자리 · 호스트 세션의 모델은 제한하지 않는다.

### 알고 넘어갈 한계
- 폴백 상태에서는 한 모델이 두 보안 질문에 모두 답한다. 두 게이트가 독립된 검사가 아니다.
- `gpt-6-astra`는 cyber 전용 모델이 아니다. canary는 심은 샘플 1건이고 루브릭 9개 검사 중 4개만 본다.
- 가드는 Orca 경로만 본다. host·직접 CLI로 간 게이트 단계는 고정·폴백 검사를 받지 않는다.
- 실행 전 Codex 카탈로그 확인은 서면 규칙이다. 스크립트가 하지 않는다.
- 호스트가 멀쩡한 Daybreak를 `available: false`로 보고하면 폴백이 열린다. 사유는 단계에 남는다.
- 어느 Orca 레인도 런치 인증서 전에는 자동 실행되지 않는다. 바뀐 것은 계획 단계다.
- A 클래스는 전부 claude라 Claude가 한도에 닿으면 멈춘다(codex 폴백 없음).
- canary를 돌리지 않은 것: 코디네이터로서의 astra, A 클래스 순서 변경, ai-debate Codex 좌석.
- CI가 돌리지 않는 테스트 13건이 실패한다(`scripts/tests/test_install_simonk_profile.py` 10, `scripts/tests/test_multi_terminal_entrypoint.py` 3). D-101 전 main에서도 같았다.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | Grok catch-up: 토론 `dbt-261012-124530`(D-98) · `dbt-261012-124540`(D-99) | Grok 리셋(10-17 23:12) 직후 | 의무 |
| B | grok-4.6 → 4.7 레인 canary | A와 같은 때, Grok 85% 미만 | 1단 |
| C | 클라우드 봇 워크북에 D-93 반영(Relay 과제, approval_ref=simon-261006-남은것까지진행) | 봇 사용량 포함 증거를 15분 안에 확보할 수 있을 때 | 1단 |
| D | 레지스트리 재확인 | 2026-10-19 11:43 KST 전 | 1단 |
| E | canary 3건: 코디네이터 astra, A 순서, ai-debate Codex 좌석(다음 토론의 `meta.json` 모델 값) | 다음 사용 때 | 1단 |
| F | AA Sonnet 5.5 공개판 재측정 확인 | AA 발표 시 | 1단 |
| G | 폐기 별칭이 아닌 cyber 모델이 `~/.codex/models_cache.json`에 나타나면 같은 canary 후 고정 레인 이전(폴백은 그대로) | 카탈로그 변화 시 | 1단 |
| H | CI 밖 실패 테스트 13건 정리 | 요청 시 | 1단 |

Simon 몫: "astra 말고는 쓰지마"에 Daybreak도 포함되는지(지금은 게이트 한 자리만 예외), Codex가 띄운 "Daybreak 모드 보안 설정(하드웨어 보안 키)" 안내, Codex `service_tier = "priority"` 유지 여부.

## 2026-10-12 16:55 / D-101: GPT 쪽은 gpt-6-astra@xhigh만 · 보안 게이트 Daybreak 복귀 · dist 1.849.0

갱신 시각: 2026-10-12 16:55 KST · 갱신자: Claude Code(Opus 5.5). Simon: "gpt 6.1 sol은 너무 느려서 빼기로 결정. 기획단계 gpt astra xhigh와 opus 5.5. 단순작업 sonet 5.5", "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자.", "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh."

### 어디까지 왔나
- **D-101**(#168, Simon 지시, 토론 없음): vibe 2.17.0 · registry 2026-10-12.3 · task-fit 2026-10-12-shadow.2 · ai-debate 0.2.7.
  - GPT 쪽에서 일을 받는 레인은 `gpt-6-astra` 하나이고 effort는 `xhigh` 고정이다(`EFFORT_PINNED`, off-ladder와 codex 직행 argv 포함).
  - 철회(`WITHDRAWN_LANES`, 키는 원장 호환용, 새 계획은 `LANE_WITHDRAWN`): `gpt-6.1-sol` · `gpt-6-luna` · `gpt-5.6-sol` · `gpt-5.6-terra` · `gpt-5.6-luna`. 결함이 아니라 소유자 지시다.
  - 코디네이터와 인가 게이트: `gpt-6-astra@xhigh`. 생성물 게이트: `gpt-daybreak-blue-latest@xhigh`(`DEPRECATED_LANE_PINS`의 한 자리만 통과).
  - A = `claude-haiku-5-5 → claude-sonnet-5-5 → claude-opus-5-5` · B/A-verify = `gpt-6-astra → claude-fable-5-1 → claude-opus-5-5` · C-realtime = `grok-4.6 → claude-opus-5-5 → gpt-6-astra` · C-platform = `gemini-3.8-flash → claude-opus-5-5 → gpt-6-astra` · 코딩과 D = `claude-opus-5-5`.
  - ai-debate OpenAI 좌석 기본값: `gpt-6.1-sol@xhigh` → `gpt-6-astra@xhigh`.
  - Daybreak canary(변경 전): Orca `run_b08adccb4ec8` · `ctx_41243c1a0d26` · 15:19~15:20 KST. 요청 모델과 실제 모델 일치, 결함 4개를 심은 샘플에 `GATE: BLOCK`과 CWE-89·78·22·502, 오탐 0.
- **dist 1.849.0**(c846fdd). 이 PC 후보 `20261012-vibe-2170-d3047e1`(selftest 265/0 · 104/0, problems 0).
- 오전의 D-98(게이트 `gpt-6.1-sol`)과 D-99(Haiku 2순위) 배치는 같은 날 D-101이 대체했다. 아래 블록은 그 시점 기록이다.

### 알고 넘어갈 한계
- **게이트는 자리만 고정됐고 자동 경로에서는 아직 동작하지 않는다.** 중앙 계획기가 Daybreak 후보를 세 가지 사유로 거부한다.
  - `MODEL_NOT_ACTIVE`: 레지스트리 lifecycle이 deprecated다(D-97부터).
  - 별칭 해석 증거: `resolved_model == gpt-5.6-sol`을 실행마다 관측해야 한다. 로컬 rollout에는 별칭 이름만 남아 아직 만들 방법이 없다.
  - 접근 프로그램 증거: `daybreak_blue`.
  - 뒤의 둘은 오늘 이전부터 있던 요건이다. 모델 자체는 Orca 수동 디스패치로 동작한다. 어느 Orca 레인도 런치 인증서 전에는 자동 실행되지 않는다.
- 중앙 계획기의 host·direct CLI 후보에는 "GPT는 astra만" 제한이 없다. Orca 레인 표, codex 직행 argv, shadow task-fit에만 걸려 있다.
- A 클래스는 전부 claude라 Claude가 한도에 닿으면 멈춘다(codex 폴백 없음).
- canary를 돌리지 않은 것: 코디네이터로서의 astra, A 클래스 순서 변경, ai-debate Codex 좌석.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | Daybreak가 안 될 때의 대체 판정: (가) Opus 5.5 + 그 경우만 G1 완화 (나) astra가 두 보안 게이트 겸임 + 그 경우만 G1_SEC_SAME_MODEL 완화. 권고는 (나) | Simon 답 | Simon |
| B | 게이트를 자동 경로에서 동작시키기: 계획기 `MODEL_NOT_ACTIVE`의 한 자리 예외, 별칭 해석 증거를 얻는 방법, 접근 증거 | A와 함께 | 2단 |
| C | 중앙 계획기 host·direct CLI 후보에도 "GPT는 astra만"을 걸지(Codex 호스트 세션의 자기 모델 포함 여부) | Simon 답 | 2단 |
| D | Grok catch-up: 토론 `dbt-261012-124530`(D-98) · `dbt-261012-124540`(D-99) | Grok 리셋(10-17 23:12) 직후 | 의무 |
| E | grok-4.6 → 4.7 레인 canary | D와 같은 때, Grok 85% 미만 | 1단 |
| F | 클라우드 봇 워크북에 D-93 반영(Relay 과제, approval_ref=simon-261006-남은것까지진행) | 봇 사용량 포함 증거를 15분 안에 확보할 수 있을 때 | 1단 |
| G | 레지스트리 재확인 | 2026-10-19 11:43 KST 전 | 1단 |
| H | canary 3건: 코디네이터 astra, A 순서, ai-debate Codex 좌석(다음 토론의 `meta.json` 모델 값) | 다음 사용 때 | 1단 |
| I | AA Sonnet 5.5 공개판 재측정 확인. Sonnet 5.5는 D-101로 이미 CODE_SIMPLE에 돌아왔다(Simon 지시) | AA 발표 시 | 1단 |
| J | 폐기 별칭이 아닌 cyber 모델이 `~/.codex/models_cache.json`에 나타나면 같은 canary 후 게이트 이전 | 카탈로그 변화 시 | 1단 |

Simon 몫: 위 A·C, "astra 말고는 쓰지마"에 Daybreak도 포함되는지, Codex가 띄운 "Daybreak 모드 보안 설정(하드웨어 보안 키)" 안내, Codex `service_tier = "priority"` 유지 여부.

---

## 2026-10-12 14:0x / 레지스트리 재확인(D-97) · 보안 게이트 이전(D-98) · Haiku 5.5(D-99) · dist 1.843.0

갱신 시각: 2026-10-12 14:0x KST · 갱신자: Claude Code(Opus 5.5). Simon: "재확인해봐".

### 어디까지 왔나
- **D-97**(#165, vibe 2.15.7): 레지스트리 재확인에서 제공사 사실 3건이 바뀌었다.
  - `claude-sonnet-5-5` 캐시 읽기 0.2 → 0.1(10-07 인하).
  - `gpt-daybreak-blue-latest` active → deprecated(OpenAI 폐기 표시, 종료일·대체 ID 없음).
  - `gemini-3.8-flash` 문서 갱신일.
  - 만료 **2026-10-19 11:43 KST**.
- **D-98**(#166, quick 토론 PROVISIONAL 3/4): 보안 생성물 게이트 레인을 `gpt-6.1-sol@xhigh`로 옮겼다.
  - Daybreak 키는 원장 호환용이고 새 계획은 `LANE_DEPRECATED`로 막힌다.
  - 루브릭·출력 형식·"빈 출력은 실패"·재승격 규칙은 `skills-src/vibe/references/security-artifact-gate.md`.
  - canary: 결함 4개를 심은 샘플에서 4개 모두 보고, 오탐 0.
  - 부작용: 게이트와 코디네이터가 같은 모델이라 코딩 라운드마다 `coordinator_conflict()` 경고가 난다. 토론 증거에 빠졌던 사실이라 허브 D-98 AMEND에 밝혔다.
- **D-99**(#166, quick 토론 PROVISIONAL 3/4): `claude-haiku-5-5` 등록, A 클래스 `gpt-6-luna → claude-haiku-5-5 → claude-sonnet-5-5 → claude-opus-5-5`.
  - canary: 정답이 정해진 A 클래스 과제 3개 전부 일치. 쿼터 절감과 10만 토큰 초과 입력은 미측정.
- **dist 1.843.0**, vibe 2.16.0, registry 2026-10-12.2. 이 PC 후보 `20261012-vibe-2160-4cd044b`(selftest 215/0·104/0, problems 0).
- 10-11 09:17 세션 예약은 실행되지 않고 사라졌다(세션 전용 예약의 한계). 10-06의 중복 번호 D-94는 D-94b로 정정했다.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | Grok catch-up: 토론 `dbt-261012-124530`(D-98)·`dbt-261012-124540`(D-99) | Grok 리셋(10-17 23:12) 직후 — 10-10 리셋 때는 이틀 안에 다시 100%가 됐다 | 의무 |
| B | grok-4.6 → 4.7 레인 canary | A와 같은 때, Grok 85% 미만 | 1단 |
| C | 클라우드 봇 워크북에 D-93 반영(Relay 과제, approval_ref=simon-261006-남은것까지진행) | 봇 사용량 포함 증거를 15분 안에 확보할 수 있을 때 | 1단 |
| D | 레지스트리 재확인 | 2026-10-19 11:43 KST 전 | 1단 |
| E | AA Sonnet 5.5 공개판 재측정 → D-90 재진입 판단 | AA 발표 시(10-12 11:48 기준 미발표) | 2단 |
| F | cyber 모델이 `~/.codex/models_cache.json`에 나타나면 같은 canary 후 게이트 이전 | 카탈로그 변화 시 | 1단 |

Simon 몫: Codex가 띄운 "Daybreak 모드 보안 설정(하드웨어 보안 키)" 안내, Codex `service_tier = "priority"` 유지 여부.

---

## 2026-10-06 13:4x / 레지스트리 재확인(D-95) · 남은 일 조건 점검(D-94b) · dist 1.831.0

갱신 시각: 2026-10-06 13:4x KST · 갱신자: Claude Code(Opus 5.5). Simon: "남은것까지 진행".

### 어디까지 왔나
- **D-95**(#161, vibe 2.15.6): 출처 43곳 재조회(전부 HTTP 200), 등록 필드 232개 중 불일치 0·확인불가 2. 제공사 사실 변경·새 모델·제거 0이라 날짜·버전·메모만 갱신.
  - 레지스트리 2026-10-06.1, 만료 **2026-10-13 12:45 KST**. task-fit 2026-10-06-shadow.1, ~10-13 12:50.
  - 승인 커밋에 CR이 섞여 테스트 파일이 깨진 것을 cd5aa92로 복구했다(instinct 기록).
- **D-94**: 남은 일 조건 점검. Grok 100%(리셋 10-10 23:12), AA Sonnet 5.5 공개판 재측정 미발표(10-06 09:13 재확인).
- ComfyUI 독립 검토(Codex 요청): `E:/AI/ComfyUI-Qwen21/studio-polish/test-results/claude-design-review.md`, 토론 dbt-261006-104848 catch-up ACCEPT.
- **dist 1.831.0**. 이 PC 후보 `20261006-vibe-2156-7e61904`(problems 0).

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | grok-4.6 → 4.7 레인 canary | Grok 리셋(10-10 23:12) 뒤, 85% 미만일 때 | 1단 |
| B | 클라우드 봇 워크북에 D-93 반영(Relay 과제, approval_ref=simon-261006-남은것까지진행) | 봇 사용량 포함 증거를 15분 안에 확보할 수 있을 때 | 1단 |
| C | 레지스트리 재확인 | 2026-10-13 12:45 KST 전 | 1단 |
| D | AA Sonnet 5.5 공개판 재측정 → D-90 재진입 판단 | AA 발표 시 | 2단 |

이 세션 예약(세션 전용, 닫으면 사라짐): 10-11 09:17에 A·B·C, 매일 09:13에 D.

---

## 2026-10-06 01:2x / Grok Bot 화면 작업 권한 전부 허용(D-93) · dist 1.825.0

갱신 시각: 2026-10-06 01:2x KST · 갱신자: Claude Code(Opus 5.5). Simon: "다 허용했으면 하는데" → 위험 설명 후 "전부 허용" 선택.

### 어디까지 왔나
- **D-93**(Simon 결정, #158, vibe-bot 0.10.0):
  - 과제 목표에 필요하면 봇이 로그인·계정 생성·결제·제출·게시·삭제·권한 변경까지 승인 없이 진행한다. 콘솔 과제서의 기본 금지 버튼은 없다.
  - 멈춤 지점: 2FA 코드, 봇 컴퓨터에 저장되지 않은 로그인, 과제가 막은 버튼, 지시와 다른 화면.
  - 과제별 보류: `--read-only`(신설)·`--forbid`·`--allow-change`.
  - B2는 코드·레포·DB 작업만 막는다. C2는 불합격이 아니라 `notices()` 알림이다(결제 금액·항목을 Simon 보고에 옮긴다).
  - 그대로: B1(비밀번호·토큰은 과제서·버스·결과 금지), B3 회사 기밀, B8 CLI 레인, 전송 승인, 봇 자체 사용량 초과 과금 금지.
  - 루트 `E:\Coding Infra` CLAUDE/AGENTS/GEMINI §21 동기화. 전역 `~/.claude/CLAUDE.md` §3·§7은 충돌하지 않아 그대로(§3=Claude 자신의 결제 실행, §7=insane-search 공개 웹 경계).
- **dist 1.825.0**. 이 PC 후보 `20261006-vibe-2155-762cffb`(vibe-bot 104/0, problems 0).

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 클라우드 봇 워크북(`/workspace/worklog/workbooks/_common.md`)에 D-93 반영 — Relay 과제, 전송에 Simon approval_ref 필요 | 봇이 옛 규칙대로 멈추면 | 1단 |
| B | 레지스트리 재확인 | 2026-10-12 14:17 KST 전 | 1단 |
| C | grok-4.6 → 4.7 레인 canary | Grok 사용량 85% 미만이 될 때 | 1단 |
| D | AA의 Sonnet 5.5 공개판 재측정 → D-90 재진입 판단 | AA 발표 시 | 2단 |

---

## 2026-10-05 23:5x / A 클래스 최신 모델 전환(D-91) · CI 밖 테스트 수리(D-92) · dist 1.817.0

갱신 시각: 2026-10-05 23:5x KST · 갱신자: Claude Code(Opus 5.5). Simon: "5.5로 전환해. 최신모델을써야지 왜 구모델을씀?"

### 어디까지 왔나
- **D-91**(Simon 지시, #155, vibe 2.15.5):
  - A 클래스를 `gpt-6-luna` → `claude-sonnet-5-5` → `claude-opus-5-5`로 바꿨다. 옛 `gpt-5.6-luna`·`claude-sonnet-5`는 원장 호환용으로만 남는다.
  - 사다리: Sonnet 5.5는 medium/high(xhigh·max는 정책 밖), 6-Luna는 low/medium.
  - 읽기 전용 Orca canary(run `run_0a369252175f`) 통과. 실행 인자와 세션 기록 모델이 일치했고, 워커의 자기보고는 둘 다 틀렸다.
  - 상태는 `pending-transport-and-certificate`다(Orca 런치 인증서 전이라 아직 동작 레인 아님).
  - D-90의 레인 보류는 이 지시로 대체됐다. Sonnet 5.5 task-fit 제외는 유지된다.
- **D-92**(#156): CI 밖에서 10-02 이전부터 깨져 있던 테스트 3묶음을 고쳤다. 대상은 entrypoint 9, model-router 통합 18 subtest, dispatcher 2다.
  - 원인은 planner 규칙이 바뀔 때 함께 갱신하지 않은 fixture였다. 제품 코드는 바꾸지 않았다.
  - skills-ci Windows job에 세 단계를 넣었다. 러너 TEMP 8.3 짧은 경로 문제는 `resolve()` 비교로 해결했다.
- **dist 1.817.0**. 이 PC 후보는 `20261005-vibe-2155-9ed5687`(problems 0)이다.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 레지스트리 재확인 | 2026-10-12 14:17 KST 전 | 1단 |
| B | grok-4.6 → 4.7 레인 canary(CLI 기본이 이미 4.7) | Grok 사용량 85% 미만이 될 때 | 1단 |
| C | AA의 Sonnet 5.5 공개판 재측정 → D-90 task-fit 재진입 판단 | AA 발표 시 | 2단 |

---

## 2026-10-05 20:3x / Sonnet 5.5를 vibe task-fit 정책에서 제외(D-90) · dist 1.806.0

갱신 시각: 2026-10-05 20:3x KST · 갱신자: Claude Code(Opus 5.5). Simon: "소넷 제외 했어? 그것도 같이 봤어야지... 하자" (레지스트리 재확인 때 AA 평가를 관측만 하고 넘긴 것에 대한 지적).

### 어디까지 왔나
- **D-90**(4벤더 quick 토론 FINAL 4/4, 블라인드 심판 Grok 76), #153(5117c38), vibe 2.15.4.
  - task-fit 정책(shadow)에서 `claude-sonnet-5-5`를 네 프로필 모두 제외했다.
  - CODE_SIMPLE 0순위는 gpt-6.1-sol·gpt-6-sol이고, 2순위에 opus-5-5 medium을 넣었다. WRITING 0순위는 opus-5-5다.
  - registry의 Sonnet 5 → 5.5 레인 이전은 `held-until-remeasure`로 멈췄다(재개 조건 기록). D-28 Sonnet 5 A 클래스 폴백 레인은 그대로다.
- **게시**: 같은 PR에 승인 파일 커밋을 넣어 main run이 바로 dist e2b1ccf = **1.806.0**을 게시했다. Claude판·Codex판 모두 Sonnet 항목 0을 확인했다.
- **이 PC**: 후보 `20261005-vibe-2154-5117c38`, problems 0.

### 알게 된 것
- 배포 콘텐츠가 바뀌는 PR은 같은 PR 안에서 승인 파일을 갱신하면 main이 빨간 상태로 남는 구간이 없다.
  1. 내용 커밋을 push한다.
  2. PR 빌드의 RELEASE.json에서 두 digest를 읽는다.
  3. 승인 커밋(source = 내용 커밋)을 더한다.
  4. 머지한다.
- 재진입 조건: AA가 공개판 Sonnet 5.5를 재측정한 뒤, 같은 작업 짝 평가에서 품질을 충족하고 대체 모델보다 쿼터 효율이 좋을 때, 그 프로필에만 되돌린다. 먼저 볼 자리는 CODE_COMPLEX high다.

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 레지스트리 재확인 | 2026-10-12 14:17 KST 전 | 1단 |
| B | AA의 Sonnet 5.5 공개판 재측정 확인 → D-90 재진입 판단 | AA 발표 시 | 2단 |

---

## 2026-10-05 17:2x / 남은 일 일괄 처리: 레지스트리 재확인(D-89) · 레거시 폐기(D-87) · Codex 배포(D-88) · dist 1.799.0

갱신 시각: 2026-10-05 17:2x KST · 갱신자: Claude Code(Opus 5.5). Simon: "지금 모두 진행." (남은 일 네 가지를 즉시 처리)

### 어디까지 왔나
- **레지스트리 재확인(D-89)**: #142 vibe 2.15.3. 출처 37개·폐기 페이지 6개를 다시 읽고 CLI 카탈로그와 대조했다. 162필드 중 일치 160, 불일치 0, 확인불가 2(gpt-5.6-terra·luna의 장문 cached_input). 새 만료는 **2026-10-12 14:17 KST**다. 승인 파일 #146 → dist 1.789.0.
  - 함정: #142가 배포 콘텐츠를 바꿨는데 승인 PR이 빠져 14:43~15:42에 main 게시가 거부됐다(공개 dist는 그동안 1.777.0 유지).
- **레거시 경로 폐기(D-87, full 4/4, 심판 Gemini 92)**:
  - PR-A #143: SessionStart 훅 읽기 전용, release.yml·D-33 hold 삭제, fence 테스트 교체.
  - PR-B #145: root skills/·root plugin.json·옛 install.sh·setup-repo·bootstrap 템플릿을 `_archive/`로 git mv. install.sh는 `--offline-package`만 남기고, validate.mjs는 카탈로그를 검사한다.
- **Codex 배포(D-88, full 4/4, 심판 Codex 87)**:
  - 1단계 #144: 빈 `.agents/plugins/marketplace.json`으로 Codex가 Claude 빌드(안전 스킬 포함)를 설치하던 경로를 막았다.
  - 2단계: #147 게이트 schema 2(Claude·Codex 콘텐츠 결속) → #148 승인 → 호스트 실측(설치 177·안전 0, 이전, 롤백 리허설 #149·#150) → #151 카탈로그 전환.
  - Codex 사용자: `codex plugin marketplace add Simon-YHKim/SimonK-stack` 후 `codex plugin add <id>@simonk-stack` × 5로 **Codex판 1.799.0**(177스킬)이 설치된다.
- **브랜치 정리**: 원격은 `main`·`dist`만 남았다. 머지 기록과 맞지 않던 6개는 `archive/branch/*` 태그로 보존했다.
- **이 PC**: 후보 `20261005-vibe-2153-b237fd5`, vibe 2.15.3, update-local current.

### 알게 된 것
- **배포 콘텐츠 판정**: `skills-src/` 변경(레지스트리 갱신 포함)은 항상 배포 콘텐츠다. 머지 뒤 main 빌드의 RELEASE.json digest로 승인 파일 PR을 바로 연다. 승인 파일은 이제 schema 2이고 `content_digest`와 `codex_content_digest`를 둘 다 적는다.
- **Codex 카탈로그 순서**: Codex는 `.agents/plugins/marketplace.json`을 `.claude-plugin/marketplace.json`보다 먼저 읽는다.
- **Codex 갱신 동작**: `marketplace upgrade`만으로는 설치본이 바뀌지 않는다. `codex plugin add`를 다시 실행해야 새 버전 캐시로 교체된다.
- **턴 없는 스킬 확인**: `codex app-server --stdio`의 `skills/list`로 모델 호출 없이 로드된 스킬을 셀 수 있다(스크래치 `codex_skills_probe.py` 방식).

### 다음 작업 큐
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 레지스트리 재확인 | 2026-10-12 14:17 KST 전 | 1단 |
| B | AA의 Sonnet 5.5 비용 프런티어 평가와 CODE_SIMPLE 순위 근거 검토(shadow 정책) | 다음 정책 검토 | 2단 |

---

## 2026-10-05 12:3x / README 사용설명서 재작성 · 안전 훅 안내문 정리(D-86) · 1.777.0 게시

갱신 시각: 2026-10-05 12:3x KST · 갱신자: Claude Code(Opus 5.5). Simon: "깃허브 read me 다시 작성해줘. 소개/사용설명서 느낌으로." + /goal "남은일이 없을때 까지 작업을 계속 진행해."

### 어디까지 왔나
- **README 재작성**(#138, 308afad): 날짜별 기록이 쌓였던 README를 소개·사용설명서 12절로 다시 썼다(설치·확인, 처음 써 보기, 일별 스킬 표·전체 목록, 안전 모드, 업데이트·롤백·제거, 레거시 이전, 문제 해결, 위젯, 개발자 안내). README.en.md도 같은 구조. 상대 링크 58개 깨짐 0.
- **안전 훅 안내문 flat 경로 정리**(#139, 04c06c8, 허브 D-86): 플러그인 `.simonk-runtime`에 그대로 실리는 check-careful.sh·check-freeze.sh 차단 안내문 3곳이 `~/.claude/skills/...`를 가리켰다. 경로 없는 문장으로 바꾸고 SKILL.md 본문은 flat·플러그인을 나눠 적었다. careful 0.2.6 · freeze 0.2.7 · unfreeze 0.2.1. 재발 방지 테스트 2개.
- **게시**(#140, 218c5cb): 승인 파일 D-86 → dist a63f5b0 = **1.777.0**. 다섯 플러그인 모두 1.777.0.
- **이 PC 설치**: 후보 `20261005-vibe-2152-218c5cb`, update-local status current, selftest vibe 188/0 · vibe-bot 97/0.
- **원격 브랜치 정리**: 머지된 PR head와 끝 커밋이 같은 82개를 이름 지정으로 삭제. 머지 기록과 맞지 않는 17개는 보존(docs/html-report-rules-260927, feat/aiuw-*-2609xx, feat/vibe-main-orchestrator-260923, plugin/simonk-stack 등 — 내용 확인 전 삭제 금지).

### 알게 된 것
- careful leaf 테스트는 이 PC에서 36개 약 20분 걸린다. 다른 무거운 명령과 동시에 돌리면 느려진다. 절반씩 나눠 포그라운드로 돌리면 10분 제한 안에 끝난다.
- 안내 문구를 바꿀 때는 옛 문구의 짧은 부분(예: "fix the hook")으로도 테스트를 검색한다. assertIn이 부분 문자열을 검사한다.
- 승인 파일 PR 전에는 main 빌드 게시 job이 content-not-approved로 실패한다(설계대로). 승인 PR 머지 뒤 main run이 초록이 된다.

### 다음 작업 큐(지금 할 일 없음, 날짜·결정 대기)
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 레지스트리 재갱신(알림 10-10 09:00) | 2026-10-11 21:46 KST 전 | 1단 |
| B | Codex 배포(D-76이 2단계로 미룸) | 별도 결정 | 2·3단 |
| C | D-33 hold와 레거시 경로 정리 | 별도 안건 | 3단 |
| D | 보존한 원격 브랜치 17개 내용 확인 후 정리 | 별도 | 1단(내용 확인 뒤) |

---

## 2026-10-05 04:5x / GitHub 마켓플레이스가 다섯 dist 플러그인을 제공(D-76·D-82 완료)

갱신 시각: 2026-10-05 04:5x KST · 갱신자: Claude Code(Opus 5.5). Simon: "남은 작업 모두 완료하고 머지 한뒤 깃허브 머지까지 완료해" → /goal "남은일이 없을때 까지 작업을 계속 진행해."

### 어디까지 왔나
- **GitHub 배포 완료**: `.claude-plugin/marketplace.json`이 `git-subdir`·ref `dist` 다섯 항목을 가리킨다(PR #135). `/plugin marketplace add Simon-YHKim/SimonK-stack` 후 다섯 개를 설치하면 1.768.0이 된다(실측).
- **게시 게이트**(#129): `SIMONK_DIST_PUBLISH`(설정됨)와 커밋된 `distribution/dist-publish.allow`(D-코드·source·content digest). 새 내용은 승인 파일을 고치는 PR로만 나간다. D-33 hold는 release.yml과 SessionStart만 막는다.
- **실측 증거**(허브 D-76·D-82·D-84):
  - 4단계: 격리 설치·업데이트·롤백·줄끝 확인
  - 차단 해소: #127(비Windows 인터프리터 가드, 레거시 이전 문서), #128(시간 초과 시 Job Object로 트리 종료)
  - 세션 실측: `--plugin-dir`로 띄워 careful·freeze·unfreeze 확인
  - HTTPS 4A: 깨끗한 설치, 레거시 이전, 원격 세션 스모크
  - HTTPS B: 내용 변경 업데이트, 고버전 롤백, 다시 적용, 늦은 옛 빌드 거부
- **같이 고친 것**:
  - #129~#131 dist CI(숨김 폴더 artifact)
  - #132·#134 플러그인 `/unfreeze`의 `FREEZE_CLEARED` 출력(freeze 0.2.6)
  - #125 핀 태그
  - #126 레지스트리 2차 갱신(만료 2026-10-11 21:46 KST)
  - #136 테스트 timeout flaky
  - SimonKCore main fast-forward(D-80)
- **이 PC 설치**(D-85): 후보 `20261005-vibe-2152-286494e`, vibe 2.15.2, freeze 0.2.6, `status: current`.

### 운영 규칙(새로 생긴 것)
- main의 카탈로그 커밋은 되돌리지 않는다(설치된 플러그인이 not found가 됨).
- 롤백은 main에서 원인 커밋을 revert하는 것이다. 이전 내용이 더 높은 버전으로 재출하되고, 승인 파일도 함께 되돌아간다.
- 호스트는 버전이 다르면 낮아도 받는다. 늦은 옛 빌드를 막는 것은 게시 쪽 `decide`(not-newer-than-dist)다.
- PR 빌드의 버전은 병합 커밋 때문에 main보다 1 높게 보인다.

### 다음 작업 큐(지금 할 일 없음, 날짜·결정 대기)
| # | 작업 | 시점 | 단 |
|---|---|---|---|
| A | 레지스트리 재갱신(알림 10-10 09:00) | 2026-10-11 21:46 KST 전 | 1단 |
| B | Codex 배포(D-76이 2단계로 미룸) | 별도 결정 | 2·3단 |
| C | D-33 hold와 레거시 경로 정리 | 별도 안건 | 3단 |

---

## 2026-10-04 19:4x / 2026-10-04 / 권장안 기본 실행(D-73) · 배포 경로 결정(D-76) · 1~3단계 이행 · main 396aeae 설치

갱신 시각: 2026-10-04 19:4x KST · 갱신자: Claude Code(Opus 5.5). Simon: "권장하는 안건을 모두 반영해. 앞으로 변동사항이 있으면 권장하는 바가 항상 실행되게 하고, 바로 사용할수 있는 상태로 업데이트 하게 하자."

### 어디까지 왔나
- **규칙(D-73, 허브 PROTOCOL §35.9)**: 권장안은 되묻지 않고 실행한다. 완료는 PR → CI 녹색 → 머지 → 이 PC 설치 → GitHub 배포 경로 갱신 → 기록까지다. 루트 CLAUDE/AGENTS/GEMINI §10을 같은 뜻으로 맞췄다.
- **설치 파이프라인 레포화**(PR #120): `pwsh -NoProfile -NonInteractive -File scripts/windows/update-local.ps1 [-Apply] [-Selftest]`. 기본은 미리보기다. 후보 입력과 설치 바이트로 최신 여부를 판정하고, 실패하면 되돌린다. 메모리가 부족하면(<3GB) 시작하지 않는다.
  - 메모리 회수 대응: 전체 실행이 10분을 넘으면 백그라운드에서 끊길 수 있다. 그럴 때는 `build-candidate.ps1` → `install-junctions.ps1` → `install-physical.ps1`을 단계별로 포그라운드에서 돌리고, 끝에 미리보기로 `status: current`를 확인한다.
- **오래된 PR #57·#54·#49**: 모두 대체됐다. 근거를 달아 닫았다(D-75). 열린 PR은 0이다.
- **vibe 2.15.0**(다른 세션 D-74): 포함 사용량으로만 판정하고 85%에서 막는다. 크레딧 잔액은 판정에 쓰지 않는다. 설치는 D-77, 두 세션이 함께 확인했다.
- **GitHub 배포 경로(D-76, full 4/4, 심판 Codex 85)**: 검증된 5플러그인 빌드를 `dist`로 배포한다. 실제 설치·업데이트·롤백을 증명하기 전까지는 D-33 펜스를 유지한다.
  - 1단계(PR #122): 경로 감사 5건을 소스에서 고치고, 절대경로 게이트를 넣었다. 예외 4곳은 `scripts/shipped_path_exceptions.json`에 문서화했다.
  - 2·3단계(PR #121): 릴리스 버전을 `1.<main 커밋 수>.0`으로 정했다. 콘텐츠 digest는 `bundle.json`에 따로 남긴다. `five-plugin-dist.yml`이 main에 push될 때마다 Windows에서 재빌드·검증한다(약 2.5분). 게시 job은 `vars.SIMONK_DIST_PUBLISH`가 없어서 꺼져 있다. 경로 감사는 상태로 판정하고, external_runtime_pending은 통과시킨다.
- **이 PC 설치(D-78)**: 후보 `20261004-vibe-2151-396aeae`. 설치된 버전은 vibe 2.15.1, vibe-bot 0.9.7, ai-debate 0.2.6, careful 0.2.4, freeze 0.2.3, guard 0.2.2다. update-local 미리보기 결과는 `current`, problems 0이다.

### 다음 작업 큐
| # | 작업 | 크기 | 단 |
|---|---|---|---|
| A | D-76 4단계 호스트 증거. 깨끗한 설치, 레거시 68→Stack 60 이전, 5플러그인 설치·충돌, 업데이트 감지, 이전 콘텐츠를 더 높은 버전으로 재출하해 롤백, 비Windows 안내·복구, dist `.gitattributes` 준수를 확인한다. 격리된 Claude Code 호스트(별도 설정 디렉터리)가 필요하다 | 큼 | 2단 |
| B | D-76 5단계: 별도 릴리스 승인 → `marketplace.json` 전환, D-33 펜스·hold 교체, `SIMONK_DIST_PUBLISH` 설정, 첫 dist 게시 | 중간 | 3단 |
| C | 플러그인 pin을 기능 브랜치에서 태그로 고정. SimonKCore `semantic_index.py` 절대경로를 고치고 pin을 상향 | 작음 | 1단 |
| D | `docs/INSTALL.md` 기간 분할(약 395KB, 400KB 직전) | 작음 | 1단 |
| E | 레지스트리 재갱신, 2026-10-11 13:05 KST 전 | 중간 | 1단 |

---

## 2026-10-04 14:5x / 지침 v8.1.2: claude.ai 일반 대화·Cowork 통합

갱신 시각: 2026-10-04 14:5x KST · 갱신자: Claude Code(Opus 5.5). Simon: "클로드 일반 대화와 코워크는 통합됐어. 지침을 통합/수정 진행해."

### 어디까지 왔나
- 단일본 v8.1.2:
  - 붙이는 곳을 3곳에서 2곳으로 줄였다(claude.ai 프로필 지침이 일반 대화·Cowork 공통, 그리고 `~/.claude/CLAUDE.md`).
  - §8 적용 판정을 'Cowork 앱'에서 '승인 폴더의 파일을 다루는 Cowork 작업'으로 바꿨다.
  - §0-1 표와 §3·§6의 Cowork 언급을 같은 뜻으로 맞췄다. 규칙 수 변화는 0이다.
- `split.py`: 사본 `profile_§0-6`과 `cowork_§0-6+§8`을 `claude-ai_§0-6+§8` 하나로 합치고 옛 사본 2개는 저장소에서 지웠다. `--verify` 통과(sha 일치, 절 구성 OK, 끊긴 참조는 기준선 그대로 2건).
- `~/.claude/CLAUDE.md`를 새 판으로 교체했다(백업 `~/.claude/CLAUDE.md.bak_261004_1445`, 생성본과 바이트 일치).
- 붙여넣기 카드 v2: https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2
  - 카드 1: 프로필에 붙이기(9,114자, 칸의 글자 수 제한은 미확인)
  - 카드 2: Cowork 작업에서 '📌 채팅 제목' 규칙 개수 확인. 1이면 정상, 2면 중복, 0이면 프로필이 Cowork에 닿지 않는 것이다.

### 다음 작업 큐
| # | 작업 | 크기 | 단 |
|---|---|---|---|
| A | Simon: 카드 1 붙여넣기 → 카드 2 확인 결과를 알려 줌. 0이 나오면 `split.py` 배정을 다시 판정 | 작음 | 사람 단계 |
| B | 레지스트리 재갱신, 2026-10-11 13:05 KST 전 | 중간 | 1단 |

---

## 2026-10-04 14:33 / 레지스트리 갱신 · Orca canary PASS · 안전 런타임 20초 예산 · 후보 2142 설치(D-71)

갱신 시각: 2026-10-04 14:33 KST · 갱신자: Claude Code(Opus 5.5). Simon: "남은일 마저 진행해줘" → (메모리 부족 중단 뒤) "다시 진행해봐".

### 어디까지 왔나
- **레지스트리 갱신**(PR #114, vibe 2.14.1): 모델 턴 없이 갱신했다. 출처 28개와 task-fit 9개, CLI 카탈로그를 다시 읽었고 제거·개명된 모델은 없다. 새 만료는 **2026-10-11 13:05 KST**다. 같은 PR에서 적대 평가 `VENDOR_OF`와 `probes.json`에 D-67 새 레인을 추가했다.
- **D-67 Orca canary PASS**(PR #115, vibe 2.14.2): `claude-opus-5-5`@high와 `gpt-6.1-sol`@xhigh 모두 requested와 effective가 같았다. 워커는 레인마다 1개였고, 정지 뒤 PID가 사라진 것을 확인했다. 상태는 `pending-transport-and-certificate`다. native send 보류와 인증서 부재가 그대로라 아직 **동작하지 않는다**.
  - 관찰 1: Orca 워커는 전권 모드로 뜬다. 그래서 읽기 전용은 과제문으로만 지켜진다.
  - 관찰 2: Codex 워커는 priority tier를 물려받는다. 사용량 배수는 확인하지 못했다.
- **안전 런타임**(PR #116, freeze 0.2.2): 프로세스마다 5초이던 제한을 검사 한 번 전체 20초 예산으로 바꿨다. 실측 최대는 평상시 leaf 4.42초, 무거운 테스트 6개를 동시에 돌렸을 때 14.70초였다. 시간 초과 deny 사유에 "다시 시도해도 안전"을 적는다. `codex_guarded_policy.py`는 leaf deny를 그 사유 그대로 넘긴다.
- **후보 `20261004-vibe-2142` 설치**(D-71): 정션 8개와 freeze 실폴더를 바꿨다. 설치본 selftest는 vibe 188/0, vibe-bot 97/0이다.
- **claude.ai·Cowork 지침 붙여넣기 카드**: https://claude.ai/artifact/YKXcXAEnu1rXTet14cpLB2 — Simon 작업이다. 화면과 링크는 ⚠ 미확인이다.

### 다음 작업 큐
| # | 작업 | 크기 | 단 |
|---|---|---|---|
| A | 레지스트리 재갱신, 2026-10-11 13:05 KST 전(알림 작업은 10-10 09:00 그대로) | 중간 | 1단 |
| B | D-67 레인 인증서: 모델 포함·extra usage OFF·폴백 OFF 증거. Codex는 크레딧 사용 허용 상태라 조건을 채울 수 없다(묻지 않는다) | - | Simon |
| C | sonnet-5-5·6-luna 레인 여부, `exec_plan`이 opus-5-5 effort를 싣지 않음(격리 경로) | 작음 | 2단 |
| D | Codex 쪽 leaf 시간 제한 8초 재측정 | 작음 | 1단 |
| E | Cursor Share Data(Simon 판단) · 지침 카드 붙여넣기(Simon) · `docs/INSTALL.md` 기간 분할(400KB 도달 시, 지금 약 383KB) | - | - |

---

## 2026-10-04 04:35 / D-60 PASS · quick 토론 2건(D-67·D-68) · 후보 2140 설치(D-70)

갱신 시각: 2026-10-04 04:35 KST · 갱신자: Claude Code(Opus 5.5). Simon: "debate.py 실행중이고, heavy 로그인 했고, 그록봇은 시간이 됐으니 다음 작업 진행해줘" → "작업 완료 하면 머지 하자".

### 어디까지 왔나
- **Grok Bot D-60 PASS**(D-64 이행, 1단): `vb-c594b4d8`·`vb-0f14a5a0` 모두 succeeded·verified·0원. 자동 충전 컨트롤은 없고 On-Demand·월 한도는 Disabled. run 2건은 `run_state.py complete`로 닫았다. Cursor Settings에 `Share Data: Active`가 보였다(바꾸지 않았고 Simon에게 보고).
- **vibe-bot 0.9.6**(PR #109): G6가 콘솔 과제의 메뉴 범위("확인한 메뉴 경로", `Dashboard > Spending` 같은 경로)를 범위로 인정한다.
- **Grok catch-up 9건(D-56~D-64)**: 다른 세션이 끝냈고 모두 FINAL(허브 37a7ffb7). D-58의 Grok OBJECT는 D-60 판정을 근거로 호스트가 타이브레이크했다.
- **quick 토론 2건**(각 약 10분, 4/4):
  - D-67 Orca 레인: ADD_ALONGSIDE_KEEP_LEGACY(PR #110, vibe 2.14.0). `claude-opus-5-5`·`gpt-6.1-sol`은 **등록만** 됐고, canary 전에는 '동작'으로 보지 않는다.
  - D-68 investigate: SimonK 소스를 설치 대상에서 뺐다(PR #111, 표식 파일과 설치 가드). freeze·guard 0.2.1에 Windows 경고를 넣었다.
- **안전 런타임**(PR #112, careful 0.2.3, D-62 후속 5): 플러그인 런타임이 deny를 ask로 낮추지 않는다. 런타임 자체 실패도 deny다.
- **후보 `20261004-vibe-2140` 설치**(D-70, 1단): 정션 8개와 실폴더 careful·freeze·guard. 설치본 selftest는 vibe 188/0, vibe-bot 97/0. careful 훅 스모크 3/3.

### 다음 작업 큐
| # | 작업 | 크기 | 단 |
|---|---|---|---|
| A | 레지스트리 재갱신, 2026-10-10 21:42 KST 전 | 중간 | 1단(절차 반복) |
| B | Orca canary(읽기 전용 1회, launch.requested와 effective 대조) + 계정/과금 인증서 → D-67 레인 '동작' 판정 | 중간 | 2단 |
| C | `adversarial_eval.py` VENDOR_OF·`eval/probes.json`의 옛 레인명 정리, sonnet-5-5·6-luna 레인 여부 | 작음 | 2단 |
| D | 안전 런타임 5초 제한(부하가 걸리면 deny), `codex_guarded_policy.py`가 ask만 받음 | 작음 | 2단 |
| E | Cursor Share Data 설정(Simon 판단) · claude.ai/Cowork 400KB 지시 · `docs/INSTALL.md` 기간 분할(400KB 도달 시) | - | - |

---

## 2026-10-04 01:55 / 결정 3단 도입(PROTOCOL §35.8) · ai-debate 0.2.5

갱신 시각: 2026-10-04 01:55 KST · 갱신자: Claude Code(Opus 5.5). Simon: "이거 왜 이렇게 오래 걸리지? 결정 주체의 권한이 약한가? 의견 합치가 안 될 때는?" → 진단 보고 후 "제안하는대로 진행하자".

### 어디까지 왔나
- **진단**: 판정권은 약하지 않았다(블라인드 심판 1회로 매번 결정, 비준 18/18 동의). 느린 원인은 토론을 너무 자주·무겁게 연 것(9건 중 full 6건, 토론만 약 102분). 보고: https://claude.ai/artifact/7qTM85ez1JGyLapvHcoTMM
- **결정 3단(허브 D-65, PROTOCOL §35.8)**: 1단 오케스트레이터 단독(되돌릴 수 있는 운영 판단, 기계적 근거 + DECISIONS 한 줄, 이의 시 승격) · 2단 quick(설계·머지·설치, R1 + 블라인드 심판) · 3단 full(삭제·결제·보안·프로덕션·스키마) · 심판 확신도 70 미만만 Simon 질문. 루트 CLAUDE/AGENTS/GEMINI §21 동기화.
- **ai-debate 0.2.5**(PR #107, main 8afa150, 홈 설치 = D-66 첫 1단 단독 기록): SKILL.md에 3단 표, `status`가 확신도 70 미만이면 `ASK SIMON`, 기록에 경고. 테스트 112/112.
- **D-64 이행(1단)**: Grok Bot 첫 발행 비용 0 정산 + 자동 충전 확인용 Settings 화면 캡처 2차 과제 진행 중(결과 오면 check-result·정산, 통과 시 D-60 PASS AMEND).

### 다음 작업 큐
| # | 작업 | 크기 | 단 |
|---|---|---|---|
| A | Grok Bot 2차 과제 결과 회수·check-result·정산 → D-60 PASS AMEND | 작음 | 1단 |
| B | Grok catch-up D-56~D-64(9건): CLI를 Heavy 계정으로 다시 로그인(Simon `! grok login`)하거나 10-08 16:51 KST 이후 | 작음 | - |
| C | investigate 스킬(gstack 판), careful PS 미판정 형태, 플러그인 `safety_runtime.py` deny→ask | 중간 | 2단 |
| D | 레지스트리 재갱신 2026-10-10 21:42 KST 전 | 중간 | 1단(절차 반복) |
| E | Orca 레인 현행 세대 이전 · claude.ai/Cowork 지시사항 400KB 반영 · `docs/INSTALL.md` 기간 분할 | 중간 | 2단 |

---

## 2026-10-04 01:17 / 토론 4건 이행: 안전 훅 Windows·PowerShell · 위젯 D-54 재토론 · Grok Bot 첫 과제

갱신 시각: 2026-10-04 01:17 KST · 갱신자: Claude Code(Opus 5.5). Simon 요청: "6분 뒤 grok 작업 마저, D-54는 너가 다시, 토론할 것이 있으면 멈추지 말고 진행, cursor 초과 과금은 꺼져 있고 양방향으로 승인 중, 승인 기록은 봐도 됨."

### 어디까지 왔나
- **결정(모두 PROVISIONAL 3/4, Grok CLI 결석)**: D-60(Grok Bot 레인 조건부 단계 개통, 자문 불허), D-61(D-54 재토론: 조건부 KEEP_AND_LAND), D-62(안전 스킬 2단계: A1 → 실측 D → A2·최소 B), D-63(위젯 REINSTALL_THEN_FIX). D-58에 Simon 게이트 증언 AMEND.
- **안전 훅(D-62)**: PR #103 freeze·guard·unfreeze 0.2.0(Windows 경로 정규화, cwd 대체 판정 제거), #104 careful 0.2.2(Windows 루트·홈 HIGH 52형, PowerShell 매처 deny 전용). 후보 `20261004-vibe-21310b` 설치(정션 8 + 실폴더 4). **새 대화형 세션 종단 6/6 PASS**(Bash·PowerShell force-push deny, freeze 경계 밖 Write deny).
- **실측 결론**: PowerShell 매처 발화, deny는 bypass에서도 차단, **ask도 bypass에서 확인창**, Edit 경로는 `C:\...`, 새 세션은 PowerShell 도구에 `CLAUDE_CODE_USE_POWERSHELL_TOOL=1` 필요.
- **위젯(D-61·D-63)**: 데이터 백업(`~/.claude/flat-link-archive/aiuw-backup-261003`, 7,683파일·210.6MB, ACL 좁힘)·사본 복원 리허설 일치. d767272 경고는 일반·모션 감소에서 구분 불가(FAIL) → PR #102로 2c21eec만 main, PR #105로 경고를 모양 단서(삼각형·밑줄)로 고쳐 세 모드 PASS, `094da97` 고정 소스로 최종 재설치(계정·인증 파일 해시 불변).
- **Grok Bot(D-60)**: PR #101로 Relay만 `active`. 첫 과제(Cursor 초과 과금·자동 충전 화면 확인, 읽기 전용) `vb-c594b4d8`를 /vibe 정식 경로(Store USD 0 init·register·인증서·`execute_bot.py dispatch`)로 01:07:51 발행. 할당량 근거 = 위젯 Bot 행 자동 관측(96% 남음). 결과 대기(Relay 마지막 점검 00:38).
- **Grok 계정**: Simon이 말한 리셋은 SuperGrok **Heavy** 계정(위젯 첫 Grok 칸, 10-03 23:12 KST 리셋, WK 89% 남음). Grok CLI는 10-01부터 다른 계정(10-08 16:51 리셋)이라 xai 좌석은 계속 결석.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | Grok catch-up D-56~D-63(8건). CLI를 Heavy 계정으로 다시 로그인하면 바로 가능(Simon이 `! grok login`), 아니면 10-08 16:51 KST 이후 | 작음 | 감시 스크립트가 READY 시 자동 실행 |
| B | Grok Bot `vb-c594b4d8` 결과 회수 → `execute_bot.py check-result` → 스크린샷 직접 확인. PASS 전에는 다른 Bot 과제 금지(D-60) | 작음 | |
| C | investigate 스킬(아직 gstack) 처리, careful PS 미판정 형태(변수·splatting·EncodedCommand), 플러그인 `safety_runtime.py` deny→ask 강등 수정 | 중간 | §35 |
| D | 레지스트리 재갱신 2026-10-10 21:42 KST 전(알림 10-10 09:00) | 중간 | |
| E | Orca 레인 현행 세대 이전(§35) · claude.ai/Cowork 지시사항 400KB 반영 · `docs/INSTALL.md` 400KB 근접 → 기간 분할 | 중간 | |

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup --orchestrator anthropic
```

---

## 2026-10-03 22:53 / 남은 일 전부 처리: vibe 2.13.1 · ai-debate 0.2.4 · careful 0.2.0 · Grok Bot 증거 레인

갱신 시각: 2026-10-03 22:53 KST · 갱신자: Claude Code(Opus 5.5). Simon 요청: "남은 일 모두 진행해줘. 토론에 그록 봇도 포함시키자. 그록은 2시간 뒤 리셋될꺼야. 그록은 한번 테스트 하지 않았나? 꼭 필요한가?"

### 어디까지 왔나
- **main `baafc70`**: PR #96(vibe 2.13.0·qa 2.1.0 — 야간 QA 브랜치를 main에 합침), #98(vibe 2.13.1, 레지스트리 37건 재확인·변경 0, 만료 **2026-10-10 21:42 KST**), #97(ai-debate 0.2.4, Codex 좌석 실시간 `account/rateLimits/read`), #99(careful 0.2.0, gstack 1.91.9 위 재구성·내부 실패 deny). 머지 커밋 넷 모두 CI 성공.
- **홈 설치(D-59 조건부 ALL)**: 후보 `20261003-vibe-21310-candidate` 영수증 4/4, 정션 8개 + Codex config 한 줄 전환, 설치본 selftest 180/0. ai-debate 0.2.4 사본 교체(110/110). careful 0.2.0 교체 후 **새 대화형 Claude Code 세션에서 실측**: force-push가 `[careful][HIGH] … blocked` deny, 원격 ref 불변, echo 통과. agy는 qa 정션을 못 봐서 심링크 추가 → 4개 CLI 182/182.
- **실측(2026-10-03)**: 스킬 frontmatter 훅에서 `${CLAUDE_SKILL_DIR}`는 비어 있고 그 경로 훅은 실행되지 않음(시작 실패 훅은 fail-open). 훅 deny는 bypassPermissions에서도 막음. ask는 미측정.
- **결정**: D-56(안전 스킬 REBASE), D-57(0.2.3), D-58(Grok Bot = 좌석 아님, 비투표·비차단 증거 레인), D-59(머지·설치) — 모두 PROVISIONAL 3/4(Grok 결석). D-53·D-55 FINAL via catch-up. **D-54는 Codex OBJECT로 차단**(Orca 대화형 Codex가 `--host-session`으로 직접 제출 — Codex 호스트 E2E 실증).

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | Grok catch-up D-56·D-57·D-58·D-59. 실시간 billing은 주간 리셋 **2026-10-08 16:51 KST**(Simon은 10-03 23시대 리셋이라 함). 감시 스크립트가 READY 되면 자동 실행 — 이 세션이 끝나면 `debate.py catchup --orchestrator <호스트>` | 작음 | |
| B | D-54 타이브레이크: 호스트(Codex)가 결정. 그 전엔 AI Usage Widget 갱신 금지 | 작음 | Codex 세션에서 |
| C | D-56 다음 단계: guard·freeze·unfreeze 훅도 `${CLAUDE_SKILL_DIR}` → `$HOME` 고정 + freeze 공용 작성기 보존. careful HIGH에 `/c/`·`C:/`·`$HOME/*` 추가 여부. PowerShell 도구 감시 공백. 플러그인 `safety_runtime.py`가 deny를 ask로 바꾸는 문제 | 중간 | §35 토론 |
| D | Grok Bot 증거 레인 실사용: Cursor 계정 초과 과금 꺼짐 화면 증거 + Simon `approval_ref` 확보. 소수의견("xAI 관점 자문")은 Simon 결정 | 작음 | |
| E | 레지스트리 재갱신 2026-10-10 21:42 KST 전(알림 10-10 09:00) | 중간 | |
| F | Orca 레인 현행 세대 이전(§35) · claude.ai/Cowork 지시사항 400KB 반영 · `docs/INSTALL.md` 400KB 근접 시 기간 분할 | 중간 | |

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup --orchestrator anthropic
```

---

## 2026-10-03 21:10 / 4벤더 토론 실전 테스트 · ai-debate 0.2.3

갱신 시각: 2026-10-03 21:10 KST · 갱신자: Claude Code(Opus 5.5). Simon 요청: "코덱스, 그록, 제미나이 사용량 차있어. 한번 테스트 해볼래?"

### 어디까지 왔나
- **Codex catch-up 완료**: D-53·D-55의 Codex 좌석을 실호출(gpt-6.1-sol xhigh, 84초·100초) → 둘 다 ACCEPT. 두 결정 모두 **FINAL via catch-up**, 허브 AMEND 기록. D-54(Codex가 연 토론)의 Codex 좌석은 살아 있는 대화형 Codex 세션만 채울 수 있어 남겨 둠.
- **새 full 토론 D-56**(`dbt-261003-204651`, 안전 스킬 5개 gstack 원본 vs SimonK 판): R1·R2·블라인드 심판(Codex)·비준 3/3 ACCEPT → **REBASE**(확신도 84), PROVISIONAL 3/4.
- **테스트에서 결함 발견 → ai-debate 0.2.3**: `seats`가 Grok을 READY(78%)로 냈다. 근거는 이틀 전 로그 줄이었고, 실제 계정은 100%라 R1이 402로 거절됐다(과금 0, on-demand·선불 0). [PR #93](https://github.com/Simon-YHKim/SimonK-stack/pull/93)으로 고침.
  - Grok 좌석이 `grok agent --no-leader stdio` → `_x.ai/billing`으로 실시간 조회를 먼저 한다(모델 턴 없음, 약 0.4초).
  - 오래된 로그는 여유 근거로 쓰지 않는다.
  - D-57 토론에서 Codex·Claude 좌석이 따로 찾은 "기간 종료 + 오래된 로그 = READY" 빈틈도 같은 PR에서 막았다.
  - 머지 `5e4cae8`, 홈 설치 완료(`docs/INSTALL.md` 첫 절).
- 허브 `DECISIONS.md`: D-53·D-55 AMEND, D-56, D-57(+조건 이행 AMEND). 로컬 커밋 `0db9c2da`.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | **2026-10-08 중**(만료 10-09 00:39 KST 전) /vibe 레지스트리 재확인·갱신. 홈 /vibe는 지금 2.13.0(야간 QA 브랜치 후보)이라 갱신은 2.13.0 기준 소스에서 할 것 | 중간 | 놓치면 /vibe 라우팅 정지 |
| B | Grok catch-up: D-56·D-57(그리고 같은 계정이 리셋되는 **2026-10-08 16:51 KST** 이후). `debate.py catchup --orchestrator <호스트>` | 작음 | Grok CLI 계정은 지금 주간 100% |
| C | D-56 이행: careful부터 REBASE. `${CLAUDE_SKILL_DIR}`가 스킬 훅에서 전개되는지 로컬 실측이 먼저다(gstack 주석 #2469는 안 된다고 함 → SimonK 판 훅이 아예 안 돌 수 있음). freeze는 gstack 공용 작성기 보존 | 중간 | |
| D | Codex 좌석도 실시간 조회(`codex app-server` `account/rateLimits/read`) — D-57 소수의견 | 작음 | |
| E | `feat/qa-evidence-261003`(/vibe 2.13.0) PR·머지 여부 — 홈에는 이미 설치됨, main에는 없음 | 작음 | |
| F | Orca 레인 현행 세대 이전(§35 토론) · claude.ai/Cowork 지시사항 400KB 반영 | 중간 | 이전 블록 C·E |

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup --orchestrator anthropic
```

---

## 2026-10-03 03:43 / QA 2.1.0 + vibe 2.13.0 설치

Simon 요청: AI 코딩 QA 강화안을 `/vibe`까지 연동해 최종 개선하고 PC 종료.

- 소스: `feat/qa-evidence-261003`, QA `32efde8`, vibe `f607bff`, 설치 경로 회귀 보완 `cf139c3` push 완료. main 병합·PR 생성·운영 배포 없음.
- QA는 독립 계약/대상 핀, 필수 positive/negative/boundary/recovery 검사, 실제 증거 해시, 고위험 사람 검토를 대조한다. 누락·미실행·실패·오래된 증거를 차단한다.
- vibe `Store.complete`는 변경/coding/qa 노드가 있으면 `bind-qa`와 실제 게이트 통과가 필수다. 완료 직전 재검사하며 기존 LLM 리뷰·비용 정산 조건도 유지한다. node `verify`는 리뷰용 출력 준비 상태다.
- **실제 설치**: Claude vibe·Codex vibe·공용 Claude QA 세 경로만 새 후보로 전환. `.agents`는 기존 연결로 갱신. 다른 Core 링크는 이전 후보이므로 설치 루트가 혼합돼 있다. [설치 기록·영수증·백업](INSTALL.md) 첫 절을 기준으로 한다.
- 검증: 설치된 Codex 전체410 / Claude 상태관리67 / 공용QA33 PASS, 소스 selftest180 / Skill-Gen24 / 141 skill gate PASS. 네 패키지 영수증도 PASS. 원격 feature push는 GitHub `skills-ci` 트리거가 아니다. 기능 커밋 `cf139c3`의 Cloudflare Pages 체크는 success이며, 실제 앱 E2E·모델 비용·전체 호스트 행동은 증명하지 않는다.
- 결정: 앞선 사용자 정족수 예외를 유지. Claude/Codex 쿼터와 Grok 실제 잔액 거절 때문에 Google advisory만 참여했다. 최종 재검토에서 즉시 차단 결함 없음. 4벤더 합의나 새 D번호를 주장하지 않는다.
- 보고서: `E:/Coding Infra/reports/simonk-vibe-qa-completion-20261003.html`. 종료 전 작업/검증 기록을 저장한다. 예약된 종료의 실제 실행 여부는 후보 루트의 `shutdown-status.json`을 확인한다.
- 남은 경계: 계약의 완전성·테스트 실행자·사람 신원은 해시로 인증되지 않는다. 신뢰하는 coordinator/CI가 기준과 immutable build를 관리해야 한다. 레지스트리 만료 갱신 등 이전 후속 큐는 유지한다.

---

## 2026-10-02 / 4개 CLI 동일 사용: /vibe 2.12.43 · ai-debate 0.2.2

갱신 시각: 2026-10-02 02:25 KST · 갱신자: Claude Code(Opus 5.5). Simon 요청: "codex, claude, grok, agy 모두 이 스킬을 동일하게 사용하게, ai-debate·오케스트레이션·모델/effort 라우팅 모두 최신화. 나보고 시키지 말고 직접."

### 어디까지 왔나
- main `9e88140`: [PR #90](https://github.com/Simon-YHKim/SimonK-stack/pull/90) ai-debate 0.2.2(호스트 중립: `--orchestrator` 필수, 호스트 자기 좌석 세션 내, 다른 벤더 라이브 세션의 `--host-session` 증명·결합, Grok·agy 겐세이 감지), [PR #91](https://github.com/Simon-YHKim/SimonK-stack/pull/91) /vibe 2.12.43(레지스트리 만료 10-06 → **10-09 00:39 KST**, grok-4.5 legacy, legacy 동점 보정).
- **설치 완료**: /vibe 2.12.43(정션 7개), ai-debate 0.2.2(리플레이 게이트 4벤더 18건 통과 후). 상세·영수증·되돌리기는 `docs/INSTALL.md` 첫 절.
- **4개 CLI 동일**: Claude Code·Codex·Grok·agy가 같은 스킬 파일을 읽는다. agy는 `~/.gemini/config/skills.json` + Core 5개 심링크로 182/182(이번에 신설).
- SimonK 자체 스킬 31개를 main과 동기화. 허브 `tools/models.json`·`hub-health.ps1`·`hub-daemon.ps1` 기본값·`MODELS.md`를 현재 모델로 재핀(로컬 커밋 `351c0828`). ModelWatch 예약 작업은 설치 경로를 실행.
- 결정: D-55(4벤더 토론, PROVISIONAL 3/4, Codex 결석). D-54(Codex가 연 토론)의 Claude 좌석을 이 세션이 `--host-session`으로 실제 catch-up(대화형 증명 `entrypoint cli`, `bound_by fingerprint`) — 교차 호스트 경로 실증.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | **2026-10-08 중**(만료 10-09 00:39 KST 전) /vibe 레지스트리 사실 재확인·갱신 → PR → 후보 → 정션 전환. 알림 = 예약 작업 `\SimonK-Vibe-RegistryRefresh-Reminder` | 중간 | 놓치면 /vibe 라우팅 전부 정지 |
| B | 2026-10-07 09:03 KST 이후 Codex catch-up: `debate.py catchup --orchestrator <호스트>` → D-53·D-55 Codex 좌석, 그리고 Codex 호스트 라이브 E2E 1회. 알림 = `\SimonK-AiDebate-CodexCatchup-Reminder` | 작음 | Codex 쿼터 95% 미만 먼저 확인 |
| C | Orca 레인(routing.LANES 등)을 현행 세대로 이전 — Orca로 claude-opus-5-5·gpt-6.1-sol·grok-4.7 보내면 지금은 거부 | 중간 | 별도 §35 토론 |
| D | gstack 원본으로 덮인 34개 중 안전 계열 5개(careful·freeze·guard·unfreeze·investigate)의 SimonK 강화판 복원 여부 결정 | 작음 | |
| E | claude.ai 개인 프로필·Cowork 지시사항에 `instructions/out/` 사본 반영(400KB) — 브라우저 제어 도구가 연결된 세션에서 | 작음 | |

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup --orchestrator anthropic
```

---

## 2026-10-02 / Grok catch-up 완료 · 파일 상한 400KB · ai-debate 0.2.1

갱신 시각: 2026-10-02 00:05 KST · 갱신자: Claude Code(Opus 5.5).

### 어디까지 왔나
- Simon이 Grok을 다른 계정으로 다시 로그인했다. 무모델 ACP billing 조회(`runtime_collect.py --surface grok`): SuperGrok, 주간 78%(2026-10-08 16:51 KST 리셋), on-demand 한도 0·사용 0·선불 0.
- D-53 Grok catch-up 실호출 성공: grok-4.7 xhigh, 166초, **ACCEPT**(독립 입장 조건부 선택지 1, 확신도 76). 허브 `DECISIONS.md`에 AMEND 줄 추가. D-53은 PROVISIONAL 유지, **남은 의무는 Codex catch-up 하나**(2026-10-07 09:03 KST 이후).
- [PR #87](https://github.com/Simon-YHKim/SimonK-stack/pull/87) ai-debate 0.2.1: `status`가 catch-up을 마친 좌석을 "catch-up done"으로 표시(78/78).
- [PR #88](https://github.com/Simon-YHKim/SimonK-stack/pull/88) Simon 지시로 단일 파일 상한 100KB → **400KB**(지침 단일본 5곳, `split.py` 재생성·`--apply`, simon-handoff 1.0.1 굴리기 예산 320KB·상한 400KB). 100KB 넘는 파일은 offset/limit·tail·grep으로 읽는다.
- 설치본 갱신: `~/.claude/skills/ai-debate` 0.2.1, `~/.claude/skills/simon-handoff` 1.0.1(main `10a6cfb`와 바이트 동일, 이전 사본은 `~/.claude/flat-link-archive/skills-261002/`).

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | 2026-10-07 09:03 KST 이후 Codex catch-up: `debate.py catchup` → `call --round catchup --vendor openai` → `record --id dbt-261001-201826 --amend` | 작음 | 남은 유일한 D-53 의무 |
| B | claude.ai 개인 프로필 지침·Cowork 상시 지시사항에 `instructions/out/` 사본 붙여 넣기(400KB 반영) | 작음 | 사람 단계 |
| C | ai-debate `seats`의 Grok 근거를 로그 마지막 줄 대신 ACP billing 조회로(계정 전환 직후 옛 수치 방지) | 작음 | |
| D | 2.12.42 첫 실제 `/vibe` 실행 결과를 기준점으로 기록 · `\SimonK-Vibe-ModelWatch` 예약 작업 갱신 | 작음 | 이전 블록 B·D |

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup
```

---

## 2026-10-01 / `/vibe` 2.12.42·`ai-debate` 0.2.0 설치 완료와 4벤더 토론

갱신 시각: 2026-10-01 20:40 KST · 갱신자: Claude Code(Opus 5.5). Simon이 Codex의 장시간 작업을 넘기며 "스킬 업데이트 완료"와 "ai-debate를 항상 4개 벤더(Claude·Codex·Grok·Gemini)로, 오래 걸리면 중간에 겐세이"를 지시했다.

### 어디까지 왔나
- `origin/main` `bfee665`: [PR #84](https://github.com/Simon-YHKim/SimonK-stack/pull/84)(ai-debate 0.2.0) → `9c11992`, [PR #85](https://github.com/Simon-YHKim/SimonK-stack/pull/85)(/vibe 2.12.42) → `bfee665`. 두 PR 모두 정확 HEAD 검사 4/4, main 머지 커밋의 skills-ci·release·validate-plugin 성공, 새 태그 없음(source-only hold 유지).
- **사용자 홈 설치 완료**: `/vibe` 2.12.24 → 2.12.41 → 2.12.42(정션 7개 + Codex config 한 줄), `ai-debate` 0.1.0 → 0.2.0(물리 폴더 교체). 후보·영수증·검증·되돌리기는 `docs/INSTALL.md` 첫 절.
- **ai-debate 0.2.0**: `scripts/debate.py`(4벤더 좌석 러너, 무모델 쿼터 증거로 착석 판정, 결석 기록, 블라인드 심판·비준·catch-up, append-only 허브 기록)와 `scripts/interject_scan.py`(T1~T6 겐세이 감지, 읽기 전용). 적대적 검토 P0 4건·P1 다수 수정, 테스트 77/77.
- **/vibe 2.12.42**: Simon이 고른 Gstack 실행별 상태 폴더(telemetry off·update_check false, 개인 설정 불변). 호스트 격리는 지시 수준, Orca는 best-effort라고 문서에 명시.
- **첫 실제 4벤더 토론 D-53**(`dbt-261001-201826`, full): Claude ✓ · Codex ✗(주간 100%, 구매 크레딧 과금 위험) · Grok ✗(402) · Gemini ✓(실호출). 블라인드 심판(Gemini) 조건부 GO 90, 비준 ACCEPT 2/2, **PROVISIONAL 2/4**. 허브 `DECISIONS.md`에 append.
- 루트 `CLAUDE.md`·`AGENTS.md`·`GEMINI.md` §21과 허브 `PROTOCOL.md` §35.2·§35.7을 4벤더·겐세이 규칙으로 갱신(허브는 로컬 커밋).

### 안전 경계
- 추가 과금 $0: Codex·Grok 호출 0회. Gemini는 agy 무턴 `/usage`로 100% 남음 확인 후 4회 호출, Claude 좌석은 세션 내 서브에이전트.
- 관찰: 다른 Codex 세션들이 주간 한도 소진 뒤 구매 크레딧을 실제로 차감 중이었다(18:07→18:38 KST 55,940→55,741). 설정은 건드리지 않았다.
- 이미 열린 세션은 이전 스킬 목록을 캐시한다. 로컬 기본 체크아웃(오래된 main)을 프로젝트로 열지 말 것 — 구 SessionStart 훅이 스킬을 실폴더로 덮을 수 있다.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | Grok(2026-10-03 23:12 KST 이후)·Codex(2026-10-07 09:03 KST 이후) 복귀 시 `debate.py catchup` → `call --round catchup` → `record --id dbt-261001-201826 --amend` | 작음 | 일정에 박기 |
| B | 2.12.42 설치 뒤 첫 실제 `/vibe` 실행 결과를 기준점으로 기록, 실패 시 41로 되돌려 원인 분리 | 작음 | D-53 소수의견 |
| C | `debate.py` 106KB 모듈 분할(100KB 지침) · 허브 `DECISIONS.md` 170KB 기간 분할 | 중간 | 지침 위반 해소 |
| D | 예약 작업 `\SimonK-Vibe-ModelWatch`가 pr67 후보의 구 `model_watch.py`를 실행 — 새 후보로 갱신 | 작음 | |

### 핵심 파일과 검증
```text
skills-src/ai-debate/SKILL.md                     4벤더·결석·겐세이 계약 (0.2.0)
skills-src/ai-debate/scripts/debate.py            좌석 러너
skills-src/ai-debate/scripts/interject_scan.py    겐세이 감지
skills-src/ai-debate/references/seats.md          벤더별 호출·쿼터 증거
skills-src/vibe/scripts/run_state.py              gstack-env
docs/INSTALL.md                                   2.12.42 후보 영수증·설치·되돌리기
```
```powershell
python -B -m unittest discover -s skills-src/ai-debate/scripts -p "test_*.py"
python -B skills-src/ai-debate/scripts/debate.py seats --orchestrator anthropic
python -B skills-src/ai-debate/scripts/debate.py catchup
python -B .github/skill-ci/run_ci.py
```

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B "$env:USERPROFILE\.claude\skills\ai-debate\scripts\debate.py" catchup
```

---

## 2026-10-01 / `/vibe` 2.12.41 소스 머지와 실행별 Gstack 정책

갱신 시각: 2026-10-01 18:11:33 KST. Simon은 PR 머지 뒤 작업을 멈추고 `/simon-handoff`를 요청했다. 이 블록은 후속 구현이 아니라 다음 세션을 위한 상태 기록이다.

### 어디까지 왔나
- `origin/main`: `ccad7423a48b7d63e6826d074bd147fb9a45f5d4` — [PR #82 `/vibe` 설명 축약 대응](https://github.com/Simon-YHKim/SimonK-stack/pull/82) 소스 전용 일반 머지. 변경 5파일(스킬 설명·CI 회귀 테스트·README/INSTALL/CHANGELOG). 정확한 PR HEAD `fb79284870654eea5a8f759c6c332fa4dad3fe25`의 4/4 검사가 통과했고, main의 Cloudflare Pages·skills-quality·Windows path audit·validate·tag-release 5/5도 성공했다.
- `/vibe` 소스 2.12.41은 Codex가 설명을 48자로 축약해도 `/vibe`·SimonKStack·라우팅 목적을 앞에 남긴다. 품질 게이트 141/141, 오케스트레이션 회귀 131/131, 최종 격리 후보 네 SHA-256 영수증 및 오프라인 runtime probe 4/4가 통과했다. 후보는 `E:/Coding Infra/Releases/SimonK-stack/20261001-vibe-21241-quality-candidate/`; 정확한 digest는 `docs/INSTALL.md` 첫 절에 있다.
- Claude·Codex·`.agents` 사용자 flat `/vibe` 세 경로의 SHA-256은 모두 `3b1cc7b001ecc432a9fb300ef0083d7162de536ef3eb9cf122167264a4f08e08`로 불변이고 버전은 2.12.24다. 앞선 격리 Codex 프로필의 무모델 입력에서는 namespaced `simonk-core:vibe`·`simonk-core:vibe-bot`가 각 1회 노출됐지만 새 최종 후보의 자연어 자동 선택·실호출 품질은 미검증이다.
- 현재 전용 소스 브랜치 `fix/vibe-description-routing-261001`와 기존 기본 체크아웃은 정리·삭제하지 않았다. 허브의 D-52 결정은 기존 dirty/diverged 저장소에 로컬 기록했고 원격 push하지 않았다.

### 안전 경계와 사용자 결정
- D-52는 소스 전용 main 머지와 운영 Cloudflare Pages 자동 배포만 허용했다. `distribution/main-source-only.hold`, SessionStart/Release 차단, marketplace `313c04b` pin 및 D-39/D-50 사용자 홈 설치 HOLD를 유지한다. 이번 작업에서 모델·이미지·Grok Bot 호출, 결제 설정·자동충전 변경, 추가 과금은 없었다.
- Simon은 구매 크레딧 잔액/사용 허용 설정을 더 묻거나 조회하지 말라고 했다. 사용 가능하다고 답했더라도 구매 크레딧을 사용해도 된다는 승인이 아니다. 추가 과금 $0, 구독 포함 usage만 사용하며 후속 실호출은 하지 않는다.
- Simon은 Gstack 개인 설정을 바꾸지 않고 **각 `/vibe` 실행별 별도 상태 폴더에서 telemetry와 업데이트 확인을 OFF**로 하기를 선택했다. 이 실행별 격리는 **아직 구현하지 않았다**. 개인 Gstack 설정·시작/종료 telemetry 절차는 실행하지 않았다.
- Simon은 약 5GB 로컬 이미지 모델 설치가 불필요하다고 했다. D: 다운로드·ComfyUI 모델 설치는 하지 않는다. 검증된 구독 포함 이미지 도구가 없으면 이미지 실생성 경로는 차단한다.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | Gstack의 `GSTACK_HOME`·업데이트 검사 경로를 읽기 전용으로 확인하고, 개인 설정을 보존하는 `/vibe` 실행별 telemetry/update OFF 격리 구현·오프라인 테스트 | 중간 | Simon이 선택한 다음 구현. 새 브랜치·별도 검증 후 결정 |
| B | 실제 사용자 홈에 2.12.41을 설치할지 D-39/D-50의 자산 보존·명령 수락·롤백 게이트로 재판정 | 큼 | 소스 머지를 설치 완료로 오인 금지 |
| C | 자연어 자동 선택·모델/effort·Grok Bot·이미지 경로의 실제 사용자 품질 검증 | 큼 | 구독 포함과 구매 크레딧 폴백 차단이 검증되지 않으면 실호출 금지 |

### 핵심 파일과 검증
```text
skills-src/vibe/SKILL.md                         2.12.41 메인 스킬 설명·안전 경계
skills-src/vibe/scripts/test_orchestrate.py       CI가 실행하는 48자 발견성 회귀
docs/INSTALL.md                                   최종 후보 SHA-256과 설치 HOLD
distribution/main-source-only.hold               자동 설치·릴리스 차단
E:/Coding Infra/AI Infra/Communication/DECISIONS.md  D-52(로컬 기록)
```
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
python -B .github/skill-ci/run_ci.py
python -B skills-src/vibe/scripts/test_orchestrate.py
```

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
# A부터 진행하되, Simon의 중단 요청 이후 자동 실호출·설치·결제 설정 변경은 하지 않는다.
```

---

## 2026-10-01 / Claude·Codex CLI 계약 수정과 PR #78 인계

갱신 시각: 2026-10-01 15:41:53 KST. Simon이 컨텍스트 부담을 이유로 `/simon-handoff`를 요청했다. 문서 작성 중 별도 작업 흐름에서 코드 PR #78이 머지되어 아래 상태를 다시 반영했다.

### 어디까지 왔나
- `origin/main`: `669da9fe33c585cd685526637309b83d06b71612` (PR #78 머지). 이번 흐름에서 #76·#77·#78이 main에 머지됐다.
- [PR #78 — 직접 CLI의 허위 `ready` 차단](https://github.com/Simon-YHKim/SimonK-stack/pull/78)은 **머지됨**. 최종 HEAD `b8a26a76fa88ad5cccdde670f077f91c16ca4539`, merge SHA `669da9fe33c585cd685526637309b83d06b71612`, 6파일(플래너·테스트·계약 문서·Claude CLI 가짜 전송 테스트의 원격 CI 추가). PR 검사 4/4 성공. 다음 세션에서 최신 main 상태를 재조회한다.
- 로컬 전체 `/vibe` unittest 361/361, selftest 180/180, skill quality gate 141/141, `git diff --check` 통과. Git Bash의 TDD guard는 통과했으나 WSL 실행은 Windows worktree `.git` 경로를 해석하지 못해 실패했다. 모델·Bot 실호출은 없었다.
- 이 인수인계는 별도 `handoff/20261001-1539` 브랜치에서 문서만 작성한다. 기존 `fix/vibe-cli-node-contract-261001` 작업 트리는 깨끗했다. 공유 기본 체크아웃의 로컬 `main`은 원격과 크게 분기되고 다른 미커밋 파일 4개가 있어 이동·정리하지 않았다.

### 판단·안전 경계
- 독립 `ai-debate` 심판의 #78 판정은 **조건부 소스 전용 GO**였다. 별도 흐름에서 D-47과 소수의견을 허브에 로컬 기록하고 PR 본문에 연결한 뒤 머지했다. D-47 기록상 main의 quality·Windows path audit·validate·Cloudflare Pages·tag-release 5/5 성공, 태그/릴리스 차단 유지, 사용자 flat 설치 불변이다. 완전 CLI 5노드 양성 통합 계획·Store/전송 경로는 여전히 미검증이다.
- 허브 `E:/Coding Infra/AI Infra/Communication/`는 dirty/diverged 상태다. D44–D47은 로컬 기록이며 원격 반영으로 간주하지 않는다. 허브 전체를 무차별 stage/push하지 않는다.
- `distribution/main-source-only.hold`, SessionStart/Release 차단 및 marketplace `313c04b` pin은 현재 유지됐다. **소스 머지는 설치·릴리스·실호출 허가가 아니다.** 사용자 flat `/vibe` 설치는 마지막 확인 시 2.12.24이고, 최신 소스 변경을 설치하지 않았다.
- 사용자 정책: 추가 과금 **$0**, 구독 포함 usage만 사용, 자동충전·초과 과금·결제 설정 변경 금지. Grok CLI/Bot과 모든 모델의 실호출은 정확한 계정·구독 버킷·차단 상태를 검증하기 전에는 하지 않는다. Bot은 GUI-only, CLI/API/MCP로 가능한 작업은 `/vibe`가 직접 맡는다.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | 완전 Claude/Codex 직접 CLI 5노드 debate의 양성 통합 계획·Store/전송 경로를 오프라인 테스트로 검증한다 | 중간 | D-47 소수의견의 첫 후속 |
| B | AGY·Grok CLI에 구독 전용 `claim → send once → lookup → verify` 어댑터를 오프라인 구현·검증한다 | 큼 | 별도 브랜치 |
| C | Claude/Codex 사용자 설치 후보의 자산 보존·호스트 명령·구독 청구를 별도 검증한 뒤 설치 게이트를 다시 판단한다 | 큼 | 소스 머지와 분리 |
| D | 허브 D44–D47 기록의 소유권과 dirty/diverged 이력을 안전하게 조정한다 | 중간 | 허브 전체 push 금지 |

### 핵심 파일과 검증
```text
skills-src/vibe/scripts/orchestrate.py               직접 CLI 후보의 구조 사전검사
skills-src/vibe/scripts/execute_cli.py                Claude CLI 전송 전 검사
skills-src/vibe/scripts/execute_codex_cli.py          Codex CLI 전송 전 검사
skills-src/vibe/scripts/test_orchestrate.py           플래너 회귀 테스트
.github/workflows/skills-ci.yml                       Claude CLI 가짜 전송 CI 추가
skills-src/vibe/references/orchestration.md            운영 계약
distribution/main-source-only.hold                    설치·릴리스 경계
E:/Coding Infra/AI Infra/Communication/DECISIONS.md  D-code (별도 저장소)
```
```powershell
python -B -m unittest discover -s skills-src/vibe/scripts -p test_*.py -q
python -B skills-src/vibe/scripts/selftest.py
python -B .github/skill-ci/run_ci.py
gh pr checks 78 --watch=false
```

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
gh pr view 78 --json number,state,headRefOid,baseRefOid,statusCheckRollup,body
```

---

## 2026-10-01 / `/vibe` 구독 전용 실행 경로와 핸드오프

### 어디까지 왔나
- 작업 시작 기준 `origin/main`: `357a42136b691951a3869169c86d5d5726b75f88` (PR #75 Orca 동시성 수정 머지). 최종 main SHA는 `git rev-parse origin/main`으로 다시 확인한다.
- 이번 세션 PR: [#76 — unsupported provider route 차단](https://github.com/Simon-YHKim/SimonK-stack/pull/76). 코드 커밋 `1733560d853ceeaf0ca2872ff152b661e7613a30`; 문서 추가 전 4/4 원격 검사가 통과했다. 이 문서 커밋 후 CI와 머지 상태를 다시 확인한다.
- `/vibe` 소스 2.12.38에서 AGY·Grok의 `cli`/`orca` 실행 어댑터가 없으면 합성된 런타임·과금 증거로도 `ready`가 되지 않는다. Antigravity는 구매 크레딧 폴백 차단과 정확한 계정·전송 경로별 쿼터 증거도 요구한다.
- 검증: `/vibe` 오프라인 unittest 351/351, `selftest.py` 180/180, skill validator 오류·경고 0, eval 26건 dry-run 입력 확인, `git diff --check` 통과. 실제 구독 청구·모델 품질·실제 Bot 전달의 증명은 아니다.
- 기존 Claude·Codex·`.agents` 사용자 flat `/vibe`는 마지막 관측에서 2.12.24였다. 이 변경은 소스 전용이며 사용자 설치를 수행하지 않았다.

### 활성 인프라·안전 경계
- `distribution/main-source-only.hold`, SessionStart의 source-only 보호, marketplace `313c04b` pin 및 GitHub Release hold를 유지한다. `main` Pages 자동 배포만 Simon이 이번 작업에 허용했다.
- 추가 API 과금 $0, 구독 포함 usage만 사용한다. 자동충전·초과 과금·결제 설정을 변경하지 않는다. 사용자 보고상 xAI 사용량이 소진되어 Grok CLI·Grok Bot 실호출을 하지 않았다.
- Grok Bot은 `/vibe` 내부 GUI-only Relay 어댑터이고 직접 `/vibe-bot` 호출과 호환된다. CLI/API/MCP로 가능한 작업을 Bot으로 보내지 않는다. 실제 활성 roster·Relay·비용/결과 증거 없이는 발송·완료 판정을 하지 않는다.
- 허브 `E:/Coding Infra/AI Infra/Communication/DECISIONS.md`의 D-44는 로컬 기록이다. 허브 저장소는 별도의 dirty/diverged 상태이므로 원격 반영으로 간주하지 않는다.

### 다음 작업 큐
| # | 작업 | 크기 | 권장 |
|---|---|---|---|
| A | PR #76의 최종 main/CI·source-only hold·Pages·이 문서의 도달을 확인하고 다음 개발 브랜치를 정한다 | 작음 | 먼저 |
| B | Claude/Codex CLI의 planner `ready`와 실행 어댑터의 no-skill/node 제한을 일치시킨다. 현재 합성 `step(skills=["explain"])`는 planner를 통과하지만 실제 CLI adapter는 거부한다 | 중간 | 허위 준비 상태의 남은 사례 |
| C | AGY와 Grok CLI에 각각 구독 전용 `claim → send once → lookup → verify` 보호 어댑터를 기존 Store에 연결; 계정·모델·effort·쿼터·credit fallback을 전송 직전 재검증 | 큼 | 한도 복구와 무관하게 오프라인 구현 가능 |
| D | 사용량 복구 후 각 xAI 표면을 새로 관측하되, 정확 계정/버킷·구독 포함·초과 과금 차단이 증명될 때만 실호출; Bot과 CLI의 쿼터를 서로 대체하지 않음 | 중간 | 비용 증거가 없으면 계속 차단 |
| E | Claude/Codex 사용자 설치 후보의 자산 보존·Gstack 런타임·호스트 명령 선택·구독 청구를 별도 검증하고 설치 게이트 재판정 | 큼 | 소스 머지를 설치 준비로 오인 금지 |

### 결정 요약
- D-44 독립 토론 판정: 먼저 허위 `ready` 차단, 이후 AGY/Grok 보호 어댑터를 오프라인 구현. 새 중앙 registry 신설은 기존 planner/Store와 중복되어 보류. 소수 의견은 한도 복구 직후 사용성을 위해 어댑터를 선구현하자는 것과 장기적으로 명시적 준비 상태가 유리하다는 것이다.
- D-45 별도 심판은 #76의 코드·이 문서를 같은 최종 HEAD에서 소스 전용 머지하되, 새 CI/hold·기존 CLI planner/adapter 불일치의 인수 기록을 조건으로 했다. 소수 의견은 CLI의 노드별 실행 제한을 먼저 고치자는 것이다. 사용자 설치·실호출·결제 변경은 이 문서로 승인되지 않는다.

### 핵심 파일 위치
```text
skills-src/vibe/SKILL.md                         메인 스킬 계약·비용 경계
skills-src/vibe/scripts/orchestrate.py            실행 경로·과금·쿼터 planner
skills-src/vibe/scripts/test_orchestrate.py       허위 ready 회귀 테스트
skills-src/vibe/references/orchestration.md       런타임·어댑터 운영 계약
skills-src/vibe/scripts/execute_bot.py            GUI 전용 Bot Relay 어댑터
docs/INSTALL.md                                   후보·사용자 설치 게이트
```

### 다음 세션 시작하는 법
```powershell
git fetch origin main
git show origin/main:docs/HANDOFF.md
gh pr view 76 --json state,headRefOid,baseRefOid,statusCheckRollup
```

`docs/HANDOFF.md`가 아직 `origin/main`에 없으면 PR [#76](https://github.com/Simon-YHKim/SimonK-stack/pull/76)의 본문·변경 파일 또는 아래 브랜치에서 읽는다.

```powershell
git fetch origin fix/vibe-provider-readiness-261001
git show origin/fix/vibe-provider-readiness-261001:docs/HANDOFF.md
```

---
