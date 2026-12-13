# Vendored Skills

Skills derived from an upstream project. SimonK-stack owns these copies and the
runtime they call; nothing here depends on the upstream install any more.
Validation: relaxed for body length (E007) and TODO markers (E008) only — the
bodies are long procedural documents by design. Every other check, the
description quality gate and `evals/cases.json` still apply
(`.github/skill-ci/run_ci.py`).

## Source: [garrytan/gstack](https://github.com/garrytan/gstack) v1.91.9.0 (MIT)

Integrated in full on 2026-10-21 (hub D-117):

- Bodies follow upstream 1.91.9.0. Descriptions and versions are SimonK's.
- The runtime they call (bin scripts, browse/design/pdf tools, Chrome
  extension) lives in `~/.simonk/runtime`, installed by
  `scripts/install_runtime.py` (Windows wrapper: `scripts/windows/install-runtime.ps1`)
  from the pin in `runtime/RUNTIME.json`. Support files the skills read by
  absolute path (sections, templates, hooks, another skill's SKILL.md) live
  there too: the installer lays each skill listed here over the upstream folder
  of the same name, so those reads get the SimonK text.
  State lives in `~/.simonk/state`.
- Install and state paths are rewritten from the upstream home install to
  those folders. Update checks and auto-upgrade are off; SimonK-stack manages
  updates. The upstream upgrade skill is retired.
- Safety skills (`careful`, `freeze`, `guard`, `unfreeze`, `investigate`) also
  keep state in `~/.simonk/state` since hub D-119 (2026-10-21); the five-plugin
  safety projection moved with them. Without `CLAUDE_PLUGIN_DATA`, a boundary or
  careful rules left under the old `~/.gstack` default are still read, the next
  `/freeze` or `/unfreeze` retires that boundary, and nothing recreates the folder.
- Renamed: upstream `review` is `pr-review` (the repository already has a
  development-only `review`); upstream `open-gstack-browser` is `open-browser`.
- File-level provenance and the upstream copyright notice: repository LICENSE.

- `autoplan`
- `benchmark`
- `browse`
- `canary`
- `careful` — adapted: v1.91.9.0 + SimonK fail-closed deltas (HIGH deny,
  MEDIUM ask, internal hook failure deny; D-56). Its bin/ also vendors
  `gstack-slug` as `gstack-slug.sh`.
- `checkpoint` — earlier upstream name of `context-save`; kept for existing users.
- `codex`
- `context-restore`
- `context-save`
- `cso`
- `design-consultation`
- `design-html`
- `design-review`
- `design-shotgun`
- `deslop-shared-libs`
- `devex-review`
- `diagram`
- `document-generate`
- `document-release`
- `freeze` — adapted: v1.91.9 + SimonK Windows-path and fail-closed deltas
  ($HOME-anchored hooks, C:\ / C:/ / /c/ normalization, relative and
  unjudgeable paths deny; D-62). Its bin/ also vendors `freeze-state.sh`.
- `guard` — adapted: wiring to the SimonK `careful` and `freeze` hook scripts
  through $HOME-anchored commands (D-62).
- `health`
- `investigate` — unchanged here: still not installed from this folder (D-68).
  See the safety-skills note above.
- `land-and-deploy`
- `learn`
- `make-pdf`
- `office-hours`
- `open-browser`
- `pair-agent`
- `plan-ceo-review`
- `plan-design-review`
- `plan-devex-review`
- `plan-eng-review`
- `pr-review`
- `qa` — adapted: SimonK QA 2.1 acceptance contract used by `/vibe`; `sections/`
  and `templates/` follow upstream (read by `pr-review`, `qa-only` and `ship`).
- `qa-only`
- `retro`
- `scrape`
- `setup-browser-cookies`
- `setup-deploy`
- `ship`
- `test-audit`
- `unfreeze` — adapted: clears the boundary through the vendored
  `freeze/bin/freeze-state.sh` (D-62).

Not carried over from upstream: `ios-*` (5, SwiftUI devices), `setup-gbrain`,
`sync-gbrain`, `plan-tune`, `skillify`, `benchmark-models`, `landing-report`,
the upstream router skill and its upgrade skill, and `spec` (the SimonK plugins
already ship their own `spec`).

**Total**: 43 vendored

## Source: [epoko77-ai/im-not-ai](https://github.com/epoko77-ai/im-not-ai) v2.5.4 (MIT)

Vendored on 2026-12-13 at commit `06e8c3d63007343b04bc2640420b551dce3d27c0`:

- `humanize-korean` — Korean AI-tell rewriting (Simon 2026-12-13). Upstream git
  blobs copied byte for byte in the upstream copy-install layout: the skill
  folder, the ten runtime scripts in `scripts/`, the four Claude subagents in
  `claude-agents/` (installed to `~/.claude/agents/`), the Codex edition in
  `codex/` (`SKILL.codex.md` is installed as the Codex `SKILL.md`) and the
  upstream `LICENSE`. `UPSTREAM.json` pins the tag, commit and the SHA-256 of
  every file, and records the local patches in four files (the description
  replaced by one short `Use when` line for the W006 gate and the skill
  listing budget, D-147; one reference-to-reference
  link turned into a code span for E012; backticks dropped from eight paths
  that name upstream build scripts or files removed upstream, for the
  candidate path audit). Not carried over: the `humanize`,
  `humanize-scan` and `humanize-redo` wrapper skills, Codex launcher scripts,
  dev, web app, Gemini extension and installer files. Not a gstack skill: the
  runtime overlay skips it (no upstream folder of that name).

**Total**: 1 vendored

## Source: [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (MIT)

Vendored on 2026-05-23 (SimonK-stack `0453b502`) from what was then
`kepano/obsidian-skills`; upstream now lives at `obsidianmd/obsidian-skills`.
Copyright (c) 2026 Steph Ango (@kepano), MIT. Descriptions, versions and evals
are SimonK's; the D-145 blocked-page line in `defuddle` is a SimonK addition.

- `defuddle`
- `json-canvas`
- `obsidian-bases`
- `obsidian-cli`
- `obsidian-markdown`

**Total**: 5 vendored
