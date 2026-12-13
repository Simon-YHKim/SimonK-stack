# Legacy Orca routing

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
