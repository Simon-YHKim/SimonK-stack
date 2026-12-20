# STATE — AI Usage Widget v2
> 덮어쓰기. 네 절만. 갱신 26.12.20 12:36 KST · Claude Code(워크트리 `SimonK-stack-aiuw-agy-261220`, 브랜치 `fix/aiuw-agy-groups-261220`)

## 완료
- 09.15~10.25: v1 재구성, 공급자 4종 실측, NSIS 설치, SimonK-stack 통합(PR #48), 이후 PR #58~#201 반영·재설치. 세부는 HANDOFF 각 블록과 DECISIONS
- 26.11.28: Claude 브리지 대상 재지정 UI(PR #214)·model-news 테스트 정리(PR #215) 머지·재설치(app.asar `41985a406d64`)
- 26.12.20(브랜치, 미머지·미설치): agy 1.6.1 대응 — `agy usage --json` 서브커맨드(없으면 종전 `-p /usage`), `disabled` 버킷을 `꺼짐`으로, 그룹이 둘 이상이면 칸에 그룹당 한 줄(`GM 0% 남음 20h 43m` / `CG 100% 남음`), 팝업은 그룹 제목+모델 목록별 상자. 삭제한 Grok 계정의 Bot 칸이 남던 문제 — Bot 조회·값·칸·카드를 켜진 Grok 계정에 묶고 Grok 계정이 없으면 수동 Bot 기록을 지움(DECISIONS 26.12.20 12:34 네 줄). `pnpm verify` exit 0(59파일·723테스트), `pnpm build` exit 0, 스모크 exit 0

## 진행중
- 팀 리드 리뷰 대기: 브랜치 `fix/aiuw-agy-groups-261220`(push·PR·설치 안 함)

## 다음
- 리뷰 → PR → CI → 머지 → 설치 스킬로 재설치 → 실제 작업 표시줄에서 agy 칸 `GM`·`CG` 두 줄과 Bot 칸 사라짐 확인
- 관찰: `agy usage`의 5xx 실패 문구(재시도 정규식은 `/?usage failed: … (code 5xx)`로 넓혀 둠, 미실측), 이전부터의 관찰(Claude 5H 누락, `grok billing has unrecognized fields`, agy `empty model catalog` 경고)

## 막힌 것
- 없음. 미확인: 서브커맨드가 없는 agy의 실제 `usage --help` 출력(가짜 agy로만 확인), 실제 설치본 화면(이번 작업은 설치 금지), 그룹이 셋 이상인 agy 응답에서 셋째 그룹은 칸에 안 보임(팝업·툴팁에만)
