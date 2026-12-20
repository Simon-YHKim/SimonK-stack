# DESIGN — AI Usage Widget v2
> 원본(손으로 고치는 문서). 작성 2026-09-15 03:12 KST · 발행 Claude Code(스캐폴딩 에이전트) / 갱신 2026-09-15 04:06 KST · Claude Code(통합 에이전트: 모듈 병합, 계약 변경 반영)
> 결정의 근거는 `DECISIONS.md`, 사실의 근거는 `docs/RESEARCH-auth-quota.md`, v1 동작은 `docs/SPEC-v1-baseline.md`에 있다. 이 문서는 그 셋을 코드 구조로 옮긴 설계다. 충돌하면 `DECISIONS.md`가 우선한다.

읽는 순서: §1 목표 → §2 구조 → §5 계약 → 자기 모듈 절(§7 공급자 / §8 셸 / §9 렌더러) → §13 소유권.

---

## 1. 목표와 범위

| 사용자 요청 | 설계 반영 위치 |
|---|---|
| (1) 작업 표시줄 위젯 자체의 새로고침 버튼(팝업 없이 동작) | 렌더러 위젯 막대의 버튼 → `usage:refresh-now` → 셸 스케줄러. 진행 상태는 `AppStateSnapshot.refresh`(V1-23) |
| (2) Grok 구독 한도 | `providers/grok` — 계정별 `GROK_HOME` + 공식 `grok agent stdio`(ACP)의 `x.ai/billing`만 사용 |
| (3) 공식 CLI 로그인 위임 + 공급자별 다중 계정 | 계정마다 격리 폴더(`CLAUDE_CONFIG_DIR` / `CODEX_HOME` / `GROK_HOME`). 로그인·토큰 갱신은 CLI가 하고 위젯은 토큰을 읽지 않는다 |
| (4) v1 문제 전부 해결 | §12 표에서 V1-01~43을 모듈에 배정 |
| (5) Windows와 어울리는 테마 | `ThemeTokens`(라이트/다크·강조색·고대비·투명도 감소). 재질 Mica/Acrylic은 옵션, 기본 off(DECISIONS 02:23) |

범위 밖: Gemini CLI·Antigravity 카드(DECISIONS 02:23), Orca 연동, 코드 서명, 앱 내 OAuth 서버.

---

## 2. 아키텍처

```
┌──────────────────────────── Electron main (Node 24.20, Electron 44.3.0) ────────────────────────────┐
│                                                                                                     │
│  index.ts (bootstrap: userData 경로, 단일 인스턴스, app:// 프로토콜, 보안 훅)                          │
│     │                                                                                               │
│     ├─ ipc/dispatch ── 발신 프레임 검증 → shared/ipc 검증기 → 핸들러 → IpcResult                     │
│     ├─ store/      settings.json · accounts.json (원자적 쓰기, normalizeSettings)                    │
│     ├─ scheduler/  주기·수동 새로고침, 계정별 병렬, 백오프, 결과 즉시 브로드캐스트                      │
│     ├─ login/      로그인 세션(sessionId), 붙여넣기 전달, 로그인 URL 검증 후 openExternal              │
│     ├─ windows/ tray/ platform/{theme,taskbar,zorder(koffi user32)}                                   │
│     │                                                                                               │
│     └─ providers/registry ─┬─ claude  ─┐                                                            │
│                            ├─ codex   ─┼─ cli/spawn (shell:false, env 화이트리스트, 트리 kill)        │
│                            └─ grok    ─┘        │                                                   │
└─────────────────────────────────────────────────┼───────────────────────────────────────────────────┘
          ▲ state:changed / theme:changed / login:event │ 자식 프로세스(계정별 격리 HOME)
          │ invoke(허용 채널만)                         ▼
┌─────────┴──────────┐                    claude.exe auth login|status   (CLAUDE_CONFIG_DIR)
│ preload (sandbox)  │                    node codex.js app-server       (CODEX_HOME)
│ window.aiUsage     │                    grok.exe login|agent stdio     (GROK_HOME)
└─────────┬──────────┘
┌─────────┴──────────────────────────┐
│ renderer ×2 (app://bundle, CSP 헤더) │  widget(?view=widget) · popup(?view=popup)
└────────────────────────────────────┘
```

---

## 3. 프로세스 모델

| 프로세스 | 수 | 권한 | 역할 |
|---|---|---|---|
| main | 1 | Node 전체 | 상태 소유, 파일, 자식 프로세스, 창·트레이, koffi FFI |
| renderer | 2(widget, popup) | `sandbox:true`, `contextIsolation:true`, `nodeIntegration:false` | DOM 표시만. 토큰·경로·원본 이메일을 받지 않는다 |
| preload | 창마다 1 | sandbox preload(CJS 번들, `require('electron')`만) | `window.aiUsage = { invoke, on }`. 채널 이름을 허용 목록으로 거른다 |
| CLI 자식 | 조회·로그인마다 | 부모 환경의 화이트리스트만 상속 | 단발 실행(`run`)은 종료까지, 상주형(`spawnLongLived`)은 JSON-RPC 대화 후 kill |

- 퓨즈 `runAsNode:false` 때문에 Electron 실행 파일을 Node로 쓸 수 없다. npm shim(codex)은 **시스템 node.exe + JS 엔트리**로 실행한다(`cli/resolve.ts`). node가 없으면 `node-not-found`로 표시한다.
- 자식 프로세스는 `src/main/cli/spawn.ts`만 만든다. ESLint `no-restricted-imports`가 그 밖의 `child_process` import를 막는다.

---

## 4. 데이터 폴더

| 경로 | 내용 | 비고 |
|---|---|---|
| `%APPDATA%\AIUsageWidgetV2\` (userData) | `settings.json`, `accounts.json`, `logs\main.log`(1MB×3 회전, 마스킹) | `app.setPath('userData')`를 ready 전에 명시. v1의 `ai-usage-taskbar-widget`과 분리 |
| `%LOCALAPPDATA%\AIUsageWidget\profiles\<provider>\<accountId>\` | 계정별 CLI 홈(CLI가 자격증명을 여기에 쓴다) | 로밍 폴더 밖. ACL은 사용자 프로필 기본값. `profileDirFor()`가 id 패턴·루트 이탈을 검사 |
| `%LOCALAPPDATA%\AIUsageWidget\bridge\claude\` | `<key16>.json`(브리지 레코드: five_hour/seven_day `used_percentage`·`resets_at`, model id/이름만), `<key16>.wrap.json`(설치 전 statusLine 원본 `{v, previous:{present, value}}`), `default-profile.json`(기본 프로필 연결 `{v, targetAccountId, installedAt, backupPath}`), `bin\aiuw-claude-bridge.cjs`·`.ps1`(settings.json이 가리키는 고정 복사본) | 토큰·cwd·session_id·transcript·cost 없음. `key16` = sha256(정규화한 CONFIG_DIR — 절대경로·역슬래시·끝 슬래시 제거·소문자, 기본 프로필이면 `'~/.claude default'`)의 앞 16자. 경로는 `ProviderDeps.bridgeRoot`에서만 만든다 |
| `%LOCALAPPDATA%\AIUsageWidget\cli-detect\codex\`, `tmp\claude-detect\` | `--version` 실행용 위젯 소유 CLI 홈 | 실제 `~/.codex`·`~/.claude`를 초기화하지 않기 위함 |
| `<resources>\resources\` | 트레이·공급자 아이콘, `claude-bridge\` 스크립트 | 개발: `<appPath>\resources`, 배포: `process.resourcesPath\resources`(`resolveResourcesDir`) |
| 설치 | `%LOCALAPPDATA%\Programs\AI Usage Widget\ai-usage-widget.exe` | NSIS oneClick per-user. exe 이름을 v1(`AI Usage Widget.exe`)과 다르게 해 프로세스를 구분 |

- `accounts.json`에 저장된 `profileDir`는 신뢰하지 않는다. 로드할 때 `profileDirFor(profilesRoot, provider, id)`로 다시 계산한다(셸 store 규칙).
- `--smoke` 또는 `--user-data-dir`로 실행하면 userData를 그 경로(없으면 임시 폴더)로, local 데이터 루트를 `<userData>\local`로 바꿔 실제 프로필을 건드리지 않는다.

---

## 5. 계약(Contracts)

모듈은 계약 파일을 고치지 않는다. 필요한 변경은 작업 보고서의 "계약 변경 요청"에 적고, 통합 단계에서 반영한다(§13).

### 5-1. `src/shared/types.ts`
- `ProviderId = 'claude'|'codex'|'grok'|'antigravity'`. `PROVIDER_TRAITS: Record<ProviderId, {maxAccounts:number|null, widgetLogin:boolean}>`는 main(계정 수 강제)과 렌더러(버튼 표시)가 함께 쓴다(DECISIONS 26.09.19 11:42).
- `Account { id, provider, label, enabled, order, profileDir(main 전용), createdAt }` / `AccountDTO { id, provider, label, enabled, order, emailMasked?, plan?, loginState }`. 변환은 반드시 `toAccountDTO()`(필드를 명시적으로 골라 새 필드가 새지 않게 함).
- `QuotaWindow { kind:'session'|'weekly'|'other', usedPercent:number|null, resetsAt:number|null(epoch ms), windowMinutes:number|null, label?, labelDetail?, disabled?: true }`. **모르는 값은 null이며 0으로 쓰지 않는다.** `label`(codex 버킷 id, antigravity 모델 그룹)은 팝업 상자 제목 아래에 텍스트로 표시해 같은 kind의 창을 구분한다(antigravity는 그룹 제목으로 묶는다). 위젯 막대에는 표시하지 않는다. `labelDetail`은 label에 대한 긴 표시 글(agy 그룹의 모델 목록, 160자 제한·제어/양방향 문자 제거)이며 팝업에만 쓴다. `disabled: true`는 제공자가 이 한도를 지금 끈 상태(agy 1.6.1: 주간 소진 시 5시간 버킷)라는 뜻으로, `usedPercent`는 항상 null이고 UI는 숫자 대신 `꺼짐`을 쓴다(main `sanitizeSnapshot`이 다시 강제, DECISIONS 26.12.20).
- `UsageSnapshot { accountId, provider, state, windows, plan?, resetCreditsAvailable?, extraUsage?, measuredAt, lastSuccessAt, errorCode?, source }`
  - `extraUsage { prepaidCents?, onDemandUsedCents?, onDemandCapCents?, credits?{balance:number|null, unlimited} }`(26.10.25): 포함 한도 밖 유료 사용량. Grok 금액은 USD 센트(grok-build `Cent`), Codex `credits`는 서버가 준 개수. 없는 필드 = 보고되지 않음(0 아님). main `sanitize.ts`가 음수·소수 센트·100만 달러 초과를 버린다. 조회 실패 시 마지막 값이 창과 함께 남는다(`applyFetchFailure`).
  - `state`: `ok` 측정 성공 / `stale` 오래됨 / `loading` 첫 조회 중 / `error` 실패(윈도우는 마지막 실측값일 수 있음) / `unavailable` 공급원이 수치를 주지 않음 / `logged-out` / `reset` 모든 창의 리셋 시각이 지남.
  - `source`: `'codex-app-server'|'claude-statusline'|'grok-acp'|'antigravity-cli-usage'`.
- `ErrorCode`(21종, 통합 때 `cli-unsupported-install` 추가 — CLI는 있으나 npm shim 등 실행기를 셸 없이 해석할 수 없음): 렌더러는 코드만 받아 i18n 문구로 바꾼다. 공급자 원문 오류는 UI로 가지 않는다.
- `LoginEvent`: `url` / `device-code {userCode, verificationUrl, expiresAt?}` / `needs-paste` / `progress {stage}` / `success {emailMasked?, plan?}` / `error {code}`. IPC에서는 `LoginEventMessage { sessionId, accountId, at, event }`.
- `ThemeTokens { scheme, taskbarScheme, highContrast, accent('#rrggbb'), reducedTransparency, effectiveMaterial }`.
- `AppStateSnapshot { locale, settings, accounts, usage, refresh, theme, cli, modelNotices, modelNewsHealth, effectivePlacementMode, grokBotAuto? }` — 렌더러가 받는 유일한 상태. `modelNotices`는 제조사별 활성 새 모델 알림, `modelNewsHealth {checkedAt, sources, failing[]}`는 마지막 조회 결과(§17). `grokBotAuto`는 Grok Bot 주간 사용률·리셋 시각·조회 상태만 담고 로그인 비밀은 담지 않는다. `effectivePlacementMode`는 실제 적용된 배치(docked가 좌우·자동 숨김 작업 표시줄에서 floating으로 폴백하면 floating, 배치 전 null).

### 5-2. `src/shared/settings.ts`
v1 키(SPEC §1-2) 중 의미가 남은 것 + v2 추가. mock 관련 키는 없다.

| 키 | 기본 | 허용 | 비고 |
|---|---|---|---|
| `theme` | `windows` | `windows`,`1a`~`1d` | `windows`가 새 기본 |
| `iconStyle` | `color` | `color`,`monochrome` | |
| `alignment` | `right` | `right`,`left` | |
| `offsetPx` | 20 | 정수 0~350 | |
| `verticalOffsetPx` | 0 | 정수 -40~40 | v1은 UI·범위 없음(V1-38) |
| `refreshIntervalSec` | 60 | 15/30/60/120/300 | NaN 등은 거부(V1-20) |
| `alphaPercent` | 85 | 정수 10~100 | 문구를 "카드 배경 불투명도"로 정정(V1-35) |
| `showWeeklyLimit` | true | bool | UI 노출(V1-38) |
| `colorByUsage` | true | bool | |
| `showCardBackground` | true | bool | 기본값 단일 정의(V1-41). v1의 'floating 선택 시 강제 켜기'는 이식하지 않는다(숨은 강제 규칙 없음, DECISIONS 04:06) |
| `showUsedPercent` | false | bool | |
| `placementMode` | `docked` | `docked`,`floating` | |
| `alwaysOnTop` | true | bool | |
| `openAtLogin` | **false** | bool | v1 기본 ON 동의 없음(V1-14) |
| `material` | `none` | `none`,`mica`,`acrylic` | |
| `language` | `auto` | `auto`,`ko`,`en` | `auto`: OS 로케일이 `ko*`면 ko, 아니면 en |
| `grokBotUsedPercent` | null | null 또는 정수 0~100 | 자동 조회 실패 시 별도 Grok Bot 주간 사용률의 수동 기록. xAI Grok CLI 값과 구분(26.09.30 결정) |
| `grokBotRecordedAt` | null | null 또는 epoch ms | 사용자 기록 시 main이 채운다. 렌더러의 직접 변경은 거부 |
| `grokBotResetAt` | null | null 또는 epoch ms | grok.com Usage "Weekly Grok Bot Limit"의 `Resets …` 일시를 사용자가 `datetime-local`(로컬 시각)로 옮긴 다음 주간 리셋 시각(선택, 앱의 "N일 후"는 일 단위 올림이라 쓰지 않음, 26.09.30 사용자 화면 확인). main은 지금−1분~지금+8일 밖을 거부. 사용률만 새로 기록할 때 이미 지난 리셋은 지우고, 사용률을 지우면 함께 지운다. 기록 시각 이후·8일 이내일 때만 유효하며 지나면 카드가 `reset` 상태(숫자 숨김·재입력 안내) (26.09.30) |
| `grokBotOnDemandSpentCents` | null | null 또는 정수 0~100,000,000 | Cursor가 청구하는 Grok Bot On-demand 사용액(센트, 선택). Cursor 청구 화면의 값(앱 "사용량 및 청구"에는 월 한도가 "없음"일 때 사용액 행이 없음, 26.09.30 화면). 사용률과 함께 기록되므로 사용률이 최신(fresh·stale)일 때만 표시 |
| `grokBotOnDemandLimitCents` | null | null 또는 정수 0~100,000,000 | Grok Bot On-demand 월 한도(센트, 선택). 앱의 "없음" = 0 → 주간 한도 도달 시 "리셋까지 멈춤", 0보다 크면 "추가 크레딧 → On-demand 청구", null이면 둘 다 가능하다고 표시(`grokBotSpillKey`) |

- `parseSettingsPatch(input)`: 알 수 없는 키·잘못된 값이 하나라도 있으면 전체 거부. 빈 patch도 거부.
- `normalizeSettings(raw)`: 디스크 값 로드용. 기본값에서 시작해 유효한 키만 덮는다. 절대 throw하지 않는다.
- `applySettingsPatch(base, patch)`: 병합만 한다(숨은 강제 규칙 없음).

### 5-3. `src/shared/ipc.ts`
모든 invoke는 `IpcResult<T> = {ok:true,value} | {ok:false,error:{code:IpcErrorCode, detail?:ErrorCode}}`로 끝난다. 예외는 브리지를 건너지 않는다.

| 채널(renderer→main) | 요청 | 응답 | 검증 규칙 |
|---|---|---|---|
| `app:get-state` | null | `AppStateSnapshot` | |
| `app:renderer-ready` | `{view, rendered, cspEnforced}` | null | 스모크 판정용 |
| `settings:get` | null | `Settings` | |
| `settings:update` | `{patch}` | `Settings` | `parseSettingsPatch` |
| `accounts:list` | null | `AccountDTO[]` | |
| `accounts:add` | `{provider, label}` | `AccountDTO` | provider 열거형, label 1~64자·제어/양방향 문자 제거 |
| `accounts:remove` | `{accountId}` | null | id `^[A-Za-z0-9_-]{1,64}$` |
| `accounts:rename` | `{accountId, label}` | `AccountDTO` | |
| `accounts:toggle` | `{accountId, enabled}` | `AccountDTO` | |
| `accounts:reorder` | `{accountId, direction:'up'|'down'}` | `AccountDTO[]` | |
| `login:start` | `{accountId}` | `{sessionId}` | |
| `login:cancel` | `{sessionId}` | null | |
| `login:submit-paste` | `{sessionId, text}` | null | 1~4096자, 줄바꿈 금지, 앞뒤 공백 제거 |
| `usage:refresh-now` | `{accountId:string|null}` 또는 null | null | null = 활성 계정 전체 |
| `shell:open-external` | `{kind:'link', key}` 또는 `{kind:'login', sessionId, url}` | null | key 열거형. login은 https·자격정보 없는 URL·2048자 이하. **main은 그 URL이 해당 세션이 방출한 URL인지 다시 확인한다** |
| `window:toggle-popup` | null | null | |
| `window:show-popup` | `{tab:PopupTab|null}` | null | 빈 상태 클릭 시 `accounts` 탭(V1-35·43) |
| `window:hide-popup` | null | null | |
| `window:set-popup-lock` | `{locked}` | null | 설정 조작 중에만 잠금(V1-09) |
| `window:resize-widget` | `{width, height}` | null | 유한 양수. main이 `clampWidgetSize`(32~3840 × 24~120)로 제한(V1-20). 배치가 다시 모니터 안으로 제한하고, 잘릴 때도 새로고침 버튼은 보인다 |
| `window:preview-placement` | `{patch:{offsetPx?, verticalOffsetPx?}|null}` | null | 두 키만 허용(`parseSettingsPatch`). 저장하지 않고 위젯 위치만 바꾼다. 설정 저장 시 해제, `null`이면 저장값으로 복귀(V1-12) |
| `cli:redetect` | `{provider:ProviderId|null}` | null | 사용자가 요청한 CLI 재탐지(설치 후 '다시 감지'). 탐지 중 `cli[provider].state`는 `unknown` |
| `claude-bridge:status` | null | `ClaudeBridgeStatus` | |
| `claude-bridge:install-default` | `{accountId}` | `ClaudeBridgeStatus` | 첫 설치는 사용자 확인 대화 후에만 호출. 이미 설치된 브리지의 기록 대상 변경은 브리지 카드 [이 계정으로 기록 받기] 버튼으로 바로 호출(명령이 같으면 settings.json 불변·백업 없음, DECISIONS 26.11.28 08:30) |
| `claude-bridge:uninstall-default` | null | `ClaudeBridgeStatus` | |

| 이벤트(main→renderer) | 페이로드 |
|---|---|
| `state:changed` | `AppStateSnapshot` |
| `theme:changed` | `ThemeTokens` |
| `login:event` | `LoginEventMessage` |
| `popup:show` | `{tab: PopupTab|null}` — main이 팝업을 **표시할 때마다**(토글·트레이·첫 실행·`window:show-popup {tab}`) 팝업 창에만 보낸다. `tab`이 있으면 그 탭, `null`이면 현재 탭(계정 0개면 계정 탭). 두 창이 backgroundThrottling:false라 visibilitychange가 오지 않으므로 표시 처리(입장 애니메이션·계정 탭 갱신)는 이 이벤트로만 한다 |

- `IpcErrorCode`: `invalid-request` `forbidden-sender` `not-found` `conflict` `busy` `not-implemented` `internal`.
- 뷰 제한(`ipc/handlers.ts`): 상태를 바꾸는 채널(`settings:update`, `accounts:add·remove·rename·toggle·reorder`, `login:*`, `shell:open-external`, `window:hide-popup·set-popup-lock·preview-placement`, `cli:redetect`, `claude-bridge:install-default·uninstall-default`)은 팝업 뷰만, `window:resize-widget`은 위젯 뷰만 허용. 나머지(상태 읽기·새로고침·팝업 열기·브리지 상태)는 두 뷰 모두(DECISIONS 26.09.15 04:49).
- 발신자 검증(`ipc/dispatch.ts`): 최상위 프레임 URL이 `app://bundle/…`(개발 시 dev server origin)일 때만 처리한다. 하위 프레임은 거부.
- `EXTERNAL_LINK_KEYS`(설치 안내 `claude-cli-install` `codex-cli-install` `grok-cli-install` `antigravity-cli-install`, 사용량 화면 `codex-usage` `grok-bot-usage`(Cursor Spending) `grok-usage`(grok.com Settings → Usage, 26.09.30 사용자 화면의 주소))의 실제 URL 표는 셸이 main에 두며(`src/main/platform/links.ts`), 공식 문서나 사용자 화면에서 확인한 https 주소만 넣는다. 설치 안내 키는 DECISIONS 26.09.19 11:20에 확정. 같은 파일의 `EXTERNAL_LINK_HOSTS`가 키별 허용 호스트이고 `links.test.ts`가 https·호스트·자격증명/포트/프래그먼트 없음을 강제한다(antigravity 주소는 CLI 탭을 고르는 쿼리를 쓴다). 표에 없는 키는 `not-found`.

### 5-4. `src/shared/i18n/`
- `ko.ts`가 키 집합의 원본, `en.ts`는 `Record<keyof typeof ko, string>`이라 키가 어긋나면 typecheck가 실패한다. 테스트가 키 집합·자리표시자 일치·빈 문구 0건을 확인한다.
- `t(locale, key, params)` / `createTranslator(locale)`. main(트레이)과 렌더러가 같은 사전을 쓰고, 로케일은 main이 정해 스냅샷으로 보낸다(V1-34). 렌더러는 `state.locale`을 따르고 `navigator.language`는 폴백으로만 쓴다.
- 사전 밖 허용 항목: 상대 시각은 `Intl.RelativeTimeFormat(locale)`로 만든다(사전 키 없음). 위젯 상태 표식(`···` `!` `—` `⊘` `↺`)과 행 태그(`5H` `WK`, 기타 창 `30m`/`1H`/`1D`)는 v1 전례대로 번역하지 않는 기호 상수다. 그 밖의 사용자 문구는 모두 사전을 거친다.
- 유니온→키 표(`ERROR_MESSAGE_KEYS`, `USAGE_STATE_KEYS`, `LOGIN_STATE_KEYS`, `LOGIN_STAGE_KEYS`, `PROVIDER_NAME_KEYS`, `USAGE_SOURCE_KEYS`, `THEME_KEYS`, `MATERIAL_KEYS`, `LANGUAGE_KEYS`, `REFRESH_INTERVAL_KEYS`)는 `Record<Union, MessageKey>`라 새 코드에 문구가 없으면 typecheck가 실패한다.
- v1 86키 대비 변경(§14).

### 5-5. `src/shared/usage.ts`, `validate.ts`, `mask.ts`
- `classifyWindowKind(minutes)`: 300→session, 10080→weekly, 그 외 other. `normalizePercent`(비수치→null, 0~100 clamp), `epochSecondsToMs`.
- `deriveDisplayState(snapshot, now, intervalSec)`: 측정 상태에만 시간 규칙 적용. 모든 창 리셋 경과→`reset`, `max(5분, 주기×3)` 초과→`stale`.
- `applyFetchFailure(prev, failed)`: 실패해도 마지막 실측 창·측정 시각·플랜을 유지(DECISIONS 01:36).
- `createEmptySnapshot`, `formatCountdown`(v1 `j()` 형식), `usageLevel`(≥85 critical, ≥60 warn), `displayPercent`.
- `maskEmail`, `maskSecrets`(JWT·Bearer·sk-/xai- 키·`code=` 등 key=value·이메일·40자 이상 불투명 문자열), `redact`(민감 키 `[redacted]`, 이메일 키 마스킹).

### 5-6. `src/main/providers/types.ts`, `registry.ts`
```ts
interface ProviderAdapter {
  readonly id: ProviderId;
  readonly loginUrlHosts: readonly string[];          // shell:open-external 허용 호스트(하위 도메인 포함). 빈 배열 = 열지 않음
  detectCli(signal?): Promise<CliInfo>;               // {found, path?, version?, errorCode?}
  ensureProfileDir(account): Promise<void>;           // 멱등
  startLogin(account, emit, signal): Promise<void>;   // success 또는 error를 emit한 뒤 resolve
  submitPaste?(account, text): Promise<void>;
  getIdentity(account, signal): Promise<ProviderIdentity>; // {loggedIn, emailMasked?, plan?}
  fetchUsage(account, signal): Promise<UsageSnapshot>;     // 예상 가능한 실패는 snapshot으로 반환
  removeProfile(account): Promise<void>;              // profilesRoot 밖이면 거부
}
interface ClaudeProviderAdapter extends ProviderAdapter { id:'claude'; bridge: ClaudeBridgeController }
```
- `ProviderDeps { logger, now, appVersion, localDataRoot, profilesRoot, bridgeRoot, resourcesDir, homeDir, env }` — 테스트는 임시 폴더를 주입한다. 모든 경로는 주입값에서만 만든다(`os.homedir()` 직접 호출 금지).
- `ProviderError(code)`는 프로그래머 오류나 내부 전달용이다. UI로 가는 실패는 snapshot의 `errorCode`다.
- `getIdentity`: `loggedIn:false`는 **확정된 미로그인**에만 쓴다. 판단 불가(타임아웃·CLI 없음·네트워크)면 `ProviderError(code)`로 reject하고, 셸은 이를 loginState `unknown`으로 표시한다(`logged-out` 아님).
- `loginUrlHosts`(통합 시 확정): claude `claude.com`·`claude.ai`(경로는 어댑터가 정확히 검사), codex `openai.com`(문서 예시 `auth.openai.com/codex/device`, T1에서 확인), grok `x.ai`·`grok.com`.
- `registry.ts`는 `providers/<id>/index.ts`의 `create<Id>Adapter`를 import한다(통합 완료, 실제 어댑터). 팩토리는 테스트용 두 번째 인수를 가질 수 있다(`ProviderFactory`와 호환). `placeholder.ts`는 테스트와 미래 공급자용으로만 남는다.

### 5-7. `src/main/cli/` (완전 구현, 테스트 포함)
| API | 동작 |
|---|---|
| `buildChildEnv(parent, {allow, remove?, set?})` | 대소문자 무시 화이트리스트 → remove → set 순. `BASE_ENV_ALLOW`는 Windows 기본 변수만(자격증명 변수 없음) |
| `run(cmd, args, {env, cwd?, timeoutMs, signal?, stdin?, maxOutputBytes?})` | `shell:false`, `windowsHide:true`. 종료·타임아웃·중단 시 resolve, 실행 실패만 `SpawnError('cli-not-found'|'spawn-failed'|'invalid-command')`로 reject. `.cmd/.bat/.ps1`·상대 경로·NUL 인수 거부. stdin EPIPE 무시(V1-19) |
| `spawnLongLived(cmd, args, opts)` | spawn 이벤트 후 핸들 반환: `writeLine/writeJson`, `onStdoutLine/onStderrLine`(UTF-8 안전 줄 분할, 1MiB 상한), `closeStdin`, `exited`(reject 안 함), `kill()`. `timeoutMs`는 전체 수명 상한 |
| `killProcessTree(pid)` | Windows `%SystemRoot%\System32\taskkill.exe /PID n /T /F`(spawn 헬퍼 자체 경유), 실패 시 `process.kill` |
| `resolveCommand(nameOrPath)` | PATH+PATHEXT 탐색(`where` 미사용). `.exe` 직접, npm `.cmd` shim은 파싱해 `node.exe + <shim폴더 내부 JS 엔트리>`(shim 옆 node.exe 우선). 버전 관리자가 만든 단순 `call "<절대경로 cmd/bat/exe>" %*` 연결은 최대 4단계만 따라간다(순환·추가 명령·환경변수 확장 거부). `.ps1`/폴더 밖 JS 엔트리는 `unsupported-shim` |
| `createJsonRpcClient(transport, {dialect, defaultTimeoutMs})` | `dialect:'codex'`는 `"jsonrpc"` 필드 생략, `'jsonrpc2'`는 포함. id 매칭, 요청별 타임아웃·AbortSignal, 알림 구독, 서버→클라이언트 요청 핸들러(미등록은 -32601), 전송 종료 시 대기 요청 전부 reject. JSON이 아닌 줄은 무시 |
| `stripAnsi`, `createLineSplitter` | CSI·OSC 8 제거(Claude 출력), CRLF·UTF-8 경계 처리 |

### 5-8. `src/main/log.ts`, `src/main/paths.ts`
- `createLogger({sinks, minLevel, scope})`, `logger.child(scope)`, `createFileSink(path,{maxBytes,keep})`, `createConsoleSink`, `nullLogger`. 메시지와 data는 **항상** `maskSecrets`/`redact`를 거친다. Error는 name·message·code만 남긴다.
- `USER_DATA_DIR_NAME='AIUsageWidgetV2'`, `resolveLocalDataRoot(env, override?)`, `profilesRootFor`, `bridgeRootFor`, `profileDirFor`, `isPathInside`(Windows 대소문자 무시, 형제 접두어 구분), `resolveResourcesDir`.

---

## 6. 상태·새로고침 모델

1. 앱 시작: store 로드 → 계정마다 `ensureProfileDir` → `detectCli`(공급자당 1회, `cli` 상태 `unknown→found|missing`, V1-37) → 활성 계정 `getIdentity` → 첫 `fetchUsage`(state `loading`).
2. 주기 조회: `settings.refreshIntervalSec`. 계정별 병렬(공급자당 동시 1개), 계정 하나가 끝날 때마다 스냅샷을 합쳐 `state:changed` **1회** 브로드캐스트(V1-16·39).
3. 수동 새로고침(위젯 버튼·트레이·팝업): 같은 계정이 조회 중이면 합류하고 새로 띄우지 않는다. 연타는 계정당 최소 5초 간격. 진행 중에는 `refresh.inFlight=true`, `refresh.accountIds`에 계정이 들어가 위젯 버튼이 회전한다(V1-23).
4. 실패: `applyFetchFailure`로 마지막 실측값 유지 + `errorCode`. 단 직전 상태가 `ok`이고 마지막 성공이 `staleAfterMs` 안이며 코드가 일시 오류(`timeout`·`network`·`provider-error`·`rate-limited`)면 직전 스냅숏을 그대로 둔다(`keepsReadingThroughBlip`, 경고 표시 없음, 수치·측정 시각은 실제 마지막 측정 그대로, DECISIONS 26.09.30 16:50). 실패가 길어지면 stale 표시와 그 다음 실패의 `error`가 이어받는다. 백오프 `min(30초·2^(n-1), 15분)` + 지터, `rate-limited`는 최소 5분. 성공하면 초기화(V1-11).
5. 표시: 렌더러는 `deriveDisplayState`로 `stale`/`reset`을 계산하고, `usedPercent:null`은 "미확인"으로 표시한다(0% 금지).
6. 절전 복귀(`powerMonitor` resume)·디스플레이 변경 시 즉시 1회 조회·재배치.

---

## 7. 공급자 흐름(확정안)

공통 규칙
- 자식 환경 = `BASE_ENV_ALLOW` + 공급자 HOME 변수 set + 자격증명 계열 변수 remove. 부모의 사용자 설정 폴더(`~/.claude`, `~/.codex`, `~/.grok`)는 절대 계정 폴더로 쓰지 않는다.
- 위젯 코드는 CLI 자격증명 파일(`.credentials.json`, `auth.json`)을 **읽지도 쓰지도 않는다.** 공급자 HTTP API를 사용자 토큰으로 직접 부르지 않는다. 사칭 헤더·client ID 없음.
- 로그인 이벤트의 URL·코드는 렌더러에 보여 주되 로그에는 남기지 않는다(`userCode`는 redact 키).
- 모든 호출에 타임아웃. 로그인 전체 10분. 셸 스케줄러는 계정 조회 1회(`getIdentity` + `fetchUsage`가 같은 슬롯에서 연달아 실행)에 130초 AbortSignal을 건다(어댑터 예산 합: codex identity 세션 50초 + usage 세션 70초, DECISIONS 04:49·26.09.30 16:50). 어댑터 내부 제한: codex init 30초·rpc 10초·`account/rateLimits/read` 20초, grok init 30초·요청 20초·수명 60초, claude auth status 30초·`--version` 15초. 실측 시간이 나오면 조정한다.
- 자동 조회 간격 = max(설정 `refreshIntervalSec`, `PROVIDER_TRAITS[provider].minRefreshSec`) × 배터리 배수. 최소값: claude 15초(로컬 브리지 파일만 읽음), codex·grok 60초, antigravity 120초(`agy` 1회 7~9초). 수동 새로고침은 이 하한과 무관하게 즉시 조회한다. 설정 탭 `refreshIntervalHint`가 같은 상수로 안내한다(DECISIONS 26.09.20 10:54).
- 실측(T1·T2·T4) 전 추정으로 확정할 수 없는 응답 필드는 알 수 없는 필드를 허용하는 파서로 처리하고, 파서 테스트에 근거(스키마 파일·문서 경로)를 주석 1줄로 남긴다.

### 7-1. Claude (`providers/claude`, `resources/claude-bridge`) — DECISIONS 02:23
| 단계 | 방법 |
|---|---|
| CLI 탐지 | `resolveCommand('claude')`(예: `%USERPROFILE%\.local\bin\claude.exe`) + `claude --version` |
| env remove | `ANTHROPIC_API_KEY` `ANTHROPIC_AUTH_TOKEN` `CLAUDE_CODE_OAUTH_TOKEN` `CLAUDE_CODE_USE_BEDROCK` `CLAUDE_CODE_USE_VERTEX` `CLAUDE_CODE_USE_FOUNDRY` `ANTHROPIC_PROFILE` `ANTHROPIC_FEDERATION_RULE_ID` `ANTHROPIC_ORGANIZATION_ID` `AWS_BEARER_TOKEN_BEDROCK` `ANTHROPIC_CUSTOM_HEADERS` (RESEARCH 3-1) |
| env set | `CLAUDE_CONFIG_DIR=<profileDir>` |
| 로그인 | `spawnLongLived(claude, ['auth','login','--claudeai'])`. stdout을 `stripAnsi`(OSC 8 포함) 후 URL을 찾으면 `url`. claude.exe 2.1.270은 `Paste code here if prompted > `를 **줄바꿈 없이** URL 줄 직후 같은 콜백에서 출력하므로, 줄 단위 API로는 프롬프트를 볼 수 없어 URL 줄을 받는 즉시 `needs-paste`를 낸다(CLI가 순서를 바꾸면 조정, T2). `submitPaste`는 `^[A-Za-z0-9._~+/=-]{1,2048}#[A-Za-z0-9._~+/=-]{1,2048}$`만 stdin에 한 줄로 쓴다(틀리면 `parse-error`, 쓰지 않음). `Login successful.`(프롬프트와 같은 줄에 붙어 나오는 경우 포함) + exit 0 → `auth status` 확인 후 `success`. `#` 없는 입력은 끝나지 않으므로 타임아웃·kill 필수. `--console`은 노출하지 않는다. 허용 URL은 `https://claude.com/cai/oauth/authorize`(CLAUDE_AI_AUTHORIZE_URL)와 구버전용 `https://claude.ai/oauth/authorize` 두 개, 경로 정확히 일치·포트/자격정보 거부, 목록 밖 URL이면 kill + `protocol-error`. CLI가 브라우저를 스스로 연다('Opening browser to sign in…'); 렌더러 '브라우저에서 열기'는 대체 수단 |
| 계정 표시 | `claude auth status --json`(미로그인 exit 1 → `logged-out`). 이 명령은 위젯 폴더에 `.claude.json`·`backups/`를 만든다(위젯 폴더라 허용). 이메일은 adapter 안에서 `maskEmail` |
| 수치 | statusline 브리지: 계정 폴더 `settings.json`의 `statusLine.command`가 Claude Code의 stdin JSON에서 `rate_limits`만 뽑아 `bridgeRoot\claude\<key16>.json`에 원자적으로 쓴다(ensureProfileDir에서 멱등 설치). `fetchUsage`는 그 파일만 읽는다(5시간·7일 `used_percentage`, `resets_at` epoch 초→ms). 레코드 없음 → `unavailable`+`bridge-no-data`, 깨짐 → `error`+`parse-error`, 5분보다 오래됨 → `stale`. **리셋 시각이 지난 창은 `usedPercent:null`**(0%나 이전 값으로 표시하지 않음), 모든 창이 지나면 `reset`. 미래 기록 시각·31일 초과 리셋은 무시, 퍼센트 0~100 clamp. 계정이 기본 프로필 대상이면 자기 레코드와 기본 프로필 레코드 중 창마다 최신 값. 로그아웃은 감지하지 않는다(셸이 `getIdentity`로 반영). 병합: 창이 들어오면 교체, `rate_limits`는 있는데 창이 빠지면 이전 창이 이미 리셋된 경우에만 유지, `rate_limits` 자체가 없으면 이전 창 유지 |
| 브리지 실행기(확정) | **node**(설치 시점 `resolveCommand('node')`), 없으면 PowerShell 5.1. 실측 기동 node 약 260ms / PowerShell 약 850ms, `runAsNode:false`라 위젯 exe 불가(DECISIONS 04:06). 명령 형식: node `node '<bin/aiuw-claude-bridge.cjs>' --key <k> --out '<dir>'`, PowerShell `powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File '<bin/aiuw-claude-bridge.ps1>' -Key <k> -Out '<dir>'`. 작은따옴표·슬래시 경로라 Git Bash·PowerShell 모두 동일 해석, 경로에 `'`·제어문자가 있으면 설치 거부. 감싼 원래 명령은 Claude Code 셸 선택을 흉내 내 실행(CLAUDE_CODE_GIT_BASH_PATH → PATH git의 bash → Program Files\Git\bin\bash.exe → powershell -EncodedCommand), 30초 타임아웃(초과 시 `taskkill /PID <pid> /T /F`로 셸과 자식 트리 종료), stdout·종료코드 그대로 전달 |
| 기본 프로필 브리지 | 사용자가 평소 `~/.claude`로 일하면 위젯 폴더에는 기록이 생기지 않는다(RESEARCH 3-1 추론). `bridge.installDefault(target)`는 사용자 확인 후, 브리지가 statusLine을 처음 차지할 때 `settings.json.aiuw-backup-<UTC타임스탬프>[-n]`로 백업하고(제거할 때도 백업, 최근 3개만 유지, 이미 설치된 명령을 고칠 때는 백업 없음) 기존 `statusLine` 객체(padding 등 유지)를 감싸 sidecar에 원본을 남긴 채 설치, 기록을 `target` 계정에 연결한다. JSON 객체가 아니면 쓰지도 백업하지도 않고 `parse-error`. `uninstallDefault`는 원본 객체를 복원(없었으면 키 삭제)하고, 사용자가 이미 다른 statusLine으로 바꿨으면 손대지 않는다. 기본 프로필 경로는 env `CLAUDE_CONFIG_DIR`가 위젯 profiles 밖의 절대경로일 때만 그 경로, 아니면 `<homeDir>\.claude`. 키는 두 경우 모두 해석된 폴더 경로의 해시다. 이미 설치된 명령의 `--key`/`-Key`로 sidecar를 찾아 원본을 이어받고(다른 키로 설치돼 있어도 '설치됨'으로 표시하고 제거 가능), sidecar가 있는데 읽을 수 없으면 설치·제거를 거부한다(`parse-error`). bin 복사 전에 스크립트 SHA-256을 빌드 상수 `__AIUW_BRIDGE_SHA256__`(main 번들, asar 무결성 범위)과 대조하고 다르면 거부(`internal`). 앱 제거기는 settings.json을 되돌리지 않으므로 브리지 카드와 설치 확인 문구에 '삭제 전 [기본 프로필에서 제거]'와 백업 위치를 표시한다(DECISIONS 04:49). 재직렬화라 한 줄 배열이 펼쳐지는 등 서식은 바뀔 수 있고 BOM은 제거된다(백업으로 대응). 대상 계정을 지워도 `targetAccountId`는 남는다. 계정 탭 브리지 카드는 설치돼 있는데 대상이 현재 Claude 계정 목록에 없으면 "기록을 받을 계정이 없습니다" 경고와 [이 계정으로 기록 받기]를, 계정이 2개 이상이면 선택 상자와 같은 버튼(다른 계정을 고를 때만 활성)을 보인다. 위젯은 기본 프로필의 신원을 모르므로 자동 재지정은 하지 않는다(DECISIONS 26.11.28 08:30). 테스트는 `homeDir`에 임시 폴더를 주입하고 실제 `~/.claude`를 절대 건드리지 않는다 |
| 금지 | `/api/oauth/usage` 호출, `anthropic-ratelimit-*` 헤더 조회, PTY `/usage` 스크래핑, `setup-token` |
| 미결(실측) | `claude -p`에서 statusline 실행 여부·trust 수락 필요 여부(T3), 줄바꿈 없는 프롬프트 직접 감지(`LongLivedProcess.onStdoutChunk`, T2 후 결정) |

### 7-2. Codex (`providers/codex`) — DECISIONS 02:23
| 단계 | 방법 |
|---|---|
| CLI 탐지 | `resolveCommand('codex')` → npm shim이면 `node.exe + …\@openai\codex\bin\codex.js`; 버전 변경 후 PATH shim이 다른 Codex 설치 폴더의 `.cmd`로 전달하면 그 대상을 다시 해석. `--version` |
| 폴더 | `CODEX_HOME` 폴더를 **spawn 전에 생성**(keyring 키가 canonicalize 경로 해시라서, RESEARCH 3-2) |
| env | set `CODEX_HOME=<profileDir>`, remove `OPENAI_API_KEY` `CODEX_API_KEY` 계열 |
| 연결 | `spawnLongLived(codex, ['app-server'])` + `createJsonRpcClient(dialect:'codex')` → `initialize {clientInfo:{name:'ai-usage-widget', version}}`(`experimentalApi` 없음) → 응답의 `codexHome`이 `profileDir`와 같은지 검증(다르면 `protocol-error`로 중단) → `initialized` 알림. 제한 init 30초 / rpc 10초 / `account/rateLimits/read`만 20초(26.09.28 이 호출만 10초를 34회 넘김, 같은 프로세스의 initialize·account/read는 0.1초). 실패 로그에 `phase`(start·account·rateLimits)와 `elapsedMs` |
| 로그인 | `account/login/start {type:'chatgptDeviceCode'}` → `{loginId, userCode, verificationUrl}` → `device-code` 이벤트 → `account/login/completed` 알림 대기 → `account/read`로 email(마스킹)·planType → `success`. device code가 계정 설정에서 꺼져 있으면 `device-auth-disabled` |
| 수치 | `account/rateLimits/read` → `rateLimitsByLimitId` 각 버킷의 primary/secondary `{usedPercent, windowDurationMins, resetsAt(초)}` → `QuotaWindow`(kind는 분 단위로 분류, 버킷 id는 `label`). 결과를 받으면 프로세스 종료. `planType`은 모르는 값도 허용 |
| 금지 | `chatgptAuthTokens`, `apiKey`, 초기화권 자동 소비, `account/sendAddCreditsNudgeEmail`, `logout`, `~/.codex`·Orca 폴더 공유, `wham/usage` 직접 호출 |
| 초기화권(26.09.26) | 평소 `account/rateLimits/read {excludeResetCreditDetails:true}`의 `rateLimitResetCredits.availableCount`만 읽고 사용량 카드에 표시한다(구매형 credits와 구분). Codex 카드의 초기화권 줄은 수량이 0개거나 미확인이어도 보이되, 사용 버튼은 정상·최신 조회에서 1개 이상일 때만 보인다. 사용 버튼을 누르면 같은 격리 CODEX_HOME의 상세 내역·backend `accountId`·유효한 `codexRateLimits` 권리를 확인하고 Windows 기본 취소 확인창에 계정·만료·5시간/주간 한도 갱신 영향을 표시한다. 승인 후 동일 계정·권리 재조회가 일치할 때만 공식 `account/rateLimitResetCredit/consume`에 UUID idempotencyKey와 creditId를 전송한다. 자동 사용·불확실한 결과의 자동 재시도는 없다. 상세·계정 식별자가 없으면 소비를 막고 공식 사용량 페이지를 제공한다. |
| 확인된 스키마(codex-cli 0.154.0, 빈 CODEX_HOME) | `account/read`는 params 필수(`{}` 전송). 미인증 `rateLimits/read` → -32600 'codex account authentication required…'. `rateLimitsByLimitId`는 nullable이라 없으면 단일 `rateLimits` 사용. `account/login/cancel {loginId}` → `{status: canceled|notFound}`(중단·타임아웃 시 호출). `--version`도 CODEX_HOME을 초기화하므로 `<localDataRoot>\cli-detect\codex`에서 실행. shim 해석 불가는 `cli-unsupported-install` |
| 실측(T1, 26.09.20, codex 0.155.1, plan pro) | `account/rateLimits/read` = 버킷 `codex` 하나, `primary{usedPercent, windowDurationMins:10080, resetsAt(초)}`, **`secondary:null`**(5시간 창 없음 → 위젯은 주간 한 줄), `credits{hasCredits,unlimited,balance:'0'}`, 추가 필드 `ordinaryUsageAllowed`·`normalModelSlug`·`individualLimit`·`spendControlReached`·`rateLimitUpsell`·`accountId`(무시). 조회 약 1초. 로그인: `startLogin`은 세션을 열기 전에 같은 계정의 진행 중 작업을 중단하고 그 app-server 종료를 기다린다(`quiesce`) — 새 CODEX_HOME을 두 프로세스가 동시에 초기화하면 `protocol-error`(DECISIONS 26.09.20 10:51) |
| 미결 | verificationUrl 호스트(실계정 로그인은 성공했으나 호스트 기록 없음), 2번째 시도 `login-failed`의 원인, 조회가 auth.json을 다시 쓰는지, device-auth-disabled·login-expired·rate-limited·network 판정 문구(정규식 추정). credits·한도 도달 차단(`rateLimitReachedType`) 표시는 T1 후 계약 필드 추가 여부 결정. libuv가 HOMEDRIVE·HOMEPATH·USERNAME 등을 자식에 자동으로 다시 넣는다(자격증명 아님) |

### 7-3. Grok (`providers/grok`) — DECISIONS 02:23
| 단계 | 방법 |
|---|---|
| CLI 탐지 | `resolveCommand('grok')`, PATH에 없으면 `<homeDir>\.grok\bin\grok.exe` 후보. `--version` |
| env | set `GROK_HOME=<profileDir>`, remove `XAI_API_KEY` 계열. leader 모드는 켜지 않는다 |
| 로그인 | `grok login --device-auth`를 상주 실행해 출력의 URL·코드를 `device-code`로 방출, 폴링 완료(exit 0) → `success` |
| 수치 | `spawnLongLived(grok, ['agent','--no-leader','stdio'])` + `dialect:'jsonrpc2'`(ACP) → `initialize {protocolVersion:1}` → **`_x.ai/billing`**(ACP는 확장 메서드 앞에 `_`를 붙인다. 접두어 없는 `x.ai/billing`은 -32601, 그때만 한 번 더 시도) → 주간 창은 `currentPeriod.type`이 주간일 때 `creditUsagePercent` + `currentPeriod.end`, 그 외 `used/monthlyLimit`로 `other` 창(label `monthly`). 5시간 창은 없다. **100%를 차단으로 표시하지 않는다**(on-demand·선불 크레딧, 파서의 `overageAvailable`은 T4 후 계약 필드 추가 여부 결정). 두 메서드 모두 -32601이면 `unavailable`+`quota-unavailable`, -32000 'Authentication required' → `logged-out`. `getIdentity`는 billing 결과로 로그인 여부를 판단하고 판단 불가면 `ProviderError`; 같은 계정의 identity·usage가 15초 안에 이어지면 결과를 한 번만 조회해 공유 |
| ACP 규칙 | 세션·프롬프트를 만들지 않는다(쿼터 소모 금지). 호출은 `initialize`와 billing뿐, 끝나면 항상 프로세스 종료. 서버→클라이언트 요청(권한·파일)은 거부 응답. `initialize`는 확장 메서드 목록을 광고하지 않는다(실측) |
| 금지 | `/billing` HTTP 직접 호출, `auth.json` 읽기, OIDC refresh 직접 수행, Orca 값, `x.ai/auth/*`(check_subscription 포함, 부작용 미확인) |
| 실측(T4, 26.09.20, grok 1.0.34) | `_x.ai/billing` = `{config:{currentPeriod:{type:'USAGE_PERIOD_TYPE_WEEKLY',start,end}, onDemandCap:{val}, onDemandUsed:{val}, prepaidBalance:{val}, isUnifiedBillingUser, billingPeriodStart, billingPeriodEnd}, subscription_tier}`(0.8~0.9초). proto3 JSON이라 **0인 스칼라는 생략**된다: 주간 리셋 직후에는 `creditUsagePercent`가 없다. 파서는 weekly `currentPeriod` + 리셋 시각 + 동반 필드 2개 이상이 있을 때만 그 부재를 0%로 읽고, 필드가 있는데 못 읽는 값이면 미확인으로 둔다(DECISIONS 26.09.20 08:40). 같은 날 10:49 재조회에서 `creditUsagePercent: 29`가 나타나 "0일 때만 생략"이 확증됨(DECISIONS 26.09.20 10:51) |
| 추가 사용량(26.10.25) | `prepaidBalance`·`onDemandUsed`·`onDemandCap`(USD 센트, grok-build `Cent`)을 `extraUsage`로 넘긴다. `{}`는 $0, 필드가 없으면 미보고. 실측: Heavy 계정 `prepaidBalance 4638`(=$46.38)·on-demand 필드 없음, SuperGrok 계정 세 값 모두 `{val:0}`. `isUnifiedBillingUser`는 두 계정 모두 true였고 grok-build 주석상 "Grok 제품 간 공유 풀" 뜻이라 Grok Bot 통합 판정에 쓰지 않는다 |
| Grok Bot 연결(26.10.25) | Bot 값(`GetSandUsageStatus`)의 `isUnified`=true면 Bot은 연결된 Grok 계정의 주간 풀에서 빠진다(별도 한도 없음). 어느 계정인지는 Bot `nextResetTimestampUtc`와 각 Grok 계정 주간 창 리셋이 5분 안에 맞는 것으로 정한다(실측: 밀리초까지 같음). 통합이면 그 계정 칸에 WK 한 줄만, 분리면 WK+Bot 두 줄, 맞는 계정이 없으면 통합 Bot은 단독 칸·분리 Bot은 첫 Grok 계정(종전). **Bot은 Grok 계정에 묶인다(26.12.20)**: 켜진 Grok 계정이 없으면 main은 Bot 조회(`setGrokBotActive(false)`)를 멈추고 `grokBotAuto`를 스냅숏에서 빼며, 렌더러는 Bot 칸·팝업 Bot 카드를 그리지 않는다. Grok 계정이 하나도 남지 않으면(삭제, 시작 시 고아 기록 포함) 수동 Bot 기록 다섯 설정을 null로 지운다. 꺼 둔 계정은 기록을 남긴다. 자동 값이 통합이면 나머지 첫 Grok 계정(`manualAccountId`)에 수동 기록 전용 Bot 줄·팝업 기록 카드를 둔다(Bot 앱 로그인은 1계정이라 그 계정 Bot 값은 자동 조회 불가). 렌더러 `grok-link.ts` |
| 미결 | `grok login --device-auth` 실제 출력(호스트·코드 형식·stdin 대기), 만료 토큰 자동 갱신 여부, 다중 GROK_HOME 동시 실행 |

### 7-4. Antigravity (`providers/antigravity`) — DECISIONS 26.09.19 11:42
| 단계 | 방법 |
|---|---|
| 계정 | **1개, 위젯 로그인 없음.** `PROVIDER_TRAITS.antigravity = {maxAccounts:1, widgetLogin:false}`(`src/shared/types.ts`). main은 `providerIsFull`로 두 번째 계정을 `conflict`로 거절하고, 렌더러는 [계정 추가]·[로그인] 버튼을 숨기고 안내 문구(`externalLoginHint`)를 보여 준다. 사용자가 터미널에서 `agy`로 로그인해 둔 상태를 그대로 쓴다(agy에 설정 폴더 오버라이드·login 서브커맨드 없음) |
| CLI 탐지 | `resolveCommand('agy')`, PATH에 없으면 `%LOCALAPPDATA%\agy\bin\agy.exe`. `--version` |
| env | `BASE_ENV_ALLOW` + set `AGY_CLI_DISABLE_AUTO_UPDATE=true`(자동 업데이터의 UAC 권한 상승·콘솔 창 방지. agy 1.3.3은 `1`을 무시하므로 반드시 `true`)·`NO_COLOR=1`, remove `GEMINI_API_KEY`·`GOOGLE_API_KEY` 계열. cwd는 위젯 소유의 빈 `profileDir` |
| 수치 | 앱 실행당 한 번 `agy usage --help`(모델 호출 없음, versionMs 타임아웃)로 서브커맨드를 확인한다. 첫 줄이 `Usage: agy(.exe) usage`면 `run(agy, ['usage','--json'])`(agy 1.6.1 실측 약 11초), 아니면 종전 `run(agy, ['-p','/usage','--output-format','json','--print-timeout','30s'])`(하드 타임아웃 45초). 확인이 끝나지 않으면(타임아웃·실행 실패) 그 조회만 실패시키고 다음 조회에서 다시 확인한다(DECISIONS 26.12.20). 두 명령의 JSON은 같다 → `command.data.groups[].buckets[]`의 `window`(`5h`→session, `weekly`→weekly, 그 외 other)·`remaining_fraction`(used = (1−x)×100, 범위 밖·비숫자는 null)·`reset_time`(ISO). 그룹 순서 유지, 그룹 안에서는 session→weekly, 버킷마다 `label`=그룹 이름(제어 문자 제거·40자 제한), `labelDetail`=그룹 설명이 `Models within this group: …`일 때 그 모델 목록(표시용, 120자). `disabled:true` 버킷은 `remaining_fraction`(실측 0.99998)을 쓰지 않고 `usedPercent:null`+`disabled`로 남긴다. `disabled`가 true/false가 아닌 값이면 수치를 null(미확인)로 둔다. 사람이 읽는 `response` 문자열은 파싱하지 않는다. 실측(agy 1.2.6·1.2.7): 6.9~8.6초, `num_turns:0`·토큰 0 |
| 차단기 | 응답이 `status:'SUCCESS'`·`command.name==='usage'`·`num_turns===0`·`conversation_id` 없음 또는 빈 문자열·`usage`(있으면) 토큰 수 전부 0이 아니면(슬래시가 AI 프롬프트로 처리됐거나 토큰을 씀) 앱을 다시 켤 때까지 agy를 호출하지 않고 `unavailable`+`cli-unsupported-version`. 요청 소모를 1회로 제한한다 |
| 실패(26.09.30) | 실측 7회(09.20~26): `status:"ERROR"` + `/usage failed: … UNKNOWN (code 500): Unknown Error.`(stderr 첫 줄에도 같은 문구), 매번 다음 주기에 복구. 이 문구(`/usage failed:` + `(code 5xx)`)면 같은 조회 안에서 3초 뒤 **1회만** 다시 실행한다(`/usage`는 요청을 쓰지 않음, 중단 신호는 대기 중에도 즉시 반영). 두 번째도 실패하면 `error`+`provider-error`(이전 수치 유지). 실패 로그에 `attempt`·`reasonField`(사유가 담긴 JSON 키)·`serverError`·`retry`를 남긴다. 연결 계열 문구는 재시도 없이 `network` |
| 신원 | `/usage` 성공 = `loggedIn:true`(e-mail·plan은 제공되지 않음). 로그아웃 문구가 보이면 `logged-out`, 그 외 실패는 `ProviderError`(unknown). identity·usage가 15초 안에 이어지면 agy 실행 1회를 공유하고, 같은 계정의 동시 호출도 한 실행을 공유한다 |
| 금지 | wincred(`gemini:antigravity`) 읽기, 로컬 language server RPC, `cloudcode-pa` 직접 호출, Orca 값(RESEARCH 3-5) |
| Argon(26.10.25) | agy 1.4.7부터 그룹 `Gemini 4 Argon`(버킷 `gemini-argon-wtu-weekly`, 주간만, 5시간 창 없음)이 붙는다. 설명: "For paid Pro plans, Argon quota is separate. Higher Argon quota (included as part of the larger Gemini quota bucket) is available on Ultra plans." 렌더러는 라벨에 `argon`이 든 창을 팝업 맨 앞에 두고 작업 표시줄 첫 줄(태그 `AR`)로 쓴다 |
| 그룹 표시(26.12.20) | 그룹이 둘 이상이면 작업 표시줄은 **그룹당 한 줄**(Argon 먼저, 그다음 CLI 순서, 최대 2줄)이고 태그는 그룹 이름에서 만든다(Argon=`AR`, 그 외 앞 두 단어 머리글자: `Gemini Models`→`GM`, `Claude and GPT models`→`CG`, 겹치면 첫 글자+순번). 줄 값은 그 그룹에서 지금 걸린 한도 중 가장 많이 쓴 것(꺼진 한도 제외, 주간 숨김 설정이면 5시간 우선, 동률은 5시간). 그룹이 하나면 종전 5H·WK이고, 5H가 꺼져 있으면 주간 숨김 설정이어도 WK를 함께 보인다. 팝업은 그룹 제목+모델 목록 아래에 그 그룹의 상자를 모두 보이고, 꺼진 상자는 `꺼짐`·`지금은 적용되지 않음`. 툴팁은 `Antigravity 할당량` 아래 모든 그룹을 적는다. 출처 표기는 `공식 agy usage (Antigravity 할당량)`, 팝업에 Gemini 앱 사용량은 포함되지 않는다는 한 줄 |
| 미결 | 로그아웃 상태의 실제 출력 문구(현재 정규식은 추정) |

---

## 8. 셸(main) 설계 요점

- **부트스트랩**(`index.ts`, 스캐폴드 구현됨): `configureUserData` → `setAppUserModelId('local.aiusagewidget')` → `registerSchemesAsPrivileged(app: standard+secure)` → 단일 인스턴스 락 → `hardenApp` → ready 후 `hardenSession`·`protocol.handle('app')`·registry·창 생성·IPC 등록. `--smoke`는 두 렌더러의 `app:renderer-ready`(CSP eval 차단 확인 포함)를 기다려 JSON 보고서를 쓰고 스스로 종료(0 성공 / 1 실패 / 2 강제 타임아웃).
- **store**: 쓰기는 `<file>.<ts>.tmp` → rename. 로드는 `normalizeSettings`·계정 검증. 빈 계정 배열을 존중(기본 계정 부활 없음, V1-15). 계정 객체는 복사해서 넘긴다(V1-04). 쓰기가 성공한 뒤에만 메모리를 바꾸고, 파싱 안 되는 본 파일은 `.bak`을 덮지 않는다. 계정 변경(add·remove·rename·toggle·reorder)은 컨트롤러에서 한 번에 하나씩 실행한다. 로그인 여부는 identity가 기준이라 logged-out으로 확인된 계정은 identity 재조회(30분·로그인 성공·수동 새로고침) 전까지 수치를 조회하지 않는다(DECISIONS 04:49).
- **login 세션**: `sessionId = randomUUID()` 기반 id, 세션마다 AbortController, 계정당 동시 1개. 방출된 URL 목록을 세션에 보관해 `shell:open-external {kind:'login'}` 검증에 쓴다. 세션 종료 시 목록 폐기.
- **재인증 알림**: 공급자 identity/사용량 조회가 확정된 `logged-out`을 반환하면 계정당 한 번 Windows 알림을 보낸다. 알림 클릭은 기존 계정 관리 탭을 열고 Claude·Codex·Grok의 공식 CLI 로그인 세션을 시작한다(이미 복구된 계정은 열기만 함). Antigravity는 자체 CLI 터미널 로그인 안내만 보여 준다. 네트워크 오류·상태 미확인에는 알리지 않으며 로그인 성공 또는 정상 수치 복귀 후 다시 만료되면 재알림한다. `--smoke`에서는 알림을 내지 않는다.
- **창·위치**: 위젯은 `screen` workArea/bounds 차이 + `display-added/removed/metrics-changed`로 재배치, 자동 숨김·좌우 작업 표시줄은 koffi `SHAppBarMessage`(실패 시 해당 기능만 끄고 폴백, V1-18·29). docked 최상위 유지는 koffi `SetWindowPos(HWND_TOPMOST)`를 같은 HWND에 재기동 없이(V1-12·28), 전체화면 감지는 koffi로 전경 창·모니터 비교 후 `showInactive()` 복원(V1-30). TaskbarDock.exe는 쓰지 않는다.
- **팝업**: 위젯/트레이 클릭은 잠금 없이 열고 blur 시 숨김. 설정 조작 중에만 `window:set-popup-lock`(V1-09). 잠금 중에 온 blur는 기억했다가 잠금이 풀리면 숨긴다. 재질 전환으로 창을 다시 만들면 열려 있던 팝업을 설정 탭으로 다시 연다. 위젯 이동·디스플레이 변경 시 열린 팝업도 재배치(V1-27). 단 위치 미리보기 중에는 팝업을 옮기지 않고 미리보기 해제·설정 저장 때 재배치한다(슬라이더 되먹임 방지, DECISIONS 26.09.15 05:10).
- **트레이**: 메뉴 `trayToggleWidget`·`trayOpenPopup`·`trayAutoLaunch`·`trayRefreshNow`·`trayAccounts`·`trayQuit`. 문구는 `shared/i18n`.
- **자동 시작**: `setLoginItemSettings({openAtLogin, path: process.execPath, args:['--autostart']})`, 조회도 같은 path·args(V1-31). `--autostart`/`--hidden`이면 위젯만 비활성 표시. Run 값 이름은 v1의 `electron.app.AI Usage Widget`과 달라야 한다(appUserModelId/productName 확인은 T8에서).
- **second-instance**: 기존 인스턴스가 위젯 표시 + 팝업 열기(V1-32, 스캐폴드에 최소 처리 있음).

---

## 9. 렌더러 설계 요점

- 프레임워크 없는 TS/DOM. HTML 문자열 금지: `h()`(`src/renderer/src/dom.ts`)처럼 `createElement`·`textContent`만 쓴다. ESLint가 `innerHTML`·`outerHTML`·`insertAdjacentHTML`·`document.write`를 막는다(V1-06).
- 상태 변경 시 전체 재렌더 대신 키 기반 부분 갱신, 입력·포커스·스크롤 보존, 애니메이션은 표시할 때만(V1-25·26).
- 작업 표시줄·사용량 팝업의 계정 순서(26.10.25): 같은 벤더 계정은 붙여 놓는다. 벤더 자리는 그 벤더 첫 계정의 `order` 자리, 벤더 안에서는 `order` 순(`groupByProvider`, `model.ts`). 계정 탭은 벤더별 목록이라 바뀌지 않는다.
- 위젯 막대: 계정별 아이콘·5H/주간 값·리셋 카운트다운(매초가 아니라 분 단위로 로컬 재계산), **새로고침 버튼**(회전 표시, `refresh` 상태 기준 비활성). 빈 상태 클릭 → 팝업 계정 탭.
- 수치 단위는 위젯 값 옆에 `남음`/`left` 또는 `소모`/`used`로 직접 표시한다. 팝업 수치는 항상 소모율이므로 `소모`/`used`를 붙인다.
- 빠른 소모 강조는 실제 토큰 개수가 아닌 **계정별 한도 사용률 증가**를 비교한다. 위젯 실행 중 같은 한도 창에서 모은 최근 2~20분의 관측치를 사용한다. 15분 이내 12%p 이상 뛰면 이전 이력 없이도 즉시 경고한다. 그보다 작은 증가(최소 3%p)는 둘 이상의 증가 관측치와 시간당 최소 12%p, 이전 관측 구간 대비 2.5배를 요구한다. 단일 지연 업데이트가 12%p 미만이면 제외하고, 리셋·조회 실패·미확인 수치에서도 경고하지 않는다. 해당 계정은 상자 없이 배경을 하늘색·민트·보라로 천천히 디밍하고(모션 감소=정적 옅은 배경, 고대비=Highlight 테두리) 아이콘 아래쪽에 삼각형 표시를 붙인다. 삼각형은 세 모드 모두 남아 색 없이도 값 변경 표시(밑줄)와 구분된다(DECISIONS 26.10.04 D-63). 아이콘 위의 별도 투명 창에 8초간 말풍선을 표시하며, 같은 계정은 15분 동안 반복하지 않는다. 강조는 최근 증가가 관측 창에서 빠지면 사라진다. 이력은 앱 실행 중 메모리에만 저장하며, 수치는 사용률 기반 추정임을 툴팁과 말풍선에 밝힌다.
- 위젯에 표시된 사용량 정수 %가 바뀌면 해당 숫자만 1.4초 동안 두 번 색상 강조한다. 색상은 하늘색·민트·보라를 차례로 쓰며 한도 경고색과 분리한다. 첫 측정, 표시 모드 전환, 수치가 그대로인 재조회, 조회 실패에는 효과를 내지 않는다. Grok의 `WK`와 `Bot`은 각각 감지한다. 같은 시간 동안 숫자에 밑줄을 긋고(일반·모션 감소·고대비 모두), 모션 감소·고대비에서는 색 깜박임 없이 밑줄만 남긴다. 빠른 소모 경고의 삼각형과 겹치지 않는 모양 단서다.
- 테마 1a~1d의 v1 수치·색 규칙(SPEC §2)을 유지하되 조건 통일(V1-22), 모노크롬 규칙 단일 정의(V1-33), SVG gradient id는 인스턴스별 고유(V1-42). `windows` 테마는 `ThemeTokens` CSS 변수만 쓴다.
- 접근성: `role=tablist/tab`, 화살표 키 이동, 아이콘 버튼 `aria-label`, `:focus-visible`, `forced-colors`, `prefers-reduced-motion`(V1-36).
- 로그인 UI: `url`→"브라우저에서 열기"(`shell:open-external {kind:'login'}`) + 붙여넣기 입력, `device-code`→코드 크게 표시 + 주소 열기, `progress`/`error` 문구는 i18n 표.

---

## 10. 보안 모델

| 위협 | 대응 | 위치 |
|---|---|---|
| 렌더러 XSS → 권한 상승 | sandbox·contextIsolation, CSP 응답 헤더 `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`, DOM API만 사용 | `protocol/urls.ts`, ESLint |
| 임의 IPC 호출 | preload 채널 허용 목록, main 발신 프레임 URL 검증, 모든 페이로드 런타임 검증, 오류는 코드만 | `preload/index.ts`, `ipc/dispatch.ts`, `shared/ipc.ts` |
| 외부 이동·새 창·webview | `setWindowOpenHandler` deny, `will-navigate`/`will-redirect` 비신뢰 URL 차단, `will-attach-webview` 차단, 권한 요청 전부 거부 | `security/index.ts` |
| 파일 프로토콜 경로 이탈 | `app://bundle` 호스트만, 디코드 후 `\`·NUL 거부, 루트 내부 검사, GET만 | `protocol/urls.ts` |
| 임의 URL 열기 | 고정 키 또는 활성 로그인 세션이 방출한 https URL만 | `shared/ipc.ts` + 셸 login |
| 토큰 노출 | 위젯은 토큰을 보관·조회하지 않음(CLI 소유). DTO는 `toAccountDTO`, 로그는 마스킹. 위젯이 비밀을 가져야 하면 `safeStorage`(현재 없음) | 계약 전반 |
| 명령 주입·셸 해석 | `shell:false`, argv 배열, `.cmd` 직접 실행 금지(shim 파싱), 절대 경로만, env 화이트리스트 | `cli/spawn.ts`, `cli/resolve.ts` |
| 좀비·폭주 프로세스 | 모든 실행에 타임아웃, Abort, `taskkill /T /F` 트리 종료 | `cli/spawn.ts` |
| 앱 파일 변조 | per-user 설치, asar + 퓨즈 `runAsNode:false` `enableNodeOptionsEnvironmentVariable:false` `enableNodeCliInspectArguments:false` `enableEmbeddedAsarIntegrityValidation:true` `onlyLoadAppFromAsar:true` `enableCookieEncryption:true` `grantFileProtocolExtraPrivileges:false`. 무서명이라 심층방어 수준(RESEARCH §5) | `electron-builder.yml` |
| v1 간섭 | v1 폴더·프로세스·Run 값 미접촉, userData·exe 이름 분리 | `paths.ts`, `electron-builder.yml` |

---

## 11. 테마 모델

- main이 `nativeTheme`(`shouldUseDarkColors`, `shouldUseDarkColorsForSystemIntegratedUI`, `inForcedColorsMode`, `prefersReducedTransparency`)와 `systemPreferences.getAccentColor()`를 읽어 `computeThemeTokens()`로 `ThemeTokens`를 만든다. `nativeTheme 'updated'`와 `systemPreferences 'accent-color-changed'`(트리거로만 쓰고 재조회)에서 `theme:changed`를 보낸다.
- 위젯 막대는 작업 표시줄 위에 있으므로 `taskbarScheme`, 팝업은 `scheme`을 쓴다.
- `effectiveMaterial`: 고대비 또는 투명도 감소면 강제로 `none`. `mica`/`acrylic`은 `frame:false` + `backgroundMaterial` + `transparent` 미사용이어야 하므로 셸이 창을 다시 만든다. #48031(가려짐·절전 시 검정/회색) 때문에 T8 전까지 기본 `none`.
- 렌더러는 `data-scheme`, `data-high-contrast`, `--accent` 변수만 받는다. 고대비에서는 `forced-colors`에 맡기고 브랜드 색을 강제하지 않는다.

---

## 12. v1 문제(V1-01~43) 배정

| V1 | 요지 | 해결 위치(모듈) | 스캐폴드 상태 |
|---|---|---|---|
| 01 | customMock을 정상 값으로 표시 | 계약 `usedPercent:null`, `applyFetchFailure` / codex·claude·grok·renderer | 완료(위젯도 조회 실패 시 마지막 실측값을 흐리게 + '!', 리뷰 1차) |
| 02 | 폴더 권한·퓨즈 꺼짐 | `electron-builder.yml` per-user + 퓨즈 | 완료(dist:dir에서 퓨즈 적용 확인) |
| 03 | 공식 클라이언트 사칭·자격증명 재사용 | CLI 위임 / codex·claude·grok | 계약 완료 |
| 04 | 공유 계정 객체에 토큰 주입 | shell store 복사, 위젯 토큰 비보관 | 규칙 명시 |
| 05 | 평문 토큰·렌더러 전송 | `toAccountDTO` / shell | 계약 완료 |
| 06 | innerHTML·CSP·IPC 검증·네비게이션 | CSP 헤더, dispatch, hardenApp, ESLint / renderer | 완료 |
| 07 | netstat CSRF 토큰 전송 | Antigravity 경로 제거 | 해당 없음 |
| 08 | 지원 종료 Electron | Electron 44.3.0 | 완료 |
| 09 | 팝업 항상 잠금 | `window:set-popup-lock` / shell·renderer | 계약 완료 |
| 10 | Antigravity PowerShell 반복 | 제거 | 해당 없음 |
| 11 | Claude 백오프·상태 코드 | shell scheduler 백오프, ErrorCode | 계약 완료 |
| 12 | 슬라이더마다 저장·staytop 재기동 | renderer 드래그 중 `window:preview-placement` 미리보기(저장 없음)·확정 1회 저장, 미리보기 중 팝업 고정(되먹임 방지), shell koffi 재기동 없음 | 완료(리뷰 2차, 드래그 체감은 T8 실측) |
| 13 | node:sqlite 추정 | 제거 | 해당 없음 |
| 14 | 자동 실행 기본 ON, `--hidden` 미사용 | 기본 false, `--autostart/--hidden` 파싱 / shell | 계약·인수 파싱 완료 |
| 15 | 기본 계정 부활 | shell store 빈 배열 존중 | — |
| 16 | fetch 타임아웃 없음·전체 정체 | `cli/spawn` 타임아웃, 계정별 즉시 브로드캐스트 / shell | spawn 완료 |
| 17 | weekly 라벨 오표시 | `kind`를 창 길이로 분류 / providers | 계약 완료 |
| 18 | 좌우·자동 숨김·보조 모니터 | shell platform/taskbar(koffi) | **부분**: 좌우·자동 숨김(floating 폴백 + 설정 탭 안내)·최대화 창 판정 완료. 보조 모니터 선택은 보류(사용자 결정, DECISIONS 04:49) |
| 19 | exe 선택 기준·stdin error | `resolveCommand` 고정 규칙, stdin error 처리 | 완료(Authenticode 확인은 하지 않음, DECISIONS 04:49) |
| 20 | 렌더러 입력 무검증 | `shared/ipc` 검증기, `clampWidgetSize` | 완료 |
| 21 | 앱 내 OAuth 결함 | 앱 내 OAuth 없음 | 해당 없음 |
| 22 | 배포 번들 Mock API·테마 조건 | mock은 테스트만 / renderer | — |
| 23 | isRefreshing 항상 false | `RefreshStatus` / shell·renderer | 계약 완료 |
| 24 | 오류 삼킴·영구 loading | ErrorCode + i18n / shell·providers | 계약 완료 |
| 25 | 전체 재렌더 | renderer 키 기반 부분 갱신, 표시 애니메이션은 `popup:show` 때만 | 완료(리뷰 1차) |
| 26 | 슬라이더 키보드 포커스 소실 | renderer | — |
| 27 | 팝업 재배치 누락 | shell | — |
| 28 | floating에서도 moveTop | shell zorder | — |
| 29 | 상단 작업 표시줄 floating 화면 밖 | shell taskbar | — |
| 30 | 복원 시 포커스 탈취 | shell `showInactive` | — |
| 31 | 로그인 항목 조회 불일치 | shell 같은 path·args | — |
| 32 | second-instance 무반응 | shell | 최소 처리 있음 |
| 33 | 모노크롬 범위 불일치 | renderer 단일 규칙 | — |
| 34 | i18n 이원화·하드코딩 | 단일 사전, main이 로케일 결정 | 완료 |
| 35 | 문구·동작 모순 | 문구 정정, 빈 상태 클릭 → 계정 탭 | 문구·스캐폴드 뷰 완료 |
| 36 | 접근성 | renderer | — |
| 37 | 감지 목록 하드코딩 | `cli` 상태 `unknown` 시작, 실제 탐지 / shell | 계약 완료 |
| 38 | UI 없는 설정·죽은 코드 | `verticalOffsetPx` 범위, `showWeeklyLimitLabel` / renderer | 계약 완료 |
| 39 | 브로드캐스트 2회 | shell 1회 | — |
| 40 | 로컬 추정치 | 제거 | 해당 없음 |
| 41 | showCardBackground 기본값 불일치 | `DEFAULT_SETTINGS` 단일 정의 / renderer 강제 표시 | 계약 완료 |
| 42 | SVG gradient id 충돌 | renderer 고유 id | — |
| 43 | 미사용 IPC | 미이식, `show-popup {tab}` | 완료 |

---

## 13. 모듈 소유권 맵

각 모듈은 아래 경로만 만들고 고친다. 테스트는 소유 코드 옆에 둔다. 계약 파일 변경·의존성 추가는 보고서의 "계약 변경 요청"으로만 한다.

| 모듈 키 | 소유 경로 |
|---|---|
| `shell` | `src/main/index.ts`, `src/main/app/**`, `src/main/ipc/**`, `src/main/windows/**`, `src/main/tray/**`, `src/main/scheduler/**`, `src/main/store/**`, `src/main/login/**`, `src/main/platform/**`, `src/main/protocol/**`, `src/main/security/**` |
| `codex` | `src/main/providers/codex/**` |
| `claude` | `src/main/providers/claude/**`, `resources/claude-bridge/**` |
| `grok` | `src/main/providers/grok/**` |
| `antigravity` | `src/main/providers/antigravity/**` |
| `renderer` | `src/renderer/**`, `src/preload/**` |

계약(어느 모듈도 수정 금지): `src/shared/**`, `src/main/cli/**`, `src/main/log.ts`, `src/main/log.test.ts`, `src/main/paths.ts`, `src/main/paths.test.ts`, `src/main/providers/types.ts`, `src/main/providers/registry.ts`, `src/main/providers/registry.test.ts`, `src/main/providers/placeholder.ts`, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `tsconfig.json`, `tsconfig.node.json`, `tsconfig.web.json`, `eslint.config.mjs`, `vitest.config.ts`, `electron.vite.config.ts`, `electron-builder.yml`, `.gitignore`, `.gitattributes`, `.editorconfig`, `CLAUDE.md`, `DECISIONS.md`(append만), `docs/DESIGN.md`.

모듈 공통 완료 조건
- `pnpm verify` 종료코드 0, `pnpm build` 종료코드 0.
- 자식 프로세스는 `cli/spawn.ts`만, 경로는 `ProviderDeps`/`paths.ts`만 사용.
- 실제 로그인·로그아웃·계정 전환 실행 금지, 실제 자격증명 파일 읽기 금지. CLI 기능 탐색은 `C:\Users\202502\AppData\Local\Temp\claude\widget-v2-build\` 아래 **새 빈 HOME**에서 타임아웃을 걸고 로그인 메서드를 부르지 않는 범위만.
- 수치·계정이 필요한 테스트는 테스트 코드 안의 고정 fixture만 사용(앱 코드에 mock 금지).

---

## 14. i18n 키 변경 기록(v1 86키 기준)

- **유지(이름 그대로)**: `trayToggleWidget` `trayOpenPopup` `trayAutoLaunch` `trayRefreshNow` `trayQuit` `trayTooltip` `popupTitle` `accountsActive` `refresh` `close` `tabUsage` `tabAccounts` `tabSettings` `noActiveAccounts` `addAccountHint` `sessionLimit5h` `resetLabel` `weeklyLimit` `moveUp` `moveDown` `deleteAccountTitle` `deleteAccountBtn` `redetect` `checkedAccountsHint` `save` `cancel` `confirmDeleteAccount` `widgetTheme` `theme1a`~`theme1d` `iconStyleLabel` `iconColor` `iconMono` `launchAtLogin` `colorByUsageLabel` `showCardBg` `showUsedPercentLabel` `placementLabel` `placementDocked` `placementFloating` `alwaysOnTopLabel` `alwaysOnTopDesc` `alignmentLabel` `alignRightFloating` `alignRightDocked` `alignLeftFloating` `alignLeftDocked` `offsetLabel` `alphaLabel` `refreshIntervalLabel` `interval15`~`interval300` `unitUsed` `unitLeft` `widgetTooltip` `widgetTooltipNoWeekly` `noAccountTitle` `widgetClickTitle`. 문구 정정: `accountsActive`(복수형 회피), `resetLabel`("리셋: -- 남음" 제거), `alphaLabel`·`noAccountTitle`(V1-35), "작업 표시줄" 표기 통일, `confirmDeleteAccount`(격리 폴더 삭제 안내).
- **이름 변경**: `trayAddGoogle`→`trayAccounts`(계정 관리 열기), `modelQuotaTitle`→`otherWindowsTitle`, `detectingApps`→`detectingCli`, `localInstallDetected`→`cliDetected`/`cliDetectedNoVersion`, `loginFailedAlert`→`loginFailed`.
- **삭제**(mock·Google OAuth·로컬 IDE 전용): `localIdeNoAuth` `runningNow` `presetReady` `added` `addToWidget` `localDetectTitle` `addCustomAccountTitle` `accountAlias` `iconLetterLabel` `brandColorLabel` `usage5h` `usageWeekly` `addGoogleOAuth` `addManually` `resetDefaults` `confirmResetDefaults`.
- **추가**: 창·상태(`windowOtherMinutes` `percentUnknown` `resetUnknown` `lastMeasured` `neverMeasured` `sourceLabel` `errorDetail` `state_*` `source_*` `provider_*`), 새로고침(`widgetRefresh` `refreshing`), 계정(`addAccountFor` `accountLabelLabel` `accountLabelPlaceholder` `rename` `enableAccount` `cliNotFound` `cliInstallGuide`), 로그인(`login*`, `loginStage_*`, `loginState_*`), 브리지(`bridge*`), 테마·언어(`themeWindows` `material*` `language*` `showWeeklyLimitLabel` `verticalOffsetLabel` `pixels` `placementFallbackHint`), 오류(`error_*` 21개).
- **리뷰 1차(26.09.15 04:49)**: 참조 0건 키 삭제 `trayAddAccount` `realtimeMonitoring` `usageLabel` `addAccountTitle`. 추가 `placementFallbackHint` `bridgeRemoveBeforeUninstall`. `redetect`는 계정 탭 공급자 헤더의 '다시 감지' 버튼에서 쓴다. `bridgeInstallNote`에 백업 위치·제거 전 복원 안내를 넣었다.

---

## 15. 빌드·패키징

| 항목 | 내용 |
|---|---|
| 스택 | electron 44.3.0, electron-vite 5.0.0, vite 7.3.6, typescript 5.9.3, vitest 5.0.0(+happy-dom 20.14.5), eslint 9.39.5 + typescript-eslint 8.70.0, electron-builder 26.15.3, koffi 3.2.1 |
| Electron 바이너리 | Electron 42+ 패키지는 postinstall이 없다. `node_modules/electron/index.js`가 첫 `require('electron')`에서 `install.js`를 실행하는 지연 다운로드만 있다. 그래서 루트 `postinstall: install-electron`(electron 패키지의 bin)으로 설치 시점에 받는다(이미 있으면 즉시 종료). electron-builder는 `@electron/get` 캐시에서 zip을 따로 받는다 |
| pnpm 11 빌드 승인 | `pnpm-workspace.yaml` `allowBuilds`: `electron`·`esbuild`·`koffi` true, `electron-winstaller` false(Squirrel 미사용). 미승인 패키지가 있으면 pnpm 11은 `ERR_PNPM_IGNORED_BUILDS`로 install을 실패시킨다(실측) |
| 스크립트 | `dev` / `build`(electron-vite build) / `typecheck`(두 tsconfig) / `lint`(`--max-warnings 0`) / `test`(vitest run, node·renderer 프로젝트) / `verify`(= typecheck && lint && test) / `dist:dir` / `dist`(NSIS) |
| 출력 | `out/main/index.js`(CJS), `out/preload/index.js`(CJS, sandbox 호환), `out/renderer/`(app://bundle로 제공) |
| 퓨즈 키 | app-builder-lib 26.15.3 `scheme.json`의 `FuseOptionsV1`과 대조해 7개 키 모두 일치 |
| koffi | 실제 `.node`는 `@koromix/koffi-win32-x64/win32_x64/koffi.node`. `asarUnpack`에 `koffi`와 `@koromix/koffi-win32-x64`를 둘 다 넣었다. `npmRebuild:false`(prebuilt) |
| 아이콘 | 256px 이상 앱 아이콘이 없어 `win.icon` 미설정(기본 Electron 아이콘). `resources/tray-icon.ico`는 16·32px뿐 |
| 스모크 | `electron . --smoke --smoke-out=<json> --user-data-dir=<임시>` / 배포본 `release\win-unpacked\ai-usage-widget.exe --smoke …` |

---

## 16. 실측 대기(사용자 참관, DECISIONS 02:23)

T1 Codex device code 로그인·버킷 / T2 Claude 파이프 로그인 / T3 statusline `rate_limits` 기록 / T4 Grok ACP `x.ai/billing` / T8 재질·강조색·koffi 패키징·NSIS 퓨즈. 결과는 `DECISIONS.md`에 결정으로 남기고 이 문서의 해당 절을 갱신한다.

---

## 17. 새 모델 알림 (26.09.30)

- **출시 확인**: [Claude 모델 목록](https://platform.claude.com/docs/en/models/overview), [OpenAI 모델 목록](https://developers.openai.com/api/docs/models), [xAI 모델 목록](https://docs.x.ai/developers/models), [Gemini 모델 목록](https://ai.google.dev/gemini-api/docs/models?hl=en)의 모델 ID가 전회 성공 조회 이후 새로 추가되면 `released`. 공개 문서 기준이며 해당 구독 계정의 선택 가능 여부는 보장하지 않는다. 이미지·음성·영상·임베딩·preview 등 비대화형/미출시 항목을 제외한다.
- **공식 발표**: [OpenAI RSS](https://openai.com/news/rss.xml), [Google AI RSS](https://blog.google/technology/ai/rss/), [Anthropic 뉴스 사이트맵](https://www.anthropic.com/sitemap.xml), [xAI 릴리스 노트](https://docs.x.ai/developers/release-notes)를 사용한다. 모델명이 제목에 있고 본문 요약에 미래 출시가 명시돼야 `upcoming`; 날짜가 명시돼야 달력 일수 `D-n`을 계산한다. 날짜만 있을 때 임의의 시각을 만들지 않는다. D-day가 지나도 공식 출시 확인 전에는 `released`로 자동 전환하지 않는다. 명확하지 않은 홍보 글은 건너뛴다.
- **표시**: 메인 프로세스가 처음 성공한 각 출처를 기준선으로 `model-news.json`에 기록한다(자격증명 없음). 6시간 간격으로 재확인하고, 신규 항목은 제조사별 아이콘 위 8초 말풍선과 아이콘 배지로 알린다. 배지의 키보드 포커스/툴팁에서 문구를 확인하고 누르면 검증된 공식 URL이 열린 뒤 해당 알림을 해제한다. 하나의 제조사에 복수 계정이 있어도 첫 아이콘에만 표시한다.
- **한계**: 공식 출처의 HTML/RSS 형식이 바뀌거나 네트워크가 막히면 해당 출처만 건너뛰고 다음 주기에 재시도한다. 특히 발표 상태를 명시적으로 판독할 수 없는 글은 알림으로 만들지 않는다. CLI 계정 로그인이나 유료 모델 API를 이 기능에 사용하지 않는다.
- **상태 표시(26.09.30 보완)**: 출처 8곳(목록 4 + 발표 4)의 조회가 끝날 때마다 `onHealth`로 `ModelNewsHealth {checkedAt, sources, failing[{provider, kind:'catalog'|'news', since, count}]}`를 셸에 넘기고, 스냅숏 `modelNewsHealth`로 렌더러에 간다. 설정 탭 맨 아래 "새 모델 알림" 줄이 마지막 확인 시각과 읽지 못한 출처를 보여 준다(경고색). 형식이 바뀌어 모델 ID가 0개인 목록도 실패로 센다. Anthropic 기사 1건 실패는 출처 실패가 아니다. 상태는 메모리에만 있고 앱 시작 직후 첫 조회에서 다시 채워진다. 도입 이유: 09.30 오전 Antigravity(Gemini) 목록이 4회 "empty model catalog"로 실패했는데 로그에만 남았다.
- **언어 고정(26.09.30 원인 확인)**: 그 실패의 원인은 Google이 같은 주소를 가끔 기계 번역 페이지(`?hl=pt-br`)로 돌려보내는 것이었다(Electron main fetch 4회 중 1회). 번역 페이지는 링크가 절대 주소 + `?hl=…`라 패턴에 0개 맞았다. 이제 모든 조회에 `Accept-Language: en`을 붙이고 Gemini 목록은 `?hl=en`으로 요청하며(8회 모두 영어, 64개), 모델 목록 패턴은 상대·절대 주소와 쿼리를 모두 받는다(다른 호스트 링크는 여전히 무시).
- **이른 재확인(26.09.30)**: 조회에서 실패한 출처가 있으면 6시간을 기다리지 않고 15분 뒤 한 번 더 전체 조회한다(`RETRY_AFTER_FAILURE_MS`, 주기 타이머가 도는 동안만, 대기 중인 재확인은 하나, `stop()`에서 해제). 설치 직후 Gemini 목록이 12초 시간 초과로 한 번 실패한 것이 계기. 요청 제한은 12초 → 30초(ai.google.dev가 12회 중 2회 19.7초·30초+ 멈춤, `?hl` 무관).
