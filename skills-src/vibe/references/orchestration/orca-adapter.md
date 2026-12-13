# Orchestration contract: Orca adapter

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Orca worker steps

- Orca: read the Orca workflow (`references/orca-workflow.md`). Validate the entire
  assignment plan, then use `scripts/execute_orca.py` with the guarded adapter
  contract in [Guarded Orca adapter](#guarded-orca-adapter). Its first version
  covers local Claude/Codex flag-effort lanes only. D-131 registers both 6.2 lanes, retires 6.1 and preserves native G1/certificate gates. It calls claim internally;
  never hand it a saved dispatch_allowed flag. Native Task/spec, workspace,
  executable and fresh account/billing evidence must match before a start.
  Reentry is lookup-only. Unsupported lanes remain blocked;
  never silently fall back to the stateless `routing.run_dispatch` primitive.
  Existing coding, independent review and both security gates remain enforced.

## Orca skills report snapshots

The full Orca skills report stores snapshots in external user state
(`LOCALAPPDATA/SimonKStack/vibe` on Windows), never the receipt-bound skill.
Before its first run, migrate an old baseline with
`python -B scripts/check_tooling.py --migrate-snapshot <old-file>`; it refuses
overwrite. Collection, migration and acknowledgement share an OS lock; timeout blocks.
After reviewing `pending_digest`, use `--ack-skills <digest>`; stale tokens fail.
Never copy into the candidate or acknowledge changes before review.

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
