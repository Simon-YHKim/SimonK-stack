# Main orchestration contract

This index maps the /vibe orchestration contract. Each section lives in a topic file under
`references/orchestration/`; read only the topics a run needs, before the step named below.

## Contents

- [Ownership](#ownership)
- [Skill discovery and scoped coverage](#skill-discovery-and-scoped-coverage)
  - [Host-native instructions](#host-native-instructions)
- [Request schema](#request-schema)
- [Gstack per-run isolation](#gstack-per-run-isolation)
- [Runtime snapshot](#runtime-snapshot)
  - [One-shot metadata collection](#one-shot-metadata-collection)
  - [Claude host candidate (D-138, D-139)](#claude-host-candidate-d-138-d-139)
- [Budget and selection](#budget-and-selection)
- [Coding principles and cleanup (D-128)](#coding-principles-and-cleanup-d-128)
  - [Owner rules for planning, review, research and reports (D-143)](#owner-rules-for-planning-review-research-and-reports-d-143)
  - [Panels, escalation, skill hints and the Bot (D-143)](#panels-escalation-skill-hints-and-the-bot-d-143)
- [Execution and evidence](#execution-and-evidence)
- [Durable state and recovery](#durable-state-and-recovery)
- [QA completion gate](#qa-completion-gate)
- [Guarded Bot adapter](#guarded-bot-adapter)
- [Screen work order (D-129, D-143)](#screen-work-order-d-129-d-143)
- [Korean prose ranks (D-143)](#korean-prose-ranks-d-143)
- [ChatGPT web image lane (D-149)](#chatgpt-web-image-lane-d-149)
- [Codex image lane (D-121)](#codex-image-lane-d-121)
- [Gemini subscription brief runner (D-131)](#gemini-subscription-brief-runner-d-131)
- [Conditional host image adapter (D-32)](#conditional-host-image-adapter-d-32)
- [Guarded Claude CLI adapter](#guarded-claude-cli-adapter)
- [Codex generation probe](#codex-generation-probe)
- [Guarded Codex CLI adapter](#guarded-codex-cli-adapter)
- [Guarded Grok CLI source experiment](#guarded-grok-cli-source-experiment)
- [Guarded Orca adapter](#guarded-orca-adapter)
- [Preparation journal and host-injected core (schema 2/3; native bridge pending)](#preparation-journal-and-host-injected-core-schema-23-native-bridge-pending)
  - [Host-injected preparation protocol core — not an operational CLI](#host-injected-preparation-protocol-core--not-an-operational-cli)
  - [Opt-in observable local preparation (v2; native bridge still pending)](#opt-in-observable-local-preparation-v2-native-bridge-still-pending)
  - [Explicit freshness overlay (schema 3; source-only)](#explicit-freshness-overlay-schema-3-source-only)
- [Completion boundary](#completion-boundary)
- [Other sections in the topic files](#other-sections-in-the-topic-files)

## Ownership

Read before constructing any run: who owns the run and its budget, and what the helper does not do. File: `references/orchestration/run-contract.md`.

## Skill discovery and scoped coverage

Read before a `catalog`, `inventory`, `coverage` or `plan` scan, split-home discovery, a five-plugin candidate or protected roots (`--exclude-root`). File: `references/orchestration/discovery.md`.

### Host-native instructions

Read before binding a host-native skill or resource URI into a plan. File: `references/orchestration/discovery.md`.

## Request schema

Read before writing `request.json`: steps, budget, grants and tool cost contracts. File: `references/orchestration/run-contract.md`.

## Gstack per-run isolation

Read before a local tool node or any Gstack skill on the host or in a worker. File: `references/orchestration/gstack-isolation.md`.

## Runtime snapshot

Read before building `runtime.json`: candidate fields, efforts, billing and quota evidence. File: `references/orchestration/runtime-snapshot.md`.

### One-shot metadata collection

Read before running `runtime_collect.py`, and when a surface fails. File: `references/orchestration/runtime-snapshot.md`.

### Claude host candidate (D-138, D-139)

Read before offering this Claude session (`--host claude`) or its subagents as candidates. File: `references/orchestration/runtime-snapshot.md`.

## Budget and selection

Read before setting a budget or explaining a route choice (`selection`, ranks, usage balance). File: `references/orchestration/run-contract.md`.

## Coding principles and cleanup (D-128)

Read before running or handing off any coding or `CODE_CLEANUP` step. File: `references/orchestration/coding-principles.md`.

### Owner rules for planning, review, research and reports (D-143)

Read before a planning, review, research or `KOREAN_DOC` report step. File: `references/orchestration/coding-principles.md`.

### Panels, escalation, skill hints and the Bot (D-143)

Read before a panel, an `escalate_to` handoff or a step's `skill_hints`. File: `references/orchestration/coding-principles.md`.

## Execution and evidence

Read before saving plan or event snapshots or accepting a node's output. File: `references/orchestration/run-contract.md`.

## Durable state and recovery

Read before a reservation, dispatch intent, retry, crash recovery or settlement in `run_state.py`. File: `references/orchestration/durable-state.md`.

## QA completion gate

Read before `Store.complete` on a run with writes, coding or `qa` nodes. File: `references/orchestration/qa-completion-gate.md`.

## Guarded Bot adapter

Read before drafting a Grok Bot task or running `execute_bot.py` `dispatch`, `reconcile` or `check-result`. File: `references/orchestration/screen-work.md`.

## Screen work order (D-129, D-143)

Read before any GUI-only step. File: `references/orchestration/screen-work.md`.

## Korean prose ranks (D-143)

Read before routing a `KOREAN_PROSE` step. File: `references/orchestration/prose-and-image-lanes.md`.

## ChatGPT web image lane (D-149)

Read before an `IMAGE_GENERATION` step (the default route), a brief, `execute_chatgpt_assets.py` or a status report. File: `references/orchestration/prose-and-image-lanes.md`.

## Codex image lane (D-121)

Read before an `IMAGE_GENERATION` step that names Codex image generation. File: `references/orchestration/prose-and-image-lanes.md`.

## Gemini subscription brief runner (D-131)

Read before an `agy --print` brief (Korean drafts, read-only opinions). File: `references/orchestration/prose-and-image-lanes.md`.

## Conditional host image adapter (D-32)

Read before using a host image tool from `runtime.image_tools`. File: `references/orchestration/prose-and-image-lanes.md`.

## Guarded Claude CLI adapter

Read before sending a node to `execute_cli.py`. File: `references/orchestration/claude-cli.md`.

## Codex generation probe

Read before `codex_probe.py`, and when Codex ranks show `MODEL_UNAVAILABLE`. File: `references/orchestration/codex-cli.md`.

## Guarded Codex CLI adapter

Read before a Codex worker start or `execute_codex_cli.py`. File: `references/orchestration/codex-cli.md`.

## Guarded Grok CLI source experiment

Read before proposing any Grok CLI route; it is not an operational adapter. File: `references/orchestration/grok-cli.md`.

## Guarded Orca adapter

Read before an Orca worker start through `execute_orca.py`. File: `references/orchestration/orca-adapter.md`.

## Preparation journal and host-injected core (schema 2/3; native bridge pending)

Read before integrating native Orca preparation or `prepare_orca.py`. File: `references/orchestration/orca-preparation.md`.

### Host-injected preparation protocol core — not an operational CLI

Read before using `PreparationAdapter`. File: `references/orchestration/orca-preparation.md`.

### Opt-in observable local preparation (v2; native bridge still pending)

Read before choosing the observable-v2 preparation contract. File: `references/orchestration/orca-preparation.md`.

### Explicit freshness overlay (schema 3; source-only)

Read before `upgrade-preparation-refresh` or a freshness renewal. File: `references/orchestration/orca-preparation.md`.

## Completion boundary

Read before reporting a run as done. File: `references/orchestration/run-contract.md`.

## Other sections in the topic files

The topic files under `references/orchestration/` also hold the SKILL.md detail for their topic: task
classification, ranking, release-watch and debate-graph rules (`run-contract.md`), discovery roots
(`discovery.md`), local tool nodes (`gstack-isolation.md`), runtime evidence and effort
(`runtime-snapshot.md`), successors (`durable-state.md`), closing a run with changes
(`qa-completion-gate.md`), screen and Bot steps (`screen-work.md`), image and prose
routing (`prose-and-image-lanes.md`), direct CLI routes and the Codex start check (`codex-cli.md`), and
Orca worker steps and report snapshots (`orca-adapter.md`). Legacy Orca routing is in
`references/legacy-orca-routing.md`.
