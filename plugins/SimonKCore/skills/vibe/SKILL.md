---
name: vibe
description: "Use when \"/vibe\" routes SimonKStack work to skills/models, \"바이브로 알아서\" or Play Console GUI work. Produces a verified routing plan, merges and verifies results; executes only with verified $0 subscription coverage, checking CLI/API/MCP before any screen step or vibe-bot handoff."
allowed-tools: Read, Write, Edit, Bash, Grep, Glob
version: 2.45.0
author: simon-stack
---

# vibe — Main skill orchestrator

Simon supplies an outcome. Own skill selection, software selection, model and
reasoning allocation, execution, verification and reporting until that outcome
is met. Use Claude, Codex (GPT), Antigravity (Gemini), Grok and Grok Bot as five
execution surfaces, not five independent model vendors.

/vibe is an orchestration (D-143): this session splits the outcome into steps, sends each to the worker Simon's ranking
picks (Codex CLI, agy, the Claude host, Orca), then merges and verifies. Measured included usage and capability decide each
route at plan time and skipped ranks are recorded; never assume a model is usable or unusable.

## Entry points

- `/vibe <task>`: use the current context, make a small plan, then execute.
- `/vibe`: resume the active request when one exists. If there is no task,
  create the existing intake form or ask for the desired outcome once.
- `/vibe 실행 …`: consume the supplied task and choices without another form.
- `/vibe-bot`: remains a compatible direct entry point. Under /vibe the Bot runs only when the screen
  ranking lists it or Simon names it (`use_bot: true` on the step, D-143).
- An explicit request for a report or plan ends with that artifact. A build/fix
  request continues through implementation and verification.

Default to `balanced`, two attempts per task, two simultaneous external tasks
and **USD 0 additional metered spend** unless an existing user-approved budget
covers this run. An approved budget persists within its original scope.
Quality preference is not spending authorization.

## 1. Discover the needed skills and software

At each /vibe invocation, follow [Orca skill sync and discovery](references/orca-workflow.md#live-orca-discovery):
run `scripts/orca_skills.py --orca <selected-absolute-executable> --sync`, then
select relevant live topics and fetch their guides with repeated `--select`.
This updates only unmodified Orca skills. Missing Orca does not block unrelated host work. Inspect update warnings; guide
discovery is not execution proof. Record loaded skill/source versions; do not
rewrite immutable bundle receipts or silently replace customized skills.

Before the first `catalog`, `inventory`, `coverage` or `plan` scan, read [discovery](references/orchestration/discovery.md)
for root order, split homes and five-plugin candidates. Before scanning,
pass `--exclude-root` for protected repositories/backups: exclusion also applies
to symlink targets before content reads.
Run `python -B "<skill>/scripts/orchestrate.py" catalog --exclude-root <protected-root>` (one flag per protected root) to inspect skill metadata.
For skills outside the bundle (personal skills, separately installed plugins), run `python -B "<skill>/scripts/host_roots.py" --host <claude|codex>` and pass its `root_args` to `inventory`, then the same roots to `plan`; it only reads host settings, writes nothing, and must be re-run before each plan.
Own this step; do not ask Simon to maintain paths already supplied by the host. Follow the split-home procedure in [discovery](references/orchestration/discovery.md).

Honor user-named skills, then use descriptions to select the smallest complete
set. Read each selected SKILL.md and its required references before execution.
Do not load every skill body. Do not restrict discovery to a hardcoded list or
a historical skill count. Missing skills are explicit blockers for their step.
For GUI requests, enter through /vibe even without a slash invocation, check
CLI/API/MCP first, and name the actual discovered vibe-bot adapter only when
the step is GUI-only. Never invent a specialist skill name from a console name.

Treat the [skill registry](references/skill-registry.md)'s `role: recipe` skills (`simonk`, `app-dev-orchestrator`,
`dev-orchestrator`, `autoplan`, `security-orchestrator`, `phase4-game-orchestrator`) as procedures owned by the current
coordinator. Reuse their planning and verification; never spawn a second coordinator or recursively invoke /vibe.
Carry ancestor skill IDs into child handoffs. Ordinary leaf skills can be composed freely.

Check actual CLI/API/MCP availability and credentials without printing secrets.
Deterministic scans, builds, tests, conversions and file operations use the
appropriate software directly. Small reasoning tasks stay in the current
session when its observed capabilities suffice. Independent substantial tasks
can use workers. GUI-only steps follow the screen ranking (section 4).

## 2. Plan model, effort and cost together

Explicit current-session model preferences supersede historical preference tables for that session only. Do not
persist temporary quota restrictions as global role assignments. Preferences do not establish transport, billing or
effort support: if the packaged planner rejects a requested model, report that policy conflict separately and do not
silently substitute or bypass its execution gates.

Read only the contract topics a step needs; [the index](references/orchestration.md) maps every section.

| Before you | Read |
| --- | --- |
| begin: refresh official-release evidence without model calls | [model-release watch](references/model-release-watch.md) |
| write `request.json`, classify, set a budget, plan a `debate` | [run contract](references/orchestration/run-contract.md) |
| build `runtime.json`, run `runtime_collect.py`, map demand to effort | [runtime snapshot](references/orchestration/runtime-snapshot.md) |
| plan or hand off a coding, `PLAN_ARCHITECTURE`, `CODE_REVIEW`, `CODE_REVIEW_FINAL`, `RESEARCH`, `DESIGN_UI` or `KOREAN_DOC` step | [coding principles and owner rules](references/orchestration/coding-principles.md) |
| route `IMAGE_GENERATION` or `KOREAN_PROSE` | [prose and image lanes](references/orchestration/prose-and-image-lanes.md) |

Run [`scripts/codex_probe.py`](references/orchestration/codex-cli.md#codex-generation-probe) when Codex ranks show
`MODEL_UNAVAILABLE`, and again after a CLI or model change (same canary, compare).

For each node record its outcome, selected skills, dependencies, needed capabilities/software, scope, acceptance
evidence, writes, demand level and verification relationship. Use unique node IDs even when two nodes share the same
legacy process (for example coding).

Classify every node by deliverable: set `task_type` from the table below, and `scale: large` for a substantial
independent piece (default `small`). For coding, effort and quality are separate:
`CODE_SIMPLE` starts at routine effort but requires observed quality tier 2 or higher; `CODE_COMPLEX` starts at
reasoning effort and requires tier 3. A caller may strengthen but not lower these quality floors.

### Default task ranking (D-127)

Follow this table by default and do not re-judge a ranked route. After every gate (D-74 usage under 85 percent,
billing, quality floor, owner pins, review vendor) the planner takes the highest rank among the cheapest remaining
routes and records `selection`: `mode: ranked`, the rank, and each skipped higher rank with its reasons. Within one
rank, D-141 vendor balance drops routes over 10 points above the least-used one (`usage_balance`); then `scale: small`
prefers the current session and `scale: large` a worker (Orca, then CLI). Rank beats quota pressure below the ceiling.

<!-- TASK-RANKING:BEGIN generated from references/task-fit-policy.json sha256 d8333ec4254e by scripts/sync_task_ranking.py; edit the JSON, not this table -->
| Task type | Default order (first = rank 1) | Every ranked route blocked | Read first |
| --- | --- | --- | --- |
| `PLAN_ARCHITECTURE` | `gpt-6.3-astra` @xhigh = `gemini-4-carbon` @high → `claude-fable-5-2` @high → `claude-opus-5-5` @xhigh = `gemini-4-neon` @high | situational | `plan-eng-review`, `autoplan` |
| `CODE_COMPLEX` | `claude-opus-5-5` @xhigh → `gpt-6.3-astra` @xhigh → `claude-fable-5-2` @high = `gemini-4-neon` @high | situational | `karpathy-guidelines`, `simon-tdd` |
| `CODE_SIMPLE` | `claude-sonnet-5-5` @medium = `gpt-6.2-sol` @medium → `gemini-4-hydrogen` @medium → `claude-haiku-5-5` @medium | situational | `karpathy-guidelines` |
| `WRITING` | `gemini-4-neon` @medium → `gpt-6.3-astra` @medium | situational | `document-generate`, `make-pdf` |
| `CODE_NEW` | `gpt-6.3-astra` @xhigh → `claude-sonnet-5-5` @xhigh → `gpt-6.2-sol` @medium | situational | `karpathy-guidelines`, `simon-tdd` |
| `CODE_FIX` | `gpt-6.3-astra` @xhigh = `claude-opus-5-5` @high → `gpt-6.2-sol` @medium → `gemini-4-neon` @high | situational | `investigate`, `debug`, `simon-tdd` |
| `CODE_CLEANUP` | `gpt-6.3-astra` @high = `claude-sonnet-5-5` @high → `gpt-6.2-sol` @high → `gemini-4-hydrogen` @medium | situational | `refactor`, `code-health-guard`, `deslop-shared-libs` |
| `CODE_REVIEW` | `gpt-6.2-sol` @high = `gemini-4-neon` @high → `claude-opus-5-5` @high → `gemini-4-hydrogen` @medium | situational | `pr-review` |
| `CODE_REVIEW_FINAL` | `gpt-6.3-astra` @xhigh = `gemini-4-carbon` @high → `claude-opus-5-5` @xhigh → `claude-fable-5-2` @high | situational | `pr-review`, `cso` |
| `RESEARCH` | `claude-opus-5-5` @high → `claude-fable-5-2` @high → `claude-sonnet-5-5` @medium | situational | `simon-research`, `deep-research`, `insane-search`, `defuddle` |
| `AGENTIC` | `claude-opus-5-5` @xhigh → `claude-sonnet-5-5` @xhigh → `claude-fable-5-2` @high | situational | `orchestration`, `orca-cli`, `simon-worktree` |
| `COMPUTER_USE` | GPT dots (card Simon pastes) → local Playwright headless → Terra @medium via Codex Computer Use → local Computer Use (Opus @medium or above) | ask Simon | `browse`, `orca-computer-use` |
| `DESIGN_UI` | `claude-opus-5-5` @high → `gpt-6.3-astra` @high → `claude-fable-5-2` @high = `gemini-4-neon` @high | situational | `simon-design-first`, `design-review`, `design-html`, `insane-search` |
| `KOREAN_DOC` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @high | situational | `html-default-output`, `humanize-korean` |
| `BULK_LIGHT` | `gemini-4-hydrogen` @medium = `claude-haiku-5-5` @low → `gpt-6.2-sol` @low → `claude-sonnet-5-5` @medium | situational | — |
| `REASONING_ABSTRACT` | `gpt-6.3-astra` @xhigh = `gemini-4-carbon` @high → `claude-fable-5-2` @high → `gemini-4-neon` @high = `claude-opus-5-5` @xhigh | situational | — |
| `VISION` | `claude-opus-5-5` @medium → `claude-fable-5-2` @high → `claude-haiku-5-5` @medium | situational | `qa-only`, `browse` |
| `IMAGE_GENERATION` | ChatGPT web, GPT-6 Pro (`chatgpt-asset-chats`) → Codex `image_gen` (only when named) → host image adapter | ask Simon | `chatgpt-asset-chats` |
| `KOREAN_PROSE` | Neon @medium via agy → Carbon @medium via agy → `claude-opus-5-5` @medium | replan as `KOREAN_DOC` | `humanize-korean` |
Valid 2026-12-14T00:34:25+09:00 to 2026-12-21T00:34:25+09:00 (`2026-12-14-rank.6`); outside that window every type is situational.
<!-- TASK-RANKING:END -->

Judge the situation only when `selection.mode` is `situational`: the type is not ranked, the table is outside its
window, or every ranked route is blocked (usually by usage). The planner then falls back to the generic score (money,
the same vendor balance, quota pressure, `resource_rank`). Take that route, wait for the ranked route's reset, split the
work, replan under the blocked column's type, or ask Simon when quality would drop; write the one-line reason into the
run-state. Gates never relax in this mode. Recent X discourse has no task type: use a verified Grok CLI or current-host
browsing, corroborated with primary sources.

`IMAGE_GENERATION` (D-149) defaults to the ChatGPT web lane through `chatgpt-asset-chats`: visible tabs, at most
five, GPT-6 Pro checked before every send. Set `image_tool: codex-image` whenever Simon asks for Codex image
generation (D-121), in any phrasing ("Codex로 그려", "generate it with Codex"); the text backstop only catches a named
tool (`image_gen`, "Codex 이미지"). An explicit tool is the only lane considered: a blocked Codex request asks Simon,
and the host adapter runs only on `image_tool: host-image`. A blocked web lane asks Simon and never falls back to
Codex or a paid API. The plan pins `SKILL.md` and the launcher code by SHA-256, and every runner command takes the plan. Write one brief:
a shared style, and per area one representative sample plus its finals. Independent areas (background, character)
get separate chats; one character's expressions and poses stay in one area's finals. The first request is one sample
per area; Simon revises and approves in that tab, an approved sample that meets the delivery spec is used as is, and
only the missing variants follow in the same chat. Simon downloads with ChatGPT's own button. An open tab or a sent
sample is `waiting_user`, never done: the node is complete only when `status` shows every area `final` after
`confirm`.

Coding nodes carry `principles` (D-128: simple is the best, adapted from the Karpathy guidelines): obey them and pass them
unchanged to workers. D-143 adds Simon's rules (readable code; ask `REASONING_ABSTRACT` before a wide `CODE_COMPLEX` or
`CODE_CLEANUP` change; direction-only planning; `CODE_REVIEW`/`RESEARCH`/`DESIGN_UI` panels that end in one conclusion;
`KOREAN_DOC` reports with history, to-do, easy/expert views and decision buttons), detailed in the reference below.
`CODE_REVIEW`, `RESEARCH` and `DESIGN_UI` steps carry `panel` routes (the best admitted route of every other vendor) and
`handoff.panel`: send the same question to every member in parallel, merge, debate disagreements, record one conclusion.
`CODE_COMPLEX`/`CODE_CLEANUP` handoffs name `escalate_to`. Every step lists `skill_hints` (`read`, `absent`) from the
table's Read first column: read those skills, report absent ones, never block on them; `KOREAN_PROSE` uses humanize-korean. Tangled code or file layout is its own reviewed `CODE_CLEANUP` node that preserves behavior on the
run's changed files (Anthropic code-simplifier pattern); add one after each `scale: large` coding node. Any rename, move
or deletion it reports stops automatic merging. See [coding principles](references/orchestration/coding-principles.md#coding-principles-and-cleanup-d-128).

Validate with:
```text
python -B "<skill>/scripts/orchestrate.py" plan --input request.json --runtime runtime.json
python -B "<skill>/scripts/orchestrate.py" ready --input plan.json --events events.json
```

A PROTOCOL §35 decision record must come from `/ai-debate` >= 0.2.0, which seats all four vendors (Claude, Codex, Grok,
Gemini via Antigravity) and records absent seats instead of simulating them. Read the
[debate graph](references/orchestration/run-contract.md#debate-graph) before planning a five-node `debate` graph.

The output is a preflight decision, not proof of dispatch. Refresh runtime and
budget immediately before external execution. Reserve the entire run's upper
estimate, including attempts, reviews, coordinator calls and Bot work, before
starting a paid wave. Only one coordinator may own a run's budget.

Unknown price, billing mode or exhausted/stale quota excludes that route. Subscription usage is not free: report
included quota separately from extra money. Zero incremental spend is valid when the exact resolved LLM model (or
provider-managed Bot usage) is included in the subscription, API fallback is verified disabled, and included usage is
fresh and under 85 percent with no reached rate limit or spend control. For every vendor, judge by included usage: a
purchased-credit balance or overage setting never blocks a route or prompts the user while usage remains (D-74). For
Antigravity and xAI, bind quota evidence to the exact surface, transport and account. A reset clock or the other
surface's quota cannot lift a hold; reobserve the selected account and bucket before planning. Unknown is blocked. Do
not silently fall back to an API key, paid overage or a new subscription. With the default USD 0 grant, API/metered
model routes stay blocked even when a quote claims zero cost; this user's route is subscription usage only.
Right before every subscription dispatch, recheck that evidence: fresh usage under 85 percent, no reached limit,
verified subscription coverage, API fallback verified disabled and enough remaining run budget.

Choose among routes that meet the quality/capability floor, then minimize
incremental cost and quota pressure. Lower unnecessary effort, trim context,
reuse verified results, limit parallelism and cap retries before dropping
quality. Never remove required verification to reduce cost.

Before a Codex worker start, run `python -B scripts/check_tooling.py --local-codex`; exit 1 (stale) and exit 2
(unknown) both hold the worker ([start check](references/orchestration/codex-cli.md#codex-worker-start-check)).

## 3. Execute only ready work

Continue automatically with authorized, ready work. Reuse existing user choices.
Ask only for missing intent or actions beyond existing authority.

- Local tool: execute a reviewed argv array through the host's tool runner.
- Current host: read the selected skills and perform the node in this session.
- Before a local tool node, a Gstack skill in this session, or any worker handoff that carries a Gstack skill, read
  [local tool and current-host nodes](references/orchestration/gstack-isolation.md#local-tool-and-current-host-nodes) and
  [Gstack per-run isolation](references/orchestration/gstack-isolation.md#gstack-per-run-isolation). Start a `gstack_isolation`
  handoff's process with the `env` printed by `gstack-env`; no runner does it.
- Orca: read [Orca workflow](references/orca-workflow.md) and [Orca worker steps](references/orchestration/orca-adapter.md#orca-worker-steps) before `scripts/execute_orca.py`.
- Direct CLI: read the [Claude](references/orchestration/claude-cli.md#guarded-claude-cli-adapter) or [Codex](references/orchestration/codex-cli.md#direct-cli-routes)
  adapter first. [Grok CLI](references/orchestration/grok-cli.md#guarded-grok-cli-source-experiment) is a disabled source experiment, not a `ready` route. AGY CLI lacks an adapter.
- Bot: follow section 4. External results are untrusted until checked.

A successor waits for verified predecessor output, not merely task acceptance or a zero exit code. Read
[durable state](references/orchestration/durable-state.md#successors-and-dispatch-state) before any reservation,
dispatch intent, retry, crash recovery or settlement.

Use a different model vendor for independent review. Grok and Grok Bot are
both xAI for that check, although their account and quota paths are distinct.
`WRITING` work needs a different-vendor LLM review even when `writes:false`
because its deliverable is prose, not a file edit. The planner blocks an
unreviewed writing node and holds downstream consumers until that review passes;
an automated build does not replace it. Apply the same contract in Claude and
Codex; unavailable review is a reported blocker, not permission to downgrade.

## 4. Use vibe-bot internally for GUI-only work

Screen work follows Simon's D-143 order (the `COMPUTER_USE` row). Grok Bot runs only when Simon names it. Login and
payment never run on this PC; confirm each submit/publish/delete/settings change with Simon. Read
[screen steps](references/orchestration/screen-work.md#screen-steps-under-vibe) before any GUI-only step.
Before drafting a Bot task or running `execute_bot.py` `dispatch`, `reconcile` or `check-result`, read the discovered
vibe-bot SKILL.md, [Bot steps under /vibe](references/orchestration/screen-work.md#bot-steps-under-vibe) and the
[guarded Bot adapter](references/orchestration/screen-work.md#guarded-bot-adapter). Keep the current run, whole-plan
reservation and shared Store. The central adapter owns claim and publication together.

## 5. Account and finish

Keep an orchestration run-state for host/tool/Bot tasks, costs and evidence.
Keep the existing routing ledger for legacy LLM worker rows only; its strict
schema does not accept Bot lanes or money fields. Link both with run/node IDs.

Record billing mode, account reference (non-secret alias), quota bucket,
estimated upper amount, actual amount (null when unknown), tokens/credits when
reported, retries, requested/resolved model and requested/effective effort.
Grok CLI and Grok Bot do not share a budget bucket unless observed evidence
establishes it. Reasoning tokens already included in output billing are not
charged twice in estimates.

Provider costs can exceed estimates. Set real provider output/spend caps when
available; pause new paid work if observed spend breaches the run budget.
The planner's reservation is not a provider-enforced billing hard cap.

Inspect node output and attach evidence; writers become output-ready only for explicit verifiers.
General/transitive successors wait for all LLM reviews; completion also requires the user's criteria.
For changes, coding or `qa` nodes, `Store.complete` requires a pinned QA 2.1
contract: read the [QA completion gate](references/orchestration/qa-completion-gate.md) before closing.
Keep Orca decision sheets/ledgers/release steps. Report verification, routes, extra spend, subscription usage and blocked work.

## Legacy Orca routing

Legacy live entrypoints are quarantined, and dry builders remain simulations. Read
[legacy Orca routing](references/legacy-orca-routing.md) before touching a legacy entrypoint or Orca preparation.

The [generated legacy Orca routing table](references/legacy-routing.md) is historical policy; current registry, runtime and transport/account guards decide present-day routes.

## Verification and references

See the [verification commands](references/orca-workflow.md#verification-commands).
- [Orchestration schema and cost policy](references/orchestration.md)
- [D-131 decision and user reports](references/d131-model-routing.md) · [Model catalog and migration history](references/model-catalog-map.md)
- [Guarded Orca workflow and preparation limits](references/orca-workflow.md)
- [D-28 route decisions](references/d28-routing.md) · [Security artifact gate: D-101 Daybreak lane, D-131 Astra fallback, rubric and fail-closed rules](references/security-artifact-gate.md)
- [Astra effort transport cap](references/v2.2-astra-effort-cap.md)
- [Adversarial evaluations](references/adversarial-eval.md)
- [Operational pitfalls](references/pitfalls.md)
