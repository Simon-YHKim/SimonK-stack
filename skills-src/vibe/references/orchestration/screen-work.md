# Orchestration contract: screen work and the Bot

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Screen steps under /vibe

Screen work follows Simon's D-143 order, observed by `scripts/collect_gui_tools.py` (`--codex-computer-use` adds the Terra
lane): GPT dots for a public or connected-app screen (a card Simon pastes; the step waits on Simon), local Playwright headless,
GPT-6.1 Terra @medium through Codex Computer Use (attended, once), then this session's Computer Use on Opus 5.6 or 5.5
at medium or above (D-150, D-153). Grok
Bot runs only when Simon names it. Login and payment never run on this PC; confirm each submit/publish/delete/settings
change with Simon. See [screen work order](#screen-work-order-d-129-d-143).

## Bot steps under /vibe

Read the discovered vibe-bot SKILL.md for its draft, immutable `bot_delivery` descriptor and fresh
delivery/account/Relay certificate. Keep the current run, whole-plan reservation and shared Store. No authorized
CLI/API/MCP alternative may be available; execution needs an observed active exact roster entry. The planner accepts
only the exact live status `active`; a roster snapshot description beginning with "active - reported" is not live
availability. Use the current Bot organization reference: all new deliveries/results use Relay, while the selected
specialist remains bound in the plan. Team requests go through Relay; historical specialist runs retain their original
adapter. Draft privately while delivery is blocked. Drafting, pasting into chat and publishing to a watched bus are
different effects; only drafting is local-only. Never use the builder's retired hub/webhook/github/--send paths or
manually preclaim. The central adapter owns claim and publication together:
```text
python -B "<skill>/scripts/execute_bot.py" dispatch --plan plan.json --node screen --db shared-runs.sqlite3 --certificate bot-evidence.json
python -B "<skill>/scripts/execute_bot.py" reconcile --plan plan.json --node screen --db shared-runs.sqlite3
python -B "<skill>/scripts/execute_bot.py" check-result --plan plan.json --node screen --db shared-runs.sqlite3 --evidence screens.json
```
Reentry is lookup-only, never a new nonce or resend. Exact publication remains waiting_external with unknown cost; it
does not prove Bot acceptance. The legacy `orchestrate.py verify-bot` and builder `--verify/--collect` do not bind the
Store, plan or pinned helper and must not replace `check-result` for this workflow. `check-result`'s
result_checks_passed is structural evidence only: inspect actual screenshots and task criteria, establish terminal and
cost evidence, then observe/settle/verify through the Store. Required reviews still apply. No automatic completion,
login/payment/Submit authorization, settlement or provider-model selection.


For an authorized ongoing Bot collaboration, follow the discovered vibe-bot skill's Relay handshake reference for
saved-state watching, timely replies, duplicate-write checks and `교훈` results; existing approval gates still apply.

## Guarded Bot adapter

`execute_bot.py` consumes the registered GUI plan and shared Store. The discovered
vibe-bot SKILL.md owns the exact `bot_delivery` descriptor and certificate schema;
read it rather than reconstructing these from legacy examples. A private draft
may precede account/approval evidence, but publication may not. Include all Bot,
Relay, attempt and review costs in the whole-plan reservation. This adapter requires
Bot and Relay account_ref to match; separate-account Relay is unsupported.

Only a fresh internal claim can publish. Immutable draft/helper/roster pins and
delivery authority are rechecked before metadata-first, no-replace `.md`-last
publication. This makes local files visible to a consumer; it does not prove
actual Relay/Bot acceptance. The real consumer's staging/marker behavior must
be verified separately. Reentry reconciles the same intent without another send,
even when a marker or result is missing. Unknown cost keeps the reservation.

Use `execute_bot.py check-result --plan ... --node ... --db ... --evidence ...`
for exact first-line nonce and bound publication checks, pinned builder console
checks and bounded image evidence. `result_checks_passed` is not Store verified
success. Inspect the actual pixels and task criteria; obtain matching terminal
and cost evidence before Store observe/settle/verify and required reviews.
The adapter never automatically accepts, settles, retries, stops or completes.
Reconcile/check-result may bind and observe unknown state in the existing Store;
they are not read-only queries. Inspect the JSON status even when exit code is 0.

Legacy `orchestrate.py verify-bot` and builder `--verify/--collect` remain separate
unbound helpers; they do not check the registered plan/Store/pinned helper. Do not
use their exit codes as completion or as a substitute for this adapter. No helper
result, historical pilot or manual paste grants permission to bypass a delivery
hold. Source fixtures are not account, generation, OS-isolation or installation proof.

## Screen work order (D-129, D-143)

D-129 (Simon, 2026-11-16) let the host's own GUI tools take screen work when Grok Bot cannot. D-143 (Simon,
2026-12-13) set the order. Grok Bot runs only when the step sets `use_bot: true` (Simon named it); otherwise
`pick_local_gui` looks at `runtime.gui_tools` in table order:

| Rank | Tool (`transport`) | Who runs it | Handoff |
| --- | --- | --- | --- |
| 0 | `dots` | Simon, in ChatGPT dots on its own cloud computer | `kind: dots-card` |
| 1 | `playwright` | this host, headless and isolated | `kind: host-gui` |
| 2 | `codex-computer-use` | GPT-6.1 Terra @medium through Codex Computer Use on this PC (D-150) | `kind: codex-computer-use` |
| 3 | `computer-use` | this Claude session on Opus 5.6 or 5.5 at medium or above (D-150, D-153) | `kind: host-gui` |

Without a usable table the D-129 order applies in `situational` mode (`playwright`, `claude-in-chrome`,
`computer-use`); dots and Terra need the table.

**dots (rank 0).** ChatGPT's always-on agent works on its own cloud computer (OpenAI, 2026-09-29; on Plus from
2026-12-02). There is no local CLI or API for it, so the planner writes a card instead of dispatching: purpose, the
screen (marked unverified, since nothing was opened at plan time), one action for Simon, the text to paste, the
success signal and what to report if it fails. The handoff says `executed_by: simon` and
`status_on_dispatch: waiting_external`; record the step as waiting on Simon, never as executed. The route's billing is
`mode: owner-run` at $0 reserved. dots gets only what it can finish on its own computer: the node's `screen_scope`
must be `public-web` or `connected-app` (an app connected to Simon's ChatGPT). Without `screen_scope`, an `http(s)`
target on a public host is `public-web` and anything else (a desktop app, localhost, a private address, a file) is
`local`, which goes to rank 1. The card carries no passwords, codes, payment details or private files, and dots asks
Simon before each login, payment, submit, publish, delete or settings change (`confirm_each`).

**Terra (rank 2).** Codex CLI 0.177.4 lists `computer_use` as a stable feature, and the Codex desktop app registers
the bundled `computer-use@openai-bundled` plugin and a `node_repl` MCP server that talks to the app over a named pipe.
`collect_gui_tools.py --codex-computer-use` checks that chain read-only: `codex features list`, those keys in
`~/.codex/config.toml` (never `auth.json`), that the pipe exists (the app is running), that the configured `node.exe`
exists, and the Codex account's model list and usage through the app-server (no model turn). The handoff is one
attended `codex exec ... --enable computer_use -m gpt-6.1-terra -c model_reasoning_effort="medium" -` that keeps the
user config (Computer Use lives there, so `--ignore-user-config` would remove it) but adds `--ignore-rules`, so
approved command prefixes (local paths) stay out of the prompt. Computer Use sends real input:
Simon stays at the PC, prefer the second monitor, stop on Esc, and do not let it drive the ChatGPT or Codex apps.
The handoff says `verified_end_to_end: false`: the read-only probe proves the parts are present, not that a
`codex exec` session drives them.

**Opus (rank 3).** The Claude session's own Computer Use, paid by its `transport: host` candidate, which must be
`claude-opus-5-5` at `effective_effort` medium or above on this `host_ref` (`GUI_HOST_MODEL_NOT_RANKED` otherwise;
D-150 ranks medium, and the session cannot lower its own effort, so a higher setting runs as it is). A Codex
session's own Computer Use is the Terra lane, so `computer-use` on a Codex host is `GUI_TOOL_HOST_UNSUPPORTED`; this
replaces the D-131/D-142 Astra seat. The route names the Opus seat (`model`, `requested_effort`).

The local routes use the host's surface and vendor and carry the paying candidate's billing and quota, so readiness
and the Store treat them like any other route. The host performs the step with its own tools; nothing is dispatched.

| Gate (`assess_gui_tool`) | Rejection |
| --- | --- |
| tool is a known screen tool, `available`, fresh `observed_at` with evidence | `GUI_TOOL_UNSUPPORTED`, `GUI_TOOL_UNAVAILABLE`, `GUI_TOOL_STALE` |
| `host_ref` equals the runtime `host_ref`; `host_surface` is claude/codex (Chrome and Computer Use: claude) | `GUI_TOOL_HOST_MISMATCH`, `GUI_TOOL_HOST_UNSUPPORTED` |
| dots: Simon at this session (`interactive`), a `public-web` or `connected-app` screen, a producer other than OpenAI | `GUI_DOTS_NEEDS_SIMON`, `GUI_DOTS_SCOPE_LOCAL`, `SAME_VENDOR_REVIEW` |
| Terra: every probe fact true; `gpt-6.1-terra` with `medium` in the Codex model list; ChatGPT subscription with no API fallback, no reached limit, fresh `codex-computer-use` usage under 85% on the same account | `GUI_CODEX_COMPUTER_USE_UNREACHABLE`, `GUI_CODEX_TERRA_UNVERIFIED`, `GUI_CODEX_SUBSCRIPTION_UNVERIFIED`, `GUI_USAGE_LIMIT_REACHED`, `GUI_CODEX_QUOTA_UNVERIFIED` |
| a node pinned to a `surface` stays on it | `SURFACE_MISMATCH` |
| a verifier (`verify_of`) never shares the producer's vendor | `SAME_VENDOR_REVIEW` |
| node `screen_actions` has no `login` or `payment` (the host never types credentials or payment details) | `GUI_ACTION_NEEDS_BOT` |
| Playwright: headless and isolated, pointer-lock guard present, node not `signed_in` | `GUI_PLAYWRIGHT_NOT_HEADLESS_ISOLATED`, `GUI_POINTER_LOCK_UNGUARDED`, `GUI_NEEDS_SIGNED_IN_BROWSER` |
| Chrome and Computer Use: `interactive` (Simon at this session) | `GUI_REQUIRES_INTERACTIVE_HOST` |
| the host session's own `transport: host` candidate (same surface and `host_ref`; for Computer Use, Opus 5.6 or 5.5 at medium or above) passes `assess_candidate` for the node, capability and effort aside: availability, registry deadlines, verified billing that includes its exact model, usage under 85% (D-74), the node's quality floor, its surface pin and reviewer vendor, at $0; the route copies its `billing`, `quota` and `valid_until` | `GUI_HOST_USAGE_UNVERIFIED`, `GUI_HOST_QUALITY_FLOOR`, `GUI_HOST_MODEL_NOT_RANKED` |

Node fields: `screen_actions` (distinct values from read, input, submit, publish, delete, settings, login, payment;
default `["read"]`), `signed_in` (boolean, default false) and `screen_scope` (`public-web`, `connected-app` or
`local`; inferred from `target` when absent). Submit, publish, delete and settings land in
`confirm_each`: ask Simon before each one. With no usable table the same local order applies in `situational` mode.

`scripts/collect_gui_tools.py` builds the entries. It reads only `mcpServers.playwright` in `~/.claude.json`, the
config file that entry names and the Playwright browser folder, so Playwright is verified for a Claude host only (a Codex
host reports it unverified); Chrome and Computer Use are host-attested flags. The dots entry is always listed and
needs `--interactive`; `--codex-computer-use` adds the Terra entry with its probe facts and, when a part is missing,
a note naming it.
`--install` writes the pointer-lock guard (`~/.claude/playwright-pointer-guard.js`, a headless pointer lock once
trapped the real cursor), adds it to `browser.initScript` after backing the config up, and installs Chromium with
`npx -y playwright install chromium` when none is present. It never registers an MCP server or changes its version;
an unpinned `@playwright/mcp@latest` is reported in `notes`.
