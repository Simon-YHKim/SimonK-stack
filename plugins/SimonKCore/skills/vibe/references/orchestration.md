# Main orchestration contract

## Contents

- Ownership
- Skill discovery and scoped coverage
- Request schema
- Gstack per-run isolation
- Runtime snapshot
- Budget and selection
- Coding principles and cleanup (D-128)
- Execution and evidence
- Durable state and recovery
- QA completion gate
- Guarded Bot adapter
- Local GUI fallback (D-129)
- Codex image lane (D-121)
- Codex generation probe
- Gemini subscription brief runner (D-131)
- Conditional host image adapter
- Guarded Orca adapter
- Preparation journal and host-injected core
- Completion boundary

## Ownership

The host LLM interprets the request, reads selected skills, and executes work.
`orchestrate.py` is an offline preflight/readiness helper, not an autonomous
daemon or a replacement for provider-specific dispatch. It does not fabricate
runtime observations or send tasks. The host owns one run and its budget.

## Skill discovery and scoped coverage

One scanner backs `catalog`, `inventory`, `coverage` and `plan`. It visits only
direct children of each supplied flat skill root, never arbitrary recursive
directories, scripts or package imports. Add nested system/plugin roots
explicitly. `catalog`/`plan` retain default sibling and home roots (including
`.codex/skills/.system`) outside intact candidates; audit commands require explicit roots so a report
cannot silently change scope with the current machine. Names and descriptions
are discovery hints, never an automatic skill-name-to-model policy.

When the resolved planner is exactly at
`<bundle>/plugins/SimonKCore/skills/vibe/scripts/orchestrate.py`, default
catalog/plan uses only that bundle's five plugin skill roots, Core first.
`bundle.json` must be present and valid (v1 or safety-v2, strict JSON, at most
8 MiB). Discovery checks the planner and plugin manifest hashes, exact physical
skill membership, declared owners/names and SKILL byte hashes against that
trusted local receipt. Links and excluded paths are rejected before reading
their contents. Missing, extra or changed metadata fails with exit 2; no home
fallback occurs. The plan's discovery records the receipt path/hash and narrow
verification scope. This is not a signature, a full scripts/assets verifier,
host compatibility proof or an installation/dispatch grant. Use the existing
bundle verifier before use; keep the trusted single-writer boundary throughout.
For a Codex overlay, `overlay.json` must bind the sole allowed `zoom-out`
projection and generated manifests. For its D-29 general-skill subset,
`subset.json` must bind the same overlay digest and exact included/excluded
member lists. In both schemas, member sizes must be JSON integers; numerically
equal floats and booleans are rejected. Schema 1 permits only Core `careful`/`unfreeze`, Stack
`freeze`/`guard`/`investigate`, and the two Core/Stack safety runtimes to be
omitted; Claude manifests remain unchanged. Schema 2 also omits the five Claude
manifest directories and permits only the canonical D-88 Core/Stack Codex
manifest replacements, re-derived from overlay-bound base64 originals with
exact size/SHA provenance. Its normalized content digest is checked; the D-29
skill exclusions and authority are unchanged. Discovery exposes a separate subset receipt hash,
but full subset byte verification and host policy/selection checks remain
separate gates. A missing, forged or extra omission fails closed.
Passing candidate tests does not establish installed-host runtime closure.
Invoke candidate Python helpers with `python -B`. For test suites or helpers
that spawn child Python processes, also set `PYTHONDONTWRITEBYTECODE=1` in the
parent environment: `-B` is not inherited by children. Re-verify the receipt
afterward. Bytecode is an extra package file even when the scan is read-only.

Repeated explicit `--root` flags override candidate inference entirely. This
is also required for plugin homes installed separately (e.g. separate cache
directories), where the enclosing bundle receipt is absent. No ancestor search,
global roots-file installation or PowerShell entry migration is implied.

For split homes, the current host coordinator owns root production and refresh:

1. Use the active host's observed, authorized filesystem skill locations and
   approved plugin scope, not guessed cache/version paths or all installed records.
   Preserve supplied order and identify the flat parent of each SKILL directory.
   Deduplicate the same physical root without changing priority. Never scan a
   broader home/cache tree to fill a gap or include disabled/out-of-scope skills.
   `scripts/host_roots.py --host claude|codex` performs this observation. Claude:
   the user skills root, then each plugin enabled in settings via its
   `installed_plugins.json` installPath (manifest skill paths must stay inside
   the plugin); `--project DIR` adds project/local plugin settings. Codex:
   `.agents/skills`, `.codex/skills`, `.codex/skills/.system` (fallback order). `--candidate-first` prepends an intact candidate's five
   plugin roots. Skips carry reasons; cache versions and claude.ai-synced plugins
   are never resolved; malformed host JSON exits 2; nothing is persisted.
2. Run `inventory` with those repeated `--root` values and all required
   `--exclude-root` values. Check declared roots, selected names/paths, aliases,
   alternatives and issues against the observed host scope. Exit 0 means a
   complete scan, not a verdict that duplicate names are safe. Resolve an intended
   winner explicitly; unresolved conflicts or missing scope block this handoff.
3. Pass the identical ordered roots and exclusions to `plan`. Match its discovery
   inventory digest and selected bindings to the inspected inventory; if paths,
   scope or content changed, reobserve and replan. A timestamp or old saved root
   list is not fresh host evidence. Do not persist another global root registry.
4. `simonK -Root <array>` forwards roots but **does not forward exclusions**.
   Use it only with dedicated plugin roots whose contents are all permitted to
   scan. When exclusions are needed, use Python `plan --root ... --exclude-root ...`
   directly; an excluded inventory does not authorize an unexcluded PS rescan.

This is an LLM-coordinator procedure using existing arguments, not a new native
host registry collector or automatic installer. It does not prove that the host
loaded/enabled those skills or that their hooks/policies are enforced. If the host
cannot expose a trustworthy scope, report that gap instead of manufacturing one.
Do not invoke default catalog/plan with an empty root list to bypass that gap.
Keep resource-only skills in the trusted host-native snapshot below; never turn
their URIs into filesystem roots. Explicit split roots do not carry candidate
receipt validation, so full release/installation verification remains separate.

```text
python -B scripts/orchestrate.py inventory --root /source/skills-src --root /source/.claude/skills --exclude-root /protected
python -B scripts/orchestrate.py coverage --source-root /source/skills-src --source-root /source/.claude/skills --root /installed/skills --plugin-root /plugin/skills --exclude-root /protected
python -B scripts/orchestrate.py plan --root /installed/skills --host-skills host-skills.json --input request.json --runtime runtime.json
```

Repeat root/exclusion flags as needed. Supply every expected source/install/plugin
root; no registry of old hardcoded skill counts is authoritative. Protected paths
must be excluded before scanning; lexical paths and resolved symlink/junction
targets are both checked before content reads. Missing/unreadable/limited roots,
excluded paths and malformed files remain explicit issues. `complete` means
only the declared flat scope was observed, never that all machine/host skills
were found. No host snapshot means nonfilesystem exposure was not inspected.

The scanner supports scalar names and inline or folded/literal descriptions,
not a full YAML interpreter. Malformed/unsupported required metadata is reported,
not replaced by a guessed directory name. Reads are bounded to 2 MiB per SKILL,
10,000 entries and 64 roots. It emits metadata and raw-byte SHA-256, not bodies.
Same physical paths become aliases; distinct same-name files remain alternatives.
The first valid declared name wins as before. `plan` can use a valid selected
leaf despite unrelated scan issues; its discovery summary and selected bindings
are included in the plan digest. Review alternatives and choose explicit root
order when a shadowed skill is the intended one. Do not silently rename a skill.

Coverage compares each declared source name against the **selected** installed
copy, not any matching shadow. Ambiguous source names, missing/drifted installs,
host-only observations, missing/duplicate physical plugin homes and plugin SKILL
drift are distinct. Extra installed/plugin names are retained separately, not
discarded. With no plugin roots, that comparison is not checked. `inventory`
and `catalog` exit 2 on incomplete scope; `coverage` exits 2 on gaps. A metadata
match is not approval to install, overwrite, dispatch or mark the goal complete.

Hashes cover SKILL.md bytes only, not scripts/assets/dependency closure or host
resource content. Equal SKILL hashes do not prove package parity or quality.
Every compared skill's economy/balanced/quality result is `not_evaluated`, with
quality, actual_usd and latency_ms null. An eval file's existence or schema PASS
cannot upgrade that state. Actual per-skill/mode evaluation and release checksum
parity require separate measured evidence; this utility never fabricates them.

### Host-native instructions

Only a trusted coordinator may build this snapshot from the **current host's
actual tool/skill catalog**, not from worker prose, guessed URIs or an arbitrary
external JSON file. Resolve the instructions through that host's supported
resource reader and read required references before using them. Example shape:

```json
{"schema_version":1,"host_ref":"current-session-reference",
 "observed_at":"2026-09-24T00:00:00+09:00","evidence":["current host catalog observation"],
 "skills":[{"name":"documents:documents","canonical_name":"documents",
            "description":"Read and edit documents","uri":"skill://documents/main"}]}
```

These values are examples, not live evidence. Preserve exact qualified names,
the actual declared canonical name and the actual resource URI. A URI cannot
claim two different canonical identities. Stable identity and host_ref travel
in `skill_bindings`; refreshable snapshot digest, timestamp and evidence travel
in `handoff.host_skills`. Both are bound by the plan digest. This separation lets
the durable Store refresh observations without changing task intent, while a
different resource/host identity remains an intent change. Native bindings
have `path=null` and `sha256=null`; `read_skills` remains filesystem paths only.
The helper never fetches a URI or materializes native instructions for workers.

Native nodes require `kind=llm`, a candidate with `transport=host`, matching
`host_ref`, and fresh snapshot/runtime evidence. Canonical names and resource
identities participate in ancestor/vibe recursion checks. Native snapshot expiry
also caps `route.valid_until`, so existing readiness/claim gates reject an expired
plan. Immediately before host execution reobserve the same host/session, skills
and access; if anything changed, refresh/replan instead of executing stale input.
The snapshot is trusted input, not cryptographic attestation or a resource-access
lock. It never proves available models, billing, skill behavior or authority.
When the host cannot establish provenance, use inventory-only metadata and do
not manufacture a host snapshot to force an executable plan.

## Request schema

```json
{
  "run_id": "unique-run-id",
  "ancestor_skills": [],
  "budget": {"mode": "balanced", "approved_usd": 0, "spent_usd": 0,
             "external_reserved_usd": 0, "max_attempts": 2, "max_parallel": 2},
  "steps": [{"id": "inspect", "task": "Explain the repository structure",
             "kind": "llm", "skills": ["explain"], "needs": ["reasoning"],
             "demand": "routine", "depends_on": [], "writes": false}]
}
```

`kind`: local, llm, gui or typed-only `image`. An `IMAGE_GENERATION` step
compiles to `kind=image` with the `image_generation` capability. It routes to
the Codex image lane (D-121) or a current-host atomic image tool; with neither
admitted it returns a blocked plan with `IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL`.
Untyped `kind=image` is invalid.
Text-model `vision`, a local API wrapper, or a GUI Bot must not silently
substitute for it. A local node supplies an `argv` list and `software`
names checked against runtime tools. Runtime tool_costs must include the exact
argv_sha256 (`orchestrate.digest(argv)`), verified=true, evidence, observed_at
and upper_usd_per_attempt. It must also set `transitive_effects_audited=true`
after reviewing the command and nested setup/smoke-test calls, and set
`billing_mode` to `nonmetered` or `metered`. `nonmetered` requires a zero upper
quote and means no incremental billable effect was found; it does not require
the command to be network-free. `metered` requires a positive upper quote and
an explicit nonzero approved budget. Missing/unknown classification, a zero
metered quote, or an unaudited effect chain blocks planning. Existing quotes
without these fields must be re-audited; do not label an opaque wrapper
`nonmetered` just to pass preflight. This is a host-supplied audit assertion,
not automatic proof that arbitrary nested programs are free.
Local execution does not imply zero cost. A GUI node supplies target, gui_reason,
tool_route_available=false and vibe-bot in its skill list. `verify_of` names
the predecessor being independently reviewed and must also be a dependency.
The host includes scope and acceptance evidence in each task handoff. It must
include every billed coordinator, review and synthesis call in the plan.

Audit the exact local command's transitive effects before assigning a zero-cost
contract; `setup`, smoke tests and validation commands can themselves call an
API. In pinned Gstack `01593aa` (v1.91.2.0), `design/src/cli.ts` runs image
generation during `setup`; `generate.ts` posts to OpenAI Responses API with an
API key, and `check.ts` posts to OpenAI Chat Completions API. An installed CLI
or a ChatGPT subscription does not convert those API-key calls into included
subscription use. For Simon's USD 0 subscription-only grant, keep these
Gstack `design` setup/generate/check commands unavailable, do not collect or
reuse an API key, and do not label them free local tools. Other design work may
continue locally; image generation goes to the Codex image lane (D-121), which
uses the ChatGPT login and included usage, not an API key. Inspect any
other Gstack command separately instead of treating the whole suite as paid.

## Gstack per-run isolation

`gstack-env` gives each /vibe run its own Gstack state folder with telemetry and
update checks off, and never reads, copies or changes Simon's personal
`~/.gstack` (telemetry `community`, `update_check` default true). The isolation
is instruction-level: no /vibe runtime reads `gstack_isolation` or
`gstack_brief`; the host or worker applies the exports by following the brief,
and parts of Gstack still use `$HOME` directly (Known limits below).

```text
python -B "<skill>/scripts/run_state.py" gstack-env --run <run-id> [--db PATH]
```

The command validates the run ID like the Store does and uses
`<DB folder>/gstack-runs/<first 32 hex of sha256(run ID)>`; a run ID may contain
`:`, which Windows folder names reject. Pass the same `--db` as the run's other
`run_state.py` commands; the default is the canonical DB location below. On
first use it writes `config.yaml` atomically (temp file + replace):
`telemetry: off`, `update_check: false`, `auto_upgrade: false`,
`routing_declined: true`, `artifacts_sync_mode: off`,
`artifacts_sync_mode_prompted: true`, `cross_project_learnings: false` and
`repo_mode: unknown`. It also creates the onboarding markers
`.telemetry-prompted`, `.completeness-intro-seen`, `.proactive-prompted`,
`.activated`, `.first-loop-tip-shown` and `.feature-prompted-model-overlay`.
Without these keys and markers a fresh folder re-asks telemetry consent
(recommending community), nags about routing (a CLAUDE.md edit and commit) and
asks about artifact sync. Without `repo_mode` the repo-mode helper writes the
personal `~/.gstack`. The non-empty `unknown` also turns the repo classifier off
(per the `gstack-config` comment) and the skills treat `unknown` like
collaborative, so a solo repository gets collaborative behavior under /vibe.

It prints JSON with `env`, a POSIX `export` line and a `powershell` line, and
never opens or creates the run DB. Re-entry rechecks the folder and reads each
key like `gstack-config get` (`grep "^key:" | tail -1`): lines split on LF
only, the last matching line wins, only space, tab, VT, FF and CR are trimmed
and quotes are kept. Unless the values are exactly `off` and `false` it fails
with `GSTACK_ISOLATION_CHANGED` (`'false'`, `"off"` and lines joined by CR or
U+0085 all fail). Stop that node and report it; do not rewrite the config,
because telemetry may already have been sent. A symlinked or junctioned
`gstack-runs` or run folder fails with `GSTACK_HOME_REDIRECTED` before writing.

Gstack v1.91.9.0 scripts read different variables: `gstack-config` reads
`GSTACK_STATE_ROOT`, then `GSTACK_HOME`, then `GSTACK_STATE_DIR`; update check
and telemetry log/sync read only `GSTACK_STATE_DIR`; skill start/end, timeline,
learnings, review log and slug read only `GSTACK_HOME`. All three get the same
folder. No variable disables the bash update check or telemetry; only the
config keys do. `GSTACK_TELEMETRY_OFF=1` reaches only the browse daemon.

A selected skill counts as Gstack when its SKILL.md bytes, or those of a
shadowed alternative, reference `skills/gstack/bin/`, `.simonk/runtime/bin/`, `~/.gstack`, `~/.simonk/state`,
`$HOME/.gstack` or `${HOME}/.gstack` (inventory field `gstack: true`), when its
location has a `gstack` path part, or when its description contains
`(gstack)`. Gstack skills packaged into SimonK plugins keep the Gstack preamble
but have neither the path part nor a trailing `(gstack)`, so the byte check is
what finds them. The match is lexical, so a SKILL.md that only mentions
`~/.gstack` (for example `simon-handoff`) also gets the brief. The flag is
derived from the hashed bytes and is left out of `inventory_digest`, so plans
that select no Gstack skill keep their digests.

- Current host: Bash environment does not persist between tool calls, so prefix
  every Gstack bash block with the printed `export` line. Continue only if the
  preamble shows `TELEMETRY: off` and, when it prints one, `UPDATE_CHECK: false`;
  otherwise stop that node. The planner marks host nodes that select a Gstack
  skill with `gstack_isolation: "required"` and the command in `gstack_brief`:
  `python -B "<vibe skill folder>/scripts/run_state.py" gstack-env --run '<run id>'`.
- Local tool: a handoff whose argv has any element naming a `skills/gstack/bin/`
  script (run directly, through bun, node, env, bash, sh or python, or inside a
  `bash -c` string) carries `gstack_isolation: true`. The match is lexical; the
  offline planner does not resolve links or `PATH`. The argv handoff has no env
  field and no runner reads the flag, so the host must start that process with
  the printed `env` itself.
- Orca: `orca orchestration worker-start` has no env option. Gstack skill nodes
  are not blocked; their handoff, and therefore the native Task spec, carries
  `gstack_isolation: "best-effort"` and a `gstack_brief` telling the worker to
  run the same command and prefix every Gstack bash block. Compliance is not
  enforced or verified.

`spec_digest` excludes the handoff, so these fields do not change registered
intent. They do change `plan_digest` and the Orca Task spec of nodes that select
a Gstack skill. The brief names `<vibe skill folder>` instead of an absolute
path, so the Task spec does not depend on where /vibe is installed.

Upgrade impact for Orca nodes that select a Gstack skill (now including
plugin-packaged ones):

- Drafted preparations: finalize them before upgrading. A preparation drafted by
  2.12.41 or earlier cannot be renewed from a plan with the new brief
  (`PREPARATION_INTENT_CHANGED`), cannot be begun again under the same run
  (`PREPARATION_IMMUTABLE`), and its caller cannot begin another
  (`PREPARATION_CALLER_BUSY`); there is no public cancel for a preparation.
- Registered runs: a native Task created from an older spec fails closed.
  `refresh` rejects a changed Task spec on a bound, unfinished Orca node with
  `TASK_SPEC_CHANGED` and keeps the registered plan; dispatching a mismatched
  spec fails `TASK_SPEC_MISMATCH` before any worker start. Cancel that run and
  plan a new one.

Known limits:

- This repository's 35 Gstack-derived SKILL.md files use an older preamble
  without `gstack-skill-start` and without an `UPDATE_CHECK:` line; 31 of them
  run `gstack-update-check` before anything else, so a missed export is only
  visible afterwards. They have 274 lines where a write command or redirect
  (mkdir, touch, rm, cp, mv, tee, `>`, `>>`) precedes a `~/.gstack` path, and
  492 lines that reference `~/.gstack`; all of these ignore the variables.
- Review of the Gstack v1.91.9.0 bin scripts found direct `$HOME` use that the
  variables do not redirect: `gstack-detach:72` (lock files),
  `gstack-skill-start:217-221` (reads `~/.gstack-artifacts-remote.txt` and prints
  its URL) and `gstack-repo-mode:44`.
- The Claude Code timeline Stop hook inherits the session environment, not
  per-block exports. Orca workers cannot receive env, so isolation there is
  best-effort through the brief. The browse daemon gets a fresh profile,
  without the personal cookies.
- This version never cleans up `gstack-runs`; old run folders stay until
  removed manually after review.

## Runtime snapshot

Pass `candidates`, `tools`, `observed_at`. Each candidate has a unique id,
surface (claude/codex/antigravity/grok/grok-bot), transport (host/cli/orca/bot),
model, lifecycle=active, available=true, observed_at and evidence.
Declare capabilities, quality_tier (1 routine, 2 reasoning, 3 critical),
resource_rank, provider_efforts, transport_efforts and effort_by_demand.
These are observed/configured facts, not inferred from a model name. Candidate
observations and quota have a conservative 15-minute validity window.

Billing fields are `mode` (subscription/api/metered/unknown), `verified`,
`account_ref`, `model_included`, `included_model`, `bot_usage_included` and
`api_fallback_disabled`. Included subscription routing requires
`verified=true`, `api_fallback_disabled=true` for the account/transport, plus
`model_included=true` and `included_model` equal to the resolved exact LLM
model (or requested exact ID without an alias), or `bot_usage_included=true`
for the provider-managed Grok Bot. Missing or uncertain values block that
route. A paid candidate supplies upper_usd_per_attempt including reasoning,
tool use and transport charges.

**Usage, not credits (D-74, Simon 2026-10-04, every vendor).** A subscription
route is judged by its included usage alone. It is blocked when the bound quota
is unknown, stale, or at least `INCLUDED_USAGE_CEILING_PCT` (85) percent used
(`INCLUDED_USAGE_CEILING`), or when the provider reports a reached rate limit or
spend control (`rate_limit_reached_type`, `spend_control_reached`, at the top
level or in any named bucket: `USAGE_LIMIT_REACHED`). A purchased-credit
balance, `has_credits`/`unlimited`, `extra_usage_enabled`, Grok
`on_demand_cap`/`prepaid_balance`, Antigravity credit overages and a missing
`paid_credit_fallback_disabled` proof never block a route and are never a
reason to ask the user while included usage remains. They stay in the plan as
information only. Providers can draw existing purchased credits once included
usage runs out (OpenAI documents this for Codex and xAI for Grok), so the
15-point margin below 100 percent is the guard, not a credit audit. The ceiling
applies to subscription routes; metered routes keep their USD grant rules.

What still blocks on the account side: an `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`
that would switch a CLI to metered API authentication (`api_fallback_disabled`),
and a model whose inclusion is not positively observed. For Claude Fable, a
subscription login and the model picker are not inclusion proof: Anthropic
documents that non-interactive `-p`/SDK requests can bill usage credits without
a consent prompt, so that route needs the exact model's positive inclusion
evidence (`model_included`).
The Codex metadata collector still rejects unrepresentable named billing bucket
IDs, non-object buckets, and non-object bucket collections, because a dropped
bucket could also hide a reached rate limit. Conflicting numeric aliases (`val`
and `value`) resolve to unknown, never a preferred zero; that value is
information only. Grok ACP billing places `onDemandEnabled` beside `config`;
the collector prefers that outer boolean, falling back to a legacy nested value
only when the outer field is absent, and keeps the CLI and Bot account/quota
evidence distinct. None of these settings is changed by the planner or
collector. Sources:
https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans ;
https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-or-max-plan ;
https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans ;
https://docs.x.ai/grok/faq ;
https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-shell/src/extensions/billing.rs ;
https://antigravity.google/docs/plans ;
https://www.antigravity.google/docs/cli/credits/ .
The quote belongs to this task/run snapshot, not a permanent model price.
With approved_usd=0, API and metered LLM routes are excluded even when their
claimed per-attempt upper quote is zero. A positive metered grant is a separate
user decision; it is never inferred from a free-tier claim.
Quota supplies used_pct, observed_at and an optional bucket ID. Unknown is null,
never zero. For Antigravity, Grok CLI and Grok Bot, quota must additionally bind its own
`surface`, `transport`, billing `account_ref`, `state=observed` and nonempty
observation `evidence`. A CLI quota cannot unlock a Bot route or vice versa;
an elapsed reset time with `state=reset-unobserved` is not recovery evidence.
These are coordinator-supplied assertions, not provider attestations. Both quota
exhaustion and unverified billing exclude the route.

Demand maps to an actual provider-specific effort. Its value must appear in
both effort allowlists. Host reuse additionally requires a matching observed
effective_effort; the helper cannot change a running host. A Bot candidate uses
transport=bot, bot_id, bot_status=active and gui capability; model and effort
are null if the provider does not expose them.

For Orca supply proc/class per node plus quota_checked_vendors and quota_states
in runtime. The existing complete-plan guard must pass. Legacy gates remain
in effect; newly announced model IDs cannot bypass them through this helper.

### One-shot metadata collection

```text
python "<skill>/scripts/runtime_collect.py" --surface codex --surface claude
python "<skill>/scripts/runtime_collect.py" --surface grok --surface antigravity
```

Select surfaces explicitly. The command prints one redacted JSON snapshot to
stdout and exits 2 if any selected surface fails. It does not save credentials,
install software, dispatch work or start a daemon. Exit 0 means the metadata
request succeeded, not that a model is available or a task was completed.
Account/profile references are opaque hashes, not authentication credentials;
do not publish them as anonymous identifiers. Raw provider errors are omitted.

A failed surface removes that provider's lanes from the plan, so name the
surface and its `error_code` in the report's first line before planning around
it. Antigravity `usage-contract-unverified` usually means agy updated itself:
compare `agy --version` with `AGY_USAGE_VERSIONS` in `runtime_collect.py`. The
agy lanes stay off until a zero-turn `/usage` on that version (PowerShell, empty
folder, `num_turns` 0 and every token count 0) is measured and the version is
added through a reviewed change.

| Surface | Read-only observation | Not established |
| --- | --- | --- |
| Codex | Same app-server connection: profile match, account before/after, model/list, rate-limit and credit buckets | Generation, model-to-quota binding, disabled overage/API fallback |
| Claude | auth status --json; observed identity and subscription type | Model access, quota, per-model inclusion, extra usage |
| Claude host (`--host claude`) | This session's newest main-chain transcript turn (model, effort, entrypoint), `CLAUDE_EFFORT`, statusLine `rate_limits` via the AI Usage Widget bridge, API-key env names, plan inclusion table | Opus-family or Fable-specific limits (not in `rate_limits`), any other session |
| Grok | ACP billing; alternate method only after method-not-found; separate `--no-auto-update models` list | Model-to-account/usage binding, supported CLI efforts, subscription inclusion or overage safety; no session/prompt |
| Antigravity | Version-gated /usage, successful command, zero turns and all token counters zero | Account identity, model access and billing authorization |

Antigravity accepts only locally measured /usage contract versions. An unknown
version stops before sending the slash command. A nonzero turn/token response
fails closed without retry; it cannot undo usage already reported by that CLI.
CLI 1.2.12, 1.2.13 and 1.2.14 were measured on Windows with a successful `/usage`
result, zero turns and zero in every token counter. The CLI's `/help` also
reported `/usage` as a local command on 1.2.13 with zero turns/tokens. The
upstream documentation describes `/usage` as CLI-handled; these observations
add only the measured versions to the exact allowlist, not to available model
routes. Version 1.2.14 still supplies no verified account, subscription-included
model or disabled credit-overage evidence; a guarded AGY generation adapter is
not implemented. On the earlier installed CLI,
`agy models --output-format json` exits nonzero even though the upstream
changelog describes a machine-readable subcommand; plain `agy models` lists
slugs, but this collector does not parse them or infer account/model billing.
Grok billing metadata may be read while generation is suspended. The 1.0.41
ACP display tiers `SuperGrok Plus` and `SuperGrok Heavy` normalize to stable
identifiers; account identity, overage controls and model inclusion remain unverified.
The separate CLI model list is parsed as metadata only. It can populate
registry-matched Grok candidates, but each stays `available=false` with empty
transport effort evidence and no account/usage-bucket binding. A listed model
does not authorize generation, even when the CLI offers it as its default.
Quota recovery must be observed again before reconsidering a route. A reset
timestamp is not proof of recovery. Grok Bot has no collector here and never
inherits the CLI account/quota. Claude Widget bridge data is not joined without identity and
bucket-binding evidence. No provider's subscription label proves a free model.

Only models actually returned by Codex model/list or Grok CLI models and present
in the registry become their respective candidates; this is not an exhaustive
cross-provider model inventory.
All collected candidates have available=false, billing.verified=false, unknown
model quota and no effective model/effort. Keep those gates until separate
evidence establishes them. The planner reads the central registry by default;
API capabilities and CLI-reported efforts are distinct constraints.

The collector uses an allowlisted child environment and a temporary working
directory. It bounds protocol stdin/stdout and process lifetime. Windows probes start
suspended inside a kill-on-close Job Object before their code can run; POSIX
probes own a process group. Cleanup targets only the probe's own tree, including
descendants that outlive its root. Server tool/auth requests are refused, not
executed. An unavailable containment primitive fails closed. Offline subprocess
tests cover timeouts, inherited pipes, hostile request IDs and environment
filtering. These are transport-safety tests, not provider generation canaries.
Process containment and a temporary cwd are not an OS filesystem/network
sandbox. Native CLIs may still discover real user profiles, skills or startup
configuration; overriding HOME/USERPROFILE/CODEX_HOME does not prove isolation.
When protected paths or startup side effects cannot be excluded, keep the
probe blocked until a real isolation boundary is available. Do not retry a
native host probe just to turn an unverified claim into PASS.

### Claude host candidate (D-138, D-139)

Run the collector from inside a Claude Code session with `--host claude`. It offers that
session as one `transport=host` candidate (`claude:host:<model>`, plus top-level `host_ref`); without it
the planner has no Claude route and reports `NOT_OFFERED`. Nothing is generated and no setting changes.

- Identity: `CLAUDECODE=1`, a UUID `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CODE_ENTRYPOINT` `cli`,
  `claude-desktop` or `orca`, which Claude Code exports to Bash tool processes; the transcript turn below
  must carry one of the same three. `orca` is an Orca chat tab (D-139): it runs through the Agent SDK on
  the same plan login, and plan logins still draw subscription limits from `-p` and the SDK (support
  article 15036540). The one silent charge there, Fable on usage credits, is held by the inclusion table.
  `sdk-cli` (`-p`), `sdk-ts` and `sdk-py` stay `host-not-interactive`: nobody attends those runs. The
  candidate evidence names the entrypoint. `claude auth status` must report a
  claude.ai first-party login; the email is only hashed into `account_ref`. A set `CLAUDE_CODE_OAUTH_TOKEN`,
  other `CLAUDE_CODE_OAUTH_*` input, `CLAUDE_CODE_CUSTOM_OAUTH_URL` or `ANTHROPIC_ORGANIZATION_ID` fails with
  `host-identity-override`, because auth status would then describe the stored login, not the host's.
- Model and effort: the newest assistant record with `isSidechain` false in that session's transcript
  (under the `projectsDirectory` that auth status reports), at most 15 minutes old. `requestedModel` must
  equal the answering `message.model`, and `CLAUDE_EFFORT` (documented in code.claude.com env-vars) must
  equal the record's `effort`. The host cannot change itself, so every demand maps to that one effort and
  `quality_tier` follows it (low 1, medium 2, high or above 3; Haiku is capped at 2).
- Usage: the freshest bridge record among the keys for the same config directory (exact path and, without
  `CLAUDE_CONFIG_DIR`, the default marker), so a leftover file cannot hide newer usage. Both `five_hour` and `seven_day` must be
  present with a future `resets_at`; `used_pct` is the larger, `observed_at` the older capture. A passed
  reset or a missing record leaves usage unknown, so the planner reports `QUOTA_UNKNOWN`. The reading carries
  `quota.expires_at`, the earliest `resets_at`: after it the planner reports `QUOTA_STALE`, and a route's
  `valid_until` never runs past it.
- API fallback: `api_fallback_disabled` is false when `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`,
  `ANTHROPIC_BASE_URL`, `AWS_BEARER_TOKEN_BEDROCK`, `ANTHROPIC_PROFILE`, `ANTHROPIC_FEDERATION_RULE_ID`,
  `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` or `CLAUDE_CODE_USE_FOUNDRY` is set (names only) or
  the user settings carry `apiKeyHelper`.
- Inclusion: `claude_host.INCLUDED_MODELS`, each fact with its source and a 7-day expiry (read
  2026-12-13). Opus 5.5 (model-config) and Sonnet 5.5 (errors: session and weekly limits are shared across
  all models) on Pro, Max, Ultra, Team and Enterprise. Fable 5.2 on Max and Ultra (support article 15424964:
  included up to 50% of the weekly limit, usage credits past that): the bridge's `seven_day` counts every
  model, so Fable counts as included only while `seven_day` is below 50 and only in an attended session
  (`cli`, `claude-desktop`); an unobserved `seven_day` or an Orca tab leaves it out. Haiku 5.5 has no fact.
- Subagents (D-143): `subagent_candidates()` offers Opus, Sonnet and Fable as `transport=host-subagent`
  (`claude:subagent:<model>`), same `host_ref`, account and usage evidence as the host (subagent requests
  count toward the same limits, code.claude.com sub-agents), efforts from the Agent tool (`low` to `max`),
  every demand at `xhigh` as Simon ranks them. The planner orders them right after the host for small
  steps. Its handoff carries `agent: {model, effort}`: this session runs the node through its Agent tool
  with exactly that `model` alias and `effort`, and records the model from the subagent transcript as proof.
- Errors such as `host-not-interactive`, `host-turn-stale` or `host-effort-mismatch` give no candidate
  and exit 2, like a failed surface. A host candidate is valid only in the session that collected it.

## Budget and selection

Default: balanced, USD 0 additional billing, two attempts, two concurrent jobs.
Filter capability/quality/effort/availability first. Among the eligible candidates with the lowest
full-attempt incremental bound, take the highest rank in the task table (`references/task-fit-policy.json`,
D-127); within that rank only candidates whose included usage is within 10 points of the least-used one stay
(D-141 vendor balance), then `scale: small` prefers `host`, then `cli`, then `orca`, and `scale: large` the
reverse, then the generic score breaks ties. Without a usable rank the generic score applies the same balance
among the cheapest routes first. The node records `selection`:

| Field | Meaning |
| --- | --- |
| `mode` | `ranked` (the table decided), `situational` (the host judges) or `fixed` (GUI: Bot only) |
| `reason` | `null` when ranked; else `TASK_NOT_RANKED`, `RANKING_NOT_YET_EFFECTIVE`, `RANKING_EXPIRED` or `RANKED_ROUTES_BLOCKED` |
| `rank` | the chosen table rank, or `null` |
| `skipped` | each passed-over table entry (`model` or `tool`) with its gate reasons, `NOT_OFFERED`, `COSTS_MORE`, `EFFORT_NOT_RANKED` or `NOT_SELECTED` |
| `fallback_task_type` | for a blocked tool type, the type to replan under (`KOREAN_PROSE` to `KOREAN_DOC`) |
| `usage_balance` | same-rank (or equally cheap) candidates passed over because their usage was more than 10 points above the least-used one: `candidate_id`, `surface`, `used_pct`, `least_used_pct`, `tolerance_pct` (D-141) |
| `policy_version`, `policy_sha256` | the table that was applied |

In `situational` mode the generic score applies: minimize the incremental bound, avoid quota pressure
above 80%, then use the declared resource rank. `selection` is route evidence: it may change on refresh
without changing task intent. Quality mode raises the routine quality
floor; it does not authorize paid calls. API price equivalents are not actual
subscription spending. Never use an invented multiplier for high reasoning.

Reserve sum(per-attempt bound × max_attempts) for all nodes, plus already spent
and externally reserved amounts, before dispatch. Keep failed-attempt spend.
Review and fallback work are not free; add their cost before starting them.
One coordinator owns each run. `run_state.py` serializes cooperating runs and
account reservations in one local database. This is admission control, not a
provider-enforced or cross-device billing hard cap. Outside CLI calls and a
different database are not covered.

## Coding principles and cleanup (D-128)

Simon (2026-11-16): "코딩하는 놈한테는 simple is the best". `compile_task_type` writes `principles` on
`CODE_COMPLEX`, `CODE_SIMPLE`, `CODE_NEW`, `CODE_FIX` (`SIMPLE_RULES`), `CODE_CLEANUP` (`CLEANUP_RULES`)
and `CODE_REVIEW` (`REVIEW_RULES`). They are task intent: part of the spec digest and the Orca Task text.
A caller may add rules, never remove the type's rules. The host obeys them for its own coding nodes.

- Feature work stays surgical: smallest plain change, no unrequested abstraction, existing layout, report
  unrelated mess. Structural debt becomes a separate `CODE_CLEANUP` node (writes true, review required,
  quality floor 3, D-106 coding order). Its scope is the files the run changed unless the node names more.
- After a `scale: large` coding node, add one `CODE_CLEANUP` node on its changed files and its review.
  Whole-repository spaghetti or file-layout work is a `CODE_CLEANUP` node only when Simon names that scope.
  Read the `refactor` and `code-health-guard` skills for it, and `deslop-shared-libs` for duplication.
- Cleanup preserves behavior (same tests before and after). Every rename, move or deletion is listed in
  the result and stops automatic merging; mass renames and deletions are existing ship stop conditions.

Sources, adapted in our own words and not installed (read 2026-11-16): the Karpathy guidelines
(`multica-ai/andrej-karpathy-skills`, formerly `forrestchang`, MIT, 233k stars) for the four coding rules;
Anthropic's `code-simplifier` agent (`anthropics/claude-plugins-official`, Apache-2.0) for the
recently-changed scope, behavior preservation and "do not over-simplify"; `cyclomatic-complexity-skill`
(`saurabhkumar8112`, Apache-2.0, 409 stars) for guard clauses, extracted functions, lookup tables and
named predicates without gaming the metric. The local `karpathy-guidelines` skill holds the long form.

### Owner rules for planning, review, research and reports (D-143)

Simon (2026-12-13, ranking editor) added rules that `compile_task_type` writes the same way:

- Coding (`SIMPLE_RULES`): code a person can read and debug quickly, plain names and control flow, no
  comment that only restates the code.
- `CODE_COMPLEX`, `CODE_CLEANUP` (`ESCALATE_RULES`): before a change that spreads across many files or
  modules, or whose direction is unclear, ask the `REASONING_ABSTRACT` route and follow its answer.
- `PLAN_ARCHITECTURE` (`PLAN_RULES`): direction, intent, purpose and structure only; implementation
  detail belongs to the coding steps.
- `CODE_REVIEW` (`REVIEW_PANEL_RULES`), `RESEARCH` (`RESEARCH_RULES`), `DESIGN_UI` (`DESIGN_RULES`):
  every ranked vendor whose measured usage admits it works on the same question; the coordinator merges
  the results, settles disagreements in a debate and records one conclusion. Review ends with the
  follow-up steps it orders; research and design collect shipped technology, apps, websites, trends,
  community opinion and success cases with links and dates, and design decides only after that.
  `CODE_REVIEW_FINAL` keeps `REVIEW_RULES`.
- `KOREAN_DOC` (`REPORT_RULES`): HTML reports keep a before-and-after history and a to-do list, explain
  with diagrams, images and motion (honoring `prefers-reduced-motion`), offer easy and expert versions
  behind a toggle, and turn each decision into buttons that assemble one copyable prompt. This applies to
  /vibe report steps; the global report grades are unchanged.

### Panels, escalation, skill hints and the Bot (D-143)

- Panel (`PANEL_TASKS`: `CODE_REVIEW`, `RESEARCH`, `DESIGN_UI`): after the ranked pick, the planner adds the best
  ranked, gated, cheapest route of every other vendor as `step.panel` (each a full route with billing and quota) and
  lists them in `selection.panel` and `handoff.panel.members`. The coordinator sends the same question to every member
  in parallel through its own transport, merges the answers, settles disagreements in a debate and records one
  conclusion. A vendor over the usage ceiling or otherwise gated is not a member; its reasons stay in
  `rejected_candidates`. Members spend included usage only, like the primary route.
- Escalation (`ESCALATE_TASKS`): `CODE_COMPLEX` and `CODE_CLEANUP` handoffs carry `escalate_to` with the current first
  rank of `REASONING_ABSTRACT`. Before a change that spreads across many files or modules, or whose direction is
  unclear, plan one `REASONING_ABSTRACT` step for that question and follow its answer.
- Skill hints: `task-fit-policy.json` `skill_hints` names the skills each task type reads first (SKILL.md's Read first
  column). The planner adds installed ones to `read_skills` and records `skill_hints.read` and `.absent`; hints never
  enter `skills`, so a missing hint never blocks a step and agy briefs stay skill-free. `KOREAN_PROSE` and `KOREAN_DOC`
  read humanize-korean (im-not-ai, D-144); `PROSE_RULES` asks for its quick rules in the brief and its polish on the
  draft before the fact-check review.
- Bot: a GUI step considers Grok Bot only when the in-effect `COMPUTER_USE` ranking lists `bot` or the step sets
  `use_bot: true` (Simon named it). Otherwise Bot candidates are rejected with `BOT_NOT_RANKED` and the step needs no
  vibe-bot skill; local tools follow the ranking.

## Execution and evidence

Save plan and event snapshots with the host's authorized file tools. Events
contain run_id, plan_digest, id, status, verified and evidence. A result from
another run or changed plan is rejected. Only done + verified=true + nonempty
evidence establishes output-readiness. For a writing node this does not establish
approval: only nodes with verify_of pointing to that writer may consume its
unapproved output. General successors, including transitive ones, wait for all
its required LLM reviews to finish successfully. A local test needed by a review
also declares verify_of; it does not replace that review. Persist running/waiting_external events before
dispatch and inspect their job IDs on resume to avoid duplicate work. Failed
nodes do not retry automatically; refresh runtime and budget first.

For Orca, validate the entire plan before every ready wave. Use node ID to map
to task ID/spec, then use the guarded adapter below for its supported lanes.
Preserve routing.validate_plan's full-plan checks, including both security
gates, and dispatch only ready nodes through the adapter's internal claim.
Legacy validate_and_dispatch and run_dispatch live calls are disabled; a dry
argv or a stored dispatch_allowed flag is never an execution authorization.

Blocked plans start no nodes; independent safe work needs a separately valid
plan. A local test cannot substitute for an independent LLM reviewer.

For a Bot, use the guarded Bot adapter below and read the resolved vibe-bot
skill before drafting or dispatch. Bind the private draft and exact published
nonce/meta/result paths to the registered GUI node. Structural result checks,
including PNG/JPEG signatures, do not establish pixels, terminal execution,
cost or acceptance. Missing results remain waiting_external; collect exit 0
does not prove that any result was found.

## Durable state and recovery

`run_state.py` is a one-shot coordinator utility, not a dispatcher. Its default
Windows DB is `%LOCALAPPDATA%/SimonK/vibe/runs.sqlite3`; elsewhere it uses
`~/.local/state/SimonK/vibe/runs.sqlite3`. All cooperating coordinators must use
the same canonical local fixed-disk DB. `--db` is for an explicitly scoped
alternative or isolated tests, never a way to bypass an exhausted grant.
Network paths, symlink files, unsupported journals/schema and corrupt DBs fail
closed. Never reset a failed DB or copy it while active to clear reservations.
`gstack-env` keeps per-run Gstack state beside the DB in `gstack-runs/` (see
Gstack per-run isolation). Those folders are not DB state and are not cleaned
up automatically in this version.

SQLite rollback journal, synchronous=FULL and BEGIN IMMEDIATE make the run,
account, reservation and intent update one transaction. The grant is immutable:
initialize once with the existing authorized scope, default USD 0. A nonzero
grant requires an approval reference; the helper trusts the coordinator's
authorization evidence and does not itself obtain permission. Money is stored
as integer nanoUSD: approval caps round down, cost/reservations round up. Use
decimal strings for exact monetary inputs; lossy JSON numbers are rejected
instead of silently underflowing, overflowing or changing the approved amount.
Do not reuse one grant as a new allowance per run. Plan spent_usd and
external_reserved_usd cover costs outside this DB only, to avoid double counting.

```text
python "<skill>/scripts/run_state.py" init
python "<skill>/scripts/run_state.py" register --plan plan.json
python "<skill>/scripts/run_state.py" ready --run run-id
python "<skill>/scripts/run_state.py" status
```

These state-changing commands are not an offline planning/dry-run sequence.
For Orca or Bot, do not call the low-level claim command manually before dispatch:
the adapter owns claim and send together. A manually committed intent without
a send can become unresolved; its repeated claim does not authorize sending.
The claim API is for reviewed adapter integration, not a standalone runbook step.

Registration reserves the full run, all nodes and attempts, atomically against
run and shared grant limits. Account identity is the surface plus a non-secret
account_ref. Separate surfaces are not assumed to share a quota bucket. Pending
intents count toward concurrency (default two global and two per account).
`ready` and first `claim` check the stored plan's freshness/validity windows,
dependency/review state, shared budgets, reservations and concurrency. They
do not contact providers or reobserve account settings, quota or model access.
Registration validates the supplied plan; each guarded adapter separately
checks its fresh account/billing authority and transport-specific identity before send.
Resolved model/effective effort and actual cost require post-send observation
and settlement; none are established by a successful claim.
An identical claim returns its existing dispatch_id and
dispatch_allowed=false; a changed payload/key binding is rejected. Only a first
successful claim grants permission to send, after the intent is committed.

| Command | Trusted coordinator input / required evidence |
| --- | --- |
| bind --dispatch ID --input handle.json | Exactly kind, id, identity; original provider task ID or process ID plus start identity, not PID alone |
| observe --dispatch ID --input observation.json | state, observed_at, evidence, matching handle; resolved_model and effective_effort for controlled model execution |
| settle --dispatch ID --input receipt.json | actual_usd and nonempty evidence; unknown is not zero |
| verify --dispatch ID --input acceptance.json | evidence after inspecting output; observed model/effort must match the requested route |
| reject --dispatch ID --input rejection.json | evidence explaining why an unverified succeeded result failed acceptance |
| refresh --plan refreshed-plan.json | Same task intent/policy; refreshed route and runtime evidence, new plan digest |
| cancel or complete --run ID --input evidence.json | Nonempty evidence list, terminal execution and settled costs; complete additionally rechecks bound QA for changes/coding/QA nodes |
| bind-qa --run ID --input qa-binding.json | Immutable coordinator-owned QA paths, target and independently approved contract digest |
| check-qa --run ID | Execute the pinned QA gate against current inputs; exit 0 pass, 1 blocked, 2 invalid |

Input files contain JSON objects, with an evidence array where listed. Observe
accepts running, unknown, succeeded, failed or not_started; unknown becomes
uncertain. not_started requires a null handle, proof_kind=transport-not-accepted
and evidence from the transport. It still needs explicit cost settlement before
release. No timeout or process disappearance establishes non-acceptance.
Receipts and bound handles are immutable. Late observations cannot rewrite a
terminal result. Accepted output cannot later be rejected to create another try.

The external send cannot share the DB transaction. A crash after intent, or
after provider acceptance before handle binding, therefore leaves an unresolved
intent. Lookup using the original dispatch identity and bind that job; do not
automatically resend. If the transport cannot prove acceptance/non-acceptance,
pause that node for reconciliation. This is duplicate-send prevention, not an
exactly-once provider delivery guarantee.

Terminal execution and cost settlement are separate. An unknown actual amount
retains its reservation and blocks new admissions. Actual overrun is persisted
even when it exceeds the estimate, then further admissions halt. Verified,
settled success releases unused future attempts; failed/rejected attempts keep
their actual spend and remaining attempt allowance. Refresh is conservative:
no attempt in that run may still be active/uncertain or have unknown cost. It
preserves completed routes and cannot change intent, budget or max attempts.
Fallback gets a fresh plan digest and billing/account checks before another
claim. cancel only releases unused allowance after reconciliation. complete
requires every node, including all required reviewers, succeeded and verified,
all costs settled and the run budget satisfied.

Only the trusted coordinator writes this DB. Worker output is untrusted; inspect
and reduce it to evidence references, never feed raw responses or credentials
into these commands. Records reject sensitive keys/patterns, duplicate JSON
keys, non-finite numbers, oversized/deep structures and malformed JSON embedded
in strings. This guard is not a comprehensive DLP or hostile-user security
boundary. Output schema/secret screening does not prove a screenshot, receipt,
account binding or user authorization is genuine.

Offline crash/concurrency tests and a real local Python fixture cover this
state lifecycle. They do not establish provider adapters, five-surface live
generation, true provider spend caps or installation parity. Keep those gates
separate. A past Grok quota hold is not permanent, but a reset timestamp or
user report alone does not verify current quota, model inclusion or disabled
overage for a new generation request under the USD 0 additional-spend limit.

## QA completion gate

`/vibe` 2.13.0 and `/qa` 2.1.0 add an executable final acceptance boundary.
`Store.complete` requires it whenever any node has `writes:true`, a `coding`
proc, a CODE_NEW/FIX/SIMPLE/COMPLEX profile or the selected `qa` skill. A bound
contract is also enforced for an otherwise read-only run. Ordinary read-only
research keeps its existing evidence contract. No skip/legacy opt-out exists.
Existing open coding runs need a binding before completion; the DB schema,
reservation/recovery semantics and already-closed history are unchanged.

1. Independently extract requirements from user/spec/issue/policy sources,
   including negative, authorization, recovery and boundary behavior. Read the
   acceptance contract in the discovered `/qa` skill's own folder
   (`<qa-skill-dir>/references/detail.md`; it may ship in another plugin). Inspect
   requirement completeness separately: no validator can infer an omitted spec.
2. The trusted coordinator identifies the exact immutable build and environment,
   approves the contract digest and keeps both outside worker-controlled results.
   Bind those inputs before QA execution. If the build changes, retain this run's
   failed evidence and use a newly scoped acceptance run for the new target;
   never retarget an old contract merely to make it pass. A dirty HEAD alone is
   not an immutable build identifier. Runtime/budget refresh preserves the binding.
3. Execute tests and write results using the `/qa` schema. `check-qa` is a
   validator, not a test runner. Use independently owned tests where possible;
   unit mocks/screenshots do not prove integration, E2E or authorization.
4. Inspect `check-qa` output, then finish every required independent review,
   terminal observation and cost settlement. Call `complete` with its ordinary
   evidence array. It reopens the pinned inputs and checks artifact hashes again
   in the completion transaction; a cached pass report is never sufficient.

```json
{
  "qa_skill": "/absolute/approved/SimonKStack/skills/qa",
  "contract": "/absolute/run/contract.json",
  "contract_sha256": "<independently approved 64-character lowercase SHA-256>",
  "results": "/absolute/run/results.json",
  "evidence_root": "/absolute/run/evidence",
  "revision": "immutable-tested-build-id",
  "environment": "test"
}
```

Add `approval` with an absolute separately controlled human approval JSON path
for high-risk work. Its path can be bound before the file exists. Contract and
helper must exist when binding; results/evidence/approval may arrive later.
All fields are strings; other keys are rejected. A repeated identical binding
is idempotent, a different binding is rejected. Bindings are scoped to the run
and immutable task intent in the existing event journal, not global flags.

```text
python -B "<vibe>/scripts/run_state.py" bind-qa --run RUN --input qa-binding.json
python -B "<vibe>/scripts/run_state.py" check-qa --run RUN
python -B "<vibe>/scripts/run_state.py" complete --run RUN --input acceptance.json
```

Use the same canonical DB/`--db` as registration. `acceptance.json` contains
`{"evidence":["inspected output and independent review references"]}`.
Failures leave the run active; inspect `check-qa` for issues and fix the
tests/product or reconcile/cancel the run honestly. Never turn a failed result
into a pass by removing assertions, weakening the contract or deleting a test.
An error in `complete` is nonzero; CI must propagate it without continue-on-error.

QA belongs to SimonKStack while vibe belongs to SimonKCore. Supply the actual
observed source/plugin QA root explicitly; the bridge does not scan protected
gstack, home directories or pick a shadowed package. `qa_acceptance.py` pins
the reviewed QA helper's LF-normalized SHA-256, verifies it on binding and each
check, and compiles those exact bytes. Missing or drifted helper code fails
closed. Updating the QA helper requires a reviewed pin update and regression
tests; a hash supplied by a worker cannot select executable code.

The gate does not authenticate who ran a test or approved high-risk work.
Protect the coordinator, DB, target/build evidence and acceptance files with
the host/CI trust boundary; do not pass raw worker JSON as coordinator authority.
The same process can still forge files if it controls this boundary. Hashes are
point-in-time consistency checks, not OS isolation or deployment attestation.
`release_authorized:false` is retained in QA reports and completion events.
Existing vendor-review, security, budget and separate release approvals remain.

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
| 2 | `codex-computer-use` | GPT-6.1 Terra @xhigh through Codex Computer Use on this PC | `kind: codex-computer-use` |
| 3 | `computer-use` | this Claude session on Opus 5.5 @xhigh | `kind: host-gui` |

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
attended `codex exec ... --enable computer_use -m gpt-6.1-terra -c model_reasoning_effort="xhigh" -` that keeps the
user config (Computer Use lives there, so `--ignore-user-config` would remove it) but adds `--ignore-rules`, so
approved command prefixes (local paths) stay out of the prompt. Computer Use sends real input:
Simon stays at the PC, prefer the second monitor, stop on Esc, and do not let it drive the ChatGPT or Codex apps.
The handoff says `verified_end_to_end: false`: the read-only probe proves the parts are present, not that a
`codex exec` session drives them.

**Opus (rank 3).** The Claude session's own Computer Use, paid by its `transport: host` candidate, which must be
`claude-opus-5-5` at `effective_effort: xhigh` on this `host_ref` (`GUI_HOST_MODEL_NOT_RANKED` otherwise). A Codex
session's own Computer Use is the Terra lane, so `computer-use` on a Codex host is `GUI_TOOL_HOST_UNSUPPORTED`; this
replaces the D-131/D-142 Astra seat. The route names the Opus seat (`model`, `requested_effort`).

The local routes use the host's surface and vendor and carry the paying candidate's billing and quota, so readiness
and the Store treat them like any other route. The host performs the step with its own tools; nothing is dispatched.

| Gate (`assess_gui_tool`) | Rejection |
| --- | --- |
| tool is a known screen tool, `available`, fresh `observed_at` with evidence | `GUI_TOOL_UNSUPPORTED`, `GUI_TOOL_UNAVAILABLE`, `GUI_TOOL_STALE` |
| `host_ref` equals the runtime `host_ref`; `host_surface` is claude/codex (Chrome and Computer Use: claude) | `GUI_TOOL_HOST_MISMATCH`, `GUI_TOOL_HOST_UNSUPPORTED` |
| dots: Simon at this session (`interactive`), a `public-web` or `connected-app` screen, a producer other than OpenAI | `GUI_DOTS_NEEDS_SIMON`, `GUI_DOTS_SCOPE_LOCAL`, `SAME_VENDOR_REVIEW` |
| Terra: every probe fact true; `gpt-6.1-terra` with `xhigh` in the Codex model list; ChatGPT subscription with no API fallback, no reached limit, fresh `codex-computer-use` usage under 85% on the same account | `GUI_CODEX_COMPUTER_USE_UNREACHABLE`, `GUI_CODEX_TERRA_UNVERIFIED`, `GUI_CODEX_SUBSCRIPTION_UNVERIFIED`, `GUI_USAGE_LIMIT_REACHED`, `GUI_CODEX_QUOTA_UNVERIFIED` |
| a node pinned to a `surface` stays on it | `SURFACE_MISMATCH` |
| a verifier (`verify_of`) never shares the producer's vendor | `SAME_VENDOR_REVIEW` |
| node `screen_actions` has no `login` or `payment` (the host never types credentials or payment details) | `GUI_ACTION_NEEDS_BOT` |
| Playwright: headless and isolated, pointer-lock guard present, node not `signed_in` | `GUI_PLAYWRIGHT_NOT_HEADLESS_ISOLATED`, `GUI_POINTER_LOCK_UNGUARDED`, `GUI_NEEDS_SIGNED_IN_BROWSER` |
| Chrome and Computer Use: `interactive` (Simon at this session) | `GUI_REQUIRES_INTERACTIVE_HOST` |
| the host session's own `transport: host` candidate (same surface and `host_ref`; for Computer Use, Opus 5.5 at xhigh) passes `assess_candidate` for the node, capability and effort aside: availability, registry deadlines, verified billing that includes its exact model, usage under 85% (D-74), the node's quality floor, its surface pin and reviewer vendor, at $0; the route copies its `billing`, `quota` and `valid_until` | `GUI_HOST_USAGE_UNVERIFIED`, `GUI_HOST_QUALITY_FLOOR`, `GUI_HOST_MODEL_NOT_RANKED` |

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

## Korean prose ranks (D-143)

Simon's `KOREAN_PROSE` order is Neon xhigh through `agy --print` (the tool row), then GPT-6.3 Astra @high through
the Codex CLI runner, then Sonnet 5.5 @xhigh as a subagent of this Claude session (model rows). The planner ranks the
tool and the model rows together; inside one rank the least-used route wins. A model row runs only on its ranked
route: Astra on `(codex, cli)` with `scripts/execute_codex_cli.py`, Sonnet on `(claude, host-subagent)` with the
handoff's `agent: {model, effort}`. Each goes through `assess_candidate` (availability, registry, inclusion, usage
under 85%, quality, surface pin, reviewer vendor and, for the CLI, the tool-free one-send contract: no `skills`, the
exact `cli` binding, no dependencies). The humanize-korean rules travel as `PROSE_RULES` principles; the host runs its
polish on the draft and a review step from another vendor checks numbers, names and facts (D-107, D-144).

The row's effort is the ceiling. The node's `length_chars` (a positive integer, the expected length of the text)
steps it down on the ladder low, medium, high, xhigh: up to 300 characters two steps, up to 1500 one, longer or
unknown none. So Astra runs at low, medium or high and Sonnet at medium, high or xhigh. The handoff records
`effort_by_length`. Astra keeps its D-101 xhigh pin everywhere else; `OWNER_EFFORT_EXCEPTIONS` admits low to high
for `KOREAN_PROSE` only, in the policy check, the planner and the Codex CLI runner.

## Codex image lane (D-121)

Hub D-121 (Simon, 2026-10-24: "이미지 생성은 codex 그냥 시켜. 막지마."): an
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
Use `KOREAN_PROSE` for notices and short copy. Neon xhigh drafts first (D-143); Carbon medium no longer drafts
(D-133 had made it the alternative when Antigravity removed Argon on 2026-11-30).
A reviewer from another vendor checks names, numbers, dates and logical consistency. The earlier
D-126 blind comparison favored Argon 2:1. It did not compare Neon. In the D-133 run Neon medium, Carbon medium
and Argon high all kept 13 of 13 brief facts in the same notice task.

For analysis of supplied text, `agy-brief` competes in the task ranking. Neon high assists design and code,
Hydrogen low handles bulk work and first reviews, and Carbon high contributes a reasoning-heavy second opinion
and final review (Argon high until D-133). Carbon is about twice as slow as Neon, so use it only for those roles.
Only read-only, supported task types without skill/software dependencies qualify. A selected handoff contains
the runner, model, task type and expected profile. Pass those fields unchanged:

```text
python -B scripts/execute_agy_prose.py --model MODEL --task-type TYPE --expected-profile PROFILE --brief-file BRIEF --out ABSOLUTE_NEW_FILE --not-confidential
```

The collector reads the exact names from `agy models` and verifies zero turns and zero tokens on `/usage`.
It checks applicable model and shared subscription windows before each send. Missing, stale, unknown or
85%-used windows block the call. There is one attempt per handoff. A provider error after sending is recorded
without retry. The requested model/effort and usage receipt do not attest provider-internal model identity.
The print limit is 600 s, except Carbon high at 1800 s (D-140): a 29 KB review brief took 612 s of agy time
and 45,847 thinking tokens, so every 20-32 KB final review timed out at 600 s. The process limit is the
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

## Guarded Claude CLI adapter

`execute_cli.py` is a one-send, tool-free Claude Code subscription path for a
read-only `kind=llm` node with no skills, software or `verify_of`. An ordinary
node has no dependencies. In a five-node debate, Claude may take an opening,
its own rebuttal, or the separate judge node. Rebuttal and judge prompts are
constructed only from the registered Store's verified, settled predecessor
artifacts; the judge sees both openings and both rebuttals. The judge is a
different call, but a same-vendor judge is not independent vendor review.
This adapter accepts only canonical debate dependencies (no auxiliary edges),
even if the broader planner accepts them.
Codex has a guarded source adapter below. Grok CLI has a disabled source
experiment only; Antigravity CLI and Grok/Antigravity Orca execution remain
unimplemented. The planner rejects these candidates with
`EXECUTION_ADAPTER_UNAVAILABLE`, even if synthetic runtime assertions claim
fresh billing and quota. A full five-surface debate is not automatic.
Claude/Codex direct CLI preflight rejects skill/software nodes, writes,
reviewer nodes, arbitrary dependencies, noncanonical debate edges and missing
or malformed exact `cli` manifest shapes before `ready`. This is a structural
filter only: the adapters still recheck real paths, executable bytes,
profile/account, fresh subscription evidence and Store state before any send.
Planner `ready` is not execution or billing proof. No adapter manufactures
account/billing proof.

The trusted coordinator puts this exact `cli` manifest in the node *before*
planning and Store registration:

```json
{"executable":"/absolute/claude.exe","executable_sha256":"64 lowercase hex",
 "cwd":"/absolute/private-workdir","profile_path":"/absolute/claude-profile",
 "profile_ref":"opaque collector profile reference",
 "account_ref":"opaque collector account reference",
 "result_path":"/absolute/private/result.json"}
```

These are placeholders. Paths must be canonical local directories, the result
parent must already exist, and the result file must not exist. The executable
is pinned by SHA-256 and checked again before each CLI call. Use a private
result directory outside any watched Bot bus or public repository; output may
contain sensitive model prose. Never add that result to Git without review.

A separate certificate requires `verified=true`, `subscription_only=true`,
exact `binding_sha256`, account/profile references, route `billing` and `quota`,
exact selected `model` and `effort`, fresh `observed_at`, future `valid_until`
and nonempty source evidence. The route itself must prove exact model inclusion,
remaining fresh quota, extra usage OFF and API fallback disabled. The helper
does **not** create this certificate from a login, model picker, user statement
alone or `total_cost_usd` in model output. If proof is absent, do not dispatch.
For a rebuttal or judge, the certificate additionally needs exact
`inputs_sha256=execute_cli.input_digest(plan,node_id,store)` and
`cross_vendor_transfer_authorized=true`. This is a coordinator's actual
authorization to pass those inspected predecessor answers to Claude, not a
flag the helper manufactures from user prose. Recompute after the claim and
block a changed input before send.

Each predecessor must be a successful, verified and cost-settled attempt under
the same registered plan. Claude CLI predecessors retain their pinned JSON
result file and SHA-256. Codex CLI predecessors retain both pinned JSONL trace
and extracted UTF-8 text; before transfer the adapter rechecks both hashes,
the thread identity and the extracted answer against the trace. A different
reviewed executor can record a canonical local UTF-8 `.txt` file with
`content_path`, `content_sha256` and `content_format="text/plain;charset=utf-8"`
in its Store observation. The
adapter rehashes and bounds each artifact, checks Claude session/model identity
when applicable, screens it for sensitive content, and treats prose as untrusted
data rather than instructions. A file path or `verified=true` without a real
independent execution and acceptance check is not evidence. Store settlement
needs a real additional-charge receipt; never insert fixture zero receipts in
an operational run. Do not put these artifacts in a watched Bot bus or Git.

The adapter rechecks `claude.ai`/`firstParty` auth for the same profile/account
using the same sanitized child environment. It strips API-key and alternate
provider variables, sets the pinned `CLAUDE_CONFIG_DIR`, uses `--safe-mode`
(customizations disabled), `--tools ""`, `--strict-mcp-config`, a unique
`--session-id`, exact `--model`/`--effort`, and JSON print mode. On this host,
Claude Code 2.1.285 accepted `--safe-mode auth status --json` without model
generation. A separate tool-free Opus 5.5 debate call resolved its model and
accepted `--effort`; the adapter's certificate-to-Store path and actual
subscription invoice still lack live end-to-end verification. Anthropic states
that `ANTHROPIC_API_KEY` overrides a subscription in noninteractive mode:
https://code.claude.com/docs/ko/env-vars .

```text
python -B "<vibe>/scripts/execute_cli.py" spec --plan plan.json --node opening
python -B "<vibe>/scripts/execute_cli.py" dispatch --plan plan.json --node opening --db shared-runs.sqlite3 --certificate cli-evidence.json
python -B "<vibe>/scripts/execute_cli.py" reconcile --plan plan.json --node opening --db shared-runs.sqlite3
```

`spec` is opening-only; it does not print dependent model prose to stdout.
For a dependent node, dispatch builds the prompt privately after verifying its
certificate and Store inputs. The registered task and input digest are bound to
the send's handle. The bounded prompt is piped over standard input, not placed
in the Windows command line; its input digest is persisted before the send.
Reentry never resends even when an upstream artifact later
disappears or changes. A same-vendor judge is marked in the observation, not
misreported as an independent third-vendor verdict.

Only a newly committed Store claim can send. Reentry never sends again; an
ambiguous response, mismatch, collision or timeout stays `uncertain` with its
reservation held. A matching complete JSON result is written once to the
private path, and its hash/session/model are recorded, not its raw prose. CLI
acceptance of `--effort` is recorded as CLI-level setting evidence, **not**
provider-internal reasoning telemetry. The output remains unverified and its
actual additional charge is `null`: the adapter never auto-settles, verifies,
passes a successor or asserts a $0 invoice. Inspect the output and obtain
post-call terminal/cost evidence before the coordinator settles/verifies. The
CLI's list-price cost field is not an invoice. Offline fixtures prove one-send
and failure behavior, not live account billing or five-surface execution.

## Codex generation probe

`runtime_collect.py --surface codex` lists the Codex catalog as metadata-only
CLI candidates (`available=false`, `pending_evidence` generation-probe,
model-billing, model-quota-binding and task-policy). `codex_probe.py` produces
that evidence; nothing else does.

- Lanes: every (model, effort) the active task-fit policy ranks on Codex, minus
  owner-withdrawn lanes (`routing.WITHDRAWN_LANES`; Terra reaches screens only
  through the Codex computer-use tool, never this lane). An entry without
  `efforts` probes the owner-pinned effort, else xhigh. `--lane model@effort`
  must name a ranked lane.
- Gate before any send (D-74): ChatGPT login with a verified account,
  subscription billing, fresh usage below 85 percent on every reported bucket
  and no reached rate limit or spend control, read through the app-server
  (`account/read`, `account/rateLimits/read`, no model turn). The model must be in
  the observed catalog with that effort. auth.json is never read.
- Send: one `codex exec --json --ignore-user-config --ignore-rules` turn with hooks, apps,
  plugins, shell, browser, computer use, image generation, sub-agents and fast
  mode disabled, `--sandbox read-only`, a fresh empty temp `cwd` outside any
  repository, the child environment without an API key, and a fixed canary
  prompt that asks for one line and no tools. The read-only sandbox can still
  read outside `cwd`, so the prompt never names a file. No retry: an uncertain or
  failed send writes no receipt (exit 4).
- Verify: the JSONL stream passes the adapter's tool-free `parse_result`; the
  thread's own rollout (`CODEX_HOME/sessions/.../rollout-*-<thread>.jsonl`)
  shows the requested model and effort in `turn_context` and
  `thread_settings_applied`, no tool call items, and the usage bucket in
  `token_count.rate_limits.limit_id`; a second app-server read shows the same
  account, profile, CLI version and catalog.
- Receipt: `%LOCALAPPDATA%/SimonK/vibe/codex-probe/<model>@<effort>.json` with
  requested and effective model and effort, service tier, account and profile
  refs, CLI version, catalog digest, bucket, usage before and after, token
  counts, the canary prompt and answer (`matches_expected` is information, not a
  quality score) and `valid_until`.
- Validity: 24 hours, or until the CLI version or model catalog changes,
  whichever comes first. Usage is re-read on every collection (15-minute
  window); the receipt only attests the account, model, effort and bucket
  binding, which a CLI update or catalog change can move.
- Binding: with a fresh matching receipt, `runtime_collect` clears
  generation-probe, model-billing and model-quota-binding, binds quota to the
  receipt's bucket in the fresh observation, sets `effort_by_demand` to the
  probed effort (xhigh when probed), keeps the catalog's `transport_efforts`
  (billing and the bucket are per model, and the `KOREAN_PROSE` length ladder
  runs below the ranked effort; `probe.efforts` names what ran), and declares
  capabilities code, reasoning and writing (no
  research or vision: the lane is tool-free text). It clears task-policy when
  the policy in effect ranks the model, and only then sets `available=true`.
  `quota.expires_at` is the earlier of the bucket reset and the receipt expiry.
  A stale, mismatched or missing receipt leaves the metadata-only candidate as
  it was, with a `probe` diagnostic.

## Guarded Codex CLI adapter

`execute_codex_cli.py` is a source-only, one-send read-only `kind=llm` path for
Codex. It accepts no skill/software binding, writes, independent reviewer node
or arbitrary dependent node. A canonical debate opening, own rebuttal or judge
may use it after the registered, verified, settled predecessor artifacts and
explicit cross-vendor transfer authorization are bound. It reuses the same
task/acceptance and Store as Claude, not a second budget.

D-131 permits independent Sol and Astra nodes in the same run. Sol handles daily implementation, first review
and documents. Astra at xhigh handles design, multistep debugging, research, agent tasks and final review.
Both share the Codex allowance. Each output requires test evidence or an independent vendor's review
(check stubs, invented facts and out-of-scope changes).
The Codex CLI adapter remains read-only. Use a verified host for edits with the required independent reviewer.
Native Orca coding rounds retain their two security gates and G1 writer/vendor separation.

The node's `cli` manifest pins absolute `codex.exe` bytes, private canonical
`cwd`, actual `CODEX_HOME` profile path, opaque profile/account references,
and separate private `result_path` (`.jsonl`) and `content_path` (`.txt`). Both
artifacts must be directly inside the verified private `cwd`; nested or external
directories, including a watched Bot bus or public repository, are rejected.
Use the same certificate shape as the Claude adapter. Codex is judged by
included usage like every other vendor (D-74): the route quota must be fresh and
under the 85 percent ceiling, and the fresh account observation must not report
a reached rate limit or spend control (`CODEX_USAGE_LIMIT_REACHED`). A credit
balance never blocks. A fresh model/list and ChatGPT account observation must
agree with the pinned profile and route; their metadata does not establish
model inclusion or a USD 0 invoice.

After a Store claim, the adapter repeats the account/model and certificate
checks, persists the original predecessor-input digest, then runs the pinned
native CLI once with `codex exec --json --ephemeral --ignore-user-config --ignore-rules
--disable hooks --disable apps --disable plugins --skip-git-repo-check
--sandbox read-only -C <private-cwd> -m <model>
-c model_reasoning_effort=<effort> -`. The three `--disable` flags (D-130) keep
profile hooks and plugin skills out of the one tool-free turn: on this PC they
added warning items (`error` type: a clamped hook timeout, the skills context
budget) that the parser rightly rejects, so every real send failed. The profile's
PreToolUse guards do not run in this lane; the read-only sandbox and the
tool-activity rejection remain. The bounded task is piped on stdin,
not put in the process command line. The child environment is allowlisted and
sets the pinned `CODEX_HOME`, never forwarding an API key. No wrapper, API/OSS
fallback, broad workspace grant or approval bypass is permitted. This is a
read-only sandbox, not a guarantee that the model cannot attempt a read or
network tool; select only reviewed transferable input. Unknown JSONL items,
tool activity, failed turns, changed account or ambiguous output stay uncertain
without a new request ID or automatic retry.

Only a single JSONL `thread.started`/`turn.started`/final assistant message/
`turn.completed` sequence is accepted. The private raw trace and final UTF-8
content are hashed into the Store; on reentry only those original artifacts are
inspected. CLI flag acceptance is recorded as such, **not** proof of the
provider-internal resolved model or reasoning effort. Output remains unverified,
additional charge remains null and successors stay blocked until a separate
real billing receipt, output acceptance and any required independent reviews
are recorded. The current source tests use a fake transport only; there has
been no operational Codex generation or subscription invoice verification.

```text
python -B "<vibe>/scripts/execute_codex_cli.py" spec --plan plan.json --node opening
python -B "<vibe>/scripts/execute_codex_cli.py" dispatch --plan plan.json --node opening --db shared-runs.sqlite3 --certificate codex-cli-evidence.json
python -B "<vibe>/scripts/execute_codex_cli.py" reconcile --plan plan.json --node opening --db shared-runs.sqlite3
```

Codex CLI JSONL event shapes and tool-event caveats are documented by the
[OpenAI Codex SDK](https://github.com/openai/codex/blob/main/sdk/typescript/src/thread.ts)
and [OpenAI skill-eval guide](https://developers.openai.com/blog/eval-skills).

## Guarded Grok CLI source experiment

`execute_grok_cli.py` contains offline one-send and trace-parsing mechanics for
future review. `NATIVE_DISPATCH_ENABLED=False` prevents native construction and
the planner excludes `grok/cli`, so this is **not an operational adapter**.
Synthetic fake-transport tests exercise a registered plan and Store without
spending usage. No Grok generation or subscription invoice was verified.

The prototype pins native executable bytes, profile and account references,
private prompt/trace/content paths, and a fresh certificate. It repeats
pre-send checks, writes the prompt privately, records a transport capture hash
before accepting a trace, and never retries an uncertain send. Its synthetic
result remains unverified with `actual_usd=null`; CLI effort flags do not prove
the provider's internal effort or a zero-dollar bill.

Operational activation is blocked by five unresolved facts:

1. The public ACP billing response lacks an account ID, so the existing
   collector cannot bind the current account to the certificate.
2. An effective model `api_key` override can supersede OAuth. The prototype's
   after-send `apiKeySource` check is too late to prevent a paid request.
3. Effective hooks may execute commands or HTTP requests even with an empty
   model tool allowlist. MCP/plugin listing is not a hook/config proof.
4. Windows `--sandbox read-only` may fail open, and canonical non-Git paths do
   not prove private ACLs for `cwd` or `GROK_HOME` session transcripts.
5. `streaming-messages-json` can zero-fill incomplete usage; numeric token
   fields are not a complete ledger or billing receipt.

Do not remove the native hold or add `grok/cli` to the planner until these
are solved with pre-send evidence, regression tests and independent review.
See xAI's official [headless](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/14-headless-mode.md),
[configuration](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/05-configuration.md),
[hooks](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/10-hooks.md) and
[sandbox](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/18-sandbox.md) guides.

## Guarded Orca adapter

`execute_orca.py` is a one-shot local transport, not a scheduler. Read the
installed version-matched Orca orchestration guide first. This initial adapter
supports only registered Claude/Codex lanes whose effort_style is flag. Grok,
Antigravity, remote placements, prompt-keyword/ultracode lanes and automatic
retry/fallback are deliberately unsupported. It creates no Run, Task, workspace
or terminal outside the single guarded worker-start. It requires a unique
existing native Run/Task and exact workspace. The central guarded preparation
lifecycle for these resources is not yet implemented. If an independently
reviewed, authorized preparation path and its evidence are absent, block this
node; do not revive raw run-create/task-create helpers as a workaround. Read
the native contract to interpret supplied resources, not as blanket authority
to create them. Do not reuse a Task with any previous Dispatch.

Each request node preserves an `orca` manifest in its registered plan:

```json
{"run_id":"native-run", "task_id":"native-task",
 "worktree_id":"exact-native-workspace-id", "worktree_path":"absolute-resolved-path",
 "workspace_instance":"native-instance-id",
 "executable":"absolute-native-orca-executable", "executable_sha256":"sha256",
 "runtime_id":"observed-runtime-id", "app_version":"observed-app-version",
 "account_ref":"opaque-account-reference", "profile_ref":"opaque-launch-profile",
 "guards":{"quota_checked_vendors":["claude","codex","grok","gemini"], "quota_states":{}}}
```

These are placeholders, not runtime facts. Supply actual quota_states and all
normal plan inputs from evidence. The entire plan still passes the legacy
policy, dependency, quota and budget guards. Plan registration durably fixes
the manifest, route and spec intent before the first claim. Use
`execute_orca.py spec --plan plan.json --node ID` to print the exact Task spec;
it includes the complete node intent, skill paths and handoff, excluding only
transport fields and planner diagnostics. It only prints the spec; it does not
set a native Task. A reviewed preparation path must establish that exact spec
on the native Task before dispatch. No unrelated prompt is accepted at send time.

Security-gate fallback (hub D-102): when every Daybreak Orca candidate offered
for the `security-artifact-gate` step was rejected because the model cannot
stand, and the step is routed to `gpt-6.3-astra` (D-142), the planner writes
`gate_fallback` on that step (pinned lane, fallback lane and effort, reasons).
Only the planner writes it; a `gate_fallback` in a request step is dropped. It
follows the route, so it is excluded from the task-intent digest and from the
Task spec, and it is covered by `plan_digest`. `prepare_orca` and
`execute_orca` re-check it and stop with `ORCA_PLAN_GUARD` when it does not
match the lane table or the step's own rejection list. The rules and limits are
in the security artifact gate reference.

The coordinator supplies a separate certificate for the exact Orca launch
account/profile, not a generic subscription label or direct-CLI login. Required
fields are verified=true, binding_sha256 (`binding_digest(plan, node_id)`),
account_ref, profile_ref, observed_at, valid_until, billing (exact route billing
object) and a nonempty evidence array. Evidence must establish model inclusion,
quota, the launch profile/account mapping and disabled overage/API fallback for
a subscription route. No helper creates or upgrades this certificate. Unknown
facts block dispatch; do not relabel metadata-only observations as verified.
The certificate is trusted coordinator evidence, not a cryptographic provider
attestation or an atomic lock on external account settings. Profile changes
require revalidation. There is no claim of a provider-enforced spend cap.

New sends also require `certificate.request_identity`, separate from account
proof. It must contain `contract="caller-chosen-uuid-first-worker-start-v1"`,
`supported=true`, nonempty `evidence`, fresh `observed_at`, future `valid_until`,
and exact `binding_sha256`, `runtime_id`, `app_version`, `executable_sha256`.
This is a local coordinator-evidence schema, **not an Orca capability name**.
Evidence must establish that the pinned native runtime supports a caller-chosen
UUID on the **first** worker-start. General retry support or UUID syntax alone
does not establish that. Missing/unknown/mismatched evidence blocks before the
first native read and before claim. No helper manufactures this certificate.
Installed Orca 1.4.206 server-source inspection now establishes first-use UUID
handling, scoped by `(callerFingerprint, requestId)`, plus same-payload replay
and mismatch rejection. This does not establish that the running runtime loaded
those inspected bytes or prove account/cost/owned-caller readiness. New native
sends remain on hold until those operational bindings are verified. Fixture proofs
are synthetic test inputs, not operational evidence or authorization.

The adapter deterministically derives a UUID5 from the complete binding with
the versioned `simonk:vibe:orca:worker-start:v1:` prefix and URL namespace.
Previously persisted exact `vibe-orca-<binding_digest>` intents are recognized
only for lookup/reconciliation. Their request ID, dispatch ID, history and
reservations are never rewritten, released or resent under a new UUID. Both
formats for one current run/node/plan, or an unrelated ID, fail closed. The
ready-wave consumer shares this exact classification; a legacy unresolved
sibling forces lookup-only for that whole invocation. Existing intents can
still reconcile without the new first-use certificate. No worker found means
uncertain, never permission to issue a fresh request.

```text
python "<skill>/scripts/execute_orca.py" dispatch --plan plan.json --node ID --db shared-runs.sqlite3 --certificate account-proof.json
python "<skill>/scripts/execute_orca.py" reconcile --plan plan.json --node ID --db shared-runs.sqlite3
```

Before sending, the adapter compares the pinned executable hash, runtime ID and
version, native Task ID/spec, and native workspace ID/path/local host/instance.
It repeats freshness checks after these reads and after its internal claim.
Only that call's fresh claim permits one worker-start with an exact `id:`
workspace selector and stable --retry-request identity. A persisted true flag,
timeout, nonzero CLI exit or missing lookup cannot authorize another send.
Repeated dispatch calls and reconcile use only task-list, worker-list,
worker-show, worker-read, status and worktree show. Missing/ambiguous/incomplete
lookup stays uncertain. Pagination is bounded and incomplete pages fail closed.
Orca --retry-request is additional deduplication, not exactly-once proof.

`worker-show` structured launch.requested/effective must both match. Effective
settings prove Orca's applied launch configuration, not the internal reasoning
of a model or a provider invoice. Missing/mismatched settings remain uncertain
and can be observed again later. Task/Dispatch completion requires matching
native identity, worker state, dispatch status and projection outcome; PTY exit
or prose claiming success is insufficient. It never calls settle or verify.

Worker output is read in a bounded call, but raw text, cursor, provider errors
and tool inputs are not copied into stdout or the DB: arbitrary prose can
contain credentials. Returned metadata includes a digest, completeness and
warning flags, text byte count and a native read argv. The coordinator must
inspect the actual result through that authorized reader, handle clipping and
then attach acceptance evidence. A digest is not content acceptance. Unknown
actual cost retains the reservation even after native success.

The adapter uses routing's argv builder and full-plan guards, but not its
legacy PATH-resolved run_orca runner. Its separate native runner fixes the
executable for this run and stops its own CLI client when stdout exceeds 1 MiB
or a call exceeds 45 seconds. It never kills the Orca-owned worker process tree.
The runtime can still accept work after a client timeout; lookup remains the
only automatic recovery. No stop, abandon, release, retry, payment, reset,
installation or worktree deletion is automatic. After accepted settlement the
coordinator still owes the cleanup decision required by the Orca guide.
Legacy `kill_worker.py` is now an inert retired entrypoint. Every invocation,
including no arguments, former preview, `--handle`, `--dispatch`, `--kill`,
`--fence`, mixed help or force options, returns nonzero with no process/native
access. Only standalone `--help` or `-h` returns zero as documentation. The fixed
error `LEGACY_WORKER_TERMINATION_DISABLED` and `termination_verified=false`
are not a cleanup receipt or budget settlement. Old imported process helpers
and the mutable home routing import are removed; there is no env/force override.
Historical examples must not be redirected to an old installed copy.

The old environment match was not ownership: it allowed a handle to bypass the
dispatch lookup, ignored unreadable processes and could report success even
when native fencing failed. Pair validation alone cannot fix process lineage or
identity races. No diagnostic here now scans environments or concludes that an
unreadable process is absent. This retirement does **not** satisfy G8 or implement
termination automation. Raw worker-stop remains disabled too.

Installed Orca 1.4.206 code/guide inspection distinguishes official supervised
stop from the retired OS-tree killer: `worker-stop` fences a Dispatch and closes
its exact proven owned supervised terminal; an unsupervised/context-only
Dispatch can be fenced without stopping a process. A `stop_unknown` result is
not a proven exit. Native CLI success alone therefore is not sufficient either.
These are package-source observations, not proof of loaded runtime identity or
all descendant processes being dead.

A future native stop adapter needs explicit exact-target authorization, the
Store-bound run/node/attempt/native Dispatch, pinned runtime/executable/workspace,
verified owned caller scope and a durable stop request identity. It must inspect
typed stop receipts and matching post-state, distinguish fenced-only/unknown
from a proven supervised stop, and keep unknown cost reserved. No such adapter
ships in this unit. Never replace it with psutil, PID/ENV matching, manual raw
commands or a synthetic certificate. Do not kill, submit input, release or resend
automatically to resolve uncertainty. Stop is not output acceptance or settlement.

This adapter assumes cooperating coordinators share the same DB and own the
unique native Task. It cannot stop another tool/user from editing the native
Task, changing account settings, or independently launching its own worker.
Those external races need reconciliation, not a claim of global exactly-once.
Offline fixtures cover crashes, concurrency, mismatched identity, output limits
and missing evidence; they are not live provider generation or billing tests.
Adapter tests deny process launch before imports and during each case except
three exact `python -I -S -c` pipe fixtures. Wave unit tests deny all children;
its three shell integration cases are separate, default-skipped tests requiring
`VIBE_REVIEWED_SHELL_INTEGRATION=1` after independent isolation review. Setting
that flag is not a sandbox or spending approval. Keep it unset for offline
validation under the current hold. A reported skip is not a passed integration.

## Preparation journal and host-injected core (schema 2/3; native bridge pending)

`run_state.Store` now exposes a preparation lifecycle, not a native Run/Task
creator. `execute_orca.py` still accepts already-bound Tasks only; there is no
operational `prepare` command or automated native preparation yet. The library
`prepare_orca.py` connects this journal to a host-injected protocol core, not an
implemented native bridge. This section supersedes
older statements that **all** preparation state is unimplemented, not the
remaining prohibition on ad-hoc Run/Task creation or manual preclaim.

An operational schema migration requires explicit review/authorization, a
validated backup and quiesced old coordinators. Existing `init` remains schema1;
only `run_state.py --db <same-shared-db> upgrade-preparations --approval-ref <ref>`
opts into additive schema2. It never changes the grant, existing runs/attempts,
or a profile. Old schema1-only code rejects schema2; do not downgrade user_version
or create an alternative DB to evade holds. **No operational migration has been
performed by the development fixture tests.**

The trusted coordinator API is:

1. `begin_preparation(draft, caller)`: ready, fresh, all-Orca Claude/Codex draft,
   with native `run_id`/`task_id` absent (not fabricated placeholders). Nodes must
   share exact runtime/executable/workspace/guard pins. Full-plan attempt reserves,
   prior spend and external holds enter shared budget accounting atomically.
   No ordinary `runs` row exists yet; public registration of that run ID is fenced.
2. `preparation_intent(run, "run"|"task:<node>", caller)`: derive and persist exact
   canonical argv and stable UUID before returning `send_allowed=true` once.
   Tasks reference positively bound native dependencies and the same spec renderer
   as dispatch. Re-entry, restart or concurrent claims return false with the same
   identity; never execute a stored true response. An absent receipt is unknown.
3. `observe_preparation(...)`: accept coordinator-verified matching
   `operation_sha256`, immutable native ID, fresh time, evidence, non-generating
   metadata and actual cost exactly zero. Unknown observations retain hold/slot
   and block further new operations until reconciled. Missing/positive cost is not
   relabeled as zero. Global `actual_total_usd` is null while metadata intents are
   unresolved; `unknown_attempts` also counts those metadata operations.
4. `finalize_preparation(...)`: require all operations bound, fresh exact
   `bound_sha256` proof, `scope_verified`, `no_workers`, `non_generating`, verified
   zero actual metadata cost and evidence. Store injects **only** native Run/Task
   IDs into its current validation plan (the original draft until renewed),
   revalidates/re-hashes, and transfers the preparation
   hold into ordinary run/node reservations in one transaction. Any failure rolls
   back both sides. It neither claims workers nor verifies their outputs.

Default owned-v1 `caller` has exactly `handle` and `identity_sha256`. The latter must fingerprint
the verified transport/runtime/owned-coordinator scope; a made-up digest or
`--from` handle is not ownership proof. Orca's receipt key is caller-scoped, not
globally scoped by UUID. All cooperating callers must use this same DB. Raw
native receipts must pass the protocol core's scope/ownership/spec/dependency
checks before entering these trusted observation APIs. These local proof fields
are **not** an Orca response schema or cryptographic attestation.

There are at most grant.parallel unfinished preparations, including zero-cost
and uncertain ones. A caller handle or identity cannot own another unfinished
preparation or registered-but-active run. Finalization does not release that
caller fence while the ordinary run remains active. Native IDs have exclusive
same-DB owners, including manual bound registrations and registered/closed
history: a Run belongs to one logical run, a Task to one logical run/node.
Even identical IDs on different runtimes are conservatively fenced; this is
not a claim that Orca IDs are globally unique. Fresh native current-Run and
owned-pane checks are still mandatory; local closure is not native cleanup.
Admission verifies the full DAG, at most32 Task nodes and
worst-length journal serialization <=768KiB and final-plan projection <=1MiB;
each observation/final proof is
<=4096 UTF-8 JSON bytes. There is no automatic expiry, cancellation, budget
release, UUID reset or draft rewrite. Expired drafts retain their reservation;
the explicit schema3 validation overlay below is not permission to create another
run. `snapshot.preparations` exposes these holds separately from ordinary runs;
the global budget includes them. The existing `accounts` view covers registered
node/attempt reserves only, not preparation-level holds.

The default owned-v1 preparation core validates coordinator evidence of zero-cost,
non-generating execution and pinned first-use Run/Task request support before
**any** native call. It must prove the caller owns the pane and refuse an unrelated
current Run: installed run-create can unbind that pane's previous Run. Persisted
intent comes before each send, with readback/recovery via exact caller-scoped
receipts and Run/Task evidence. Native mutations/receipt completion are separate
transactions, so partial Run/DAG state is expected after a crash. Missing,
pending, pruned or ambiguous receipts never authorize replacement UUIDs.

### Host-injected preparation protocol core — not an operational CLI

`PreparationAdapter(store, host, clock)` provides `begin(draft)`,
`prepare_one(draft, "run"|"task:<node>")`, `reconcile(draft)` and
`finalize(draft)`. This is a library with **no main/CLI, JSON certificate factory,
default host or raw Orca fallback**. No helper builds operational evidence.
Do not implement a bridge by returning fixture certificates or merely copying
the inherited environment into the old subprocess runner.

The trusted host's in-process `open(expected)` returns an exclusive owned local
session with an immutable `scope_id`, `attest()`, `read_exact(tuple_argv)` and
`mutate_exact(tuple_argv)`. Open/attest must not spawn processes, discover/read
credentials, change profiles or generate provider requests. Before operational
use, the host must independently prove bounded I/O, fixed executable/hash,
fixed local runtime/transport/user-data context, startup isolation, owned pane
and process incarnation, exclusive mutation authority, matching loaded/inspected
server bytes, first-use UUID support and zero incremental metadata cost. This
bridge is **not shipped**; its Python interface cannot authenticate assertions.

Expected binding includes the draft digest and exact runtime/app/executable/
workspace pins. Attestation contract `owned-local-orca-preparation-v1` includes
that digest, scope_id, fresh observed_at/future valid_until, nonempty evidence,
verified/owned/exclusive/startup_reviewed/non_generating/first_use_uuid=true and
actual_usd exactly zero. Its immutable context contains those pins plus local
target, handle, pane_key, process_incarnation, transport_id, and equal 64-hex
loaded_server_sha256/inspected_server_sha256. Caller identity is the digest of
that whole context, not a claim that `--from` authenticates the process.
All of this is a **local trusted-host contract**, not fields or capabilities
advertised by native Orca.

Attestation also carries `request_identity` with contract
`caller-chosen-uuid-first-run-task-create-v1`, exact methods
`orchestration.runCreate`, `orchestration.taskCreate`, `orchestration.requestShow`,
matching runtime_id/app_version/server_sha256 and separate nonempty evidence.
The enclosing fresh proof binds it to this owned session and loaded server.
Worker-start-only UUID evidence or a generic first-use boolean is insufficient.
The worker-launch-preferences capability is not required or accepted as proof
of metadata preparation support; actual worker dispatch retains its own gate.

Each session reply wraps the unchanged native JSON envelope as
`{scope_id, context_sha256, envelope}`. The core checks the host context before
and after every call and native `_meta.runtimeId`. Only exact fixed status,
worktree show, current/show Run, full task-list, empty worker-list and saved
request-show lookups are expressible by its read transport. The only mutations
are the freshly claimed, byte-for-byte stored Run/Task creation argv, including
one `--json`. No worker start/stop, run-use, task-update, input or payment command
is forwarded. Re-checking current Run and graph after intent prevents a changed
pane association from being silently rebound; exclusivity still needs the host.

Every new mutation first reconciles all existing operations. A newly missing
receipt on a historically complete operation blocks the next send, even though
the Store correctly preserves the completed historical binding. Recovery
invocations never add another operation, including when lookup just recovered
the old one. Crash-before-send can remain unresolved indefinitely: receipt
absence is not non-effect proof and no new UUID or automatic reservation release
is provided. Finalization repeats the full receipt/resource graph and no-worker
checks, then uses Store's atomic IDs-only projection; it does not dispatch.

Native 1.4.206 `request-show` has no `--from`, and exposes no caller fingerprint.
The checked host session must establish same-caller scope independently.
Completed receipt method/requestId and stored mutation requestId must match;
Run current/show must match objective, coordinator handle, numeric legacy=0 and
generation=1. Task list is unpaginated: require exact count and unique IDs, full
spec/title/deps (native deps is JSON TEXT), no parent/Dispatch, ready root Tasks
and pending dependent Tasks. This restricted core also requires positive matching
Task created_by handle/pane/process/run-generation. Native provenance fields
can be null: null stays **unknown**, not a fabricated match. Missing provenance,
changed generation, extra Tasks, any worker, partial list or pruned receipt blocks
progress. This deliberate limitation is not general native preparation support.

Without a fresh validation overlay, stale drafts may reconcile using fresh
owned-session observations but cannot create more operations or finalize.
Registry-changing rebase and native caller cleanup remain unimplemented.
A session must remain valid/exclusive for the whole invocation;
retention/release belongs to the future reviewed host integration, not this core.

### Opt-in observable local preparation (v2; native bridge still pending)

The user may explicitly trust the current PC's Orca runtime and choose observed
session/Run/Task/request consistency instead of process ownership or loaded-code
attestation. This is a different assurance contract, not a successful v1 proof.
Select it only through `PreparationAdapter(store, host, clock,
contract="observable-local-orca-preparation-v2", approval_ref=<user-decision-ref>)`.
Unknown contracts, missing approval and automatic v1-to-v2 fallback are rejected.
The default v1 and its valid caller/argv/UUID bytes remain unchanged.

The host open request includes the contract and approval_ref. Its immutable
context must carry the same two values, all existing local runtime/executable/
workspace pins, an observed ambient managed handle and transport identifier.
Pane key and process incarnation must be present but may be null. Require an
inspected_server_sha256 at-rest review pin and explicit loaded_server_sha256=null.
Do not copy the disk hash into the loaded field. This is trusted local metadata,
not proof against another process controlled by the same OS user.

The proof retains draft/scope/freshness/evidence/startup_reviewed/non_generating/
first_use_uuid and actual_usd=0. Instead of owned/exclusive it explicitly asserts
local_runtime_trusted and coordinator_serialized. Serialization covers this
coordinator's cooperating Store users, not global exclusive control of Orca.
The request_identity method list/runtime/app binding is unchanged, but v2 uses
`basis="at-rest-unloaded"` and `reviewed_package_sha256` matching the inspected
pin; the v1 `server_sha256` field is forbidden. This proof is not generated by a
JSON factory or authenticated by Python. Never substitute synthetic fixtures.

Trust approval alone allows **no native call**. Before begin, every native read,
every mutation, its response and finalization, the proof needs a separate exact
`effects_grant` with these fields:

| Field | Required meaning |
| --- | --- |
| approval_ref | Separate actual effects approval, not the trust decision reference |
| authorized | True only after reviewing and authorizing the permitted read effects |
| draft_digest / context_sha256 | Exact immutable draft and complete context digest |
| observed_at / valid_until / evidence | Fresh scoped authority and supporting review, never guessed |
| read_methods | Exact ordered READ_METHODS from prepare_orca.py, including workerList |
| mutation_methods | Empty for read-only recovery; exactly runCreate and taskCreate to authorize new metadata writes |
| accepted_effects | Exact INITIALIZATION_EFFECTS list from prepare_orca.py |
| external_transmission / generation / installation | All false, independent prohibited effects |

The initialization list covers DB open/create, schema migration, federation relay
startup, restored-message repoint scheduling and repository/status probes. This
list is an admission boundary, **not proof that all installed startup/read paths
have already been audited**. In particular worker-list and identity fallback
effects still need version-matched review before a live grant can be issued.
Relay startup must not imply permission to transmit. If external transmission,
unreviewed probes or any other unapproved effect cannot be excluded in the actual
runtime, do not issue this grant. User trust approval is not DB migration,
credentials, external delivery, model generation or a spending authorization.
No operational grant, DB initialization or native preparation has been performed
by these source fixtures. Open/attest remain in-process and non-generating.

V2 persists an exact four-key caller: handle, identity_sha256, contract and
approval_ref. Contract and decision stay visible in the Store instead of only
inside an opaque hash. Canonical Run/Task creation argv omits --from so the CLI
uses its managed-context resolution path. The UUID namespace is explicitly
`simonk:vibe:orca:preparation:v2:`; v1 remains `...:v1:`. Existing preparations
cannot switch contracts or approval references. Their UUIDs, reservations and
unknown effects are never migrated, cleared or resent. A new run is not a way
around the existing caller fence or unresolved budget reservation.

Use run-current without --from and task-list without --run/--from. The former's
ambient caller and the latter's current-consumer fence are part of this lower-
assurance protocol; a named inspection alone is insufficient. Exact Run ID,
objective, coordinator_handle, generation1, receipt UUID/method, Task spec/title/
deps/parent/status, full graph and empty worker checks still apply. Scope/runtime
correlation wrappers do not authenticate the caller. Public receipt namespace is
PC-local/shared: another same-user process with the exact same UUID and payload
cannot be distinguished through these public results. This limitation is accepted
only by the explicit PC-trust decision, not described as global exactly-once.

Task created_by_terminal_handle must match the observed handle. The three pane,
process and generation provenance fields must exist with null or the correct
string/integer type. Receipt and resource values must agree exactly. Non-null
values must match the observed context/current Run; a non-null value with unknown
context is rejected. Matching nulls remain unobserved, not verified ownership.
Missing fields, booleans used as generation, contradictory observations or
unexpected Tasks/workers block progress. No-workers is not weakened to an empty
Task assignee field. Read-only effects authority permits receipt/resource recovery
and local finalization of an already bound graph, but no new native intent or
send. Recheck mutation authority before creating an intent and immediately before
the actual send. If revoked after intent, retain that UUID and budget hold for
lookup-only recovery. Losing read authority blocks even lookup without changing
the original intent; a failed lookup does not permit reissue.

Persisted observation/final evidence names the trust contract, trust approval,
last-checked effects approval and observed session, with ownership/loaded-code
explicitly unproven. It never emits the v1 owned-session label. Full budget holds,
freshness overlays, exact one-send claims, receipt/resource reconciliation and
IDs-only atomic finalization are shared unchanged. Worker dispatch/account
certificates and safe-stop requirements remain separate and are not upgraded by
observable preparation. Actual native bridge, effects audit, installation and
live model/cost tests remain incomplete.

### Explicit freshness overlay (schema 3; source-only)

After authorized backup and coordinator quiescence, the separate command
`run_state.py --db <same-shared-db> upgrade-preparation-refresh --approval-ref <ref>`
upgrades **schema2 to schema3**. It adds only `preparation_validations` with plan,
revision and proof, leaving all original preparation rows and grants unchanged.
`init` still creates schema1; ordinary preparation does not auto-upgrade.
Old schema2 readers reject schema3. Do not downgrade `user_version`, remove this
table, reset UUIDs, release holds or switch DBs to recover. No operational DB has
been migrated by these fixtures; database rollback needs a separate reviewed
procedure that preserves any subsequent reservations/native effects.

The coordinator must rerun the central planner against **newly observed** runtime,
quota, billing and applicable alias/access/quote evidence. Supplying a plan with
edited timestamps is not revalidation. The source core cannot authenticate the
coordinator's assertions or recover alias/access evidence omitted from a plan.
The actual owned-host bridge and zero-additional-cost evidence remain required.

`renew_preparation(run, fresh_plan, caller, proof)` accepts only the same original
intent. Canonical JSON comparison masks exactly `planned_at`, derived
`plan_digest`, and each route's `runtime_observed_at`, `quota.observed_at`,
`valid_until`. Paths must already exist. All other keys, values and numeric types
are frozen: registry identity/check time, quota usage/bucket, billing/account,
model/effort, budget, order/DAG, native pins, skills, exact task text and handoff.
Changed quota usage or registry data requires a different reviewed recovery path,
not weakening this comparison. Host-native skills are unsupported in Orca
preparation; central planning requires a host route for them.

The new plan must be ready, fresh and fit worst-ID final projection/journal
limits. Its expiry cannot exceed the unchanged registry's seven-day lifetime or
either runtime/quota observation's 900-second TTL. Observation times cannot go
backwards; a fresh observation **may shorten** expiry, and that shorter boundary
is enforced. Once the frozen registry expires, this path stays blocked. Opaque
registry SHA changes are not accepted as timestamp-only updates.

Proof fields are `verified=true`, `runtime_revalidated=true`, fresh
`observed_at`, nonempty `evidence`, original `draft_digest`, `previous_digest`,
integer `previous_revision` and new `validation_digest`. A transaction checks
caller identity, the prior digest/revision and the unchanged shared budget.
An exact replay of a committed proof/plan is idempotent. A different stale writer
loses the CAS. Renewal changes **no** operation, native ID, state, reserve, spend
or unknown-cost flag; absent/pruned/pending requests remain lookup-only.

`PreparationAdapter.renew(original_draft, fresh_plan, revalidation_evidence)` is
the trusted in-process coordinator entry. It checks the owned session, records
the proof and does **no native read or mutation**; explicit reconciliation is
still necessary. Do not construct a bridge from synthetic tests or worker data.
`preparation_validation(run, caller)` returns current plan/revision;
`preparation(run)` exposes original and validation digests/revision separately.

New intents validate this overlay atomically but derive argv/UUID/spec/native
markers from the **original draft**. A claim returns its validation digest and
revision separately from immutable operation identity. The adapter checks the
same revision and freshness again immediately before send. If changed, the
intent remains unresolved and recovery is lookup-only, not a resend. All calls
still require the documented exclusive, serialized coordinator/host scope;
SQLite CAS is not a network transaction or a provider-enforced spending cap.

Finalization on schema3 requires both `bound_sha256` and exact current
`validation_digest`/integer `validation_revision` in its final proof. It projects
existing native IDs onto the fresh overlay, then atomically transfers the same
hold to the registered run. The event records original/validation/final digests.
The native Run/Task markers remain original. Subsequent dispatch must use the
registered **final** plan and new exact account/worker-start proof bindings;
never transplant an older final plan's certificate. Registered preparations
cannot renew; ordinary registered-run refresh retains its existing contract.

Offline check: `python -B -m unittest discover -s tests -p "test_prepare*.py" -v` from this skill's
`scripts` directory. It denies subprocess launch before imports and throughout
each test; SQLite files and all proofs are temporary synthetic fixtures. It does
not test live Orca creation, the running backend, provider billing or OS isolation.

## Completion boundary

Discovery and plan tests do not prove that a provider, GUI session or Bot
transport executed successfully. Report preflight, dispatch, received output
and verified completion separately. Keep effective model/effort and actual
money null until evidence establishes them. Do not launch paid preflight calls
outside the user-approved budget. User authorization outranks skill defaults.
