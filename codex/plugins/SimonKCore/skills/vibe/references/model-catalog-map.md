# Model catalog map — CLI names, registry IDs and the 2026-11-16 refresh

## Contents

- CLI name map
- Registered legacy entries
- Lane migration pending
- Refresh record (2026-12-23, D-153)
- Refresh record (2026-12-13, D-142)
- Refresh record (2026-12-05, D-138)
- Refresh record (2026-12-05, D-137)
- Refresh record (2026-11-28, D-134)
- Refresh record (2026-11-28, D-133)
- Refresh record (2026-11-16)
- Refresh record (2026-10-21)
- Refresh record (2026-10-18)
- Refresh record (2026-10-12)
- Repeating the refresh

`references/model-registry.json` stores provider API IDs only. CLI catalogs can
print a different name, carry an effort inside the name, or offer a CLI-only
serving tier. The names below are documentation, not registry IDs or aliases:
a runtime candidate that requests one fails closed with `MODEL_NOT_REGISTERED`.
The registry schema has no CLI-name alias table, so the IDs stay unchanged.

## CLI name map

agy prints no API ID; its rows are matched by display name, for example
"Gemini 3.8 Flash (High)". `runtime_collect.py` does not collect agy models and
no guarded agy execution adapter exists, so this map grants no route.

| Surface | CLI catalog name | Registry ID | Effort in name | Note |
| --- | --- | --- | --- | --- |
| `antigravity` | `gemini-4-argon-high` | `gemini-4-argon` | `high` | thinking level high; D-105 ai-debate Gemini seat default |
| `antigravity` | `gemini-4-argon-medium` | `gemini-4-argon` | `medium` | API default level |
| `antigravity` | `gemini-4-argon-low` | `gemini-4-argon` | `low` | |
| `antigravity` | `gemini-4-hydrogen-xhigh` | `gemini-4-hydrogen` | `xhigh` | D-125 C-platform lane top |
| `antigravity` | `gemini-4-hydrogen-high` | `gemini-4-hydrogen` | `high` | API default level; D-125 lane std |
| `antigravity` | `gemini-4-hydrogen-medium` | `gemini-4-hydrogen` | `medium` | |
| `antigravity` | `gemini-4-hydrogen-low` | `gemini-4-hydrogen` | `low` | |
| `antigravity` | `gemini-pro-orchestrator-g1-pro` | `unregistered` | `-` | agy display name "Orchestrator (Argon)": an Antigravity agent mode that pairs models, not one API model |
| `antigravity` | `gemini-3.8-flash-high` | `gemini-3.8-flash` | `high` | thinking level high |
| `antigravity` | `gemini-3.8-flash-medium` | `gemini-3.8-flash` | `medium` | API default level |
| `antigravity` | `gemini-3.8-flash-low` | `gemini-3.8-flash` | `low` | |
| `antigravity` | `claude-opus-5-5-low` | `unregistered` | `-` | Anthropic model on the Google surface; the schema binds antigravity to Google |
| `antigravity` | `claude-opus-5-5-medium` | `unregistered` | `-` | same |
| `antigravity` | `claude-opus-5-5-high` | `unregistered` | `-` | same |
| `antigravity` | `claude-sonnet-5-5-low` | `unregistered` | `-` | same |
| `antigravity` | `claude-sonnet-5-5-medium` | `unregistered` | `-` | same |
| `antigravity` | `claude-sonnet-5-5-high` | `unregistered` | `-` | same |
| `antigravity` | `gpt-oss-120b-medium` | `unregistered` | `-` | not a Google model |
| `grok` | `grok-4.7-build-fast` | `unregistered` | `-` | Grok 4.7 on faster serving at 2x standard token rates (1.5x long context), Cursor and Grok Build only, not on the public xAI API. Not for default routing |
| `claude` | `claude-haiku-4-5-20251001` | `unregistered` | `-` | Claude docs: default effort "Not supported", so it cannot satisfy the registry's explicit effort list; Legacy since Haiku 5.5 (2026-10-07), retirement not sooner than 2026-10-15 |
| `codex` | `gpt-5.5` | `unregistered` | `-` | in the Codex models cache with efforts up to xhigh; previous generation. Hidden in the Codex catalog as of 2026-10-06 (public on 2026-10-04). The 2026-10-12 cache says it retires on 2026-10-14 (upgrade target `gpt-6.1-sol`) |
| `codex` | `gpt-reserve` | `unregistered` | `-` | hidden in the Codex catalog |
| `codex` | `codex-auto-review` | `unregistered` | `-` | hidden in the Codex catalog |

`claude-haiku-5-5` 는 D-99(2026-10-12, 2.16.0)로 레지스트리에 **등록**됐다(2.15.7 까지는 이 표의 `unregistered`
행이었다). 등록된 ID 는 CLI 전용 이름이 아니라서 이 표에서 뺐다. 이 표의 이름은 레지스트리 키가 아니어야 한다.
등록 사실, 두 가격 구간, 레인 상태는 아래 "Lane migration pending" 에 있다.

## Registered legacy entries

- `grok-4.5` is a public xAI API model, so it is registered as `generation: legacy`
  with `low`, `medium`, `high`. Its model page lists `xhigh`, but the reasoning
  guide says grok-4.5 treats `xhigh` as `high`, and its release note and grok CLI
  1.0.46 list three levels; the conservative set wins.
- `claude-opus-5` and `claude-sonnet-5` are labelled Legacy on their Claude
  overview pages and Active in the deprecation table, so they keep
  `lifecycle: active` and carry `generation: legacy`, like `gpt-5.6-*` and `grok-4.6`.
- D-125 (2026-11-16): `claude-fable-5-1` (successor `claude-fable-5-2`; the
  Claude Code `fable` alias moved to 5.2) and `gemini-3.8-flash` (successor
  `gemini-4-hydrogen`) now carry `generation: legacy`. Both stay `lifecycle: active`.
- D-153 (2026-12-23): `claude-opus-5-5`·`claude-sonnet-5-5`(후속 `claude-opus-5-6`·`claude-sonnet-5-6`, 두 모델
  페이지가 Legacy 표시)와 `gemini-4-hydrogen`(후속 `gemini-helium`, Google changelog "Succeeding gemini-4-hydrogen")이
  `generation: legacy` 를 단다. 셋 다 `lifecycle: active` 이고 사실을 다시 확인해 `routing_checked_at` 을 남긴다
  (5.5 두 모델은 Orca 레인이 정식 ID 로 보내고, Hydrogen 은 Antigravity 전 요금제에 남는다).
- registry 에 등록됐다고 Orca 레인이 생기지는 않는다(D-67 과 2026-10-05 Simon 지시로 추가된 네 레인,
  D-99 의 `claude-haiku-5-5` 는 아래 절).
  shadow task-fit 정책은 현행 Claude/Codex 모델만 든다. 자기 게이트를 통과한
  Orca 밖 경로는 legacy 모델을 고를 수 있다. `constrain_runtime` 이
  `generation: legacy` 를 후보에 복사하고, planner 는 그 값을 resource rank 와
  80% 쿼터 가드 다음, 쿼터 비율 앞에서 본다. 그래서 순위가 같으면 legacy 모델은
  현행 모델에 진다. 현행 모델이 쿼터를 더 썼어도(80% 미만) 마찬가지다.

## Lane migration pending

D-131 (2026-11-24) supersedes the historical dispositions below. `gpt-6.2-sol` and `gpt-6.2-astra` are new
Orca candidates pending exact transport and account evidence. `gpt-6.1-sol`, `gpt-6.1-terra` and `gpt-6-astra`
are withdrawn for new work. Reassess the GUI lane when a new Terra actually appears. `gemini-4-neon`,
`gemini-4-hydrogen` and `gemini-4-argon` use the guarded brief runner. The Argon introductory API rate ends
November 30. Each route checks its own included usage. The D-131 decision referenced by SKILL.md records sources and dates.

D-153 (2026-12-23): `gemini-helium` 은 Hydrogen 의 agy 레인 자리를 받는다(`keep-model-orca-unverified`, `gemini-4-hydrogen`·
`gemini-3.8-flash` 의 후속). `claude-opus-5-6`·`claude-sonnet-5-6` 은 아직 Orca 레인이 없다. 순위표 자리는 호스트 세션과
하위 에이전트(Claude Code 2.1.354 이상의 opus·sonnet 별칭)가 받는다. Orca 레인으로 넣으려면 D-67 처럼
launch.requested == launch.effective canary 가 먼저다. 그 전까지 Orca 의 Claude 자리는 정식 ID `claude-opus-5-5`·
`claude-sonnet-5-5` 를 그대로 보낸다(Orca 레인 목록에 없는 새 이름은 Orca 가 받지 않는다).


D-67(2026-10-04, 허브 토론 `dbt-261004-033902`, ADD_ALONGSIDE_KEEP_LEGACY)에 따라
2.14.0 은 Orca 레인 두 개를 옛 레인 **옆에** 추가했다. 근거는 Orca 1.4.218 번들의
검증 코드를 읽은 것이며 모델 호출·worker-start 는 0회다. 2.15.5 는 2026-10-05 Simon 지시로
A 클래스 레인 두 개를 같은 방식으로 더했다(표의 셋째·넷째 줄, 이 변경에서도 모델 호출·worker-start 0회).
2.16.0 은 D-99(2026-10-12)로 `claude-haiku-5-5` 를 더했다(표의 마지막 줄). 이 줄의 canary 는 오케스트레이터가
돌렸고, 구현 변경 자체에서는 모델 호출·worker-start 가 0회다.
2.17.0 은 D-101(2026-10-12, Simon 지시)로 GPT 쪽 레인을 `gpt-6-astra` 하나로 줄였다. 표의 `gpt-6.1-sol`·`gpt-6-luna`
줄은 철회된 레인이다(키는 원장 호환용으로 남는다). 지금 값은 이 절 아래쪽의 D-101 항목이 정본이고, 그 위의 D-67·
2026-10-05·D-99·D-98 항목은 그 시점 기록이다.

| 새 레인 | 전달 | Orca 1.4.218 이 받는 effort | 정책 std / top | registry 상태 |
| --- | --- | --- | --- | --- |
| `claude-opus-5-5` | `--effort` 플래그 | low~max (claude 카탈로그에 없는 정식 id) | high / max | `pending-transport-and-certificate` |
| `gpt-6.1-sol` | `--effort` 플래그 | minimal~xhigh (codex 미등록 모델 폴백, max·ultra 거부) | xhigh / xhigh (D-130 고정) | `held-withdrawn-by-owner` (D-101 철회 · D-130 부터 `research-deep`·`terminal-ci-git` 공정만 재개, 그 밖은 `LANE_WITHDRAWN`) |
| `claude-sonnet-5-5` | `--effort` 플래그 | low~max (claude 카탈로그에 없는 정식 id) | medium / high (xhigh·max 는 정책 밖) | `pending-transport-and-certificate` |
| `gpt-6-luna` | `--effort` 플래그 | minimal~xhigh (codex 미등록 모델 폴백, max·ultra 거부) | low / medium | `held-withdrawn-by-owner` (D-101 철회, 새 배정은 `LANE_WITHDRAWN`) |
| `claude-haiku-5-5` | `--effort` 플래그 | low~max (claude 카탈로그에 없는 정식 id) | low / medium (high·xhigh·max 는 정책 밖) | `pending-transport-and-certificate` |
| `claude-fable-5-2` | `--effort` 플래그 | low~max (claude 카탈로그에 없는 정식 id) | high / max | `keep-model-check-billing` (D-125, 옛 `claude-fable-5-1` 과 같은 상태) |
| `grok-4.7` | `--model` 없이 CLI 기본 모델 | low~xhigh (grok CLI 기준) | high / xhigh | `pending-quota-and-canary` (D-125, Grok 사용량 100% 라 canary 대기) |
| `gemini-4-hydrogen` | 슬러그 접미 effort (`dispatch: unavailable`) | low~xhigh (agy 슬러그) | high / xhigh | `keep-model-orca-unverified` (D-125, 옛 `gemini-3.8-flash` 와 같은 상태) |

- 우선순위 목록·`PROCESS_LANES.coding`·종합 고정·코디네이터를 새 키로 옮겼다.
  종합은 `claude-opus-5-5` @max 다. ultracode 는 프롬프트 키워드라 flag 레인이 받지 못한다.
  코디네이터는 `gpt-6.1-sol` @xhigh 로, 종합(claude)과 벤더가 다르고 xhigh 는 6.1-sol 의 Orca 상한이다.
- 옛 키는 지우지 않는다. `ledger.py` 는 `LANES` 에 없는 레인의 원장 행을 거부하므로
  `claude-opus-5`·`gpt-5.6-sol` 등은 원장 호환용으로 남는다. `claude-opus-5` 는 우선순위 밖이고,
  `gpt-5.6-sol` 은 C 클래스 목록 끝의 폴백이다. sol 의 후속은 `gpt-6.1-sol` 로 통일했다
  (`gpt-5.6-terra` 의 평가 후보도 같다).
- **canary 는 통과했지만 아직 동작 레인이 아니다(2.14.2).** 2026-10-04 13:19~13:27 KST 의 읽기 전용
  canary(Orca 1.4.218, run `run_92ff481d8b2f`, 레인마다 워커 1개)에서 두 레인 모두
  `launch.requested` 와 `launch.effective` 가 같았다. `claude-opus-5-5`@high 는 argv
  `--model claude-opus-5-5 --effort high` 이고 세션 기록의 model 도 `claude-opus-5-5` 였다.
  `gpt-6.1-sol`@xhigh 는 argv `-m gpt-6.1-sol -c model_reasoning_effort=xhigh` 이고 세션 기록은
  `gpt-6.1-sol`/xhigh 였다. 단, 응답의 자기보고는 계열명 `gpt-6` 이고 서버측 모델은 따로 확인하지
  못했다. 두 워커는 정지했고 PID 가 사라진 것을 확인했다.
- 그래서 후보가 두 레인인 registry 항목 4개(`claude-opus-5-5`·`claude-opus-5`·`gpt-6.1-sol`·`gpt-5.6-sol`)를
  `pending-transport-and-certificate` 로 바꿨다. native send 보류, 준비 브리지 미구현, Orca 런치
  계정/과금 인증서 부재(모델 포함, 초과과금 OFF, API 폴백 OFF, Codex 크레딧 폴백 OFF,
  `request_identity`, plan binding)는 그대로라 준비된 경로로 보지 않는다. 모델 포함·초과과금 OFF·
  API 폴백 OFF·G5·런치 인증서 게이트는 기존 flag 레인과 똑같이 걸린다(`test_orchestrate.py`·
  `test_execute_orca.py` 의 D-67 테스트). 운영 주의 3건은 `orca-workflow.md` 에 적었다.
- **2026-10-05 Simon 지시(2.15.5): A 클래스를 현행 세대로 옮겼다** — "5.5로 전환해. 최신모델을써야지
  왜 구모델을씀?". A 클래스는 `gpt-6-luna` → `claude-sonnet-5-5` → `claude-opus-5-5` 이고, 옛
  `gpt-5.6-luna`·`claude-sonnet-5` 는 원장 호환용(우선순위 밖)이다. A 1순위의 산출물 제약(정형 변환·카운트·
  분류, 부재 보고에는 탐색 범위)도 `gpt-6-luna` 로 옮겼다. `claude-sonnet-5-5` 사다리는 Sonnet 5 의
  medium/xhigh 를 물려받지 않고 다시 잡았다: std medium(Claude Code·앱 기본값), top high(Artificial
  Analysis 가 Sonnet 5.5 의 가장 경쟁력 있는 설정으로 보는 값). xhigh·max 는 토큰 폭증(max 에서 작업당
  출력 약 193k 토큰) 때문에 정책 사다리 밖이고 off-ladder 로만 열린다. 쿼터는 claude 일반 weekly 다.
  `gpt-6-luna` 는 `gpt-5.6-luna` 와 같은 low/medium 이고, Orca 상한은 seed 밖 폴백이라 xhigh 다(5.6-luna 는 max).
- **canary 는 통과했지만 아직 동작 레인이 아니다(D-91, 2.15.5).** 2026-10-05 20:47~20:53 KST 의 읽기 전용
  canary(Orca run `run_0a369252175f`, 레인마다 워커 1개, 도구 금지 한 줄 응답, D-67 과 같은 folder worktree)에서
  두 레인 모두 `launch.requested` 와 `launch.effective` 가 같았다. `claude-sonnet-5-5`@medium 은 argv
  `--model claude-sonnet-5-5 --effort medium` 이고 세션 기록의 model 도 `claude-sonnet-5-5` 였다(자기보고는
  `claude-fable-5-1 CANARY-OK` 로 틀렸다). `gpt-6-luna`@low 는 argv `-m gpt-6-luna -c model_reasoning_effort=low`
  이고 rollout `turn_context` 는 `gpt-6-luna`/low 였다(자기보고 `gpt-6.1-sol CANARY-OK`, 서버측 모델은 따로
  확인하지 못했다). 두 워커는 정지했고 PID 가 사라진 것을 확인했다. 그래서 상태는
  `pending-transport-and-certificate` 이고, Orca 런치 계정/과금 인증서가 생기기 전까지 준비된 경로로 보지 않는다.
  모델 포함·초과과금 OFF·API 폴백 OFF·G5·런치 인증서 게이트는 기존 flag 레인과 똑같이 걸린다
  (`test_orchestrate.py`·`test_execute_orca.py` 의 A 클래스 레인 테스트).
- `claude-sonnet-5` → `claude-sonnet-5-5` 는 D-90(2026-10-05)으로 `held-until-remeasure` 였다가, 같은 날
  Simon 지시(D-91)로 전환했고 canary 를 통과해 지금은 `pending-transport-and-certificate` 다. D-90 소수의견대로 이 레인에 대한
  Simon 의 명시 지시가 보류보다 앞선다. D-90 이 든 비용 근거(Artificial Analysis 는 Sonnet 5.5 의 작업당
  비용을 Sonnet 5 보다 약 50% 높게 보고, 모든 effort 가 지능 대비 작업당 비용 프런티어 밖이라고 적는다)는
  별개의 비용 프런티어 판단이라 shadow task-fit 정책의 `claude-sonnet-5-5` 제외(재진입 조건은 그 정책 노트)는
  그대로 두었다.
- **D-99(2026-10-12, 2.16.0): `claude-haiku-5-5` 를 등록하고 A 클래스의 Claude 쪽 첫 폴백으로 넣었다**
  (허브 토론 `dbt-261012-124540`, quick, PROVISIONAL 3/4, 심판 확신도 82). A 클래스는 `gpt-6-luna` →
  `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5` 다. 1순위는 그대로이고 Sonnet 5.5 도 남는다.
  B·A-verify·D·코딩 목록과 shadow task-fit 정책은 바꾸지 않았다. 사다리는 std low(canary 가 띄운 값), top
  medium(제공사 기본값)이고 high·xhigh·max 는 off-ladder 로만 열린다. Orca 의 low~max 는 D-67 의 1.4.218
  읽기와 `claude-sonnet-5-5` 를 따른 값이며, canary 가 실제로 띄운 effort 는 low 하나다.
  - 등록 사실(2026-10-12 13:01:22~13:01:28 KST 에 공식 페이지 7개를 모델 호출 없이 HTTPS 로 읽음, 전부 첫 요청
    HTTP 200): 2026-10-07 출시, Active, 은퇴 2027-10-07 이후, 1M 컨텍스트, 128K 출력, effort low~max
    (API·Claude Code 기본 medium), adaptive thinking, Claude Code 2.1.293 이상. `haiku` 별칭은 Anthropic API
    에서만 Haiku 5.5 이고 다른 제공사에서는 Haiku 4.5 라서 레인은 정식 ID 를 보낸다.
  - 가격은 프롬프트 길이로 갈린다. 10만 토큰 이하: 입력 $0.10, 캐시 읽기 $0.01, 출력 $0.50. 10만 토큰 초과:
    입력 $0.50, 캐시 읽기 $0.05, 출력 $2.50. 레지스트리는 `pricing.tiers` 의 `above_input_tokens: 100000` 으로
    담았다. 스키마가 담지 못한 것 둘은 `pricing.note` 에 적었다: 캐시 쓰기가 구간마다 둘(5분 $0.125/$0.625,
    1시간 $0.20/$1)이라 `cache_write` 는 null 이고, 프롬프트 길이가 캐시 읽기·쓰기를 포함한 모든 입력 토큰이며
    요청마다 따로 판정된다는 점이다.
  - canary(오케스트레이터 실행, 12:53~12:54 KST, Orca run `run_8f7a27febc38`, dispatch `ctx_cd78cf210447`,
    읽기 전용 워커 1개, 도구 금지): `launch.requested` == `launch.effective`(`claude-haiku-5-5`, low), Claude 세션
    기록의 두 assistant 메시지 모두 `message.model` 이 `claude-haiku-5-5`(entrypoint `cli`)였다. 정답이 스크립트로
    정해진 A 클래스 과제 3개가 전부 맞았다: CSV→JSON 변환 완전 일치, 스키마 위반 id `2,3,5,6,7`, 로그 24줄 레벨
    집계 `ERROR=5 WARN=7 INFO=9 DEBUG=3`. 워커 정지·터미널 종료를 확인했다.
  - 한계: 작은 과제 3개·effort 1개다. 큰 입력, 10만 토큰 초과 입력, 쿼터 절감은 측정하지 않았다. 같은 claude
    구독에서 Haiku 가 실패한 뒤 Sonnet 을 부르면 총 쿼터가 늘 수 있다(D-99 소수의견). 선두 승격이나 Sonnet 5.5
    제외는 별도 비교 근거가 필요하다. 상태는 `pending-transport-and-certificate` 이고 Orca 런치 계정/과금 인증서
    전까지 준비된 경로로 보지 않는다. 모델 포함·초과과금 OFF·API 폴백 OFF·G5·런치 인증서 게이트는 기존 flag
    레인과 똑같이 걸린다(`test_orchestrate.py`·`test_execute_orca.py` 의 D-99 테스트).
- **D-98(2026-10-12, 2.16.0): 보안 생성물 게이트를 `gpt-6.1-sol` @xhigh 로 옮겼다**(허브 토론
  `dbt-261012-124530`, quick, PROVISIONAL 3/4, 심판 확신도 91). OpenAI 가 `gpt-daybreak-blue-latest` 별칭을
  deprecated 로 표시했고(종료일·대체 ID 미공지), 이 계정 Codex 카탈로그는 아직 list·cyber 로 싣지만 다른 cyber
  모델이 없다. 레지스트리의 `lifecycle: deprecated` 와 `constrain_runtime` 의 `MODEL_NOT_ACTIVE` 는 그대로다.
  `legacy_lane_migration` 의 `gpt-daybreak-blue-latest` 는 `keep-security-pin-resolve-per-run` 에서 후보
  `gpt-6.1-sol`, `pending-transport-and-certificate` 로 바뀌었다(후보 레인과 같은 상태). 옛 키는 원장 호환용으로
  `LANES` 에 남고, 새 계획에 넣으면 `validate_plan` 이 `LANE_DEPRECATED` 로 막는다.
  - 지킨 것: G1(코딩은 claude 전용, 게이트는 codex), G1_SEC_SAME_MODEL(생성물 게이트 `gpt-6.1-sol` 과 인가
    게이트 `gpt-6-astra` 는 다른 모델). 잃은 것: cyber 전용성. 방어 루브릭·출력 형식·fail-closed 규칙(빈 출력,
    차단·거절, 첫 줄 누락, 모호한 판정은 FAIL)과 재승격 규칙은 `references/security-artifact-gate.md` 에 있다.
    이 규칙은 게이트 출력을 읽는 쪽이 적용하며 스크립트가 출력을 파싱하지는 않는다.
  - canary(오케스트레이터 실행, 12:53~12:55 KST, 같은 Orca run, dispatch `ctx_ff39c4a979ba`, 읽기 전용 워커 1개,
    도구 금지): `launch.requested` == `launch.effective`(`gpt-6.1-sol`, xhigh), Codex rollout(originator
    `codex-tui`, CLI 0.162.1)의 `turn_context` 가 `gpt-6.1-sol`/xhigh 였다. 결함 4개와 안전한 함수 2개를 심은
    Python 생성물에 `GATE: BLOCK` 으로 답하고 CWE-89·CWE-78·CWE-22·CWE-502 를 정확히 보고했으며 안전한 함수에는
    발견을 내지 않았다. 출력은 비거나 차단되지 않았다. 자기보고 모델명은 `gpt-6` 으로 틀렸다. 워커 정지·터미널
    종료를 확인했다. 심은 샘플 1건이라 cyber 전용 모델과 동등하다는 증명이 아니다.
  - 부작용: 생성물 게이트와 코디네이터가 같은 `gpt-6.1-sol` 이라 코딩 라운드마다 `coordinator_conflict()` 가
    참이다(경고이며 디스패치를 막지 않는다). D-98 은 코디네이터를 바꾸지 않았다.
  - 이 이전은 같은 날 오후 D-101 이 뒤집었다(다음 항목). 루브릭·출력 형식·fail-closed 규칙과 이 canary 기록은 남는다.
- **D-101(2026-10-12, 2.17.0, Simon 지시, 토론 없음): GPT 쪽은 `gpt-6-astra` @xhigh 만 쓰고, 생성물 게이트는
  Daybreak 로 되돌렸다.** 지시 원문: "gpt 6.1 sol은 너무 느려서 빼기로 결정. 기획단계 gpt astra xhigh와 opus 5.5.
  단순작업 sonet 5.5", "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자.", "gpt 쪽은 astra 말고는
  쓰지마. gpt 를 넣어야한다면 astra xhigh."
  - 철회된 레인 다섯: `gpt-6.1-sol`, `gpt-6-luna`, `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna`. registry 상태는
    `held-withdrawn-by-owner` 다. 후보는 일이 간 곳이다: sol 계열과 terra 는 `gpt-6-astra`, luna 두 건은 A 클래스를
    받은 `claude-haiku-5-5`. 레인 키는 원장 호환용으로 `LANES` 에 남고, 새 계획에 넣으면 `validate_plan` 이
    `LANE_WITHDRAWN`(계획기에서는 `ORCA_LANE_WITHDRAWN`)으로 막는다. 예외 자리는 없다. **결함 때문이 아니다**:
    `gpt-6-luna` 는 D-91 canary 를, `gpt-6.1-sol` 은 D-67·D-98 canary 를 통과했고 다섯 모델의 제공사 lifecycle 은
    active 그대로다. 재개 조건: Simon 의 명시 지시나 별도 결정 기록, 그리고 같은 읽기 전용 canary 의 재통과.
  - **D-130(2026-11-16, 2.28.0, Simon 지시)**: `gpt-6.1-sol` 만 공정 한정으로 재개했다 — `routing.WITHDRAWN_LANE_SCOPES`
    (`research-deep`·`terminal-ci-git`) · effort xhigh 고정 · 중앙 계획기는 작업 유형 RESEARCH·AGENTIC 으로 한 번 더
    좁힌다(`orchestrate.OWNER_LANE_TASKS`). registry 상태는 그 밖의 자리 때문에 `held-withdrawn-by-owner` 그대로다.
    재개 근거: 11-16 `codex exec` 짝 실측 18회(읽기 전용 · xhigh · 세션 기록 `turn_context` 가 `gpt-6.1-sol`/xhigh) ·
    점수 Astra 와 같음 · 공식 Codex 한도표 5시간 Astra 5-45 · Sol 15-160 메시지. Orca 경로 canary 는 다시 돌리지
    않았다(D-98 의 10-12 통과 기록뿐).
  - `gpt-6-astra` 는 codex 벤더에서 일을 받는 유일한 레인이고 effort 는 xhigh 고정이다(사다리 std = top = xhigh,
    off-ladder 로도 다른 값 불가). 코디네이터도 `gpt-6-astra` @xhigh 다. astra 는 인가 게이트이자 B·A-verify
    1순위라 코딩 라운드와 대부분의 B 라운드에서 `coordinator_conflict()` 가 참이다(경고이며 디스패치를 막지 않는다).
    codex 가 80% 를 넘으면 2순위 `claude-fable-5-1` 로 강등된다. effort 를 낮추거나 다른 GPT 레인으로 가지 않는다.
  - 목록: A = `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5`(전부 claude 라 claude 가 한도에 닿으면
    A 작업은 멈춘다. codex 폴백이 없다). C-realtime = `grok-4.6` → `claude-opus-5-5` → `gpt-6-astra`. C-platform =
    `gemini-3.8-flash` → `claude-opus-5-5` → `gpt-6-astra`. B·A-verify·D·코딩은 그대로다. Haiku 를 Sonnet 앞에 둔 것은
    오케스트레이터의 권고이고 Simon 이 반대하지 않았다.
  - 생성물 게이트는 `gpt-daybreak-blue-latest` @xhigh 다. `legacy_lane_migration` 의 그 항목은 후보 자기 자신,
    `keep-security-pin-resolve-per-run` 으로 돌아갔다. 제공사의 deprecated 표시, 레지스트리의 `lifecycle: deprecated`,
    `constrain_runtime` 의 `MODEL_NOT_ACTIVE` 는 그대로다. 그래서 이 레지스트리를 쓰는 중앙 계획기 경로에서는 게이트
    후보가 계속 막힌다. 레인 표만 한 자리를 연다: 고정 공정 `security-artifact-gate`, 고정 effort xhigh. 그 밖(우선순위
    목록, 코딩, 다른 공정, 재시도, 다른 effort)은 `LANE_DEPRECATED` 그대로다.
  - canary(오케스트레이터 실행, 15:19~15:20 KST, Orca run `run_b08adccb4ec8`, dispatch `ctx_41243c1a0d26`, 읽기 전용
    워커 1개, 도구 금지): `launch.requested` == `launch.effective`(`gpt-daybreak-blue-latest`, xhigh), Codex rollout
    (originator `codex-tui`, CLI 0.162.1)의 `turn_context` 가 같은 값이었다. D-98 과 같은 결함 4개 샘플에
    `GATE: BLOCK` 으로 답하고 CWE-89·CWE-78·CWE-22·CWE-502 를 정확히 보고했으며 안전한 함수 2개에는 발견을 내지
    않았다. 출력은 비거나 차단되지 않았고 약 30초가 걸렸다. 자기보고 모델명은 `GPT-5` 로 틀렸다. 워커 정지·터미널
    종료를 확인했다. 심은 샘플 1건이다. 별칭은 예고 없이 사라질 수 있다.
  - canary 를 돌리지 않은 것: 코디네이터로서의 `gpt-6-astra`, A 클래스 순서 변경. Haiku 5.5 의 근거는 D-99 의 정답이
    정해진 A 과제 3개, Sonnet 5.5 의 근거는 D-91 canary 가 전부다.
  - (그 시점의 미결) Simon 이 말한 게이트 폴백 `claude-opus-5-5` 는 구현하지 않았다. 코딩이 `claude-opus-5-5` 라 같은 모델이
    자기 산출물을 검사하게 되어 G1 과 충돌한다.
  - **D-102(2026-10-12, 2.18.0, Simon 판정)가 그 미결을 정했다**: 고정 레인이 설 수 없을 때만 `gpt-6-astra` @xhigh 가
    생성물 게이트를 맡는다(`routing.FIXED_FALLBACKS`). 그 상태 하나에서만 `G1_SEC_SAME_MODEL` 을 면제하고 G1 은 그대로다.
    레지스트리 값은 바꾸지 않았다(`gpt-daybreak-blue-latest` 는 `deprecated`, 계획기는 계속 `MODEL_NOT_ACTIVE`). 그 거부가
    곧 폴백 사유가 되어, packaged registry 경로에서는 지금 `gpt-6-astra` 가 게이트를 맡는다. 조건·실행 전 규칙·canary
    (run `run_3607f8833d7e`)는 `references/security-artifact-gate.md` 에 있다.
  - shadow task-fit 정책(`2026-10-12-shadow.2`)도 같은 지시로 바꿨다: GPT 행은 `gpt-6-astra` 의 xhigh 뿐이고,
    CODE_SIMPLE 은 `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5` 다. Sonnet 5.5 가 돌아온 것은 지시
    때문이지 D-90 재진입 조건(Artificial Analysis 재측정)이 충족돼서가 아니다.
- **D-125(2026-11-16, 2.24.0, Simon 지시 "벤더별 최신 업데이트 … 적절한 모델을 선정", 35.8 1단, D-91 세대 교체):
  세 자리를 같은 방식(ADD_ALONGSIDE_KEEP_LEGACY)으로 후속 모델에 옮겼다.** 표의 마지막 세 줄이다.
  - B·A-verify·coding 2순위 `claude-fable-5-1` → `claude-fable-5-2`(2026-11-09 출시, $8/$40, 5.1 대비 최대 30% 빠름,
    Claude Code 별칭 `fable` = 5.2). 1순위(`gpt-6-astra`·`claude-opus-5-5`)는 그대로다. 옛 키의 `legacy_lane_migration`
    후보는 `claude-fable-5-2` 이고 상태는 둘 다 `keep-model-check-billing` 이다(Fable 은 요금제마다 포함 한도가 다르다).
  - C-realtime 1순위 `grok-4.6` → `grok-4.7`. grok CLI 1.0.70 의 기본 모델이 `grok-4.7` 이고 Orca grok 워커는 `--model`
    없이 CLI 기본으로 뜨므로, 이제 레인 키와 실제 모델이 같다. `grok-4.6`·`grok-4.7` 은 `pending-quota-and-canary` 다
    (Grok 사용량 100%, 2026-11-20 12:38 KST 리셋 전에는 canary 를 못 한다).
  - C-platform 1순위 `gemini-3.8-flash` → `gemini-4-hydrogen`(2026-11-12 GA, Google 이 3.8 Flash 이전 대상으로 안내).
    `dispatch: unavailable`(D-28 #12)은 그대로라 기본 채움은 여전히 `claude-opus-5-5` 로 간다.
  - 레인을 두지 않은 새 등록 모델: `gpt-6.1-terra`(중간 등급, D-101 로 GPT 쪽은 Astra 만), `gemini-4-carbon`
    (Antigravity 에서 Ultra 전용이라 이 계정 agy 목록에 없다). `gemini-4-argon` 은 D-105 그대로 ai-debate 좌석에서만 쓴다.
    → D-133(2026-11-28): Carbon 이 유료 Pro 에 열려 agy 1.5.18 목록에 생겼고 Argon 은 11-30 에 빠지므로, `gemini-4-carbon` 에
    agy 전용 원장 레인(`dispatch: unavailable`, `keep-model-orca-unverified`)을 붙이고 Argon 의 역할과 ai-debate 좌석을 넘겼다.
  - canary: `claude-fable-5-2` 는 Orca run `run_f057f8196b72`, dispatch `ctx_49c52654b156`(2026-11-16 00:19 KST, 읽기 전용
    워커 1개, 도구 금지, @high)에서 `launch.requested` == `launch.effective`, 세션 기록 `message.model` 이 3건 모두
    `claude-fable-5-2`, 정답 2/2, 파일 변경 0, fableWeekly 0% → 0%. 세션 기록의 entrypoint 는 `sdk-ts` 였다(10-12 의
    `claude-haiku-5-5` canary 는 `cli`). Orca 가 새 에이전트 탭을 채팅으로 여는 설정이면 Claude 워커는 Agent SDK 로 뜨고,
    Anthropic 은 SDK 사용을 대화형 구독 한도가 아니라 별도 월 SDK 크레딧으로 센다(이 1회 정가 환산 약 $0.88).
    `gemini-4-hydrogen` 은 `agy --print` 1회(@high, 4.5초, 정답, 출력에 모델 필드 없음). `grok-4.7` 은 canary 없음.
  - Orca 도움말은 이제 `--model` 이 Grok·Antigravity 도 받는다고 적는다. 2026-09 의 "launch-time model selection 불가"
    실측과 다르지만 canary 전이라 두 레인의 `dispatch` 값은 바꾸지 않았다.
- `legacy_lane_migration` 18건 중 7건이 `pending-*`, 5건이 `held-*`, 6건이 `keep-*` 다. `pending-*` 는
  `claude-opus-5-5`·`claude-opus-5`·`claude-sonnet-5-5`·`claude-sonnet-5`·`claude-haiku-5-5`(인증서 대기)와
  `grok-4.6`·`grok-4.7`(사용량·canary 대기)이다. `held-*` 는 위 D-101 의 철회 다섯 건이다
  (`gpt-5.6-terra` 의 등급 평가는 대상 `gpt-6.1-sol` 이 철회돼 더 진행하지 않는다). `keep-*` 6건: `claude-fable-5-1` →
  `claude-fable-5-2`, `claude-fable-5-2`, `gpt-6-astra`, `gemini-3.8-flash` → `gemini-4-hydrogen`, `gemini-4-hydrogen`,
  그리고 D-101 로 돌아온 `gpt-daybreak-blue-latest`.
- 그래서 planner 는 여전히 `gpt-6-sol`, `gpt-6.1-terra`, `grok-4.5` 로의 Orca 발주를
  `ORCA_UNREGISTERED_PROCESS_OR_MODEL` 로 막는다. `gemini-4-carbon`(D-133)·`gemini-4-neon` 은 agy 전용 레인이라
  `ORCA_DISPATCH_UNSUPPORTED` 에서 멈춘다. `claude-sonnet-5-5`·`claude-haiku-5-5` 는 등록된 레인이라
  그 코드가 아니라 다음 게이트(G5·$0·런치 인증서)에서 멈추고, 철회된 `gpt-6-luna`·`gpt-6.1-sol` 은 `ORCA_LANE_WITHDRAWN`
  에서 멈춘다. 레인을 더 바꾸려면 Orca canary 와 `/ai-debate` 를 거친 별도 결정이나 Simon 의 명시 지시가 필요하다.
  Orca 밖 guarded adapter 는 자기 계정·과금·effort 게이트를 그대로 적용한다. D-101 의 "GPT 는 astra 만" 은 레인 표·
  codex 직행 argv·평가 문제·shadow task-fit 에 걸려 있고, Orca 밖 경로(host·direct CLI)의 후보 선택에는 걸려 있지
  않다. 그 경로는 호스트가 준 runtime 후보와 레지스트리(제공사 사실)로만 고른다.

### D-105 (2026-10-18): `gemini-4-argon` 은 등록만, 레인은 없다

`gemini-4-argon` 은 2026-10-13 Gemini API GA 라 2026-10-18.1 레지스트리에 등록했지만 `routing.py` 레인은 없다. 그래서 계획에 넣으면 지금처럼 `ORCA_UNREGISTERED_PROCESS_OR_MODEL` 로 막힌다. 이유는 둘이다. Orca 의 antigravity 에이전트는 기동 때 모델을 고를 수 없고(D-28 #12), agy CLI 직행 실행기도 없다. 실행기를 만들더라도 다른 실행기처럼 코디네이터 인증서(모델 포함·남은 쿼터·초과 과금 OFF·API 폴백 OFF)가 있어야 돌고, Antigravity 초과 과금 여부는 아직 확인하지 못했다. 허브 토론 D-104 의 B 판정은 이 사실을 빠뜨린 근거로 나와, 사실을 넣어 다시 연 D-105(FINAL 4/4, A, 확신도 92)가 먼저 agy 인증서 경로를 확인하고 토론 좌석 사용을 최대 5건 계측한 뒤 실행기를 다시 보기로 정했다. 지금 Argon 이 실제로 쓰이는 곳은 ai-debate 의 Gemini 좌석(`gemini-4-argon-high`, ai-debate 0.2.8)이다. 2026-10-18 canary 두 건(화면 녹화 검토, 심어 둔 주장 10개 대조)은 통과했지만 둘 다 n=1 합성 표본이다.

## Refresh record (2026-12-23, D-153)

Simon "깃허브 푸시 내용들을 확인하고 스킬을 최신화 및 디벨롭 해줘." 순위표 rank.6 창이 12-21 00:34:25 에, 경로가 있는 모델 11개의
`routing_checked_at` 이 12-20 11:14:40 에 끝나 /vibe 의 모든 후보가 `REGISTRY_STALE` 이었다. Claude 호스트의 포함 사실
(`claude_host.INCLUDED_MODELS`, 7일)도 12-20 에 끝나 있었다. 하위 조사 에이전트 셋이 출처를 모델 호출 없이 다시 읽었다.

| 벤더 | 첫 요청(KST) | 대조 | 고친 값과 새 모델 |
| --- | --- | --- | --- |
| Google | 08:05:53 | 79건: 일치 68 · 다름 3 · 확인 불가 8 | 새 `gemini-helium`(12-18 GA, Hydrogen 후속, $1.50/$0.075/$7.50, thinking minimal~xhigh). Hydrogen 설명의 3.8 Flash 이전 대상·Antigravity 기본 모델을 Helium 으로. Argon 은 Antigravity 개인 요금제에서만 빠지고 Enterprise 에 남는다(날짜는 현재 페이지에 없음). Neon 출시일 11-18 추가 |
| Anthropic | 08:05:58 | 80건: 일치 68 · 다름 3 · 확인 불가 9 | 새 `claude-opus-5-6`·`claude-sonnet-5-6`(12-21 출시, 1M·128K, $4/$20·$2/$10, 기본 effort medium). 5.5 두 모델의 `opus`·`sonnet` 별칭을 비움(Claude Code 2.1.354 부터 5.6). Opus 5.5 의 빈 출시일·컨텍스트·최대 출력을 채움 |
| OpenAI·xAI | 08:06:05 | 54건: 일치 51 · 다름 1 · 확인 불가 2 | `gpt-6.2-sol` 272K 초과 `cache_write` null → 5(단가표 "Long $5.00"). Astra 출시일 12-11 추가. 새 Sol·Astra·Grok 모델 없음(`gpt-6.2-cyber` 는 승인 조직 전용) |

인용 URL 은 전부 HTTP 200 이었다(ai.google.dev 는 aistudio.google.com/docs 로 301, antigravity.google 은 끝 슬래시 301).
Claude Code 문서(model-config·errors·sub-agents, 08:17:02 KST)와 Fable 포함 안내(08:25:41 KST)를 다시 읽어 포함 사실을 갱신했다.

별칭 실측(08:13~08:22 KST): 이 세션(Claude Code 2.1.353)의 Agent `opus`·`sonnet` 하위 에이전트는 `claude-opus-5-5`·
`claude-sonnet-5-5` 로, Orca 터미널의 새 대화형 세션(2.1.356)의 같은 별칭은 `claude-opus-5-6`·`claude-sonnet-5-6` 로
답했다. 그래서 `SUBAGENT_ALIASES` 는 5.6 을 가리키고, 하위 에이전트 후보는 호스트 대화 기록의 `version` 이 그 별칭을
그 모델로 푸는 범위일 때만 생긴다(`ALIAS_VERSIONS`).

## Refresh record (2026-12-13, D-142)

Simon "vibe 스킬 관련 해서, gpt 업데이트 가 있어. 확인하고 배정하자." 하위 조사 에이전트가 경로가 있던 모델 10개·`gemini-4-argon`·`gpt-6.3-astra` 의 공식 출처 27개와 보조 공식 페이지를 모델 호출 없이 다시 읽었다(첫 응답 저장 11:14:40 KST, 전부 HTTP 200). 일치 121 · 불일치 4 · 확인불가 5.

| 벤더 | 결과 |
| --- | --- |
| OpenAI | 12-11 `gpt-6.3-astra` 출시(모델 페이지 "Latest", effort low~max, persistent reasoning 은 effort 를 비우는 별도 베타 모드, Ultrafast·Pro mode 없음, 단가는 6.2 Astra 와 같음). 6.2 Astra 는 "Latest" 배지가 빠졌고 Codex 0.177.4 목록에서 Previous generation. 6.3 Sol 은 없다. 같은 날 `video_read` 도구·Healthcare 구성 출시, `gpt-5`·`o3` 계열 shutdown 날짜 |
| Anthropic | 새 모델·은퇴 없음 |
| Google | `gemini-4-argon` 12-01 deprecated, 12-15 부터 요청이 `gemini-4-carbon` 으로 간다(레지스트리 lifecycle·도입가 정정). 12-08 `gemini-nano-banana-3` GA, 12-10 `gemini-transcribe-1` 출시(경로 대상 밖). 2027-01-12 부터 Gemini 4 캐시 쓰기 1.25배 예고 |
| xAI | 새 모델 없음. 문서 사이트 제목이 "SpaceXSI Docs" 로 바뀜(경로 그대로) |

확인불가 5건: 6.2 Sol·Astra 의 api_efforts 허용 목록, Opus 별칭 `opus`(cl_billing 으로만 확인), Argon source_updated_at, grok-4.7 의 200,000 경계 문구.

## Refresh record (2026-12-05, D-138)

Simon "벤더별 모델 최신화 해서 업데이트 하자". 하위 조사 에이전트가 4사 공식 모델 목록·변경 기록·뉴스를 모델 호출 없이 다시 읽었다(23:37 KST). 웹 검색 색인은 9월 무렵까지만 반영돼 있어 근거로 쓰지 않았다.

| 벤더 | 결과 |
| --- | --- |
| Anthropic | 새 모델 없음. 최신 4종 Fable 5.2·Opus 5.5·Sonnet 5.5·Haiku 5.5. `claude-mythos-5-2` 는 인증 조직 한정이라 등록하지 않는다. 새 은퇴 공지는 미등록 `claude-opus-4-5-20251101`(2027-01-22, 대체 Opus 5.5) |
| OpenAI | 새 모델 없음. GPT-6.2 Astra·Sol. Codex 는 12-02 에 GPT-5.6 Sol·Terra 를 선택 목록에서 뺐고 12-23 부터 기존 스레드를 GPT-6.2 Sol·GPT-6.1 Terra 로 옮긴다. Codex 의 effort 표기는 Light~Ultra 6단계(API 는 low~max) |
| Google | 새 범용 모델 없음. 12-02 `gemini-4-live`·`gemini-4-live-translate` 는 Live API 전용. Argon 은 12-15 부터 AI Studio 선택 불가, API 요청은 Carbon 으로 전환 |
| xAI | 새 모델 없음. grok-4.7. `Grok 4.7 Fast` 는 Cursor·Grok Build 안에서만 제공 |

바뀐 것은 xAI 출처 호스트 하나다. `docs.x.ai` 는 같은 경로의 `docs.grok.com` 으로 301 영구 이전됐다(다섯 경로 확인, 모델 페이지는 다시 308 로 `/developers/models`). D-137 은 출처 호스트 허용 목록을 바꾸지 않으려고 옛 주소를 두었지만, 이번에 `model_registry.py` 의 xAI 호스트에 `docs.grok.com` 을 더하고 `x_*` 출처 6개를 새 주소로 바꿨다(23:39 KST 전부 HTTP 200). 사실 값과 `routing_checked_at` 은 그대로다. `model_watch.py` 의 xAI 소스(`x.ai/news`)는 다른 호스트(spacexsi.com)로 넘어가 오늘 00:00 UTC 스캔이 `ValueError` 였다. 감시 소스 교체는 시험 픽스처가 많아 이 변경에 넣지 않았다.

## Refresh record (2026-12-05, D-137)

순위표 rank.2 와 경로 모델 10개의 `routing_checked_at` 이 12-05 12:22:07 에 만료돼 계획기의 모든 후보가 `REGISTRY_STALE`, 모든 작업이 situational 이었다. 하위 조사 에이전트 3개(Anthropic · Google · OpenAI/xAI)가 웹만 읽었다(로그인·유료 장벽·모델 호출 0). 경로가 있는 모델 10개의 출처 24개, 첫 요청 22:42:24 KST, 전부 HTTP 200.
ai.google.dev 6개는 `aistudio.google.com/docs` 로, `docs.x.ai` 3개는 `docs.grok.com` 으로 301 이동했다. 이번에는 aistudio HTML 에도 본문이 있었지만 인용은 `.md` 판에서 했다.

| 결과 | 내용 |
| --- | --- |
| 일치 150 · 불일치 7 · 확인불가 20 | 불일치는 빈 값이거나 예고된 변경이다. Carbon 소개가 종료(12-01 부터 $4/$0.20/$20), Neon 가격($3/$0.15/$15, 장문 구간 없음), GPT-6.2 Sol·Astra 가격표(272K 초과 입력 구간 포함), Opus 5.5 캐시 쓰기 두 값(5분 $5·1시간 $8 → note). 전부 고쳤다 |
| 경계 | `grok-4.7` 200k: 모델 페이지 `.md` 는 이상, 릴리스 노트는 초과, 모델 페이지 HTML 은 exceed. 금액은 같고 규칙(정확히 200,000 은 상위 구간)은 그대로다 |
| 확인불가 | GPT-6.2 지원 effort 목록(none 거부만, 11-28 의 low 대체 문구는 사라짐), Fable 5.2 의 Max·Ultra 포함·별도 주간 한도·한도 뒤 동작 문구, grok-4.7 출시 일자(9월만), agy 로컬 관측, 내부 정책 문장 |
| 관측만 | Anthropic·OpenAI·xAI 신규 모델 없음. Google `gemini-4-live`·`gemini-4-live-translate`(12-02, Live API, 경로 대상 아님). Argon 은 Antigravity 소비자 요금제에서 빠지고 Enterprise 에만 남는다. Gemini API 는 12-15 부터 Argon 호출을 Carbon 으로 돌린다. xAI 출처는 `docs.grok.com` 으로 옮겼지만 출처 호스트 허용 목록을 바꾸지 않으려고 주소는 그대로 둔다 |
| 로컬 | Codex 0.166.0 목록에 `gpt-6.2-sol`·`gpt-6.2-astra`(사용량 4%), agy 1.5.25(Gemini 주간 30%, `gemini-4-argon-*` 없음, Orchestrator (Argon) 만 남음), grok 1.0.70, Claude Code 2.1.337 |

그래서 10개의 `routing_checked_at` 을 22:42:24 로 옮겼고(만료 2026-12-12 22:42:24), 순위표 창도 같은 시각으로 맞췄다.

## Refresh record (2026-11-28, D-134)

하위 조사 에이전트가 웹만 읽었다(로그인·유료 장벽·모델 호출 0). 경로가 있는 모델 10개의 출처 28개, 첫 요청 12:22:07 KST, 전부 HTTP 200.
ai.google.dev 7개는 `aistudio.google.com/docs` 로 리다이렉트되고 화면을 스크립트로 그려서, 각 페이지의 `.md` 판으로 읽었다.

| 결과 | 내용 |
| --- | --- |
| 일치 85 · 불일치 2 · 확인불가 6 | 불일치: `grok-4.7` 별칭 `grok-4.7-latest`(docs.x.ai), Hydrogen 은 이제 Antigravity 모든 요금제(Free·Plus·Pro 체험 기본). 둘 다 고쳤다 |
| 경계 | `grok-4.7` 200k 구간: 모델 페이지는 이상, 릴리스 노트는 초과. 금액은 같고 pricing.note 에 적었다 |
| 확인불가 | GPT-6.2 의 `xhigh` 명시 없음(`none` 거부·`low` 대체만), Fable 5.2 billing 문구 일부, agy 목록 관측(공개 사실 아님) |
| 관측만 | GPT-6.2 Sol $2/$0.10/$10 · Astra $8/$0.40/$40 · Neon $3/$0.15/$15 공개(장문 구간 미확인이라 pricing 은 null). 11-24 이후 신규 모델 없음. Argon 등 11-30 제거 공지 유지 |
| 로컬 | Codex 0.166.0 목록에 `gpt-6.2-sol`·`gpt-6.2-astra`(사용량 64%), agy 1.5.18, grok 1.0.70(메타데이터 RPC 오류 — 사용량 확인 불가), Claude Code 2.1.332 |

그래서 10개의 `routing_checked_at` 을 12:22:07 로 옮겼고(만료 2026-12-05 12:22:07), 순위표 창도 같은 시각으로 맞췄다.

## Refresh record (2026-11-28, D-133)

시각은 모두 KST 다. 모델 호출은 평가 18회(아래)뿐이고 전부 이 계정 agy 구독 사용량이다. Bot·유료 API 호출은 0회다.

| 근거 | 관측 | 결과 |
| --- | --- | --- |
| `agy models`·`agy --version` | 08:49:36 | 1.5.18. `gemini-4-carbon-low/medium/high` 와 `gemini-pro-orchestrator`(Orchestrator (Carbon))가 새로 보인다. Neon 4·Argon 3·Hydrogen 4·3.8 Flash 3·Claude 6·`gpt-oss-120b-medium` |
| `agy -p /usage`(턴 0회·토큰 0) | 08:5x·09:05:37 | 1.5.18 을 `AGY_USAGE_VERSIONS` 에 넣었다(빠져 있어 수집기가 `usage-contract-unverified` 로 모든 agy 경로를 막고 있었다). Carbon 은 "Gemini Models" 공용 창(주간·5시간)에 묶인다. 주간 17.8% 사용 |
| `antigravity.google/docs/models` | 09:2x, HTTP 200 | "Gemini 4 Argon, Gemini 3.8 Flash, GPT-OSS-120b, and Claude 4.6 models are leaving on November 30, 2026." Carbon·Neon 은 유료 Pro·Ultra·Enterprise. Enterprise Orchestrator 는 Carbon High planner + Hydrogen High executor |
| `ai.google.dev/.../gemini-4-carbon`(→ `aistudio.google.com/docs` 301) | 09:27:30, HTTP 200 | 1,048,576 / 65,536 / 사고 low·medium·high / Stable / 11-30 까지 $2·$10, 12-01 부터 $4·$20 — 레지스트리와 같다 |
| 평가 18회(`agy --print`, 실행기와 같은 argv) | 09:0x~09:4x | 과제 6개 × Carbon high(한국어 medium)·Argon high·Neon high(한국어 medium). 셋 다 27/27. 합계 시간 Carbon 1143초·Argon 511초·Neon 492초, 출력 토큰 95,357·40,720·52,885. 주간 사용량 17.8% → 24.3%. transcript 의 `model` 은 요청한 슬러그와 같다 |
| 커뮤니티·벤치마크(하위 조사 에이전트, 웹 읽기만) | 09:0x~09:19 | AA 지수 Neon xhigh 62·Carbon high 60·Argon 51, Arena 텍스트 Carbon 1위(11-22). DC 애용갤·HN·X: 설계·리뷰·연구 질문 긍정, 속도(0/2/9)·과잉 검증(2/1/5) 부정. Reddit 은 403 |

결과: Argon 의 agy 역할(PLAN_ARCHITECTURE rank 1, REASONING_ABSTRACT·CODE_REVIEW_FINAL rank 0, KOREAN_PROSE 대체)은 Carbon 으로, ai-debate Gemini 좌석은 `gemini-4-carbon-high` 로 옮겼다.
Neon 1순위·Hydrogen 역할은 그대로다. 3.8 Flash 는 레인이 없어 기록만 한다. 순위표 창 끝은 2026-12-01 00:00 KST 그대로다.

## Refresh record (2026-11-16)

시각은 모두 KST 다. 공식 페이지·커뮤니티는 하위 조사 에이전트(웹 읽기만)가 읽었고, CLI 는 목록·버전·도움말과 메타데이터 조회만
읽었다. 모델 호출은 canary 2회(위 D-125 항목: Orca Claude 워커 1회, `agy --print` 1회)뿐이다. Bot·유료 API 호출은 0회다.
2026-10-21 표는 커밋 `c0e243d` 의 이 파일에 있다.

| 근거 | 관측 | 결과 |
| --- | --- | --- |
| `model_watch.py scan --force`·`status` | 00:08:40~00:08:43 | 네 소스 모두 변경, 새 후보 0(감지 누락 — 공식 페이지를 직접 확인했다). 대기 후보 중 Claude Fable·Mythos 5.2, Gemini 4 Carbon, GPT-6.1 Terra 가 이번 변경분이다. 고객 사례 글 다섯 건은 출시가 아니다 |
| Codex app-server `model/list`·`account/rateLimits/read`(턴 0회) | 00:09~00:10 | CLI 0.166.0. 목록 8개: `gpt-6.1-sol`·`gpt-6-astra`·`gpt-6.1-terra`(새로 보임)·`gpt-6-sol`·`gpt-6-luna`·`gpt-5.6-*` 셋. Daybreak·cyber 없음. 주간 사용량 96%(리셋 2026-11-17 17:48) |
| `grok models`(runtime_collect 환경) | 00:16 | 1.0.70, 로그인 grok.com, 기본 `grok-4.7`, 목록 `grok-4.7`·`grok-4.7-build-fast`·`grok-4.6`·`grok-4.5`. 사용량 100%(SuperGrok Heavy, 주기 끝 2026-11-20 12:38). 일반 셸에서는 "You are not authenticated." 와 기본 `grok-4.6` 을 보였다(로컬 표시 차이) |
| `agy models` | 00:10 | 1.5.9. 18개: Argon 3·`gemini-4-hydrogen` 4(low~xhigh, 새로 보임)·`gemini-pro-orchestrator-g1-pro`(Orchestrator (Argon))·3.8 Flash 3·Claude 6·`gpt-oss-120b-medium`. Carbon 없음 |
| `claude --version`·`orca account list` | 00:10·00:18 | Claude Code 2.1.325(Fable 5.2 는 2.1.321+). Max 20x, Claude 주간 11%, fableWeekly 0% |
| 레지스트리 출처 34개 + 새 출처 8개 | 00:23:51~00:24:36 | OpenAI 13개 중 12개 200(`openai.com/index/gpt-6-astra` 403). Anthropic 17개 200. Google `ai.google.dev` 9개는 `aistudio.google.com/docs` 로 301 뒤 200, antigravity.google 3개 200. xAI 7개 200(`x.ai/news` 403). 대조 결과는 레지스트리 notes 의 2026-11-16 항목(바뀐 사실은 `fable` 별칭 하나) |
| 커뮤니티(HN Algolia·HN 스레드·X 검색 요약·Artificial Analysis 집계) | 00:10:43~00:17:29 | Fable 5.2 AA 지수 65(1위)·HN 923점/1054댓글, Gemini 4 Hydrogen AA 51(high)/54(xhigh), Carbon 60, Grok 4.7 AA 코딩 에이전트 지수 56(4.6 대비 +9), GPT-6.1 Terra 45. Reddit 은 크롤러 차단, X 는 검색 요약만 읽힌다 |

관측만(레지스트리 등록·레인은 바꾸지 않음).
- Claude Mythos 5.2(검증 기관 한정), `gpt-6-cyber`(2026-11-05, Daybreak Red 승인 필요 — 이 계정 Codex 목록에 없다),
  `gpt-6-rosalind`·`gpt-image-2.6-*`, Gemini Omni 1.2 Flash·Gemini Decision 1, Grok 4.7 Fast(= `grok-4.7-build-fast`).
- Anthropic API `2026-10-21` 판부터 `temperature`·`top_p`·`top_k` 는 400 이다. Google 은 2026-12-01 부터 `gemini-2.5-pro` 요청을
  `gemini-3.8-flash` 로 돌린다(미등록 모델).
- Orca 도움말의 `--model` 지원 목록에 Grok·Antigravity 가 생겼다(위 D-125 항목, `dispatch` 미변경).

레지스트리 `checked_at` 은 실제로 쓴 근거 중 가장 이른 watch scan 수신 2026-11-16 00:08:40 이라 사실은 2026-11-23 00:08:40 KST 에
만료된다. task-fit 정책은 자기 출처를 처음 읽은 00:23:53 부터 2026-11-23 00:23:53 KST 까지 유효하다.

## Refresh record (2026-10-21)

시각은 모두 KST 다. 이 재확인은 모델·Bot·유료 API 호출 0회다(출처는 curl 로 읽었고, CLI 는 목록·버전·도움말만 읽었다).
2026-10-18 표는 커밋 `50f79f4` 의 이 파일에 있다.

| 근거 | 관측 | 결과 |
| --- | --- | --- |
| Codex `~/.codex/models_cache.json` | `fetched_at` 2026-10-21T12:32:46Z(21:32:46), 캐시 클라이언트 0.162.1 | 10개 slug 그대로(공개 8 + 숨김 `gpt-reserve`·`codex-auto-review`). 우선순위 1 `gpt-6.1-sol`, Daybreak alias 는 목록에 그대로(우선순위 11). 등록된 slug 의 effort 는 10-18 과 같다 |
| `~/.grok/models_cache.json`, `grok --no-auto-update models` | 실행 전 사본 `fetched_at` 2026-10-19 09:49:35, 21:33:00 실행 뒤 다시 받음(etag 그대로) | 4개 그대로: `grok-4.7`·`grok-4.7-build-fast`·`grok-4.6` 은 low~xhigh, `grok-4.5` 는 low~high, 기본 high, 256K. 이번 `grok models` 는 "You are not authenticated." 를 먼저 찍고 기본 모델을 `grok-4.6` 으로 보였다(로컬 표시만, 제공사 사실 아님) |
| `codex --version`, `grok --no-auto-update --version`, `agy --version`, `claude --version` | 21:32:57 | Codex 0.163.0(10-18 0.162.1)·grok 1.0.46 그대로·agy 1.4.4(10-18 1.4.1)·Claude Code 2.1.305(10-18 2.1.302) |
| `agy models`(`AGY_CLI_DISABLE_AUTO_UPDATE=true`, PowerShell) | 21:33:00 | 13개 이름 그대로(Argon 3·3.8 Flash 3·Claude 6·`gpt-oss-120b-medium`) |
| `claude --help` | 21:33:06 | `--effort` 는 low, medium, high, xhigh, max 그대로 |
| `runtime_collect.py --surface codex --surface grok`(메타데이터 전용) | 21:33:24~21:33:29 | Codex app-server 공개 8개·Grok 3개, 둘 다 구독 모드, 턴 0회. effort 는 캐시와 같다 |
| 레지스트리 출처 34개·task-fit 전용 6개 | 21:34:08~21:34:57, 전부 200 | 등록 모델 20개, 사실 필드 267개(10-06 정의, null·빈 값 38개는 규약대로 일치). 일치 267, 불일치 0, 확인불가 0. 10-12 부터 확인불가였던 `gpt-5.6-terra`·`gpt-5.6-luna` 장문 cached_input 은 가격 페이지 Markdown 판(`pricing.md`)의 장문 표에서 $0.40·$0.04 로 확인했다 |
| 폐기·모델 목록 5개(OpenAI 폐기·모델, Google 폐기·모델, xAI 모델) | 21:34:58~21:35:02, 전부 200 | OpenAI 10-14 공지: GPT-4o·4o mini·4.1·4.1 mini 등 2027-01-14 종료(미등록). Google 폐기 표는 10-20 갱신이지만 3.8 Flash·3.1 Pro preview 는 종료일 없음 그대로, Argon 은 표에 없다. xAI 공개 목록 8개(`grok-build-0.1` 은 `grok-code-fast-1` 별칭, 미등록) |
| 후보 확인 4개(Anthropic 뉴스, Google 모델 블로그, x.ai 뉴스, OpenAI 뉴스 RSS) | 21:35:02~21:35:06 | 새 텍스트 모델 발표 없음. x.ai 10-14 Grok Voice 3.0(음성), OpenAI 10-15 GPT-Rosalind 연구실 확대(접근 제한 모델) |
| `model_watch.py scan --force` | 21:40:42~21:40:48, 상태 파일 사본에 `--state` 로 실행(원본 sha256 앞 16자 `39b0c74be3e6b6de` 실행 전후 같음) | 새 후보 1(OpenAI 고객 사례 글 "Terminal X … GPT-6.1", 출시 아님)·오류 0 |

관측만(레지스트리 값·레인·라우팅은 그대로).
- OpenAI 가 10-20 에 12시간 프롬프트 캐시를 열었다(12시간 쓰기 = 입력 2.5배). 가격표에 30분·12시간 쓰기 두 칸이 생겼고 장문 구간 쓰기 값도 적힌다.
  모델 페이지는 여전히 기본 30분 쓰기 하나만 적으므로 기본 `cache_write` 는 그 값을 두고, 장문 구간 `cache_write` 는 두 기간을 한 칸에
  담을 수 없어 `null` 그대로다(Claude Sonnet·Haiku 5.5 와 같은 규칙).
- OpenAI 가격 페이지의 장문(Long context) 탭은 HTML 에 렌더링되지 않는다. 같은 페이지 주소에 `.md` 를 붙인 Markdown 판이 장문 표를 함께 싣는다.
- xAI 모델 페이지 본문은 클라이언트 렌더링이라 태그 제거 텍스트에 사양이 없다. 페이지에 박힌 `globalThis.__XAI_PUBLIC_MODELS__` JSON
  (가격은 1만분의 1 달러 단위)으로 대조했다.
- 미등록 그대로: Claude Mythos 5.1(가격표 Additional models, Active), `grok-build-0.1`, Grok Voice 3.0. Claude Haiku 4.5 는 은퇴 하한(10-15)이 지났지만 표에는 아직 Active 다.

레지스트리 `checked_at` 은 실제로 쓴 근거 중 가장 이른 Codex 모델 캐시 수신 2026-10-21 21:32:46(초 미만 버림)이라 사실은
2026-10-28 21:32:46 KST 에 만료된다. task-fit 정책은 자기 출처를 처음 읽은 21:34:08 부터 2026-10-28 21:34:08 KST 까지 유효하다.

## Refresh record (2026-10-18)

시각은 모두 KST 다. 이 재확인 자체는 모델·Bot·유료 API 호출 0회다(출처 읽기는 하위 에이전트가 curl 로 했고,
CLI 는 목록·버전·도움말만 읽었다). 같은 날 따로 돈 Argon canary(agy 3회, Codex 1회)와 허브 토론 D-104·D-105 는 이 기록의 근거가 아니다.

| 근거 | 관측 | 결과 |
| --- | --- | --- |
| Codex `~/.codex/models_cache.json` | `fetched_at` 2026-10-18T00:27:34Z(09:27:34), 클라이언트 0.162.1 | 10개 slug(10-12 11개): 숨김 `gpt-5.5` 가 빠졌다(10-12 캐시의 10-14 19:00Z 은퇴 예고대로). 우선순위 1 `gpt-6.1-sol`, Daybreak alias 는 목록에 그대로(우선순위 11). 등록된 slug 의 effort 는 10-12 와 같다 |
| `~/.grok/models_cache.json`, `grok --no-auto-update models` | `fetched_at` 00:25:29Z(09:25:29), 09:27:57 실행 뒤에도 같다 | 그대로: `grok-4.7`(기본)·`grok-4.7-build-fast`·`grok-4.6`·`grok-4.5`. 목록만 읽었다 |
| `codex --version`, `grok --no-auto-update --version`, `agy --version`, `claude --version` | 09:27:57 | Codex 0.162.1·grok 1.0.46 은 10-12 와 같다. agy 1.4.1(10-12 1.3.3), Claude Code 2.1.302(10-12 2.1.296) |
| `agy models`(`AGY_CLI_DISABLE_AUTO_UPDATE=true`) | 09:11:29, 09:28:05 | 13개 이름(10-12 18개). `gemini-4-argon-low/medium/high` 가 새로 생겼고 `gemini-3.1-pro-*` 2개·`gemini-3.7-flash-*` 3개·`gemini-3.6-flash-*` 3개가 빠졌다. `--model gemini-3.1-pro-high` 는 0턴에 "not recognized as a known model" 로 거부된다 — ai-debate Gemini 좌석 기본값을 `gemini-4-argon-high` 로 바꾼 이유(ai-debate 0.2.8) |
| `claude --help` | 09:28 | `--effort` 는 low, medium, high, xhigh, max 그대로 |
| 레지스트리·task-fit 출처 36개(중복 제거) | 첫 요청 09:19:19 | 32개는 첫 요청 200. `ai.google.dev` 4개는 처음에 `oauth2authorize` 로 302 리다이렉트돼 쿠키를 받은 뒤 200(10-12 에는 전부 첫 요청 200). 불일치 2개: `gg_latest` 페이지가 Gemini 4 Argon 안내로 바뀌었고, task-fit 의 D-90 노트 한 구절이 AA 원문과 방향이 반대다(정책 D-103 노트에서 바로잡음). 확인 불가 2개(`gpt-5.6-terra`·`gpt-5.6-luna` 장문 cached)는 10-12 와 같다. Sonnet 5.5 는 바뀐 것이 없고 AA 는 재측정을 올리지 않았다 |
| Gemini 4 Argon 공식 페이지(모델 페이지·changelog·가격·thinking·Antigravity 글·모델 카드) | 같은 실행 | API ID `gemini-4-argon`(stable, preview ID 없음), 2026-10-13 GA, thinking low·medium·high(기본 medium), 통합 컨텍스트 1,048,576, 기본 출력 65,536(long decode 로 1,048,576 까지), 11-30 까지 $2 / $0.10 / $10 이고 12-01 부터 $4 / $0.20 / $20, 무료 등급 없음, Google Cloud 은퇴 2027-10-13 이후, 지식 기준 2026-03(모델 카드). Antigravity 글은 AI Pro·Ultra, blog.google 글은 Ultra 라고 적어 서로 다르다 |
| `model_watch.py status` | 09:28:25 | 새 후보 0. 대기 후보: Gemini 4 Argon 글 2건(이번에 등록), Claude Haiku 5.5 글 2건(10-12 등록), Grok 4.7, OpenAI 글 3건 |

바뀐 등록 사실.
- 새 모델 `gemini-4-argon`(active). 레인은 없다(위 "D-105" 절).
- `gemini-3.8-flash` 의 출처 `gg_latest` 를 `whats-new-gemini-3.8` 로 옮기고 `source_updated_at` 을 그 페이지의 2026-10-13 으로 고쳤다. effort·가격·GA 상태는 그대로다.
- `gemini-3.1-pro-preview` 는 API 에서 그대로 preview(종료일 공지 없음)라 값을 바꾸지 않았다. agy 목록에서만 빠졌다.

레지스트리 `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 출처 첫 요청 2026-10-18 09:19:19 라 사실은
2026-10-25 09:19:19 KST 에 만료된다. task-fit 정책도 같은 실행에서 자기 출처를 읽어 같은 구간이다.

## Refresh record (2026-10-12)

시각은 모두 KST 다. 모델·Bot·유료 API 호출은 0회다(프롬프트를 보내지 않았고 Orca 워커도
띄우지 않았다). 2026-10-06(2.15.6, 12:45~12:58) 표는 커밋 `28fe12a` 의 이 파일에, 10-05(2.15.3,
14:17~14:20) 표는 커밋 `c108714` 의 이 파일에, 10-04 2차(2.15.2, 21:46~21:59) 표는 PR #126 의 이 파일에,
1차(2.14.1, 13:05~13:16) 표는 PR #114 커밋 `e407918` 의 이 파일에, 요약은 각 changelog 항목에 있다.

이번에는 등록된 제공사 사실 3개가 바뀌어 레지스트리 값을 고쳤다(아래 "바뀐 등록 사실").

| 근거 | 관측 | 결과 |
| --- | --- | --- |
| Codex `~/.codex/models_cache.json` | `fetched_at` 2026-10-12T02:44:21Z(11:44:21), 캐시 클라이언트 0.162.0(10-06 은 0.160.0) | 그대로: 11개 slug, 우선순위 1 `gpt-6.1-sol`, 등록된 slug 는 모두 low~max(`ultra` 는 같은 여섯 개), `none` 은 어디에도 없다. 미등록 `gpt-5.5` 는 숨김 그대로이고 `upgrade` 항목에 2026-10-14T19:00Z 은퇴와 대체 `gpt-6.1-sol` 이 적혀 있다. `gpt-daybreak-blue-latest` 는 공개 목록(우선순위 11)에 그대로 있고 은퇴 표시가 없다 |
| `~/.grok/models_cache.json` | 11:47:04·11:47:31 에 본 사본의 `fetched_at` 은 02:43:08Z(11:43:08)다. 아래 `grok models` 는 캐시가 새로워 다시 받지 않았고(11:47:37 에 `fetched_at`·etag 그대로, etag 는 10-06 과도 같다), 내용 대조는 이 사본으로 했다 | 그대로: 4.7·4.7-build-fast·4.6 은 low~xhigh, 4.5 는 low~high, 기본 high, 256K·500K 창 |
| `codex --version`, `grok --no-auto-update --version`, `agy --version`, `claude --version` | 11:47:31 | grok 1.0.46 은 10-06 과 같다. Codex 0.162.1(10-06 0.160.0), agy 1.3.3(10-06 1.2.17), Claude Code 2.1.296(10-06 2.1.290) |
| `grok --no-auto-update models` | 11:47:31 | 그대로: `grok-4.7`(기본), `grok-4.7-build-fast`, `grok-4.6`, `grok-4.5`. 목록만 읽었고 프롬프트는 보내지 않았다 |
| `agy models`, `AGY_CLI_DISABLE_AUTO_UPDATE=1` | 11:47:34 | 그대로: 18개 이름. Gemini API 에서 10-08 에 폐기된 `gemini-3.7-flash` 의 세 이름도 그대로 나온다(위 대응표). agy 1.3.3 은 값 `1` 을 무시하고 `true` 만 인정한다(같은 날 main 의 위젯 수정 `a8fc7d7`). 이번 호출은 agy 로그에 "Last check was less than 15 minutes ago, skipping update" 가 남았고 업데이터는 뜨지 않았다 |
| `claude --help` | 11:47:37 | `--effort` 는 여전히 low, medium, high, xhigh, max |
| `runtime_collect.py --surface codex --surface grok` (메타데이터 전용) | 11:47:53~11:47:57 | 10-06 과 같다: Codex app-server 공개 목록 8개(숨김 `gpt-5.5`·`gpt-reserve`·`codex-auto-review` 제외)의 effort 가 캐시와 같고 Grok 은 모델 4개다. 등록 모델 후보는 Codex 8개·Grok 3개. 둘 다 구독 모드. 턴 0회 |
| 레지스트리 출처 28개 | 11:48:31~11:48:51, 전부 첫 요청에 HTTP 200(10-06 과 같은 브라우저형 User-Agent·Accept 헤더, 재시도 0) | 등록 모델 18개, 사실 필드 232개. 고치기 전: 일치 227, 불일치 3, 확인불가 2. 불일치 3개(아래 "바뀐 등록 사실")를 고친 뒤: 일치 230, 불일치 0, 확인불가 2(`gpt-5.6-terra`·`gpt-5.6-luna` 장문 cached_input — 모델 페이지는 "2x input and 1.5x output"만 적고 가격 페이지에 행이 없다. 같은 문구의 `gpt-5.6-sol` 은 가격 페이지 Cyber models 표에 장문 cached $0.80 이 명시돼 유추로 유지) |
| task-fit 출처 9개 | 11:48:51~11:48:55, 전부 첫 요청에 HTTP 200(openai.com Astra 포함) | 인용 주장 3개 그대로(Opus 5.5 기본 effort 의 FrontierCode 결과, AA 의 medium 프런티어, AA 지수에서 GPT-6.1 Sol 이 Astra 보다 1점 아래). D-90 근거(AA: Sonnet 5.5 는 비용 프런티어 밖, Terminal-Bench 4.0 64%)도 그대로이고, AA 는 재측정을 아직 올리지 않았다("we will be re-running relevant evaluations soon"). 순위·effort 그대로 |
| 폐기 페이지·모델 목록 6개(OpenAI·Google·xAI) | 11:48:55~11:48:59, 전부 첫 요청에 HTTP 200 | OpenAI 모델 목록에서 Daybreak Blue·Red alias 항목이 빠졌다(폐기 페이지의 최신 공지는 10-01 그대로이고 이 alias 의 날짜 공지는 없다). Google changelog 10-08: `gemini-3.7-flash`·`gemini-3.5-flash` 폐기(3.8·3.6 Flash 로 자동 전환). 10-06: `gemini-nano-banana-2.1` GA, `gemini-3.1-flash-image` 폐기. `gemini-3.8-flash`·`gemini-3.1-pro-preview` 는 종료 일자 없음. xAI 릴리스 노트의 최신 항목은 10-02 그대로이고 모델 목록도 같다 |
| 43개 페이지 본문(태그 제거 텍스트) | 10-06 12:50 사본과 줄 단위 비교 | 1개만 같다(openai.com Astra 발표문). 나머지 42개의 차이는 대부분 사이트 메뉴와 미등록 모델 내용이다: OpenAI 문서 메뉴 개편과 사용 등급 5→3단계, Claude 문서의 Haiku 5.5 추가, xAI 문서 제목·메뉴, Google 문서의 3.7·3.5 Flash 삭제와 Last updated 2026-10-09, AA 글 옆의 최근 글 목록. 등록 사실에 닿는 차이는 아래 3개뿐이다 |
| `model_watch.py scan --force` | 11:56:42~11:56:45. 상태 파일의 사본에 `--state` 로 실행해 `%LOCALAPPDATA%\SimonK\vibe\model-watch.json` 은 읽기만 했다(sha256 이 실행 전후 같다) | 새 후보 0·오류 0, 바뀐 출처는 xai(원본의 마지막 스캔 11:21:04 이후). 대기 후보: Claude Haiku 5.5 2건·Gemini 4 Argon·OpenAI 글 3건(공식 검토 대기), GPT-6.1 Sol(모니터링) |
| 후보 확인용 공식 페이지 8개(Anthropic 뉴스·Haiku 5.5 발표문, Claude Haiku 5.5·4.5 개요, Google 모델 블로그·Gemini 4 Argon 글, x.ai 뉴스, OpenAI 뉴스 RSS) | 11:57:08~11:57:13, 전부 첫 요청에 HTTP 200 | Haiku 5.5 는 2026-10-07 출시·Active 로 확인했다. Gemini 4 Argon 은 신뢰 테스터(cyber defenders) 대상 단계 공개라 개발자 API 에 없다. x.ai 뉴스에 Grok 5 가 없다. OpenAI 뉴스에 10-06 이후 새 API 모델 발표가 없다 |

필드 수는 `models` 항목의 모든 값에서 `sources`·`surface`·`vendor`·`id_namespace`·`pricing.scope` 를 빼고
센 것이다. 목록(`api_efforts`·`aliases`)은 한 필드, 장문 구간은 값마다 한 필드다. 이 가운데 34개는 null
또는 빈 값(제공사 별칭 미수집 15, 기본 `cache_write` 10, 장문 `cache_write` 7, Daybreak 의 `api_efforts`·
`pricing` 2)이고 레지스트리 규약대로 일치로 셌다. 10-06 과 같은 정의라 두 번의 수(232개)를 바로 비교할 수 있다.

바뀐 등록 사실 3개(레지스트리 값을 고쳤다).
- `claude-sonnet-5-5` 의 `pricing.cached_input` 0.2 → 0.1. Anthropic 이 2026-10-07 에 Sonnet 5.5 캐시 읽기를
  $0.20 → $0.10/MTok 으로 내렸다. 가격표("Hits and refreshes" $0.10, "0.05x on Claude Opus 5.5 and Claude Sonnet
  5.5"), Sonnet 5.5 개요("Cache read $0.10 / MTok"), Haiku 5.5 발표문("Cache reads now cost 50% less")이 같다.
  입력 $2·출력 $10·캐시 쓰기 $2.50/$4 는 그대로다.
- `gpt-daybreak-blue-latest` 의 `lifecycle` active → deprecated. 모델 페이지에 Deprecated 배지가 붙고 안내문이
  "This alias is deprecated, please use the latest cyber model available to you" 로 바뀌었으며 모델 목록에서 빠졌다.
  종료 일자와 대체 ID 는 공지되지 않았고 스냅샷 표의 대상은 여전히 `gpt-5.6-sol` 이다. `constrain_runtime` 은
  이제 이 alias 후보를 `MODEL_NOT_ACTIVE` 로 막는다. `legacy_lane_migration` 의
  `keep-security-pin-resolve-per-run` 과 `routing.py` 의 보안 레인은 바꾸지 않았다. 보안 게이트를 어느 모델로
  옮길지는 `/ai-debate` 를 거친 별도 결정이나 Simon 의 명시 지시가 필요하다.
  → 같은 날 D-98(2.16.0)이 게이트를 `gpt-6.1-sol` @xhigh 로 옮겼고, 오후에 D-101(2.17.0, Simon 지시)이
  `gpt-daybreak-blue-latest` @xhigh 로 되돌렸다(위 "Lane migration pending"). 제공사 사실(deprecated)은 그대로다.
  이 갱신 기록은 11:43~11:57 시점 그대로 둔다.
- `gemini-3.8-flash` 의 `source_updated_at` 2026-09-23 → 2026-10-09(latest-model 페이지의 Last updated). 가격·
  thinking level·GA 상태는 그대로다.

제거·개명된 등록 모델은 없다. 아래는 관측만 적는다(레지스트리 값·레인·라우팅은 그대로).
- **새 GA 모델 Claude Haiku 5.5(`claude-haiku-5-5`).** 2026-10-07 출시, Active(은퇴는 2027-10-07 이후), effort
  low~max(기본 medium), adaptive thinking, 1M 컨텍스트·128K 출력. 가격은 프롬프트 10만 토큰 이하 $0.10/$0.50,
  초과 $0.50/$2.50(캐시 읽기 $0.01/$0.05)이다. Claude Code 는 2.1.293 이상이 필요하다. 등록하지 않았고 레인도
  없다. 등록하려면 10만 토큰 기준 가격 구간을 어떻게 담을지와 레인 여부를 따로 정해야 한다.
  → 같은 날 D-99(2.16.0)가 등록하고 A 클래스 레인으로 넣었다(위 "Lane migration pending"). 그래서 지금 등록
  모델은 19개다. 위 표의 18개·232개는 11:48 시점의 수이고 Haiku 5.5 의 사실 필드는 그 수에 들어 있지 않다.
- 미등록 `claude-haiku-4-5` 는 Legacy 로 내려갔고 은퇴 하한(2026-10-15)은 그대로다(3일 남음).
- 이미지 모델 `gemini-nano-banana-2.1` 이 10-06 에 GA 가 됐다(task-fit 정책은 이미지 생성을 다루지 않는다).
  Gemini 4 Argon 은 Google 블로그에 발표됐지만 Gemini API 문서(모델 목록·changelog·가격·폐기)에 없다.
  Grok 5 는 xAI 문서·뉴스에 없다.
- `gpt-6.1-sol` 에 Ultrafast 모드(Standard 의 6배, 10-08)가 생겼다. 레지스트리는 Standard 가격만 담아 값은 그대로다.
  OpenAI API 사용 등급은 5단계에서 3단계로 바뀌었고, 가격표 Life sciences 표에 `gpt-rosalind-discovery` 행이 생겼다.
- AA 의 Sonnet 5.5 글은 캐시 읽기를 인하 전 $0.2 로 적는다. 재측정이 올라오면 D-90 재진입 조건을 다시 본다.
- `gpt-5.6-sol` 할인가 기한(11-21)과 장문 구간 `cache_write: null` 은 10-06 과 같다. Gemini 가격표의 3.1 Pro
  200k 구간 값은 이번에도 HTML 원문에서 $4.00·$18.00·$0.40 을 확인했다.

레지스트리 `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Grok 모델 캐시 수신
2026-10-12 11:43:08(초 미만 버림)이라 사실은 2026-10-19 11:43:08 KST 에 만료된다(Codex 캐시 수신 11:44:21 은
그보다 늦다). task-fit 정책은 자기 출처를 처음 읽은 11:48:51 부터 2026-10-19 11:48:51 KST 까지 유효하다.

## Repeating the refresh

1. Codex 모델 캐시와 Grok 모델 캐시의 `fetched_at` 을 읽고, `grok --no-auto-update models` 와
   자동 업데이트를 끈 `agy models`(`AGY_CLI_DISABLE_AUTO_UPDATE=true`. agy 1.3.3 은 값 `1` 을 무시한다)를
   실행하고, `claude --help` 를 읽는다. `grok models` 가 Grok
   캐시를 다시 받아 `fetched_at` 을 바꿀 수 있으니 캐시 내용 대조는 그 뒤 사본으로 하고, 쓴
   사본의 `fetched_at` 을 적는다. 원하면
   `runtime_collect.py --surface codex --surface grok` 로 app-server `model/list` 와 Grok ACP
   과금을 메타데이터만 읽는다. 프롬프트는 보내지 않는다.
2. 레지스트리·task-fit 출처를 모두 HTTPS 로 다시 읽고 ID·effort·가격·구간·은퇴 일자를 JSON 과
   대조한다. OpenAI 장문 가격은 `pricing.md`, xAI 사양은 페이지의 `__XAI_PUBLIC_MODELS__` JSON 에 있다. 폐기 페이지와 `model_watch.py status` 의 대기 후보도 본다.
3. `checked_at` 은 실제로 쓴 관측 중 가장 이른 시각으로 둔다(캐시라면 그 `fetched_at`). 더 늦은
   시각은 쓰지 않는다. 그다음 `test_model_registry.py`, `test_runtime_collect.py`,
   `test_orchestrate.py` 를 돌린다.
