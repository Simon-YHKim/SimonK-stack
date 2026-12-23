# Orchestration contract: Korean prose and image lanes

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Image and Korean prose routing

The model-release watch (`references/model-release-watch.md`) records the dated sources behind the table. Claude and
Codex use the same table and acceptance standard but may have different eligible routes. `IMAGE_GENERATION` compiles
to `kind=image`, never text-model `VISION`. D-149 (Simon, 2026-12-13): by default it runs in the ChatGPT web lane
(below); Codex `image_gen` (D-121) runs only when the request names it, under
the D-74 usage gate only (ChatGPT login, verified account, fresh `codex` usage under 85 percent, no reached limit).
Run `python scripts/execute_codex_image.py --prompt-file <brief> --out <absolute .png>` (`--transparent` for alpha):
one `codex exec`, PNG from the rollout, a receipt beside it, no retry. Exit 3 is a usage refusal; never switch to a
paid image API; the D-32 `host-image` adapter stays optional. `KOREAN_PROSE` (D-126) is `kind=prose`: one Neon medium `agy --print` under the same gate; when it is blocked, Carbon medium through the same runner, then Opus 5.6 @medium as a subagent (D-150, D-153; the ranked effort is the ceiling, two steps lower up to 300 `length_chars`, one up to 1500). A required review step fact-checks every draft. See
the sections below.

## Korean prose ranks (D-143, D-150)

Simon's `KOREAN_PROSE` order (D-150, rank.5) is Neon medium through `agy --print`, then Carbon medium through the same
runner (the tool rows, `agy_lanes.PROSE_MODELS`), then Opus 5.6 @medium as a subagent of this Claude session (a model
row; Opus 5.5 until D-153). D-143 had Neon xhigh, then GPT-6.3 Astra @high, then Sonnet 5.5 @xhigh. The planner ranks the tool and the model
rows together; inside one rank the least-used route wins. A model row runs only on its ranked route: Astra on
`(codex, cli)` with `scripts/execute_codex_cli.py`, a Claude model on `(claude, host-subagent)` with the handoff's
`agent: {model, effort}`. Each goes through `assess_candidate` (availability, registry, inclusion, usage
under 85%, quality, surface pin, reviewer vendor and, for the CLI, the tool-free one-send contract: no `skills`, the
exact `cli` binding, no dependencies). The humanize-korean rules travel as `PROSE_RULES` principles; the host runs its
polish on the draft and a review step from another vendor checks numbers, names and facts (D-107, D-144).

The row's effort is the ceiling. The node's `length_chars` (a positive integer, the expected length of the text)
steps it down on the ladder low, medium, high, xhigh: up to 300 characters two steps, up to 1500 one, longer or
unknown none. So the Opus row runs at low or medium (Sonnet at xhigh would run at medium, high or xhigh). The handoff
records `effort_by_length`. Astra keeps its D-101 xhigh pin except where `OWNER_EFFORT_EXCEPTIONS` names one task
type: low to high for `KOREAN_PROSE` (D-143), and the efforts Simon ranked in D-150 (`CODE_CLEANUP` high, `WRITING`
medium, `DESIGN_UI` high). Each exception replaces the pin for that type only, in the policy check, the planner and
the Codex CLI runner.

## ChatGPT web image lane (D-149)

Hub D-149 (Simon, 2026-12-13): image assets (backgrounds, characters, icons) are made in the ordinary ChatGPT web
UI that Simon watches, which saves Codex image-generation usage. `requested_image_tool(step)` picks the lane. The
explicit `image_tool` field (`chatgpt-web`, `codex-image` or `host-image`) is authoritative: the coordinator sets
`image_tool: codex-image` whenever Simon asks for Codex image generation, in any phrasing. Without the field, text in
`task`, `acceptance`, `brief` or `notes` is a narrow backstop that picks the D-121 lane only when it names the tool:
the whole token `image_gen` (with or without Codex before it, never inside "image-generation"), or Codex/코덱스
directly followed by image/이미지 ("Codex 이미지로", "코덱스 이미지 생성", "Codex image generation"). A verb alone
("Codex로 그려", "Generate the icon with Codex") does not count: without the field such a request stays on the web
lane, which spends no Codex usage. A reference is not a request ("Codex 이미지 가이드를 참고해", "the Codex image
docs"), and a negation counts only when it governs the same mention in the same sentence: "Don't use Codex
image_gen", "instead of Codex image_gen", "Codex 이미지 말고". A separate "Avoid Codex for copy" does not cancel a named
image tool. Everything else is `chatgpt-web`. The planner records the choice as `image_request: {tool, source}`.

An explicit `codex-image` or `host-image` request considers only `runtime.image_tools` entries of that transport;
every other entry is rejected with `CODEX_IMAGE_REQUESTED` or `HOST_IMAGE_REQUESTED`. When none of them is eligible
the node is blocked with `CODEX_IMAGE_NOT_ELIGIBLE` (or `HOST_IMAGE_NOT_ELIGIBLE`) and
`IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL`, and `selection.on_blocked` says "ask Simon": the host adapter never stands
in for Codex, nor Codex for the host adapter.

The web lane needs `chatgpt-asset-chats` in the catalog as a filesystem skill with a SHA-256. The planner binds it
(name, path, sha256) like a `skills` entry and never assesses `runtime.image_tools` for the node. It also reads the
launcher `open_chats.py` and its helper `pro_model.py`, resolved inside the skill folder, and pins their SHA-256 in
`handoff.skill.files`. Without the skill the node is blocked with `IMAGE_WEB_SKILL_NOT_FOUND`, and without either
script with `IMAGE_WEB_LAUNCHER_MISSING`, each with `IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL`; `selection.on_blocked`
says "ask Simon" and an eligible Codex tool is not taken. The route is surface `chatgpt`, vendor `openai`, transport
`chatgpt-web`, model `gpt-6-pro`, billing `{mode: subscription, attended: true, api_fallback_disabled: true}`,
`reserved_upper_usd` 0 and `actual_usd` null. The handoff:

```json
{"kind": "chatgpt-web", "skill": {"name": "chatgpt-asset-chats", "path": "<SKILL.md>", "sha256": "<hex>",
           "files": {"scripts/open_chats.py": "<hex>", "scripts/pro_model.py": "<hex>"}},
 "read_skills": ["<SKILL.md>"], "runner": "scripts/execute_chatgpt_assets.py", "max_tabs": 5,
 "model_check": "GPT-6 Pro before every send", "completion": "user-confirmed", "auto_fallback": null,
 "brief_rules": ["<four rules>"], "states": ["not_opened", "draft_open", "waiting_review",
 "uncertain_check_chat", "final"], "status_on_dispatch": "waiting_user"}
```

The host writes one UTF-8 JSON brief in the skill's format: a shared `style`, and per area a `name`, one
representative `sample` and its `finals`. Independent areas (background, character) are separate chats; one
character's expressions and poses stay in one area as its finals. The first request per area is one sample. Simon
revises and approves in that tab; an approved sample that meets the delivery spec is used as is, and only the missing
variants follow in the same chat. Simon downloads with ChatGPT's own button into `<brief stem>-images/`. The launcher
copies each download out under its own name (Windows device names such as `NUL` get a `_` prefix) and links the
finished copy in with one step that fails when the name exists, so no empty or partial file appears and an existing
file is never replaced (` (2)`, ` (3)` …). On a Windows volume without hard links (exFAT, FAT) that step is a
same-folder rename, which Windows also refuses onto an existing name. Temporary files are created exclusively under unique names, and an images
folder that is a link or junction is refused before the browser opens. A copy cut off by closing the browser is named
and makes the launcher exit nonzero.

The runner is stdlib only, with no network, no retry and no fallback. Exit 0 is ok, 2 a usage or plan problem, 3 a
refusal and 4 a launcher that failed or could not start, or a state file that could not be written
(`IMAGE_WEB_STATE_WRITE_FAILED`). Every command takes the plan:

```text
python scripts/execute_chatgpt_assets.py check   --plan plan.json --node <id> --brief <brief.json>
python scripts/execute_chatgpt_assets.py run     --plan plan.json --node <id> --brief <brief.json> --submit [--tabs N] [--reset-journal]
python scripts/execute_chatgpt_assets.py status  --plan plan.json --node <id> --brief <brief.json>
python scripts/execute_chatgpt_assets.py confirm --plan plan.json --node <id> --brief <brief.json> --area <name> --file <file> [--file <file>] [--user-sent]
```

- Every command checks the plan digest and the node's route and handoff, then the pinned files against the plan, never
  against the status file. A changed `SKILL.md`, `open_chats.py` or `pro_model.py` of chatgpt-asset-chats is
  `IMAGE_WEB_SKILL_CHANGED` (exit 3, `detail` names the file), a script that resolves outside the skill folder is
  `IMAGE_WEB_LAUNCHER_OUTSIDE_SKILL`. No command runs skill code in the runner's process: the runner reads the brief
  with the launcher's rules (a test holds the two equal) and the journal itself. A `<brief stem>-images` that is a link
  or junction is `IMAGE_WEB_IMAGES_REDIRECTED`. The trust root is the plan, which the planner made from the installed
  skill's hashes; forging one needs write access to Simon's files, the same assumption as the D-121 executor.
- `check` validates the brief with the same rules as the launcher's `read_brief` and prints the area count, the
  pending count and the tabs to open (at most five).
- `run` needs a fresh ready plan. It creates the journal `<brief>.chats.json` before any tab opens, writes
  `<brief>.vibe.json` with the run's area set (`dispatch`: run, node, plan digest and each area's prompt digest; within
  a run the set only grows; confirmations carry over only for the same run, node and plan), and starts the launcher
  in a separate interpreter (`-B -E -P -c`) that loads the pinned helper and launcher from bytes it hashes itself.
  The launcher gets `--require-journal` and opens nothing if the journal is gone. `launched` is reported only after
  the process exists; a spawn error is exit 4. The command returns when Simon closes the browser, so start it in the
  background. From the sixth area on, each tab opens only after Simon closes one. When an earlier run exists and the
  journal is gone, every `run` is refused, drafts included (`IMAGE_WEB_JOURNAL_MISSING`): check the open chats, then
  rerun with `--reset-journal`, which recreates an empty journal, drops the stored confirmations (they belonged to
  the old chats) and records `journal_reset_at`. The launcher reads the journal once at start and again after it
  holds the browser profile, so work another launcher sent meanwhile is not sent again.
- `run` and `confirm` hold `<brief>.vibe.lock` while they read and write the status file (a held lock is
  `IMAGE_WEB_STATUS_LOCKED` and names the file), and every state file is replaced through an exclusively created
  temporary file.
- `status` merges the journal with `<brief>.vibe.json` and refuses a status file of another run, node or plan
  (`IMAGE_WEB_NOT_STARTED`). Each area is `not_opened`, `draft_open`, `waiting_review` (sent), `uncertain_check_chat`
  (the click may not have reached ChatGPT; check that chat before anything is resent) or `final`. An area is final only
  when its confirmation names this run, this node and the prompt digest the journal recorded for its chat, the brief
  still has that prompt, and every confirmed file keeps its size and SHA-256. The node is `complete` only when every
  area of the run's set is final, one removed from the brief included (`AREA_REMOVED_FROM_BRIEF`; to drop an area,
  plan a new run), otherwise `waiting_user` (or `not_started`).
- `confirm` runs only after Simon says the area is approved and downloaded. The area must have been sent
  (`--user-sent` for a draft Simon sent from the tab), and every file must be a non-empty regular file inside
  `<brief stem>-images/`. Name, SHA-256 and size are recorded atomically with the run, node and prompt digest.

Report open tabs and sent samples as waiting for Simon's review, never as done. When GPT-6 Pro cannot be confirmed or
the image tool is disabled, the launcher stops that area and says why: report it and ask Simon. It checks GPT-6 Pro
again right before each click, then waits for ChatGPT to take the message (a new user turn or an emptied composer).
Without that evidence, or with a usage-limit notice, the area stays `check-chat-before-retry` and no further tab is
opened or sent: report it, never resend. Codex `image_gen` runs only on a new request that names it.

The skill's card (`skills-src/chatgpt-asset-chats/vibe.json`) makes it the `IMAGE_GENERATION` skill hint. The web
lane reads it once through its binding; a Codex or host image node drops the hint and never reads it.

## Codex image lane (D-121)

Hub D-121 (Simon, 2026-10-24: "이미지 생성은 codex 그냥 시켜. 막지마."); since D-149 only a request that
names Codex image generation takes this lane. Such an
`IMAGE_GENERATION` node runs on Codex's built-in `image_gen` through
`codex exec`. The lane uses the same D-74 included-usage gate as other Codex
work and needs no provider hard cap or idempotent lookup.

- **Observation.** `runtime_collect.py --surface codex` adds one
  `runtime.image_tools` entry, `id=codex:image_gen`, `transport=codex-image`,
  `tool_ref=image_gen`, when the app-server read shows a ChatGPT login with a
  verified account and a `codex` usage bucket. Its quota is the highest
  `codex` window; when any `codex` window is unmeasured (reset not yet
  observed, or no number), usage is `null` and the lane is refused. The
  billing object carries the reached-limit
  flags (top level and per bucket); credit balances are information only.
- **Planner gate** (`assess_codex_image_tool`): `surface=codex`,
  `tool_ref=image_gen`, available with evidence, fresh billing with
  `mode=subscription`, `verified=true`, `auth_method=chatgpt`, an account and
  `api_fallback_disabled=true`, no reached rate limit or spend control
  (`IMAGE_USAGE_LIMIT_REACHED`), and fresh account-bound `codex-image` usage
  under 85 percent. When several image tools pass, the least-used one wins.
- **Handoff.** `{"kind": "codex-image", "tool_ref": "image_gen",
  "runner": "scripts/execute_codex_image.py", "one_send": true}`. The route has
  `model=null`; the runner drives the call with `gpt-6.3-astra` at `xhigh` (D-101, D-142).
- **Runner.** `python scripts/execute_codex_image.py --prompt-file <brief>
  --out <absolute .png> [--transparent]` refuses an existing output or receipt
  path and a brief with a secret pattern before anything is sent, then reads
  the account and usage again (app-server, no model turn). It runs one
  `codex exec --json --ignore-user-config --ignore-rules --skip-git-repo-check --sandbox
  workspace-write` in a fresh temporary folder with the API-key-free child
  environment, inside a job object. The PNG comes from the completed
  `image_gen.generation` item (older builds: `image_generation_call` or
  `image_generation_end`) in the new session rollout; the `savedPath` the tool
  reports is not used. Extra images are saved as `<name>-2.png` and so on.
  `<name>.receipt.json` records the thread, rollout, usage before the send,
  token use and each image's SHA-256.
- **Outcomes.** Exit 0 written; 2 bad arguments; 3 refused by the gate or by
  Codex's own usage-limit message; 4 failed or unknown. Nothing is resent
  automatically. When the send is cut off (timeout, output limit), the receipt
  keeps the thread ID and rollout Codex had already reported, and any image the
  rollout already holds is saved (`status=succeeded` with the warning
  `CODEX_DRIVER_INTERRUPTED_AFTER_IMAGE`); otherwise read the receipt before
  trying again. A refusal never falls back to an
  API wrapper or another vendor's paid image API.

Measured 2026-10-24 (codex-cli 0.163.0, `image_generation` stable and on): one
flat illustration took 25 seconds and moved the weekly `codex` usage from 41 to
42 percent. D-121's reversal condition is about 3 points or more per image,
or a credit deduction while included usage remains.

## Gemini subscription brief runner (D-131)

Read-only coding/design opinions and Korean drafts use a single `agy --print` in plan mode and a private
temporary directory. The host supplies a nonconfidential brief, including any source excerpts needed.
Use `KOREAN_PROSE` for notices and short copy. Neon medium drafts first and Carbon medium second (D-150); D-143 had
Neon xhigh alone (D-133 had made Carbon medium the alternative when Antigravity removed Argon on 2026-11-30).
A reviewer from another vendor checks names, numbers, dates and logical consistency. The earlier
D-126 blind comparison favored Argon 2:1. It did not compare Neon. In the D-133 run Neon medium, Carbon medium
and Argon high all kept 13 of 13 brief facts in the same notice task.

For analysis of supplied text, `agy-brief` competes in the task ranking. The lanes in `agy_lanes.ADVISORY_MODELS`
follow the ranked Gemini rows exactly (D-150): Neon high assists planning, reasoning, design, complex code, fixes and
review; Neon medium drafts `WRITING`; Helium medium (Hydrogen until D-153) handles simple code, cleanup, first reviews and bulk work; and
Carbon high contributes a reasoning-heavy second opinion, planning and final review (Argon high until D-133). Carbon is about twice as slow as Neon, so use it only for those roles.
Only read-only, supported task types without skill/software dependencies qualify. A selected handoff contains
the runner, model, task type and expected profile. Pass those fields unchanged:

```text
python -B scripts/execute_agy_prose.py --model MODEL --task-type TYPE --expected-profile PROFILE --brief-file BRIEF --out ABSOLUTE_NEW_FILE --not-confidential
```

The collector reads the exact names from `agy models` and the quota from `agy usage --json` (zero turns, zero tokens, D-152).
A lane counts only the windows of the quota group that lists its model; a disabled bucket counts for nothing.
It checks applicable model and shared subscription windows before each send. Missing, stale, unknown or
85%-used windows block the call. There is one attempt per handoff. A provider error after sending is recorded
without retry. The requested model/effort and usage receipt do not attest provider-internal model identity.
The print limit is 1800 s for every advice lane in `agy_lanes.ADVISORY_MODELS` (D-140 set it for Carbon high: a
29 KB review brief took 612 s of agy time and 45,847 thinking tokens, so every 20-32 KB final review timed out at
600 s; D-150 keeps all advice lanes on it) and 600 s for the prose-only Carbon medium lane and any other slug. The process limit is the
`--print-timeout` in the argv plus 60 s, and the receipt records `print_timeout_s`.

## Conditional host image adapter (D-32)

The planner accepts `runtime.image_tools` only from the trusted *current host*.
Each observed tool needs a unique `id`, `surface=codex|claude`,
`transport=host-image`, exact `tool_ref`, `host_ref`, `interaction_ref`, fresh
`observed_at`, availability and evidence. `runtime.host_ref` and
`runtime.interaction_ref` must match. The tool must expose
`adapter_contract=image-host-atomic-subscription-v1`, `idempotent_request=true`
and `lookup_by_request=true`. Its billing object must prove `mode=subscription`,
the exact account, `image_included=true`, API fallback disabled, and a
**provider-enforced** hard cap of USD 0 for the image request; the atomic image
adapter passes that cap to the host, so it stays a contract field. Extra-usage
and purchased-credit fallback values are information only (D-74). The billing proof itself needs a fresh `observed_at` and evidence;
route expiry uses the oldest tool, billing or quota observation. A fresh
nonexhausted image quota bucket must carry evidence and the same account,
surface and `host-image` transport as the billing/tool observation.
Generic login, local boolean assertions, auto-top-up OFF, a dated quota snapshot
or a text-model capability are not that provider proof. The host must review the
actual tool contract and provide its own trusted observation; worker prose may
not populate this snapshot. No currently exposed Codex/Claude image tool on this
PC meets the atomic cap/lookup contract, so plans use the Codex image lane
(D-121) instead.

`execute_image.py` is an **in-process integration point, not a usable CLI or
provider implementation**. A reviewed host injects methods to reobserve the
same account/tool/interaction, atomically generate with `subscription_only=true`
and `provider_hard_cap_usd=0`, and look up a stable request ID without resend.
The host must ensure the provider enforces these flags in the same generation
operation. The adapter registers no account and changes no payment setting.
After a shared-Store registration, it checks the plan and host, commits one
claim, rechecks the host, then sends once. `reconcile()` looks up the original
request without requiring remaining generation quota or a fresh generation plan;
it still requires the exact host/tool/account identity and never resends. For
an already terminal request, a fresh lookup must match the stored request,
handle, state and result digest; the immutable Store proof is returned without
writing a newer observation. A rejected successful image remains rejected on
reentry while its original success receipt is checked; rejection never triggers
a resend or rewrites the proof. A changed account/cap after claim or ambiguous
send leaves the original
intent/reservation unresolved; never mint a replacement ID to try again.
Returned image bytes and task acceptance are checked separately; an output
digest is not verification.
Actual extra charge remains null and the Store does not settle or verify it.
Claude-to-Codex handoff needs a fresh recipient-host plan and evidence; the
Claude host's image proof cannot be inherited by a Codex recipient.

OpenAI currently documents that Codex image generation uses included limits
but may draw from purchased credits after exhaustion, while an API-key route
uses API pricing. Neither `image_gen__imagegen`'s present tool contract nor
an automatic-reload-OFF setting supplies the required per-request hard cap or
idempotent lookup. Do **not** wrap or call that tool through this adapter.
D-121 runs Codex image generation through the Codex image lane instead, whose
85 percent ceiling stops before included usage runs out. Sources:
https://learn.chatgpt.com/docs/image-generation ;
https://learn.chatgpt.com/docs/pricing ;
https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans .
