# Orchestration contract: run contract

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Ownership

The host LLM interprets the request, reads selected skills, and executes work.
`orchestrate.py` is an offline preflight/readiness helper, not an autonomous
daemon or a replacement for provider-specific dispatch. It does not fabricate
runtime observations or send tasks. The host owns one run and its budget.

The helper implements metadata
discovery, route preflight, dependency readiness and Bot result checks; the host executes its handoffs.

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

## Task classification

Classify every node by deliverable: set `task_type` from the table below, and `scale: large` for a substantial
independent piece (default `small`). Typed profiles set minimum capabilities and routine/reasoning demand; a
high-stakes node may explicitly raise demand to critical. `proc` is a legacy Orca guard label, not a claim that
planning or writing performed web research. A named, discovered Core `model-router` may supply a dated shortlist, but
`/vibe` still owns eligibility, the single budget and execution. For coding, effort and quality are separate:
`CODE_SIMPLE` starts at routine effort but requires observed quality tier 2 or higher; `CODE_COMPLEX` starts at
reasoning effort and requires tier 3. A caller may strengthen but not lower these quality floors. Quality tiers are
runtime evidence, not inferred from a model name or benchmark headline.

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

## Ranking, quota and reservation rules

Run independent Sol implementation/first-review and Astra design/debug/final-review nodes in parallel within the run's
budget and parallel cap. Accept GPT output after independent vendor review or requirement-specific test evidence.
When selecting a model or changing rank, inspect X and AI 활용 갤러리 reports on the actual task. When ambiguous,
follow applicable user experience and record disagreements and inaccessible sources within the prospective 24-hour window.


At invocation, use the model-release watch (`references/model-release-watch.md`) to refresh official-release evidence
without model calls. A Friday local check and subsequent pending checks only create candidates and unreviewed
public-post captures; they do not alter a route. For a newly released model, require a prospective 24-hour public
feedback window, exact subscription/effort evidence and same-task host tests before updating the routing policy. A
`review_ready` watch record is not a validated model, installation or merge authorization. Existing work continues on
verified routes while a new model is pending.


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

## Debate graph

A PROTOCOL §35 decision record must come from `/ai-debate` >= 0.2.0, which seats all four vendors (Claude, Codex, Grok,
Gemini via Antigravity) and records absent seats instead of simulating them; an older `/ai-debate` may simulate
positions in one host and does not qualify. The planner's five-node `debate` graph is an execution contract, not a
record: distinct LLM step IDs `proposer`, `challenger`, `proposer_rebuttal`, `challenger_rebuttal`, `judge`; rebuttals
depend on both openings, the judge on both rebuttals. Openings need different vendors and the same question, evidence
and rubric; each rebuttal keeps its opening surface/account; the judge is a separate invocation. Feed verified outputs
forward; record dispatch identities, minority view and judge verdict. Missing subscription-safe execution blocks the
node; never relabel a single-host simulation or borrow another vendor's quota.

## Completion boundary

Discovery and plan tests do not prove that a provider, GUI session or Bot
transport executed successfully. Report preflight, dispatch, received output
and verified completion separately. Keep effective model/effort and actual
money null until evidence establishes them. Do not launch paid preflight calls
outside the user-approved budget. User authorization outranks skill defaults.
