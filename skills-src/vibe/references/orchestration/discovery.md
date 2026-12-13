# Orchestration contract: skill discovery

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Discovery roots, inventory and coverage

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
SKILL files. Read the discovery contract below for the
CLI and trusted current-host snapshot format. Host-native skills keep their exact
qualified names and resource URIs in typed bindings, not filesystem paths.
Only the matching, freshly observed host may plan them; workers cannot inherit
the host's resource access. Discovery never establishes behavior or cost.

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
