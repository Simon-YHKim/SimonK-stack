# Orchestration contract: Claude CLI adapter

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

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
