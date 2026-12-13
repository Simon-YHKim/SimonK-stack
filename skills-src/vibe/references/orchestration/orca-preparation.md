# Orchestration contract: Orca preparation

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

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
