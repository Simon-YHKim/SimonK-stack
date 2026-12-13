# Skill cards and the skill registry (D-148)

A skill card tells /vibe what a skill is for, so the planner does not depend on the skill's
description. `skill-registry.json` in this folder is generated from the cards; do not edit it.

## Where cards live

- A skill in this repo: `skills-src/<name>/vibe.json`, beside its SKILL.md.
- A skill installed from elsewhere: `references/external-skill-cards.json` (`{"schema_version": 1, "cards": {...}}`).

## Fields

Required: `role`, `task_types`, `priority`, `digest`, `visibility`, `source_sha256`. Optional and
checked only when present: `phase`, `inputs`, `outputs`, `evidence`, `portable`. Any other field is an error.

| Field | Value |
| --- | --- |
| `role` | `leaf`, `guard` (read before the work), `pipeline` (long host-only procedure), `recipe` (coordinator) |
| `task_types` | Known /vibe task types; may be empty |
| `phase` | `intake`, `plan`, `build`, `review`, `qa`, `ship` or `report` |
| `priority` | Integer 0–999; within a task type the lower number is read first, ties by name |
| `inputs`, `outputs`, `evidence` | One line each, at most 200 characters |
| `portable` | Whether the card's rules may go to a non-Claude worker |
| `digest` | Vendor-neutral rules, at most 8 lines and 1,200 characters; no `AskUserQuestion`, `Skill tool` or `Agent(` |
| `visibility` | `entry`, `named` or `vibe-only` |
| `source_sha256` | Pin of the SKILL.md the card was checked against; `null` on an external card |

The planner derives two things from the registry: the per-task skill hints (`skill_hints` on each
step) and the coordinator set (`vibe` plus every `role: recipe` skill). A node bound to a coordinator
gets `reuse_coordinator: true`. Until P5, `task-fit-policy.json` keeps its `skill_hints` table and
`--check` fails when that table differs from the cards (an extra empty row counts); change the cards,
not the table. A run that finds an invalid card or a differing table writes nothing.

In P1, gstack-derived skills (the planner's `gstack` flag) are `role: pipeline` and `portable: false`,
coordinators are `role: recipe`, and every digest is empty.

## Hash rule

`source_sha256` is the SHA-256 of the SKILL.md text with line endings changed to LF and the
source text of the top-level `description` and `when_to_use` entries removed (key, value and its
continuation lines; quoted keys and a space before the colon count). Every other byte stays, so a
comment next to the description is still pinned. A
description-only edit leaves the card current. Any other edit, to the body or to other frontmatter
such as `allowed-tools` or `version`, makes the card stale and fails `--check`.

## Commands

Run from the repo root:

```text
python -B skills-src/vibe/scripts/sync_skill_registry.py                       # validate cards, rewrite the registry
python -B skills-src/vibe/scripts/sync_skill_registry.py --check               # CI: exit 1 on an invalid or stale card or any drift
python -B skills-src/vibe/scripts/sync_skill_registry.py --refresh NAME        # show what changed since NAME's pin
python -B skills-src/vibe/scripts/sync_skill_registry.py --refresh NAME --repin
```

`NAME` is one skill directory name (`[a-z0-9][a-z0-9-]*`); a path, or a card reached through a link,
is refused, so `--repin` never writes outside `skills-src`. `--refresh` prints the diff between the
pinned SKILL.md (found anywhere in the file's Git history) and the current one,
and exits 1. Read it, update the card if the change alters what the card says, and only then rerun
with `--repin`. Re-pinning without reading the diff defeats the check.
