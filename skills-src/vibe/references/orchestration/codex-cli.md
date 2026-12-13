# Orchestration contract: Codex probe and CLI adapter

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Direct CLI routes

- Direct CLI: Claude (`references/orchestration/claude-cli.md`) is tool-free; [Codex](#guarded-codex-cli-adapter) is read-only/no-skill. Both require exact-account subscription-only proof, one-send and verified debate transfer; a Codex predecessor needs its JSONL trace and extracted text rechecked together. Planner `ready` is not per-node dispatch proof. Neither proves actual cost/internal effort. Grok CLI (`references/orchestration/grok-cli.md`) is a disabled source experiment, not a `ready` route. AGY CLI lacks an adapter; Orca supports guarded Claude/Codex lanes only.

## Codex worker start check

Before a Codex worker start, run `python -B scripts/check_tooling.py --local-codex`. It checks the PATH-selected CLI
against its adjacent stable npm package, or recognizes the default Windows x64 standalone layout without registry/Orca
access. The standalone branch discovers metadata before execution, locks the image, metadata and path components
against writes/replacement, then verifies cached OS Authenticode trust and the OpenAI signer before one exact
`--version` call. Rejected layout/signature or changes detected before invocation request no version process; a failed
version call remains unknown. Exit 0 proves only npm non-staleness or that local signed standalone identity/version; it
does not prove latest release, fresh revocation, whole-payload integrity, account, subscription or model availability.
Exit 1 means stale and exit 2 unknown; both hold the worker. Unsupported standalone layouts/runtimes stay unknown.
Legacy npm version probing is unchanged. The full report queries npm/Orca and cannot replace local G11.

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
