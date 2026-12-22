# Changelog

## 2026-12-23 · D-153

/vibe 2.47.0 brings the expired model facts and task table up to date and moves seats to the newest models. Claude Opus 5.6 and Sonnet 5.6 (released December 21) take the Opus 5.5 and Sonnet 5.5 seats, and Gemini Helium (December 18) takes Hydrogen's, at the same ranks and efforts. Claude subagent aliases now count only on the Claude Code versions where they resolve to that model (`opus`/`sonnet` = 5.6 from 2.1.354). The table had expired on December 21 and the routing facts on December 20, so until this change every ranked route was blocked as stale. The Orca lanes keep sending Opus 5.5 and Sonnet 5.5 until an Orca canary covers 5.6. This release also carries the merged PRs #249 (Gemini Helium review) and #250 (html-default-output 1.2.0, simonk-report 1.2.0).

## 2026-12-22 · html-default-output 1.2.0 · simonk-report 1.2.0

Upgraded the HTML reporting skills (`html-default-output` 1.2.0, `simonk-report` 1.2.0) with field-tested interactive UI/UX, visual storytelling and explanatory motion patterns distilled from both the `mcc-interview-builder` (Lv4 collection tool) and `FS_AMR` visual report (Lv3 storytelling analysis) iterations. Replaced the blanket ban on motion/interactivity with an explicit distinction between decorative AI-slop animations (forbidden) and explanatory motion / direct manipulation (`As-Is ↔ To-Be` transitions, pure CSS `@keyframes` `dashFlow`/`pulseRing` + inline-SVG flow/map diagrams with layer toggles and hover tooltips, interval spotlight buttons, slider and preset+checkbox What-If simulators with copy-as-markdown plan export, and Focus+Context click cross-highlighting), all bound to zero external dependencies, `prefers-reduced-motion`, and static print/`no-js` fallbacks. Added the editorial storytelling rhythm (`1-line takeaway -> visual/motion/capture -> summary cards -> collapsible details table`), symmetric Hero KPI grids, 30-second glossary cards, sticky Scroll-Spy TOC, Base64 screenshot galleries with Lightbox zoom, Simple-is-the-Best (no AI meta-explanation banners), untruncated evidence preservation (`.scroll-box`), wide responsive layout option (`.container.wide` at `1120px`), multi-item landing-to-detail flow with free-text fallback and structured CSV/JSON export, template-vs-local-real-data boundaries, and rendered visual QA checks (KPI symmetry, SVG label overlap, odd-card gallery balance). Documented the matching `SimonKCore/completion-report` follow-up patch in `docs/reviews/2026-12-22-reporting-interactive-motion-ux.md`.

## 2026-12-20 · D-152

/vibe 2.46.0 reads Antigravity quota with `agy usage --json`, agy's own quota subcommand, instead of sending `-p /usage` to versions on a measured list. Each agy update had taken every Gemini route away until a release added the version (five times since 1.5.18). The collector now checks that `agy usage --help` names the subcommand and that the answer spent no turn or token. Quota is read per group and bucket: a lane counts only the windows of the group that lists its model, and a disabled bucket (agy's "Disabled" Gemini five-hour limit) counts neither as used nor as free. ai-debate 0.2.13 applies the same disabled rule to the Gemini seat. Vendor CLIs now update themselves: vibe-update 0.2.0 adds `update-clis`, which runs `claude update`, `codex update` and `agy update`, re-runs the Codex probe after a Codex version change (and on later runs until it passes) and checks `agy usage` after an agy update, writing `%LOCALAPPDATA%/SimonK/vibe/vibe-cli-update.json`. `update-local.ps1 -Apply` registers it as the per-user scheduled task `SimonK-VendorCliUpdate-<user>` (pythonw, no window, every six hours from 05:00 and ten minutes after logon, one run at a time, two-hour limit) on any PC, only for the signed-in account's own home and only once vibe-update is installed. A task that runs as another account is never replaced, a task disabled by hand stays disabled, and a missing pythonw or ScheduledTasks module is an error, not a skip; a failure is reported in `cli_update_task.error` with exit code 2 and never rolls back the install. vibe-update's vendor area no longer flags agy versions; it flags an agy without the `usage` subcommand. The AI Usage Widget reads agy quota the same way (`agy usage --json` once `agy usage --help` names it, else the old `-p /usage` path), shows one taskbar row per agy quota group, shows a disabled limit as 꺼짐 instead of "100% 남음", and notes that the Gemini app's own usage is not included. A fresh widget install also puts an "AI Usage Widget" shortcut on the desktop (updates do not bring back one the user deleted), and `install-widget.ps1 -Status` lists the Start Menu and desktop shortcuts. Deleting the last Grok account now removes the Grok Bot tile: Bot lookups run only while an enabled Grok account exists, and its leftover manual Bot fields are cleared. /vibe 2.46.1 and vibe-update 0.2.1 accept agy's help line with the name in any case or with its folder (`agy.EXE`): the first scheduled `update-clis` run read agy 1.6.1 as lacking `agy usage` because `shutil.which` returns the PATHEXT case. vibe-update 0.2.2 no longer reinstalls npm Codex when npm has nothing newer, and waits for the next run, without failing, while a Codex program file is in use: the second scheduled run failed with EBUSY on an already-latest 0.179.0 while Codex sessions were open.

## 2026-12-14 · D-151

`update-local.ps1 -Apply` now sets agy up the same way on any PC, so a new PC needs no manual step. When `~/.gemini/antigravity-cli` exists, it creates the missing `~/.gemini/antigravity-cli/skills/<name>` → `~/.claude/skills/<name>` symlinks for the six junctioned skills (agy follows symlinks, not junctions). Before the links, it makes sure `~/.gemini/config/skills.json` has an absolute `~/.claude/skills` entry that excludes those six names. The file is created when missing. Otherwise only the missing names are added, other entries are kept, and the previous file is copied into `flat-link-archive`. The rewrite happens in place on one exclusive handle that re-checks the bytes first, so no edit lands in between and a symlinked or hard-linked file keeps its link and ACL. A new file is written beside it and moved in without overwriting. An `include_only` entry is the user's choice: it is never widened, links are made only for the names it lists when re-read just before linking (the file stays write-locked meanwhile), and an installer-shaped link outside it is reported as `outside`, not removed. A different item at a link path is only reported. It stops without changing anything on unreadable JSON, a root that is not an object or an invalid entry path (`AGY_CONFIG_INVALID`, reported even when every link exists), a file it could not rewrite without truncation (`AGY_CONFIG_UNSUPPORTED`) or a file that changed after it was read (`AGY_CONFIG_CHANGED`). A refused symlink stops with `AGY_SYMLINK_FAILED`, which names Developer Mode. A failure here never rolls back the verified install; it is reported in `agy.error` with exit code 2. The step also runs when the install is already current, but not when that install fails its verification. vibe-update 0.1.1 reports a pending agy setup and lets its apply run update-local for it. Grok CLI is no longer an install target, and existing `~/.grok/skills` links are left alone. /vibe 2.45.0 (ranking rank.6) moves GPT-6.2 Sol from low to medium on simple code and fixes, because low sat under those tasks' quality floor and was always skipped.

## 2026-12-13 · vibe-update 0.1.0

The new `vibe-update` skill (SimonKCore) checks in one run what changed for the /vibe stack on this PC. It covers the installed SimonK-stack against origin/main (through update-local.ps1's own preview), the pinned gstack runtime against its newest upstream release, Orca and its skills, and the Codex, agy and Grok model catalogs against model-registry.json, together with ranking and fact expiry. It also covers vendor CLI versions, physical skill copies against skills-src (copies that differ only in CRLF line endings are counted apart), third-party pin files and the insane-search plugin (hub D-145). `check` reads only and writes one state file. `apply` runs update-local.ps1 -Apply -Selftest only when every check run on main is green, and the Orca skill sync only when its dry-run plans an update. It also keeps the insane-search links current without asking: the stable junction moves to the newest plugin cache version, and missing or broken vendor links (`.agents`, Grok, Gemini, Antigravity; Codex loads the plugin itself) are recreated on it. Only links are removed, never a real folder. It never re-pins an upstream or installs a CLI or plugin. agy always runs with auto-update disabled and is never sent /usage. agy's `gemini-pro-orchestrator*` entries are planner+executor modes, so the model check lists them under `agy 전용 모드` instead of flagging them as unknown models; any other unknown slug is still flagged. The same PR adds `vibe-update` to `update-local.ps1`'s default `-PhysicalSkills`, and /vibe 2.37.1 makes `check_tooling.py` probe agy with auto-update disabled and Grok with `--no-auto-update`, and makes `sync_task_ranking.py --help` print usage without writing.

## 2026-12-13 · D-142

/vibe 2.34.0 moves every GPT Astra seat to GPT-6.3 Astra, which OpenAI released on December 11. It covers design, complex coding, research, agentic work, UI, vision and final code review, plus the security gates, the coordinator and the image driver, all at xhigh. GPT-6.2 Sol keeps the everyday coding seat because there is no 6.3 Sol. On the same three tasks both Astra versions scored the same, and 6.3 was 25% faster. The model facts were re-read and the ranking window renewed to December 20, because it had expired on December 12. ai-debate 0.2.11 seats GPT-6.3 Astra for OpenAI. The usage collector also accepts agy 1.5.30, which had updated itself and blocked every Gemini route.

## 2026-12-06 · D-141

/vibe 2.33.0 balances usage across vendors. Within one rank of the task table, a route whose included usage is more than 10 points above the least-used route drops out before the session-or-worker preference applies, so ties no longer all go to the current Claude session. Agentic work, final code review and abstract reasoning now seat Claude next to GPT at rank 0. The 85 percent usage ceiling and every other gate are unchanged.

## 2026-12-06 · D-140

/vibe 2.32.1 gives Gemini 4 Carbon at high effort a 30-minute agy print limit instead of 10 minutes, because its final code reviews think for about ten minutes on 20 to 32 KB briefs and all timed out. The Claude host collector also splits transcript lines at newlines only, so a raw U+2028 inside a message can no longer hide the newest turn.

## 2026-12-06 · D-139

/vibe 2.32.0 lets a Claude Code session in an Orca chat tab (entrypoint `orca`) offer itself as a host route, as terminal and desktop sessions already could. An Orca chat runs through the Agent SDK on the same plan login, which still draws subscription limits. Fable stays blocked by the inclusion table, so Opus 5.5 remains the only host model that routes. Headless `-p` and SDK worker runs are still refused.

## 2026-12-05 · D-138

/vibe 2.31.0 lets the interactive Claude Code session offer itself as a planner route (`runtime_collect.py --host claude`), so a writing step such as `CODE_FIX` can run on Opus 5.5 in the host instead of being blocked with every Claude route `NOT_OFFERED`. It reads only local evidence (login, transcript turn, effort, statusLine usage) and Opus 5.5 is the only model with a sourced inclusion fact. The registry (`2026-12-05.2`) moves the xAI sources to docs.grok.com after a per-vendor release check found no newer model. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-12-05 · D-137

/vibe 2.30.5 renews the model registry (`2026-12-05.1`) and the task ranking window (`2026-12-05-rank.1`, to 2026-12-12 22:42 KST). Both had expired at 2026-12-05 12:22 KST, which left every planner candidate `REGISTRY_STALE` and every task situational. The ranking rows are unchanged. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-12-05 · D-136

/vibe 2.30.4 accepts agy 1.5.25 in the zero-turn usage check, so the agy lanes (Korean drafts and Gemini advisory review) work again after the CLI updated itself. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-11-29 · D-135 follow-up

/vibe 2.30.3 names a failed runtime surface and its error code in the report's first line, so a blocked agy is visible instead of silently missing. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-11-29 · D-135

/vibe 2.30.2 accepts agy 1.5.19 in the zero-turn usage check, so the agy lanes work again after the CLI updated itself. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-11-28 · D-134

/vibe 2.30.1 renews the registry and ranking window to 2026-12-05 12:22 KST after re-reading the routed models' sources, and ai-debate 0.2.10 moves its OpenAI seat to gpt-6.2-astra @xhigh (canary passed). See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-11-28 · D-133

/vibe 2.30.0 and ai-debate 0.2.9 move Gemini 4 Argon's roles to Gemini 4 Carbon before Antigravity removes Argon on 2026-11-30, and the agy usage check accepts agy 1.5.18. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

## 2026-11-24 · D-131 candidate

/vibe 2.29.0 adds parallel GPT-6.2 routing and subscription-gated Gemini 4 assistance. See [vibe changelog](skills-src/vibe/CHANGELOG.md).

모든 중요한 변경은 이 파일에 기록합니다.
형식: [Keep a Changelog](https://keepachangelog.com/), 버전: [SemVer](https://semver.org/).

## [Unreleased]

### Changed
- **`vibe` 2.22.0 — 이미지 생성을 Codex `image_gen` 으로 (허브 D-121, Simon 지시 "이미지 생성은 codex 그냥 시켜. 막지마.")**: `IMAGE_GENERATION` 노드가 제공자 $0 하드캡·원자 어댑터 계약(D-32) 때문에 늘 `IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL` 로 막히던 것을 푼다.
  - `runtime_collect.py`: ChatGPT 로그인·계정 확인·`codex` 사용량이 관측되면 `image_tools` 에 `codex:image_gen`(전송 `codex-image`)을 넣는다.
  - `orchestrate.py`: `assess_codex_image_tool` 이 D-74 사용량 게이트만 본다(API 키 아님 · 사용량 85% 미만 · rate limit·spend control 미도달). 통과하면 `codex-image` 핸드오프를 낸다. host-image(D-32) 경로는 그대로 남고, 여럿이면 덜 쓴 쪽을 고른다.
  - 새 `scripts/execute_codex_image.py`: 보내기 직전 사용량을 다시 읽고 `codex exec`(gpt-6-astra@xhigh, workspace-write, 임시 폴더) 1회 → 세션 롤아웃의 `image_gen.generation` 기록에서 PNG 를 꺼내 저장하고 영수증(`<name>.receipt.json`)을 남긴다. 자동 재전송 없음. 종료 코드 0 성공 · 2 인자 · 3 사용량 거절 · 4 실패.
  - 실측(10-24, codex-cli 0.163.0): 1장 25초, 주간 사용량 41% → 42%.
  - Codex 리뷰 반영(#197): `codex` 사용량 창 중 하나라도 숫자가 없으면 사용량을 모름(null)으로 두어 막는다. 전송이 끊겨도(시간 초과 등) 이미 받은 스레드 ID·롤아웃을 영수증에 남기고, 롤아웃에 완성된 이미지가 있으면 저장한다(재전송은 없음).
  - 테스트: `test_execute_codex_image.py`(17, 가짜 전송 · 실제 시간 초과 1) · `test_orchestrate.py` +3 · `test_runtime_collect.py` +2. CI 에 새 테스트 단계 추가.
- **안전 스킬 상태 폴더 `~/.gstack` → `~/.simonk/state` (허브 D-119 후속, D-117 남은 일)**: `careful` 0.2.7·`freeze` 0.2.8·`guard` 0.2.4·`unfreeze` 0.2.2·`investigate` 1.0.2. 공유 상태 루트 `${CLAUDE_PLUGIN_DATA:-$HOME/.simonk/state}`(플러그인 데이터 우선 그대로), 사용 기록·slug 캐시도 같은 폴더. 옛 `~/.gstack/freeze-dir.txt` 경계는 새 루트에 상태가 없을 때 그대로 지킨다(실패 시 막음). `/freeze` 가 새 경계로 바꾸고 `/unfreeze` 가 둘 다 지우며, 조사용 acquire 는 옛 경계가 있으면 건드리지 않는다. careful 사용자 규칙은 옛 폴더 것도 더해서 읽는다. 어떤 경로도 `~/.gstack` 을 새로 만들지 않는다. `freeze-state.sh` 는 표시된 SimonK delta 두 곳만 바뀌고(테스트가 나머지를 업스트림 해시와 대조), 5플러그인 안전 투영의 검토된 원문도 함께 옮겼다.

### Removed
- **외부 vendored stack 은퇴 (허브 D-119, Simon 결정)**: `external/oh-my-claudecode`·`external/oh-my-openagent`·`external/OpenHarness`(4,667파일), `~/.simon-stack/vendor` 사본을 갱신하던 `omc-upgrade`·`omo-upgrade`·`openharness-upgrade`·`opencowork-upgrade`·`designmd-upgrade`, `scripts/upgrade-vendor.sh` 를 뺐다. SimonKCore 플러그인 기반에서도 같은 5개를 빼고(SimonKCore#8) 그 커밋으로 다시 고정했다. 참조(CLAUDE.md·INDEX·README·templates·.claudeignore·.graphifyignore·INSTALL·릴리스 설정)를 정리하고 `stack-update` 2.0.1 은 '요청한 vendored stack' 대신 '사용자가 지정한 저장소'를 본다. OpenHarness 는 pip `openharness-ai` 로만 남는다(`simon-ohmo`). 개수: skills-src 146 → 141, 5플러그인 191 → 186(core 64 → 59), Codex판 186 → 181.

### Added
- **gstack 완전 통합 (허브 D-117)**: garrytan/gstack 출신 스킬과 그 런타임을 SimonK-stack 이 소유한다.
  - 런타임: `runtime/RUNTIME.json`(gstack 1.91.9.0 고정, MIT) + `scripts/install_runtime.py`(Windows 래퍼 `scripts/windows/install-runtime.ps1`, Windows·macOS·Linux). 고정 커밋의 git 객체에서 실행 파일·도구·스킬 보조 파일을 꺼내 설치 경로를 바꾸고 LF 로 저장한 뒤 bun 으로 다시 빌드하고, 임시 폴더에서 만든 다음 `~/.simonk/runtime` 과 바꿔 끼운다. 원본이 고정 커밋이 아니거나 수정돼 있으면 멈춘다. 이 폴더의 `VENDORED.md` 스킬을 업스트림 같은 이름 폴더 위에 덧씌워 스킬이 런타임 경로로 읽는 문서(sections·templates·다른 스킬의 SKILL.md)가 SimonK 판이 되게 하고, 홈 기준 경로만 바꿔 스크립트·도구의 상태 폴더 기본값도 `~/.simonk/state` 가 되고, 프로젝트 안의 옛 `.claude/skills/gstack` 은 그대로 알아본다. 의존성은 고정된 `bun.lock` 으로만 설치한다. 상태는 `~/.simonk/state`, 업데이트 확인·자동 업그레이드·텔레메트리는 끄고 다시 읽어 확인한다. 미리보기 기본. 테스트 11개 + 런타임 참조 검사 2개(CI 포함). 스킬은 작업 중인 저장소 안의 도구(browse·design·pdf·skill-start 대체 경로)를 더는 실행하지 않는다.
  - 스킬: 28개를 이 PC 가 실제로 쓰던 1.91.9.0 본문으로 다시 들여오고(설명·버전·평가 케이스는 SimonK 것 유지), 9개를 새로 이식: `pr-review`(upstream `review` — 레포 개발용 `review` 와 이름이 겹쳐 바꿈), `make-pdf`, `diagram`, `document-generate`, `scrape`, `context-save`, `context-restore`, `test-audit`, `deslop-shared-libs`. upstream `spec` 은 SimonK 플러그인에 같은 이름이 있어 들이지 않았다.
  - 설치·상태 경로를 `~/.simonk/runtime`·`~/.simonk/state` 로 바꾸고, 설명의 "(gstack)" 표시·upstream 생성 배너·업그레이드 안내를 정리했다. `open-gstack-browser` → `open-browser`.
  - 안전 스킬 5개(`careful`·`freeze`·`guard`·`unfreeze`·`investigate`)는 5플러그인 안전 투영이 훅 문구와 freeze 상태 기본값(`$HOME/.gstack`)을 고정하고 있어 이번에는 바꾸지 않았다. `~/.simonk/state` 로 옮기는 일은 따로 검토한다.
  - CI: `skills-src/VENDORED.md` 목록의 스킬만 E007(본문 길이)·E008(TODO 표기)을 면제한다(검증기 docstring 의 의도). 검증기는 코드 블록 안의 링크를 링크로 보지 않는다.
  - `vibe` 2.20.1: gstack 출신 스킬 감지가 새 런타임·상태 경로도 잡는다.
  - 개수: skills-src 138 → 146, 5플러그인 183 → 191(core 64 · stack 64 · design 24), Codex판 178 → 186.

- **`simon-motion-reference` 1.0.0 (SimonKDesign)** — 모션그래픽·코드 렌더 영상을 만들기 전에 prompt-motion.com 태그·항목·가이드 글에서 레퍼런스 2~3개를 링크와 만든 사람 표기로 보여 주고, 도구(HTML+Playwright·Remotion·HyperFrames·Three.js·Manim)와 비트맵을 정한 뒤 AI 티 줄이기 규칙으로 만든다. 사이트 신호(`use=reference`)에 맞춰 원문 통째 복사와 외부 스킬 자동 설치는 하지 않는다. Simon 요청(2026-10-19).
- **Codex 마켓플레이스 공개(허브 D-88 2단계 확정)** — `.agents/plugins/marketplace.json`이 dist의 `codex/plugins/<Owner>`(Codex판 177스킬, 안전 스킬 5개 제외)를 가리킨다. 확정 근거(격리 CODEX_HOME, 모델 턴 0): dist 1.793.0을 GitHub에서 설치하면 app-server `skills/list` 177(59/57/7/22/32)·안전 0·오류 0, `.claude-plugin`·`.simonk-runtime` 없음, Codex판 고지 확인. 1.777.0 Claude 빌드 설치본은 카탈로그 갱신 뒤 `codex plugin add` 재실행으로 Codex판으로 교체된다. 롤백 리허설: 고지 문구 변경 게시(1.796.0, Codex 7c036566) 뒤 main revert(#150)로 더 높은 버전에 이전 내용(2879e3ab)을 재출하. README 한·영에 Codex 설치·갱신·이전 안내.
- **Codex 안전 부분집합을 dist에 함께 게시하는 코드 (D-88 2단계)** — `codex_safe_subset.py` 영수증 schema 2: 다섯 플러그인의 `.claude-plugin/`을 빼고, SimonKCore·SimonKStack Codex 매니페스트의 Claude 전용 안내(Windows 전용 훅·레거시 `claude plugin install`)를 "Codex판에는 Claude Code 전용인 … 안전 스킬이 없다" 한 문장으로 바꾸며(원본은 `replaced_members`에 남아 verify가 다시 유도), version 무관 `content_digest`를 싣는다. `dist_release.py`는 RELEASE.json schema 2(`codex_content_digest`), 두 digest가 모두 같을 때만 skip, 승인 schema 2가 Codex digest까지 맞아야 게시(`codex-content-not-approved`, schema 1 승인은 schema 1 기록만), `stage`가 `codex/plugins/<Owner>/…`·`codex/subset.json`을 쓴다. 워크플로는 부분집합 트리를 두 번째 artifact로 올려 게시 job에서 다시 검증한다. 커밋된 승인 기록과 Codex 카탈로그(`.agents/plugins/marketplace.json`, 0개)는 바꾸지 않았다 — 승인은 머지 뒤 별도 PR, 카탈로그 전환은 호스트 확인 뒤.
- **5플러그인 릴리스 버전과 Windows dist CI (D-76 2·3단계)** — 새 `scripts/dist_release.py`가 빌드한 커밋의 전체 이력 커밋 수 N으로 릴리스 버전 `1.<N>.0`을 계산한다. main에 커밋이 더해지면 반드시 커지고, 같은 커밋은 늘 같은 version·같은 바이트를 만들며, pin만 바꾼 커밋도 새 version을 받는다. 얕은 clone은 N을 적게 세므로 거부한다(이 PC 공유 clone 561 대 GitHub main 754). `plugin_bundle.py build --release-version`은 다섯 plugin.json·self-marketplace version을 이 값으로 쓰고, pin 원본 version 이하·SemVer 본체가 아닌 값을 거부한다. 기존 `-vibe.018825543742` 표시는 SemVer가 아니고 `0.1.0`보다 낮게 정렬됐다. 영수증 `bundle.json`에 `release.content_digest`(source digest·다섯 pin 커밋·safety projection·version 칸을 비운 출력 파일 전체)를 기록하고 `verify`가 다시 계산한다. 옵션을 빼면 기존 로컬 후보 표시를 그대로 만든다. 새 `.github/workflows/five-plugin-dist.yml`(windows-latest; main push·workflow_dispatch·관련 경로 PR)은 autocrlf=false로 받고, 다섯 pin을 공개 GitHub에서 고정 커밋으로 받아(이 PC에서 같은 절차로 받은 5개가 로컬 `plugin-pins-lf`와 바이트까지 일치) 빌더 4개를 돌린 뒤, 그 트리에 경로 감사 2종과 패키지된 안전 런타임 테스트를, 병렬 job에서 번들·Codex·안전 훅/런타임 테스트를 돌리고 영수증을 artifact로 남긴다. `dist` 게시 job(같은 내용 건너뜀·낮은 version 거부·강제 push 없음·동시성 그룹 직렬화)은 저장소 변수 `SIMONK_DIST_PUBLISH`와 D-33 hold 제거 전까지 꺼져 있다. 롤백은 main에서 revert해 이전 콘텐츠를 더 높은 version으로 재출하한다. marketplace.json·D-33 펜스 테스트는 바꾸지 않았다. 로컬에서는 `test_dist_release.py` 18건과 워크플로 YAML·PowerShell 구문만 확인했고, 후보 빌드와 `test_plugin_bundle`(새 5건 포함)은 GitHub CI에서 돌린다.
- **배포 트리 절대경로 게이트 `scripts/shipped_path_check.py` (허브 D-76 1단계)** — 후보에 그대로 실리는 `skills-src/` 추적 파일 전부와, 빌드된 후보의 검증된 멤버 전부에서 이 PC 고유 절대경로를 찾는다: 구체 사용자 이름이 든 홈 폴더(`C:\Users\<이름>`·`/c/Users/<이름>`·`/mnt/c/Users/<이름>`·`/home/<이름>`·`/Users/<이름>`), 이 워크스테이션의 작업 루트(`MACHINE_ROOTS`: `Coding Infra`·`Coding`·`2ndB` 등, 모든 드라이브 표기), 그로부터 나온 Claude 프로젝트 폴더 이름(`E--Coding-Infra`). 자리표시자(`<name>`·`me` 등)·`$HOME`/`~`·시스템 폴더는 통과한다. 예외는 `scripts/shipped_path_exceptions.json`에 파일·리터럴·정확한 개수·출처(`source`/`official`)·이유로 적는다. 하나라도 늘면 실패하고, 소스가 고쳐져 줄면 오래된 예외로 실패한다. `candidate_path_audit.py`가 같은 검사를 돌려 `machine_paths`가 있으면 `incomplete`를 낸다(일치한 텍스트는 출력하지 않는다). 회귀 테스트와 실제 소스 트리 검사는 CI Windows 잡이 이미 돌리는 `scripts/tests/test_candidate_path_audit.py`에 넣었다. 한계: 사용자 홈 규칙은 일반 규칙이지만 작업 루트 규칙은 이 PC의 루트만 안다(새 루트가 생기면 `MACHINE_ROOTS`에 추가).
- **Windows 사용자 홈 설치 파이프라인 `scripts/windows/`** — 세션 스크래치패드에만 있던 D-59~D-71 설치 래퍼 셋(후보 빌드·정션 8개 전환·실폴더 교체)을 하드코딩 경로 없이 레포로 옮기고, `update-local.ps1` 한 명령으로 묶었다. 기본은 미리보기이고 `-Apply`로 설치한다. 이미 최신인지는 sha만이 아니라 후보 입력 경로의 git diff와 정션 8개 설치 바이트 대 main blob 비교로 판정한다. 빌드가 필요하면 여유 메모리(기본 3 GB)를 먼저 보고, 같은 main 후보가 있으면 영수증 재검증 후 재사용한다. 원본의 안전 성질(후보 존재 시 거부, 패키지 4개 검증, 전환 전후 토폴로지·digest 확인, `flat-link-archive`로 이동만, 실패 시 자동 롤백, Codex `/vibe` 줄 동기화, 열린 run·진행 중 시도·halted 거부)을 유지하고, 설치 후 selftest·config·버전 검증이 실패하면 그 실행의 변경을 모두 되돌린다. 실폴더는 `git cat-file --batch`로 blob 바이트를 받아 id를 검증한 뒤 교체한다. 새 `scripts/tests/test_windows_update_local.py` 11건은 임시 홈·임시 레포만 쓴다. 이 PC에서는 미리보기만 실행했고 `-Apply`, 실제 후보 빌드, 첫 설치 경로의 실기 검증은 하지 않았다.
- **`/vibe` 2.14.0 현행 세대 Orca 레인 등록(D-67)** — `claude-opus-5-5`(flag · low~max)와 `gpt-6.1-sol`(flag · minimal~xhigh)을 옛 레인 옆에 추가하고, 우선순위 목록·코딩 목록·종합 고정(`claude-opus-5-5` @max)·코디네이터(`gpt-6.1-sol` @xhigh)를 새 키로 옮겼다. 옛 키는 원장 호환을 위해 남겼고 `gpt-5.6-sol` 은 C 클래스 끝 폴백이다. 두 레인은 등록만 됐으며 읽기 전용 canary와 계정/과금 인증서 전까지 `pending-transport-and-canary` 다. $0 게이트·G5·런치 인증서가 기존 flag 레인과 똑같이 걸린다는 테스트를 붙였다. 오프라인 테스트만 실행했다.
- **`/qa` 2.1.0 실행 증거 검증기** — 요구사항별 필수 검사, 독립 계약 SHA-256, 정확한 빌드/환경, 파일 해시를 대조한다. 누락·실패·미실행·skip·오래된 증거를 차단하며 고위험 기능은 부정/경계/복구 검사와 별도 사람 검토 기록이 필요하다. 33개 회귀 테스트를 Linux·Windows CI에 연결했다.
- **`/vibe` 2.13.0 QA 완료 게이트** — 변경/coding/qa run은 `bind-qa`의 불변 기준과 실제 검증기 통과 없이 완료되지 않는다. `check-qa` 이후 증거가 바뀌어도 `complete`에서 재검사하고, 기존 독립 리뷰·비용 정산 조건을 유지한다. QA helper는 검토한 코드 해시로 고정한다. 신규 14개 상태/CLI 회귀, 설치 Codex410·Claude 상태관리67·QA33 PASS. 로컬 설치 세 경로와 복구 백업은 `docs/INSTALL.md` 첫 절에 기록했다. 모델 생성·제품 E2E·테스트 실행자 인증이나 배포 허가는 주장하지 않는다.
- **`/vibe` 2.12.42 실행별 Gstack 상태 격리** — `/vibe`가 Gstack 스킬을 실행할 때 실행마다 별도 Gstack 상태 폴더(`<DB 폴더>/gstack-runs/<run ID sha256 앞 32자>`)를 쓰고 텔레메트리·업데이트 확인을 끈다. 새 `run_state.py gstack-env --run <id>`는 DB를 만들지 않고 개인 `~/.gstack`(텔레메트리 community·update_check 기본 true)을 읽거나 바꾸지 않으며, `GSTACK_HOME`·`GSTACK_STATE_DIR`·`GSTACK_STATE_ROOT`를 같은 값으로 묶은 `export`/PowerShell 줄을 출력한다. 첫 사용 때 설정과 온보딩 표시 파일을 만들고, 재진입 때 설정을 `gstack-config get`과 같이(마지막 `key:` 줄, LF로만 줄 분리, 따옴표 유지, `off`/`false` 정확 일치) 읽어 다르면 `GSTACK_ISOLATION_CHANGED`로 멈춘다. 인벤토리는 SKILL.md 바이트(가려진 대안 포함)가 `skills/gstack/bin/`·`~/.gstack`·`$HOME/.gstack`을 참조하면 `gstack: true`로 표시해 SimonK 플러그인에 묶인 Gstack 스킬도 잡는다. 이 필드는 `inventory_digest`에서 빠지므로 Gstack 스킬을 고르지 않은 계획의 digest는 그대로다. 계획은 argv 어느 요소든 Gstack bin을 가리키는 로컬 도구 handoff에 `gstack_isolation`을, Gstack 스킬을 고른 호스트·Orca 노드에 설치 경로와 무관한 export 접두 지침을 붙인다(Orca는 환경변수를 넘길 수 없어 최선 노력). 바인딩된 미완료 Orca 노드의 Task spec이 바뀌면 `refresh`가 `TASK_SPEC_CHANGED`로 거부한다. 업그레이드 전에 초안 preparation은 finalize해야 하고, Task spec이 바뀐 등록 실행은 취소 후 새로 계획해야 한다. 토론 문단은 §35 결정 기록을 4개 벤더 좌석을 앉히고 빈 좌석은 시뮬레이션 대신 기록하는 `/ai-debate` 0.2.0 이상에서만 만들도록 맞췄다. 격리는 지시 수준이다: 실행 중 `gstack_isolation`을 읽는 코드가 없고, 이 저장소의 Gstack 파생 SKILL.md 35개에는 쓰기 명령·리다이렉트 뒤에 `~/.gstack` 경로가 오는 줄이 274개(정규식 집계) 있으며, 일부 Gstack bin(`gstack-detach`·`gstack-skill-start`·`gstack-repo-mode`)도 `$HOME`을 직접 참조한다. `repo_mode: unknown`은 저장소 분류기를 꺼서 solo 저장소도 collaborative처럼 동작한다. 오프라인 테스트만 통과했다. 실제 Gstack 실행, Orca 작업자 준수, Claude Code Stop 훅 상속은 검증하지 않았고 `gstack-runs` 자동 정리는 없다.

### Removed
- `gstack-upgrade` — 런타임 갱신은 `runtime/RUNTIME.json` 고정 버전을 올린 뒤 `python scripts/install_runtime.py --apply --force` 로 한다.

### Changed
- **`/vibe` 2.20.0 — 단순 코딩은 Sonnet 5.5, 복잡한 코딩은 Opus 5.5 xhigh(D-106, Simon 지시)** — 코딩 레인 `claude-opus-5-5` → `claude-fable-5-1` → `claude-sonnet-5-5`, 코딩 공정의 Opus 기본 effort xhigh(`PROCESS_EFFORTS`), 중앙 계획기는 CODE_COMPLEX 의 Opus 를 xhigh 로만 받는다. task-fit CODE_SIMPLE 은 Sonnet 0순위.
- **`/vibe` 2.19.0 · ai-debate 0.2.8 — Sonnet 5.5 재진입(D-103, Simon 지시)과 Gemini 4 Argon 등록(D-105)** — 코딩 레인이 `claude-opus-5-5` → `claude-sonnet-5-5` → `claude-fable-5-1` 이 됐고 task-fit 정책 CODE_COMPLEX·WRITING 에 Sonnet 5.5 가 돌아왔다(측정이 아니라 소유자 지시). 레지스트리 주간 재확인 `2026-10-18.1` 로 `gemini-4-argon` 을 등록했다(레인 없음). agy 1.4.1 이 `gemini-3.1-pro` 를 목록에서 빼 0턴에 거부하므로 ai-debate Gemini 좌석 기본값을 `gemini-4-argon-high` 로 바꿨다.
- **`/vibe` 2.18.0 보안 생성물 게이트 폴백을 `gpt-6-astra` @xhigh 로 확정(허브 D-102, Simon 판정)** — D-101 이 남긴 미결을 정했다. 고정 배정은 그대로 `gpt-daybreak-blue-latest` @xhigh 이고, 그 레인이 설 수 없을 때만 `gpt-6-astra` 가 게이트를 맡는다(`FIXED_FALLBACKS`). 중앙 계획기는 호스트의 요청이 아니라 제시받은 후보를 거부한 자기 기록으로 사유를 만든다: 게이트 단계에 제시된 Daybreak Orca 후보가 전부 가용성 사유(`MODEL_NOT_ACTIVE` 등)로 거부됐을 때만 단계에 `gate_fallback` 을 남기고, 그 기록이 있을 때만 레인 표가 `FIXED_LANE_OVERRIDDEN` 과 `G1_SEC_SAME_MODEL` 을 내지 않는다. packaged registry 경로에서는 그래서 지금 `gpt-6-astra` 가 게이트를 맡는다(2.17.0 에서는 막혀 있었다). G1(코딩 벤더 ≠ 게이트 벤더)·계획기의 Daybreak 차단·$0·G5·인증서 게이트는 그대로다. Simon 이 먼저 말한 Opus 폴백은 채택하지 않았다(코딩과 같은 모델이 자기 산출물을 검사하게 된다). 같이: 계획기가 직접 Codex CLI 후보에서 철회된 GPT 다섯 모델과 `gpt-6-astra` 의 xhigh 밖 effort 를 거부한다(호스트 세션 자신의 모델은 제한하지 않는다). 한계: 폴백 상태에서는 한 모델이 두 보안 질문에 모두 답한다. canary: `gpt-6-astra` @xhigh 가 같은 결함 4개 샘플에 `GATE: BLOCK` 을 정확히 냈다(run `run_3607f8833d7e`, 심은 샘플 1건). 단위 439·`tests/` 157·selftest 282/0.
- **`/ai-debate` 0.2.7 OpenAI 좌석 기본 모델을 `gpt-6-astra` @xhigh 로(허브 D-101, Simon 지시)** — "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh." 에 따라 Codex 좌석 기본값을 `gpt-6.1-sol` @xhigh 에서 바꿨다(`scripts/debate.py` `DEFAULTS`, `references/seats.md`). 좌석 호출 형식·쿼터 확인·결석 규칙은 그대로다. 실제 호출 canary 는 돌리지 않았다 — 다음 토론의 Codex 좌석 `meta.json` 모델 값으로 확인한다.
- **`/vibe` 2.17.0 GPT 쪽은 `gpt-6-astra` @xhigh 만, 보안 생성물 게이트는 Daybreak 로 복귀(허브 D-101, Simon 지시)** — 지시 원문: "gpt 6.1 sol은 너무 느려서 빼기로 결정. 기획단계 gpt astra xhigh와 opus 5.5. 단순작업 sonet 5.5", "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자.", "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh." (토론 없음). `gpt-6.1-sol`·`gpt-6-luna`·`gpt-5.6-sol`·`gpt-5.6-terra`·`gpt-5.6-luna` 를 라우팅에서 철회했다: 레인 키는 원장 호환용으로 남고 새 계획에 넣으면 `LANE_WITHDRAWN` 이다. 결함 때문이 아니라 소유자 지시다(`gpt-6-luna` 는 D-91, `gpt-6.1-sol` 은 D-67·D-98 canary 를 통과했다). `gpt-6-astra` 는 사다리 std = top = xhigh 로 고정했고 off-ladder 와 codex 직행 argv 로도 다른 effort 가 열리지 않는다. A 클래스는 `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5`(전부 claude 라 claude 가 한도에 닿으면 A 작업은 멈춘다), C 클래스는 1순위 → `claude-opus-5-5` → `gpt-6-astra`, 코디네이터는 `gpt-6-astra` @xhigh(인가 게이트·B 1순위와 같은 모델이라 겸임 경고가 자주 뜬다). 보안 생성물 게이트는 `gpt-daybreak-blue-latest` @xhigh 로 되돌렸다(D-98 을 같은 날 뒤집음). 제공사의 폐기 표시·레지스트리 `lifecycle: deprecated`·계획기 `MODEL_NOT_ACTIVE` 는 그대로이고, `LANE_DEPRECATED` 만 고정 공정 `security-artifact-gate` 의 고정 effort 한 자리를 연다(그 밖은 그대로 막힌다). 그래서 packaged registry 를 쓰는 중앙 계획기 경로에서는 게이트가 계속 막힌다. 고정이지 동작이 아니다. G1·G1_SEC_SAME_MODEL·쿼터/과금 게이트는 바꾸지 않았다. `references/security-artifact-gate.md` 에 실행 전 규칙(Codex 카탈로그에 별칭이 없거나 출력이 비거나 차단되면 게이트 실패)과 미결 항목을 적었다: Simon 이 말한 Opus 폴백은 G1 과 충돌해 구현하지 않았고 판정 대기다((a) Opus + 그 경우만 G1 완화, (b) `gpt-6-astra` 가 두 게이트 + 그 경우만 G1_SEC_SAME_MODEL 완화). shadow task-fit `2026-10-12-shadow.2`: GPT 행은 `gpt-6-astra` xhigh 뿐, CODE_SIMPLE 은 Haiku 5.5 → Sonnet 5.5 → Opus 5.5(Sonnet 복귀는 지시 때문이지 Artificial Analysis 재측정 때문이 아니다). registry `2026-10-12.3`: 철회 다섯 건 `held-withdrawn-by-owner`, Daybreak `keep-security-pin-resolve-per-run`. canary(오케스트레이터, run `run_b08adccb4ec8`, `ctx_41243c1a0d26`, 15:19~15:20 KST): requested == effective(`gpt-daybreak-blue-latest`, xhigh), 심은 결함 4개에 `GATE: BLOCK` 정확히, 심은 샘플 1건이며 별칭은 예고 없이 사라질 수 있다. 코디네이터로서의 astra 와 A 클래스 순서 변경은 canary 를 돌리지 않았다. Orca 밖 경로(host·direct CLI)의 후보 선택에는 이 지시가 걸려 있지 않다(별도 결정 필요). vibe 단위 테스트 436 OK, `tests/` 157 OK, selftest 265/0, skill CI 141 clean.
- **`/vibe` 2.16.0 보안 생성물 게이트 이전(허브 D-98)과 Claude Haiku 5.5 A 클래스 폴백(허브 D-99)** — D-98: OpenAI가 `gpt-daybreak-blue-latest` 별칭을 폐기 표시해(종료일·대체 ID 미공지, 계획기는 이미 `MODEL_NOT_ACTIVE`) 보안 생성물 게이트의 고정 레인을 `gpt-6.1-sol` @xhigh로 옮겼다. G1(코딩 벤더 ≠ 게이트 벤더)과 G1_SEC_SAME_MODEL(생성물 게이트 ≠ 인가 게이트 `gpt-6-astra`)은 그대로다. cyber 전용성은 잃었고, 새 `references/security-artifact-gate.md`의 방어 루브릭(CWE-89·78·22·502·798·327·918, 인증·인가 우회, 파일·권한 처리), 출력 형식(`GATE: BLOCK`/`GATE: PASS` + 발견마다 한 줄), fail-closed 규칙(빈 출력·차단·첫 줄 누락·모호한 판정은 FAIL)으로 보완하지만 동등성은 미증명이다(canary는 심은 샘플 1건). 이 규칙은 게이트 출력을 읽는 쪽이 적용하며 출력을 파싱하는 코드는 없다. 옛 키는 원장 호환용으로 남고 새 배정은 `LANE_DEPRECATED`로 막힌다. cyber 모델이 계정 카탈로그에 나타나면 같은 canary 뒤 1단 기록으로 옮긴다(자동 승격 없음). 게이트와 코디네이터가 같은 모델이 되어 코딩 라운드에 겸임 경고가 뜬다(코디네이터는 그대로). D-99: `claude-haiku-5-5`를 레지스트리에 등록하고(2026-10-07 출시, 1M 컨텍스트, effort low~max·기본 medium, 프롬프트 10만 토큰 이하 $0.10/$0.50·초과 $0.50/$2.50 두 가격 구간) A 클래스를 `gpt-6-luna` → `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5`로 바꿨다. 선두 레인이 아니고 Sonnet 5.5도 남는다. 큰 입력·10만 토큰 초과 입력·쿼터 절감은 미측정이다. 두 건 모두 오케스트레이터가 먼저 돌린 읽기 전용 Orca canary(run `run_8f7a27febc38`)를 통과했고, registry 2026-10-12.2에서 `pending-transport-and-certificate`다(런치 인증서 전까지 동작 레인이 아니다). vibe 단위 테스트 434 OK, selftest 215/0.
- **`/vibe` 2.15.7 모델 레지스트리 재확인(2026-10-12), 제공사 사실 3개 반영** — 10-13 12:45 만료 전에 레지스트리 출처 28개·task-fit 출처 9개·폐기 페이지 6개를 모델 호출 없이 다시 읽고(전부 첫 요청 HTTP 200) 로컬 CLI 카탈로그와 대조했다. 사실 필드 232개는 고치기 전 일치 227·불일치 3·확인불가 2 였고, 바뀐 제공사 사실 3개를 고친 뒤 일치 230·불일치 0·확인불가 2 다: `claude-sonnet-5-5` 캐시 읽기 가격 0.2 → 0.1(Anthropic 10-07 인하), `gpt-daybreak-blue-latest` lifecycle active → deprecated(OpenAI 가 alias 를 폐기 표시, 종료 일자 미공지 — 이제 `MODEL_NOT_ACTIVE` 로 막힌다), `gemini-3.8-flash` 출처 갱신일 2026-10-09. 새 GA 모델 Claude Haiku 5.5(`claude-haiku-5-5`, 10-07)는 등록하지 않고 관측으로만 적었다. 레인 라우팅·`legacy_lane_migration`·task-fit 순위는 그대로다. `checked_at` 2026-10-12 11:43:08 KST(만료 2026-10-19 11:43:08), task-fit 2026-10-19 11:48:51까지.
- **`/vibe` 2.15.6 모델 레지스트리 재확인(2026-10-06)** — 10-12 14:17 만료 전에 레지스트리 출처 28개·task-fit 출처 9개·폐기 페이지 6개를 모델 호출 없이 다시 읽고(전부 첫 요청 HTTP 200) 로컬 CLI 카탈로그와 대조했다(사실 필드 232개 중 일치 230·불일치 0·확인불가 2). 제공사 사실 변경 0, `checked_at` 2026-10-06 12:45:26 KST(만료 2026-10-13 12:45:26), task-fit 2026-10-13 12:50:44까지.
- **Grok Bot 화면 작업 권한 전부 허용 — `vibe-bot` 0.10.0 (D-93, Simon 2026-10-06)** — 과제 목표에 필요하면 봇이 로그인·계정 생성·결제·제출·게시·삭제·권한 변경까지 승인을 묻지 않고 진행한다. 콘솔 과제서의 기본 금지 버튼은 없어졌다. 멈춤 지점은 2단계 인증 코드, 봇 컴퓨터에 저장되지 않은 로그인, 과제가 막은 버튼, 지시와 다른 화면만 남는다. 막아야 할 과제에는 `--read-only`(신설)·`--forbid`·`--allow-change`를 쓴다. B2는 이제 코드·레포·DB 작업(`git push/merge`, `rm -rf`, `drop table`)만 막는다. C2(되돌릴 수 없는 동작 보고)는 결과를 불합격시키지 않고 `notices()` 알림으로 Simon에게 보인다. 과제서는 결제 금액·항목을 결과에 적게 한다. 그대로인 것: 비밀번호·토큰을 과제서·버스·결과에 쓰지 않는 B1, 회사 기밀 B3, CLI 일은 /vibe라는 B8, 전송 승인과 봇 자체 사용량의 초과 과금 금지. 봇 조직 규정·`bots.json`의 승인 문구도 함께 바꿨다.
- **`/vibe` 2.15.5 A 클래스를 현행 세대 레인으로 전환(Simon 지시 2026-10-05)** — "5.5로 전환해. 최신모델을써야지 왜 구모델을씀?"에 따라 A 클래스를 `gpt-6-luna` → `claude-sonnet-5-5` → `claude-opus-5-5`로 바꿨다. D-67과 같이 새 Orca 레인 두 개를 옛 키 옆에 추가했다: `claude-sonnet-5-5`(flag · Orca low~max · 사다리 medium/high, xhigh·max는 토큰 폭증이라 정책 밖)와 `gpt-6-luna`(flag · Orca minimal~xhigh · 사다리 low/medium). 옛 `gpt-5.6-luna`·`claude-sonnet-5`는 원장 호환용(우선순위 밖)이다. registry 2026-10-05.3에서 Sonnet 5→5.5 이전을 D-90 보류에서 `pending-transport-and-canary`로 되돌렸다(레인에 대한 Simon 지시 우선). D-90의 task-fit 제외는 그대로다. 두 레인은 등록만 됐고 읽기 전용 canary와 계정/과금 인증서 전이며, $0 게이트·G5·런치 인증서가 옛 레인과 똑같이 걸린다는 테스트를 붙였다. 오프라인 테스트만 실행했다. D-91 읽기 전용 Orca canary 통과(두 레인 모두 requested == effective, 세션 기록 모델 일치) → `pending-transport-and-certificate`.
- **`/vibe` 2.15.4 Sonnet 5.5를 task-fit 정책에서 제외(허브 D-90)** — Artificial Analysis가 Sonnet 5.5를 모든 effort에서 지능 대비 작업당 비용 프런티어 밖으로 평가해, shadow task-fit 네 프로필에서 뺐다. CODE_SIMPLE 0순위 gpt-6.1-sol·gpt-6-sol, 2순위에 claude-opus-5-5 medium, WRITING 0순위 claude-opus-5-5. Sonnet 5→5.5 레인 이전은 재개 조건을 적은 보류. 옛 Sonnet 5 A 클래스 폴백 레인(D-28)은 유지.
- **레거시 설치 경로 보관 (허브 D-87 PR-B)** — 판정 후속("버전 하한 상수 고정, 루트 `skills/`·`plugin.json`·낡은 진입점을 `_archive`로, 배포 문서 최신화")을 반영했다. 지우지 않고 `git mv`했으므로 revert로 되돌릴 수 있다. 루트 `skills/`(스킬 68개)와 `.claude-plugin/plugin.json`(레거시 `simonk-stack` 0.1.0, 마지막 변경 `4b02423`)은 `_archive/legacy-root-plugin-0.1.0/`로, 옛 `scripts/install.sh`·`scripts/setup-repo.sh`·`templates/bootstrap-session-start.sh`·`templates/bootstrap-settings.json`·`scripts/tests/test_no_install_marker.py`(CI 밖)는 `_archive/legacy-install/`로 옮겼다. 각 폴더에 README를 두었다. 새 `scripts/install.sh`는 `--offline-package` 분기(`skill_release.py materialize`, 기존 바이트 그대로)와 `--help`만 받고, 그 밖의 인자는 은퇴 안내 한 줄을 stderr에 쓰고 exit 2로 끝난다(LF·실행 비트 유지). `scripts/dist_release.py`는 루트 plugin.json을 읽지 않고 상수 `LEGACY_FLOOR = "0.1.0"`을 하한으로 쓴다. `legacy_floor` 출력과 거부 규칙은 같다. `.github/validate.mjs`는 루트 plugin.json 대신 카탈로그 다섯 항목(`git-subdir`·이 저장소 URL·`plugins/<Owner>`·ref `dist`), Codex 카탈로그의 `name`·`plugins` 배열, `.claude-plugin/`·`.github/`의 JSON 파싱과 `.mjs` 문법을 검사한다(깨진 카탈로그 9종 모두 실패 확인). `validate-plugin` push 트리거는 main만 남겼다. CLAUDE.md(SessionStart 정책·디렉터리·검증 명령), README 한·영 11절, MIGRATION.md, `docs/MORNING-START.md`·`USING-IN-OTHER-REPOS.md`·`CODING-ROOT-MIGRATION.md`, `templates/CLAUDE.md`의 옛 설치 안내를 은퇴 안내와 현재 경로(사용자: 마켓플레이스, 이 PC: `update-local.ps1`)로 바꿨다. `docs/INSTALL.md`의 dist 절은 게시 켜짐(변수 true, D-86 승인 기록), hold 은퇴로 고쳤다. `skills-src/`는 dist 빌드 입력이라 건드리지 않았다. 테스트: `test_dist_release` 31, `test_skill_release` 38, `test_main_release_fence` 5, `test_candidate_path_audit` 44, `test_windows_update_local` 11, `test_plugin_bundle` 62 통과, `run_ci.py` 141 PASS, `node .github/validate.mjs` OK.
- **D-33 hold 은퇴와 hold가 막던 경로 제거 (허브 D-87 PR-A, #143)** — 허브 결정 D-87(4벤더 full 토론, 4/4)에 따라 `.claude/hooks/session-start.sh`를 읽기 전용 안내로 줄였다. git·네트워크 명령과 파일 쓰기가 없고, `perspectives.md` 알림과 설치 경로 한 줄만 출력한다. `distribution/main-source-only.hold`, 그리고 main push마다 태그와 GitHub Release를 만들던 `.github/workflows/release.yml`을 지웠다. `scripts/tests/test_main_release_fence.py`는 hold 검사 대신 다섯 가지를 확인한다: 훅에 쓰기·fetch 명령 없음, 임시 홈 무변경, 카탈로그 다섯 dist 항목, hold·`release.yml` 부재와 hold를 읽는 곳 0, GitHub Release를 만드는 워크플로 0.
- **`/vibe` 2.15.3 모델 레지스트리 재확인(2026-10-05)** — 10-11 21:46 만료 전에 레지스트리 출처 28개·task-fit 출처 9개·폐기 페이지 6개를 모델 호출 없이 다시 읽고 로컬 CLI 카탈로그와 대조했다(162필드 중 일치 160·불일치 0·확인불가 2). 제공사 사실 변경 0, `checked_at` 2026-10-05 14:17:43 KST(만료 2026-10-12 14:17:43), task-fit 2026-10-12 14:20:41까지.
- **README를 소개·사용설명서로 다시 씀** — 날짜별 상태 기록이 쌓여 읽기 어렵던 `README.md`(49 KB)를 12개 절로 다시 구성했다: 소개, 다섯 플러그인, 설치·확인, 처음 써 보기, 하고 싶은 일별 스킬 표와 전체 목록, 안전 모드, 업데이트·롤백·제거, 레거시 0.1.0 이전, 문제 해결, AI 사용량 위젯, 개발자 안내(릴리스 경로·Windows flat 설치), 라이선스. D-33 시절 내용이던 `README.en.md`도 같은 구조의 영어판으로 바꿨다. 상대 링크 58개 깨짐 0(스크립트 검사).
- **안전 런타임 테스트 timeout과 flat·플러그인 동시 설치 안내** — `test_safety_runtime`의 하위 프로세스 timeout을 12초에서 45초로 늘렸다(런타임 예산 20초에 트리 정리 대기 5초를 더한 값보다 길게). 느린 CI 러너에서 정상 검사가 먼저 끊기던 flaky 실패가 원인이었다. README에는 flat 설치와 다섯 플러그인을 함께 켜면 스킬이 두 벌로 떠 목록이 잘린다는 실측 안내를 넣었다. 배포 내용(dist)은 바뀌지 않는다.
- **마켓플레이스 카탈로그를 다섯 `dist` 플러그인으로 전환(허브 D-82 마지막 단계)** — `.claude-plugin/marketplace.json`이 레거시 루트 플러그인(`313c04b` pin) 대신 `git-subdir`·ref `dist` 다섯 항목을 가리킨다. 파일은 HTTPS 검증에 쓴 임시 카탈로그와 바이트가 같다(sha256 `24d58b0f3347…`). 검증 내용: 깨끗한 설치, 레거시 이전, 원격 세션, 내용 변경 업데이트, 고버전 롤백, 늦은 옛 빌드 거부. `test_main_release_fence`가 새 형태를 지키고, README 설치 안내를 다섯 플러그인 기준으로 바꿨다.
- **`freeze` 0.2.6 플러그인 해제 출력** — 플러그인 판 `/unfreeze`가 쓰는 안전 런타임 `clear`가 아무것도 출력하지 않아, 문서의 `FREEZE_CLEARED` 줄로 해제를 확인할 수 없었다(D-82 세션 실측). 이제 flat 작성기(`freeze-state.sh clear`)와 같은 줄을 출력한다.
- **dist 트리 artifact에 숨김 폴더 포함** — `upload-artifact@v4`가 기본값으로 `.claude-plugin/`·`.simonk-runtime/`을 빼서, 첫 실제 게시에서 publish job의 재검증이 트리를 거부했다(681/770파일). 두 업로드에 `include-hidden-files: true`를 넣고 테스트로 고정했다.
- **첫 공개 dist 게시 승인 파일(허브 D-82)** — `distribution/dist-publish.allow`가 세션 실측을 마친 후보(source f015e18, content digest 59eaff15…)를 승인한다. 저장소 변수 `SIMONK_DIST_PUBLISH`와 함께 있을 때만 publish job이 dist에 게시하고, 카탈로그는 HTTPS 검증 전까지 레거시를 유지한다.
- **dist 게시 게이트를 D-33 hold에서 분리 (D-82 후속 1)** — 허브 결정 D-82(4벤더 full 토론 `dbt-261005-014138`, 4/4, 심판 Codex 84, 비준 4/4)에 따라 `five-plugin-dist.yml` publish job이 더 이상 `distribution/main-source-only.hold`를 읽지 않는다. 게시 열쇠는 저장소 변수 `SIMONK_DIST_PUBLISH`(job 조건, 그대로 미설정)와 빌드 커밋에 커밋된 승인 기록 `distribution/dist-publish.allow`(결정 코드·세션 실측 후보 커밋·그 content_digest) 둘이다. 새 `dist_release.py gate`가 RELEASE.json과 대조해, 기록 없음·다른 콘텐츠·조상이 아닌 후보 커밋이면 트리를 받기 전에 거부한다(exit 1, 형식 오류·얕은 clone은 exit 2). 승인 파일은 아직 없다. hold 파일과 나머지 독자(SessionStart 홈 복사, `release.yml` 태그·릴리스)는 바꾸지 않았고 카탈로그는 레거시 `313c04b` 고정 그대로다. `test_dist_release`에 게이트 8건·워크플로 배선 4건을, `test_main_release_fence`에 hold 독자가 두 파일뿐인지와 카탈로그 단일 레거시 항목 확인을 더했다. INSTALL.md dist 절에 두 열쇠와 D-82 순서(세션 확인 → 카탈로그 유지한 dist 게시 → HTTPS 검증 → 카탈로그 전환)를 적었다. 변수 설정·dist 게시·카탈로그 변경은 하지 않았다.
- **`docs/INSTALL.md` 기간 분할 (Simon 지침 §0-1, 400KB 상한)** — 2026-09-27 ~ 2026-09-30 최상위 기록 19절(`###` 42개 포함, 245,583바이트)을 `docs/install/INSTALL-2026H2.md`로 한 글자도 바꾸지 않고 옮기고, 그 자리에 보관 파일 안내 절을 넣었다. INSTALL.md는 389,046 → 144,013바이트(LF 기준, 37%), 보관 파일은 245,959바이트가 됐다. 머리말·`update-local.ps1` 갱신 절차·2026-10-01 이후 기록·소스 오버레이와 5플러그인 절차 절·One-shot 설치 이하 참고 절은 INSTALL.md에 남겼다. 5플러그인 절 안의 09-27 하위 기록은 절차와 섞여 있어 옮기지 않았다. 옮긴 절을 가리키던 README 앵커 링크 7개와 `docs/skill-selection-validation.md` 링크 2개를 새 파일로 고쳤다. 스크립트 검증: 옮긴 텍스트와 빠진 텍스트의 SHA-256 일치, 원본 재조립 일치, 원본 제목 110개 누락·중복 0, 앵커 변경 0, 링크 27개 해석.
- **`/vibe` 2.14.2 D-67 Orca canary 통과 기록** — 2026-10-04 13:19~13:27 KST 읽기 전용 canary(Orca 1.4.218, run `run_92ff481d8b2f`, 레인마다 워커 1개)에서 `claude-opus-5-5`@high 와 `gpt-6.1-sol`@xhigh 모두 `launch.requested` 와 `launch.effective` 가 같았다(argv·세션 기록 일치, `gpt-6.1-sol` 의 응답 자기보고는 계열명 `gpt-6` 이고 서버측 모델은 따로 확인하지 못했다). 두 워커는 정지했고 PID 소멸을 확인했다. registry `legacy_lane_migration` 에서 후보가 두 레인인 4개 항목(`claude-opus-5-5`·`claude-opus-5`·`gpt-6.1-sol`·`gpt-5.6-sol`)만 `pending-transport-and-certificate` 로 바꿨고, 평가 보류인 `gpt-5.6-terra` 와 `checked_at` 은 그대로다. native send 보류와 Orca 런치 계정/과금 인증서 부재 때문에 두 레인은 여전히 동작 레인이 아니다. `orca-workflow.md` 에 운영 주의 3건(워커 전권 모드, Codex `service_tier="priority"` 상속, 과제문의 `worker_done` 허용 필요)을 적었다. 오프라인 테스트만 실행했다.
- **`investigate` 설치 대상 은퇴 · `freeze`/`guard` 0.2.1 Windows 경고 (D-68)** — 허브 결정 D-68(4벤더 quick 토론 `dbt-261004-033806`, 4/4, 심판 Grok, 확신도 70)에 따라 `skills-src/investigate`를 설치 대상에서 뺐다. 단일 원본은 gstack 1.91.9 설치본 `~/.claude/skills/investigate`이며 수정하지 않는다. 폴더는 지우거나 옮기지 않고 `.simonk-no-install` 표식을 두었다. `scripts/install.sh`(루트 `skills/`·플러그인 캐시·폴백 전부, `--force` 포함), `scripts/setup-repo.sh`(대상 레포 복사와 그 안의 vendored 훅), `.claude/hooks/session-start.sh`(변경 감지·`SIMON_STACK_FORCE_SYNC=1`에서도)가 표식 있는 이름을 복사하지 않는다. 5플러그인 후보·오프라인 오버레이·Codex subset은 개수와 안전 투영 입력을 바꾸지 않으려고 그대로 둔다. `freeze`·`guard` 본문 Setup 첫 줄에 고정 경고 "Windows에서 investigate 잠금 금지. 편집이 전부 막히면 /unfreeze."를 넣었다(훅·스크립트 로직 변경 없음). 재개 조건(30일 안 실제 호출 3회, freeze·guard와 겹친 deny-all 또는 경계 밖 허용 1건, 훅 상주 실측)은 `skills-src/VENDORED.md`에 적었다. 새 `scripts/tests/test_no_install_marker.py` 5건은 install.sh·setup-repo.sh를 통째로, SessionStart·vendored 훅 복사 루프를 잘라 임시 폴더에서 실행한다. 가드 없는 origin/main 스크립트에서는 4건이 실패했다. 실제 설치·후보 조립·Claude Code 훅 경유 검증은 하지 않았다.

### Fixed
- **`scripts/test_model_router_integration.py`도 같은 원인으로 고치고, 세 묶음을 CI에 넣음** — 공용 fixture가 low effort의 host 후보로 바뀐 뒤(b9f5f7b) 과제 유형별 수요(routine·reasoning·critical)와 effort가 어긋나 18개 subtest가 HOST_EFFORT_MISMATCH로 실패했다. 과제 유형의 수요 하한에서 effort를 계산하는 래퍼로 고쳤다(planner 규칙은 그대로, 9건 OK). entrypoint·model-router 통합·multi-terminal-dispatcher 테스트는 어느 워크플로에서도 돌지 않아 오래 묻혀 있었으므로 `skills-ci.yml` Windows job에 세 단계를 추가했다.
- **CI 밖 테스트 2묶음의 낡은 planner fixture 갱신 — `multi-terminal-dispatcher` 1.1.2** — 두 묶음 모두 제품 결함이 아니라 planner 규칙이 바뀔 때 함께 고치지 않은 fixture였다. ① `scripts/tests/test_simonk_entrypoint.py` 9건 실패(`NO_ELIGIBLE_ROUTE` ← `HOST_EFFORT_MISMATCH`): `b9f5f7b`(2026-10-01)가 공용 `test_orchestrate.candidate()`를 `transport: "cli"`에서 `transport: "host"`·`effective_effort: "low"`로 바꾸면서 같은 파일의 reasoning 단계 테스트에는 `effective_effort="high"`를 붙였지만, 이 fixture를 가져다 쓰는 entrypoint 테스트는 고치지 않았다. 그 테스트의 `CODE_FIX`·`CODE_REVIEW` 단계는 demand 하한이 `reasoning`이라 planner가 effort `high`를 고르고, host는 effort를 바꿀 수 없으므로 `low` host 후보는 2026-09-23부터 있던 규칙에 걸려 탈락했다(demand는 `compile_task_type`이 낮추지 못하게 막는다). host 후보가 처음부터 `TASK_TYPE_MAP` demand에 맞는 effort로 돌게 했고, route `effective_effort` 확인은 `b9f5f7b`가 `test_orchestrate`에 한 것처럼 None에서 그 effort로 바꿨다. ② `skills-src/multi-terminal-dispatcher/scripts/tests/test_dispatch_wave.py` 2건 오류(`PLAN_BLOCKED`): 로컬 선행 단계가 `LOCAL_EFFECTS_UNVERIFIED`·`LOCAL_BILLING_UNVERIFIED`로 막혔다. `7543901`(2026-09-28)이 0달러 견적에 `transitive_effects_audited: true`·`billing_mode: "nonmetered"`를 요구하면서 `test_orchestrate`·`test_run_state` fixture만 고쳤다. 같은 두 필드를 넣었다. planner·상태·디스패처 코드는 바꾸지 않았다. 결과: entrypoint 9실패/26 → 0/26, dispatcher 2오류/25 → 0/25(건너뜀 3). `multi-terminal-dispatcher` SKILL.md 1.1.1→1.1.2, `evals/cases.json`은 1.0.0에 머물러 있던 것을 1.1.2로 맞췄다.
- **Codex가 Claude 빌드를 설치하던 경로 차단(허브 D-88, full 4/4)** — Codex CLI 0.160.0은 마켓플레이스 파일을 `.agents/plugins/marketplace.json` → … → `.claude-plugin/marketplace.json` 순서로 찾아, 이 저장소를 Codex에 추가하면 Claude용 dist(안전 스킬 5개와 `.simonk-runtime` 포함)가 설치됐다(격리 CODEX_HOME 실측). D-29는 Codex용은 안전 스킬을 뺀 검증된 subset이어야 한다고 정했다. 플러그인 0개짜리 `.agents/plugins/marketplace.json`을 추가해 Codex가 Claude 카탈로그를 읽지 않게 했다(실측: 새 등록은 "No marketplace plugins found", 설치 시도는 not found, 기존 설치본은 목록에서 빠지고 `codex plugin remove`로 제거됨). README 한·영에 Codex 미지원·제거 안내, 차단을 고정하는 테스트를 넣었다. Codex용 177 subset 공개(D-88 2단계)는 게시 게이트·호스트 검증 뒤 별도 확정한다.
- **안전 훅 안내문의 flat 경로 정리 — `careful` 0.2.6 · `freeze` 0.2.7 · `unfreeze` 0.2.1 (허브 D-82 남은 정리 1)** — 플러그인 런타임(`.simonk-runtime`)에 그대로 실리는 `check-careful.sh`·`check-freeze.sh`의 차단 안내문 3곳이 `~/.claude/skills/...`를 고치거나 다시 설치하라고 안내해, 플러그인 사용자에게는 없는 폴더를 가리켰다. 안내문은 설치 방식과 무관한 문장("repair or reinstall the careful skill" 등)으로 바꿨고, 세 SKILL.md 본문의 경로 설명에는 flat 설치와 플러그인(`${CLAUDE_PLUGIN_ROOT}/.simonk-runtime`)을 나눠 적었다. 차단 안내문에 설치 경로가 다시 들어가면 실패하는 테스트를 careful·freeze에 하나씩 추가했다(origin/main 안내문 기준 3건 검출 확인). `docs/INSTALL.md` 갱신 경로 절에 flat·플러그인 동시 사용 금지(563개 실측) 안내를 넣었다.
- **`freeze` 0.2.5 안전 런타임 — 시간 초과 때 leaf 프로세스 트리 전체 종료** — 2026-10-04 13:52·13:54 KST `test_safety_runtime` 실행 뒤 약 8시간이 지난 2026-10-05에도 leaf `bash.exe` 6개가 각각 CPU 약 29,000초를 쓰며 돌고 있었다. 원인: `C:\Program Files\Git\bin\bash.exe`는 Git for Windows 런처(47 KB)이고 실제 셸 `usr\bin\bash.exe`(2.5 MB)를 자식으로 띄운다. 시간 초과 때 `process.kill()`은 런처만 끝내서, 실제 셸과 그 자손은 계속 돌았다. leaf가 정상 응답한 뒤 남긴 백그라운드 자식도 그대로 남았다. 실제 사용에서도 멈춘 leaf가 있으면 시간 초과 검사마다 CPU를 태우는 프로세스가 하나씩 쌓이는 제품 결함이다. 이제 `safety_runtime.py`는 leaf를 `CREATE_SUSPENDED`로 띄워 이름 없는 Windows Job Object(`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, breakaway 불허)에 넣은 뒤에야 실행을 재개하므로, 모든 자손이 job 안에서 태어난다. 시간 초과면 `TerminateJobObject`로 트리 전체를 끝내고 남은 프로세스가 0이 될 때까지 최대 5초(`REAP_TIMEOUT`, 검사 예산 밖) 기다린다. 어느 경로로 끝나든 job을 닫으면서 남은 프로세스를 끝내고, 런타임 자신이 죽어도 OS가 job 핸들을 닫아 트리가 끝난다. job을 만들거나 넣지 못하면 leaf를 실행하지 않고 기존 fail-closed `deny`다. 표준 라이브러리 ctypes와 문서화된 Win32 API만 쓰며(새 의존성 없음) `skills-src/vibe/scripts/runtime_collect.py`의 job 방식과 같다. 실측: 수정 전 시간 초과 테스트 1회 뒤 남은 leaf `bash.exe` 3개(정책마다 1개), 수정 후 0개. 테스트: `test_safety_runtime` 33→35(손자 셸까지 띄우는 시간 초과 leaf, 응답 뒤 백그라운드 자식을 남기는 leaf — 둘 다 수정 전 런타임에서 실패를 확인), 기존 시간 초과 테스트도 남은 프로세스 0을 확인한다. 시간 초과 테스트는 정리 단계에서 자기 임시 폴더 이름이 명령줄에 든 프로세스만 끝낸다. 비Windows는 leaf를 띄우지 않고 거부하는 기존 동작 그대로다. 실제 Claude·Codex 호스트 훅 경유 검증, 후보 조립, 설치는 하지 않았다.
- **5플러그인 첫 게시 차단 2건 해소 — 비Windows fail-open 훅, 레거시 이전 안내 (D-76 4단계)** — 4단계 호스트 증거에서 나온 차단 2건이다. ① v2 safety projection 훅은 exec form `python`이라, `python`이 없는 호스트(Ubuntu 26.04 기본)에서는 훅이 시작하지 못하고 Claude Code가 이를 비차단 오류로 넘겨 도구 호출이 실행됐다(rc=127, fail-open). 공식 Hooks reference(exec form은 셸 없이 PATH의 실행 파일을 띄우고, shell form은 macOS·Linux `sh -c`·Windows Git Bash, 시작 못 한 훅은 비차단, exit 2만 코드로 차단, 병렬 실행·deny 우선)에 따라 exec form 훅은 그대로 두고 같은 matcher에 shell form 인터프리터 가드를 붙였다. 가드는 sh 내장 명령만 쓰고 경로 자리표시자가 없다. 비Windows에서는 항상 JSON deny + exit 2, Windows에서는 `python`이 3.7 이상으로 실행되면 exit 0(판정은 기존 런타임), 아니면 런타임의 기존 fail-closed 사유로 deny + exit 2. 런타임의 비Windows deny 사유는 "Windows 전용 · 일부러 막음(fail closed) · 빠져나가는 법(그 스킬 없이 새 세션, `/plugin disable simonk-core@simonk-stack`/`simonk-stack@simonk-stack` 후 새 세션)"으로 바꿨고, freeze는 비Windows에서 `/unfreeze`로 풀리지 않는다고 밝힌다(`clear`가 비Windows에서 exit 2). Windows deny·ask 문구는 그대로다. 실측(Windows·WSL Ubuntu 26.04, 문서의 실행 방식 재현): origin/main 훅은 Windows python 없음·작동 안 하는 `python.exe`·WSL python 없음·WSL python3만에서 모두 통과(fail-open), 이 수정은 모두 deny. Windows Python 3.12·작동하는 Store 별칭에서는 판정이 main과 같다. ② 레거시 `simonk-stack` 0.1.0 사용자는 `plugin update`로 새 SimonKStack만 받고 나머지 넷이 설치되지 않아 스킬 10개(Market 9·Design 1)를 잃는다(`dependencies`는 install에서만 동작). README·`docs/INSTALL.md`에 이전 절(설치 명령 4줄, 다섯 개 확인 한 줄)을 넣고, 빌드가 SimonKStack plugin.json description에 같은 안내를, SimonKCore·SimonKStack에 안전 훅 Windows 전용 안내를 덧붙인다(스킬 수 불변). INSTALL.md 롤백 문단을 실측대로 고쳤다(호스트는 version이 다르면 낮아도 받으므로 늦은 옛 빌드를 막는 것은 게시 쪽 `decide` 거부뿐). 카탈로그 커밋을 되돌리지 말라는 운영 규칙(되돌리면 설치된 넷이 `not found`)을 적었다. 테스트: `test_plugin_bundle`에 투영 명령·YAML 파싱·사유 일치·가드 실행(빈 PATH·고장 python·비Windows 분기·Windows 정상) 8건과 description 1건, `test_safety_runtime`에 모든 OS에서 도는 비Windows 분기 4건. 패치 버전: `careful` 0.2.5 · `freeze` 0.2.4 · `guard` 0.2.3 · `investigate` 1.0.1. 게시·dist 브랜치·저장소 변수·카탈로그는 건드리지 않았다.
- **`/vibe` 2.15.2 모델 레지스트리 2차 시한 갱신** — 1차 갱신(2.14.1) 사실이 2026-10-11 13:05 KST에 `REGISTRY_STALE`이 되기 전에 같은 절차를 다시 돌렸다. 레지스트리 출처 28개와 task-fit 정책 출처 9개를 모델 호출 없이 HTTPS로 다시 읽고(전부 HTTP 200) 로컬 Codex·Grok·agy·Claude CLI 카탈로그, 메타데이터 전용 `runtime_collect.py`(Codex `model/list`·Grok ACP 과금), 폐기 페이지와 대조했다. 제공사 사실은 바뀌지 않았고 제거·개명된 모델도 없다. `checked_at`은 가장 이른 근거 시각(Codex 모델 캐시 수신 2026-10-04 21:46:09 KST)이라 새 만료는 2026-10-11 21:46:09 KST, 정책은 2026-10-11 21:52:28 KST다. Gemini 4 Argon은 여전히 신뢰 사용자 대상이라 등록하지 않았다. 레인 라우팅·우선순위·D-67 이전 상태는 그대로다. 오프라인 테스트만 실행했고 프롬프트·Orca 워커·설치는 0회다.
- **5플러그인 pin 태그 보존 · SimonKCore 머신 경로 예외 제거 (D-76)** — 다섯 pin 커밋이 원본 저장소의 머지되지 않은 기능 브랜치에만 있어, 브랜치가 지워지면 CI의 sha `fetch --depth 1`과 롤백이 깨질 수 있었다. 각 pin 커밋에 annotated 태그 `simonk-pin-20261004-<sha7>`를 달아 태그만 push했다(SimonKAIHub `d523b3e`, SimonKCore `a07a1e9`·`24a17a1`, SimonKDesign `e045400`, SimonKMarket `54f757f`, SimonKStack `7f866e7`). `plugin-inputs.v1.json` 스키마가 `name`·`commit`만 허용하므로 태그 목록은 `docs/INSTALL.md` "dist CI·게시·롤백" 절에 적었고, 권위는 계속 sha다. SimonKCore `semantic-recall/semantic_index.py`의 `DEFAULT_ROOTS`를 원본에서 `SIMON_WIKI_DIR`·`SIMONK_PROJECT_DIR`(없으면 홈 폴더) 기준으로 고치고(SimonKCore PR #5), Core pin을 `a07a1e9`에서 `24a17a1d59d0`으로 올렸다. 두 pin 트리의 차이는 그 파일 하나다. `scripts/shipped_path_exceptions.json`의 official 예외 3건을 지웠고, 남은 예외는 `vibe-bot/bots.json`의 2nd-B 클론 위치 1건이다. 로컬 `update-local.ps1`은 새 Core 커밋의 pins 폴더가 생길 때까지 새 후보 빌드에서 `PLUGIN_PINS_REQUIRED`로 멈춘다.
- **5플러그인 후보 배포를 막던 소스 결함 정리 (허브 D-76 1단계)** — D-76(4벤더 full 토론 `dbt-261004-172023`, FINAL 4/4, 심판 Codex, 확신도 85, 비준 4/4) A안 변형의 선행 조건이다. 후보 `20261004-vibe-2150-77a28c2` 경로 감사가 exit 1(`incomplete`)로 낸 5건을 모두 소스에서 고쳤다(기준선 처리 0건): ① `vibe` `references/orchestration.md`가 `/qa` 스킬의 계약 파일을 자기 `references/detail.md`처럼 적어 해석되지 않던 참조를 `<qa-skill-dir>/references/detail.md`로(플러그인 빌드에서 qa는 SimonKStack, vibe는 SimonKCore에 있다), ②~⑤ `careful`·`freeze`·`guard` Verify의 `skills-src/` 체크아웃 명령 4건을 `<skill-dir>` 기준 명령으로. 이 PC 절대경로는 소스 24파일 68곳에서 1곳으로 줄었다. 남은 1곳은 문서화된 예외 `vibe-bot/bots.json`의 2nd-B 클론 위치(사용자 제공 로스터 데이터, 스크립트·문서는 이 값을 읽는다)다. 후보 기준으로는 27파일 73곳 중 소스·생성 파일 몫이 사라지고 SimonKCore 핀(`a07a1e9`)의 official 파일 `semantic-recall/semantic_index.py` 3곳이 남는다. 이 레포에서 고칠 수 없어 예외로 문서화했고, SimonKCore 수정과 핀 상향은 별도 작업이다. 경로는 이 PC에 이미 있는 사용자 환경변수 `SIMONK_PROJECT_DIR`·`SIMON_WIKI_DIR`·`SIMON_STACK_DIR`(없으면 홈 폴더·`~/.claude/wiki/SimonKWiki`), `<skill-dir>` 자리표시자, 상대경로, 일반 예시 경로로 바꿨다. 이 PC의 동작은 그대로다. 패치 버전: `careful` 0.2.4 · `freeze` 0.2.3 · `guard` 0.2.2 · `/vibe` 2.15.1 · `vibe-bot` 0.9.7 · `ai-debate` 0.2.6 · `ai-usage-widget-install` 1.0.1 · `find-skill` 1.1.1 · `founder-context` 1.0.2 · `notebooklm-import` 0.1.2 · `office-docs` 1.0.1 · `session-context-export` 0.1.1 · `tech-preference-tracker` 1.0.1.
- **`freeze` 0.2.2 안전 런타임 시간 예산 · Codex 정책 leaf deny 통과 (허브 D-62 후속 5)** — 플러그인 후보 `safety_runtime.py`는 프로세스마다 5초 제한이었고, PR #112 이후 시간 초과가 `deny`가 되자 무거운 테스트를 동시에 돌릴 때 정상 명령이 막혔다. 이 PC(12스레드)에서 careful Bash·careful PowerShell·freeze 검사를 조건마다 30회씩 쟀다. leaf 최대는 평상시 4.42초, 테스트 2개 동시 2.87초, 3개 동시 2.50초였고, 6개 동시에서는 p95 4.94~10.25초·최대 11.30초(훅 명령 전체 14.70초)로 leaf 90회 중 14회가 5초를 넘었다. 이때 함께 돌린 `test_safety_runtime`은 20회 중 12회 실패해 거짓 차단을 재현했다. 이제 한 검사(cygpath 호출 전부와 leaf)가 20초 예산 하나를 나눠 쓴다. 6개 동시 최댓값을 덮고, 이전 최악(freeze 프로세스 6개 × 5초 = 30초)보다 짧으며, Claude Code 훅 기본 제한 600초(넘으면 훅이 도구 호출을 막지 못함)보다 훨씬 짧다. 시간 초과 `deny` 사유는 시간 초과임과 다시 시도해도 안전함을 밝힌다(`[careful][RUNTIME TIMEOUT]`, `[freeze] Safety check timed out`). `scripts/codex_guarded_policy.py`는 careful leaf의 `ask`만 받아, leaf `deny`(HIGH 명령·훅 자체 실패)를 '검사를 끝내지 못함' 사유의 차단으로 바꿨다. 이제 leaf `deny`는 leaf 사유 그대로 차단하고, `ask`는 Codex에 ask가 없으므로 기존 고정 문구의 차단을 유지한다. 테스트: 런타임 27→30(세 정책의 시간 초과 사유·예산 소진·상한), Codex 정책 11→14(실제 HIGH 차단·고정 leaf deny/ask·계약 밖 결정). 실제 Claude·Codex 호스트 훅 경유 검증, 후보 조립, 설치는 하지 않았다. 측정 표는 `docs/INSTALL.md` 안전 런타임 절에 있다.
- **`/vibe` 2.14.1 모델 레지스트리 시한 갱신 · 적대 평가 새 레인 인식** — 2026-10-10 21:42 KST에 모든 LLM 후보가 `REGISTRY_STALE`로 막히기 전에, 레지스트리 출처 28개와 task-fit 정책 출처 9개를 모델 호출 없이 HTTPS로 다시 읽고(전부 HTTP 200) 로컬 Codex·Grok·agy·Claude CLI 카탈로그, 메타데이터 전용 `runtime_collect.py`(Codex `model/list`·Grok ACP 과금)와 대조했다. 제공사 사실은 바뀌지 않았고 제거·개명된 모델도 없다. `checked_at`은 가장 이른 근거 시각(Grok 모델 캐시 수신 2026-10-04 13:05:20 KST)이라 새 만료는 2026-10-11 13:05:20 KST, 정책은 2026-10-11 13:13:08 KST다. Gemini 4 Argon(2026-09-30 공지)은 신뢰 사용자 대상 단계 배포라 등록하지 않았다. 레인 라우팅·우선순위·D-67 이전 상태는 그대로다. 같은 변경으로 `adversarial_eval.py`의 `VENDOR_OF`가 D-67 새 레인 `claude-opus-5-5`·`gpt-6.1-sol`과 빠져 있던 `claude-fable-5-1`·`claude-sonnet-5`를 옛 키 옆에 갖고, `eval/probes.json`은 `claude-opus-5` 옆에 `claude-opus-5-5`, `gpt-5.6-terra` 옆에 `gpt-6.1-sol`을 둔다. `routing.LANES` 키가 `VENDOR_OF`에 없거나 probe가 이전 후보 레인을 빠뜨리면 실패하는 테스트를 더했다. 오프라인 테스트만 실행했고 적대 평가 실호출·후보 빌드·설치는 하지 않았다.
- **`/vibe` 2.13.1 모델 레지스트리 시한 갱신** — 2026-10-09 00:39 KST에 모든 LLM 후보가 `REGISTRY_STALE`로 막히기 전에, 레지스트리 출처 28개와 task-fit 정책 출처 9개를 모델 호출 없이 HTTPS로 다시 읽고(전부 HTTP 200) 로컬 Codex·Grok·agy·Claude CLI 카탈로그와 모델 ID·effort를 대조했다. 모델 ID·API effort·컨텍스트·가격·장문 구간·은퇴 일자·Daybreak 별칭 대상·Claude Code 주석은 모두 그대로라 레지스트리 값은 바뀌지 않았다. `checked_at`은 가장 이른 근거 시각(Grok 모델 캐시 수신 2026-10-03 21:42:01 KST)이라 새 만료는 2026-10-10 21:42:01 KST, 정책은 2026-10-10 21:47:06 KST다. `gpt-6-sol`은 OpenAI 2026-10-01 폐기 공지에서 대체 모델로 지정돼 active를 유지하고, `gemini-3.1-pro-preview`는 종료 일자 없는 preview다. agy 1.2.16 목록의 `claude-opus-5-5-*`·`claude-sonnet-5-5-*`(구 `claude-sonnet-4-6`·`claude-opus-4-6-thinking` 대체)는 미등록으로 대응표에 남겼다. 오프라인 테스트만 실행했으며 실제 구독 포함·계정·생성은 검증하지 않았다.
- **`/vibe` 2.12.43 모델 레지스트리 시한 갱신** — 2026-10-06 04:03 KST에 모든 LLM 후보가 `REGISTRY_STALE`로 막히기 전에, 레지스트리와 task-fit 정책의 공식 출처를 모델 호출 없이 HTTPS로 다시 읽고 로컬 Codex·Grok·agy·Claude CLI 카탈로그와 모델 ID·effort를 대조했다. 레지스트리 `checked_at`은 실제로 가장 이른 관측 시각(2026-10-02 00:39:26 KST)이라 새 만료는 2026-10-09 00:39:26 KST, 정책은 2026-10-09 00:42:30 KST다. `grok-4.5`는 low·medium·high만 허용하는 legacy 항목으로 추가했고(xAI 문서상 xhigh는 high로 처리), `claude-sonnet-5`에 legacy 표시를 붙였다. 공개 API ID가 아닌 `grok-4.7-build-fast`(토큰 단가 2배, Cursor·Grok Build 전용), effort가 이름에 붙은 agy Gemini 이름, effort 파라미터가 없는 Haiku 4.5는 등록하지 않고 `references/model-catalog-map.md`에 대응표로 남겼다. Orca 레인은 바꾸지 않았고 현세대 모델의 Orca 전송은 별도 결정 전까지 계속 거부된다. 오프라인 테스트만 실행했으며 실제 구독 포함·계정·생성은 검증하지 않았다.
- **`/vibe` 2.12.41 스킬 설명 축약 대응** — Codex가 많은 스킬의 설명을 줄일 때 기존 첫 48자에서 `/vibe`가 `/v`로 잘리던 발견성 결함을 고쳤다. `/vibe`·SimonKStack·라우팅 목적을 앞세우고 Play Console·`vibe-bot` 트리거를 유지했다. 회귀 검사와 오프라인 테스트·새 격리 후보 바이트 검증은 통과했지만 기본 설치·자연어 자동 선택·구독 청구 및 이미지/Bot 실호출은 아직 검증하지 않았다.
- **`/vibe` 2.12.35 Grok 레거시 초과 사용 별칭 충돌 차단** — 외부 및 레거시 중첩 과금 응답에서 `onDemandEnabled`·`on_demand_enabled`가 서로 다르면 어느 값을 우선하지 않고 알 수 없음으로 둔다. 수집기는 여전히 metadata-only이며 실제 Grok 생성·청구는 검증하지 않았다.
- **`/vibe` 2.12.34 모순 과금 필드 가드** — 금액 객체의 `val`·`value`가 충돌하면 구매 크레딧 잔액을 0으로 단정하지 않고 알 수 없음으로 차단한다. Grok 외부 초과 사용 플래그의 camel/snake 두 값이 모순일 때도 알 수 없음으로 둔다. 최종 Codex 전송 직전에도 충돌 잔액은 모의 전송 0을 확인했다. 실제 모델·이미지·Bot 호출과 청구는 검증하지 않았다.
- **`/vibe` 2.12.33 Codex 한도 버킷 누락 방지** — 읽기 전용 사용량 수집기가 표현할 수 없는 명명된 버킷 ID·비객체 버킷·비객체 버킷 모음을 조용히 버리지 않고 실패 닫힘으로 거부한다. 유료 크레딧 버킷이 누락되어 최종 `$0` 가드를 통과하던 세 변형의 회귀 테스트를 추가했다. 실제 구독 청구나 모델 호출은 하지 않았다.
- **`/vibe` 2.12.32 최상위 Codex 크레딧 기록 필수화** — 명명된 버킷에 0 크레딧이 있어도 최상위 기록이 빠졌다면 계획과 최종 CLI 전송을 차단한다. 수정 전 `ready`/가짜 전송 재현과 수정 후 차단 회귀 테스트를 추가했다. 정확한 후보의 오프라인 검증과 무인증·네트워크 차단 Claude/Codex Sandbox 적재·복원이 통과했으며 실제 모델·이미지·Bot 실행이나 구독 청구는 검증하지 않았다.
- **`/vibe` 2.12.31 구매 크레딧·Grok 초과 과금 가드** — PR #68은 Codex 크레딧이 양수·불완전·모순일 때 계획과 최종 CLI 발송을 차단한다. PR #69는 Grok ACP 응답의 외부 `onDemandEnabled`를 관측하고, Codex 크레딧 필드 전체 누락 및 명명된 한도 버킷의 필드 누락도 차단한다. 누적 오프라인 테스트와 정확한 새 후보의 무인증·네트워크 차단 Claude/Codex Sandbox 적재·복원이 통과했지만, 실제 구독 청구·모델/이미지/Bot 실행·사용자 설치는 증명하지 않는다.

### Added
- **`/vibe` 2.12.23 금요일 공식 모델 감시의 첫 단계** — 고정된 공식 발표 페이지 네 곳을 무모델 호출로 금요일에 확인하고, 새 링크·제목을 출시 미확인 후보로 기록한다. 확인된 출시 후보의 공개 Reddit 게시물 링크는 미평가 상태로 수집하되 감성·품질을 자동 판정하지 않는다. 정식 출시 확인 뒤에도 향후 24시간과 시간차 있는 검토된 공개 평가 두 건이 없으면 검토 준비 상태가 되지 않는다. `review_ready`는 라우팅 승격·설치·머지 허가가 아니다. 운영 예약 작업·사용자 설치·이미지 실행 어댑터·실제 모델 비교·`main` 머지는 별도 게이트다.
- **`/vibe` 2.12.22 Antigravity 1.2.14 메타데이터 관측** — 현재 호스트에서 `/usage`가 성공·0턴·0토큰으로 끝나는 것을 확인하고 정확한 CLI 버전만 수집기 허용 목록에 추가했다. 계정·구독 포함 모델·AI 크레딧 초과 사용 차단·실행 어댑터는 확인되지 않았으므로 AGY 생성 라우트는 여전히 차단한다.
- **`/vibe` 2.12.21 Claude 실토론 후속 노드** — 단발 구독 CLI 어댑터가 검증·비용 정산된 양측 실제 답변을 해시로 묶어 Claude 반박과 별도 심판 호출에 전달하도록 확장했다. 다른 벤더 결과는 검증된 UTF-8 아티팩트와 별도 교차 전달 증거가 있어야 하며, 누락·변조·미검증·전달 미승인은 호출 전 차단한다. 다섯 노드 자동 실행, Codex/AGY/xAI 어댑터, 실제 청구/사용량·D-code·설치는 여전히 별도 게이트다.
- **`/vibe` 2.12.20 Claude 구독 CLI 단발 실행 경로** — 독립·읽기 전용·도구 없는 LLM 노드(토론 첫 입장 포함)에 한해 등록 계획/Store 새 claim, 고정 실행 파일·프로필·계정·모델·effort·쿼터 증거를 묶은 `execute_cli.py`를 추가했다. 같은 격리 환경의 `claude.ai` 인증 재확인, API/대체 공급자 환경 제거, 결과 파일의 배타적 생성과 재진입 조회 전용을 테스트한다. 응답은 자동 비용 정산·검증/후속 노드 허가가 아니며, 반박·심판과 Codex/AGY/xAI 직접 경로·실제 과금/실효 effort 검증은 미완료다. 사용자 설치와 `main`은 변경하지 않는다.
- **`/vibe` 2.12.19 실제 모델 토론 계획 계약** — 선택적 `debate` 입력을 서로 다른 벤더의 두 입장, 각 입장별 반박, 별도 심판의 다섯 고유 LLM 노드로 검증한다. 반박은 두 입장, 심판은 두 반박의 검증된 결과에 종속되며 반박의 표면·계정 변경과 단일 벤더 토론을 차단한다. 토론 구조는 실행·구독 청구·D-code의 증거가 아니며 직접 CLI/AGY/xAI/Bot 실호출은 별도 실행 게이트를 유지한다.
- **`/vibe` 2.12.17 자연어 메인 진입 경계** — 메인 오케스트레이터 요청에서 엉뚱한 절차를 고른 반례에 맞춰 첫 노출 설명을 명확히 하고 평가 사례를 추가했다. 같은 읽기 전용 Claude Sonnet 5.5 요청의 실제 `Skill` 호출이 이전 후보 `simonk-stack:skstack`에서 새 후보 `simonk-core:vibe`로 바뀌었다. GUI 진입 키워드 누락은 후보 내부 회귀 테스트가 잡아 복원했다. Codex 전체 subset 노출은 스킬 설명 예산을 초과했고 3스킬 시험의 본문 읽기는 정책에 막혔다. 따라서 한 사례의 Claude 선택 개선이며 Codex 본문 실행·선택률·실효 effort·구독 청구·사용자 설치를 인증하지 않는다.
- **`/vibe` 2.12.16 새 격리 후보** — 고정 원본 5플러그인으로 Claude 182스킬·Codex 일반 subset 177스킬을 재조립했다. 네 영수증, 공통 본문 176개·payload 612개 정적 패리티, 일회용 오프라인 실행 4단계와 네트워크 차단 Sandbox의 양호스트 적재/등록을 확인했다. 모델 생성·자동 선택·실효 effort·사용자 설치·구독 청구·전체 Gstack 런타임은 검증하지 않았다.
- **Gstack 로컬 기록·팀 초기화 활성 경로 격리 실측** — 고정 원본을 새 무인증·네트워크 차단 Windows Sandbox의 임시 저장소에 복제해 `learnings-log` 정상/거부 입력, `timeline-log`, `team-init` optional/required 5회 호출의 종료 코드와 예상 파일만 생성됨을 확인했다. 실패한 앞선 하네스 시도도 영수증으로 보존했다. 원본 사용자 저장소·설치본은 건드리지 않았으며 동기화/삭제 분기, 전체 전이 폐쇄성, Claude·Codex 호스트 동작 및 설치 준비는 인증하지 않는다.
- **Gstack 격리 런타임 안전 분기 실측** — 네트워크·클립보드가 꺼진 두 Windows Sandbox에서 고정 독립 원본의 6개 helper 비활성/읽기 분기 8회와 `spawned` 스킬 시작 프리앰블 1회를 실행해 기대 출력·게스트 상태·자격증명 부재를 확인했다. 사용자 홈·모델·API·Bot은 사용하지 않았으며 전체 Gstack 전이 폐쇄성이나 호스트 성능·설치 준비를 주장하지 않는다.
- **Claude·Codex 후보 정적 본문 패리티 게이트** — 5플러그인 Claude 후보와 출처가 검증된 Codex 일반 subset의 스킬 파일을 비교한다. 공통 176개는 완전 동일, `zoom-out` 1개는 수동 호출 정책에 필요한 정확한 frontmatter 투영만 허용하며, D-29 안전 스킬 5개 제외를 강제한다. 불일치·추가·누락은 실패한다. 정적 PASS를 실제 선택 품질·안전 훅 동등성 또는 설치 준비로 승격하지 않는다.
- **후보 경로 감사의 Markdown 링크 폐쇄성 확장** — 검증된 5플러그인 후보의 `SKILL.md`에서 백틱 경로 외에 단순 상대 Markdown 링크·이미지 자산도 중복 없이 검사한다. 현재 후보 182스킬의 명시 경로 검사는 144→176개로 확대됐고 미해결 0·비이식 명령 0이다. Gstack 전이 참조 31스킬·646건과 동적 import·서비스는 여전히 런타임 미검증으로 남긴다.
- **`app-dev-orchestrator` 1.1.1 호스트별 라우팅 경계** — 새 앱 21단계 절차가 고정 Opus 4.6·최고 effort를 강제하지 않고 `/vibe`의 최신 검증된 중앙 계획·품질·구독 게이트에 위임한다. Codex D-29 일반 후보의 제외된 안전 스킬 5개와 Claude hook 신뢰 여부를 구분하고, 누락된 안전 제어·별도 배포 권한을 조용히 생략하지 않도록 한다. 소스·오프라인 검증이며 실제 호스트 행동 동등성은 별도 실측이 필요하다.
- **`model-router` 0.2.5 소스·중앙 계획기 계약 수렴** — `/vibe`가 새로 지원하는 기획·복잡 코딩·간단 코딩·글쓰기 4개 유형을 기존 11개와 함께 문서·통합 테스트에 반영하고, 코딩 effort와 품질 하한(tier 2/3)을 별도로 검증한다. Core 원본의 2026-09-29 제조사·Artificial Analysis·X 근거 스냅샷을 소스 오버레이에 포함해 후보 조립의 누락 파일을 해소한다. Claude/Codex는 동일한 과제·수용 기준을 쓰되 실제 모델·스킬 로드·effort·산출의 동등성은 별도 호스트 실측까지 주장하지 않는다. 사용량 복구는 재검증 계기이지 유료 API·Bot 발주 허가가 아니다.
- **`vibe-bot` 0.9.4 현재 권한 우선 게이트** — 과거 Grok·모델 실호출 보류 문구를 현재 사용자 지시로 대체한다. 복구된 사용량은 구독 포함 경로의 조건부 사용 가능성을 뜻할 뿐, Bot/Relay 계정·쿼터·전송 승인·전체 비용 증거가 아니므로 실제 발주는 별도 게이트를 거친다. 추가 과금 $0, 초과 사용·자동 충전·유료 API 폴백 금지는 유지한다. 회귀 평가 사례는 이 둘을 분리하며 실제 Bot 전송이나 Claude/Codex 행동 동등성을 인증하지 않는다.
- **`/vibe` 2.12.7 과제별 라우팅 프로필** — 기획, 어려운 코딩, 간단한 코딩, 글쓰기를 기존 중앙 계획기의 별도 typed task로 분리해 최소 역량과 routine/reasoning 수요를 검증한다. 코딩의 노력 수준과 품질 하한을 분리해 단순 작업도 tier 2, 어려운 작업은 tier 3 이상만 후보로 허용한다. 제조사 발표와 Artificial Analysis의 2026-09-29 근거는 실행 허가가 아닌 후보 해석으로만 사용하고, 직접 확인할 수 없었던 X 의견은 규칙으로 승격하지 않는다. 이미지 생성은 검증된 전용 도구가 없으면 미해결로 남기며 텍스트 모델·Bot 또는 유료 API로 우회하지 않는다. Claude/Codex 실효 effort·실제 품질 동등성은 별도 관측이 필요하다.
- **Claude·Codex 기록 선택 교차 평가** — 호스트별 namespace를 유지한 두 평가 입력의 동일 과제·관측 모드를 확인하고, 양쪽 선택 정확도·한쪽만 실패한 사례·회귀를 오프라인으로 비교한다. 테스트용 관측이 없는 상태에서 실제 호스트 실행·스킬 본문 로딩·결과 품질 또는 구독 과금 안전을 인증하지 않는다.
- **`setup-deploy` 원본 평가 계약 통합** — 기존 플랫폼 감지 사례 2건을
  유지하며, 운영 플랫폼·URL 신호 충돌과 선택 CLI/헬스체크 실패·시크릿
  비노출 사례 2건을 추가했다. 장문 참조에 목차를 넣어 validator 경고를
  해소했다. 평가 dry-run은 실제 배포·호스트 행동·운영 주소 검증이 아니다.
- **`codex` 원본 평가 계약 통합** — 원본 Stack의 구독 전용 검토·리뷰와 머지/배포 승인 분리 사례 2건을 기존 리뷰·적대적 챌린지 사례에 더했다. 기존 사례의 무조건 실호출·검증 결과 단정은 비용·실행 증거 게이트에 맞춰 수정했다. 이는 평가 스키마 추가이며 자동 생성 Gstack 실행 본문의 비용 안전성, 모델 행동 또는 구독 과금 경로를 증명하지 않는다.
- **후보 간 플러그인 버전 충돌 감사** — 두 검증된 후보의 플러그인별 전체 파일(생성 manifest는 버전 필드만 정규화)과 버전을 대조해 내용 변경·동일 버전을 실패로 판정한다. v26→v28 AIHub 충돌을 재현하고 v28→v30의 불필요한 네 플러그인 버전 변경을 경고로 구분한다. 버전 계약 수정·사용자 설치·호스트 동작 검증은 아니다.
- **v30 flat 스킬 전체 파일 감사** — 검증된 후보 영수증과 같은 이름의 운영 스킬 직접 디렉터리만 읽어 상대 경로·바이트 해시를 비교한다. 링크·제외 경로·무관 스킬은 따라 읽거나 변경하지 않으며 7개 회귀 테스트를 추가했다. 현재 홈의 직접 디렉터리 133개는 전부 후보와 상이하고 세 경로 합계 링크 항목 143개는 보존·미검사다. 이는 설치 이관이나 행동 검증이 아니다.
- **`simonk-report` 브라우저 회귀** — 격리된 로컬 Chrome에서 값이 채워진 HTML 템플릿의 모바일 탭·키보드·메모 저장/복원·복사 실패 대체·다크 모드·인쇄/PDF·페이지 외부 요청 없음을 18개 검사로 재현한다. Chrome/Node 부재 환경에서는 건너뛰며 실제 보고 생성·파일 발송·타 브라우저 동작이나 설치 준비를 인증하지 않는다.
- **Gstack 직접 helper 격리 실행** — 고정 원본의 9개 Bash helper를 네트워크 차단·무인증 Windows Sandbox의 임시 프로젝트에서 지정 설정으로 9/9 실행했다. 게스트 프로젝트 변경은 `CLAUDE.md` 하나였고 동기화 큐·텔레메트리는 0이다. 기본 설정·삭제 분기·전이 의존성 및 사용자 설치 준비를 인증하지 않는다.
- **고정 Gstack 원본 감사** — 읽기 전용 Git/tree/index·작업 파일 영수증 검사가 mode `120000`의 `connect-chrome`을 패키징 차단 항목으로 확인한다. 원본 크기와 해시를 재현 가능하게 기록하지만 helper 전이 폐쇄·호스트 동작·설치 준비는 입증하지 않는다.
- **Gstack 대표 종료 경로 격리 증거** — 고정 원본의 qa·retro·ship 시작→종료 3/3과 동기화 호출 6/6을 네트워크 차단 Sandbox에서 확인했다. 설정 OFF에서 로컬 텔레메트리·큐 0이며, 전체 Gstack 런타임 폐쇄나 사용자 설치 증거는 아니다.
- **v20 Claude 초기화 검증** — 무인증·네트워크 차단 Sandbox에서 Claude Code 2.1.283의 대조군과 5플러그인 후보 `--init-only`가 모두 종료 0이었다. 후보 로그는 5플러그인·182스킬·5명령 로딩, 오류 0을 확인했다. 기존 사용자 프로필 호환성, 실제 스킬 동작, 모델·구독 과금 검증은 아니다.
- **v20 격리 설치·철회 증거** — 네트워크 차단 Windows Sandbox의 새 무인증 Claude·Codex 프로필에서 5플러그인 설치·활성, 각각 734/740파일의 영수증 바이트 일치와 철회를 확인했다. Gstack 시작 절차 55개도 별도 격리 시험에서 통과했다. 이는 사용자 프로필 전환, 전체 스킬 실행, 외부 런타임 폐쇄 또는 구독 과금 검증이 아니다.
- **Guarded `/vibe` Claude preview** — `scripts/preview-vibe-candidate.ps1` verifies the immutable five-plugin receipt by default without a model call. An explicit, subscription-confirmed `-Run` offers a Core-inline, plan-mode, Skill-only routing preview, blocks API/alternate-provider environment routes, and requests claude.ai MCP connector suppression only in that child process. This preview does not install plugins or certify billing, connector suppression, other host paths, actual tasks, or context savings.

### Changed
- **v28 AIHub 제품 모델 선택 핀** — 원본 기능 브랜치에서 구형 정적 모델 ID와 제품 API/대화형 구독 과금 혼동을 교정한 SimonKAIHub를 고정했다. 새 5플러그인 후보·Codex 오버레이·일반 subset은 바이트 영수증을 재검증했고 저장소 회귀 341건은 338통과·3건너뜀이다. v26과 v28의 AIHub 표시 버전이 같아 설치 갱신 위험이 추가로 확인됐으며, Gstack 외부 런타임과 실제 호스트·계정 검증도 남아 있어 설치 준비는 false다. 사용자 설치본·main·과금 설정은 변경하지 않았다.
- **`/vibe` 공개 Claude Sonnet 5.5 사실 갱신** — 2026-09-28 출시 모델·API effort·Claude Code 최소 버전·직접 API 표준 가격을 레지스트리에 추가했다. `sonnet` 별칭을 이전 Sonnet 5의 확정 별칭으로 취급하지 않고 새 모델 후보로 옮겼으며, 이전 라인의 전환은 transport·canary 검증 대기로 유지한다. 구독 포함 여부·실제 모델 접근·호스트 라우팅·과금 안전은 확인하지 않았고 실호출도 하지 않았다.
- **`/vibe` 2.11.16 progressive disclosure** — moved the generated historical Orca lane table into a directly linked reference and retargeted its drift checker. Normal skill loading omits the legacy table; the generator, safety guards and frontier runtime routing are unchanged. This does not reduce the initial five-plugin description footprint or prove model/host behavior.

### Fixed
- **`/vibe` Bot 게시·재계획 경계 보정** — 독립 PR 검토가 발견한 두 회귀를 수정했다. 게시 어댑터도 플래너처럼 Bot·Relay 로스터의 상태가 정확히 `active`일 때만 수락해 `active - reported ... live access unverified` 스냅샷의 실제 과제 게시를 차단한다. 실행 경로와 무관한 `shadow_task_fit` 권고는 불변 작업 의도와 Orca Task 본문에서 제외해 권고 만료만으로 정상 재계획이 막히지 않게 했다. 실패 재현 테스트와 격리 회귀를 추가했으며, 실제 Bot 전송·모델 호출·사용자 설치·과금은 하지 않았다.
- **D-33 `main` 소스 전용 릴리스 펜스** — 추후 `main`에 미출시 `/vibe` 소스를 반영해도 SessionStart가 사용자 홈 스킬을 자동 복사·교체하지 않도록 추적 보류 파일을 맨 앞에서 검사한다. Windows Bash 훅 체크아웃 줄바꿈은 LF로 고정한다. 루트 Claude marketplace의 기존 플러그인은 머지 전 `main` SHA에 고정하고, `main` push의 자동 GitHub Release도 보류한다. 통합 브랜치 push에서 기존 검증 두 워크플로를 실행하고 릴리스 펜스 회귀를 추가했다. 보류 해제·핀/버전 승격·사용자 설치는 별도 검증과 결정이 필요하다.
- **`/vibe` 2.12.24 Grok Bot 상태 위양성** — 명단의 `active - reported ... live access unverified` 문구를 플래너가 실제 `active`로 잘못 수락하던 경로를 차단했다. 상태가 문자열이 아닌 경우에도 예외 대신 `BOT_INACTIVE`로 차단한다. 정확한 `active`와 별도 계정·쿼터·Relay 증거가 있어야 후보가 되며, 이 수정은 현재 Bot 실접속이나 과금 안전을 증명하지 않는다.
- **후보 경로 감사 GitHub CI 플랫폼 정합** — Windows 전용 보호 패키지 I/O에 의존하는 `test_candidate_path_audit.py`를 Ubuntu 품질 작업에서 분리해 Windows 작업으로 실행한다. 패키지 경로 보호나 테스트 자체는 완화하지 않는다.
- **이미지 생성 라우팅 경계와 독립 설치 fixture** — `IMAGE_GENERATION`을 텍스트 `VISION`과 구별되는 차단 계획 단계로 보존하고, 독립 설치 테스트 두 곳에 필수 `task-fit-policy.json`을 포함했다. 저장소 테스트 387건은 3건 조건부 skip 외 통과했다. 전용 구독 포함 이미지 도구나 실제 생성 기능을 추가한 것은 아니다.
- **`ship` 1.0.1 출시·과금·호스트 경계 교정** — 원본의 최신 재검증·추가 과금 $0 평가 사례를 보존하고, 자동 base 머지·모든 미커밋 파일 포함·유료 judge 필수 실행·Codex/Claude 무료 단정·무조건 push/PR·`git add -A` 문서 동기화를 사용자/저장소 권한과 구독 포함 증거에 종속시켰다. Claude 도구명을 Codex 호스트 기능에 대응시키되 동일 출시 게이트를 유지하는 사례를 추가하고 장문 참고문서에 목차를 넣었다. 정적 평가·저장소 회귀만 수행하며 실제 모델 행동, 유료 평가, 배포, 사용자 설치, 양 호스트 성능 동등성을 인증하지 않는다.
- **`security-checklist` 1.0.1 보안 판단 교정** — 원본의 사용자/IP 제한·3계층 예산 누락 사례를 소스 평가에 복원하고, RLS 정책 존재와 활성화의 혼동, 행 정책의 열 보호 오인, 모든 TossPayments 웹훅 서명 가정, OpenAI soft budget을 hard cap으로 간주한 지침을 바로잡았다. SQL 예시는 운영 변형 실행을 금지하고 권한별 결과를 구분한다. 평가는 스키마 dry-run이며 운영 DB·실결제·유료 API·모델 행동 검증은 아니다.
- **`paid-api-guard` 1.0.1 유료 API 감사·비용 경계 교정** — 원본의 Twilio SMS 유출 의심/비용 폭증 감사 사례를 소스 평가에 복원하고, Stripe 공개 키 `pk_` 오탐, 처리 전 웹훅 완료 표시, 브라우저 HMAC·BFF·고정 비율·실결제 중복 시험 강제 등 위험한 단정을 제거했다. 공급자 알림은 하드 지출 차단이 아님을 명시하고 추가 과금 $0 사례를 추가했다. 평가는 스키마 dry-run이며 모델 행동·운영 결제·문자 발송을 검증하지 않았다.
- **`authz-designer` 1.0.1 설계·감사 경계 교정** — 원본의 교차 테넌트 IDOR 감사 사례를 소스 평가에 복원하고, 단순 소유자 비교를 무조건 취약점으로 판정하거나 감사 요청에 DDL·운영 변경을 요구하던 지침을 바로잡았다. 선택적 SQL 예시의 Supabase·PostgreSQL 15+ 전제를 표시하고 nullable UNIQUE 중복 위험을 줄였다. 평가 3건은 스키마 dry-run이며 실제 보안 감사·운영 DB 테스트·모델 행동 검증은 아니다.
- **`vue-best-practices` 2.0.1 원본 계약 통합** — 기존 Options API·상태 소유권·실측 성능 작업을 보존하고, Pinia 직접 상태 변경 및 Vue 3.5+ props 구조분해에 대한 잘못된 오류 판정을 바로잡았다. 원본 라우팅·동작 사례 5건과 새 공식 동작 회귀 2건을 소스 평가에 포함했다. 모델 행동, 사용자 설치, 브라우저 성능은 아직 검증하지 않았다.
- **`vercel-react` 0.1.3 라우터·캐시 모델·배포 경계 교정** — 원본의 React/Next.js 기존 프로젝트·실측 우선 원칙을 반영하고 Pages Router/React 단독 앱에 App Router 지침을 강제하지 않는다. Cache Components와 이전 캐시 모델을 분리하고 `updateTag`·Proxy/런타임·Suspense·Server Action 예시의 단정을 바로잡았다. 원본 트리거 3건과 새 회귀 3건을 소스 평가에 추가했으나 모델 행동·브라우저·운영 배포를 검증한 것은 아니다.
- **`building-native-ui` 2.0.1 프로젝트 우선·빌드 경계 교정** — 고정 Expo 56·RN 버전과 FlashList/NativeWind/Expo Router 강제를 제거하고 원본의 기존 앱·Android APK/Studio·iOS 증거·EAS Submit 게이트를 반영했다. Expo Babel 자동 구성, Metro exports 전역 폴백, Windows EAS 로컬 빌드 제약도 공식 문서에 맞춰 조건부로 수정했다. 원본 5개 회귀 사례를 소스 평가에 이식했으나 모델 라우팅·실제 APK/스토어 동작을 검증한 것은 아니다.
- **`stack-architect` 1.0.1 고정 배포비·인프라 단정 제거** — 사용자 수별 공급자·월 비용·Kubernetes 도입표를 요구량 기반 검토로 바꾸고, 기존 스택·실측 부하·공식 가격·초과 과금 조건을 먼저 확인한다. 로컬 AI·관리형 실시간 등 대안을 열어 두고, 아키텍처 문서를 배포 승인으로 취급하지 않는다. 원본 회귀 2건과 교정한 기존 사례 2건을 포함하되 모델 선택 행동·실제 배포를 검증한 것은 아니다.
- **`db-selector` 1.0.1 무료 한도·비용 단정 제거** — 오래된 서비스별 무료 용량과 사용자 수별 고정 월 비용을 후보 검토 항목으로 바꾸고, 기존 DB·마이그레이션·실측 사용량·공식 가격 확인일을 요구한다. 추가 과금 $0 조건에서는 유료 DB 생성·초과 사용·자동충전을 실행하지 않으며 원본의 회귀 사례 2건을 더했다. 모델 선택 행동이나 실제 서비스 생성은 검증하지 않았다.
- **`phase4-game-orchestrator` 0.1.1 과거 상태 제거** — 지난 Phase 4 일정·Godot 설치·Suno 가격·Android 출시·42morrow 자료 수를 현재 사실로 취급하던 문구를 관측 조건으로 바꿨다. 게임 구현 요청은 `/vibe`의 실제 빌드·검증으로 연결하고, 원본의 비용·라이선스 평가 2건과 교정한 기존 사례 2건을 유지한다. 모델 행동·에셋 생성·스토어 게시가 검증됐다는 뜻은 아니다.
- **`app-platform-selector` 1.0.1 심사 단정 제거** — Apple 공식 §4.2의 최소 기능 요건에 맞춰 PWA·WKWebView의 승인·거절을 보장하던 문구를 위험 기반 검토로 교정하고, 기존·원본 평가 사례를 함께 유지했다. 플랫폼 비교와 유료 개발자 등록·스토어 제출을 분리한다. 실제 심사 승인이나 모델 행동 검증은 아니다.
- **`/vibe` 2.12.6 레거시 실행 안내 정정** — 과거 함정·Astra effort 참고문서의 raw worker 재시도·종료·터미널 전송, 직접 Codex 실행, 무료라고 단정한 effort 탐침을 사고 기록으로 분리했다. 현재 중앙 계획·구독 포함·비용·조회 전용 복구 계약을 명시했으며 실행 어댑터, 사용자 설치본, 결제 설정은 변경하지 않았다.
- **원본 플러그인 Windows CI 로캘** — AIHub·Core·Design·Market의 Python 품질 게이트가 기본 CP949 콘솔에서 UTF-8 자식 출력을 읽다가 실패하던 경로를 고쳤다. 각 원본의 회귀 검사 4/4와 품질 게이트 7/57/19/32를 통과한 커밋을 고정 입력에 반영했고 v24 격리 후보의 바이트 영수증을 재검증했다. Codex 기본 catalog·Gstack 전이 런타임·사용자 설치 준비는 아직 미해결이다.
- **프로필 계획 회귀 fixture** — 기존 무료 로컬 도구 사례에 필수 `nonmetered`·전이 효과 감사 선언을 추가해 강화된 비용 가드와 일치시켰다. 실제 판정 로직이나 사용자 과금 설정은 변경하지 않았다.
- **`/vibe` 2.11.14–2.11.15 immutable-bundle CLI safety** — plain Python entrypoints now disable bytecode before their first local import; the six legacy/user CLIs have isolated subprocess regressions. Parent `-B` does not cover child Python, so bundle tests also set `PYTHONDONTWRITEBYTECODE=1` and reverify the receipt. v14 source and five-plugin candidate passed offline tests without digest drift. This does not verify actual host routing, subscription billing, live dispatch or installation readiness.
- **`vibe-bot` 0.9.3 natural GUI over-trigger** — a bounded v10 Claude Max skill-name probe still selected `vibe-bot` for a fresh Play Console request without loading `Skill`. The adapter description now contains only explicit Bot requests or a verified internal `/vibe` handoff; the regression case uses the observed prompt. This changes discovery metadata only and needs a fresh host-selection measurement; no Bot work was dispatched.
- **`vibe-bot` 0.9.2 implicit GUI routing boundary** — a single Claude Max Play Console skill-name probe answered `vibe-bot` without invoking `Skill`, although ordinary GUI requests should enter `/vibe`. The adapter description now reserves `vibe-bot` for explicit Bot requests or a GUI-only step already verified by `/vibe`; an evaluation case records the expected boundary. Offline validators and fixtures do not prove improved live selection, and no Bot task was sent.
- **`/vibe` 2.11.13 GUI discovery** — a bounded Claude Max subscription probe with tools disabled named a nonexistent Play Console specialist instead of the installed `/vibe`/`vibe-bot` pair. The main skill description now includes natural-language Play Console/GUI requests, the CLI/API/MCP-first boundary and the real adapter name; a regression and evaluation case cover the text contract. This does not prove live model selection or authorize Bot delivery. Claude CLI reported a USD cost-equivalent field for the probe; no second generation was attempted and account billing was not independently verified.
- **`/vibe` 2.11.12 Antigravity metadata compatibility** — locally verified CLI 1.2.12 `/usage` returns zero turns and zero tokens, then added only that exact version to the read-only collector allowlist. The observation does not establish account billing, model inclusion, generation availability or permission to use a direct CLI fallback.
- **Packaged `/vibe` self-test layout** — the catalog test now verifies the receipt-bound five-plugin candidate instead of assuming a source checkout, and the TDD guard regression reads the packaged Stack resource when present. Its CLI round-trip disables bytecode writes so the immutable candidate receipt remains valid after testing. Both source and packaged 82-case runs pass without weakening candidate discovery or the guard.
- **Discovery trigger follow-up** — restored the Korean phrases "오르카로 돌려", "하이드레이션 에러" and "스크린리더 테스트" in the compact `vibe` 2.11.6, `vercel-react` 0.1.2 and `accessibility-audit` 0.1.2 descriptions, without changing their bodies. Codex invocation guidance now uses the actual registered namespace. Added 30 controlled primary-skill selection cases and an offline scorer; missing observations remain pending, not a model-accuracy pass.
- **`/vibe` 2.11.4 / `vibe-bot` 0.9.0 user-test update** — applies Simon's 2026-09-24 Grok Bot organization snapshot (19 bots, six teams). New tasks/results use Relay only while preserving specialist identity; both Relay and specialist status gate publication. Analytics, AdMob and QA are distinct owners; `web-qa` remains unresolved Relay triage. Explicit free/reversible draft saves retain payment/publication/delete/credential hard stops. Previous specialist plans require their preserved original adapter; no automatic migration or resend. Offline tests cover the new routing; no live model/Bot validation is claimed.
- **`/vibe` 2.11.3 / `vibe-bot` 0.8.1 contract alignment** — the main runbook now consumes the durable Bot hub adapter and pinned result checks introduced in 0.8.0. Legacy unbound verification and collect exit codes cannot establish central completion. Bot evals cover observable draft, routing, recovery, acceptance and cost outcomes rather than manual paste or retired hub/webhook delivery. Source/fixture validation is not live Relay/account proof, model-mode measurement or installation.
- **Benchmark freshness truthfulness** — raw collection never edits Wiki timestamps/content/logs or the routing registry. Empty, failed, unimplemented, malformed or partial collections return `2` without replacing a prior cache; `--dry-run` writes no files. Successful snapshots remain explicitly unverified with an attempt timestamp and unknown data-as-of date. Cache replacement is atomic, and offline fixture regressions are included in skills CI. The external Wiki cron still needs separate exit-code integration; this is not a completed live benchmark refresh.

### Added
- **Relay 양방향 핸드셰이크** — 승인된 협업 루프에서 저장 상태 기반 읽기 전용 bus 감시, 코딩 과제·답변 우선 처리, 중복 운영 쓰기 확인 및 1회 알림 규칙을 연결했습니다. 기존 추가 과금·작업 발송·운영 변경 승인 게이트는 유지합니다.
- **`/vibe` 2.9.0 guarded Orca adapter** — registers native Task/spec, runtime, executable and exact workspace bindings with the durable plan; fresh account/billing evidence and an internal atomic claim gate one start. Lookup-only recovery, bounded CLI output and metadata-only result reporting preserve unknown costs without automatic retry, cleanup or acceptance. Local Claude/Codex flag-effort lanes only; Grok generation remains held, live billing/E2E and installed-version parity are not established.
- **`apps/ai-usage-widget/`** — Windows 작업 표시줄 AI 사용량 위젯 v2(Electron 44)를 이력 포함(git subtree)으로 통합. 공식 CLI 경로만 사용(Claude statusline 브리지, `codex app-server`, grok ACP billing, `agy -p "/usage"`), 가짜 수치·클라이언트 사칭 금지. 자체 `CLAUDE.md`·`DECISIONS.md`·`STATE.md`·`docs/` 포함.
- **`/ai-usage-widget-install`** (skills-src) — 위 위젯을 소스에서 빌드·검증(`pnpm verify`)해 사용자 전용 NSIS로 설치, `-Status` 점검, Claude 브리지가 남아 있으면 거절하는 `-Uninstall`. PowerShell 5.1 호환 스크립트 포함.
- `NOTICE` Trademarks 절 — 위젯에 쓰인 타사 마크는 MIT 범위 밖임을 명시.

### Changed
- **Skill discovery context** — compacted 12 routing/long descriptions while preserving skill bodies and safety controls; removed the 400-character authoring minimum. Codex duplicate exposure can be disabled by exact path without uninstalling skills. This is metadata optimization, not a claim of measured model routing accuracy or elimination of every host budget warning.
- **HTML 보고서 규칙 정렬 (지침 v8.1.1 · `html-default-output` 1.1.0 · `simonk-report` 1.1.0)** — 단일본 §6 'S 필수' 줄에 "스킬·템플릿과 다르면 바닥선이 이긴다"를 보강하고, §1 시각 명령을 `TZ=KST-9 date` 로 바꿨다(Git Bash 에서 `TZ=Asia/Seoul` 은 UTC 반환). `html-default-output` 은 길이 기준(100줄)을 버리고 §2 의 6개 목적을 따르며, 인터랙션 깊이를 L1~L4 → Lv1~Lv4 로 바꿔 §6 등급 S/M/L 과 구분했다. `simonk-report` 템플릿을 §6 S 등급으로 다시 썼다: 라이트/다크 자동 · 3색 · 한국어 절 이름 · 요약/상세 탭 · 메모 사이드바(localStorage→메모리, 복사 3단 폴백) · 다운로드 배너 · JS 가 꺼져도 본문 표시. 134개 스킬의 '완료 보고' 블록에 남은 "무JS" 문구는 이번에 고치지 않았다 — §6 우선 규칙으로 해소되며, 일괄 수정은 별도 결정.
- `CLAUDE.md` — "앱 코드 없음" 규칙에 `apps/ai-usage-widget` 예외와 그 폴더의 검증 방법을 추가.

## [1.7.0] — 2026-06-16

Sprint v38 — HTML 완료 보고 표준. 137 skill 일괄 적용. validator 0 error.

### Added
- **HTML completion-report standard appended to all 137 skills (skills-src + dev)** — every skill emits a self-contained HTML report with progressive-disclosure `[자세히]` buttons on completion. 단순 한눈 요약 + 직관적 inline-SVG 차트/이미지, 각 항목은 `[자세히]` 버튼 뒤 progressive disclosure.

## [1.6.0] — 2026-06-07

Sprint v37 — 디자인 시스템 영속화. 1 신규 skill. validator 130/130 pass / 0 error.

### Added — 1 new skill

차용·종합 출처: `anthropics/claude-code` frontend-design skill + `Dammyjay93/interface-design` 플러그인.

Product & Design (1):
- `/design-system-keeper` — 디자인 시스템을 세션 너머 영속·강제. 6 방향(Precision/Warmth/Sophistication/Boldness/Utility/Data) 선택 → `.design-system/system.md` 토큰 캡처·자동로드 → 기존 코드서 토큰 extract → 컴포넌트 drift audit. frontend-design의 distinctiveness(비-제네릭 방향성·분위기)와 interface-design의 persistence(system.md·audit)를 통합하고, Simon의 anti-slop 규칙(≤3색·no-gradient·Pretendard, 2nd-B DESIGN.md)과 조화(충돌 시 프로젝트 규칙 우선). `references/direction-and-aesthetics.md` 포함, `evals/cases.json` 3 케이스.

### Note
- simon-design-first(인테이크)·consistency-guard(데이터 일관성)·design-system-page(1회성 카탈로그)와 중복 회피 — design-system-keeper는 영속 system.md + audit 루프 담당.

## [1.5.0] — 2026-05-28

Sprint v36 — 외부 카탈로그 흡수. 11 신규 skill + 3 기존 skill 보강. validator 132/132 pass / 0 fail.

PR 머지: SimonK-stack #22.

### Added — 11 new skills

차용 출처: `zarazhangrui/frontend-slides`, `robonuggets/{design-system, html-it}`, `OpenSenseNova/SenseNova-Skills`, Claude Skills 2026 slide deck.

Engineering domain (5):
- `/vercel-react` — Next.js + Vercel best practices (Server vs Client Components, Edge runtime, ISR/SSR/SSG, hydration debugging)
- `/vue-best-practices` — Vue 3 Composition API + Pinia state management
- `/building-native-ui` — React Native + Expo (expo-router, FlashList, Reanimated, EAS)
- `/remotion-best-practices` — programmatic video (TypeScript + React composition/sequences)
- `/scientific-paper` — LaTeX + BibTeX + matplotlib/plotly + IEEE/ACM/Nature format (renamed from `claude-scientific` due to reserved-word rule)

Product & Design (2):
- `/slides` — zero-dep HTML 16:9 slides, 3 visual preview → pick pattern
- `/design-system-page` — design.md → design-system.html + A4 brand-book PDF

Knowledge & Memory (1):
- `/notebooklm-import` — YouTube transcripts + PDF + web → SimonKWiki pages

Skill DevOps / utilities (3):
- `/find-skill` — search awesome-claude-skills (26k★) + internal INDEX
- `/office-docs` — Docx/Xlsx/Pptx/PDF generation (Anthropic Big Four)
- `/web-publisher` — automated login + form fill + upload (browse + auth)

### Changed — 3 existing-skill boosts (no new skills)

- `html-default-output` — 4-level complexity classification 추가 (L1 Static / L2 Visual / L3 Interactive / L4 Throwaway tool). 차용 출처 `robonuggets/html-it`.
- `simonk` — Phase 1.4 Doctor Check 추가 (env health: git/network/disk/auth) — Boundary Check 직전, 기존 `gcloud-helper` skill 통합. 차용 출처 OpenSenseNova SenseNova-Skills.
- `simonk-report` — Optional VLM 품질 자체 검증 (chromium screenshot → vision 5-axis 점수 → <7/10 시 1회 auto-fix). opt-in `SIMONK_REPORT_VLM=on` env. default OFF, ~$0.05/회.

### Changed — catalog

- `.claude/skills/INDEX.md`: 8 신규 entry 를 Design / Implementation / Learning&Memory / Utilities 섹션에 추가
- `README.md`: 8 부서 표에 신규 skill 매핑 (Product&Design +2, Engineering +1 row, Knowledge&Memory +1, Skill DevOps +4), badge 120+ → 132+
- `README.en.md`: badge 107 → 132, sprint v36 absorption section 추가

### Notes

- 사용자가 본 흡수 결정에서 14 항목 전부 도입을 선택 (assistant 의 4 항목 권장과 반대). 토큰 비용 + 정체성 drift 우려는 commit body 에 기록. 실제 사용 빈도를 다음 세션부터 모니터링; 저사용 skill 은 향후 polish sprint 의 deprecation 후보.

## [1.4.0] — 2026-05-27

Sprint D — 전체 스킬 chain audit, Wiki 정합성, 설치 ease, 100% functional perfection.

PR 머지: SimonK-stack #9 #10 #11 #12 #13 + SimonKWiki #4 + 2nd-B #18.

### Fixed — Install & hook critical
- **B1** `scripts/install.sh`: 수동 install 시 `skills-src/` 90+ 스킬 누락 (이전엔 `.claude/skills/` 만 sync). (#9)
- **B2** `scripts/install.sh` + `.claude/hooks/session-start.sh`: "existing → skip" 정책으로 글로벌 영구 stale → `git pull` 가 반영 안 되던 문제. install.sh `--force` flag. session-start.sh SHA-aware 선택적 overwrite (installed-SHA ↔ current-SHA git diff 로 changed-skill set 만 force overwrite) + `SIMON_STACK_FORCE_SYNC=1` env. (#9)
- **B2-bis** `.claude/hooks/session-start.sh`: SHA-diff sed 명령이 separator `|` 와 ERE alternation `|` 충돌 → CHANGED_SET 추출 silently fail → B2 fix 가 사실상 작동 안 함. separator `#` 으로 교체. (#10)
- **C1** `connect-chrome` 폴더가 `open-gstack-browser` 와 동일 `name:` field → Claude Code dedupe → zombie. install/hook 의 sync loop 에 명시적 skip. Gstack auto-generated SKILL.md 라 직접 수정 금지. (#13)

### Fixed — Skill chain orchestration
- 5 SKILL.md self-reference 슬래시 alias 가 frontmatter `name` 과 불일치 → 정확한 이름으로 변경: `/ohmo` → `/simon-ohmo`, `/phase4-game` → `/phase4-game-orchestrator`, `/session-export` → `/session-context-export`, `/keepass` → `/keepass-helper`, `/gcloud` → `/gcloud-helper` (`docs/CURATED-SKILLS.md` 포함). (#9)
- `simon-design-first` Step 5: 4 → 7 design skill 전체 chain 으로 확장. `/plan-design-review` + `/design-review` 가 위임 분기에서 빠져있던 문제 해결. (#11)
- `app-dev-orchestrator` 단계 3.5 (`simon-design-first` proxy) 신규 — description 이 명시한 "mandatory proxy before /design-consultation 등" 계약을 본문 chain 에 반영. (#11)
- `simon-design-first` Step 5.5: 5 시나리오 decision matrix (zero-to-one / existing refactor / live polish / variant only / external Stitch only) — chain bloat 방지 + LLM 가지치기 가능. (#12)
- `simon-research` description: orchestrator coverage 를 `app-dev-orchestrator` 에서 `dev-orchestrator` + `security-orchestrator` 까지 확장. (#13)
- `payment-integrator` Related Skills: `subscription-manager-selector` back-ref 추가 (asymmetric link graph 해소). (#13)
- `test-gen` Related skills trailer 추가 (canonical 4-skill cross-ref). (#13)
- `wiki-ingest` / `wiki-query` / `wiki-lint`: bidirectional cross-refs 추가 (3 skill 이 같은 vault 다루는데 서로 무링크였음). (#13)

### Fixed — Docs / Wiki
- `templates/CLAUDE.md`: simon-stack "13개" 표기 → "100+개" + 카테고리 재정리 (Orchestrator / 방법론 / 보안 / 그로스·수익화 / 도구·헬퍼). (#9)
- `docs/USING-IN-OTHER-REPOS.md`: stale 카운트 (24개 / 28+ / 55+ / 60+) → 100+ 통일. (#9)
- `README.md` / `README.en.md`: "0 errors / 0 warnings" → "0 errors / 56 minor warnings" (실측, description score 등 비차단). (#10)
- `docs/INSTALL.md`: 36 Gstack / 24 simon-stack → 38+ / 100+ + `~/.claude/.simon-stack-installed` marker 안내 추가. (#13 follow-up)
- **SimonKWiki PR #4**: `wiki/entities/tools/getdesign-md.md` 의 broken `[[design-consultation]]` / `[[design-shotgun]]` / `[[simon-design-first]]` → backtick (skill names, not wiki pages). `wiki/index.md`: last-updated 2026-05-25 → 2026-05-27, 페이지 카운트 메인 89→129, total 115→155.

### Fixed — Downstream (2nd-B repo, PR #18)
- `.claude/settings.json`: inline-bash hook → `templates/bootstrap-session-start.sh` 정식 위임 형식.
- `.claude/hooks/session-start.sh` (신규): bootstrap script + `SIMON_STACK_REPO` default 를 `Simon-YHKim/SimonK-stack` 로 명시 (transferred URL redirect 의존 제거).
- `CLAUDE.md`: ghost slash commands `/context-save` / `/context-restore` → `/checkpoint` + `/context-guardian`.

### Added
- `scripts/install.sh`: `--force`, `--no-backup`, `--help` flags. install 후 `~/.claude/.simon-stack-installed` 에 SHA 기록.
- `.claude/hooks/session-start.sh`: SHA-aware selective overwrite + `SIMON_STACK_FORCE_SYNC=1` env var.
- 2nd-B 같은 다운스트림 repo 의 정식 bootstrap hook 패턴 (templates/bootstrap-session-start.sh + bootstrap-settings.json) 검증·문서화.

### Verified
- 108 SKILL.md 모두 `validate_skill.py` 0 errors (56 minor warnings — W013 long ref no-TOC 33 / W009 path resolve 15 / W006/W007/W004 8 — 모두 비차단, cosmetic).
- 106 unique invocable skills (connect-chrome dedupe 후).
- 6 orchestrator chain + 7 design skill chain + 6 chain category 전수 audit (Planning / Implementation / Security / Ship & Deploy / Growth & Monetization / Korean & Helper / Wiki & Memory) — chain integrity strong.
- Wiki health: lint-report v4 후 mostly-healthy (E3→E0 after fix, W2 user-judgment 잔존).
- End-to-end: 2nd-B bootstrap hook → `~/.simon-stack-src` clone → upstream session-start.sh delegate → global `~/.claude/skills` sync 정상 동작.

### Follow-ups
- gstack upstream 99 commits behind (`~/.claude/skills/gstack/` 38 modified files) → 사용자 직접 `/gstack-upgrade` 호출 권장 (destructive 변경 위험 — 자동 처리 안 함).
- W009 false-positive 다수 (`scripts/X.ps1` 가 repo-root 기준인데 validate_skill.py 가 skill-folder 기준 resolve) → upstream Skill-Agent (`Learner-thepoorman/Skill-Agent`) PR 별도.
- W013 (reference 파일 > 400 lines + no `## Contents`) → 33 references TOC 추가 별도 작업.
- Windows-native `install.ps1` (bash 의존 제거) — 다른 머신용 nice-to-have.

## [1.3.0] — 2026-04-16

### Changed — Token optimization + README rewrite
- **구조 분리**: `.claude/skills/` 20개 → `skills-src/` 16개 + `.claude/skills/` 4개 (commit, review, skill-gen-agent, context-guardian)
  - 매 tool call 마다 55+ skill description 이 system-reminder 로 주입되던 토큰 폭발 해결
  - `skills-src/` 는 Claude Code 가 무시 → 개발 중 토큰 사용량 극감
  - 설치 시 hook 이 양쪽 모두 `~/.claude/skills/` 로 복사 (기존 동작 유지)
- **session-start.sh** — `skills-src/` + `.claude/skills/` 양쪽에서 복사하도록 수정
- **setup-repo.sh** — vendor mode 소스 복사 + embedded hook 동일 수정
- **CLAUDE.md** — 디렉토리 구조, 검증 명령, 금기 경로 업데이트

### Docs
- **README.md** — 1,675줄 → 308줄 (81% 축소). 카탈로그 테이블 + 간결한 구조로 리라이트
- **docs/SKILL-REFERENCE.md** — (신규) 상세 skill 알고리즘 문서 (README 에서 분리)

## [1.2.0] — 2026-04-14

### Added — Meta + session management
- **`skill-gen-agent`** — vendored from `github.com/Learner-thepoorman/Skill-Agent`.
  Provides `validate_skill.py`, `test_skill.py`, `refactor_skill.py`,
  `version_log.py`, `install_skill.py` scripts + references + templates
  for creating and improving Claude Code skills from within the repo.
- **`context-guardian`** — 3-mode skill for Claude Code session health:
  - Prevention: inserts `<!-- context-guardian-rules:v1 -->` block into
    CLAUDE.md + generates `.claudeignore` (idempotent)
  - Monitoring: `context_limit_log.json` with measured-not-hardcoded
    token limits, `--load` / `--record` / `--check` subcommands,
    80% / 90% threshold warnings
  - Recovery: `SESSION_RECOVERY.md` generator with git state auto-fill,
    secret-pattern abort, ready-to-copy next-session prompt
- 3 bundled scripts: `install-rules.sh`, `create-recovery.sh`,
  `update-context-log.sh`
- `references/templates.md` documenting all 4 output artifacts
- `evals/cases.json` with 4 test cases per skill

### Validated
- All 20 skills pass `validate_skill.py` with 0 errors / 0 warnings
- Both new skills pass `test_skill.py --dry-run`
## [1.1.0] — 2026-04-13

### Added — Repo hygiene + cross-repo distribution
- `.gitignore` — `.claude/settings.local.json`, `.bak`, OS artifacts, editor files, node/bun
- `LICENSE` — MIT + upstream credits (Gstack, Superpowers, ECC)
- `CHANGELOG.md` — this file
- `scripts/setup-repo.sh` — 다른 레포에 simon-stack 설치 (vendor / bootstrap 모드)
- `templates/bootstrap-session-start.sh` — 얇은 drop-in hook
- `templates/bootstrap-settings.json` — settings.json 템플릿
- `docs/USING-IN-OTHER-REPOS.md` — 4-시나리오 결정 트리 가이드

### Fixed
- `scripts/session-start-instincts.sh` — `grep -c` dual-output 버그 (`0\n0` 줄바꿈) + 템플릿 placeholder 가 "최근 실수"에 끼어드는 문제 해결

### Docs
- README 에 cross-repo 섹션 링크 추가
- `.claude/skills/README.md` 를 INDEX.md 포인터로 갱신

## [1.0.0] — 2026-04-12

### Added — simon-stack 통합 스택
- **Orchestrators**: `app-dev-orchestrator` (21단계 마스터 파이프라인),
  `security-orchestrator` (5단계 보안 감사 메타)
- **Security**: `security-checklist` (RLS/구독/RateLimit/예산),
  `authz-designer` (RBAC/ABAC/ReBAC + IDOR 감사),
  `paid-api-guard` (유료 API 6층 방어 + API 설계)
- **Method (simon-\*)**: `simon-tdd` (RED-GREEN-REFACTOR),
  `simon-worktree` (병렬 세션 격리), `simon-research` (리서치 우선),
  `simon-instincts` (누적 학습)
- **Tools**: `nextjs-optimizer` (Next.js 5대 최적화),
  `stitch-design-flow` (Stitch 프롬프트 생성기),
  `project-context-md` (프로젝트별 CLAUDE.md 템플릿)
- **Instincts**: 4 seed 파일 (`mistakes-learned`, `project-patterns`,
  `korean-context`, `tool-quirks`)
- **Templates**: `templates/CLAUDE.md` (글로벌 CLAUDE.md, Boris 원칙 + skill 맵)
- **Scripts**:
  - `scripts/install.sh` — 로컬 데스크탑 설치
  - `scripts/session-start-instincts.sh` — user-level instincts 요약 hook
- **Hook**: `.claude/hooks/session-start.sh` — Claude Code 웹 매 세션 bootstrap
- **Config**: `.claude/settings.json` — SessionStart hook + Skill permission
- **Docs**: `README.md`, `docs/INSTALL.md`, `docs/MORNING-START.md`

### Infra
- Gstack 풀 런타임 (36 skills + bin/scripts/lib + bun install)
- 매 세션 idempotent 재설치 (marker 파일 기반)

## [0.1.0] — 2026-04-12

### Added — Base
- `commit`, `review`, `debug`, `refactor`, `test-gen`, `explain` —
  6 일반 개발 skill
- `.claude/skills/README.md` — 최초 skill 안내
