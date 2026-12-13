# Orchestration contract: coding principles and owner rules

Topic file of the /vibe orchestration contract. The index `references/orchestration.md` lists every section and
its file, including sections that this text calls "above" or "below".

## Coding steps in a plan

Coding nodes carry `principles` (D-128: simple is the best, adapted from the Karpathy guidelines): obey them and pass them
unchanged to workers. D-143 adds Simon's rules (readable code; ask `REASONING_ABSTRACT` before a wide `CODE_COMPLEX` or
`CODE_CLEANUP` change; direction-only planning; `CODE_REVIEW`/`RESEARCH`/`DESIGN_UI` panels that end in one conclusion;
`KOREAN_DOC` reports with history, to-do, easy/expert views and decision buttons), detailed in the reference below.
`CODE_REVIEW`, `RESEARCH` and `DESIGN_UI` steps carry `panel` routes (the best admitted route of every other vendor) and
`handoff.panel`: send the same question to every member in parallel, merge, debate disagreements, record one conclusion.
`CODE_COMPLEX`/`CODE_CLEANUP` handoffs name `escalate_to`. Every step lists `skill_hints` (`read`, `absent`) from the
table's Read first column: read those skills, report absent ones, never block on them; `KOREAN_PROSE` uses humanize-korean. Tangled code or file layout is its own reviewed `CODE_CLEANUP` node that preserves behavior on the
run's changed files (Anthropic code-simplifier pattern); add one after each `scale: large` coding node. Any rename, move
or deletion it reports stops automatic merging. See [coding principles](#coding-principles-and-cleanup-d-128).

## Coding principles and cleanup (D-128)

Simon (2026-11-16): "코딩하는 놈한테는 simple is the best". `compile_task_type` writes `principles` on
`CODE_COMPLEX`, `CODE_SIMPLE`, `CODE_NEW`, `CODE_FIX` (`SIMPLE_RULES`), `CODE_CLEANUP` (`CLEANUP_RULES`)
and `CODE_REVIEW` (`REVIEW_RULES`). They are task intent: part of the spec digest and the Orca Task text.
A caller may add rules, never remove the type's rules. The host obeys them for its own coding nodes.

- Feature work stays surgical: smallest plain change, no unrequested abstraction, existing layout, report
  unrelated mess. Structural debt becomes a separate `CODE_CLEANUP` node (writes true, review required,
  quality floor 3, D-106 coding order). Its scope is the files the run changed unless the node names more.
- After a `scale: large` coding node, add one `CODE_CLEANUP` node on its changed files and its review.
  Whole-repository spaghetti or file-layout work is a `CODE_CLEANUP` node only when Simon names that scope.
  Read the `refactor` and `code-health-guard` skills for it, and `deslop-shared-libs` for duplication.
- Cleanup preserves behavior (same tests before and after). Every rename, move or deletion is listed in
  the result and stops automatic merging; mass renames and deletions are existing ship stop conditions.

Sources, adapted in our own words and not installed (read 2026-11-16): the Karpathy guidelines
(`multica-ai/andrej-karpathy-skills`, formerly `forrestchang`, MIT, 233k stars) for the four coding rules;
Anthropic's `code-simplifier` agent (`anthropics/claude-plugins-official`, Apache-2.0) for the
recently-changed scope, behavior preservation and "do not over-simplify"; `cyclomatic-complexity-skill`
(`saurabhkumar8112`, Apache-2.0, 409 stars) for guard clauses, extracted functions, lookup tables and
named predicates without gaming the metric. The local `karpathy-guidelines` skill holds the long form.

### Owner rules for planning, review, research and reports (D-143)

Simon (2026-12-13, ranking editor) added rules that `compile_task_type` writes the same way:

- Coding (`SIMPLE_RULES`): code a person can read and debug quickly, plain names and control flow, no
  comment that only restates the code.
- `CODE_COMPLEX`, `CODE_CLEANUP` (`ESCALATE_RULES`): before a change that spreads across many files or
  modules, or whose direction is unclear, ask the `REASONING_ABSTRACT` route and follow its answer.
- `PLAN_ARCHITECTURE` (`PLAN_RULES`): direction, intent, purpose and structure only; implementation
  detail belongs to the coding steps.
- `CODE_REVIEW` (`REVIEW_PANEL_RULES`), `RESEARCH` (`RESEARCH_RULES`), `DESIGN_UI` (`DESIGN_RULES`):
  every ranked vendor whose measured usage admits it works on the same question; the coordinator merges
  the results, settles disagreements in a debate and records one conclusion. Review ends with the
  follow-up steps it orders; research and design collect shipped technology, apps, websites, trends,
  community opinion and success cases with links and dates, and design decides only after that.
  `CODE_REVIEW_FINAL` keeps `REVIEW_RULES`.
- `KOREAN_DOC` (`REPORT_RULES`): HTML reports keep a before-and-after history and a to-do list, explain
  with diagrams, images and motion (honoring `prefers-reduced-motion`), offer easy and expert versions
  behind a toggle, and turn each decision into buttons that assemble one copyable prompt. This applies to
  /vibe report steps; the global report grades are unchanged.

### Panels, escalation, skill hints and the Bot (D-143)

- Panel (`PANEL_TASKS`: `CODE_REVIEW`, `RESEARCH`, `DESIGN_UI`): after the ranked pick, the planner adds the best
  ranked, gated, cheapest route of every other vendor as `step.panel` (each a full route with billing and quota) and
  lists them in `selection.panel` and `handoff.panel.members`. The coordinator sends the same question to every member
  in parallel through its own transport, merges the answers, settles disagreements in a debate and records one
  conclusion. A vendor over the usage ceiling or otherwise gated is not a member; its reasons stay in
  `rejected_candidates`. Members spend included usage only, like the primary route.
- Escalation (`ESCALATE_TASKS`): `CODE_COMPLEX` and `CODE_CLEANUP` handoffs carry `escalate_to` with the current first
  rank of `REASONING_ABSTRACT`. Before a change that spreads across many files or modules, or whose direction is
  unclear, plan one `REASONING_ABSTRACT` step for that question and follow its answer.
- Skill hints: `task-fit-policy.json` `skill_hints` names the skills each task type reads first (SKILL.md's Read first
  column). The planner adds installed ones to `read_skills` and records `skill_hints.read` and `.absent`; hints never
  enter `skills`, so a missing hint never blocks a step and agy briefs stay skill-free. `KOREAN_PROSE` and `KOREAN_DOC`
  read humanize-korean (im-not-ai, D-144); `PROSE_RULES` asks for its quick rules in the brief and its polish on the
  draft before the fact-check review.
- Bot: a GUI step considers Grok Bot only when the in-effect `COMPUTER_USE` ranking lists `bot` or the step sets
  `use_bot: true` (Simon named it). Otherwise Bot candidates are rejected with `BOT_NOT_RANKED` and the step needs no
  vibe-bot skill; local tools follow the ranking.
