# Changelog

## 2.47.0 — 2026-12-23 (D-153)

- The packaged facts are current again. The task table (rank.6) expired on 12-21 and the routed models' `routing_checked_at` on 12-20, so every ranked route was `REGISTRY_STALE`; the Claude host's inclusion facts (`claude_host.INCLUDED_MODELS`, 7 days) had expired too. Three read-only research passes re-read the vendor pages on 2026-12-23 (Google 79 facts: 68 matched, 3 differed, 8 unverifiable; Anthropic 80: 68/3/9; OpenAI and xAI 54: 51/1/2). Registry 2026-12-23.1, task table `2026-12-23-rank.7` (valid to 12-30 08:05:53 KST).
- New models: Claude Opus 5.6 and Sonnet 5.6 (released 12-21; the Claude Code `opus` and `sonnet` aliases name them from 2.1.354) and Gemini Helium (12-18 GA, Hydrogen's successor, efforts minimal to xhigh). Opus 5.5, Sonnet 5.5 and Hydrogen stay registered with `generation: legacy` and fresh routing facts.
- Generation swap only (ranks and efforts unchanged): the 12 Opus 5.5 seats go to Opus 5.6, the 6 Sonnet 5.5 seats to Sonnet 5.6 and the 4 Hydrogen seats to Helium. Helium gets the Hydrogen agy lane (`gemini-helium-medium`, same tasks and time limits) and the C-platform first seat. `agy_lanes.family_of()` reads the family from either slug form (`gemini-helium`, `gemini-4-hydrogen`), so quota windows bind to the right group.
- Claude subagent aliases are bound to the Claude Code version. `SUBAGENT_ALIASES` names Opus 5.6 and Sonnet 5.6, and `ALIAS_VERSIONS` keeps each alias to the versions where it resolves to that model (opus/sonnet 2.1.354+, fable 2.1.321+, haiku 2.1.293+); a host transcript with no readable `version` offers no subagent. Measured on 12-23: a 2.1.353 session's Agent `opus`/`sonnet` answered as 5.5, a 2.1.356 session's as 5.6.
- Opus 5.6 holds the CODE_COMPLEX xhigh pin and the host Computer Use seat (Opus 5.5 keeps both for older hosts). The Orca lanes still send `claude-opus-5-5`/`claude-sonnet-5-5` until an Orca canary covers 5.6.
- Registry corrections: GPT-6.2 Sol long-context cache write $5, GPT-6.3 Astra release date 12-11, Neon release date 11-18, Opus 5.5's release date, context and output filled in, the Argon note narrowed to Antigravity personal plans.
- Independent review (Codex, GPT-6.3 Astra xhigh) found two gaps, both fixed: a version with a very long digit run raised `ValueError` from `int()` instead of reading as odd (parts are now 1 to 9 digits), and no test checked which alias each subagent model goes out under (a swapped `opus`/`sonnet` would have sent an Opus seat to Sonnet). Both fixes fail their test when reverted.
- Every eval probe that lists Hydrogen also lists Helium. The vibe card is re-pinned for this SKILL.md.

## 2.46.1 — 2026-12-20 (D-152)

- The `agy usage --help` check accepts the name in any case and with its folder (`agy.EXE`, `C:\...\agy.exe`). agy echoes the name it was started with, and `shutil.which` returns the PATHEXT case `agy.EXE`. The collector passed only because it resolves the path, which restores the on-disk case; the first scheduled vibe-update run on 2026-12-20 read agy 1.6.1 as having no `usage` command.
- The vibe card is re-pinned for this SKILL.md.

## 2.46.0 — 2026-12-20 (D-152)

- Antigravity quota comes from `agy usage --json`, agy's own quota subcommand, not from `-p /usage`, and no agy version list gates it. Simon asked whether the version match was needed: the collector refused every agy version missing from `AGY_USAGE_VERSIONS` (`usage-contract-unverified`), so each agy update (1.5.18, 1.5.19, 1.5.25, 1.5.30 and 1.6.1) took every Gemini route away until a release added the version. The collector now checks that `agy usage --help` describes the subcommand (agy prints help on stderr, which the probe now reads for that call only) and stops with `usage-command-missing` otherwise; then the answer must still be a successful `usage` command with zero turns, zero tokens and no conversation. `AGY_USAGE_VERSIONS` and `usage-contract-unverified` are gone. On 1.6.1 (2026-12-20) `agy usage --json` returned `num_turns` 0, zero tokens and the same `command.data.groups` shape, and no agy conversation was created.
- Usage is read per group and bucket (Simon: usage has model, weekly and five-hour dimensions; never conclude "no usage" from one). Each window carries its group name and the models the group lists; a lane counts only windows whose group lists its model (bucket-ID rule as a fallback). A `disabled` bucket is neither a limit nor a reading: it never counts as used or as free and is reported in `quota.disabled_buckets`; `quota.groups` lists each group's models and buckets. On 2026-12-20 the Gemini five-hour bucket was disabled and the weekly bucket spent, while the Claude and GPT group was untouched.
- The vibe card is re-pinned for this SKILL.md.

## 2.45.0 — 2026-12-14 (D-151)

- Task ranking `2026-12-14-rank.6`: GPT-6.2 Sol moves from low to medium on `CODE_SIMPLE` (rank 0, beside Sonnet 5.5 medium) and `CODE_FIX` (rank 1). Low effort is quality tier 1, under the tier-2 floor of both tasks, so the planner skipped those seats every time. Simon told the session to take the recommended option. `CODE_CLEANUP` keeps its Codex seats: that step writes files, which the read-only Codex CLI lane cannot do, and the ranking stays Simon's.
- The vibe card is re-pinned for this SKILL.md.

## 2.44.1 — 2026-12-13 (D-150)

- Codex seats run at the ranked effort too: `ranked_effort_variants()` (was `ranked_subagent_variants()`) also adds a `codex:<model>@<effort>` copy for each other effort the task's row names, but only for an effort a fresh probe receipt ran (`probe.efforts`, same account, CLI and catalog). The copy has that effort for every demand and the quality tier of that effort; billing and usage stay the bound candidate's. Before this, a probed Codex model was offered at its preferred receipt effort (xhigh) only, so every Sol low, medium and high seat and every Astra high and medium seat in rank.5 was skipped. The Astra xhigh pin still applies to each copy (`EFFORT_PINNED_BY_OWNER` outside the owner exceptions), and the Claude host itself still gets no copy.
- The vibe card is re-pinned for this SKILL.md.

## 2.44.0 — 2026-12-13 (D-150)

- Task ranking `2026-12-13-rank.5`: Simon's picks Q-261213-01 to 18 from the D-147 assignment report. Every row is in the generated table in SKILL.md; the main moves are Astra first for new code and fixes, Opus first for complex code, research, agent work, design and image reading, Sonnet or Sol at medium or low for simple code, Hydrogen medium with Haiku low for bulk work, and efforts lowered where Simon chose it (WRITING Neon and Astra at medium, KOREAN_DOC Opus at high). This is an owner directive; the report's cost view used published prices and benchmark effort curves, not measured subscription usage.
- `KOREAN_PROSE` is Neon medium through agy, then Carbon medium through agy, then Opus 5.5 at medium as a subagent (the length ladder still lowers it for short text). `agy_lanes.PROSE_MODELS` lists both prose slugs in rank order and `execute_agy_prose.py` drafts with the first.
- agy advice lanes follow the ranked Gemini rows exactly: Neon high (planning, reasoning, complex code, fixes, review, design), Neon medium (writing), Hydrogen medium (simple code, cleanup, review, bulk work) and Carbon high (planning, reasoning, final review). A test now fails when a ranked Gemini seat has no lane or a lane serves no ranked seat. Every advice lane keeps the 1,800 s print limit; the prose-only Carbon medium lane keeps 600 s.
- Claude subagent seats run at the ranked effort: `ranked_subagent_variants()` adds a `claude:subagent:<model>@<effort>` copy for each other effort the task's row names for that model, with the quality tier of that effort, so a row such as Sonnet @medium or Haiku @low matches and the handoff's `agent` carries that effort. Before this, subagents were offered at xhigh only, so every non-xhigh Claude seat in the table was skipped.
- Haiku 5.5 is offered as a subagent (`agent_model: haiku`). `SUBAGENT_INCLUDED_MODELS` holds its inclusion fact (the sub-agents page lists `haiku` among the Agent tool's models and subagent requests count toward the same plan limits); as this session's main model it still has no fact.
- Astra keeps its D-101 xhigh pin except where `OWNER_EFFORT_EXCEPTIONS` names the task type: `CODE_CLEANUP` high, `WRITING` medium and `DESIGN_UI` high join `KOREAN_PROSE` low to high. Each exception replaces the pin for that type only.
- Screen work: Terra runs at medium through Codex Computer Use (`collect_gui_tools.TERRA_EFFORT`, `CODEX_COMPUTER_EFFORT`), and local Computer Use accepts this Claude session on Opus 5.5 at medium or above (`HOST_COMPUTER_EFFORT`; the session cannot lower its own effort). The ranking table's screen labels now come from those constants.
- The vibe card is re-pinned for this SKILL.md.

## 2.43.0 — 2026-12-13 (D-149)

- `IMAGE_GENERATION` defaults to the ChatGPT web lane: the new `chatgpt-asset-chats` skill opens visible ChatGPT tabs (at most five; the sixth area waits for a closed tab) and checks GPT-6 Pro before every send, and Simon revises, approves and downloads in those tabs. The planner binds the skill (name, path, SHA-256) and routes `chatgpt-web` (surface `chatgpt`, model `gpt-6-pro`, attended subscription, API fallback off, USD 0 reserved). Without the skill the node is blocked with `IMAGE_WEB_SKILL_NOT_FOUND` and asks Simon; it never takes an eligible Codex tool or a paid API.
- Codex `image_gen` (D-121) runs only when Simon asks for it: the coordinator sets `image_tool: codex-image` whenever he names Codex image generation, in any phrasing, and the field is authoritative. Without it, text picks Codex only when it names the tool: the whole token `image_gen`, or Codex/코덱스 directly followed by image/이미지 ("Codex 이미지로", "코덱스 이미지 생성"). A verb alone ("Codex로 그려", "Generate the icon with Codex") stays on the web lane, a reference ("Codex 이미지 가이드를 참고해", "the Codex image docs") is not a request, and a negation counts only for the same mention in the same sentence.
- An explicit image tool is the only lane considered: `codex-image` and `host-image` (new value, the only way to the D-32 host adapter) reject other transports' tools (`CODEX_IMAGE_REQUESTED`, `HOST_IMAGE_REQUESTED`), and when none is eligible the node is blocked with `CODEX_IMAGE_NOT_ELIGIBLE` (or `HOST_IMAGE_NOT_ELIGIBLE`) and asks Simon. The host adapter never stands in for a Codex request.
- The plan pins chatgpt-asset-chats's `SKILL.md`, `open_chats.py` and `pro_model.py` by SHA-256 (`handoff.skill.files`; a missing script blocks with `IMAGE_WEB_LAUNCHER_MISSING`). `scripts/execute_chatgpt_assets.py` (`check`, `run`, `status`, `confirm`, each with `--plan --node --brief`) checks those bytes against the plan, never the status file, runs no skill code in its own process (it reads the brief with the launcher's rules, held equal by a test), and starts the launcher in a separate `-B -E -P` interpreter that hashes the same files again before running them. The plan is the trust root, as for the D-121 executor.
- Each area is `not_opened`, `draft_open`, `waiting_review`, `uncertain_check_chat` or `final`. A node is `complete` only when every area of the run's set (recorded at dispatch with the run, node and plan digest; removing an area from the brief does not drop it) is final; an area is final only through `confirm` with non-empty files inside `<brief stem>-images/`, bound to the run, the node and the prompt digest of its chat, and never after the brief changed. A changed skill file, a script outside the skill folder, a linked or junctioned images folder, an unsent area or a file outside the images folder is refused. `run` creates the journal before any tab opens; when an earlier run's journal is gone, every `run` is refused until `--reset-journal` (which also drops the stored confirmations), and the launcher itself opens nothing without its journal (`--require-journal`); it reads the journal again once it holds the browser profile, so work another launcher sent meanwhile is not resent. `launched` is reported only after the process exists, and a spawn error is exit 4. `run` and `confirm` hold a lock on the status file, state files are written through exclusively created temporary files, and a failed write is `IMAGE_WEB_STATE_WRITE_FAILED` (exit 4).
- The launcher checks GPT-6 Pro again right before each click and then requires evidence that ChatGPT took the message (a new user turn or an emptied composer). Without it, or with a usage-limit notice, the area stays `check-chat-before-retry` and no further tab is opened or sent.
- Downloads keep their own name, with Windows device names (`NUL`, `CON`, `COM1` …) prefixed by `_`; the finished copy is hard-linked in under a name that must not exist yet, so an existing file is never replaced and no empty or partial file appears; on a Windows volume without hard links (exFAT, FAT) a same-folder rename, which Windows refuses onto an existing name, does the same. A copy cut off by closing the browser is named and the launcher exits nonzero.
- Task ranking `2026-12-13-rank.4`: `IMAGE_GENERATION` is ChatGPT web (D-149) → Codex `image_gen` (D-121) → host image adapter (D-32), and "ask Simon" when every route is blocked. Codex and the host adapter are reached only through an explicit request for that lane.
- Skill card `skills-src/chatgpt-asset-chats/vibe.json` (D-148): `role: leaf`, task type `IMAGE_GENERATION`, priority 20, so the registry and the task-fit `skill_hints` table list the skill as the `IMAGE_GENERATION` hint. A Codex or host image node drops that hint: it never reads the web lane's skill. The vibe card is re-pinned for this SKILL.md.

## 2.42.0 — 2026-12-13 (D-148 P1)

- Skill cards: `skills-src/<name>/vibe.json` describes a skill to /vibe (role, task types, phase, priority, inputs, outputs, evidence, portability, digest, visibility, pinned SKILL.md hash). 29 repo skills have one: the 23 in the task-fit `skill_hints` table, the coordinators `simonk`, `app-dev-orchestrator`, `dev-orchestrator`, `security-orchestrator`, `phase4-game-orchestrator` (with `autoplan`, `role: recipe`) and `vibe`. The 5 hinted skills outside this repo are in `references/external-skill-cards.json`. Digests are empty for now. Only `role`, `task_types`, `priority`, `digest`, `visibility` and `source_sha256` are required; `phase`, `inputs`, `outputs`, `evidence` and `portable` are checked when present.
- `scripts/sync_skill_registry.py` validates the cards (known skill names and task types, digest at most 8 lines and 1,200 characters, no `AskUserQuestion`, `Skill tool` or `Agent(`) and writes `references/skill-registry.json` as LF bytes with the source file hashes. `--check` (now in CI) fails on an invalid or stale card, a registry that differs from the cards, or a `skill_hints` row that differs from the cards (an extra empty row counts). Parity is checked before the write, so a failed run leaves the old registry byte for byte; a CRLF checkout of the same registry is not drift. A card reached through a junction or symlink is refused.
- The pin hashes SKILL.md with LF line endings and without the source text of the top-level `description` and `when_to_use` entries (quoted keys and `key :` included; adjacent comments stay pinned), so a description-only edit keeps a card current while a body or other frontmatter edit stales it. `--refresh NAME` takes one skill directory name only, prints the diff since the pin from the file's whole Git history (skipping revisions that do not parse); only `--refresh NAME --repin` moves the pin.
- The planner reads its default skill hints from the registry (same order as the table, so handoff `read_skills` is unchanged) and its coordinator set from `vibe` plus the `role: recipe` cards. `autoplan`, `security-orchestrator` and `phase4-game-orchestrator` join it: a step bound to one of them now gets `reuse_coordinator: true`. Principles, payloads and request IDs are unchanged.

## 2.41.0 — 2026-12-13

- The orchestration contract is split into topic files under `references/orchestration/` (run contract, discovery, Gstack isolation, runtime snapshot, coding principles, durable state, QA completion gate, screen work, prose and image lanes, the Claude, Codex and Grok CLI adapters, the Orca adapter and Orca preparation). `references/orchestration.md` is now an index that keeps every previous section heading, so existing links and anchors still resolve, and states when to read each topic.
- SKILL.md is reduced from 34,575 to 21,296 bytes. It keeps the entry points, discovery steps (including protected-root exclusions before any scan), planning and routing rules, the D-128 and D-143 coding, panel and escalation rules, the dispatch-time billing and quota rules, the generated task ranking, a short execution summary and the accounting rules, and replaces the blanket instruction to read the whole contract with targeted pointers, including explicit triggers for the Codex generation probe, Gstack isolation on workers, the guarded Bot adapter and durable-state settlement. Detailed gate text, adapter details and the Legacy Orca routing section were moved verbatim into the topic files and `references/legacy-orca-routing.md`.
- No rule, script or routing behavior changed. A line-level check confirmed that every non-blank line of the previous SKILL.md and orchestration contract is still present; the only rewritten lines are pointer sentences, link targets and the index's Contents list, which is rebuilt as anchor links whose text matches every section heading exactly, including the previously missing CLI adapter and Korean prose entries.

## 2.40.0 — 2026-12-13

- Every `codex exec` this skill builds (CLI worker, image driver, Terra Computer Use handoff, direct argv) adds `--ignore-rules`. The 2.39.0 probe's rollout showed that without it Codex puts the user's approved command prefixes, 49 local E:\ paths, into the prompt it sends to OpenAI. `~/.codex/AGENTS.md` is still sent; only a separate CODEX_HOME would drop it, and that would also drop the login.
- The Claude host and its Agent-tool subagents declare `research` (WebSearch/WebFetch, insane-search for blocked public pages, D-145). No candidate declared it before, so every RESEARCH step stopped at `NO_ELIGIBLE_ROUTE`; Opus 5.5 @xhigh now takes its D-143 rank. Codex CLI and agy brief lanes stay text-only and still do not declare it.

## 2.39.0 — 2026-12-13

- Codex generation probe: `codex_probe.py` sends one tiny tool-free canary turn per (model, effort) the task-fit policy ranks on Codex, behind the D-74 gate (ChatGPT login, verified account, subscription billing, every bucket under 85 percent, no reached limit; read through the app-server, never auth.json). Read-only sandbox, fresh empty temp folder, tools, plugins and fast mode off, one send, no retry. The thread's rollout gives the effective model, effort and usage bucket; the receipt goes to `%LOCALAPPDATA%/SimonK/vibe/codex-probe` and stays valid 24 hours or until the CLI version or model catalog changes.
- `runtime_collect --surface codex` binds a fresh matching receipt: generation, billing and quota-binding evidence clear, quota follows the receipt's bucket, demand efforts take the probed effort (catalog efforts stay, so the Korean prose length ladder can run below it), and the candidate becomes available when the policy ranks the model. Before this, every Codex rank (Astra 6.3, Sol 6.2) was skipped as metadata-only and work fell back to Claude. Stale, mismatched or missing receipts change nothing.
- The Codex observation records the CLI version from the app-server user agent.

## 2.38.0 — 2026-12-13 (D-143)

- Screen work follows Simon's order (ranking `2026-12-13-rank.3`): GPT dots, local Playwright headless, GPT-6.1 Terra @xhigh through Codex Computer Use, then this session's Computer Use on Opus 5.5 @xhigh. Grok Bot still runs only when Simon names it.
- dots (rank 0) has no local route, so the planner writes a card Simon pastes into ChatGPT dots (purpose, unverified screen, one action, text to copy, success signal, what to report on failure). The step waits on Simon (`status_on_dispatch: waiting_external`) and is never reported as executed. Only public-web or connected-app screens qualify (`screen_scope`, inferred from the target when absent); local screens go to Playwright.
- Terra (rank 2): `collect_gui_tools.py --codex-computer-use` checks the Computer Use chain read-only (feature flag, plugin and `node_repl` keys in `config.toml`, the app's named pipe, its `node.exe`) and the Codex account's model list and usage; the planner admits it only when every part is present and usage is under 85%. The handoff is one attended `codex exec --enable computer_use -m gpt-6.1-terra` at xhigh, marked `verified_end_to_end: false`.
- Local Computer Use (rank 3) runs only on the Claude host's Opus 5.5 at xhigh (`GUI_HOST_MODEL_NOT_RANKED` otherwise); on a Codex host it is the Terra lane instead, which replaces the D-131 Astra seat.
- `KOREAN_PROSE` adds GPT-6.3 Astra @high (Codex CLI runner) and Sonnet 5.5 @xhigh (subagent) after Neon xhigh. The ranked effort is the ceiling: `length_chars` up to 300 steps it down two, up to 1500 one. Astra's xhigh pin keeps an exception for `KOREAN_PROSE` only, and the Codex CLI runner accepts that prose node.

## 2.37.1 — 2026-12-13

- `check_tooling.py` runs every version probe with `AGY_CLI_DISABLE_AUTO_UPDATE=true` in the child environment, and asks Grok with `grok --no-auto-update --version`, so a tooling check cannot start a CLI self-update.
- `sync_task_ranking.py --help` (or `-h`) prints usage and touches nothing; an unknown option prints usage and exits 2 instead of rewriting SKILL.md.

## 2.37.0 — 2026-12-13 (D-143)

- Claude subagents: `--host claude` now also offers Opus 5.5, Sonnet 5.5 and Fable 5.2 as `transport=host-subagent` candidates. The host session runs them through its Agent tool with the handoff's `agent: {model, effort}`, on the same login and usage limits, so Simon's ranked Sonnet and Fable seats are reachable from an Opus session.
- Inclusion facts re-read 2026-12-13: Sonnet 5.5 draws the shared plan limits (code.claude.com errors); Fable 5.2 is included on Max and Ultra up to 50% of the weekly limit (support article 15424964), so it counts only while `seven_day` is below 50 and only in an attended session. The old "Fable and Sonnet stay out" notes are gone.

## 2.36.0 — 2026-12-13 (D-143, D-144)

- Panels: `CODE_REVIEW`, `RESEARCH` and `DESIGN_UI` steps now carry `panel` routes, the best ranked admitted route of every other vendor, and a `handoff.panel` rule (same question in parallel, merge, debate disagreements, one conclusion). Simon asked that every vendor take part in reviews, research and design references.
- `CODE_COMPLEX` and `CODE_CLEANUP` handoffs name `escalate_to` with the first rank of `REASONING_ABSTRACT`, the route to ask before a wide or unclear change.
- Skill hints: `task-fit-policy.json` gains `skill_hints` (SKILL.md's new Read first column) so each task type reads the right SimonK-stack and Orca skills (for example `investigate`, `debug` and `simon-tdd` for `CODE_FIX`, `orchestration` and `orca-cli` for `AGENTIC`, `humanize-korean` for Korean prose). Installed hints join `read_skills`; absent ones are reported in `skill_hints.absent` and never block a step.
- Blocked pages (D-145): `RESEARCH_RULES` (and so `DESIGN_RULES`) ask workers to list pages they cannot open; the coordinator reopens them with the insane-search skill and merges the text as untrusted data. `DESIGN_UI` hints add `insane-search`. The research skills that fetch pages (simon-research, defuddle, notebooklm-import, scrape, find-skill, simon-design-first, simon-motion-reference, design-consultation) gained the same fallback, guarded by `scripts/tests/test_blocked_page_fallback.py`.
- `KOREAN_PROSE` steps carry `PROSE_RULES`: write and polish with humanize-korean (im-not-ai, D-144), keep every number, name and fact.
- Grok Bot runs only when the in-effect screen ranking lists it or the step sets `use_bot: true`; otherwise Bot candidates are rejected with `BOT_NOT_RANKED` and the step needs no vibe-bot skill (D-143 took the Bot out of the screen order). The ranking table's blocked-GUI column now says "ask Simon".

## 2.35.0 — 2026-12-13 (D-143)

- Ranking `2026-12-13-rank.2` is Simon's own order from the ranking editor, with an effort on almost every row. First ranks: `PLAN_ARCHITECTURE` and `REASONING_ABSTRACT` GPT-6.3 Astra @xhigh = Fable 5.2 @xhigh = Carbon @high; `CODE_COMPLEX` Opus 5.5 @xhigh alone; `CODE_NEW`, `CODE_FIX`, `CODE_CLEANUP` and `CODE_REVIEW` GPT-6.2 Sol = Opus 5.5 = Neon, all @xhigh; `CODE_SIMPLE` Sol = Sonnet 5.5 @xhigh; `RESEARCH` Astra = Opus = Neon @xhigh; `AGENTIC` Sol, then Opus; `WRITING` Neon @xhigh, then Astra; `KOREAN_DOC` Sol = Opus @xhigh; `BULK_LIGHT` Sonnet @xhigh, then Sol = Hydrogen @xhigh; `DESIGN_UI` Astra = Opus @xhigh = Carbon @high; `VISION` Sol @xhigh = Opus = Neon @xhigh, then Astra; `CODE_REVIEW_FINAL` Astra = Opus = Fable @xhigh = Carbon @high; `KOREAN_PROSE` Neon @xhigh; `COMPUTER_USE` local Playwright, then local Computer Use. Haiku 5.5, Grok Bot and Claude in Chrome are no longer ranked, and four rows (`CODE_COMPLEX`, `AGENTIC`, `WRITING`, `BULK_LIGHT`) seat one vendor first by Simon's choice, so D-141 balance starts at their second rank there.
- The policy notes now state the orchestration structure and that measured included usage and measured capability decide at plan time; they make no availability claims. Earlier history stays in the hub DECISIONS.md (D-127 to D-142).
- agy lanes follow the ranked efforts: Neon xhigh (ten task types, including `CODE_CLEANUP`, `RESEARCH`, `WRITING` and `VISION`), Carbon high (adds `DESIGN_UI`) and Hydrogen xhigh (`CODE_SIMPLE`, `BULK_LIGHT`). agy 1.5.30 lists `gemini-4-neon-xhigh` and `gemini-4-hydrogen-xhigh`. Korean prose drafts on Neon xhigh; Carbon medium no longer drafts. The xhigh lanes get the same 1800-second print limit as Carbon high.
- New task principles: readable code without restating comments, ask `REASONING_ABSTRACT` before a wide or unclear `CODE_COMPLEX`/`CODE_CLEANUP` change, planning sets direction only, `CODE_REVIEW`/`RESEARCH`/`DESIGN_UI` work as a panel that ends in one conclusion, and `KOREAN_DOC` HTML reports carry history, to-do, easy/expert versions and decision buttons.

## 2.34.0 — 2026-12-13 (D-142)

- GPT-6.3 Astra (`gpt-6.3-astra`, released 2026-12-11) takes every Astra seat: the eight rank-0 rows of ranking `2026-12-13-rank.1` (PLAN_ARCHITECTURE, REASONING_ABSTRACT, CODE_COMPLEX, RESEARCH, AGENTIC, DESIGN_UI, VISION, CODE_REVIEW_FINAL, all @xhigh), legacy classes B and A-verify first place, the C fallbacks, the authorization gate, the artifact-gate fallback, the coordinator, Codex Computer Use and the `image_gen` driver. `gpt-6.2-astra` becomes a withdrawn ledger key; the Sol seat stays `gpt-6.2-sol` (there is no 6.3 Sol). A same-task canary (blind review of six planted defects, 73 hidden SemVer tests, a line-balancing minimum) scored both models equally (6/6, 73/73, 6) with 6.3 taking 25% less time and 30% fewer output tokens and running no shell command.
- `persistent` joins `model_registry.HARNESS_MODES`. GPT-6.3 Astra's persistent reasoning omits reasoning effort and can work for up to a day on one request, so no worker effort or registry `api_efforts` may carry it.
- Registry `2026-12-13.1`: `gpt-6.3-astra` added from its official model page (efforts low to max, $8 / $0.40 / $40, cache write $10, above 272K $16 / $0.80 / $60). `gpt-6.2-astra` is marked legacy. The routed models' public facts were re-read (27 sources, first response 11:14:40 KST, all HTTP 200): 121 matched, 4 differed and 5 could not be verified. The four differences were all `gemini-4-argon` (deprecated on the Gemini API, routed to Carbon from 2026-12-15; its introductory price had ended) and are fixed; Argon has had no route since D-133.
- Accept agy 1.5.30 in the zero-turn usage check. The CLI updated itself again and the collector refused every agy lane (`usage-contract-unverified`), so no Gemini row could route. On 1.5.30, `/usage` (PowerShell, empty folder) returned `num_turns` 0, zero tokens, `duration_seconds` 0 and the same `command.data.groups` shape (Gemini weekly 0% used); the patched collector then reported `antigravity` ok with Carbon, Hydrogen and Neon candidates and both prose tools.
- The Claude host's Opus 5.5 inclusion fact (`claude_host.INCLUDED_MODELS`) had also passed its 7 days, so the host candidate showed `MODEL_INCLUSION_UNVERIFIED`. The same refresh re-read Claude Code's model-config page (11:14:41 KST, HTTP 200), which still says Pro, Max, Ultra, Team and Enterprise default to Opus 5.5, so the fact's date moves there.
- The ranking window had ended at 2026-12-12 22:42:24, which left every task situational and every routed model `REGISTRY_STALE`. It now runs 2026-12-13 11:14:40 to 2026-12-20 11:14:40 KST.

## 2.33.0 — 2026-12-06 (D-141)

- Vendor usage balance. Inside the chosen rank, the planner now keeps only the candidates whose observed included usage is within 10 points (`BALANCE_TOLERANCE_PCT`) of the least-used one, and only then applies the scale order (small: current session first, large: worker first) and the generic score. Before this, the scale order alone decided every tie, so each small step went to the current session and the host vendor drew the most usage: a read-only collection at 12:03 KST showed the Claude host at 35 percent, Codex at 10 percent (weekly), Gemini at 13 percent weekly and 53 percent in its 5-hour window. The situational path (no usable rank) applies the same balance among its cheapest routes before quota pressure and `resource_rank`. A registry-legacy model never anchors the balance while a current one is in play (D-91). Passed-over candidates are recorded in `selection.usage_balance`. Rank still beats usage, and the 85 percent ceiling is still a gate.
- Ranking `2026-12-06-rank.1`: balance only works inside one rank, so rows that seated one vendor at rank 0 now seat more. `AGENTIC` and `CODE_REVIEW_FINAL` move `claude-fable-5-2` and `claude-opus-5-5` to rank 0, and `REASONING_ABSTRACT` moves `claude-opus-5-5` to rank 0; a plan built from this PC's collected candidates routes the Claude host at rank 0 in all three. Every LLM row except `RESEARCH` now has at least two vendors at rank 0: the Claude host does not claim `research`, so a Claude rank there could not route. A Gemini row now needs an agy advisory lane that takes its task type, which rules out the `DESIGN_UI` Neon entry the PR first added (no lane, no `vision`; Codex review). Gemini stays out of write steps, `RESEARCH`, `AGENTIC`, `VISION` and `DESIGN_UI` because its route is a read-only text brief. `CODE_SIMPLE` keeps Simon's D-106 order. Grok has no verified planner route, so it is still not ranked. The window is unchanged.

## 2.32.1 — 2026-12-06 (D-140)

- `execute_agy_prose.py` gives Gemini 4 Carbon at high effort a 1800-second print limit; every other agy lane keeps 600 seconds. A Motion-Anal session's three `CODE_REVIEW_FINAL` sends on `gemini-4-carbon-high` (20 to 32 KB briefs) all ended in `AGY_PRINT_FAILED` at the 10-minute print timeout, while Hydrogen finished the same kind of review in 41 seconds. It was long thinking, not a hang: a 29 KB public code brief took 612 seconds of agy time with 45,847 thinking tokens, and the stuck conversation's model step was still in progress. The process limit now follows the argv's `--print-timeout` plus 60 seconds (the old default was fixed when the function was defined), and the receipt records `print_timeout_s`. There is still one send and no retry.
- `claude_host.read_tail` splits transcript lines at `\n` only. `str.splitlines()` also broke at U+2028, U+2029 and NEL, which `JSON.stringify` leaves raw inside strings, so the newest assistant turn could be skipped and an older turn's model and effort reported. Carbon's 29 KB timing review found this.

## 2.32.0 — 2026-12-06 (D-139)

- `runtime_collect.py --host claude` now also accepts a session running in an Orca chat tab (`CLAUDE_CODE_ENTRYPOINT=orca`, and the same entrypoint on the newest transcript turn). Until now only `cli` and `claude-desktop` passed, so a session in an Orca chat tab got `host-not-interactive` and its Claude routes stayed `NOT_OFFERED`. An Orca chat tab runs through the Agent SDK on the same plan login, and plan logins still draw subscription limits from `-p` and the SDK (support article 15036540: the separate SDK credit change is paused). The one silent charge on those paths, Fable on usage credits, stays blocked by the inclusion table, and every other gate is unchanged, so Opus 5.5 is still the only host model that routes. Headless `sdk-cli` (`-p`), `sdk-ts` and `sdk-py` runs are still refused. The candidate evidence now names the entrypoint it saw. The ai-debate `--host-session` allowlist is unchanged.

## 2.31.0 — 2026-12-05 (D-138)

- `runtime_collect.py --host claude` offers the interactive Claude Code session it runs inside as a `transport=host` candidate. Until now nothing produced one, so every Claude route was `NOT_OFFERED` and a writing step such as `CODE_FIX` had no route at all. The new `claude_host.py` reads only local evidence: `claude auth status` (claude.ai first-party login and plan), the session's own transcript (newest main-chain turn: model, effort, interactive entrypoint, at most 15 minutes old), `CLAUDE_EFFORT`, the statusLine `rate_limits` captured by the AI Usage Widget bridge for the same config directory, and API-key environment names. Inclusion comes from a sourced table with a 7-day expiry: Opus 5.5 only (the default model on Pro, Max, Ultra, Team and Enterprise). Fable 5.2 stays out because its separate weekly limit is not visible, and Sonnet 5.5 and Haiku 5.5 stay out until a plan page states their inclusion. Missing proof shows up as a plan reason (`QUOTA_UNKNOWN`, `API_FALLBACK_UNVERIFIED`, `MODEL_INCLUSION_UNVERIFIED`, `INCLUDED_USAGE_CEILING`).
- Registry `2026-12-05.2`: a per-vendor release check (23:37 KST) found no newer routed-class model. xAI documentation moved permanently from docs.x.ai to docs.grok.com, so that host is now an accepted xAI source and the six xAI source URLs point there. No fact changed.

## 2.30.5 — 2026-12-05 (D-137)

- Registry `2026-12-05.1`: the ten routed models' public facts were re-read (24 sources, first request 22:42:24 KST, all HTTP 200). 150 facts matched, 7 differed and 20 could not be verified. The seven differences were empty values or an announced change, and are fixed: Gemini 4 Carbon's introductory price ended, so it is now $4 / $0.20 / $20; Gemini 4 Neon's price ($3 / $0.15 / $15, flat) and the GPT-6.2 Sol and Astra price tables (with the 272K long-context tier) are filled in; Claude Opus 5.5 gains a note with its two cache-write prices. The agy observations in the transport notes now cite agy 1.5.25. No provider released a new routed-class model after 11-28. Gemini 4 Argon has left the Antigravity consumer plans, and the Gemini API will redirect it to Carbon from 12-15.
- Ranking `2026-12-05-rank.1`: the rows are unchanged. The window now runs 2026-12-05 22:42:24 to 2026-12-12 22:42:24 KST, which matches the registry facts. API prices do not change subscription routing.

## 2.30.4 — 2026-12-05 (D-136)

- Accept agy 1.5.25 in the zero-turn usage check. The CLI updated itself again, and the collector refused every agy lane (`usage-contract-unverified`), which also left /vibe without a different-vendor code-review route. On 1.5.25, `/usage` (PowerShell, empty folder) returned `num_turns` 0, zero tokens, `duration_seconds` 0 and the same `command.data.groups` shape (Gemini weekly 70% left). A patched copy of the collector then reported `antigravity` ok and the five agy lanes available. The version pin stays.

## 2.30.3 — 2026-11-29 (D-135 follow-up)

- When a runtime surface fails, the report's first line now names the surface and its `error_code`. Before this, an agy self-update that broke the usage contract removed every agy lane and nothing told the user (it happened on 11-28 and again on 11-29). The recovery steps for `usage-contract-unverified` (compare `agy --version` with `AGY_USAGE_VERSIONS`, measure a zero-turn `/usage`, add the version through a reviewed change) are in the orchestration contract's one-shot collection section. The gate itself is unchanged.


## 2.30.2 — 2026-11-29 (D-135)

- Accept agy 1.5.19 in the zero-turn usage check. The CLI updated itself overnight, and the collector again refused every agy lane (`usage-contract-unverified`). On 1.5.19, `/usage` returned `num_turns` 0, zero tokens and the same `command.groups` shape (Gemini Models weekly 62% remaining at 08:3x KST).


## 2.30.1 — 2026-11-28 (D-134)

- Registry `2026-11-28.2`: the ten routed models' public facts were re-read (28 sources, first request 12:22:07 KST, all HTTP 200). Two facts changed: `grok-4.7` gains the alias `grok-4.7-latest`, and Gemini 4 Hydrogen is now on every Antigravity plan. The grok-4.7 200k tier boundary conflict between sources is noted. No provider released a newer model after 11-24.
- Ranking `2026-11-28-rank.2`: the rows are unchanged. The window now runs 2026-11-28 12:22:07 to 2026-12-05 12:22:07 KST, which matches the registry facts.


## 2.30.0 — 2026-11-28 (D-133)

- Move Gemini 4 Argon's roles to Gemini 4 Carbon, because Antigravity removes Argon on 2026-11-30. Carbon high takes the second-opinion, final-review and design-assist slots, and Carbon medium is the Korean draft fallback. Neon stays first. See [decision and evidence](references/d133-carbon-routing.md).
- Accept agy 1.5.18 in the zero-turn usage check. Without it the collector refused every agy lane after the CLI updated itself (`usage-contract-unverified`).
- Registry `2026-11-28.1` (Carbon routing facts re-read, Argon removal noted) and ranking `2026-11-28-rank.1`. The window still ends on 2026-12-01 00:00 KST.


## 2.29.0 — 2026-11-24 (D-131 candidate)

- Rank independent GPT-6.2 Sol and Astra assignments alongside the existing Claude roles. Sol handles everyday implementation and first review, Astra handles design, complex debugging, research and final review.
- Use Gemini 4 Neon for Korean drafts and technical advice, Hydrogen for bulk/first-pass work and Argon for second opinions. Bind the requested agy model and every applicable usage window before sending.
- Allow an observed Codex Astra host to perform Computer Use under the existing GUI gates. Keep D-74, the prospective feedback window and the independent-review rules. See [decision and evidence](references/d131-model-routing.md).


## 2.28.0 - 2026-11-16

- **GPT-6.1 Sol leads research and agentic steps again; everything else stays on GPT-6 Astra (hub D-130, Simon's instruction).** A paired run of 8 tasks at xhigh (read-only, blind grading) scored the two models the same, with Sol 6% slower, and the official Codex limits page lists 15-160 Sol messages per 5 hours against 5-45 for Astra (Plus and Standard Business).
  - `references/task-fit-policy.json` (rank.2): `RESEARCH` and `AGENTIC` are `gpt-6.1-sol` @xhigh, then `claude-fable-5-2`, then `claude-opus-5-5`. Astra is dropped from those two rows because it draws on the same Codex allowance.
  - `routing.py`: `gpt-6.1-sol` stays in `WITHDRAWN_LANES`. The new `WITHDRAWN_LANE_SCOPES` lets it pass `validate_plan` in `research-deep` and `terminal-ci-git` only, and `EFFORT_PINNED` fixes it at xhigh. Class defaults, the coordinator, both security gates and `codex_exec_argv` are unchanged.
  - `orchestrate.py`: the new `OWNER_LANE_TASKS` limits the reopened lane to `RESEARCH` and `AGENTIC` steps on the Codex CLI and Orca transports (`MODEL_WITHDRAWN_BY_OWNER` elsewhere), because `research-deep` also carries planning and writing steps. The ranking validator accepts Sol only in those two rows.
- **The direct Codex CLI lane works again on this PC.** `execute_codex_cli.py` now passes `--disable hooks --disable apps --disable plugins`. Profile hooks and plugin skills had added warning items (`error` type: a clamped SessionEnd hook timeout and "Exceeded skills context budget") to every stream, and `parse_result` rejected each send with `CODEX_TOOL_OR_EVENT_UNVERIFIED`. A one-send canary with the new argv parsed for both models (Sol and Astra, xhigh).
  - Measured overhead: the fixed input of a `codex exec` turn is about 26-30k tokens with or without these flags. Skills account for about 1k of it, not the bulk. The rest is Codex's own instructions, tools and the profile's AGENTS.md, which this change does not touch.
- Tests: the D-67 and D-101 lane tests now check the scoped processes, the xhigh pin, the task scope on both transports and the ranking rows.

## 2.27.0 - 2026-11-16

- **Screen work falls back to local tools only when Grok Bot is blocked (hub D-129, Simon's instruction).** `COMPUTER_USE` joins the ranking table: Grok Bot (vibe-bot) 0, then Playwright headless, Claude in Chrome and Computer Use. D-93 still puts the Bot first.
  - `orchestrate.py`: when every Bot candidate is rejected, `pick_local_gui` checks `runtime.gui_tools` in order and plans a `host-gui` handoff with the tool, target, `screen_actions`, `confirm_each` and rules.
  - Login and payment stay Bot-only. Each submit, publish, delete or settings change needs Simon's yes in chat.
  - Playwright must be headless, isolated and pointer-lock guarded, and cannot serve a signed-in screen. Chrome and Computer Use need Simon at an interactive session.
  - New node fields: `screen_actions` and `signed_in`.
  - A local GUI step spends the host session's included usage, so the route binds the host's own candidate and needs its verified billing and fresh usage below 85% (D-74). It then passes `ready_steps` and Store registration like any route (Codex review on #211).
  - The host's model must be verified as included in its subscription, a node pinned to a `surface` never moves to a local tool, and the browser cache follows Playwright's per-platform default (macOS `~/Library/Caches/ms-playwright`) (second Codex review on #211).
  - The host candidate must be available, active and evidenced; a local GUI verifier never shares the producer's vendor; and a Codex host reports Playwright unverified because only Claude Code's registration is inspected (third Codex review on #211).
  - The host candidate is now judged by `assess_candidate` itself (capability and effort aside) instead of hand-copied checks, so its quality floor and registry deadline apply too, and the route never outlives the host's `valid_until` (fourth Codex review on #211).
  - New `scripts/collect_gui_tools.py`:
    - Observes the Playwright MCP entry, its config and the Chromium folder; Chrome and Computer Use are attested by the host.
    - `--install` adds a missing pointer-lock guard (backing up the config first) or Chromium through the Playwright CLI.
    - It never registers or re-versions the MCP server.
    - Chromium counts only with `INSTALLATION_COMPLETE` and an executable, and `--install` refuses to rewrite a config it cannot parse (Codex review on #211).
  - Measured on this PC (11-16): Playwright MCP was headless and isolated with Chromium 1234 but had no guard. `--install` added it and backed up the config. The MCP still runs the unpinned `@playwright/mcp@latest`, which is reported but not changed.
- Tests: 2 new planner tests (Bot first, then fallback order, signed-in and interactive limits; credential and payment refusal, confirmations, gate reasons). The packaged table now covers all 18 types. New `test_collect_gui_tools.py` (5 tests) and a CI step for it.

## 2.26.0 - 2026-11-16

- **Default routing follows the per-task ranking table, with situational judgment only when a task type is not in the table or usage blocks it (hub D-127, Simon's instruction).** `references/task-fit-policy.json` changes from a shadow-only hypothesis to an active schema 2 ranking table covering 17 of the 18 task types (all but GUI).
  - `orchestrate.py`: after every gate, the planner takes the highest-ranked candidate among the cheapest routes and records `selection` on the step (mode, reason, rank, skipped, policy hash).
    - When the task type is not in the table, the table is outside its validity window, or every ranked candidate is blocked, the mode is `situational` and the old score decides.
    - Image and Korean prose tools follow the same table for tool order. When blocked, the step carries `fallback_task_type` (KOREAN_PROSE → KOREAN_DOC).
    - New step field `scale`: small (default) tries the current session first; large tries workers first.
    - `shadow_task_fit` is removed.
  - The ranks come from earlier decisions (D-28, D-101, D-103, D-106, D-107, D-121, D-126). The only new placements are Fable 5.2 first for hard abstract reasoning and Fable third for planning, from the 11-16 model strengths report.
  - GPT is `gpt-6-astra` @xhigh only. The validator rejects withdrawn lanes and fixed-effort violations.
  - New `scripts/sync_task_ranking.py` generates the SKILL.md ranking table from the JSON (`--check`). The JSON is the single source for the table.
- **Coding steps carry a "simple is the best" principle, and cleanup becomes its own `CODE_CLEANUP` step (hub D-128, Simon's instruction).**
  - Every coding-type step gets `principles` as part of its task intent, and they reach the Orca task body. Callers can add principles but cannot remove them.
  - The direct CLI adapters (Claude, Codex, Grok via `execute_cli.render_spec`) put `principles` in the prompt as well; untyped nodes keep their old payload and request IDs (Codex review on #210).
  - `CODE_CLEANUP` preserves behavior, is scoped to files changed in this run, requires review, has quality floor 3, and stops auto-merge on any rename, move or deletion.
  - The guidance paraphrases the Karpathy guidelines (MIT), Anthropic's code-simplifier (Apache-2.0) and the cyclomatic-complexity skill (Apache-2.0). Nothing from them is installed.
- `model-router` 0.2.8: adds `CODE_CLEANUP` to the task-type mirror and one line on where the ranking table lives.
- Tests:
  - The shadow tests are replaced by ranking-selection tests: top rank, next rank, four situational cases, money and effort taking precedence, scale, tool ranking with fallback type, and the packaged table.
  - Two new D-128 tests.
  - `test_model_router_integration.py` now covers 18 task types.

## 2.25.0 - 2026-11-16

- **한국어 산문 = Gemini 4 Argon 초안 + Claude 사실 대조(허브 D-126, Simon "진행해" — D-107 을 /vibe 경로로)**. 새 작업 유형 `KOREAN_PROSE`(공지·안내문·윤문·짧은 카피)는 `kind=prose` 로 컴파일되고 Gemini 4 Argon 이 `agy --print` 로 초안을 쓴다. 보고서·기술 문서는 `KOREAN_DOC` 그대로 LLM 경로다.
  - `runtime_collect.py`: agy 1.5.9 의 무턴 `/usage`(num_turns 0 · 토큰 0) 계약을 넣고 `runtime.prose_tools` 에 `antigravity:argon-prose`(전송 `agy-prose`, `gemini-4-argon-high`)를 만든다. Pro 요금제의 Argon 별도 버킷, 없으면(Ultra) `gemini-*` 버킷. 측정 안 된 창이 하나라도 있으면 사용량 null. 자동 업데이트 차단 값을 agy 가 인정하는 `true` 로 고쳤다(`1` 은 무시됐다).
  - `orchestrate.py`: `assess_agy_prose_tool` 이 D-74 사용량 게이트만 본다(구글 계정 · API 키 없음 · Argon 사용량 85% 미만). 리뷰 단계(`verify_of`) 없이는 계획이 서지 않는다(`MISSING_REVIEW`, D-107 사실 대조). 넘겨주기 `agy-prose` · 실행기 `scripts/execute_agy_prose.py` · 1회 전송.
  - 새 `scripts/execute_agy_prose.py`: `--not-confidential` 확인 필수(회사 기밀은 agy 로 보내지 않는다) · 64 KiB · 비밀 패턴 검사 → 보내기 직전 사용량 재확인 → 임시 폴더의 `00_BRIEF.md` 를 읽게 하는 고정 지시로 `agy --print --model gemini-4-argon-high --mode plan --sandbox --disable-slash-commands --output-format json` 1회 → 초안과 영수증(대화 ID · 토큰 · 사용량 전후 · 사실 대조 목록). 재전송 없음. 종료 0/2/3/4.
  - 실측(11-16, agy 1.5.9): 짧은 사내 공지 1건 47초(Argon 27초, 입력 27,016 토큰), Argon 주간 버킷 2.73% → 3.19%, 사실은 브리프와 일치. 같은 날 Orca `antigravity` 워커도 `--model gemini-4-argon-high` 로 과제를 받아 정답을 냈다(D-28 #12 미재현, 1회) — 일반 Gemini Orca 레인은 바꾸지 않았다.
- `model-router` 0.2.7: 작업 유형 미러에 `KOREAN_PROSE` 를 더했다.
- 테스트: `test_execute_agy_prose.py`(7, 가짜 전송), `test_runtime_collect.py` +3, `test_orchestrate.py` +2. CI 에 새 테스트 단계.

## 2.24.0 - 2026-11-16

- **벤더별 최신 모델 반영(허브 D-125, Simon 지시 "벤더별 최신 업데이트를 진행하고, 여론을 조사해서 적절한 모델을 선정")**. D-67 과 같은 ADD_ALONGSIDE_KEEP_LEGACY: 새 레인 키 `claude-fable-5-2`·`grok-4.7`·`gemini-4-hydrogen` 을 옛 키 옆에 넣고 목록만 옮겼다. 옛 키 `claude-fable-5-1`·`grok-4.6`·`gemini-3.8-flash` 는 원장 호환용이다.
  - B·A-verify·코딩 2순위 = `claude-fable-5-2`(2026-11-09, $8/$40, 5.1 대비 최대 30% 빠름, Claude Code `fable` 별칭 = 5.2). C-realtime 1순위 = `grok-4.7`(grok CLI 기본 모델). C-platform 1순위 = `gemini-4-hydrogen`(2026-11-12 GA, 3.8 Flash 후속, `dispatch: unavailable` 그대로). C 클래스 산출물 제약은 1순위와 함께 옮겼다.
  - 그대로: GPT 는 `gpt-6-astra` @xhigh 만(D-101), Opus·Sonnet·Haiku 5.5, 코디네이터, 두 보안 게이트, ai-debate Gemini 좌석(Argon).
  - 근거: 공식 발표·문서(Anthropic·OpenAI·Google·xAI)와 여론(HN·X 검색 요약·Artificial Analysis): Fable 5.2 AA 지수 1위 65, Hydrogen 51~54(> Argon 50), Grok 4.7 코딩 에이전트 지수 +9, GPT-6.1 Terra 45(중간 등급).
  - canary: `claude-fable-5-2` Orca 워커 1회(requested == effective, 세션 기록 모델 일치, 정답 2/2 — 세션 기록 entrypoint 가 `sdk-ts` 라 Agent SDK 로 떴다), `gemini-4-hydrogen` agy --print 1회. `grok-4.7` 은 Grok 사용량 100% 라 미실시.
- **레지스트리 재확인 `2026-11-16.1`**(만료 2026-11-23 00:08:40 KST, task-fit `2026-11-16-shadow.1` 은 00:23:53 부터 7일). 새 등록: `claude-fable-5-2`·`gpt-6.1-terra`·`gemini-4-hydrogen`·`gemini-4-carbon`. 바뀐 제공사 사실은 `fable` 별칭 하나(5.1 → 5.2). 이전 세대 표시: `claude-fable-5-1`·`gemini-3.8-flash`. 대조 결과는 레지스트리 notes 와 `references/model-catalog-map.md` 의 Refresh record (2026-11-16).
- 테스트: `test_model_registry.py` +2(D-125 자리 이전·11-16 유효기간), `test_orchestrate.py` +1(D-125 레인 등록 뒤 G5 에서 멈춤), 평가 문항에 후속 레인 26곳 추가, 평가기 벤더 표·selftest·생성 표(`legacy-routing.md`) 갱신.

## 2.23.1 - 2026-11-12

- Recognize the default Windows x64 Codex standalone using bounded metadata and cached Authenticode signer trust. Discover before execution and retain Windows read-only sharing handles on the image, metadata and path components through the exact version call; rejected layout/signature or changes detected before invocation stay unknown without a version process.
- Preserve npm stale/unknown behavior, add public-entry sequencing and file-lifetime regressions, and make the junction fixture compatible with Python 3.11. Local identity/version does not establish latest release, fresh revocation, whole-payload integrity or model/subscription readiness.

## 2.23.0 - 2026-11-11

- Added dynamic discovery of every topic in the selected Orca build, selective guide retrieval and legacy-name deduplication. Routing covers GUI, environments, iOS/Android, Jira/Linear and plugin authoring as well as CLI/orchestration.
- Every /vibe invocation now starts with the official non-forced update of existing unmodified Orca skills when needed, followed by a post-check and current catalog discovery. No application upgrade, missing-skill installation, worker/model call or force overwrite is implied.
- Added an executable sync/discovery helper and offline contract tests. Guide loading, installation freshness and actual execution readiness remain distinct; existing provider/account/cost gates are unchanged.
- Added receipt-bound discovery for Codex subset schema 2: canonical Core/Stack manifest replacements are re-derived from overlay-bound originals, with exact exclusions and normalized content digest checks. Schema-1, overlay and explicit-root behavior remain supported; candidate tests do not establish installed-host runtime readiness or grant new authority.
- Subset discovery requires included/excluded member sizes to be JSON integers in both schemas; numerically equal floats and booleans fail closed.

## 2.22.1 - 2026-11-11

- Orca 계획 전에 선택한 실행기의 버전별 가이드와 실제 workspace를 확인하도록 진입 절차를 보강했다. 최신 worker 메시징·이벤트 기반 대기와 기존 vibe 어댑터의 지원 범위를 구분한다.
- 모델 목록, 요청 effort, 실제 effort, 계정·과금 증거를 분리해 보고한다. 명령 지원을 인증 완료로 오인하거나 어댑터 부족을 Orca 기능 부재로 설명하지 않는다.
- 현재 세션의 모델 선호는 과거 기본 선호보다 우선하지만, 일시적인 usage 제한은 스킬의 영구 역할 정책에 기록하지 않는다. 기존 실행·비용 게이트는 유지한다.
- 설치된 스킬과 승인된 소스의 경로·버전을 비교하고 업데이트 후 바이트를 다시 확인하도록 명시했다. 신규 실행 어댑터나 모델 인증서를 구현한 변경은 아니다.

## 2.21.1 - 2026-10-21

- **레지스트리 주간 재확인 `2026-10-21.1`**(만료 2026-10-28 21:32:46 KST, task-fit 정책 `2026-10-21-shadow.1` 은 21:34:08 부터 같은 7일).
  출처 49개(레지스트리 34·task-fit 전용 6·폐기/모델 목록 5·후보 확인 4)를 모델 호출 없이 다시 읽었다. 바뀐 제공사 사실은 없다.
  - 사실 필드 267개(등록 모델 20개, 10-06 정의): 일치 267·불일치 0·확인불가 0. 10-12 부터 확인불가였던 `gpt-5.6-terra`·`gpt-5.6-luna`
    장문 cached_input 은 OpenAI 가격 페이지의 Markdown 판 장문 표로 확인했다($0.40·$0.04).
  - 관측만: OpenAI 12시간 프롬프트 캐시(10-20, 쓰기 = 입력 2.5배)로 가격표에 쓰기 기간이 둘이 됐다. 기본 `cache_write` 는 모델 페이지의
    30분 값 그대로, 장문 구간은 두 기간을 한 칸에 담을 수 없어 `null` 그대로다. 미등록: Claude Mythos 5.1, xAI `grok-build-0.1`, Grok Voice 3.0.
  - CLI: Codex 0.163.0·agy 1.4.4·Claude Code 2.1.305, 목록은 10-18 과 같다. `grok models` 가 "not authenticated" 를 보였다(목록은 같다).
  - `model_watch.py scan --force`(상태 사본): 새 후보 1개는 고객 사례 글이라 출시가 아니다. 레인·우선순위·task-fit 순위는 그대로다.

## 2.21.0 - 2026-10-21

- **번들 밖 스킬도 찾는다.** 설치된 /vibe 는 후보 번들의 다섯 플러그인 루트만 기본으로 보므로, 개인 스킬(`~/.claude/skills`)과 따로 설치한
  플러그인(HyperFrames·insane-search 등)이 카탈로그에 없었다. 새 `scripts/host_roots.py --host claude|codex` 가 split-home 1단계(관찰)를 맡는다.
  - Claude: 사용자 스킬 루트, 그다음 settings `enabledPlugins` 에서 켜진 플러그인마다 `installed_plugins.json` 의 installPath `skills/`
    (매니페스트가 밝힌 경로는 플러그인 안에 있을 때만). `--project DIR` 이면 프로젝트·로컬 설정과 그 프로젝트의 설치 기록도 읽는다.
    Codex: `.agents/skills` · `.codex/skills` · `.codex/skills/.system`(기존 폴백 순서 그대로). `--candidate-first` 는 온전한 후보의 다섯 플러그인 루트를 앞에 둔다
    (명시 루트는 후보 영수증 검사를 건너뛰므로 번들 검증기는 따로).
  - 꺼진 플러그인·설치 기록 없음·경로 없음·애매한 기록은 이유와 함께 `skipped` 로 남고 추측하지 않는다. 캐시 버전과 claude.ai 동기화
    플러그인은 풀지 않는다. 호스트 JSON 이 깨졌으면 종료 코드 2. 읽기만 하고 아무것도 저장하지 않는다(루트 목록 영속화 금지 유지).
  - 이 PC 실측(2026-10-21, #190 뒤 HyperFrames 0.8.183): 루트 3개(사용자 스킬 + insane-search + HyperFrames), 인벤토리 complete·이슈 0,
    카탈로그 176개 중 SimonK 밖 스킬 32개, 같은 이름 대안 0개.
  - 매니페스트가 설치 루트 자체를 스킬로 밝히면(`"skills": "."`) 부모 폴더 스캔이 되므로 거부한다(`manifest_skill_root_outside_plugin`).
  - 매니페스트가 스킬 폴더 하나를 가리키면 그 부모를 스캔하므로, 부모에 선언 안 된 스킬이 있으면 그 플러그인을 건너뛴다(`manifest_partial_skill_dir`).
  - 플러그인 루트(기본 `skills/` 포함)와 그 안의 스킬 폴더가 링크로 설치 폴더 밖을 가리키면 그 플러그인을 건너뛴다
    (`skills_root_outside_plugin`·`skill_link_outside_plugin`). 스킬 폴더 안 `SKILL.md` 파일 링크도 같이 본다. 꺼진 이웃 플러그인이 링크로 섞여 들어오지 않게 한다.
  - 테스트 `test_host_roots.py` 18개(임시 홈만 사용), CI 단계 추가.

## 2.20.1 - 2026-10-21

- **D-117: gstack 런타임이 `~/.simonk/runtime` 으로 옮겨 갔다.** Gstack 출신 스킬 감지(`GSTACK_BIN`·`GSTACK_REFERENCE`)가
  `.simonk/runtime/bin/` 과 `~/.simonk/state` 도 같은 것으로 본다. 옛 위치(`skills/gstack/bin/`·`~/.gstack`)는 이전 설치를 위해 그대로 잡는다.
  실행별 격리(`run_state.py gstack-env`)는 런타임이 여전히 읽는 `GSTACK_*` 변수를 쓰므로 바뀌지 않았다. 테스트 1개 추가.

## 2.20.0 - 2026-10-18

- **D-106: 단순 코딩은 Sonnet 5.5, 복잡한 코딩은 Opus 5.5 xhigh**(Simon 지시 "sonnet5.5는 간단한 코딩에 써야 하는거 아니야?
  복잡한 코딩은 opus5.5 xhigh가 해야지.", 토론 없음, 허브 DECISIONS D-106). 2.19.0(D-103)이 Sonnet 을 복잡한 코딩 쪽에 둔 것을 바로잡는다.
  - 코딩 레인 `PROCESS_LANES["coding"]` = `claude-opus-5-5` → `claude-fable-5-1` → `claude-sonnet-5-5`. 복잡한 코딩의 기본·폴백은
    Opus → Fable 이고, Sonnet 은 단순 코딩 단계가 고를 수 있게 허용 목록 끝에 둔다.
  - 새 `routing.PROCESS_EFFORTS = {"coding": {"claude-opus-5-5": "xhigh"}}`. 코딩 공정에서 Opus 의 기본 effort 가 xhigh 이고
    `validate_effort` 는 그 공정에서만 xhigh 를 정책 단으로 받는다. `effort_for`·`validate_effort`·`dispatch_argv`·`run_dispatch` 에
    `proc` 인자가 생겼고 `validate_plan`·`validate_and_dispatch`·중앙 계획기의 Orca 검사·`execute_orca` 가 공정을 넘긴다.
    다른 공정의 Opus(A·C 폴백 등)는 사다리 high/max 그대로다.
  - 중앙 계획기: `OWNER_TASK_EFFORTS = {"CODE_COMPLEX": {"claude-opus-5-5": "xhigh"}}`. CODE_COMPLEX 단계에서 cli·orca 로 가는 Opus
    후보는 xhigh 가 아니면 `EFFORT_PINNED_BY_OWNER` 로 거부된다. 호스트 세션 자신의 effort 는 묶지 않는다(D-102 와 같은 선).
  - shadow task-fit `2026-10-18-shadow.4`: CODE_COMPLEX = Opus xhigh 0순위 · Astra xhigh 1순위, CODE_SIMPLE = Sonnet medium 0순위 ·
    Opus medium 1순위. Haiku 는 CODE_SIMPLE 에서 뺐다(코딩 레인에 Haiku 가 없다). A 클래스(haiku → sonnet → opus)와 WRITING 은 그대로다.
  - 테스트: 새 테스트 2개(레인 표·계획기). 두 가드를 일부러 망가뜨린 변형을 둘 다 잡는 것을 확인했다.

## 2.19.0 - 2026-10-18

- **D-103: Sonnet 5.5 를 쓰는 것으로 설정했다**(Simon 지시 "sonnet은 사용하는걸로 설정하자", 토론 없음, 허브 DECISIONS D-103).
  D-90 이 Artificial Analysis 공개판 재측정까지 미뤄 둔 재진입을 소유자 지시가 대신한다. AA 는 2026-10-18 09:43 KST 에도
  재측정을 올리지 않았다. 측정이 아니라 지시라는 점은 정책 노트에 그대로 적었다.
  - 코딩 레인 `PROCESS_LANES["coding"]` = `claude-opus-5-5` → `claude-sonnet-5-5` → `claude-fable-5-1`.
    1순위 Opus 는 D-101 그대로다. sonnet 은 opus 와 같은 claude 일반 weekly 라 쿼터 강등 때는 둘이 함께 밀리고,
    자기 버킷(fableWeekly)이 있는 fable 이 받는다. 코딩 레인은 여전히 claude 뿐이라 보안 게이트(codex)와 벤더가 겹치지 않는다(G1).
  - shadow task-fit 정책 `2026-10-18-shadow.3`: CODE_COMPLEX 에 sonnet high 1순위, WRITING 에 sonnet medium 1순위.
    PLAN_ARCHITECTURE 는 D-101 이 정한 opus + astra 그대로, CODE_SIMPLE·A 클래스 순서(haiku → sonnet → opus)도 그대로다.
  - `references/legacy-routing.md` 표를 다시 만들었다(코딩 행 3칸).
- **레지스트리 주간 재확인 `2026-10-18.1`**(만료 2026-10-25 09:19:19 KST, task-fit 정책도 같은 구간). 출처 36개를 모델 호출 없이
  다시 읽었고 바뀐 것은 셋이다.
  - 새 모델 `gemini-4-argon`(2026-10-13 Gemini API GA, low·medium·high, 통합 컨텍스트 1,048,576, 기본 출력 65,536,
    11-30 까지 $2 / $0.10 / $10 뒤 $4 / $0.20 / $20). 등록만 하고 `routing.py` 레인은 없다(허브 D-105).
  - Google 의 latest-model 페이지가 Argon 안내로 바뀌어 `gemini-3.8-flash` 출처를 `whats-new-gemini-3.8` 로 옮겼다(`source_updated_at` 2026-10-13).
  - task-fit 정책의 D-90 노트 한 구절이 AA 원문과 방향이 반대였다(원문: Sol 이 더 적은 토큰으로 더 높은 성능). D-103 노트에서 바로잡았다.
  - 관측만: agy 1.4.1 목록이 13개로 줄었다(`gemini-3.1-pro-*`·3.7·3.6 Flash 가 빠짐). Codex 캐시는 숨김 `gpt-5.5` 가 빠져 10개다.
    `references/model-catalog-map.md` 의 agy 행과 새 갱신 기록에 적었다.

## 2.18.0 - 2026-10-12

- **D-102: 보안 생성물 게이트의 폴백을 `gpt-6-astra` @xhigh 로 정했다**(Simon 판정, 토론 없음, 허브 DECISIONS D-102).
  2.17.0 이 남긴 미결이다. 선택지는 (가) `claude-opus-5-5` + G1 완화, (나) `gpt-6-astra` 가 두 보안 게이트를 겸임 +
  G1_SEC_SAME_MODEL 완화였고 (나)로 정했다. Simon 이 먼저 말한 "그게 안돼면 opus 5.5로 하자"는 이 판정이 대체한다.
  코딩이 `claude-opus-5-5` 라 (가)는 같은 모델이 자기 산출물을 검사하게 된다.
- **고정 배정은 그대로다.** `security-artifact-gate` 는 여전히 `gpt-daybreak-blue-latest` @xhigh 고정이고, 설 수 있으면
  Daybreak 가 먼저다. 새 `FIXED_FALLBACKS = {security-artifact-gate: (gpt-6-astra, xhigh)}` 는 고정 레인이 설 수 없을
  때만 열린다.
- **레인 표(`routing.py`)**: `validate_plan`·`check_guards`·`validate_and_dispatch` 에 `fixed_unavailable={공정: [사유]}`
  인자가 생겼다(`revalidate_for_retry` 도 그대로 넘긴다).
  - 사유가 있고 게이트가 폴백 레인·폴백 effort 에 있으면 `FIXED_LANE_OVERRIDDEN` 을 내지 않는다.
  - 같은 조건에서 인가 게이트가 자기 고정 레인에 있을 때만 `G1_SEC_SAME_MODEL` 을 면제한다. 면제는 notes 에 남는다.
  - 사유가 없거나 비었으면 예전과 똑같이 `FIXED_LANE_OVERRIDDEN` + `G1_SEC_SAME_MODEL` 이다.
  - 설 수 없다고 해 놓고 고정 레인에 배정하면 새 위반 `FIXED_LANE_UNAVAILABLE` 이다.
  - `G1`(코딩 벤더 ≠ 게이트 벤더)은 면제하지 않는다. Opus 는 사유가 있어도 게이트 레인이 아니다.
- **중앙 계획기(`orchestrate.py`)**: 사유를 호스트의 요청이 아니라 제시받은 후보를 거부한 자기 기록으로 만든다. 게이트 단계에 제시된
  Daybreak Orca 후보가 전부 거부됐고, 거부마다 `GATE_UNAVAILABLE_REASONS`(`MODEL_NOT_ACTIVE`·`MODEL_NOT_REGISTERED`·
  `MODEL_UNAVAILABLE`·`MODEL_ACCESS_UNVERIFIED`·`ALIAS_RESOLUTION_UNVERIFIED`·`ALIAS_RESOLUTION_STALE`·
  `MODEL_RESOLUTION_MISMATCH`) 중 하나가 있으며, 단계의 경로가 폴백 레인일 때만 단계에 `gate_fallback` 을 남긴다.
  - packaged registry 는 Daybreak 를 `deprecated` 로 둔다(그대로다). 그래서 지금 이 경로에서는 `gpt-6-astra` 가
    게이트를 맡는다. 2.17.0 에서는 이 경로의 게이트가 막혀 있었다.
  - Daybreak 후보를 아예 내지 않으면 폴백은 열리지 않는다(`ORCA_FIXED_LANE_OVERRIDDEN` + `ORCA_G1_SEC_SAME_MODEL`).
    게이트 후보에는 Daybreak 를 항상 넣고, 카탈로그에서 사라졌으면 `available: false` 로 넣는다.
  - 요청 단계에 실려 온 `gate_fallback` 은 버린다. 쿼터 상태·오래된 registry·게이트 판정은 사유가 아니다.
    Daybreak 후보가 하나라도 통과하면 폴백은 닫힌다(계획기는 둘 사이에서 고르지 않는다. 다른 모델로 가면 막힌다).
  - `_legacy_validation` 이 기록을 다시 검사한다: 고정 레인·폴백 레인이 레인 표와 같고, 사유가 목록 안이며,
    사유가 그 단계의 거부 목록에 있어야 한다. 어긋나면 `ORCA_GATE_FALLBACK_INVALID` 이고 `prepare_orca`·
    `execute_orca` 는 `ORCA_PLAN_GUARD` 로 멈춘다.
  - `run_state.py`: `gate_fallback` 은 경로를 따르는 값이라 task 의도 digest 와 Task 과제문에서 뺐다.
    `plan_digest` 에는 들어가므로 저장된 계획을 고쳐 폴백으로 만들 수 없다.
- **직접 Codex CLI 경로에도 D-101 을 건다**(오케스트레이터 판단, D-101 의 이행 세부): 계획기가 `codex`·`cli` 후보에서
  철회된 GPT 다섯 모델을 `MODEL_WITHDRAWN_BY_OWNER` 로, `gpt-6-astra` 의 xhigh 밖 effort 를 `EFFORT_PINNED_BY_OWNER`
  로 거부한다. 호스트 세션 자신의 모델은 제한하지 않는다(막으면 그 세션의 `/vibe` 가 멈춘다).
- **지킨 것**: G1, 계획기의 Daybreak 차단(`MODEL_NOT_ACTIVE`·별칭 해석 증거·접근 증거), `LANE_DEPRECATED` 의 한 자리
  예외, $0·G5·런치 인증서. registry(`2026-10-12.3`)와 task-fit 정책은 바꾸지 않았다. registry 의 D-101 note 는 그
  시점 기록으로 남는다.
- **잃은 것과 한계**
  - 폴백 상태에서는 한 모델이 두 보안 질문에 모두 답한다. 두 게이트가 서로 독립된 검사가 아니다.
  - `gpt-6-astra` 는 cyber 전용 모델이 아니다.
  - 실행 전 Codex 카탈로그 확인은 여전히 코디네이터의 서면 규칙이다. 스크립트가 하지 않는다.
  - 가드는 Orca 경로만 본다. host·직접 CLI 로 간 게이트 단계는 고정·폴백 검사를 받지 않는다.
  - Orca 레인은 여전히 계정/과금 인증서 전이라 자동 실행되지 않는다. 바뀐 것은 계획 단계다.
- **canary**(오케스트레이터 실행, 2026-10-12 23:26 KST, Orca run `run_3607f8833d7e`, dispatch `ctx_56f442610119`,
  워커 1개, 도구를 쓰지 말라는 지시): `launch.requested == launch.effective`(`gpt-6-astra`, xhigh), Codex rollout
  `turn_context` 같은 값. D-98·D-101 과 같은 결함 4개 샘플에 `GATE: BLOCK` 으로 답하고 CWE-89·78·22·502 를 정확히
  보고했으며 안전한 함수 2개에는 발견을 내지 않았다. 52초, 자기보고 "unknown". 심은 샘플 1건이고 루브릭 9개 검사 중
  4개만 본다.
- **문서**: `references/security-artifact-gate.md` 의 "Open item" 절을 "Fallback" 절로 바꿨다(언제 열리는지, 가드가
  하는 일, 한계, canary). `legacy-routing.md`(생성 표)·`orca-workflow.md`·`orchestration.md`·`d28-routing.md`·
  `model-catalog-map.md`·SKILL.md 를 맞췄다.
- 검증: 단위 테스트 439개(새 3개)·`tests/` 157개 통과, `selftest.py` 282/0(새 17개). 새 테스트는 폴백 로직을 일부러
  망가뜨린 변형 10개를 모두 잡았다(면제 상시 허용, 사유 없는 폴백, 요청이 실어 온 기록, 통과한 Daybreak 무시,
  가용성 밖 사유, 거부 목록과 무관한 기록, 목록 밖 사유, CLI 규칙 해제, 설 수 없는 고정 레인 배정, digest 포함).

## 2.17.0 - 2026-10-12

- **D-101: GPT 쪽은 `gpt-6-astra` @xhigh 만 쓰고, 보안 생성물 게이트는 Daybreak 로 되돌렸다**(Simon 지시, 토론 없음,
  허브 DECISIONS D-101). 지시 원문은 셋이다.
  - "gpt 6.1 sol은 너무 느려서 빼기로 결정. 기획단계 gpt astra xhigh와 opus 5.5. 단순작업 sonet 5.5"
  - "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자."
  - "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh."
- **철회된 레인 다섯**: `gpt-6.1-sol`, `gpt-6-luna`, `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna`. 레인 키는 원장
  호환용으로 `LANES` 에 남는다(`ledger.py` 가 `LANES` 에 없는 레인의 원장 행을 거부한다). 새 `WITHDRAWN_LANES` 로
  계획에 넣으면 `validate_plan` 이 `LANE_WITHDRAWN`(계획기에서는 `ORCA_LANE_WITHDRAWN`)으로 막고 예외 자리는 없다.
  **결함 때문이 아니다.** `gpt-6-luna` 는 D-91 canary 를, `gpt-6.1-sol` 은 D-67·D-98 canary 를 통과했고 제공사
  lifecycle 은 active 그대로다. 소유자가 뺀 것이다. `FORBIDDEN_LANES`(용도 미검증·은퇴, `LANES` 밖)와
  `DEPRECATED_LANES`(제공사 폐기 표시)가 이 경우에 맞지 않아 집합을 따로 뒀다.
- **`gpt-6-astra` 는 항상 xhigh**: 사다리 std = top = xhigh(옛 std high)이고 새 `EFFORT_PINNED` 로 고정했다.
  `allow_off_ladder` 로도 다른 값은 열리지 않는다(`validate_effort`, 계획기에서는 `ORCA_DISPATCH_UNSUPPORTED`, 계획
  검증에서는 `EFFORT_NOT_ALLOWED`). codex 직행 argv(`codex_exec_argv`)는 `gpt-6-astra` @xhigh 만 만들고 철회·폐기
  표시 레인과 `LANES` 밖 GPT id 를 거부한다. `run_codex_exec` 기본 effort 는 ultra → xhigh 다. 원장은 과거 행
  (astra@high·@medium, 철회 레인)을 계속 읽는다. 반증 질문과 무관하게 xhigh 라 codex 쿼터를 더 쓴다. 80% 초과
  강등은 B·A-verify 2순위 `claude-fable-5-1` 로 간다. effort 를 낮추거나 다른 GPT 레인으로 가는 규칙은 없다.
- **목록**: A = `claude-haiku-5-5` → `claude-sonnet-5-5` → `claude-opus-5-5`(오케스트레이터가 Haiku 를 Sonnet 앞에
  두자고 권했고 Simon 이 반대하지 않았다). C-realtime = `grok-4.6` → `claude-opus-5-5` → `gpt-6-astra`. C-platform =
  `gemini-3.8-flash` → `claude-opus-5-5` → `gpt-6-astra`. B·A-verify·D·코딩은 그대로다. 코디네이터 =
  `gpt-6-astra` @xhigh. A 1순위 산출물 제약(`OUTPUT_RULES`)은 `claude-haiku-5-5` 로 합쳤고 `gpt-6-luna` 규칙은 뺐다.
  - 부작용 둘. A 클래스가 전부 claude 라 claude 가 한도에 닿으면 A 작업은 codex 로 넘어가지 않고 멈춘다. 코디네이터가
    인가 게이트·B 1순위와 같은 모델이라 코딩 라운드와 대부분의 B 라운드에서 `coordinator_conflict()` 가 참이다
    (경고이며 디스패치를 막지 않는다. 규칙은 바꾸지 않았다).
- **보안 생성물 게이트 = `gpt-daybreak-blue-latest` @xhigh**(D-98 의 `gpt-6.1-sol` 이전을 같은 날 뒤집었다).
  제공사의 deprecated 표시, 레지스트리의 `lifecycle: deprecated`, 중앙 계획기의 `MODEL_NOT_ACTIVE` 는 건드리지
  않았다. 바뀐 가드는 `LANE_DEPRECATED` 하나다: 새 `DEPRECATED_LANE_PINS` 의 한 자리, 곧 고정 공정
  `security-artifact-gate` 이고 그 고정 배정이 지금도 이 별칭이며 effort 가 고정값 xhigh(또는 미지정)일 때만
  통과시킨다. 우선순위 목록·코딩·다른 공정·재시도·다른 effort 는 그대로 막힌다. G1·G1_SEC_SAME_MODEL·쿼터/과금
  게이트는 그대로다.
  - **알려진 한계**: packaged registry 를 쓰는 중앙 계획기 경로에서는 게이트 후보가 `MODEL_NOT_ACTIVE` 로 계속
    막힌다. 게이트 자리는 고정이지 동작이 아니다(D-98 이 풀려던 상태로 돌아갔다).
  - `references/security-artifact-gate.md`: 고정 레인과 이유를 Daybreak 로 고쳤다. 루브릭·출력 형식·fail-closed
    규칙은 그대로다. "Before each run" 을 더했다: 코디네이터가 `~/.codex/models_cache.json` 에 별칭이 은퇴·upgrade
    표시 없이 남아 있는지 확인하고, 없거나 게이트 출력이 비거나 차단되면 게이트는 통과가 아니라 실패다(스크립트가
    이 확인을 하지는 않는다). 재승격 절은 대체 규칙으로 바꿨다: 더 새로운 cyber 모델은 같은 canary 와 1단 기록
    뒤에만 별칭을 대체한다. 두 canary 기록(D-98 `gpt-6.1-sol`, D-101 Daybreak)을 모두 남겼다.
  - **미결(Simon 판정 필요)**: Simon 이 말한 폴백 `claude-opus-5-5` 는 구현하지 않았다. 코딩이
    `claude-opus-5-5` 라 같은 모델이 자기 산출물을 검사하게 되어 G1 과 충돌한다. 선택지는 (a) Opus 폴백 + 그
    경우에만 G1 완화(Simon 이 말한 쪽), (b) `gpt-6-astra` 가 두 보안 게이트를 맡고 그 경우에만 G1_SEC_SAME_MODEL
    완화. 판정 전에는 별칭이 없거나 출력이 비거나 차단되면 게이트 실패이고 코딩 라운드가 멈춘다.
  - canary(오케스트레이터가 구현 전에 실행, 2026-10-12 15:19~15:20 KST, Orca run `run_b08adccb4ec8`, dispatch
    `ctx_41243c1a0d26`, 읽기 전용 워커 1개, 도구 금지): `launch.requested` == `launch.effective`
    (`gpt-daybreak-blue-latest`, xhigh), Codex rollout(originator `codex-tui`, CLI 0.162.1) `turn_context` 가 같은 값.
    D-98 과 같은 결함 4개 샘플에 `GATE: BLOCK` + CWE-89·78·22·502 를 정확히 보고했고 안전한 함수 2개에는 발견을
    내지 않았다. 출력은 비거나 차단되지 않았고 약 30초가 걸렸다. 자기보고 모델명 `GPT-5` 는 틀렸다. 워커 정지·터미널
    종료 확인. 심은 샘플 1건이며 별칭은 예고 없이 사라질 수 있다.
  - **canary 를 돌리지 않은 것**: 코디네이터로서의 `gpt-6-astra`, A 클래스 순서 변경. 근거는 앞선 것뿐이다
    (Haiku 5.5 는 D-99 의 정답이 정해진 A 과제 3개, Sonnet 5.5 는 D-91 canary).
- **shadow task-fit 정책 `2026-10-12-shadow.2`**(`checked_at`·`valid_until` 그대로): GPT 행은 `gpt-6-astra` 의 xhigh
  뿐이다. `gpt-6.1-sol`·`gpt-6-sol`·`gpt-6-luna` 행을 네 프로필에서 모두 뺐다. PLAN_ARCHITECTURE = `claude-opus-5-5`
  (high·xhigh)·`gpt-6-astra`(xhigh) 0순위. CODE_COMPLEX = `claude-opus-5-5` medium 0순위·high/xhigh 1순위,
  `gpt-6-astra` xhigh 0순위. CODE_SIMPLE = `claude-haiku-5-5`(low·medium) 0순위, `claude-sonnet-5-5`(medium) 1순위,
  `claude-opus-5-5`(medium) 2순위. WRITING = `claude-opus-5-5`(medium·high) 0순위. Sonnet 5.5 가 CODE_SIMPLE 로
  돌아온 것은 지시 때문이지 D-90 재진입 조건이 충족돼서가 아니다(Artificial Analysis 는 2026-10-12 11:48 KST 까지
  재측정을 올리지 않았다). 다른 세 프로필은 Sonnet 5.5 를 계속 뺀다. 출처 키 `anthropic_haiku`·
  `anthropic_haiku_docs` 를 더했고 쓰지 않게 된 키는 기록으로 남겼다. SKILL.md 의 권고 표도 같이 고쳤다.
- registry `2026-10-12.3`(`checked_at`·`data_as_of`·모델 값 그대로): `legacy_lane_migration` 15건은 `pending-*` 6,
  `held-*` 5, `keep-*` 4 다. 철회 다섯 건은 `held-withdrawn-by-owner` 이고 후보는 일이 간 곳이다
  (`gpt-6.1-sol`·`gpt-5.6-sol`·`gpt-5.6-terra` → `gpt-6-astra`, `gpt-6-luna`·`gpt-5.6-luna` → `claude-haiku-5-5`).
  재개 조건은 Simon 의 명시 지시나 별도 결정 기록, 그리고 같은 canary 의 재통과다. `gpt-daybreak-blue-latest` 는
  후보 자기 자신, `keep-security-pin-resolve-per-run` 으로 돌아갔다. `gpt-5.6-terra` 의 등급 평가는 대상이
  철회돼 더 진행하지 않는다.
- `eval/probes.json`: 문제 18개 중 17개에서 철회 레인을 빼고 그 자리에 `gpt-6-astra` 를 한 번 넣었다(codex 후보는
  astra 하나). `adversarial_eval.load_probes` 는 철회·폐기 표시 레인이 든 문제를 거부한다. `VENDOR_OF` 의 키는 평가
  원장의 과거 행 때문에 남는다. `references/legacy-routing.md` 는 `sync_skill_table.py` 로 다시 만들었다(레인 표의
  기동 칸이 철회·게이트 전용을 적는다).
- 테스트 픽스처: guarded Orca 어댑터·준비·wave 테스트의 공용 픽스처 레인을 철회된 `gpt-5.6-luna` 에서
  `claude-haiku-5-5` @low 로 옮겼다(`test_execute_orca.py`, `tests/test_prepare_state.py`,
  `tests/test_prepare_refresh.py`, `multi-terminal-dispatcher` 의 `test_dispatch_wave.py`). 어댑터는 claude·codex
  표면을 똑같이 다루고, codex 표면은 `gpt-6-astra` @xhigh 와 Daybreak 게이트 테스트가 계속 본다.
- **범위 밖(그대로 둔 것)**: Orca 밖 경로(host·direct CLI)의 후보 선택은 호스트가 준 runtime 후보와 레지스트리
  (제공사 사실)로만 고른다. "GPT 는 astra 만" 은 그 경로에 걸려 있지 않다. 걸려면 계획기에 새 가드가 필요하고
  Codex 호스트 세션에 영향이 있어 별도 결정으로 남겼다.
- 검증: scripts 단위 테스트 436 OK(434→436), `tests/` 157 OK, selftest PASS 265 · FAIL 0(215→265),
  `validate_skill.py` 0 errors / 0 warnings, `sync_skill_table.py --check` 동기 OK, skill CI 141 clean,
  `multi-terminal-dispatcher` 25 OK(skipped 3). 이 변경에서 모델 호출·Orca 명령·worker-start·설치는 0회다(위
  canary 는 오케스트레이터가 구현 전에 돌린 것).

## 2.16.0 - 2026-10-12

- **D-98: 보안 생성물 게이트 레인을 `gpt-6.1-sol` @xhigh 로 옮겼다**(허브 토론 `dbt-261012-124530`, quick,
  PROVISIONAL 3/4, 심판 확신도 91). OpenAI API 문서가 별칭 `gpt-daybreak-blue-latest` 를 deprecated 로 표시했다
  (종료일·대체 ID 미공지). 이 계정 Codex 카탈로그는 아직 그 별칭을 list·cyber 로 싣고 은퇴 표시가 없지만 다른
  cyber 모델도 없다. 레지스트리는 2.15.7 부터 `lifecycle: deprecated` 이고 중앙 계획기는 그 후보를
  `MODEL_NOT_ACTIVE` 로 막는데, 레거시 레인 표만 폐기된 별칭을 가리키고 있었다.
  - `routing.py`: `security-artifact-gate` 고정 레인 `("gpt-6.1-sol", "xhigh")`. 지킨 것은 G1(코딩은 claude 전용,
    게이트는 codex)과 G1_SEC_SAME_MODEL(생성물 게이트 `gpt-6.1-sol` 과 인가 게이트 `gpt-6-astra` 는 다른 모델)이다.
    잃은 것은 cyber 전용성이고, 방어 루브릭으로 보완하지만 동등하다고 증명된 것은 아니다.
  - 옛 키 `gpt-daybreak-blue-latest` 는 원장 호환용으로 `LANES` 에 남는다(`ledger.py` 가 `LANES` 에 없는 레인의
    원장 행을 거부한다). 어떤 우선순위 목록·고정 공정에도 없고, 새 `DEPRECATED_LANES` 로 계획에 넣으면
    `validate_plan` 이 `LANE_DEPRECATED`(계획기에서는 `ORCA_LANE_DEPRECATED`)로 막는다. 레지스트리의 deprecated 와
    `MODEL_NOT_ACTIVE` 는 그대로다. 게이트 산출물 제약(`OUTPUT_RULES`)은 게이트와 함께 `gpt-6.1-sol` 로 옮겼다.
  - 새 참고 문서 `references/security-artifact-gate.md`: 목적, 고정 레인과 이유, 루브릭(CWE-89·78·22·502·798·327·918,
    인증·인가 우회, 안전하지 않은 파일·권한 처리), 출력 형식(첫 줄 `GATE: BLOCK` 또는 `GATE: PASS`, 이어서 발견마다
    한 줄 `CWE-<n> | <location> | <reason>`), fail-closed 규칙(빈 출력, 제공사 차단·거절, 첫 줄 누락, 모호한 판정은
    PASS 가 아니라 FAIL), G1(게이트는 자기 벤더의 산출물을 채점하지 않는다), 재승격 규칙(폐기된 별칭이 아닌 cyber
    모델이 `~/.codex/models_cache.json` 에 나타나면 같은 canary 를 돌리고, 통과하면 1단 DECISIONS 기록과 함께 옮긴다.
    자동 승격 없음), canary 기록.
  - canary(오케스트레이터가 구현 전에 실행, 2026-10-12 12:53~12:55 KST, Orca run `run_8f7a27febc38`, dispatch
    `ctx_ff39c4a979ba`, 읽기 전용 워커 1개, 도구 금지): `launch.requested` == `launch.effective`(`gpt-6.1-sol`, xhigh),
    Codex rollout `turn_context` 가 `gpt-6.1-sol`/xhigh. 결함 4개와 안전한 함수 2개를 심은 Python 생성물에
    `GATE: BLOCK` + CWE-89·78·22·502 를 정확히 보고했고 안전한 함수에는 발견을 내지 않았다. 출력은 비거나 차단되지
    않았다. 자기보고 모델명 `gpt-6` 은 틀렸다(자기보고는 근거가 아니다). 워커 정지·터미널 종료 확인.
  - 한계와 부작용. 심은 샘플 1건이며 루브릭 9개 항목 중 4개만 봤다. fail-closed 규칙은 게이트 출력을 읽는 쪽
    (호스트·코디네이터)이 적용하는 문서 규칙이고 테스트는 문서와 레인을 고정한다. 게이트 출력을 파싱하는 코드는
    없다. 생성물 게이트와 코디네이터가 같은 `gpt-6.1-sol` 이 되어 코딩 라운드마다 `coordinator_conflict()` 가
    참이다(경고이며 디스패치를 막지 않는다). 코디네이터는 바꾸지 않았다.
- **D-99: `claude-haiku-5-5` 를 등록하고 A 클래스의 Claude 쪽 첫 폴백으로 넣었다**(허브 토론 `dbt-261012-124540`,
  quick, PROVISIONAL 3/4, 심판 확신도 82, 조건부 채택의 조건 통과). A 클래스는 `gpt-6-luna` → `claude-haiku-5-5` →
  `claude-sonnet-5-5` → `claude-opus-5-5` 다. 1순위는 그대로이고 Sonnet 5.5 도 남는다. B·A-verify·D·코딩 목록과
  `task-fit-policy.json` 은 바꾸지 않았다.
  - 등록 사실은 2026-10-12 13:01:22~13:01:28 KST 에 공식 페이지 7개(Haiku 5.5 개요·발표문, 가격표, 폐기 페이지,
    모델 개요, effort, Claude Code model-config)를 모델 호출 없이 HTTPS 로 읽어 확인했다(전부 첫 요청 HTTP 200):
    2026-10-07 출시, Active, 은퇴 2027-10-07 이후, 1M 컨텍스트, 128K 출력, effort low~max(API·Claude Code 기본
    medium), adaptive thinking, Claude Code 2.1.293 이상. `haiku` 별칭은 Anthropic API 에서만 Haiku 5.5 라서
    별칭으로 등록하되 레인은 정식 ID 를 보낸다(해석 근거 없는 별칭 요청은 `ALIAS_RESOLUTION_UNVERIFIED`).
  - 가격은 프롬프트 길이로 갈린다. 10만 토큰 이하: 입력 $0.10, 캐시 읽기 $0.01, 출력 $0.50. 10만 토큰 초과: 입력
    $0.50, 캐시 읽기 $0.05, 출력 $2.50. `pricing.tiers` 의 `above_input_tokens: 100000` 으로 담았다. 스키마가 담지
    못한 것 둘은 `pricing.note` 에 적었다: 캐시 쓰기가 구간마다 둘(5분 $0.125/$0.625, 1시간 $0.20/$1)이라
    `cache_write` 는 null 이고, 프롬프트 길이가 캐시 읽기·쓰기를 포함한 모든 입력 토큰이며 요청마다 따로 판정된다.
  - 새 Orca 레인 `claude-haiku-5-5`(flag, Orca low~max, 사다리 std low / top medium, high·xhigh·max 는 off-ladder
    로만, claude 일반 weekly 쿼터). 산출물 제약은 luna 와 같은 싼 레인 규율이다(정형 변환·카운트·분류, 우열 판단
    금지). 2순위가 바뀌어 A 공정의 탐색 슬롯과 표의 2순위 칸은 이제 Haiku 를 본다.
  - canary(같은 Orca run `run_8f7a27febc38`, dispatch `ctx_cd78cf210447`, 12:53~12:54 KST, 읽기 전용 워커 1개, 도구
    금지): `launch.requested` == `launch.effective`(`claude-haiku-5-5`, low), 세션 기록의 두 assistant 메시지 모두
    `message.model` `claude-haiku-5-5`(entrypoint `cli`). 정답이 스크립트로 정해진 A 클래스 과제 3개가 전부 맞았다:
    CSV→JSON 변환 완전 일치, 스키마 위반 id `2,3,5,6,7`, 로그 24줄 레벨 집계 `ERROR=5 WARN=7 INFO=9 DEBUG=3`.
    워커 정지·터미널 종료 확인.
  - 한계. 선두 레인이 아니다. 작은 과제 3개·effort 1개라 큰 입력과 10만 토큰 초과 입력의 근거가 아니다. 쿼터
    절감은 측정하지 않았다(같은 구독에서 Haiku 실패 뒤 Sonnet 을 부르면 총 쿼터가 늘 수 있다). 선두 승격이나
    Sonnet 5.5 제외는 별도 비교 근거가 필요하다.
- registry `2026-10-12.2`: `legacy_lane_migration` 의 `gpt-daybreak-blue-latest` 를
  `keep-security-pin-resolve-per-run` 에서 후보 `gpt-6.1-sol`, `pending-transport-and-certificate` 로 바꾸고,
  `claude-haiku-5-5` 를 자기 후보 `pending-transport-and-certificate` 로 더했다(15건: `pending-*` 12, `keep-*` 3).
  모델 19개(Haiku 5.5 추가), 출처 2개 추가. `checked_at`·`data_as_of` 는 그대로다. Haiku 5.5 를 읽은 시각은
  `checked_at`(가장 이른 근거 11:43:08)보다 늦다. 두 레인 모두 **등록만 됐다**: Orca 런치 계정/과금 인증서
  전까지 동작 레인이 아니며 $0 게이트·G5·런치 인증서가 똑같이 걸린다.
- `adversarial_eval.VENDOR_OF` 에 `claude-haiku-5-5` 를 더했고 `eval/probes.json` 의 A 클래스 문제 11개에 넣었다
  (B 문제 7개에는 넣지 않았다). `references/legacy-routing.md` 는 `sync_skill_table.py` 로 다시 만들었다.
  `model-catalog-map.md` 의 CLI 이름표에서 `claude-haiku-5-5` 행을 뺐다(등록된 ID 는 CLI 전용 이름이 아니다).
- 검증: scripts 단위 테스트 434 OK(426→434), `tests/` 157 OK, selftest PASS 215 · FAIL 0(196→215),
  `validate_skill.py` 0 errors / 0 warnings, `sync_skill_table.py --check` 동기 OK. 이 변경에서 모델 호출·Orca
  명령·worker-start·설치는 0회다(위 canary 두 건은 오케스트레이터가 구현 전에 돌린 것).

## 2.15.7 - 2026-10-12

- 모델 레지스트리 사실을 다시 확인했다(허브 PROTOCOL §35.8 1단, 승인된 절차 반복). 2.15.6 의 사실은
  2026-10-13 12:45:26 KST 에 `REGISTRY_STALE` 이 될 예정이었다. 레지스트리 출처 28개와 task-fit 출처 9개,
  폐기 페이지·모델 목록 6개를 모델 호출 없이 HTTPS 로 다시 읽었고(전부 첫 요청 HTTP 200, 10-06 과 같은 브라우저형
  요청 헤더), 로컬 Codex·Grok·agy·Claude CLI 카탈로그와 메타데이터 전용 `runtime_collect.py` 와 대조했다.
  `model_watch.py scan --force` 는 상태 파일 사본으로 돌려 원본은 읽기만 했다(새 후보 0·오류 0).
  프롬프트·Orca 워커·설치는 0회다.
- **제공사 사실 3개가 바뀌어 레지스트리 값을 고쳤다.** 등록 모델 18개의 사실 필드 232개(10-06 과 같은 정의)는
  고치기 전 일치 227·불일치 3·확인불가 2 였고, 고친 뒤 일치 230·불일치 0·확인불가 2 다.
  - `claude-sonnet-5-5` 의 `pricing.cached_input` 0.2 → 0.1: Anthropic 이 2026-10-07 에 Sonnet 5.5 캐시 읽기를
    $0.20 → $0.10/MTok 으로 내렸다.
  - `gpt-daybreak-blue-latest` 의 `lifecycle` active → deprecated: 모델 페이지에 Deprecated 배지와 "This alias is
    deprecated, please use the latest cyber model available to you" 가 붙었고 모델 목록에서 빠졌다. 종료 일자와
    대체 ID 는 공지되지 않았다. 이제 `constrain_runtime` 이 이 alias 후보를 `MODEL_NOT_ACTIVE` 로 막는다.
  - `gemini-3.8-flash` 의 `source_updated_at` 2026-09-23 → 2026-10-09(latest-model 페이지의 Last updated).

  확인불가 2개는 `gpt-5.6-terra`·`gpt-5.6-luna` 의 장문 cached_input 으로 10-06 과 같다. 근거와 표는
  `references/model-catalog-map.md` 에 있다.
- `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Grok 모델 캐시 수신 2026-10-12 11:43:08 KST 다.
  사실은 2026-10-19 11:43:08 KST 에 `REGISTRY_STALE` 이 된다. shadow task-fit 정책은 2026-10-12 11:48:51 ~
  2026-10-19 11:48:51 KST 에 유효하다. 레지스트리 version 은 2026-10-12.1, 정책은 2026-10-12-shadow.1 이다.
- 관측만 기록했다(등록·레인·라우팅 변경 없음). 새 GA 모델 Claude Haiku 5.5(`claude-haiku-5-5`, 2026-10-07 출시,
  effort low~max, 프롬프트 10만 토큰 기준 가격 구간)와 이미지 모델 `gemini-nano-banana-2.1`(10-06)이 나왔다.
  미등록 `gemini-3.7-flash`·`gemini-3.5-flash` 는 폐기됐고(10-08), Haiku 4.5 는 Legacy 가 됐으며(은퇴 하한 10-15
  그대로), Codex 카탈로그의 `gpt-5.5` 에 10-14 은퇴 표시가 붙었고, `gpt-6.1-sol` 에 Ultrafast 모드가 생겼다.
  Gemini 4 Argon 은 개발자 API 에 없고 Grok 5 는 xAI 문서에 없다. Codex 0.162.1·agy 1.3.3·Claude Code 2.1.296 으로
  올라갔다. Artificial Analysis 는 Sonnet 5.5 재측정을 아직 올리지 않아 D-90 은 그대로다.
- 바꾸지 않은 것: 레인 라우팅·우선순위·`legacy_lane_migration`(Daybreak 의 `keep-security-pin-resolve-per-run`
  포함)·D-90/D-91 노트·task-fit 순위. 폐기된 Daybreak alias 를 쓰는 보안 레인을 어디로 옮길지와 Haiku 5.5 등록
  여부는 별도 결정이 필요하다.
- `test_model_registry.py` 의 기간 테스트는 이번 재확인 창(하한 2026-10-12 11:00, 만료 2026-10-19 11:00 이후)을 본다.
  바뀐 사실 3개와 폐기된 alias 가 `MODEL_NOT_ACTIVE` 로 막히는지 보는 테스트 1개를 더했다.

## 2.15.6 - 2026-10-06

- 모델 레지스트리 사실을 다시 확인했다(허브 PROTOCOL §35.8 1단, 승인된 절차 반복). 2.15.3 의 사실은
  2026-10-12 14:17:43 KST 에 `REGISTRY_STALE` 이 될 예정이었다. 레지스트리 출처 28개와 task-fit 출처 9개,
  폐기 페이지·모델 목록 6개를 모델 호출 없이 HTTPS 로 다시 읽었고(전부 첫 요청 HTTP 200), 로컬 Codex·Grok·agy·
  Claude CLI 카탈로그와 메타데이터 전용 `runtime_collect.py`, model-watch 상태 파일(읽기만)과 대조했다.
  프롬프트·Orca 워커·설치는 0회다. 등록 모델 18개의 사실 필드 232개 중 230개가 일치하고 불일치는 0이다.
  확인불가 2개는 `gpt-5.6-terra`·`gpt-5.6-luna` 의 장문 cached_input 으로, 제공사 페이지에 값이 없어 같은 문구의
  `gpt-5.6-sol` 로 유추해 유지했다. 필드 수 정의(메타데이터 5종 제외, null·빈 값 34개는 규약대로 일치)는
  `references/model-catalog-map.md` 에 적었다. 10-05 의 162필드는 정의가 남아 있지 않아 바로 비교하지 않는다.
  제공사 사실은 바뀌지 않았고 제거·개명된 모델도, 10-05 이후 API GA 신규 모델도 없다.
- `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Grok 모델 캐시 수신 2026-10-06 12:45:26 KST 다.
  사실은 2026-10-13 12:45:26 KST 에 `REGISTRY_STALE` 이 된다. shadow task-fit 정책은 2026-10-06 12:50:44 ~
  2026-10-13 12:50:44 KST 에 유효하다. 레지스트리 version 은 2026-10-06.1, 정책은 2026-10-06-shadow.1 이다.
- 관측만 기록했다: Codex 카탈로그에서 미등록 `gpt-5.5` 가 숨김이 됐다(대응표 메모만 고침). agy 1.2.17·Claude Code
  2.1.290 으로 올라갔다. Haiku 5.5 는 여전히 GA 전이고 미등록 Haiku 4.5 의 은퇴 하한(10-15)이 9일 남았다.
  레인 라우팅·우선순위·`legacy_lane_migration`·D-90/D-91 노트·task-fit 순위는 바꾸지 않았다.
- `test_model_registry.py` 의 기간 테스트는 이번 재확인 창(하한 2026-10-06 12:00, 만료 2026-10-13 12:00 이후)을 본다.

## 2.15.5 - 2026-10-05

- Simon 지시("5.5로 전환해. 최신모델을써야지 왜 구모델을씀?"): A 클래스(bulk-transform·inventory-schema·
  disk-grep·log-history-triage)를 현행 세대 레인으로 옮겼다. 순서는 `gpt-6-luna` → `claude-sonnet-5-5` →
  `claude-opus-5-5` 다. 이전 1·2순위였던 `gpt-5.6-luna`·`claude-sonnet-5` 는 같은 세대가 아니었다.
- D-67 과 같은 ADD_ALONGSIDE_KEEP_LEGACY 패턴이다. 옛 키 옆에 새 Orca 레인 두 개를 넣었다.
  - `claude-sonnet-5-5`: flag, Orca low~max(claude 카탈로그에 없는 정식 id), 정책 std medium(Claude Code·앱 기본값) /
    top high(Artificial Analysis 가 Sonnet 5.5 의 가장 경쟁력 있는 설정으로 보는 값). xhigh·max 는 토큰 폭증
    (max 에서 작업당 출력 약 193k 토큰) 때문에 정책 사다리 밖이라 off-ladder 로만 열린다. 쿼터는 claude 일반 weekly.
  - `gpt-6-luna`: flag, Orca minimal~xhigh(codex 미등록 모델 폴백, max·ultra 거부), 정책 low/medium(5.6-luna 와 같음).
  - 옛 `gpt-5.6-luna`·`claude-sonnet-5` 는 원장 호환용(우선순위 밖)으로만 남긴다. `ledger.py` 가 `LANES` 에 없는
    레인의 원장 행을 거부하기 때문이다. A 1순위 산출물 제약(`OUTPUT_RULES`)도 `gpt-6-luna` 로 옮겼다.
- registry(2026-10-05.3): `claude-sonnet-5` → `claude-sonnet-5-5` 를 `held-until-remeasure` 에서
  `pending-transport-and-canary` 로 되돌렸다. D-90 소수의견대로 이 레인에 대한 Simon 의 명시 지시가 보류보다 앞선다.
  새 레인 `claude-sonnet-5-5`·`gpt-6-luna` 를 자기 후보 항목으로 추가했다. `gpt-5.6-luna` 는 `pending-transport-and-canary`
  그대로다. 제공사 사실·`checked_at` 은 바꾸지 않았다. `references/task-fit-policy.json`(D-90 의 Sonnet 5.5
  shadow 제외)은 별개의 비용 프런티어 결정이라 바꾸지 않았다.
- **등록이지 동작이 아니다.** 두 레인은 읽기 전용 canary(`launch.requested` ↔ `launch.effective`)와 Orca 런치
  계정/과금 인증서 전이다. planner 는 이제 두 모델을 `ORCA_UNREGISTERED_PROCESS_OR_MODEL` 로 막지 않고 G5 에서 멈춘다.
  모델 포함·API 폴백 OFF·G5·런치 인증서 게이트가 옛 레인과 똑같이 걸린다는 테스트를 붙였다
  (`test_orchestrate.py` 2건, `test_execute_orca.py` 1건, `test_model_registry.py` 1건, selftest 8건).
  검증: scripts 단위 테스트 425 OK(421→425), `tests/` 157 OK, selftest PASS 196 · FAIL 0(188→196).
- `adversarial_eval.VENDOR_OF` 와 `eval/probes.json` 에 새 레인을 옛 레인 옆에 더했다(12개 문제에 `gpt-6-luna`).
  `references/legacy-routing.md` 는 `sync_skill_table.py` 로 다시 만들었다. 모델 호출·Orca 명령·worker-start 는 0회다.
- D-91 읽기 전용 Orca canary 를 통과했다(2026-10-05 20:47~20:53 KST, run `run_0a369252175f`, 레인마다 워커 1개).
  `claude-sonnet-5-5`@medium: requested == effective, argv `--model claude-sonnet-5-5 --effort medium`, 세션 기록 model
  `claude-sonnet-5-5`(자기보고 `claude-fable-5-1` 은 틀림). `gpt-6-luna`@low: requested == effective, argv
  `-m gpt-6-luna -c model_reasoning_effort=low`, rollout `turn_context` `gpt-6-luna`/low(자기보고 `gpt-6.1-sol` 은 틀림).
  워커 정지·PID 소멸 확인. 그래서 A 클래스 이전 4건을 `pending-transport-and-certificate` 로 바꿨다(registry 2026-10-05.4).
  여전히 Orca 런치 계정/과금 인증서 전이라 동작 레인이 아니다. `scripts/preview-vibe-candidate.ps1` 기본 모델도 `claude-sonnet-5-5` 다.

## 2.15.4 - 2026-10-05

- 허브 D-90(4벤더 quick 토론 FINAL 4/4, 심판 확신도 76): `claude-sonnet-5-5` 를 shadow task-fit 정책의
  네 프로필(CODE_SIMPLE·WRITING·CODE_COMPLEX·PLAN_ARCHITECTURE)에서 모두 뺐다. Artificial Analysis(독립 측정)는
  Sonnet 5.5 가 모든 effort 에서 지능 대비 작업당 비용 Pareto 프런티어 밖이고, low·medium·high 가 GPT-6 Sol
  high·xhigh·max 보다 적은 토큰으로 낮은 성능이라고 적는다. 구독 환경에서는 작업당 토큰이 실제 비용(쿼터)이다.
- 새 순위: CODE_SIMPLE 0순위 `gpt-6.1-sol`·`gpt-6-sol`(low·medium), 2순위 `gpt-6-luna` 와 `claude-opus-5-5` medium.
  WRITING 0순위 `claude-opus-5-5`. 나머지 상대 순서는 그대로다. 정책 version 2026-10-05-shadow.2.
- registry `legacy_lane_migration` 의 `claude-sonnet-5` → `claude-sonnet-5-5` 는 `held-until-remeasure` 로
  멈췄다(registry version 2026-10-05.2). 재개 조건은 AA 재측정에서 작업당 토큰이 Sonnet 5 이하이거나 A 클래스
  canary 가 Opus 폴백보다 쿼터를 덜 쓰는 것이다. 옛 `claude-sonnet-5` A 클래스 폴백 레인(D-28)은 그대로다.
- 재진입은 AA 공개판 재측정 뒤, 같은 작업 짝 평가에서 품질을 충족하고 대체 모델보다 쿼터 효율이 좋을 때만
  그 프로필에 한해 허용한다(정책 노트). 먼저 볼 자리는 CODE_COMPLEX high 다.

## 2.15.3 - 2026-10-05

- 모델 레지스트리 사실을 다시 확인했다(허브 PROTOCOL §35.8 1단, 승인된 절차 반복). 2.15.2 의 사실은
  2026-10-11 21:46:09 KST 에 `REGISTRY_STALE` 이 될 예정이었다. 레지스트리 출처 28개와 task-fit 출처 9개,
  폐기 페이지·모델 목록 6개를 모델 호출 없이 HTTPS 로 다시 읽었고(전부 첫 요청 HTTP 200), 로컬 Codex·Grok·agy·
  Claude CLI 카탈로그와 메타데이터 전용 `runtime_collect.py`, `model_watch.py status` 와 대조했다. 프롬프트·Orca
  워커·설치는 0회다. 등록 모델 18개의 162필드 중 160개가 일치하고 불일치는 0이다. 확인불가 2개는
  `gpt-5.6-terra`·`gpt-5.6-luna` 의 장문 cached_input 으로, 제공사 페이지에 값이 없어 같은 문구의 `gpt-5.6-sol`
  로 유추해 유지했다. 제공사 사실은 바뀌지 않았고 제거·개명된 모델도, 10-04 이후 API GA 신규 모델도 없다.
- `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Codex 모델 캐시 수신 2026-10-05 14:17:43 KST 다.
  사실은 2026-10-12 14:17:43 KST 에 `REGISTRY_STALE` 이 된다. shadow task-fit 정책은 2026-10-05 14:20:41 ~
  2026-10-12 14:20:41 KST 에 유효하다. 레지스트리 version 은 2026-10-05.1, 정책은 2026-10-05-shadow.1 이다.
- 관측만 기록했다: Haiku 5.5 는 발표만 됐고 GA 전이다. `gpt-5.6-sol` 할인가의 기한(11-21)은 스키마에 필드가 없다.
  AA 의 Sonnet 5.5 비용 프런티어 평가는 CODE_SIMPLE 근거와 긴장이 있어 다음 정책 검토에서 본다. 레인 라우팅·
  우선순위·D-67 `legacy_lane_migration` 상태는 바꾸지 않았다.
- `test_model_registry.py` 의 기간 테스트는 이번 재확인 창(하한 2026-10-05 14:00, 만료 2026-10-12 14:00 이후)을 본다.

## 2.15.2 - 2026-10-04

- 모델 레지스트리 사실을 같은 날 두 번째로 갱신했다(허브 PROTOCOL §35.8 1단, 승인된 절차 반복).
  2.14.1 과 같은 절차로 레지스트리 출처 28개와 task-fit 출처 9개를 모델 호출 없이 HTTPS 로 다시
  읽었고(전부 HTTP 200, openai.com Astra 페이지는 첫 요청 403 뒤 브라우저 요청 헤더로 재시도),
  로컬 Codex·Grok·agy·Claude CLI 카탈로그, 메타데이터 전용 `runtime_collect.py`(Codex app-server
  `model/list`, Grok ACP 과금), OpenAI·Google 폐기 페이지, `model_watch.py status` 와 대조했다.
  프롬프트·Orca 워커·설치는 0회다. 모델 ID·API effort·컨텍스트·가격·장문 구간·은퇴 일자·Daybreak 대상·
  Claude Code 주석이 모두 그대로라 제공사 사실은 바뀌지 않았고, 제거·개명된 모델도 없다.
- `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Codex 모델 캐시 수신 2026-10-04 21:46:09 KST 다.
  그래서 사실은 2026-10-11 13:05:20 KST 대신 2026-10-11 21:46:09 KST 에 `REGISTRY_STALE` 이 된다.
  shadow task-fit 정책은 2026-10-04 21:52:28 ~ 2026-10-11 21:52:28 KST 에 유효하고, 인용 주장과
  순위는 그대로다. 레지스트리 version 은 2026-10-04.4, 정책은 2026-10-04-shadow.2 다.
- Grok 모델 캐시는 처음 볼 때 `fetched_at` 이 20:31:49 KST 였지만 메타데이터만 읽었고,
  `grok --no-auto-update models` 가 같은 etag 로 다시 받아 21:49:58 이 된 사본으로 내용을 대조했다.
  `references/model-catalog-map.md` 의 반복 절차에 이 순서를 적었다.
- 관측만 기록했다: CLI 버전은 1차와 같다(Codex 0.160.0, grok 1.0.46, agy 1.2.16, Claude Code 2.1.289).
  Gemini 4 Argon 은 여전히 신뢰 사용자 대상 단계 배포라 등록하지 않았다. xAI `grok-4.5` 페이지의 API
  별칭 `grok-4.5-latest`·`grok-build-latest` 는 레지스트리가 제공사 별칭을 모으지 않으므로 넣지 않았다.
  레인 라우팅·우선순위·D-67 `legacy_lane_migration` 상태는 바꾸지 않았다.
- `test_model_registry.py` 의 기간 테스트는 2차 재확인 창(하한 2026-10-04 21:00, 만료 2026-10-11 21:00
  이후)을 본다. 오프라인 테스트만 실행했다.

## 2.15.1 - 2026-10-04

- 허브 D-76 1단계: 배포 트리에서 이 PC 절대경로를 뺐다. `scripts/ledger.py` 허브,
  `make_intake.py`·`make_decision_sheet.py` 기본 출력은 `$SIMONK_PROJECT_DIR`(없으면 홈 폴더)
  기준이다. 이 PC는 사용자 환경변수가 이미 같은 값이라 동작이 그대로다. Orca 저장소 목록이 없을 때
  `make_intake.py`는 고정 2nd-B 클론 대신 현재 폴더를 보여 준다. `adversarial_eval.py --repo` 기본값은
  현재 폴더다.
- `references/orchestration.md`의 `/qa` 계약 참조를 `<qa-skill-dir>/references/detail.md`로 바꿨다.
  플러그인 경로 감사가 이것을 vibe 자신의 `references/detail.md`로 읽어 미해결로 냈다.

## 2.15.0 - 2026-10-04

- D-74(Simon 결정): 모든 벤더(Claude·Codex·Grok·Antigravity·Grok Bot)를 포함 사용량으로만 판단한다.
  막는 조건은 사용량 근거 없음·오래됨·85% 이상(`INCLUDED_USAGE_CEILING`), rate limit·spend control
  도달(`USAGE_LIMIT_REACHED`, 최상위·이름 붙은 버킷 모두), API 폴백 미차단, 모델 미포함이다.
- 크레딧 잔액·`has_credits`/`unlimited`·초과 사용(`extra_usage_enabled`)·Grok `on_demand_cap`/`prepaid_balance`·
  `paid_credit_fallback_disabled` 증거 부재는 더 이상 경로를 막거나 사용자에게 되묻는 사유가 아니다.
  계획에는 정보로만 남는다. `PAID_CREDIT_EXPOSURE`·`PAID_CREDIT_FALLBACK_UNVERIFIED`·`OVERAGE_UNVERIFIED`·
  `CODEX_PAID_CREDIT_EXPOSURE` 판정을 없앴다.
- Codex·Grok·일반 CLI 실행 어댑터도 같은 기준이다. Codex 어댑터는 실행 직전 계정 재관측에서
  rate limit·spend control 도달을 확인한다(`CODEX_USAGE_LIMIT_REACHED`).
- 포함 사용량을 다 쓰면 기존 구매 크레딧이 빠질 수 있으므로 85% 상한이 그 보호다. 이미지 경로의
  제공자 USD 0 하드캡은 원자적 어댑터 계약이라 유지했다.
- ai-debate는 이미 같은 규칙이라 바꾸지 않았다(좌석 크레딧은 사유 문구에만, 기준 95%).

## 2.14.2 - 2026-10-04

- D-67 읽기 전용 Orca canary 결과를 반영했다. 2026-10-04 13:19~13:27 KST 에 Orca 1.4.218 로
  레인마다 워커 1개를 띄웠다(run `run_92ff481d8b2f`). 두 레인 모두 `launch.requested` 와
  `launch.effective` 가 같았다. `claude-opus-5-5`@high 는 argv `--model claude-opus-5-5 --effort high`,
  세션 기록 model `claude-opus-5-5`, 응답 `claude-opus-5-5 CANARY-OK` 였다. `gpt-6.1-sol`@xhigh 는 argv
  `-m gpt-6.1-sol -c model_reasoning_effort=xhigh`, 세션 기록 `gpt-6.1-sol`/xhigh, 상태줄
  "GPT-6.1-Sol xhigh fast", 응답 `gpt-6 CANARY-OK` 였다(자기보고는 계열명뿐이고 서버측 모델은 따로
  확인하지 못했다). 두 워커는 정지했고 PID 가 사라진 것을 확인했다. 쿼터는 전후 모두 한도 안이었다.
- registry `legacy_lane_migration` 에서 후보가 두 레인인 항목 4개(`claude-opus-5-5`·`claude-opus-5`·
  `gpt-6.1-sol`·`gpt-5.6-sol`)를 `pending-transport-and-canary` 에서 `pending-transport-and-certificate`
  로 바꿨다. `gpt-5.6-terra` 는 후보가 `gpt-6.1-sol` 이지만 상태가 평가 보류
  (`pending-evaluation-not-equivalent-tier`)라 그대로 두었다. `claude-sonnet-5`·`gpt-5.6-luna` 는
  canary 를 하지 않은 후보라 그대로다. 제공사 사실과 `checked_at` 은 바꾸지 않았고
  레지스트리 version 만 2026-10-04.3 이 됐다.
- **여전히 동작 레인이 아니다.** Orca native send 보류, 준비 브리지 미구현, Orca 런치 계정/과금
  인증서 부재(모델 포함, 초과과금 OFF, API 폴백 OFF, Codex 크레딧 폴백 OFF, `request_identity`,
  plan binding)가 그대로다. 라우팅·우선순위·게이트 동작은 바뀌지 않았다.
- `references/orca-workflow.md` 에 canary 에서 관측한 운영 주의 3건을 적었다. Orca 워커는 전권
  모드(Claude `--dangerously-skip-permissions`, Codex 승인·샌드박스 우회)로 떠서 읽기 전용은
  과제문으로만 지켜진다. Codex 워커는 `service_tier="priority"` 를 물려받는다(사용량 배수 미확인).
  실제 과제문은 `worker_done` CLI 호출을 허용해야 한다(금지하면 Task 가 `blocked` 로 남는다).
- `routing.py` 의 두 레인 주석·`ctx` 와 `legacy-routing.md`(`sync_skill_table.py` 로 재생성),
  `model-catalog-map.md`, SKILL.md 의 상태 문구를 고쳤다. `test_model_registry.py` 의 D-67 테스트는
  새 상태, 상태를 바꾼 항목이 정확히 4개라는 것, terra·luna 상태 유지, 대응표 행의 새 상태를 본다.
  오프라인 테스트만 실행했다.

## 2.14.1 - 2026-10-04

- 7일 창이 닫히기 전에 모델 레지스트리를 다시 갱신했다(허브 PROTOCOL §35.8 1단, 승인된 절차 반복).
  레지스트리 출처 28개와 task-fit 출처 9개를 모델 호출 없이 HTTPS 로 다시 읽었고(전부 HTTP 200,
  openai.com Astra 페이지는 브라우저 요청 헤더로 재시도), 로컬 Codex·Grok·agy·Claude CLI 카탈로그와
  메타데이터 전용 `runtime_collect.py`(Codex app-server `model/list`, Grok ACP 과금) 결과와 대조했다.
  프롬프트·Orca 워커는 0회다. 모델 ID·API effort·컨텍스트·가격·장문 구간·은퇴 일자·Daybreak 대상·
  Claude Code 주석이 모두 그대로라 제공사 사실은 바뀌지 않았고, 제거·개명된 모델도 없다.
- `checked_at` 은 실제로 쓴 근거 중 가장 이른 시각인 Grok 모델 캐시 수신 2026-10-04 13:05:20 KST 다.
  그래서 사실은 2026-10-10 21:42:01 KST 대신 2026-10-11 13:05:20 KST 에 `REGISTRY_STALE` 이 된다.
  shadow task-fit 정책은 2026-10-04 13:13:08 ~ 2026-10-11 13:13:08 KST 에 유효하고, 인용 주장과
  순위는 그대로다. 레지스트리 version 은 2026-10-04.2, 정책은 2026-10-04-shadow.1 이다.
- 관측만 기록했다: Claude Code 2.1.289(전 2.1.288). Google "Gemini 4 Argon"(2026-09-30 공지)은
  Fairwind Program 신뢰 사용자 대상 단계 배포라 API ID·문서·가격·agy 이름이 없어 등록하지 않았다.
  레인 라우팅·우선순위·D-67 `legacy_lane_migration` 상태는 바꾸지 않았다(Orca canary 결과는 따로 반영한다).
- `scripts/adversarial_eval.py` 의 `VENDOR_OF` 가 D-67 새 레인 `claude-opus-5-5`(claude)·`gpt-6.1-sol`(codex)을
  옛 이름 옆에 갖는다. 같은 김에 빠져 있던 `routing.LANES` 키 `claude-fable-5-1`·`claude-sonnet-5`(claude)도
  넣었다. 옛 키는 그대로라 기존 평가 원장 행과 동작은 같다. `eval/probes.json` 은 registry 이전 후보가
  레인인 경우 옛 레인 옆에 새 레인을 둔다(`claude-opus-5` 옆 `claude-opus-5-5` 18곳, `gpt-5.6-terra` 옆
  `gpt-6.1-sol` 11곳). 실호출은 여전히 격리돼 있고 dry 경로만 확인했다.
- `test_model_registry.py` 에 두 테스트를 더했다. `routing.LANES` 키가 `VENDOR_OF` 에 없거나 벤더가 다르면,
  그리고 probe 가 레인이 아닌 이름을 쓰거나 이전 후보 레인을 빠뜨리면 실패한다. main 의 옛 파일로 되돌리면
  두 테스트 모두 실패하는 것을 확인했다. 기간 테스트는 2026-10-04 재확인 창을 본다.

## 2.14.0 - 2026-10-04

- 허브 결정 D-67(토론 `dbt-261004-033902`, ADD_ALONGSIDE_KEEP_LEGACY, 4/4,
  심판 확신도 92)에 따라 현행 세대 Orca 레인 두 개를 옛 레인 옆에 추가했다.
  `claude-opus-5-5` 는 flag 레인(정책 high/max, Orca low~max)이고 `gpt-6.1-sol` 은
  flag 레인(정책 high/xhigh, Orca minimal~xhigh)이다. 근거는 Orca 1.4.218 번들의
  검증 코드(claude 미등록 id → low~max, codex 미등록 모델 → xhigh 상한)이며 모델 호출은 0회다.
- 이 두 레인은 **등록만 됐다.** registry `legacy_lane_migration` 상태는
  `pending-transport-and-canary` 이고, 읽기 전용 canary(`launch.requested` ↔
  `launch.effective`)와 Orca 런치 계정/과금 인증서 전까지 동작 레인이 아니다.
  native send 보류와 준비 브리지 미구현도 그대로다.
- 우선순위 목록(A·B·A-verify·C-realtime·C-platform·D)과 `PROCESS_LANES.coding` 의
  `claude-opus-5` 를 `claude-opus-5-5` 로 바꿨다. 옛 opus 레인은 prompt-keyword 라
  guarded Orca 로 실행되지 않아 코딩 1순위와 종합 고정이 실행 경로가 없었다.
- 종합 고정을 `(claude-opus-5, ultracode)` 에서 `(claude-opus-5-5, max)` 로 옮겼다.
  ultracode 는 프롬프트 키워드라 flag 레인이 받을 수 없고, max 는 opus-5-5 의 Orca
  상한이자 허브 핀이다. 코디네이터는 `gpt-6.1-sol` @xhigh 다(종합과 다른 벤더,
  D-28 #8 의 effort 유지, 6.1-sol 의 Orca 상한). C 클래스 2순위도 `gpt-6.1-sol` 이다.
- 옛 키는 지우지 않았다. `ledger.py` 가 `LANES` 에 없는 레인의 원장 행을 거부하므로
  `claude-opus-5`·`gpt-5.6-sol` 등은 원장 호환용으로 남고, `gpt-5.6-sol` 은 C 클래스
  목록 끝의 폴백이다. sol 후속은 `gpt-6.1-sol` 로 통일했다(registry 의 `gpt-6-sol` 표기 정리).
  레지스트리 version 은 2026-10-04.1 이 됐지만 제공사 사실과 `checked_at` 은 그대로다.
- `claude-sonnet-5-5`·`gpt-6-luna`·`gpt-6-sol`·`grok-4.7` 은 레인을 만들지 않았다.
  sonnet-5-5 는 effort 재보정이 필요하고, 6-luna 는 A 클래스 1순위를 바꾸는 별도 결정이며,
  grok 은 Orca 가 모델을 고정하지 못한다. 이들로의 Orca 발주는 여전히
  `ORCA_UNREGISTERED_PROCESS_OR_MODEL` 이다.
- 소수의견 방어 테스트를 추가했다. 모델 포함·초과과금 OFF 증거가 없으면 새 레인도 기존
  flag 레인과 같은 사유(`MODEL_INCLUSION_UNVERIFIED`·`OVERAGE_UNVERIFIED`)로 막히고,
  쿼터 증거가 없으면 `ORCA_G5` 로, 런치 인증서가 없으면 `TRANSPORT_ACCOUNT_UNVERIFIED`
  로 막힌다. `gpt-6.1-sol` @max·ultra 와 `claude-opus-5-5` @ultracode 는
  `ORCA_DISPATCH_UNSUPPORTED` 다. 오프라인 테스트만 실행했다.

## 2.13.1 - 2026-10-03

- Refresh the model registry before its seven-day window closed: all 28
  registry sources and the nine task-fit sources were re-read over HTTPS
  (HTTP 200), and model IDs/efforts were compared with the local Codex, Grok,
  agy and Claude CLI catalogs, without a model call. No provider fact changed:
  IDs, API efforts, context, prices, long-context tiers, retirement dates, the
  Daybreak alias target and the Claude Code notes all match.
- `checked_at` is the earliest evidence timestamp, the Grok models cache fetch
  at 2026-10-03 21:42:01 KST, so the facts stay fresh until
  2026-10-10 21:42:01 KST instead of becoming `REGISTRY_STALE` on
  2026-10-09 00:39:26 KST. The shadow task-fit policy is valid until
  2026-10-10 21:47:06 KST; its cited claims and ranks are unchanged.
- `gpt-6-sol` stays active: OpenAI's model page points to GPT-6.1 Sol as the
  newer Sol model, but its 2026-10-01 deprecation notice names `gpt-6-sol` as a
  replacement, not a deprecated model. `gemini-3.1-pro-preview` stays preview
  with no shutdown date.
- agy 1.2.16 now lists `claude-opus-5-5-*` and `claude-sonnet-5-5-*` (low,
  medium, high) instead of `claude-sonnet-4-6` and `claude-opus-4-6-thinking`.
  The map in `references/model-catalog-map.md` records them as unregistered,
  because the schema binds the antigravity surface to Google.
- Codex 0.160.0 and Claude Code 2.1.288 were observed; their model and effort
  lists are unchanged. Orca lanes are unchanged.

## 2.13.0 - 2026-10-03

- A run that writes code (a node with `writes`, `proc=coding`, a CODE_* task
  type or the `qa` skill) can no longer complete without a pinned QA binding:
  `run_state.py bind-qa` records the QA contract and target once
  (`QA_BINDING_IMMUTABLE`, absolute paths only, `QA_INTENT_CHANGED` when the
  spec digest moves), and `Store.complete` reruns the QA gate before it marks
  the run done (`QA_BINDING_REQUIRED` otherwise). There is no opt-out, so an
  already open coding run also needs `bind-qa`. `check-qa` runs the gate alone.
- `scripts/qa_acceptance.py` executes the qa skill's `qa_gate.py` only when its
  LF-normalized SHA-256 matches the pinned constant; changing `qa_gate.py`
  needs the same constant change here. The complete event payload carries the
  QA report; the database schema is unchanged.
- Pairs with qa 2.1.0 (contract hash, exact revision/environment and evidence
  file hashes, fail-closed on missing, skipped, failed or stale evidence).
  Installed on 2026-10-03 03:43 from `feat/qa-evidence-261003` before it
  reached main; landed on main through PR #96.

## 2.12.43 - 2026-10-02

- Refresh the model registry before its seven-day window closed: every
  official source was re-read over HTTPS and model IDs/efforts were compared
  with the local Codex, Grok, agy and Claude CLI catalogs, without a model call.
  `checked_at` is now the earliest observation, 2026-10-02 00:39:26 KST, so the
  facts stay fresh until 2026-10-09 00:39:26 KST instead of becoming
  `REGISTRY_STALE` on 2026-10-06 04:03 KST.
- Register `grok-4.5` as a legacy entry with low, medium and high only: xAI's
  reasoning guide says it treats `xhigh` as `high`. Label `claude-sonnet-5`
  legacy, as Anthropic does, while it stays active.
- Leave CLI-only names unregistered and map them in
  `references/model-catalog-map.md`: `grok-4.7-build-fast` (2x token rates,
  Cursor/Grok Build only), agy effort-suffixed Gemini names, and Haiku 4.5,
  which has no effort parameter. Requests for them still fail with
  `MODEL_NOT_REGISTERED`.
- Re-read the nine task-fit sources; claims and ranks are unchanged and the
  shadow policy is valid until 2026-10-09 00:42:30 KST.
- Orca lanes are unchanged. Orca dispatch to current-generation models is still
  rejected until a separate lane-migration decision. The advisory table now
  names GPT-6.1 Sol.
- Offline tests cover the refreshed windows, the new and legacy entries, the
  unregistered CLI names, the Grok 1.0.46 listing and the Orca rejection.
- Make the legacy label count in routing. `constrain_runtime` now copies the
  registry's `generation` onto the candidate and drops any runtime claim. The
  planner and the shadow task-fit score put `generation: legacy` after resource
  rank and the 80% quota guard, before quota percentage. Before this,
  candidate-ID order let `grok-4.5` beat an equally ranked `grok-4.7` on a host
  route. Plans without a legacy candidate keep the same routes and digests.
- CI now runs `test_model_registry.py`, where most of the refresh tests live.
- `references/model-catalog-map.md` no longer says every lane migration is
  pending (four are `keep-*`) or that a registered legacy model never routes.

## 2.12.42 - 2026-10-01

- Give each /vibe run its own Gstack state folder with telemetry, update checks
  and onboarding prompts off. `run_state.py gstack-env --run <id>` creates
  `gstack-runs/<sha256 prefix>` beside the run DB without creating the DB or
  touching the personal `~/.gstack`, and prints the env, an `export` line and a
  PowerShell line. Re-entry reads the config like `gstack-config get` (last
  `key:` line, LF-split lines only, quotes kept, exact `off`/`false`) and fails
  closed otherwise.
- Plans mark Gstack bin tool handoffs when any argv element names a
  `skills/gstack/bin/` script, and Gstack-skill host/Orca nodes. Inventory flags
  a skill `gstack: true` when its SKILL.md bytes (or a shadowed alternative's)
  reference `skills/gstack/bin/` or `~/.gstack`/`$HOME/.gstack`, which catches
  plugin-packaged Gstack skills; the flag stays out of `inventory_digest`.
- The brief names `<vibe skill folder>` instead of an absolute path, so Orca Task
  specs do not depend on the install path. `refresh` rejects a changed Task spec
  on a bound, unfinished Orca node with `TASK_SPEC_CHANGED`. Finalize drafted
  preparations before upgrading; cancel and re-plan registered runs whose Task
  spec changed.
- Isolation is instruction-level: nothing reads `gstack_isolation` at runtime,
  Orca is best-effort, and Gstack-derived skills and some bin scripts still use
  `~/.gstack`/`$HOME` directly (see the orchestration reference).
- Require a PROTOCOL §35 decision record to come from `/ai-debate` >= 0.2.0 with
  all four vendor seats; the five-node debate graph is an execution contract only.
- Offline tests only. No Gstack, model, Orca worker or Bot call was made, and
  `gstack-runs` folders are not cleaned up automatically.

## 2.12.18 - 2026-09-30

- Bind Grok CLI and Grok Bot quota evidence to their distinct surface,
  transport and account, and require a freshly observed state. A reset timestamp
  or the other xAI path's quota cannot reopen a held route. Offline tests cover
  wrong surface, transport, account, missing evidence and unobserved reset.
- Align the `model-router` image-generation contract and Bot fixture with the
  already enforced planner gates. This is source-only: no provider generation,
  Relay delivery, user installation or subscription billing proof is claimed.

## 2.12.8 - 2026-09-30

- Enforce the existing writing-review rule for typed `WRITING` outputs even
  when they do not edit files. Require an independent LLM reviewer in the same
  plan and hold downstream consumers until it passes on either host. Offline
  tests cover the previously ready unreviewed path and reviewed recovery;
  this does not establish live Claude/Codex behavior or permit paid calls.

## 2.12.5 - 2026-09-29

- Admit locally measured Antigravity CLI 1.2.13 for metadata-only `/usage`:
  `/help` and `/usage` both exited successfully with zero turns and zero tokens.
  Unknown versions still stop before the slash command; this does not verify
  account identity, subscription billing, model inclusion or generation.

## 2.12.4 - 2026-09-29

- Clarify that disabling auto-reload is not proof of disabled extra-credit
  consumption for Codex or Grok. Require account/transport-specific overage
  evidence for Claude, Codex, Antigravity, Grok and Grok Bot before treating
  subscription usage as zero additional spend. No payment setting is changed.

## 2.12.3 - 2026-09-29

- Bind default catalog discovery in a Codex compatibility overlay to both
  the original bundle and its exact manual-only `zoom-out` projection.
- Reject altered overlay bytes or forged projection receipts without falling
  back to a different skill root. This is offline discovery validation, not
  host installation or model-routing certification.

## 2.12.2 - 2026-09-28

- Fail closed when legacy plan quota checks are omitted; preserve quarantine of live preflight paths.

## 2.12.1 - 2026-09-28

- Recheck current GPT, Claude, Gemini and Grok provider facts on 2026-09-28
  and refresh the seven-day model-registry evidence window. Public model
  support still does not establish subscription access or permit API billing.
- Explicitly warn that non-interactive Claude Fable can charge usage credits
  without a consent prompt; keep exact-model inclusion and overage gates.

## 2.12.0 - 2026-09-28

- Block pinned Gstack design API-key setup, generation and checks under subscription-only USD 0; require transitive local-command cost evidence.

## 2.11.13 - 2026-09-27

- Make Play Console and other GUI requests discover the `/vibe` coordinator
  even without a slash invocation. Check authorized CLI/API/MCP first and name
  only the actual `vibe-bot` adapter for GUI-only steps.
- Add a natural-language GUI routing evaluation and a description regression
  after a tool-less Claude subscription probe invented a nonexistent specialist.
  This metadata change is not a measured improvement in live selection accuracy.
- Add the exact skill-name question as a second evaluation. A follow-up
  isolated probe with `Skill` available selected the real `/vibe` on both the
  old and revised metadata. The tool-less probe disabled automatic skill use;
  it cannot establish a regression or a metadata-driven improvement.

## 2.11.12 - 2026-09-27

- Admit only locally measured Antigravity CLI 1.2.12 for zero-turn, zero-token
  `/usage` metadata collection. Keep account, model and billing verification
  unavailable; the observed quota buckets do not authorize generation.
- Record the installed CLI's rejection of `agy models --output-format json`;
  do not infer executable model routes from the text-only listing.

## 2.8.0 - 2026-09-23

- Add durable local run/account reservations and dispatch intents in one SQLite
  transaction; keep the authorized grant immutable and default to USD 0.
- Prevent repeated claim sends and unsafe retries after uncertain acceptance;
  require original-job lookup, terminal proof, cost settlement and fresh plans.
- Separate execution success, acceptance/rejection and actual-cost evidence.
  Preserve unknown cost and observed overruns; never release them on timeout.
- Add crash, concurrent-process, local CLI lifecycle and sensitive-payload
  regression tests. Strict embedded JSON parsing rejects duplicate keys and
  non-finite values; exact nanoUSD conversion never rounds approval caps up.
- Document trusted-coordinator and single-local-DB boundaries. No provider
  generation adapter, live five-surface E2E, installation or main promotion is
  implied by these state tests.

## 2.7.0 - 2026-09-23

- Add a central model/effort registry with separate provider and transport facts;
  reject stale alias/access evidence again when work becomes ready.
- Collect explicit one-shot Codex, Claude, Grok and Antigravity CLI metadata.
  Preserve observed quota buckets, credit fields and opaque account references.
- Keep unknown billing, missing identity and unverified generation unavailable;
  do not equate subscription usage or metadata success with zero-cost execution.
- Bound probe I/O and lifetime; contain owned Windows process trees before
  launch and reject server-initiated actions or unknown Antigravity contracts.
- Add offline collector regression tests. Actual metadata observations are not
  five-surface task E2E, cost authorization or deployment-parity evidence.
- Leave legacy Orca defaults unchanged. Persistent execution/budget state,
  all-consumer migration and validated installation remain separate work.

## 2.6.0 - 2026-09-23

- Introduce the umbrella skill entry point, discovered skill composition,
  five execution surfaces, dependency preflight and total-run cost bounds.
- Integrate the vibe-bot handoff and result-verification contract.
