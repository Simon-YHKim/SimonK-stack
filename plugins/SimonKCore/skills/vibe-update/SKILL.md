---
name: vibe-update
description: "Use when \"vibe 업데이트\", \"스택 업데이트 확인\" or \"vibe-update\" asks what changed on this PC for SimonK-stack, gstack, Orca, CLIs, models or plugins. Produces a Korean per-area summary and vibe-update.json; apply is limited to official installers and link repair; update-clis runs the Claude, Codex and agy updaters."
version: 0.2.2
allowed-tools:
  - Bash
  - Read
---

# vibe-update

Check whether anything the /vibe stack depends on changed, and apply only the updates that are safe to run unattended. Run it in the session that asked; it is one script, not a worker plan.

## 1. Run

```text
python -B "<skill>/scripts/vibe_update.py" check --repo <persistent SimonK-stack clone> --plugin-pins <plugin pins folder>
python -B "<skill>/scripts/vibe_update.py" check
python -B "<skill>/scripts/vibe_update.py" apply
python -B "<skill>/scripts/vibe_update.py" update-clis
```

- `check` is the default. It reads only and writes one state file, `%LOCALAPPDATA%/SimonK/vibe/vibe-update.json`. The /vibe helpers it calls keep their own files (`check_tooling.py` its Orca skill snapshot, `model_watch.py` its lock file).
- The first run needs `--repo` (an ordinary clone, never a linked worktree) and `--plugin-pins`. Both are remembered in the state file. The clone is fetched only; the script never checks out, resets or pulls it.
- `--vibe-dir` points at the installed /vibe skill when it is not the sibling `vibe` folder. `--only <area>` limits the run. `--json` prints the state document.
- Exit codes: 0 nothing changed, 1 something changed, 2 something could not be checked, 3 an apply action or a vendor updater failed.
- `update-clis` (D-152) runs only the vendors' own updaters, one after another: `claude update`, `codex update`, `agy update` (Grok is out, D-151; a CLI that is not installed is skipped). It records each version before and after. Codex installed with npm is handled first: `codex update` reinstalls the package even when nothing is newer, and npm cannot replace Codex's program files while a Codex session runs (EBUSY). So update-clis asks `npm view @openai/codex version` and skips the reinstall when the installed version is already the latest. If something newer exists while a Codex program file is in use, it waits (`deferred`, exit 2) and tries again on the next run. After a Codex version change, even one whose updater exited nonzero, it re-runs /vibe's `codex_probe.py` (its own D-74 usage gate decides; Codex routes bind to probe receipts of the exact CLI version); a probe that did not pass is retried on every later run (`codex_probe_pending`). A CLI whose version cannot be read after its update exits 2. After agy it checks that `agy usage --help` still names the subcommand /vibe reads quota with. It writes `%LOCALAPPDATA%/SimonK/vibe/vibe-cli-update.json` (last run plus the last 50 runs' changes and failures). `update-local.ps1 -Apply` registers it as the per-user scheduled task `SimonK-VendorCliUpdate-<user>` (pythonw, every six hours from 05:00 and ten minutes after logon, two-hour limit). Without a console of its own the script gives each child a hidden console, so npm and the agy installer open no window.

## 2. What each area checks

| Area | Source of truth | Reported as changed when |
|---|---|---|
| SimonK-stack | the clone's `update-local.ps1` preview, run from the fetched origin/main bytes with `-NoFetch`; CI check runs on that commit through `gh` | main is ahead of the installed commit, a physical copy differs, verification finds a problem, or agy's links or `skills.json` entry are missing |
| gstack | the clone's `RUNTIME.json` pin at origin/main (the `install_runtime.py --pin` default), upstream releases and tags | a newer stable release exists, or the installed runtime differs from the pin |
| Orca | `orca --version`, `orca skills update --all --dry-run --json`, `check_tooling.py --json` | the version moved, an Orca skill update is planned, or the Orca skill list has unreviewed changes |
| Models | `model_registry.py --check`, `sync_task_ranking.py --check`, `model_watch.py status`, `runtime_collect.py` (Codex, Grok), `agy models` | the ranking window or a routing fact expires within 48 hours, a catalog lists a model the registry does not know, a routed model left its catalog, or a model notice is ready for review. agy's `gemini-pro-orchestrator*` entries are planner+executor modes, not models: they are listed apart (`agy 전용 모드`) because /vibe is the orchestrator and agy lanes are read-only briefs, and never count as a change |
| Vendor CLIs | `claude`, `codex`, `agy`, `grok` versions; npm latest for Codex; `agy usage --help` | a version moved since the last run, Codex is behind npm (`update-clis` fixes it), or agy has no `usage` subcommand, which /vibe reads Antigravity quota with (D-152; any agy version with it is fine) |
| Skill copies | physical folders in `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills` against skills-src at the installed commit (git blob ids); a skill with `codex/SKILL.codex.md` is compared in `~/.agents/skills` against that Codex edition, as update-local installs it | a copy's bytes differ; links and `.simonk-no-install` folders are skipped |
| Third-party pins | upstream pin files in skills-src folders (repo URL plus tag or commit) | the upstream has a newer stable release than the pin |
| External plugins | insane-search (`insane-search@gptaku-plugins`, not vendored): latest GitHub release, the version in `~/.claude/plugins/installed_plugins.json`, its `[plugins."insane-search@gptaku-plugins"]` table in `~/.codex/config.toml`, the stable junction `~/.simonk/outside/insane-search` and the vendor links on it | the installed version is older, Codex no longer enables it, the stable junction is not on the newest cache version, or a vendor link is missing, broken or a real folder |

For an older insane-search the report names the update path for Simon to run: `claude plugin marketplace update gptaku-plugins`, then `claude plugin update insane-search@gptaku-plugins`, then a new session. Only the one Codex table value is read from `config.toml`.

Claude Code has no model-list command, so the Claude catalog is out of scope; Claude facts are checked through their expiry only.

## 3. What apply may do

`apply` runs the same check first, then only these actions:

1. `update-local.ps1 -Apply -Selftest` from the same reviewed main bytes, when its preview has work, a `~/.claude/skills` copy drifted or agy's setup is pending, and every check run on that main commit is green. Drifted names are added to `-PhysicalSkills` together with update-local's defaults, so the official installer replaces them and archives the old copies.
2. `orca_skills.py --orca <exe> --sync`, when Orca's dry-run plans an update. It updates only unmodified Orca skills.
3. insane-search links, without asking: point the stable junction `~/.simonk/outside/insane-search` at the highest cache version folder (compared as versions) that holds `skills/insane-search/SKILL.md`, then recreate each missing or broken vendor link on the stable junction where its parent `skills` folder exists: `~/.agents/skills` (symbolic link, junction when symlinks are not allowed), `~/.grok/skills`, `~/.gemini/skills`, `~/.gemini/antigravity/skills`. `~/.codex/skills` gets no link because Codex loads the enabled plugin. Only the link itself is removed, never recursively; a real folder at any of these paths is refused and left as it is.

After an action it re-checks the affected areas and records the result. A refused action is recorded with its reason.

It never re-pins gstack or a third-party skill (that needs a PR and review), hand-copies a skill, installs or upgrades a vendor CLI (that is `update-clis`, with the vendors' own updaters only) or a plugin, acknowledges the Orca skill snapshot, deletes a real folder, or edits routing, the registry or the ranking. Drift in `~/.agents/skills` and `~/.codex/skills` is reported only.

## 4. Safety rules

- Every child process gets `AGY_CLI_DISABLE_AUTO_UPDATE=true`; grok runs with `--no-auto-update`. The script never sends a prompt to agy and never runs a model turn; it reads `agy --version`, `agy usage --help` and `agy models` (and, in `update-clis` only, runs `agy update`), as argument lists without a shell. The only model call anywhere is `codex_probe.py`'s canary after a Codex version change, under its usage gate.
- It never reads `~/.codex/auth.json` or prints tokens. The state file holds versions, commits, model ids and findings only.
- Unknown stays unknown. A failed or unparsable check is "확인 불가" with its reason, never "그대로".

## 5. Report

Relay the stdout summary as is: one line per area, `그대로`, `바뀜(무엇)` or `확인 불가(이유)`, then the actions line. For each change, say what would fix it and who must act: an apply action, a PR (gstack or third-party re-pin, ranking), or Simon (a vendor CLI that is missing or whose updater fails, Orca snapshot acknowledgement after reading the list). For `update-clis`, relay its summary: one line per CLI (`그대로`, `a → b` or `업데이트 실패`), then the follow-up checks.
