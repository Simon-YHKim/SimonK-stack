# D-131 후보 · /vibe 2.29.0 모델 배정

2026-11-24 KST · Simon 사용자 지시 · 브랜치의 구현 결정. 허브 원장 반영, 게시와 설치 승인은 별도다.

> gpt의 사용 한도가 복구 되었으니, gpt 6.1 계열들을 모두 6.2 계열로 vibe 스킬을 업데이트 한 뒤에, (astra, sol) 병렬로 최대한 돌려서 gpt 계열 모델을 최대한 활용할수 있게 하자. claude 혼자할필요 없어! 추가로 grmini(agy) 역시 gemini 4 neon, argon, hydrogen 이라는 모델들이 업데이트 되었으니 사용량을 고려해서 바이브 스킬에 편입시키고 작업을 시키자! (gpt 이던, gemini 이던, 항상 x 또는 애용갤의 사용자 후기를 확인하고 실효성을 생각해야해. 애매할때는 사용자 후기를 따러라. 예를들어 '한국어 글 작성은 gemini 가 최고존엄인 듯' 이런식의 문장 같은거)

## D-153 (2026-12-23) — Opus·Sonnet 5.6 와 Gemini Helium 이 앞 세대 자리를 받는다

Simon 지시: "깃허브 푸시 내용들을 확인하고 스킬을 최신화 및 디벨롭 해줘." 순위표 rank.6 은 12-21 에, 경로 모델의 확인 시각은 12-20 에 끝나
/vibe 의 모든 후보가 `REGISTRY_STALE` 이었다. 사실을 다시 읽고(모델 카탈로그 지도의 D-153 갱신 기록) 세대만 바꿨다. 순위·effort 는 그대로다.

- 출시: Anthropic 이 12월 21일 Claude Opus 5.6·Sonnet 5.6 을 냈다(1M 컨텍스트·128K 출력, $4/$20·$2/$10, 기본 effort medium). Claude Code
  2.1.354 부터 `opus`·`sonnet` 별칭이 5.6 이다. Google 은 12월 18일 Gemini Helium 을 GA 로 냈다(Hydrogen 후속, thinking minimal~xhigh,
  $1.50/$0.075/$7.50, Antigravity 기본 모델).
- 자리: Opus 5.5 12자리 → Opus 5.6, Sonnet 5.5 6자리 → Sonnet 5.6, Hydrogen 4자리 → Helium. Helium 은 Hydrogen 의 agy 레인
  (`gemini-helium-medium`, 같은 과제·시간 한도)과 C-platform 첫 자리를 받는다. Orca 레인은 5.6 canary 전까지 5.5 정식 ID 를 보낸다.
- 별칭 실측(12-23 08:13~08:22 KST): 이 세션(Claude Code 2.1.353)의 Agent `opus`·`sonnet` 은 `claude-opus-5-5`·`claude-sonnet-5-5` 로,
  Orca 터미널의 새 대화형 세션(2.1.356, 호스트 `claude-opus-5-6`)의 같은 별칭은 `claude-opus-5-6`(18.9초)·`claude-sonnet-5-6`(21.3초)로
  답했다. 그래서 하위 에이전트 후보는 호스트 기록의 `version` 이 별칭을 그 모델로 푸는 범위일 때만 생긴다(`claude_host.ALIAS_VERSIONS`).
  헤드리스 `claude -p` 는 과금이 확인되지 않아(ai-debate 규칙상 UNKNOWN) 쓰지 않았다.
- canary(같은 시각, 입력은 브리프 파일 둘): 심은 결함 6개 리뷰와 숨은 시험 12개로 채점하는 `merge_intervals` 구현.

| 모델 | 리뷰(결함 6) | 구현(시험 12) | 비고 |
|---|---|---|---|
| Opus 5.6 · Sonnet 5.6 (Agent, 2.1.356) | 6/6 · 6/6 | 12/12 · 12/12 | 답한 모델 ID 확인 |
| Opus 5.5 · Sonnet 5.5 (Agent, 2.1.353) | 6/6 · 6/6 | 12/12 · 12/12 | 대조군 |
| Helium medium (agy) | 6/6, 14.7초, 32,588 토큰 | 12/12, 9.5초, 31,805 토큰 | |
| Hydrogen medium (agy) | 6/6, 13.3초, 33,121 토큰 | 12/12, 15.1초, 32,600 토큰 | 대조군 |

과제가 작아 품질 차이는 드러나지 않았다. 경로가 돌고 어느 모델이 답하는지만 확인한 것이다. 장시간 에이전트 작업·UI 품질·긴 리뷰는 재지
않았으므로, 5.6·Helium 자리의 산출물도 지금처럼 다른 벤더 리뷰나 수용 조건별 시험으로 받는다.

## D-142 (2026-12-13) — Astra 자리는 GPT-6.3 Astra

Simon 지시: "vibe 스킬 관련 해서, gpt 업데이트가 있어. 확인하고 배정하자." 아래 표의 'GPT-6.2 Astra' 자리는 모두 `gpt-6.3-astra` @xhigh 가 맡는다. Sol 자리는 그대로 `gpt-6.2-sol` 이다(6.3 Sol 은 없다). `gpt-6.2-astra` 는 레지스트리에 남지만(Codex 목록에 그대로 있다) 순위표와 Orca 레인에서는 빠졌다(WITHDRAWN_LANES, 원장 호환용 키).

- 출시: OpenAI 가 12월 11일 GPT-6.3 Astra 를 새 플래그십으로 냈다. Codex 0.177.3 번들 카탈로그의 기본 모델이고 `minimal_client_version` 0.177.0 이라 이 PC 의 codex-cli 를 0.174.0 에서 0.177.4 로 올린 뒤 계정 목록에 보였다(plan prolite 포함). 같은 목록은 6.2 Astra 를 "Previous generation" 으로 적는다.
- 공식 수치(OpenAI 자체 측정): Terminal-Bench 4.1 67.3%(Opus 5.5·Fable 5.2 65.8%, Gemini 4 Neon 61.2%), FrontierCode-AA 2.0 48.4%(Fable 48.8%), AA Intelligence Index 64.0(Fable 64.8). API 단가는 6.2 Astra 와 같다(입력 $8 · 캐시 $0.40 · 출력 $40). OpenAI 는 ChatGPT Plus·Pro·Business 의 6.3 Astra 사용 한도를 6.2 Astra 대비 3배로 늘렸다(발표문). 이 PC 계정(prolite)에 같은 배율이 적용되는지는 확인하지 못했다.
- 반대 관측: 외부 보도는 AA-Omniscience 환각률이 64%로 6.2 Astra·Fable 5.2(59%)보다 높다고 적는다. 출시 이틀째라 애용갤·Reddit 사용기는 찾지 못했다. 그래서 GPT 산출물 수용 규칙(다른 벤더 리뷰 또는 시험 증거)은 그대로 둔다.
- 새 단계 `persistent`: 한 요청에 몇 시간~하루를 쓰는 지속 작업 모드다. 일반 워커 effort 가 아니므로 `model_registry.HARNESS_MODES` 에 넣어 `ultra` 처럼 뺀다.
- canary(12-13 오전 11시 20분대 KST, codex-cli 0.177.4, `codex exec --ephemeral --ignore-user-config --sandbox read-only`, 빈 폴더, 입력은 프롬프트 안에만, xhigh, 6.3 과 6.2 를 같은 과제로):

| 과제 | GPT-6.3 Astra | GPT-6.2 Astra |
|---|---|---|
| 최종 리뷰: 심은 결함 6개(경쟁 상태·벽시계·무한 루프·없는 값 반환·권한 캐시 무효화 없음·PEP 479) | 6/6 + 유효 추가 2건(음수 n·캐시 메모리), 블라인드 채점 | 6/6 + 같은 추가 2건 |
| 구현: SemVer 2.0.0 정렬 키(숨은 시험 73개, 정답·오답 구현으로 시험 자체를 먼저 검증) | 73/73 | 73/73 |
| 추론: 라인 밸런싱 최소 작업장(RPW 휴리스틱은 7, 정답 6) | 6 · 배정 유효 · 하한 증명 | 6 · 배정 유효 · 같은 증명 |
| 걸린 시간 합계 | 44.2초 | 59.2초 |
| 출력 토큰(추론 포함) 합계 | 1,395 | 2,006 |
| 셸 명령 실행 | 0 | 0 |

품질은 같았고 6.3 이 25% 빨랐고 출력은 30% 적었다. 과제 셋은 작고 정답이 정해진 문제라 장시간 에이전트 작업·연구·UI 품질은 재지 않았다. 배너는 `model: gpt-6.3-astra`, `reasoning effort: xhigh` 였다. ai-debate OpenAI 좌석도 그 좌석의 argv 그대로 고정 질문(2026년 12월 평일 수, 정답 23)에 맞게 답해 6.3 Astra 로 옮겼다(ai-debate 0.2.11).

## 배정과 확인 방법

| 작업 | 기본 선택 | 결과를 받을 때 |
|---|---|---|
| 일상 구현·문서·1차 리뷰 | GPT-6.2 Sol. 검토만 하면 Hydrogen low도 같은 순위 | 수용 조건별 테스트 결과 또는 다른 벤더의 리뷰. stub, 요구사항 누락, 범위 밖 diff 확인 |
| 설계·복잡한 디버깅·연구·에이전트·최종 리뷰 | GPT-6.3 Astra @xhigh(D-142, 그 전 6.2 Astra). 독립 단계는 Sol과 동시에 배정 | Claude 순서 유지. GPT 두 모델은 한 벤더이며 Codex 한도를 공유 |
| 한국어 산문 | Neon medium 초안, 사용할 수 없으면 Argon high | 다른 벤더가 수치·고유명사·날짜·주장·문장 사이 모순 대조 |
| 코드·설계 보조 / 대량 / 추론 2차 의견 | Neon high / Hydrogen low / Argon high | agy는 제공한 브리프의 텍스트 결과를 한 번 반환. 실행 직전 모델 목록과 포함 사용량 재확인 |
| 화면 조작 | Codex Computer Use 담당은 6.3 Astra(D-142) | 현재 호스트와 모델이 확인돼야 한다. Bot 우선·로컬 도구·사람 승인 조건 유지. 새 Terra가 나오면 같은 과제로 재평가 |

D-101의 GPT 한 자리 제약과 D-130의 6.1 Sol 공정 예외는 종료한다. 6.1 Terra·Sol과 6 Astra의 과거 원장 키는 보존한다.
D-127 순위는 11월 24일 06:07:33부터 12월 1일 00:00 KST까지다.
Argon의 공개 API 도입 가격이 12월 1일 바뀌므로 그때 재검토한다. 이 단가는 구독 포함 사용량과 별개다.
D-74에 따라 측정값이 85% 이상이거나 불명·오래됨이면 보내지 않는다. 재시도와 병렬 실행은 기존 실행 예산 안에서만 허용한다.

## 근거와 반대 관측

- 로컬에서 Codex 모델 캐시의 6.2 Astra·Sol, 6.1 Terra·Sol을 확인했다. 6.2 Terra는 없었다. 코디네이터가 codex-cli 0.171.0과 Terra probe 성공을 보고했다. 이번에 확인한 agy 1.5.15 목록은 Neon·Hydrogen low/medium/high/xhigh와 Argon low/medium/high를 포함한다. `/usage`는 0턴·0토큰이었고 공유 5시간·주간 창을 확인했다. 사용량 측정은 모델 실행 증거와 구분한다.
- OpenAI의 모델 선택표는 일상 코딩에 Sol, 복잡한 엔지니어링에 Astra를 안내하고 컴퓨터 사용 표에도 6.2 Astra를 첫 자리에 둔다. Codex 기본 문맥 Astra 272K·Sol 500K와 11월 17일 출시는 코디네이터의 출처 조사다. API 문맥 크기와 구분한다. [공식 선택표](https://developers.openai.com/api/docs/guides/model-selection) · [발표 X](https://x.com/OpenAIDevs/status/2122752394002071717) · [Codex 기본 설정 자료](https://www.memorylake.ai/en/blogs/gpt-6-2-astra-vs-sol-codex)
- 코디네이터가 전달한 AA 측정에서 Astra의 Coding Agent Index는 전 세대와 비슷했고 Sol은 6.1 대비 3점 낮았다. SWE-Atlas-QnA 하락과 max effort 환각률 Astra 59%·Sol 55%는 해당 평가 수치다. HN·블로그의 첫 출력 품질 평가는 엇갈렸고 요구사항 생략, 미완 구현을 완료로 보고, 불필요한 수정에 관한 불만도 있었다. 두 X 링크는 여기서 403이어서 수치를 직접 대조하지 못했다. [AA X](https://x.com/ArtificialAnlys/status/2122751016055754830) · [HN 토론](https://news.ycombinator.com/item?id=50535230) · [GPTunneL 후기 모음](https://www.gptunnel.ru/en/blog/gpt-6-2-astra-sol-reviews)
- 코디네이터의 1차 검색에서는 애용갤·X의 한국어 사용기를 직접 찾지 못했다. 이번 추가 검색에서는 애용갤 사용자가 medium~high Sol의 코딩·리뷰 효율을 긍정적으로 평가하면서 UI 기본 결과에는 구체적인 지시가 필요했다고 썼다. 다른 사용자는 Astra의 결과 품질과 함께 엉뚱한 부분에 집중하는 사례를 적었다. 모델·과제가 같은 후기에 우선순위를 둔다. [Sol·Astra 24시간 사용기](https://gall.dcinside.com/mgallery/board/view/?id=ai_utilize&no=192862) · [Astra 사용기](https://gall.dcinside.com/mgallery/board/view/?id=ai_utilize&no=192462)
- Google의 발표는 Neon xhigh의 AA 코딩 지수 1위와 네 단계의 effort를 명시한다. 애용갤의 위젯 제작자는 한 번에 나온 디자인을 좋게 평가했다. 코디네이터 조사에는 잦은 도구 호출·과잉 검증 의견도 있다. [Google 발표](https://discuss.ai.google.dev/t/gemini-4-neon-and-orchestrator-neon-are-now-available-in-google-antigravity/202301) · [Neon 위젯 사용기](https://gall.dcinside.com/mgallery/board/view/?id=ai_utilize&no=195165) · [코딩 비교](https://bito.ai/blog/gemini-4-neon-vs-carbon-hydrogen/)
- 작문 평가는 갈린다. 긍정 요약은 코디네이터가 전달했고 해당 페이지를 이번에는 열지 못했다. 부정 요약의 원문 제목은 반복적인 정정 문체를 지적한다. 한국어 글의 논리 오류율 측정으로 해석할 근거는 없다. 11월 19일 사용자의 Neon 선호와 한국어 초안 지정에 따라 Neon을 먼저 쓰고 D-126에서 선호됐던 Argon을 보존한다. [부정 후기와 원문 표시](https://www.promppy.com/item/3199544) · [긍정 후기 링크](https://www.promppy.com/item/3191071)
- Hydrogen은 일상 코딩·에이전트 작업에 맞게 설계됐다. 비교 자료에는 Argon에 필적하는 코딩과 많은 단계 수에 관한 평이 있다. Argon은 추론 2차 의견에 배정한다. [Google Hydrogen](https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen) · [Google Argon](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon) · [Hydrogen 비교](https://the-decoder.com/googles-gemini-4-hydrogen-outscores-the-bigger-argon-just-four-weeks-after-its-launch/) · [Gemini 비교·12월 가격](https://medium.com/data-science-in-your-pocket/gemini-4-neon-vs-carbon-vs-hydrogen-vs-argon-cd5377c1f812)

## 승격 조건

기존 prospective 24시간 공개 피드백 창과 서로 다른 관측 시점 2개(간격 20시간 이상)를 지킨다.
과거 글의 게시일을 이 PC의 관측 시각으로 소급하지 않는다. 이번 편집은 해당 watch 영수증이나 6.2 전송 canary를 만들지 않았다.
배포 승인에는 후보 소스 SHA와 Claude/Codex 배포 digest의 별도 확인이 필요하다. D-130 허용값은 이 후보를 승인하지 않는다.
