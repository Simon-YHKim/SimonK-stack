# Orchestration contract: Korean prose and image lanes

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Image and Korean prose routing

The model-release watch (`references/model-release-watch.md`) records the dated sources behind the table. Claude and
Codex use the same table and acceptance standard but may have different eligible routes. `IMAGE_GENERATION` compiles
to `kind=image`, never text-model `VISION`. D-121 (Simon, 2026-10-24): it runs on Codex's built-in `image_gen` under
the D-74 usage gate only (ChatGPT login, verified account, fresh `codex` usage under 85 percent, no reached limit).
Run `python scripts/execute_codex_image.py --prompt-file <brief> --out <absolute .png>` (`--transparent` for alpha):
one `codex exec`, PNG from the rollout, a receipt beside it, no retry. Exit 3 is a usage refusal; never switch to a
paid image API; the D-32 `host-image` adapter stays optional. `KOREAN_PROSE` (D-126) is `kind=prose`: one Neon xhigh `agy --print` under the same gate; when it is blocked, GPT-6.3 Astra @high through the Codex CLI runner, then Sonnet 5.5 @xhigh as a subagent (D-143; the ranked effort is the ceiling, two steps lower up to 300 `length_chars`, one up to 1500). A required review step fact-checks every draft. See
the sections below.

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
