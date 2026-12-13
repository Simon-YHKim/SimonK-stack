---
name: vibe
description: 'Use when "/vibe" routes SimonKStack work across skills and models, when asked "바이브로 알아서", or for Play Console GUI work. Produces a verified routing plan for an orchestration: this session splits the outcome into steps, routes each by Simon''s per-task model ranking to Codex, agy, Claude or Orca workers under measured included usage, sends image generation to Codex image_gen and Korean prose drafts to Gemini Neon, then merges and verifies the results; executes only with verified $0 subscription coverage and checks CLI/API/MCP before any screen step or vibe-bot handoff.'
allowed-tools: Read, Write, Edit, Bash, Grep, Glob
version: 2.40.0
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

Run `python -B "<skill>/scripts/orchestrate.py" catalog` to inspect skill metadata.
For skills outside the bundle (personal skills, separately installed plugins), run `python -B "<skill>/scripts/host_roots.py" --host <claude|codex>` and pass its `root_args` to `inventory`, then the same roots to `plan`; it only reads host settings, writes nothing, and must be re-run before each plan.
Own this step; do not ask Simon to maintain paths already supplied by the host. Follow the split-home procedure in [discovery](references/orchestration.md).
Inside an intact five-plugin candidate, default catalog/plan uses that bundle's
five skill roots only. Its receipt, planner, manifests and SKILL metadata must
match; missing/drifted inputs stop discovery without falling back to home.
For the D-29 Codex general-skill subset, accept the five documented safety-skill
omissions only when `subset.json` matches the verified overlay's exact members.
This metadata check is not full package, installation or host-behavior verification.
For other layouts, root order is the current skill's sibling directory, then .agents,
.codex, .claude and .codex/skills/.system roots. Supply repeated `--root` flags
for other flat parents, including plugin skill directories. First declared
name wins; alternatives and resolved aliases remain visible. Before scanning,
pass `--exclude-root` for protected repositories/backups: exclusion also applies
to symlink targets before content reads. Nothing is recursively imported.

Use `inventory` with explicit roots for scope/errors, and `coverage` with
explicit source, plugin and installation roots to detect missing/shadowed/drifted
SKILL files. Read the [discovery contract](references/orchestration.md) for the
CLI and trusted current-host snapshot format. Host-native skills keep their exact
qualified names and resource URIs in typed bindings, not filesystem paths.
Only the matching, freshly observed host may plan them; workers cannot inherit
the host's resource access. Discovery never establishes behavior or cost.

Honor user-named skills, then use descriptions to select the smallest complete
set. Read each selected SKILL.md and its required references before execution.
Do not load every skill body. Do not restrict discovery to a hardcoded list or
a historical skill count. Missing skills are explicit blockers for their step.
For GUI requests, enter through /vibe even without a slash invocation, check
CLI/API/MCP first, and name the actual discovered vibe-bot adapter only when
the step is GUI-only. Never invent a specialist skill name from a console name.

Treat `simonk`, `app-dev-orchestrator` and `dev-orchestrator` as procedures
owned by the current coordinator. Reuse their planning and verification; never
spawn a second coordinator or recursively invoke /vibe. Carry ancestor skill
IDs into child handoffs. Ordinary leaf skills can be composed freely.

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

Read [orchestration contract](references/orchestration.md) before constructing a run. The helper implements metadata
discovery, route preflight, dependency readiness and Bot result checks; the host executes its handoffs.

For each node record its outcome, selected skills, dependencies, needed capabilities/software, scope, acceptance
evidence, writes, demand level and verification relationship. Use unique node IDs even when two nodes share the same
legacy process (for example coding).

Supply a runtime snapshot from observed local catalogs and transport probes. Model IDs, provider-supported efforts,
transport-supported efforts, billing mode, quota, lifecycle and observation evidence are data, not guesses. Use
`scripts/runtime_collect.py --surface <name>` for one-shot CLI metadata; repeat `--surface` for other providers, and
inside a Claude Code terminal, desktop or Orca chat session add `--host claude` to offer it as a `transport=host` candidate
from its own evidence (D-138/D-139; without it every Claude route is `NOT_OFFERED`) and its Opus, Sonnet and Fable as
`host-subagent` candidates run by the Agent tool with the handoff's `agent` model and effort (D-143). Read the runtime snapshot section of
the orchestration contract for safety boundaries. If a surface fails (exit 2), name it and its `error_code` in the
report's first line (recovery: same section). Metadata-only candidates stay unavailable until generation, billing,
model-to-quota and task-policy evidence is verified; the collector never dispatches, changes payment settings or proves
zero-cost access. For Codex that evidence is a probe receipt: `scripts/codex_probe.py` sends one tiny tool-free canary
turn per ranked Codex (model, effort) under the D-74 gate and records the effective model, effort and usage bucket; a
fresh matching receipt (24 hours, same account, CLI version and model catalog) makes the CLI candidate available.
Run it when Codex ranks show `MODEL_UNAVAILABLE`, and again after a CLI or model change (same canary, compare). Grok's model list is metadata only (no verified effort, account binding or inclusion). Never make a
newly announced model an active route without availability and transport evidence, or reuse old effort maps blindly.

Routine, reasoning and critical demand map to provider-specific effort values. Both the model and the transport must
support that value. The current host cannot silently switch itself to the requested model or effort: reuse it only
when its actual settings match, otherwise use a verified worker. Record requested effort separately from effective
effort; unknown stays null. Bot model/effort remains provider-managed unless a real control is verified.

Classify every node by deliverable: set `task_type` from the table below, and `scale: large` for a substantial
independent piece (default `small`). Typed profiles set minimum capabilities and routine/reasoning demand; a
high-stakes node may explicitly raise demand to critical. `proc` is a legacy Orca guard label, not a claim that
planning or writing performed web research. A named, discovered Core `model-router` may supply a dated shortlist, but
`/vibe` still owns eligibility, the single budget and execution. For coding, effort and quality are separate:
`CODE_SIMPLE` starts at routine effort but requires observed quality tier 2 or higher; `CODE_COMPLEX` starts at
reasoning effort and requires tier 3. A caller may strengthen but not lower these quality floors. Quality tiers are
runtime evidence, not inferred from a model name or benchmark headline.

### Default task ranking (D-127)

Follow this table by default and do not re-judge a ranked route. After every gate (D-74 usage under 85 percent,
billing, quality floor, owner pins, review vendor) the planner takes the highest rank among the cheapest remaining
routes and records `selection`: `mode: ranked`, the rank, and each skipped higher rank with its reasons. Within one
rank, D-141 vendor balance drops routes over 10 points above the least-used one (`usage_balance`); then `scale: small`
prefers the current session and `scale: large` a worker (Orca, then CLI). Rank beats quota pressure below the ceiling.
Run independent Sol implementation/first-review and Astra design/debug/final-review nodes in parallel within the run's
budget and parallel cap. Accept GPT output after independent vendor review or requirement-specific test evidence.
When selecting a model or changing rank, inspect X and AI 활용 갤러리 reports on the actual task. When ambiguous,
follow applicable user experience and record disagreements and inaccessible sources within the prospective 24-hour window.

<!-- TASK-RANKING:BEGIN generated from references/task-fit-policy.json sha256 68b823b0abb9 by scripts/sync_task_ranking.py; edit the JSON, not this table -->
| Task type | Default order (first = rank 1) | Every ranked route blocked | Read first |
| --- | --- | --- | --- |
| `PLAN_ARCHITECTURE` | `gpt-6.3-astra` @xhigh = `claude-fable-5-2` @xhigh = `gemini-4-carbon` @high → `gpt-6.2-sol` @xhigh = `claude-opus-5-5` = `gemini-4-neon` @xhigh | situational | `plan-eng-review`, `autoplan` |
| `CODE_COMPLEX` | `claude-opus-5-5` @xhigh → `gpt-6.2-sol` @xhigh = `gemini-4-neon` @xhigh | situational | `karpathy-guidelines`, `simon-tdd` |
| `CODE_SIMPLE` | `gpt-6.2-sol` @xhigh = `claude-sonnet-5-5` @xhigh → `gemini-4-hydrogen` @xhigh | situational | `karpathy-guidelines` |
| `WRITING` | `gemini-4-neon` @xhigh → `gpt-6.3-astra` @xhigh | situational | `document-generate`, `make-pdf` |
| `CODE_NEW` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | `karpathy-guidelines`, `simon-tdd` |
| `CODE_FIX` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | `investigate`, `debug`, `simon-tdd` |
| `CODE_CLEANUP` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | `refactor`, `code-health-guard`, `deslop-shared-libs` |
| `CODE_REVIEW` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | `pr-review` |
| `CODE_REVIEW_FINAL` | `gpt-6.3-astra` @xhigh = `claude-opus-5-5` @xhigh = `claude-fable-5-2` @xhigh = `gemini-4-carbon` @high | situational | `pr-review`, `cso` |
| `RESEARCH` | `gpt-6.3-astra` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | `simon-research`, `deep-research`, `insane-search`, `defuddle` |
| `AGENTIC` | `gpt-6.2-sol` → `claude-opus-5-5` | situational | `orchestration`, `orca-cli`, `simon-worktree` |
| `COMPUTER_USE` | GPT dots (card Simon pastes) → local Playwright headless → Terra @xhigh via Codex Computer Use → local Computer Use (Opus @xhigh) | ask Simon | `browse`, `orca-computer-use` |
| `DESIGN_UI` | `gpt-6.3-astra` @xhigh = `claude-opus-5-5` @xhigh = `gemini-4-carbon` @high | situational | `simon-design-first`, `design-review`, `design-html`, `insane-search` |
| `KOREAN_DOC` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh | situational | `html-default-output`, `humanize-korean` |
| `BULK_LIGHT` | `claude-sonnet-5-5` @xhigh → `gpt-6.2-sol` @xhigh = `gemini-4-hydrogen` @xhigh | situational | — |
| `REASONING_ABSTRACT` | `gpt-6.3-astra` @xhigh = `claude-fable-5-2` @xhigh = `gemini-4-carbon` @high → `gpt-6.2-sol` @xhigh = `claude-opus-5-5` @xhigh = `claude-sonnet-5-5` @xhigh = `gemini-4-neon` @xhigh | situational | — |
| `VISION` | `gpt-6.2-sol` @xhigh = `claude-opus-5-5` = `gemini-4-neon` @xhigh → `gpt-6.3-astra` @xhigh | situational | `qa-only`, `browse` |
| `IMAGE_GENERATION` | Codex `image_gen` → host image adapter | situational | — |
| `KOREAN_PROSE` | Neon @xhigh via agy → `gpt-6.3-astra` @high → `claude-sonnet-5-5` @xhigh | replan as `KOREAN_DOC` | `humanize-korean` |
Valid 2026-12-13T15:38:33+09:00 to 2026-12-20T15:38:33+09:00 (`2026-12-13-rank.3`); outside that window every type is situational.
<!-- TASK-RANKING:END -->

Judge the situation only when `selection.mode` is `situational`: the type is not ranked, the table is outside its
window, or every ranked route is blocked (usually by usage). The planner then falls back to the generic score (money,
the same vendor balance, quota pressure, `resource_rank`). Take that route, wait for the ranked route's reset, split the
work, replan under the blocked column's type, or ask Simon when quality would drop; write the one-line reason into the
run-state. Gates never relax in this mode. Recent X discourse has no task type: use a verified Grok CLI or current-host
browsing, corroborated with primary sources.

Coding nodes carry `principles` (D-128: simple is the best, adapted from the Karpathy guidelines): obey them and pass them
unchanged to workers. D-143 adds Simon's rules (readable code; ask `REASONING_ABSTRACT` before a wide `CODE_COMPLEX` or
`CODE_CLEANUP` change; direction-only planning; `CODE_REVIEW`/`RESEARCH`/`DESIGN_UI` panels that end in one conclusion;
`KOREAN_DOC` reports with history, to-do, easy/expert views and decision buttons), detailed in the reference below.
`CODE_REVIEW`, `RESEARCH` and `DESIGN_UI` steps carry `panel` routes (the best admitted route of every other vendor) and
`handoff.panel`: send the same question to every member in parallel, merge, debate disagreements, record one conclusion.
`CODE_COMPLEX`/`CODE_CLEANUP` handoffs name `escalate_to`. Every step lists `skill_hints` (`read`, `absent`) from the
table's Read first column: read those skills, report absent ones, never block on them; `KOREAN_PROSE` uses humanize-korean. Tangled code or file layout is its own reviewed `CODE_CLEANUP` node that preserves behavior on the
run's changed files (Anthropic code-simplifier pattern); add one after each `scale: large` coding node. Any rename, move
or deletion it reports stops automatic merging. See [coding principles](references/orchestration.md#coding-principles-and-cleanup-d-128).

The [model-release watch](references/model-release-watch.md) records the dated sources behind the table. Claude and
Codex use the same table and acceptance standard but may have different eligible routes. `IMAGE_GENERATION` compiles
to `kind=image`, never text-model `VISION`. D-121 (Simon, 2026-10-24): it runs on Codex's built-in `image_gen` under
the D-74 usage gate only (ChatGPT login, verified account, fresh `codex` usage under 85 percent, no reached limit).
Run `python scripts/execute_codex_image.py --prompt-file <brief> --out <absolute .png>` (`--transparent` for alpha):
one `codex exec`, PNG from the rollout, a receipt beside it, no retry. Exit 3 is a usage refusal; never switch to a
paid image API; the D-32 `host-image` adapter stays optional. `KOREAN_PROSE` (D-126) is `kind=prose`: one Neon xhigh `agy --print` under the same gate; when it is blocked, GPT-6.3 Astra @high through the Codex CLI runner, then Sonnet 5.5 @xhigh as a subagent (D-143; the ranked effort is the ceiling, two steps lower up to 300 `length_chars`, one up to 1500). A required review step fact-checks every draft. See
[orchestration](references/orchestration.md).

At invocation, use the [model-release watch](references/model-release-watch.md) to refresh official-release evidence
without model calls. A Friday local check and subsequent pending checks only create candidates and unreviewed
public-post captures; they do not alter a route. For a newly released model, require a prospective 24-hour public
feedback window, exact subscription/effort evidence and same-task host tests before updating the routing policy. A
`review_ready` watch record is not a validated model, installation or merge authorization. Existing work continues on
verified routes while a new model is pending.

Validate with:
```text
python -B "<skill>/scripts/orchestrate.py" plan --input request.json --runtime runtime.json
python -B "<skill>/scripts/orchestrate.py" ready --input plan.json --events events.json
```

A PROTOCOL §35 decision record must come from `/ai-debate` >= 0.2.0, which seats all four vendors (Claude, Codex, Grok,
Gemini via Antigravity) and records absent seats instead of simulating them; an older `/ai-debate` may simulate
positions in one host and does not qualify. The planner's five-node `debate` graph is an execution contract, not a
record: distinct LLM step IDs `proposer`, `challenger`, `proposer_rebuttal`, `challenger_rebuttal`, `judge`; rebuttals
depend on both openings, the judge on both rebuttals. Openings need different vendors and the same question, evidence
and rubric; each rebuttal keeps its opening surface/account; the judge is a separate invocation. Feed verified outputs
forward; record dispatch identities, minority view and judge verdict. Missing subscription-safe execution blocks the
node; never relabel a single-host simulation or borrow another vendor's quota.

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

Choose among routes that meet the quality/capability floor, then minimize
incremental cost and quota pressure. Lower unnecessary effort, trim context,
reuse verified results, limit parallelism and cap retries before dropping
quality. Never remove required verification to reduce cost.

Before a Codex worker start, run `python -B scripts/check_tooling.py --local-codex`. It checks the PATH-selected CLI
against its adjacent stable npm package, or recognizes the default Windows x64 standalone layout without registry/Orca
access. The standalone branch discovers metadata before execution, locks the image, metadata and path components
against writes/replacement, then verifies cached OS Authenticode trust and the OpenAI signer before one exact
`--version` call. Rejected layout/signature or changes detected before invocation request no version process; a failed
version call remains unknown. Exit 0 proves only npm non-staleness or that local signed standalone identity/version; it
does not prove latest release, fresh revocation, whole-payload integrity, account, subscription or model availability.
Exit 1 means stale and exit 2 unknown; both hold the worker. Unsupported standalone layouts/runtimes stay unknown.
Legacy npm version probing is unchanged. The full report queries npm/Orca and cannot replace local G11.

The full Orca skills report stores snapshots in external user state
(`LOCALAPPDATA/SimonKStack/vibe` on Windows), never the receipt-bound skill.
Before its first run, migrate an old baseline with
`python -B scripts/check_tooling.py --migrate-snapshot <old-file>`; it refuses
overwrite. Collection, migration and acknowledgement share an OS lock; timeout blocks.
After reviewing `pending_digest`, use `--ack-skills <digest>`; stale tokens fail.
Never copy into the candidate or acknowledge changes before review.

## 3. Execute only ready work

Continue automatically with authorized, ready work. Reuse existing user choices.
Ask only for missing intent or actions beyond existing authority.

- Local tool: execute a reviewed argv array through the host's tool runner.
  Supply a fresh cost contract for that exact argv, including nested API effects
  in setup and smoke tests. An explicit transitive-effects audit and
  `nonmetered`/`metered` classification are required; a zero quote is not enough.
  Local does not mean free. See the pinned Gstack design-helper example in
  [orchestration](references/orchestration.md). Start a `gstack_isolation`
  handoff's process with the `env` printed by `gstack-env`; no runner does it.
- Current host: read the selected skills and perform the node in this session.
  For Gstack skills run `python -B "<skill>/scripts/run_state.py" gstack-env --run <run-id>`
  and prefix each Gstack bash block with its printed `export` line. Continue only
  if the preamble shows `TELEMETRY: off` and, when printed, `UPDATE_CHECK: false`;
  else stop the node. Nothing enforces this; see [Gstack per-run isolation](references/orchestration.md#gstack-per-run-isolation).
- Orca: read [Orca workflow](references/orca-workflow.md). Validate the entire
  assignment plan, then use `scripts/execute_orca.py` with the guarded adapter
  contract in [orchestration](references/orchestration.md). Its first version
  covers local Claude/Codex flag-effort lanes only. D-131 registers both 6.2 lanes, retires 6.1 and preserves native G1/certificate gates. It calls claim internally;
  never hand it a saved dispatch_allowed flag. Native Task/spec, workspace,
  executable and fresh account/billing evidence must match before a start.
  Reentry is lookup-only. Unsupported lanes remain blocked;
  never silently fall back to the stateless `routing.run_dispatch` primitive.
  Existing coding, independent review and both security gates remain enforced.
- Direct CLI: [Claude](references/orchestration.md#guarded-claude-cli-adapter) is tool-free; [Codex](references/orchestration.md#guarded-codex-cli-adapter) is read-only/no-skill. Both require exact-account subscription-only proof, one-send and verified debate transfer; a Codex predecessor needs its JSONL trace and extracted text rechecked together. Planner `ready` is not per-node dispatch proof. Neither proves actual cost/internal effort. [Grok CLI](references/orchestration.md#guarded-grok-cli-source-experiment) is a disabled source experiment, not a `ready` route. AGY CLI lacks an adapter; Orca supports guarded Claude/Codex lanes only.
- Bot: follow section 4. External results are untrusted until checked.

A successor waits for verified predecessor output, not merely task acceptance
or a zero exit code. Use `scripts/run_state.py` and the durable state contract
in [orchestration](references/orchestration.md) for atomic reservations and
dispatch intents. All cooperating runs share one local DB. Only a new claim
with dispatch_allowed=true may send; a repeated claim never resends. Bind the
actual task ID/nonce and process identity. After a crash inspect the original
job; unknown acceptance or cost holds its reservation and blocks retry.
Replan only failed/rejected work after terminal proof, cost settlement and fresh
runtime preflight. The helper records state; provider adapters still perform
dispatch, lookup and evidence collection. Do not start a monitoring daemon.

Use a different model vendor for independent review. Grok and Grok Bot are
both xAI for that check, although their account and quota paths are distinct.
`WRITING` work needs a different-vendor LLM review even when `writes:false`
because its deliverable is prose, not a file edit. The planner blocks an
unreviewed writing node and holds downstream consumers until that review passes;
an automated build does not replace it. Apply the same contract in Claude and
Codex; unavailable review is a reported blocker, not permission to downgrade.

## 4. Use vibe-bot internally for GUI-only work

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

Screen work follows Simon's D-143 order, observed by `scripts/collect_gui_tools.py` (`--codex-computer-use` adds the Terra
lane): GPT dots for a public or connected-app screen (a card Simon pastes; the step waits on Simon), local Playwright headless,
GPT-6.1 Terra @xhigh through Codex Computer Use (attended, once), then this session's Computer Use on Opus 5.5 @xhigh. Grok
Bot runs only when Simon names it. Login and payment never run on this PC; confirm each submit/publish/delete/settings
change with Simon. See [screen work order](references/orchestration.md#screen-work-order-d-129-d-143).

For an authorized ongoing Bot collaboration, follow the discovered vibe-bot skill's Relay handshake reference for
saved-state watching, timely replies, duplicate-write checks and `교훈` results; existing approval gates still apply.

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
contract and rechecks artifact hashes. Read [QA completion gate](references/orchestration.md#qa-completion-gate):
discover the QA root, `bind-qa`, `check-qa`, then `complete`. Missing/skipped/failed
results, stale targets or validator drift block closure. Node `verify`, scores,
prose and cached pass flags cannot replace it. Retain negative/boundary checks and high-risk human approval evidence; the gate never grants release authority.
Keep Orca decision sheets/ledgers/release steps. Report verification, routes, extra spend, subscription usage and blocked work.

## Legacy Orca routing

Legacy live entrypoints are quarantined: `run_dispatch`, `run_codex_exec`,
`validate_and_dispatch`, `probe_orca_efforts`, and adversarial evaluation live
`--preflight`/`--run`. Dry builders remain simulations, not execution or cost
proof. Legacy plan validation treats omitted quota checks as G5, never as
permission to dispatch; a dry simulation is not evidence of checked quotas.
The raw Orca helper accepts only a small exact read-only grammar; all
writes, including `worker-stop`, are disabled. `kill_worker.py` is a retired,
inert compatibility entrypoint: every request returns nonzero except standalone
help. It does not scan processes, terminate, fence or verify cleanup. No flag or
environment variable re-enables it. The G8 safe-stop requirement is still unmet;
retirement is not an implemented or authorized replacement stop adapter.

The Orca workflow, evaluation reference, pitfalls and effort-cap history now
mark retired live-call examples as non-executable. Historical observations are
not current cost or transport evidence. Do not copy raw CLI examples around the
quarantine. Use the guarded adapter only where
its actual capabilities and fresh account/cost evidence permit it. A schema2
preparation journal and host-injected protocol core now exist. There is no
operational preparation bridge or CLI: `prepare_orca.py` requires a reviewed
host and cannot instantiate the raw Orca runner. Its default owned-v1 contract
is unchanged. Explicit observable-v2 PC trust records the user's decision and
matches native session/Run/Task/request observations without claiming process
ownership or loaded-code attestation. A separate, scoped native-effects grant
is still required; trust approval does not authorize DB initialization or sends.
Missing preparation evidence blocks dispatch, not permission to use old helpers.
Read the preparation contract before integrating this library. Fixture evidence
does not establish a live caller, loaded runtime, OS isolation or free access.
An explicit schema3 validation overlay permits same-intent runtime freshness
renewal without resetting native UUIDs or reservations. It requires a newly
validated central plan; never edit timestamps to bypass expired evidence.
Registry/model/account/budget changes and operational migration remain outside
this renewal path. Expired or unresolved work never authorizes a replacement run.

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
