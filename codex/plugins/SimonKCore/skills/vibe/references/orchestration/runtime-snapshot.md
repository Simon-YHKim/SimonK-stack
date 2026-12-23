# Orchestration contract: runtime snapshot

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Runtime evidence and effort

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
The bound candidate runs at its preferred receipt effort (xhigh when probed); at plan time `ranked_effort_variants()`
adds a `codex:<model>@<effort>` copy for each other effort the task's row names and a fresh receipt ran (D-150), so
probe every ranked Codex (model, effort), not only xhigh. An unprobed effort gets no seat.
Run it when Codex ranks show `MODEL_UNAVAILABLE`, and again after a CLI or model change (same canary, compare). Grok's model list is metadata only (no verified effort, account binding or inclusion). Never make a
newly announced model an active route without availability and transport evidence, or reuse old effort maps blindly.


Routine, reasoning and critical demand map to provider-specific effort values. Both the model and the transport must
support that value. The current host cannot silently switch itself to the requested model or effort: reuse it only
when its actual settings match, otherwise use a verified worker. Record requested effort separately from effective
effort; unknown stays null. Bot model/effort remains provider-managed unless a real control is verified.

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
it. Antigravity reads quota with agy's own `agy usage --json` subcommand
(D-152), never a prompt, so no agy version list gates it. The collector first
reads `agy usage --help` (agy prints help on stderr); an agy whose help does not
describe the subcommand stops with `usage-command-missing` before anything is
asked. `unsafe-usage-response` means the answer reported a turn, tokens, a
conversation or another command.

| Surface | Read-only observation | Not established |
| --- | --- | --- |
| Codex | Same app-server connection: profile match, account before/after, model/list, rate-limit and credit buckets | Generation, model-to-quota binding, disabled overage/API fallback |
| Claude | auth status --json; observed identity and subscription type | Model access, quota, per-model inclusion, extra usage |
| Claude host (`--host claude`) | This session's newest main-chain transcript turn (model, effort, entrypoint), `CLAUDE_EFFORT`, statusLine `rate_limits` via the AI Usage Widget bridge, API-key env names, plan inclusion table | Opus-family or Fable-specific limits (not in `rate_limits`), any other session |
| Grok | ACP billing; alternate method only after method-not-found; separate `--no-auto-update models` list | Model-to-account/usage binding, supported CLI efforts, subscription inclusion or overage safety; no session/prompt |
| Antigravity | `agy usage --help` names the subcommand, then `agy usage --json`: successful `usage` command, zero turns, every token counter zero, no conversation; quota groups with their listed models and buckets, `disabled` buckets apart | Account identity, model access and billing authorization |

`agy usage` ("Show account quota usage", one of agy's headless modes) reads the
plan quota without a model call: on 1.6.1 (2026-12-20) it returned `num_turns` 0,
zero tokens and an empty conversation id. A nonzero turn/token answer still fails
closed without retry; the collector cannot undo usage already reported by that
CLI. Quota comes in groups whose description lists the models that share its
weekly and five-hour limits ("Gemini Models": Neon, Carbon, Helium, Hydrogen and
the orchestrators; "Claude and GPT models"). A window applies to a lane when its
group lists that lane's model; a window without a group list falls back to the
bucket-ID rule. A `disabled` bucket (agy shows "Disabled", as the Gemini
five-hour bucket did on 2026-12-20) is neither a limit nor a reading: it is
listed under `disabled_buckets`, never counted as used or as free, and the
group's other bucket decides. One spent bucket never means the account has no
usage; the other group keeps its own reading. The agy quota is not the Gemini
app's quota at gemini.google.com/usage even on the same Google account (on
2026-12-20 the app showed 0% with a 12-23 reset while agy's Gemini weekly bucket
was spent until 12-21 08:46 KST). A passing answer adds nothing to available
model routes. Version 1.2.14 still supplies no verified account, subscription-included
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
  2026-12-23, D-153). Opus 5.6 (model-config) on Pro, Max, Ultra and Team; Sonnet 5.6, Opus 5.5 and Sonnet 5.5
  (errors: session and weekly limits are shared across all models) on Pro, Max, Ultra, Team and Enterprise. Fable 5.2 on Max and Ultra (support article 15424964:
  included up to 50% of the weekly limit, usage credits past that): the bridge's `seven_day` counts every
  model, so Fable counts as included only while `seven_day` is below 50 and only in an attended session
  (`cli`, `claude-desktop`); an unobserved `seven_day` or an Orca tab leaves it out. Haiku 5.5 has no fact as this
  session's main model; as a subagent it is included (`SUBAGENT_INCLUDED_MODELS`, D-150: the sub-agents page lists
  `haiku` among the Agent tool's models, and subagent requests count toward the same plan limits).
- Subagents (D-143, D-150): `subagent_candidates()` offers Opus, Sonnet, Fable and Haiku as
  `transport=host-subagent` (`claude:subagent:<model>`), same `host_ref`, account and usage evidence as the host
  (subagent requests count toward the same limits, code.claude.com sub-agents), efforts from the Agent tool (`low` to
  `max`), every demand at `xhigh`. At plan time `ranked_effort_variants()` adds one copy per other effort the
  task's ranked row names for that model (`claude:subagent:<model>@<effort>`, quality tier from that effort), so a
  row such as Sonnet @medium or Haiku @low matches the Agent tool call at that effort. The planner orders them right after the host for small
  steps. Its handoff carries `agent: {model, effort}`: this session runs the node through its Agent tool
  with exactly that `model` alias and `effort`, and records the model from the subagent transcript as proof.
- Alias versions (D-153): an Agent alias names a different model on different Claude Code versions (`opus` and
  `sonnet` are Opus 5.6 and Sonnet 5.6 from 2.1.354 and 5.5 before it; `fable` is Fable 5.2 from 2.1.321; `haiku` is
  Haiku 5.5 from 2.1.293). `claude_host.ALIAS_VERSIONS` holds those ranges, and `subagent_candidates()` offers a
  model only when the host transcript's `version` falls in its range; an unreadable version offers no subagent.
- Errors such as `host-not-interactive`, `host-turn-stale` or `host-effort-mismatch` give no candidate
  and exit 2, like a failed surface. A host candidate is valid only in the session that collected it.
