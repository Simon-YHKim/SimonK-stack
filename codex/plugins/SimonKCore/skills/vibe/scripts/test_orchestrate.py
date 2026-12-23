"""Offline contract tests for the umbrella planner; no worker or Bot is launched."""
import base64
import copy
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from pathlib import Path

SCRIPT = Path(__file__).with_name("orchestrate.py")
NOW = "2026-09-23T10:00:00+00:00"


def candidate(name="small", surface="codex", **changes):
    model = changes.get("model", "fixture-" + name)
    item = {
        "id": name, "surface": surface, "transport": "host", "effective_effort": "low",
        "model": model, "lifecycle": "active", "available": True,
        "observed_at": NOW, "evidence": "offline test fixture", "quality_tier": 2,
        "capabilities": ["reasoning", "code", "research"], "resource_rank": 1,
        "provider_efforts": ["low", "high", "xhigh"],
        "transport_efforts": ["low", "high", "xhigh"],
        "effort_by_demand": {"routine": "low", "reasoning": "high", "critical": "xhigh"},
        "billing": {"mode": "subscription", "verified": True,
                    "extra_usage_enabled": False, "model_included": True, "included_model": model,
                    "api_fallback_disabled": True, "paid_credit_fallback_disabled": True,
                    "account_ref": "test-account"},
        "quota": {"used_pct": 10, "observed_at": NOW, "bucket": "test-weekly"},
    }
    if surface == "codex":
        item["billing"]["credits"] = {"has_credits": False, "unlimited": False,
                                       "balance": "0"}
    item.update(changes)
    if surface in {"antigravity", "grok", "grok-bot"} and "quota" not in changes:
        item["quota"].update({"surface": surface, "transport": item["transport"],
                              "account_ref": item["billing"]["account_ref"],
                              "state": "observed", "evidence": "fixture account-bound quota"})
    return item


def image_tool(**changes):
    item = {
        "id": "fixture-image", "surface": "codex", "transport": "host-image",
        "tool_ref": "fixture.image", "host_ref": "fixture-host",
        "interaction_ref": "fixture-interaction", "available": True,
        "observed_at": NOW, "evidence": ["fixture current-host catalog"],
        "adapter_contract": "image-host-atomic-subscription-v1",
        "idempotent_request": True, "lookup_by_request": True,
        "billing": {"mode": "subscription", "verified": True,
                    "account_ref": "fixture-image-account", "image_included": True,
                    "extra_usage_enabled": False, "api_fallback_disabled": True,
                    "paid_credit_fallback_disabled": True,
                    "provider_hard_cap_usd": 0, "provider_hard_cap_enforced": True,
                    "observed_at": NOW,
                    "evidence": ["fixture provider-enforced cap"]},
        "quota": {"used_pct": 10, "observed_at": NOW, "bucket": "fixture-image",
                  "account_ref": "fixture-image-account", "surface": "codex",
                  "transport": "host-image", "evidence": ["fixture account-bound image quota"]},
    }
    item.update(changes)
    return item


def codex_image_tool(**changes):
    """Hub D-121: Codex image_gen as runtime_collect.codex_image_tool reports it."""
    evidence = ["fixture codex-app-server usage"]
    item = {
        "id": "codex:image_gen", "surface": "codex", "transport": "codex-image",
        "tool_ref": "image_gen", "available": True, "observed_at": NOW, "evidence": evidence,
        "billing": {"mode": "subscription", "verified": True, "auth_method": "chatgpt",
                    "account_ref": "fixture-codex-account", "api_fallback_disabled": True,
                    "spend_control_reached": False, "rate_limit_reached_type": None,
                    "buckets": {"codex": {"spend_control_reached": False,
                                          "rate_limit_reached_type": None}},
                    "observed_at": NOW, "evidence": evidence},
        "quota": {"used_pct": 42, "bucket": "codex", "observed_at": NOW,
                  "account_ref": "fixture-codex-account", "surface": "codex",
                  "transport": "codex-image", "evidence": evidence},
    }
    item.update(changes)
    return item


def agy_prose_tool(**changes):
    """Hub D-126/D-150: Gemini 4 Neon medium prose drafting as runtime_collect.agy_prose_tool reports it."""
    evidence = ["fixture agy-usage-command /usage num_turns=0"]
    item = {
        "id": "antigravity:neon-prose", "surface": "antigravity", "transport": "agy-prose",
        "tool_ref": "gemini-4-neon-medium", "model": "gemini-4-neon", "available": True,
        "observed_at": NOW, "evidence": evidence,
        "billing": {"mode": "subscription", "verified": True, "auth_method": "google-account",
                    "account_ref": "fixture-agy-profile", "api_fallback_disabled": True,
                    "observed_at": NOW, "evidence": evidence},
        "quota": {"used_pct": 3, "bucket": "gemini-5h,gemini-weekly", "observed_at": NOW,
                  "account_ref": "fixture-agy-profile", "surface": "antigravity",
                  "transport": "agy-prose", "evidence": evidence},
    }
    item.update(changes)
    return item

def step(name="read", **changes):
    item = {"id": name, "task": "Inspect the supplied input", "kind": "llm",
            "skills": ["explain"], "needs": ["reasoning"], "demand": "routine",
            "depends_on": [], "writes": False}
    item.update(changes)
    return item


def cli_binding(surface):
    """Structural preflight fixture only; paths are not dispatch evidence."""
    binding = {"executable": "/fixture/worker.exe", "executable_sha256": "a" * 64,
               "cwd": "/fixture/private", "profile_path": "/fixture/profile",
               "profile_ref": "fixture-profile", "account_ref": "test-account",
               "result_path": "/fixture/private/result.json"}
    if surface == "codex":
        binding.update(content_path="/fixture/private/content.txt",
                       result_path="/fixture/private/result.jsonl")
    return binding


def fixture_registry(candidates):
    """Isolate planner behavior from changing production model catalogs."""
    vendor = {"codex": "openai", "claude": "anthropic", "antigravity": "google", "grok": "xai"}
    sources = {"openai": "https://developers.openai.com/api/docs/models",
               "anthropic": "https://platform.claude.com/docs/en/models/overview",
               "google": "https://ai.google.dev/gemini-api/docs/models",
               "xai": "https://docs.x.ai/developers/models"}
    models = {}
    for c in candidates or [candidate()]:
        if c["surface"] not in vendor:
            continue
        v = vendor[c["surface"]]
        models[c["model"]] = {"id": c["model"], "surface": c["surface"], "vendor": v,
                              "id_namespace": "provider-api",
                              "lifecycle": "active", "api_efforts": ["low", "medium", "high", "xhigh", "max"],
                              "aliases": [], "sources": [v], "pricing": None}
    if not models:
        return fixture_registry([candidate()])
    return {"schema_version": 1, "version": "offline-fixture", "checked_at": NOW,
            "models": list(models.values()), "sources": sources}


def production_registry_now(model=None):
    """Keep packaged-registry integration checks valid after a reviewed refresh."""
    path = SCRIPT.parent.parent / "references" / "model-registry.json"
    registry = json.loads(path.read_text(encoding="utf-8"))
    fact = next((m for m in registry["models"] if m["id"] == model), {})
    checked_at = fact.get("routing_checked_at", registry["checked_at"])
    return (datetime.fromisoformat(checked_at) + timedelta(hours=1)).isoformat()


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "The /vibe umbrella planner is not implemented")
        spec = importlib.util.spec_from_file_location("vibe_orchestrate", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.catalog = {name: {"name": name, "path": "/fixture/" + name + "/SKILL.md",
                              "description": name} for name in ("explain", "dev-orchestrator", "vibe-bot")}

    def plan(self, steps=None, candidates=None, budget=None, task_fit_policy=None, debate=None, **runtime_changes):
        runtime = {"candidates": candidates if candidates is not None else [candidate()],
                   "tools": [], "observed_at": NOW}
        runtime.update(runtime_changes)
        request = {"run_id": "test-run", "steps": steps or [step()], "budget": budget or {}}
        if debate is not None:
            request["debate"] = debate
        return self.m.make_plan(request, self.catalog, runtime, NOW,
                                fixture_registry(runtime["candidates"]), task_fit_policy)

    @staticmethod
    def debate_fixture():
        roles = {"proposer": "opening-gpt", "challenger": "opening-claude",
                 "proposer_rebuttal": "rebuttal-gpt", "challenger_rebuttal": "rebuttal-claude",
                 "judge": "judge-gpt"}
        steps = [step("opening-gpt", surface="codex"),
                 step("opening-claude", surface="claude"),
                 step("rebuttal-gpt", surface="codex", depends_on=["opening-gpt", "opening-claude"]),
                 step("rebuttal-claude", surface="claude", depends_on=["opening-gpt", "opening-claude"]),
                 step("judge-gpt", surface="codex", depends_on=["rebuttal-gpt", "rebuttal-claude"])]
        candidates = [candidate("gpt", surface="codex"), candidate("claude", surface="claude")]
        return roles, steps, candidates

    def test_debate_routes_two_vendors_and_waits_for_verified_rebuttals(self):
        roles, steps, candidates = self.debate_fixture()
        plan = self.plan(steps, candidates, debate=roles)
        self.assertEqual(plan["status"], "ready", plan["errors"])
        self.assertEqual(plan["debate"], roles)
        self.assertEqual(self.m.ready_steps(plan, [], NOW), ["opening-gpt", "opening-claude"])
        openings = self.events(plan, *({"id": role, "status": "done", "verified": True,
                                        "evidence": ["fixture-dispatch"]}
                                       for role in ("opening-gpt", "opening-claude")))
        self.assertEqual(self.m.ready_steps(plan, openings, NOW), ["rebuttal-gpt", "rebuttal-claude"])
        unverified = openings + self.events(plan, {"id": "rebuttal-gpt", "status": "done",
                                              "verified": False, "evidence": ["fixture"]},
                                            {"id": "rebuttal-claude", "status": "done",
                                              "verified": True, "evidence": ["fixture"]})
        self.assertEqual(self.m.ready_steps(plan, unverified, NOW), [])
        unverified[-2]["verified"] = True
        self.assertEqual(self.m.ready_steps(plan, unverified, NOW), ["judge-gpt"])

    def test_debate_rejects_same_vendor_or_rebuttal_account_switch(self):
        roles, steps, candidates = self.debate_fixture()
        same = copy.deepcopy(steps)
        for node in same:
            node["surface"] = "codex"
        self.assertIn("DEBATE_REQUIRES_TWO_VENDORS", self.plan(same, candidates, debate=roles)["errors"])
        switched = candidates + [candidate("claude-other", surface="claude",
                                            billing={**candidates[1]["billing"], "account_ref": "other",
                                                     "included_model": "fixture-claude-other"},
                                            quality_tier=3, resource_rank=2)]
        changed = copy.deepcopy(steps)
        changed[3]["quality_floor"] = 3
        # A coordinator cannot silently turn a rebuttal into a different account.
        result = self.plan(changed, switched, debate=roles)
        self.assertIn("DEBATE_REBUTTAL_ROUTE_MISMATCH", result["errors"])

    def test_debate_requires_distinct_real_nodes_and_complete_dependencies(self):
        roles, steps, candidates = self.debate_fixture()
        repeated = dict(roles, judge=roles["proposer"])
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.plan(steps, candidates, debate=repeated)
        incomplete = copy.deepcopy(steps)
        incomplete[-1]["depends_on"] = ["rebuttal-gpt"]
        with self.assertRaisesRegex(ValueError, "judge"):
            self.plan(incomplete, candidates, debate=roles)

    def test_debate_roles_are_part_of_durable_immutable_intent(self):
        import run_state
        roles, steps, candidates = self.debate_fixture()
        plan = self.plan(steps, candidates, debate=roles)
        changed = copy.deepcopy(plan)
        changed["debate"]["judge"] = roles["proposer_rebuttal"]
        self.assertNotEqual(run_state.spec_digest(plan), run_state.spec_digest(changed))
        changed["plan_digest"] = self.m.digest({k: v for k, v in changed.items() if k != "plan_digest"})
        with tempfile.TemporaryDirectory(prefix="vibe-debate-state-") as folder:
            store = run_state.Store(Path(folder) / "state.sqlite3")
            store.initialize()
            with self.assertRaisesRegex(run_state.StateError, "DEBATE_PLAN_INVALID"):
                store.register(changed, now=NOW)

    def task_fit_fixture(self, task_type="PLAN_ARCHITECTURE", models=("claude-opus-5-5",),
                         checked_at=NOW, valid_until="2026-09-24T10:00:00+00:00", **extra):
        """Hub D-127 active ranking: one entry per model, rank in the given order."""
        entries = [{"model": model, "rank": rank, "basis": ["manufacturer"]}
                   for rank, model in enumerate(models)]
        policy = {"schema_version": 2, "version": "offline-rank-1", "status": "active",
                  "checked_at": checked_at, "valid_until": valid_until,
                  "sources": {"manufacturer": "https://www.anthropic.com/claude-opus-5-5"},
                  "profiles": {task_type: entries}}
        policy.update(extra)
        return policy

    def ranked_seat(self, name, model, surface="claude", rank=9, used=10, **changes):
        c = candidate(name, surface=surface, model=model, quality_tier=3, resource_rank=rank,
                      capabilities=["reasoning", "code", "research"], effective_effort="high", **changes)
        c["quota"]["used_pct"] = used
        return c

    def events(self, plan, *events):
        return [dict(run_id=plan["run_id"], plan_digest=plan["plan_digest"], **event) for event in events]

    def tool_cost(self, argv):
        return {"argv_sha256": self.m.digest(argv), "verified": True, "evidence": "Reviewed fixture command",
                "observed_at": NOW, "upper_usd_per_attempt": 0,
                "transitive_effects_audited": True, "billing_mode": "nonmetered"}

    def test_gui_request_is_discoverable_from_main_skill_description(self):
        text = (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        description = text.split("description:", 1)[1].splitlines()[0].strip().strip("'")
        for keyword in ("Play Console", "CLI/API/MCP", "vibe-bot"):
            with self.subTest(keyword=keyword):
                self.assertIn(keyword, description)
        # The current Codex host shortens this catalog entry to 48 characters.
        prefix = description[:48].lower()
        self.assertIn("/vibe", prefix)
        self.assertIn("simonkstack", prefix)
        self.assertIn("rout", prefix)
        self.assertIn("Produces a verified routing plan", description)

    def test_subscription_and_effort_are_explicit(self):
        p = self.plan()
        self.assertEqual(p["status"], "ready")
        self.assertEqual(p["steps"][0]["route"]["requested_effort"], "low")
        self.assertEqual(p["steps"][0]["route"]["effective_effort"], "low")
        self.assertEqual(p["budget"]["reserved_upper_usd"], 0)

    def test_paid_default_is_zero(self):
        c = candidate(billing={"mode": "api", "verified": True, "account_ref": "api"},
                      upper_usd_per_attempt=0.1)
        self.assertEqual(self.plan(candidates=[c])["status"], "blocked")

    def test_quality_mode_does_not_authorize_spend(self):
        c = candidate(quality_tier=3, billing={"mode": "api", "verified": True},
                      upper_usd_per_attempt=0.1)
        self.assertEqual(self.plan(candidates=[c], budget={"mode": "quality"})["status"], "blocked")

    def test_unknown_billing_is_not_zero(self):
        c = candidate(billing={"mode": "unknown", "verified": False})
        p = self.plan(candidates=[c])
        self.assertEqual(p["status"], "blocked")
        self.assertIn("BILLING_UNVERIFIED", str(p))

    def test_paid_price_missing_is_not_zero(self):
        c = candidate(billing={"mode": "api", "verified": True})
        p = self.plan(candidates=[c], budget={"approved_usd": 1})
        self.assertIn("COST_UNKNOWN", str(p))

    def test_zero_budget_never_routes_metered_api_even_with_zero_quote(self):
        for mode in ("api", "metered"):
            with self.subTest(mode=mode):
                c = candidate(billing={"mode": mode, "verified": True,
                                       "account_ref": "fixture-api"}, upper_usd_per_attempt=0)
                p = self.plan(candidates=[c])
                self.assertEqual(p["status"], "blocked")
                self.assertIn("SUBSCRIPTION_ONLY", str(p))

    def test_retry_and_review_reservations_are_in_total(self):
        c = candidate(billing={"mode": "api", "verified": True, "account_ref": "test-api"}, upper_usd_per_attempt=0.3)
        p = self.plan([step(), step("review", depends_on=["read"])], [c],
                      {"approved_usd": 1, "max_attempts": 2})
        self.assertEqual(p["status"], "blocked")
        self.assertAlmostEqual(p["budget"]["reserved_upper_usd"], 1.2)

    def test_invalid_money_and_nan_are_rejected(self):
        for value in (-1, float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.plan(budget={"approved_usd": value})

    def test_paid_unknown_or_negative_quote_is_rejected(self):
        for value in (-1, float("nan"), True):
            c = candidate(billing={"mode": "api", "verified": True}, upper_usd_per_attempt=value)
            self.assertEqual(self.plan(candidates=[c], budget={"approved_usd": 2})["status"], "blocked")

    def test_provider_and_transport_effort_must_intersect(self):
        p = self.plan([step(demand="critical")],
                      [candidate(quality_tier=3, transport_efforts=["low", "high"])])
        self.assertEqual(p["status"], "blocked")
        self.assertIn("EFFORT_UNSUPPORTED", str(p))

    def test_pending_model_and_stale_observation_are_excluded(self):
        for changes in ({"lifecycle": "pending"}, {"observed_at": "2026-09-22T00:00:00Z"}):
            p = self.plan(candidates=[candidate(**changes)])
            self.assertEqual(p["status"], "blocked")

    def test_quota_exhaustion_and_unverified_inclusion_are_blocked(self):
        for changes in ({"quota": {"used_pct": 100, "observed_at": NOW}},
                        {"billing": {"mode": "subscription", "verified": True}}):
            self.assertEqual(self.plan(candidates=[candidate(**changes)])["status"], "blocked")

    def test_included_usage_ceiling_blocks_subscription_routes(self):
        # D-74: usage at or above the ceiling stops the route before purchased credits could be drawn.
        for surface in ("codex", "claude"):
            for used, status in ((84, "ready"), (85, "blocked"), (99, "blocked")):
                with self.subTest(surface=surface, used=used):
                    c = candidate(surface=surface)
                    c["quota"]["used_pct"] = used
                    plan = self.plan(candidates=[c])
                    self.assertEqual(plan["status"], status)
                    if status == "blocked":
                        self.assertIn("INCLUDED_USAGE_CEILING", str(plan))

    def test_reached_rate_limit_or_spend_control_blocks_even_with_low_usage(self):
        for change in ({"rate_limit_reached_type": "primary"},
                       {"spend_control_reached": True},
                       {"buckets": {"codex": {"rate_limit_reached_type": "secondary"}}},
                       {"buckets": {"codex": {"spend_control_reached": True}}}):
            with self.subTest(change=change):
                billing = dict(candidate()["billing"], **change)
                plan = self.plan(candidates=[candidate(billing=billing)])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn("USAGE_LIMIT_REACHED", str(plan))
        billing = dict(candidate()["billing"], spend_control_reached=False, rate_limit_reached_type=None)
        self.assertEqual(self.plan(candidates=[candidate(billing=billing)])["status"], "ready")

    def test_subscription_needs_model_inclusion_and_no_api_fallback(self):
        for billing_change, reason in (({"model_included": None}, "MODEL_INCLUSION_UNVERIFIED"),
                                       ({"model_included": False}, "MODEL_INCLUSION_UNVERIFIED"),
                                       ({"api_fallback_disabled": None}, "API_FALLBACK_UNVERIFIED"),
                                       ({"api_fallback_disabled": False}, "API_FALLBACK_UNVERIFIED")):
            with self.subTest(billing_change=billing_change):
                billing = dict(candidate()["billing"], **billing_change)
                plan = self.plan(candidates=[candidate(billing=billing)])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn(reason, str(plan))

    def test_credit_fallback_and_overage_settings_never_block_while_usage_remains(self):
        # D-74: Simon 2026-10-04, every vendor. Credit/overage fields are information only.
        for surface in ("codex", "claude"):
            for change in ({"paid_credit_fallback_disabled": None},
                           {"paid_credit_fallback_disabled": False},
                           {"extra_usage_enabled": None},
                           {"extra_usage_enabled": True}):
                with self.subTest(surface=surface, change=change):
                    billing = dict(candidate(surface=surface)["billing"], **change)
                    if change.get("paid_credit_fallback_disabled", 0) is None:
                        billing.pop("paid_credit_fallback_disabled")
                    plan = self.plan(candidates=[candidate(surface=surface, billing=billing)])
                    self.assertEqual(plan["status"], "ready", plan["errors"])
                    self.assertNotIn("PAID_CREDIT", str(plan))
                    self.assertNotIn("OVERAGE_UNVERIFIED", str(plan))

    def test_codex_purchased_credit_balance_never_blocks_while_usage_remains(self):
        missing = dict(candidate()["billing"])
        missing.pop("credits")
        variants = [dict(missing), dict(missing, buckets={}), dict(missing, buckets={"codex": {}})]
        for credits in (None,
                        {"has_credits": True, "balance": "50727.59"},
                        {"has_credits": True, "balance": None},
                        {"has_credits": True, "unlimited": True, "balance": "0"},
                        {"has_credits": None, "unlimited": False, "balance": "0"}):
            variants.append(dict(candidate()["billing"], credits=credits))
        variants.append(dict(candidate()["billing"], buckets={"codex": {
            "credits": {"has_credits": True, "balance": "3.25"}}}))
        for billing in variants:
            with self.subTest(billing=billing):
                plan = self.plan(candidates=[candidate(billing=billing)])
                self.assertEqual(plan["status"], "ready", plan["errors"])
                self.assertEqual(plan["steps"][0]["route"]["reserved_upper_usd"], 0.0)
        # The same balance with included usage at the ceiling is blocked by usage, not by credits.
        c = candidate(billing=dict(candidate()["billing"], credits={"has_credits": True, "balance": "3.25"}))
        c["quota"]["used_pct"] = 90
        plan = self.plan(candidates=[c])
        self.assertEqual(plan["status"], "blocked")
        self.assertIn("INCLUDED_USAGE_CEILING", str(plan))
        self.assertNotIn("PAID_CREDIT", str(plan))

    def test_claude_uses_separate_usage_credits_toggle(self):
        billing = dict(candidate(surface="claude")["billing"])
        billing.pop("paid_credit_fallback_disabled")
        self.assertEqual(self.plan(candidates=[candidate(surface="claude", billing=billing)])["status"],
                         "ready")

    def test_subscription_inclusion_is_bound_to_resolved_model(self):
        for billing_change, reason in (({"included_model": "other-model"}, "MODEL_INCLUSION_UNVERIFIED"),
                                       ({"included_model": None}, "MODEL_INCLUSION_UNVERIFIED")):
            with self.subTest(billing_change=billing_change):
                billing = dict(candidate()["billing"], **billing_change)
                plan = self.plan(candidates=[candidate(billing=billing)])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn(reason, str(plan))

    def test_quality_floor_wins_over_cheapest_candidate(self):
        p = self.plan([step(demand="critical")],
                      [candidate("cheap", quality_tier=1, effective_effort="xhigh"),
                       candidate("strong", quality_tier=3, effective_effort="xhigh")])
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "strong")

    def test_mechanical_step_uses_no_extra_model(self):
        argv = ["rg", "--files"]
        p = self.plan([step(kind="local", skills=[], needs=[], argv=["rg", "--files"], software=["rg"])],
                      [], tools=["rg"], tool_costs=[self.tool_cost(argv)])
        self.assertEqual(p["steps"][0]["route"]["surface"], "local")
        self.assertEqual(p["budget"]["reserved_upper_usd"], 0)

    def test_missing_software_is_reported(self):
        p = self.plan([step(kind="local", skills=[], argv=["rg", "--files"], software=["rg"])], [])
        self.assertIn("SOFTWARE_UNAVAILABLE", str(p))

    def test_all_skills_are_discovered_and_duplicate_precedence_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp) / "one", Path(tmp) / "two"]
            for root, desc in zip(roots, ("first", "second")):
                (root / "custom").mkdir(parents=True)
                (root / "custom" / "SKILL.md").write_text(
                    '---\nname: custom\ndescription: "' + desc + '"\n---\nBody', encoding="utf-8")
            result = self.m.discover_skills(roots)
            self.assertEqual(result["custom"]["description"], "first")

    def inventory(self, roots, **options):
        self.assertTrue(callable(getattr(self.m, "skill_inventory", None)),
                        "Evidence-preserving skill inventory is not implemented")
        return self.m.skill_inventory(roots, **options)

    def skill_file(self, root, folder="custom", name="custom", body="Body", description="Useful skill"):
        path = root / folder / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'---\nname: {name}\ndescription: {description}\n---\n{body}', encoding="utf-8")
        return path

    def test_inventory_preserves_shadowed_copies_and_byte_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp) / "one", Path(tmp) / "two"]
            first = self.skill_file(roots[0], body="first")
            second = self.skill_file(roots[1], body="second")
            inv = self.inventory(roots)
            self.assertEqual(inv["status"], "complete")
            self.assertEqual(len(inv["records"]), 2)
            selected = inv["catalog"]["custom"]
            self.assertEqual(selected["path"], str(first.resolve()))
            self.assertEqual(selected["alternatives"][0]["path"], str(second.resolve()))
            self.assertNotEqual(selected["sha256"], selected["alternatives"][0]["sha256"])
            self.assertEqual(self.m.discover_skills(roots), inv["catalog"])

    def test_inventory_keeps_logical_aliases_without_duplicate_physical_homes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.skill_file(root)
            inv = self.inventory([root, root / "."])
            self.assertEqual(len(inv["records"]), 1)
            self.assertEqual(inv["catalog"]["custom"]["alternatives"], [])

    def test_inventory_is_scoped_and_reports_missing_roots_and_bad_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.skill_file(root, "good", "good")
            bad = self.skill_file(root, "bad", "bad")
            bad.write_bytes(b"\xff\x00invalid")
            self.skill_file(root / "nested", "hidden", "hidden")
            inv = self.inventory([root, root / "absent"])
            self.assertEqual(set(inv["catalog"]), {"good"})
            self.assertEqual(inv["status"], "incomplete")
            self.assertTrue(any(i["code"] == "SKILL_UNREADABLE" for i in inv["issues"]))
            self.assertTrue(any(i["code"] == "ROOT_MISSING" for i in inv["issues"]))
            self.assertNotIn("invalid", json.dumps(inv))

    def test_inventory_exclusion_happens_before_read_and_is_not_full_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.skill_file(root, "protected", "protected")
            original_open = Path.open
            def guarded_open(p, *args, **kwargs):
                self.assertNotEqual(p.resolve(), path.resolve(), "Excluded skill was opened")
                return original_open(p, *args, **kwargs)
            with patch.object(Path, "open", guarded_open):
                inv = self.inventory([root], exclude_roots=[path.parent])
            self.assertEqual(inv["catalog"], {})
            self.assertEqual(inv["status"], "incomplete")
            self.assertTrue(any(i["code"] == "EXCLUDED" for i in inv["issues"]))

    def test_inventory_does_not_guess_a_name_from_malformed_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in {"no-front": "# body", "duplicate": "---\nname: a\nname: b\n---\n",
                                  "object": "---\nname: [a, b]\n---\n"}.items():
                p = self.skill_file(root, name, name)
                p.write_text(content, encoding="utf-8")
            inv = self.inventory([root])
            self.assertEqual(inv["catalog"], {})
            self.assertEqual(len(inv["issues"]), 3)

    def test_inventory_resolved_alias_exclusion_precedes_content_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root, protected = base / "installed", base / "protected"
            root.mkdir()
            path = self.skill_file(protected)
            alias = root / "innocent-alias"
            if os.name == "nt":
                result = subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(path.parent)],
                                        capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, "Disposable junction creation failed")
            else:
                alias.symlink_to(path.parent, target_is_directory=True)
            original_open = Path.open
            def guarded_open(p, *args, **kwargs):
                self.assertNotEqual(p.resolve(), path.resolve(), "Resolved excluded skill was read")
                return original_open(p, *args, **kwargs)
            with patch.object(Path, "open", guarded_open):
                excluded = self.inventory([root], exclude_roots=[protected])
            self.assertEqual(excluded["status"], "incomplete")
            self.assertEqual(excluded["records"], [])
            included = self.inventory([root, protected])
            self.assertEqual(len(included["records"]), 1)
            self.assertEqual(len(included["records"][0]["aliases"]), 2)

    def test_inventory_root_access_failure_and_size_limit_are_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.skill_file(root)
            with patch.object(Path, "iterdir", side_effect=PermissionError("raw private error")):
                inv = self.inventory([root])
            self.assertEqual(inv["issues"][0]["code"], "ROOT_UNREADABLE")
            self.assertNotIn("raw private", json.dumps(inv))
            with patch.object(self.m, "MAX_SKILL_BYTES", 10):
                inv = self.inventory([root])
            self.assertEqual(inv["catalog"], {})
            self.assertEqual(inv["issues"][0]["code"], "SKILL_LIMIT")

    def test_inventory_multiline_description_and_utf8_bom_are_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = self.skill_file(root)
            p.write_bytes(('\ufeff---\nname: "custom"\ndescription: >-\n  Use when reading\n'
                           '  한국어 documents.\nversion: 1.0\n---\nsecret body not metadata').encode())
            inv = self.inventory([root])
            item = inv["catalog"]["custom"]
            self.assertIn("한국어", item["description"])
            self.assertNotIn("secret body", json.dumps(inv))
            import hashlib
            self.assertEqual(item["sha256"], hashlib.sha256(p.read_bytes()).hexdigest())

    def test_inventory_preserves_installed_internal_underscore_skill_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.skill_file(root, "_internal-command", "_internal-command")
            inv = self.inventory([root])
            self.assertIn("_internal-command", inv["catalog"])
            self.assertEqual(inv["status"], "complete")

    def test_host_skill_qualified_names_are_selectable_only_on_host(self):
        native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": NOW, "evidence": ["fixture catalog"],
                  "skills": [{"name": "docs:documents", "canonical_name": "documents",
                              "description": "Read docs", "uri": "skill://documents/main"}]}
        inv = self.inventory([], host_skills=native)
        self.assertEqual(inv["catalog"]["docs:documents"]["origin"], "host")
        self.assertIsNone(inv["catalog"]["docs:documents"]["sha256"])
        req = {"run_id": "native-test", "steps": [step(skills=["docs:documents"])]}
        runtime = {"candidates": [candidate("cli", transport="cli"), candidate("host", transport="host", effective_effort="low",
                                                                host_ref="fixture-host")],
                   "observed_at": NOW, "tools": []}
        p = self.m.make_plan(req, inv["catalog"], runtime, NOW, fixture_registry(runtime["candidates"]))
        self.assertEqual(p["status"], "ready")
        self.assertEqual(p["steps"][0]["route"]["transport"], "host")
        self.assertIsNone(p["steps"][0]["skill_bindings"][0]["path"])
        self.assertEqual(p["steps"][0]["handoff"]["host_skills"][0]["resource_uri"], "skill://documents/main")
        self.assertEqual(p["steps"][0]["handoff"]["read_skills"], [])
        self.assertIn("HOST_SKILL_REQUIRES_HOST", str(p))

    def test_host_skill_cannot_be_laundered_as_a_local_command(self):
        native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": NOW, "evidence": ["fixture catalog"],
                  "skills": [{"name": "native", "canonical_name": "native", "description": "Native",
                              "uri": "skill://native/main"}]}
        inv = self.inventory([], host_skills=native)
        req = {"run_id": "local-native", "steps": [step(kind="local", skills=["native"],
                  argv=["rg", "--files"], software=["rg"], needs=[])]}
        runtime = {"candidates": [], "observed_at": NOW, "tools": ["rg"],
                   "tool_costs": [self.tool_cost(["rg", "--files"])]}
        p = self.m.make_plan(req, inv["catalog"], runtime, NOW, fixture_registry([]))
        self.assertEqual(p["status"], "blocked")

    def test_host_identity_staleness_and_recursive_aliases_fail_closed(self):
        native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": NOW, "evidence": ["fixture catalog"],
                  "skills": [{"name": "pkg:procedure", "canonical_name": "procedure",
                              "description": "Procedure", "uri": "skill://procedure/main"},
                             {"name": "pkg:vibe", "canonical_name": "vibe",
                              "description": "Main", "uri": "skill://vibe/main"}]}
        for changes, skill, ancestors, expected in (
                ({"host_ref": "other"}, "pkg:procedure", [], "HOST_SKILL_CONTEXT_MISMATCH"),
                ({}, "pkg:vibe", [], "RECURSIVE_SKILL"),
                ({}, "pkg:procedure", ["procedure"], "RECURSIVE_SKILL")):
            with self.subTest(expected=expected):
                inv = self.inventory([], host_skills=native)
                c = candidate(transport="host", effective_effort="low", host_ref="fixture-host")
                c.update(changes)
                req = {"run_id": "host-identity", "ancestor_skills": ancestors,
                       "steps": [step(skills=[skill])]}
                p = self.m.make_plan(req, inv["catalog"], {"candidates": [c], "observed_at": NOW},
                                     NOW, fixture_registry([c]))
                self.assertEqual(p["status"], "blocked")
                self.assertIn(expected, str(p))
        native["observed_at"] = "2026-09-22T10:00:00Z"
        inv = self.inventory([], host_skills=native)
        c = candidate(transport="host", effective_effort="low", host_ref="fixture-host")
        p = self.m.make_plan({"run_id": "stale-native", "steps": [step(skills=["pkg:procedure"])]},
                            inv["catalog"], {"candidates": [c]}, NOW, fixture_registry([c]))
        self.assertIn("HOST_SKILL_STALE", str(p))

    def test_host_manifest_expiry_bounds_dispatch_readiness(self):
        observed = "2026-09-23T09:46:00+00:00"
        native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": observed, "evidence": ["fixture catalog"],
                  "skills": [{"name": "docs:native", "canonical_name": "native",
                              "description": "Native", "uri": "skill://native/main"}]}
        inv = self.inventory([], host_skills=native)
        c = candidate(transport="host", effective_effort="low", host_ref="fixture-host")
        p = self.m.make_plan({"run_id": "expiring-native", "steps": [step(skills=["docs:native"])]},
                            inv["catalog"], {"candidates": [c]}, NOW, fixture_registry([c]))
        self.assertEqual(p["status"], "ready")
        self.assertTrue(self.m.ready_steps(p, [], NOW))
        self.assertEqual(self.m.ready_steps(p, [], "2026-09-23T10:02:00+00:00"), [])

    def test_host_snapshot_rejects_conflicting_uri_identity_and_missing_provenance(self):
        native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": NOW,
                  "evidence": ["fixture host tool catalog"],
                  "skills": [{"name": "pkg:a", "canonical_name": "a", "description": "A", "uri": "skill://a/main"},
                             {"name": "pkg:b", "canonical_name": "b", "description": "B", "uri": "skill://a/main"}]}
        with self.assertRaises(ValueError):
            self.inventory([], host_skills=native)
        native["skills"] = native["skills"][:1]
        native["evidence"] = []
        with self.assertRaises(ValueError):
            self.inventory([], host_skills=native)

    def test_host_observation_refresh_preserves_durable_intent_but_not_changed_skill(self):
        import run_state
        later = (datetime.fromisoformat(NOW) + timedelta(seconds=30)).isoformat()
        def native_plan(now, uri="skill://native/main"):
            native = {"schema_version": 1, "host_ref": "fixture-host", "observed_at": now,
                      "evidence": ["fixture catalog at " + now],
                      "skills": [{"name": "docs:native", "canonical_name": "native",
                                  "description": "Native", "uri": uri}]}
            inv = self.inventory([], host_skills=native)
            c = candidate(transport="host", effective_effort="low", host_ref="fixture-host",
                          observed_at=now, quota={"used_pct": 10, "observed_at": now})
            return self.m.make_plan({"run_id": "native-refresh", "steps": [step(skills=["docs:native"])]},
                                   inv["catalog"], {"candidates": [c]}, now, fixture_registry([c]))
        with tempfile.TemporaryDirectory() as tmp:
            store = run_state.Store(Path(tmp) / "fixture.sqlite3")
            store.initialize()
            first, refreshed = native_plan(NOW), native_plan(later)
            store.register(first, now=NOW)
            store.refresh(refreshed, now=later)
            self.assertNotEqual(first["plan_digest"], refreshed["plan_digest"])
            with self.assertRaisesRegex(run_state.StateError, "INTENT_CHANGED"):
                store.refresh(native_plan(later, "skill://different/main"), now=later)
            claim = store.claim("native-refresh", "read", "fixture-claim", refreshed["plan_digest"], now=later)
            self.assertTrue(claim["dispatch_allowed"])

    def test_cli_requires_explicit_audit_roots_and_reports_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.skill_file(root / "src")
            self.skill_file(root / "installed", body="different")
            args = [sys.executable, "-B", str(SCRIPT), "coverage", "--source-root", str(root / "src"),
                    "--root", str(root / "installed")]
            result = subprocess.run(args, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            report = json.loads(result.stdout)
            self.assertEqual(report["rows"][0]["installation"], "drifted")
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream), patch.object(self.m, "skill_inventory") as scanner:
                self.assertEqual(self.m.main(["inventory"]), 2)
            scanner.assert_not_called()

    def test_default_catalog_uses_candidate_receipt_or_system_root(self):
        bound = self.m.candidate_inventory()
        if bound is not None:
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(self.m.main(["catalog"]), 0)
            catalog = json.loads(stream.getvalue())
            self.assertEqual(set(catalog), set(bound["catalog"]))
            self.assertIn("vibe", catalog)
            self.assertIn("vibe-bot", catalog)
            return
        inv = self.inventory([])
        with contextlib.redirect_stdout(io.StringIO()), patch.object(self.m, "skill_inventory", return_value=inv) as scan:
            self.assertEqual(self.m.main(["catalog"]), 0)
        self.assertIn(Path.home() / ".codex" / "skills" / ".system", scan.call_args.args[0])

    def test_default_catalog_does_not_fallback_from_a_bound_candidate(self):
        inv = self.inventory([])
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), \
                patch.object(self.m, "candidate_inventory", return_value=inv) as bound, \
                patch.object(self.m, "skill_inventory") as fallback:
            self.assertEqual(self.m.main(["catalog"]), 0)
        bound.assert_called_once_with([], None)
        fallback.assert_not_called()
        self.assertEqual(json.loads(stream.getvalue()), inv["catalog"])

    def test_receipt_bound_codex_overlay_accepts_only_verified_zoom_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            script_root = base / "plugins/SimonKCore/skills/vibe/scripts"
            owners = {
                "vibe": "SimonKCore", "ai-helper": "SimonKAIHub",
                "design-helper": "SimonKDesign", "market-helper": "SimonKMarket",
                "zoom-out": "SimonKStack",
                "careful": "SimonKCore", "unfreeze": "SimonKCore",
                "freeze": "SimonKStack", "guard": "SimonKStack",
                "investigate": "SimonKStack",
            }
            source_files = {}

            def put(path, data):
                target = base / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)

            def reject_member_number_types(document):
                for field in ("included_members", "excluded_members"):
                    entries = document[field]
                    cases = (("float", next(i for i, row in enumerate(entries) if row["size"] > 1), float),
                             ("false", next(i for i, row in enumerate(entries) if row["size"] == 0), bool),
                             ("true", next(i for i, row in enumerate(entries) if row["size"] == 1), bool))
                    for label, index, convert in cases:
                        with self.subTest(schema=document["schema_version"], members=field, size_type=label):
                            altered = copy.deepcopy(document)
                            altered[field][index]["size"] = convert(entries[index]["size"])
                            put("subset.json", json.dumps(altered).encode())
                            with self.assertRaisesRegex(ValueError, "Invalid Codex discovery subset"):
                                self.m.candidate_inventory()
                put("subset.json", json.dumps(document).encode())

            script_path = "plugins/SimonKCore/skills/vibe/scripts/orchestrate.py"
            source_files[script_path] = b"# fixture\n"
            # Legitimate zero/one-byte members make bool-vs-int equality a
            # concrete boundary case in both retained and omitted rows.
            for prefix in ("plugins/SimonKCore/skills/vibe/", "plugins/SimonKCore/.simonk-runtime/"):
                source_files[prefix + "empty.bin"] = b""
                source_files[prefix + "one-byte.bin"] = b"x"
            for owner in ("SimonKCore", "SimonKStack"):
                source_files[f"plugins/{owner}/.simonk-runtime/safety_runtime.py"] = b"# fixture\n"
            for owner in sorted(set(owners.values())):
                names = sorted(name for name, home in owners.items() if home == owner)
                source_files[f"plugins/{owner}/.claude-plugin/plugin.json"] = json.dumps(
                    {"skills": [f"./skills/{name}/" for name in names]}
                ).encode()
                for name in names:
                    body = f"---\nname: {name}\ndescription: Fixture\n---\nFixture\n".encode()
                    if name == "zoom-out":
                        body = body.replace(b"---\nFixture", b"disable-model-invocation: true\n---\nFixture")
                    source_files[f"plugins/{owner}/skills/{name}/SKILL.md"] = body
            for path, data in source_files.items():
                put(path, data)
            bundle = {"schema_version": 2, "scope": "five-plugin-candidate-safety-v2",
                      "inputs": {"plugins": {owner: {} for owner in set(owners.values())}},
                      "owners": owners,
                      "files": [{"path": path, "sha256": hashlib.sha256(data).hexdigest(),
                                 "size": len(data)} for path, data in sorted(source_files.items())]}
            bundle_data = json.dumps(bundle).encode()
            put("bundle.json", bundle_data)

            zoom_path = "plugins/SimonKStack/skills/zoom-out/SKILL.md"
            original_zoom = source_files[zoom_path]
            projected_zoom = original_zoom.replace(b"disable-model-invocation: true\n", b"", 1)
            generated = {zoom_path: projected_zoom,
                         "plugins/SimonKStack/skills/zoom-out/agents/openai.yaml": (
                             b"interface:\n  display_name: Zoom Out\n"
                             b"  short_description: One-layer-up code map on explicit request.\n"
                             b"policy:\n  allow_implicit_invocation: false\n")}
            for owner in set(owners.values()):
                generated[f"plugins/{owner}/.codex-plugin/plugin.json"] = b"{}\n"
            for path, data in generated.items():
                put(path, data)
            overlay = {"schema_version": 2, "scope": "five-plugin-codex-compat-overlay-v2",
                       "candidate_digest": hashlib.sha256(bundle_data).hexdigest(),
                       "replacement_originals": {zoom_path: base64.b64encode(original_zoom).decode()},
                       "generated": {path: {"sha256": hashlib.sha256(data).hexdigest(),
                                            "size": len(data)} for path, data in generated.items()},
                       "host_compatibility_verified": False, "installation_ready": False,
                       "limitations": []}
            put("overlay.json", json.dumps(overlay).encode())
            with patch.object(self.m, "SCRIPT_ROOT", script_root):
                found = self.m.candidate_inventory()
                self.assertEqual(found["status"], "complete")
                self.assertEqual(len(found["catalog"]), 10)
                self.assertIn("overlay", found["catalog"].discovery)
                put(zoom_path, projected_zoom + b"tamper")
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()
                put(zoom_path, projected_zoom)
                forged_zoom = projected_zoom + b"forged"
                put(zoom_path, forged_zoom)
                overlay["generated"][zoom_path] = {"sha256": hashlib.sha256(forged_zoom).hexdigest(),
                                                   "size": len(forged_zoom)}
                put("overlay.json", json.dumps(overlay).encode())
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()

                # D-29 keeps manifests unmodified but removes five skill roots
                # and two safety runtimes from the Codex subset.
                put(zoom_path, projected_zoom)
                overlay["generated"][zoom_path] = {"sha256": hashlib.sha256(projected_zoom).hexdigest(),
                                                  "size": len(projected_zoom)}
                overlay["replacement_originals"][zoom_path] = base64.b64encode(original_zoom).decode()
                put("overlay.json", json.dumps(overlay).encode())
                before_subset = {p.relative_to(base).as_posix(): p.read_bytes()
                                 for p in base.rglob("*") if p.is_file()}
                excluded_skills = (("SimonKCore", "careful"), ("SimonKStack", "freeze"),
                                   ("SimonKStack", "guard"), ("SimonKStack", "investigate"),
                                   ("SimonKCore", "unfreeze"))
                excluded_prefixes = tuple(f"plugins/{owner}/skills/{name}/"
                                          for owner, name in excluded_skills) + tuple(
                    f"plugins/{owner}/.simonk-runtime/" for owner in ("SimonKCore", "SimonKStack"))
                excluded_paths = {p for p in before_subset if p.startswith(excluded_prefixes)}
                for owner, name in excluded_skills:
                    shutil.rmtree(base / f"plugins/{owner}/skills/{name}")
                for owner in ("SimonKCore", "SimonKStack"):
                    shutil.rmtree(base / f"plugins/{owner}/.simonk-runtime")
                rows = lambda paths: [{"path": p, "sha256": hashlib.sha256(before_subset[p]).hexdigest(),
                                       "size": len(before_subset[p])} for p in sorted(paths)]
                subset = {"schema_version": 1, "scope": "five-plugin-codex-general-skills-only-v2",
                          "decision_ref": "D-29",
                          "source_overlay_digest": hashlib.sha256((base / "overlay.json").read_bytes()).hexdigest(),
                          "excluded_skills": [f"simonk-{owner.removeprefix('SimonK').lower()}:{name}"
                                              for owner, name in excluded_skills],
                          "included_members": rows(set(before_subset) - excluded_paths),
                          "excluded_members": rows(excluded_paths),
                          "host_compatibility_verified": False, "installation_ready": False,
                          "limitations": []}
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()  # Omission without receipt is never a fallback.
                put("subset.json", json.dumps(subset).encode())
                found = self.m.candidate_inventory()
                self.assertEqual(found["status"], "complete")
                self.assertEqual(len(found["catalog"]), 5)
                self.assertNotIn("careful", found["catalog"])
                self.assertIn("subset", found["catalog"].discovery)
                reject_member_number_types(subset)
                removed_row = subset["included_members"].pop()
                put("subset.json", json.dumps(subset).encode())
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()
                subset["included_members"].append(removed_row)
                put("subset.json", json.dumps(subset).encode())
                put("plugins/SimonKCore/skills/careful/SKILL.md", b"unreceipted safety control")
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()
                shutil.rmtree(base / "plugins/SimonKCore/skills/careful")
                subset["source_overlay_digest"] = "0" * 64
                put("subset.json", json.dumps(subset).encode())
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()
                put(zoom_path, projected_zoom)
                overlay["generated"][zoom_path] = {"sha256": hashlib.sha256(projected_zoom).hexdigest(),
                                                   "size": len(projected_zoom)}
                overlay["replacement_originals"][zoom_path] = base64.b64encode(b"wrong").decode()
                put("overlay.json", json.dumps(overlay).encode())
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()

                # D-88 schema 2 removes Claude manifests and deterministically
                # replaces exactly the Core/Stack Codex notices. Expectations
                # below are independent bytes, not the discovery helper output.
                canonical = lambda doc: (json.dumps(doc, ensure_ascii=False, sort_keys=True,
                    indent=2, allow_nan=False) + "\n").encode()
                sha = lambda data: hashlib.sha256(data).hexdigest()
                notices = {
                    "SimonKCore": "careful 안전 훅은 Windows 전용이라 다른 OS에서는 Bash·PowerShell 명령을 일부러 모두 막는다.",
                    "SimonKStack": "레거시 simonk-stack 0.1.0에서 업데이트했다면 나머지 넷을 따로 설치해야 "
                        "market·design으로 옮긴 스킬 10개가 돌아온다: "
                        "claude plugin install simonk-core@simonk-stack · "
                        "claude plugin install simonk-market@simonk-stack · "
                        "claude plugin install simonk-design@simonk-stack · "
                        "claude plugin install simonk-aihub@simonk-stack. "
                        "freeze·guard·investigate 안전 훅은 Windows 전용이라 다른 OS에서는 "
                        "Edit·Write·Bash를 일부러 모두 막는다.",
                }
                missing = {"SimonKCore": "careful·unfreeze", "SimonKStack": "freeze·guard·investigate"}
                replacements, rewritten = [], {}
                for owner in sorted(set(owners.values())):
                    path = f"plugins/{owner}/.codex-plugin/plugin.json"
                    description = "Fixture" + (". " + notices[owner] if owner in notices else "")
                    doc = {"name": owner, "version": "1.868.0", "skills": "./skills/",
                           "description": description,
                           "interface": {"shortDescription": description, "longDescription": description}}
                    original = generated[path] = canonical(doc)
                    if owner in notices:
                        text = "Fixture. Codex판에는 Claude Code 전용인 " + missing[owner] + " 안전 스킬이 없다."
                        doc["description"] = text
                        doc["interface"] = {"shortDescription": text, "longDescription": text}
                        data = rewritten[path] = canonical(doc)
                        replacements.append({"path": path, "original_base64": base64.b64encode(original).decode(),
                            "original_sha256": sha(original), "original_size": len(original),
                            "sha256": sha(data), "size": len(data)})
                overlay["replacement_originals"][zoom_path] = base64.b64encode(original_zoom).decode()
                overlay["generated"] = {p: {"sha256": sha(data), "size": len(data)}
                                        for p, data in generated.items()}
                overlay_data = canonical(overlay)
                payloads = {**source_files, **generated, "bundle.json": bundle_data, "overlay.json": overlay_data}
                prefixes = excluded_prefixes + tuple(f"plugins/{owner}/.claude-plugin/"
                                                     for owner in sorted(set(owners.values())))
                omitted = {p for p in payloads if p.startswith(prefixes)}
                rows = lambda paths, data: [{"path": p, "sha256": sha(data[p]), "size": len(data[p])}
                                            for p in sorted(paths)]
                projected = {**payloads, **rewritten}
                subset2 = {**subset, "schema_version": 2,
                    "source_overlay_digest": sha(overlay_data),
                    "included_members": rows(set(payloads) - omitted, projected),
                    "excluded_members": rows(omitted, payloads), "replaced_members": replacements}
                normalized = []
                for row in subset2["included_members"]:
                    path = row["path"]
                    if path in ("bundle.json", "overlay.json"):
                        continue
                    digest = row["sha256"]
                    if path.endswith("/.codex-plugin/plugin.json"):
                        doc = json.loads(projected[path])
                        doc["version"] = ""
                        digest = sha(canonical(doc))
                    normalized.append({"path": path, "sha256": digest})
                subset2["content_digest"] = sha(canonical({"scope": "five-plugin-codex-subset-content-v1",
                    "excluded_skills": subset2["excluded_skills"], "files": normalized}))
                for path, data in projected.items():
                    if path not in omitted:
                        put(path, data)
                for prefix in prefixes:
                    target = base / prefix
                    if target.exists():
                        shutil.rmtree(target)
                put("subset.json", canonical(subset2))
                found = self.m.candidate_inventory()
                self.assertEqual(set(found["catalog"]), {"vibe", "ai-helper", "design-helper", "market-helper", "zoom-out"})
                self.assertFalse(found["catalog"].discovery["subset"]["installation_verified"])
                reject_member_number_types(subset2)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(self.m.main(["catalog"]), 0)

                # Every altered receipt/file fails closed through the default
                # bound path; no explicit-root fallback is permitted.
                mutations = {
                    "unknown-schema": lambda d: d.update(schema_version=3),
                    "bool-schema": lambda d: d.update(schema_version=True),
                    "extra-field": lambda d: d.update(unverified=True),
                    "readiness": lambda d: d.update(installation_ready=True),
                    "host-verified": lambda d: d.update(host_compatibility_verified=True),
                    "content-digest": lambda d: d.update(content_digest="0" * 64),
                    "overlay-digest": lambda d: d.update(source_overlay_digest="0" * 64),
                    "missing-included": lambda d: d["included_members"].pop(),
                    "included-hash": lambda d: d["included_members"][0].update(sha256="0" * 64),
                    "missing-exclusion": lambda d: d["excluded_members"].pop(),
                    "missing-excluded-skill": lambda d: d["excluded_skills"].pop(),
                    "extra-excluded-skill": lambda d: d["excluded_skills"].append("simonk-core:vibe"),
                    "missing-replacement": lambda d: d["replaced_members"].pop(),
                    "replacement-order": lambda d: d["replaced_members"].reverse(),
                    "replacement-digest": lambda d: d["replaced_members"][0].update(sha256="0" * 64),
                    "original-digest": lambda d: d["replaced_members"][0].update(original_sha256="0" * 64),
                    "original-bytes": lambda d: d["replaced_members"][0].update(original_base64=base64.b64encode(b"forged").decode()),
                    "bool-size": lambda d: d["replaced_members"][0].update(size=True),
                }
                for label, mutate in mutations.items():
                    with self.subTest(schema2=label):
                        altered = copy.deepcopy(subset2)
                        mutate(altered)
                        put("subset.json", canonical(altered))
                        with self.assertRaises(ValueError):
                            self.m.candidate_inventory()
                put("subset.json", canonical(subset2))
                for path in (zoom_path, replacements[0]["path"],
                             "plugins/SimonKDesign/.codex-plugin/plugin.json", script_path):
                    with self.subTest(schema2_file=path):
                        put(path, projected[path] + b"tampered")
                        with self.assertRaises(ValueError):
                            self.m.candidate_inventory()
                        put(path, projected[path])
                forged = copy.deepcopy(subset2)
                path = replacements[0]["path"]
                data = projected[path].replace(b"Fixture.", b"Forged.")
                put(path, data)
                forged["replaced_members"][0].update(sha256=sha(data), size=len(data))
                for row in forged["included_members"]:
                    if row["path"] == path:
                        row.update(sha256=sha(data), size=len(data))
                put("subset.json", canonical(forged))
                with self.assertRaisesRegex(ValueError, "manifest replacement differs"):
                    self.m.candidate_inventory()
                put(path, projected[path])
                put("subset.json", canonical(subset2))
                put("plugins/SimonKCore/.claude-plugin/plugin.json", b"{}")
                with self.assertRaises(ValueError):
                    self.m.candidate_inventory()

    def test_coverage_compares_selected_install_not_a_matching_shadow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for label, body in (("src", "fresh"), ("old", "stale"), ("new", "fresh")):
                self.skill_file(root / label, body=body)
            src = self.inventory([root / "src"])
            installed = self.inventory([root / "old", root / "new"])
            result = self.m.skill_coverage(src, installed)
            self.assertEqual(result["rows"][0]["installation"], "drifted")
            self.assertEqual(result["rows"][0]["plugin_content"], "not_checked")
            self.assertFalse(result["optimization_complete"])
            for mode in ("economy", "balanced", "quality"):
                evidence = result["rows"][0]["modes"][mode]
                self.assertEqual(evidence["status"], "not_evaluated")
                self.assertIsNone(evidence["actual_usd"])
                self.assertIsNone(evidence["quality"])
                self.assertIsNone(evidence["latency_ms"])

    def test_coverage_reports_missing_skills_ambiguous_sources_and_duplicate_plugin_homes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.skill_file(root / "src")
            self.skill_file(root / "src", "missing", "missing")
            self.skill_file(root / "src", "amb1", "ambiguous", body="one")
            self.skill_file(root / "src", "amb2", "ambiguous", body="two")
            for label in ("installed", "p1", "p2"):
                self.skill_file(root / label)
            report = self.m.skill_coverage(self.inventory([root / "src"]),
                     self.inventory([root / "installed"]), self.inventory([root / "p1", root / "p2"]))
            rows = {r["name"]: r for r in report["rows"]}
            self.assertEqual(rows["missing"]["installation"], "missing")
            self.assertEqual(rows["ambiguous"]["installation"], "ambiguous_source")
            self.assertEqual(rows["custom"]["plugin_home"], "duplicate")
            self.assertEqual(report["status"], "gaps")

    def test_coverage_does_not_claim_full_package_or_eval_parity_from_skill_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for label in ("source", "installed", "plugin"):
                p = self.skill_file(root / label)
                (p.parent / "evals").mkdir()
                (p.parent / "evals" / "cases.json").write_text('{"cases": []}', encoding="utf-8")
            report = self.m.skill_coverage(self.inventory([root / "source"]),
                     self.inventory([root / "installed"]), self.inventory([root / "plugin"]))
            self.assertEqual(report["rows"][0]["installation"], "matched")
            self.assertEqual(report["rows"][0]["plugin_home"], "single")
            self.assertEqual(report["hash_scope"], "SKILL.md bytes only")
            self.assertFalse(report["optimization_complete"])
            self.assertEqual(report["rows"][0]["modes"]["balanced"]["status"], "not_evaluated")

    def test_recursive_orchestrator_is_blocked(self):
        self.assertIn("RECURSIVE_SKILL", str(self.plan([step(skills=["vibe"])])))

    def test_unknown_skill_is_not_silently_ignored(self):
        self.assertIn("SKILL_NOT_FOUND", str(self.plan([step(skills=["does-not-exist"])])))

    def test_duplicate_ids_missing_dependencies_and_cycles_are_rejected(self):
        for steps in ([step(), step()], [step(depends_on=["absent"])],
                      [step(depends_on=["second"]), step("second", depends_on=["read"])]):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                self.plan(steps)

    def test_ready_wave_waits_for_verified_evidence(self):
        p = self.plan([step(), step("summary", depends_on=["read"])])
        self.assertEqual(self.m.ready_steps(p, [], now=NOW), ["read"])
        self.assertEqual(self.m.ready_steps(p, self.events(p, {"id": "read", "status": "done"}), now=NOW), [])
        self.assertEqual(self.m.ready_steps(p, self.events(p, {"id": "read", "status": "done",
                         "verified": True, "evidence": ["checked output"]}), now=NOW), ["summary"])

    def test_failed_work_is_not_retried_automatically(self):
        p = self.plan()
        self.assertEqual(self.m.ready_steps(p, self.events(p, {"id": "read", "status": "failed"}), now=NOW), [])

    def test_gui_with_cli_alternative_is_sent_back_to_tools(self):
        p = self.plan([step(kind="gui", skills=["vibe-bot"], tool_route_available=True, target="Console")])
        self.assertIn("PREFER_TOOL_ROUTE", str(p))

    def bot(self, **changes):
        c = candidate("bot", surface="grok-bot", transport="bot", model=None,
                      capabilities=["gui"], bot_id="grok-bot", bot_status="active",
                      provider_efforts=[], transport_efforts=[], effort_by_demand={},
                      billing={"mode": "subscription", "verified": True,
                               "extra_usage_enabled": False, "bot_usage_included": True,
                               "api_fallback_disabled": True,
                               "paid_credit_fallback_disabled": True,
                               "account_ref": "test-bot-account"})
        c.update(changes)
        return c

    def gui(self, **changes):
        s = step(kind="gui", skills=["vibe-bot"], needs=["gui"],
                 target="Example Console", tool_route_available=False,
                 gui_reason="No authorized API for the required screen")
        s.update(changes)
        return s

    def gui_tool(self, transport="playwright", **changes):
        """Hub D-129: a host-local GUI tool as collect_gui_tools.py reports it."""
        item = {"id": "host:" + transport, "transport": transport, "available": True, "observed_at": NOW,
                "evidence": ["fixture local GUI observation"], "host_ref": "fixture-host",
                "host_surface": "claude"}
        if transport == "playwright":
            item.update(headless=True, isolated=True, pointer_lock_guard=True)
        else:
            item["interactive"] = True
        item.update(changes)
        return item

    def host_seat(self, **changes):
        """The host session's own candidate: its usage pays for a local GUI step (D-74)."""
        c = candidate("host-claude", surface="claude", effective_effort="low", host_ref="fixture-host")
        c.update(changes)
        return c

    def gui_ranking(self):
        policy = self.task_fit_fixture(task_type="COMPUTER_USE")
        policy["profiles"] = {"COMPUTER_USE": [
            {"tool": tool, "rank": rank, "basis": ["D-129"]}
            for rank, tool in enumerate(("bot", "playwright", "claude-in-chrome", "computer-use"))]}
        return policy

    def d143_screen_ranking(self):
        """D-143 (Simon 2026-12-13): dots, Playwright, Terra through Codex Computer Use, Opus Computer Use."""
        policy = self.task_fit_fixture(task_type="COMPUTER_USE")
        policy["profiles"] = {"COMPUTER_USE": [
            {"tool": tool, "rank": rank, "basis": ["D-143"]}
            for rank, tool in enumerate(("dots", "playwright", "codex-computer-use", "computer-use"))]}
        return policy

    def dots_tool(self, **changes):
        item = {"id": "chatgpt:dots", "transport": "dots", "tool_ref": "dots", "surface": "chatgpt",
                "available": True, "observed_at": NOW, "evidence": ["fixture owner-run card"],
                "host_ref": "fixture-host", "host_surface": "claude", "interactive": True}
        item.update(changes)
        return item

    def terra_tool(self, **changes):
        evidence = ["fixture codex app-server usage"]
        item = {"id": "codex:computer-use:gpt-6.1-terra", "transport": "codex-computer-use",
                "tool_ref": "codex-computer-use", "surface": "codex", "host_surface": "codex",
                "model": "gpt-6.1-terra", "effort": "medium", "model_listed": True, "available": True,
                "observed_at": NOW, "evidence": evidence, "host_ref": "fixture-host", "interactive": True,
                "reachability": dict.fromkeys(("feature", "plugin", "node_repl", "pipe", "node_runtime"), True),
                "billing": {"mode": "subscription", "verified": True, "auth_method": "chatgpt",
                            "account_ref": "fixture-codex", "api_fallback_disabled": True,
                            "observed_at": NOW, "evidence": evidence},
                "quota": {"used_pct": 20, "bucket": "codex", "observed_at": NOW, "account_ref": "fixture-codex",
                          "surface": "codex", "transport": "codex-computer-use", "evidence": evidence}}
        item.update(changes)
        return item

    def opus_seat(self, effort="xhigh", model="claude-opus-5-5", **changes):
        """The Claude session itself on Opus 5.5 (or the model given): D-143 rank 3 runs Computer Use on it."""
        c = candidate("host-opus", surface="claude", model=model, effective_effort=effort,
                      host_ref="fixture-host", quality_tier=3,
                      effort_by_demand=dict.fromkeys(("routine", "reasoning", "critical"), effort))
        c.update(changes)
        return c

    def screen(self, **changes):
        s = self.gui(task_type="COMPUTER_USE", skills=[])
        s.pop("demand")  # COMPUTER_USE sets its own demand floor.
        s.update(changes)
        return s

    def test_d143_screen_order_is_dots_playwright_terra_then_opus(self):
        ranking = self.d143_screen_ranking()
        public = "https://play.google.com/console"
        tools = [self.dots_tool(), self.gui_tool(), self.terra_tool(), self.gui_tool("computer-use")]
        p = self.plan([self.screen(target=public)], [self.opus_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual(p["status"], "ready", node["errors"])
        self.assertEqual((node["route"]["transport"], node["selection"]["rank"]), ("dots", 0))
        # Rank 0 is Simon's own run: a card, nothing sent from here, and the step waits on Simon.
        handoff = node["handoff"]
        self.assertEqual((handoff["kind"], handoff["executed_by"], handoff["status_on_dispatch"]),
                         ("dots-card", "simon", "waiting_external"))
        card = handoff["card"]
        self.assertEqual(set(card), {"purpose", "screen", "action", "copy_text", "success_signal", "if_failed"})
        self.assertIn("미확인", card["screen"])
        self.assertIn(public, card["copy_text"])
        self.assertEqual((node["route"]["reserved_upper_usd"], node["route"]["billing"]["mode"]), (0.0, "owner-run"))
        import run_state
        run_state.validate_plan(p, NOW)
        # A local screen is not dots' to open: Playwright headless is next.
        p = self.plan([self.screen(target="http://localhost:8081")], [self.opus_seat()], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual((node["route"]["transport"], node["selection"]["rank"]), ("playwright", 1))
        self.assertEqual(node["selection"]["skipped"], [{"rank": 0, "tool": "dots", "reasons": ["GUI_DOTS_SCOPE_LOCAL"]}])
        # Playwright down: GPT-6.1 Terra through Codex Computer Use, attended, one run; D-150 ranks it at medium.
        down = [tools[0], self.gui_tool(available=False), tools[2], tools[3]]
        p = self.plan([self.screen(target="Example Console")], [self.opus_seat()], gui_tools=down,
                      host_ref="fixture-host", task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual(p["status"], "ready", node["errors"])
        self.assertEqual((node["route"]["transport"], node["route"]["model"], node["route"]["requested_effort"],
                          node["selection"]["rank"]), ("codex-computer-use", "gpt-6.1-terra", "medium", 2))
        argv = node["handoff"]["argv"]
        self.assertEqual(argv[argv.index("-m") + 1], "gpt-6.1-terra")
        self.assertIn('model_reasoning_effort="medium"', argv)
        self.assertEqual(argv[argv.index("--enable") + 1], "computer_use")
        self.assertNotIn("--ignore-user-config", argv)  # The Codex app registers Computer Use in the user config.
        self.assertIn("--ignore-rules", argv)
        self.assertTrue(node["handoff"]["attended"] and node["handoff"]["one_send"])
        self.assertFalse(node["handoff"]["verified_end_to_end"])
        run_state.validate_plan(p, NOW)
        # Terra over the usage ceiling: this session's Computer Use on Opus 5.5 (here running at xhigh).
        busy = self.terra_tool(quota=dict(self.terra_tool()["quota"], used_pct=85))
        p = self.plan([self.screen(target="Example Console")], [self.opus_seat()],
                      gui_tools=[tools[0], down[1], busy, tools[3]], host_ref="fixture-host", task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual(p["status"], "ready", node["errors"])
        self.assertEqual((node["route"]["transport"], node["route"]["model"], node["route"]["requested_effort"],
                          node["selection"]["rank"]), ("computer-use", "claude-opus-5-5", "xhigh", 3))
        self.assertIn("second monitor", " ".join(node["handoff"]["rules"]))
        skipped = {item["tool"]: item["reasons"] for item in node["selection"]["skipped"]}
        self.assertEqual(skipped["codex-computer-use"], ["GUI_CODEX_QUOTA_UNVERIFIED"])
        self.assertIn("GUI_DOTS_SCOPE_LOCAL", skipped["dots"])

    def test_d143_dots_needs_simon_a_public_screen_and_another_vendor(self):
        public = self.screen(target="https://example.com/admin")
        runtime = {"host_ref": "fixture-host"}
        self.assertEqual(self.m.assess_gui_tool(self.dots_tool(), public, runtime, NOW), [])
        cases = {"GUI_DOTS_NEEDS_SIMON": (self.dots_tool(interactive=False), public),
                 "GUI_DOTS_SCOPE_LOCAL": (self.dots_tool(), self.screen(target="https://192.168.0.10/")),
                 "GUI_TOOL_HOST_MISMATCH": (self.dots_tool(host_ref="other"), public),
                 "GUI_TOOL_STALE": (self.dots_tool(evidence=[]), public),
                 "GUI_TOOL_UNSUPPORTED": (self.dots_tool(surface="codex"), public),
                 "SURFACE_MISMATCH": (self.dots_tool(), self.screen(target="https://example.com", surface="codex"))}
        for reason, (tool, s) in cases.items():
            with self.subTest(reason=reason):
                self.assertIn(reason, self.m.assess_gui_tool(tool, s, runtime, NOW))
        self.assertIn("SAME_VENDOR_REVIEW", self.m.assess_gui_tool(self.dots_tool(), public, runtime, NOW, "openai"))
        # A connected app is dots' screen even without a URL; an explicit local scope wins over a URL.
        self.assertEqual(self.m.assess_gui_tool(self.dots_tool(), self.screen(screen_scope="connected-app"),
                                                runtime, NOW), [])
        self.assertIn("GUI_DOTS_SCOPE_LOCAL", self.m.assess_gui_tool(
            self.dots_tool(), self.screen(target="https://example.com", screen_scope="local"), runtime, NOW))
        for target, scope in (("https://play.google.com/console", "public-web"), ("http://localhost:3000", "local"),
                              ("https://10.0.0.5/x", "local"), ("Example Console", "local"),
                              ("https://intra.local/x", "local"), ("file:///C:/x", "local"),
                              ("https://8.8.8.8/", "public-web")):
            with self.subTest(target=target):
                self.assertEqual(self.m.screen_scope({"target": target}), scope)
        with self.assertRaises(ValueError):
            self.plan([self.screen(screen_scope="cloud")], [self.opus_seat()], gui_tools=[self.dots_tool()],
                      host_ref="fixture-host", task_fit_policy=self.d143_screen_ranking())
        # Login and payment stay with Simon: the card asks before each one.
        p = self.plan([self.screen(target="https://example.com", screen_actions=["read", "login", "submit"])],
                      [self.opus_seat()], gui_tools=[self.dots_tool()], host_ref="fixture-host",
                      task_fit_policy=self.d143_screen_ranking())
        handoff = p["steps"][0]["handoff"]
        self.assertEqual(handoff["confirm_each"], ["login", "submit"])
        self.assertIn("login, submit", handoff["card"]["copy_text"])

    def test_d143_terra_lane_needs_proof_it_is_reachable_and_measured_usage(self):
        s = self.screen(target="Example Console")
        runtime = {"host_ref": "fixture-host"}
        self.assertEqual(self.m.assess_gui_tool(self.terra_tool(), s, runtime, NOW), [])
        billing, quota = self.terra_tool()["billing"], self.terra_tool()["quota"]
        cases = {
            "GUI_CODEX_COMPUTER_USE_UNREACHABLE": [
                {"reachability": dict(self.terra_tool()["reachability"], **{key: False})}
                for key in ("feature", "plugin", "node_repl", "pipe", "node_runtime")] + [{"reachability": None}],
            "GUI_CODEX_TERRA_UNVERIFIED": [{"model_listed": False}, {"effort": "high"}, {"effort": "xhigh"},
                                           {"model": "gpt-6.2-sol"}],
            "GUI_REQUIRES_INTERACTIVE_HOST": [{"interactive": False}],
            "GUI_TOOL_HOST_MISMATCH": [{"host_ref": "other"}],
            "GUI_TOOL_UNSUPPORTED": [{"tool_ref": "computer-use"}, {"host_surface": "claude"}],
            "GUI_CODEX_SUBSCRIPTION_UNVERIFIED": [{"billing": dict(billing, auth_method="apikey")},
                                                  {"billing": dict(billing, api_fallback_disabled=None)},
                                                  {"billing": dict(billing, verified=False)}],
            "GUI_USAGE_LIMIT_REACHED": [{"billing": dict(billing, rate_limit_reached_type="primary")}],
            "GUI_CODEX_QUOTA_UNVERIFIED": [{"quota": dict(quota, used_pct=85)}, {"quota": dict(quota, used_pct=None)},
                                           {"quota": dict(quota, transport="codex-image")},
                                           {"quota": dict(quota, account_ref="other")}],
        }
        for reason, changes in cases.items():
            for change in changes:
                with self.subTest(reason=reason, change=change):
                    self.assertIn(reason, self.m.assess_gui_tool(self.terra_tool(**change), s, runtime, NOW))
        login = self.screen(target="Example Console", screen_actions=["read", "login"])
        self.assertIn("GUI_ACTION_NEEDS_BOT", self.m.assess_gui_tool(self.terra_tool(), login, runtime, NOW))
        self.assertIn("SAME_VENDOR_REVIEW", self.m.assess_gui_tool(self.terra_tool(), s, runtime, NOW, "openai"))

    def test_d143_local_computer_use_runs_only_on_opus_medium_or_above_in_a_claude_session(self):
        # D-150 ranks rank 3 at Opus medium. The session cannot lower its own effort, so medium or above runs.
        ranking = self.d143_screen_ranking()
        tools = [self.gui_tool("computer-use")]
        for effort in ("medium", "high", "max"):
            with self.subTest(effort=effort):
                p = self.plan([self.screen()], [self.opus_seat(effort=effort)], gui_tools=tools,
                              host_ref="fixture-host", task_fit_policy=ranking)
                self.assertEqual(p["steps"][0]["route"]["requested_effort"], effort)
        for seat in (self.opus_seat(effort="low"), self.opus_seat(effort=None), self.host_seat()):
            with self.subTest(seat=seat["model"]):
                p = self.plan([self.screen()], [seat], gui_tools=tools, host_ref="fixture-host",
                              task_fit_policy=ranking)
                self.assertIsNone(p["steps"][0]["route"])
                self.assertIn("GUI_HOST_MODEL_NOT_RANKED", str(p["steps"][0]["rejected_candidates"]))
        # A Codex session's own Computer Use is the Terra lane, not rank 3.
        codex_tool = self.gui_tool("computer-use", host_surface="codex")
        self.assertIn("GUI_TOOL_HOST_UNSUPPORTED",
                      self.m.assess_gui_tool(codex_tool, self.screen(), {"host_ref": "fixture-host"}, NOW))
        p = self.plan([self.screen()], [self.opus_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        self.assertEqual((p["steps"][0]["route"]["model"], p["steps"][0]["route"]["host_candidate_id"]),
                         ("claude-opus-5-5", "host-opus"))
        # D-153: a session on Opus 5.6 (Claude Code 2.1.354+) holds the same seat; Sonnet 5.6 does not.
        p = self.plan([self.screen()], [self.opus_seat(effort="medium", model="claude-opus-5-6")], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertEqual((p["steps"][0]["route"]["model"], p["steps"][0]["route"]["requested_effort"]),
                         ("claude-opus-5-6", "medium"))
        p = self.plan([self.screen()], [self.opus_seat(model="claude-sonnet-5-6")], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertIsNone(p["steps"][0]["route"])
        self.assertIn("GUI_HOST_MODEL_NOT_RANKED", str(p["steps"][0]["rejected_candidates"]))

    def prose_ranking(self):
        """The D-143 shape on today's prose lane: Neon via agy, then GPT-6.3 Astra high (Codex CLI), then Sonnet
        5.5 xhigh (subagent). D-150 ranks Opus instead of Astra and Sonnet; this fixture keeps the Astra exception
        and the length ladder covered."""
        policy = self.task_fit_fixture(task_type="KOREAN_PROSE")
        policy["profiles"] = {"KOREAN_PROSE": [
            {"tool": "gemini-4-neon-medium", "rank": 0, "basis": ["D-143"]},
            {"model": "gpt-6.3-astra", "rank": 1, "basis": ["D-143"], "efforts": ["high"]},
            {"model": "claude-sonnet-5-5", "rank": 2, "basis": ["D-143"], "efforts": ["xhigh"]}]}
        policy["fallback_task_types"] = {"KOREAN_PROSE": "KOREAN_DOC"}
        return policy

    def prose_seats(self, astra_used=10, sonnet_used=10):
        efforts = ["low", "medium", "high", "xhigh"]
        astra = candidate("astra", surface="codex", transport="cli", model="gpt-6.3-astra", quality_tier=3,
                          provider_efforts=efforts, transport_efforts=efforts,
                          capabilities=["reasoning", "code", "research", "writing"])
        astra["quota"]["used_pct"] = astra_used
        sonnet = candidate("sonnet", surface="claude", transport="host-subagent", model="claude-sonnet-5-5",
                           agent_model="sonnet", quality_tier=3, provider_efforts=efforts, transport_efforts=efforts,
                           capabilities=["reasoning", "code", "research", "writing"])
        sonnet["quota"]["used_pct"] = sonnet_used
        return [astra, sonnet]

    def test_d143_korean_prose_ranks_astra_high_then_sonnet_xhigh_and_effort_follows_length(self):
        ranking = self.prose_ranking()
        review = step("check", task="Fact-check numbers, names and claims against the brief",
                      verify_of="read", depends_on=["read"])
        reviewer = candidate("reviewer", surface="codex", quality_tier=3)  # Reviews Sonnet's draft (another vendor).
        busy_neon = [agy_prose_tool(quota=dict(agy_prose_tool()["quota"], used_pct=90))]

        def draft(length=None, **changes):
            node = self.typed("KOREAN_PROSE", task="Draft a Korean notice from the brief", skills=[],
                              cli=cli_binding("codex"))
            node.update(changes)
            if length is not None:
                node["length_chars"] = length
            return node

        def planned(node, seats, tools):
            p = self.plan([node, review], seats + [reviewer], prose_tools=tools, task_fit_policy=ranking)
            return p, p["steps"][0]

        p, node = planned(draft(), self.prose_seats(), [agy_prose_tool()])
        self.assertEqual((node["route"]["transport"], node["selection"]["rank"]), ("agy-prose", 0))
        # Neon over the ceiling: Astra through the Codex CLI runner, at high or lower for short text.
        for length, effort in ((None, "high"), (300, "low"), (301, "medium"), (1500, "medium"), (1501, "high")):
            with self.subTest(length=length):
                p, node = planned(draft(length), self.prose_seats(), busy_neon)
                self.assertEqual(p["status"], "ready", [s["errors"] for s in p["steps"]])
                self.assertEqual((node["route"]["model"], node["route"]["transport"], node["route"]["requested_effort"],
                                  node["selection"]["rank"]), ("gpt-6.3-astra", "cli", effort, 1))
                self.assertEqual(node["handoff"]["runner"], "scripts/execute_codex_cli.py")
                self.assertEqual(node["handoff"]["fact_check"], "host-review-step")
                self.assertEqual(node["handoff"]["effort_by_length"],
                                 {"length_chars": length, "ranked_effort": "high", "effort": effort})
                self.assertEqual(node["principles"], list(self.m.PROSE_RULES))
        self.assertEqual(node["selection"]["skipped"],
                         [{"rank": 0, "tool": "gemini-4-neon-medium", "reasons": ["PROSE_QUOTA_UNVERIFIED"]}])
        # Astra busy too: Sonnet 5.5 as a subagent of this session, xhigh for long text.
        for length, effort in ((5000, "xhigh"), (1000, "high"), (120, "medium")):
            with self.subTest(sonnet=length):
                p, node = planned(draft(length), self.prose_seats(astra_used=90), busy_neon)
                self.assertEqual(p["status"], "ready", [s["errors"] for s in p["steps"]])
                self.assertEqual((node["route"]["model"], node["route"]["transport"], node["selection"]["rank"]),
                                 ("claude-sonnet-5-5", "host-subagent", 2))
                self.assertEqual(node["handoff"]["agent"], {"model": "sonnet", "effort": effort})
        self.assertIn("INCLUDED_USAGE_CEILING", str(node["selection"]["skipped"]))
        # The Codex CLI runner takes only a tool-free node with its exact binding; Sonnet takes the rest.
        p, node = planned(draft(5000, skills=["explain"]), self.prose_seats(), busy_neon)
        self.assertEqual(node["route"]["model"], "claude-sonnet-5-5")
        self.assertIn("CLI_NODE_UNSUPPORTED", str(node["rejected_candidates"]))
        # Every rank blocked: no route, and the fallback task type is named.
        p, node = planned(draft(), self.prose_seats(astra_used=90, sonnet_used=90), busy_neon)
        self.assertIsNone(node["route"])
        self.assertIn("KOREAN_PROSE_REQUIRES_VERIFIED_TOOL", node["errors"])
        self.assertEqual(node["selection"]["fallback_task_type"], "KOREAN_DOC")
        self.assertEqual([item["rank"] for item in node["selection"]["skipped"]], [0, 1, 2])
        for bad in (0, -5, "300", True, 2.5):
            with self.subTest(length_chars=bad), self.assertRaises(ValueError):
                self.plan([draft(bad), review], self.prose_seats(), prose_tools=busy_neon, task_fit_policy=ranking)

    def test_d143_prose_effort_ladder_and_the_astra_exception_stay_narrow(self):
        effort = self.m.prose_effort
        self.assertEqual([effort("high", n) for n in (None, 1, 300, 301, 1500, 1501)],
                         ["high", "low", "low", "medium", "medium", "high"])
        self.assertEqual([effort("xhigh", n) for n in (300, 1500, 1501)], ["medium", "high", "xhigh"])
        self.assertEqual(effort("low", 10), "low")
        astra = candidate("astra", transport="cli", model="gpt-6.3-astra")
        prose = {"task_type": "KOREAN_PROSE"}
        for level in ("low", "medium", "high"):
            self.assertEqual(self.m.owner_gpt_policy(astra, level, prose), [])
        self.assertIn("EFFORT_PINNED_BY_OWNER", self.m.owner_gpt_policy(astra, "xhigh", prose))
        # D-150: an exception replaces the xhigh pin for its one task type; other types keep the pin.
        for task, allowed in (("WRITING", "medium"), ("CODE_CLEANUP", "high"), ("DESIGN_UI", "high")):
            with self.subTest(task=task):
                node = {"task_type": task}
                self.assertEqual(self.m.owner_gpt_policy(astra, allowed, node), [])
                for other in {"low", "medium", "high", "xhigh"} - {allowed}:
                    self.assertIn("EFFORT_PINNED_BY_OWNER", self.m.owner_gpt_policy(astra, other, node))
        for task in ("CODE_NEW", "PLAN_ARCHITECTURE"):
            self.assertEqual(self.m.owner_gpt_policy(astra, "xhigh", {"task_type": task}), [])
            self.assertIn("EFFORT_PINNED_BY_OWNER", self.m.owner_gpt_policy(astra, "high", {"task_type": task}))
        ranking = self.prose_ranking()
        self.m.validate_task_fit_policy(ranking)
        for task, efforts in (("KOREAN_PROSE", ["xhigh"]), ("KOREAN_PROSE", ["max"]), ("WRITING", ["high"]),
                              ("CODE_CLEANUP", ["medium"]), ("CODE_NEW", ["high"])):
            with self.subTest(task=task, efforts=efforts), self.assertRaises(ValueError):
                bad = copy.deepcopy(ranking)
                bad["profiles"][task] = [{"model": "gpt-6.3-astra", "rank": 0, "basis": ["D-143"], "efforts": efforts}]
                self.m.validate_task_fit_policy(bad)
        # Only KOREAN_PROSE mixes tools and models; another tool-ranked kind still refuses a model row.
        bad = copy.deepcopy(ranking)
        bad["profiles"]["IMAGE_GENERATION"] = [{"model": "gpt-6.3-astra", "rank": 0, "basis": ["D-143"]}]
        with self.assertRaises(ValueError):
            self.m.validate_task_fit_policy(bad)


    def test_gui_uses_the_bot_first_and_local_tools_only_when_it_is_blocked(self):
        # D-129 (Simon 2026-11-16): local tools are the fallback when Grok Bot cannot run.
        tools = [self.gui_tool(), self.gui_tool("claude-in-chrome"), self.gui_tool("computer-use")]
        ranking = self.gui_ranking()
        p = self.plan([self.gui()], [self.bot(), self.host_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual((node["route"]["transport"], node["selection"]["mode"], node["selection"]["rank"]),
                         ("bot", "ranked", 0))
        paused = self.bot(bot_status="paused")
        p = self.plan([self.gui()], [paused, self.host_seat()], gui_tools=tools, host_ref="fixture-host", task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual(p["status"], "ready", node["errors"])
        self.assertEqual((node["route"]["surface"], node["route"]["transport"]), ("claude", "playwright"))
        self.assertEqual((node["route"]["vendor"], node["route"]["host_candidate_id"]), ("anthropic", "host-claude"))
        self.assertEqual(node["route"]["billing"]["account_ref"], "test-account")
        # Codex review #211: the fallback runs through readiness and durable registration.
        import run_state
        self.assertEqual(self.m.ready_steps(p, [], NOW), ["read"])
        with tempfile.TemporaryDirectory(prefix="vibe-gui-state-") as folder:
            store = run_state.Store(Path(folder) / "state.sqlite3")
            store.initialize()
            store.register(p, now=NOW)
            self.assertEqual(store.ready("test-run", NOW), ["read"])
        # The host session pays in included usage: over the D-74 ceiling, no local route.
        busy = self.host_seat()
        busy["quota"]["used_pct"] = 90
        blocked = self.plan([self.gui()], [paused, busy], gui_tools=tools, host_ref="fixture-host",
                            task_fit_policy=ranking)
        self.assertIn("GUI_HOST_USAGE_UNVERIFIED", str(blocked["steps"][0]["rejected_candidates"]))
        self.assertIsNone(blocked["steps"][0]["route"])
        # Codex review #211: the host's model must be verified as included, like any host route.
        for change in ({"model_included": False}, {"included_model": None}, {"included_model": "other-model"}):
            with self.subTest(billing=change):
                unpaid = self.host_seat()
                unpaid["billing"] = dict(unpaid["billing"], **change)
                p = self.plan([self.gui()], [paused, unpaid], gui_tools=tools, host_ref="fixture-host",
                              task_fit_policy=ranking)
                self.assertIn("GUI_HOST_USAGE_UNVERIFIED", str(p["steps"][0]["rejected_candidates"]))
                self.assertIsNone(p["steps"][0]["route"])
        # Codex review #211: an unavailable or registry-rejected host candidate cannot pay for it.
        # (constrain_runtime turns registry problems into available=False before this point.)
        for change in ({"available": False}, {"lifecycle": "retired"}, {"evidence": ""}):
            with self.subTest(host=change):
                p = self.plan([self.gui()], [paused, self.host_seat(**change)], gui_tools=tools,
                              host_ref="fixture-host", task_fit_policy=ranking)
                self.assertIn("GUI_HOST_USAGE_UNVERIFIED", str(p["steps"][0]["rejected_candidates"]))
        # The host now performs the screen work, so the node's quality floor applies to it.
        weak = self.host_seat(quality_tier=1)
        p = self.plan([self.gui(demand="critical", quality_floor=3)], [paused, weak], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertIn("GUI_HOST_QUALITY_FLOOR", str(p["steps"][0]["rejected_candidates"]))
        self.assertIsNone(p["steps"][0]["route"])
        strong = self.host_seat(quality_tier=3)
        p = self.plan([self.gui(demand="critical", quality_floor=3)], [paused, strong], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertEqual(p["steps"][0]["route"]["transport"], "playwright")
        # The route never outlives the host candidate's own registry deadline.
        import model_registry
        cands = [paused, self.host_seat()]
        registry = fixture_registry(cands)
        registry["checked_at"] = (datetime.fromisoformat(NOW)
                                  - timedelta(seconds=model_registry.MAX_FACT_AGE_SECONDS - 60)).isoformat()
        p = self.m.make_plan({"run_id": "gui-expiry", "steps": [self.gui()], "budget": {}}, self.catalog,
                             {"candidates": cands, "tools": [], "observed_at": NOW, "gui_tools": tools,
                              "host_ref": "fixture-host"}, NOW, registry, ranking)
        route = p["steps"][0]["route"]
        self.assertEqual(route["transport"], "playwright")
        self.assertLessEqual(datetime.fromisoformat(route["valid_until"]),
                             datetime.fromisoformat(NOW) + timedelta(seconds=60))
        later = (datetime.fromisoformat(NOW) + timedelta(seconds=120)).isoformat()
        self.assertEqual(self.m.ready_steps(p, [], later), [])
        # A local GUI reviewer never shares the producer's vendor.
        producer = step("draft", surface="claude")
        review = self.gui(id="check", verify_of="draft", depends_on=["draft"])
        p = self.plan([producer, review], [candidate("claude-writer", surface="claude", effective_effort="low"),
                                           paused, self.host_seat()],
                      gui_tools=tools, host_ref="fixture-host", task_fit_policy=ranking)
        check = next(n for n in p["steps"] if n["id"] == "check")
        self.assertIn("SAME_VENDOR_REVIEW", str(check["rejected_candidates"]))
        self.assertIsNone(check["route"])
        # A node pinned to the Bot surface never moves to another provider.
        pinned = self.plan([self.gui(surface="grok-bot")], [paused, self.host_seat()], gui_tools=tools,
                           host_ref="fixture-host", task_fit_policy=ranking)
        self.assertIn("SURFACE_MISMATCH", str(pinned["steps"][0]["rejected_candidates"]))
        self.assertIsNone(pinned["steps"][0]["route"])
        self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 1))
        self.assertEqual(node["selection"]["skipped"][0]["tool"], "bot")
        self.assertIn("BOT_INACTIVE", node["selection"]["skipped"][0]["reasons"])
        self.assertEqual(node["handoff"]["kind"], "host-gui")
        self.assertEqual(node["handoff"]["screen_actions"], ["read"])
        # A signed-in screen cannot use the isolated browser; Simon's Chrome is next.
        p = self.plan([self.gui(signed_in=True)], [paused, self.host_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        self.assertEqual(p["steps"][0]["route"]["transport"], "claude-in-chrome")
        self.assertIn("GUI_NEEDS_SIGNED_IN_BROWSER", str(p["steps"][0]["rejected_candidates"]))
        # Chrome and Computer Use need Simon at an interactive session; nothing else is left.
        away = [self.gui_tool("claude-in-chrome", interactive=False),
                self.gui_tool("computer-use", interactive=False)]
        p = self.plan([self.gui(signed_in=True)], [paused, self.host_seat()], gui_tools=away, host_ref="fixture-host",
                      task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertEqual(p["status"], "blocked")
        self.assertIn("NO_ELIGIBLE_ROUTE", node["errors"])
        self.assertEqual(node["selection"]["mode"], "situational")
        self.assertIn("GUI_REQUIRES_INTERACTIVE_HOST", str(node["rejected_candidates"]))
        # Without a usable table the local order is the same; the host judges.
        p = self.plan([self.gui()], [paused, self.host_seat()], gui_tools=tools, host_ref="fixture-host")
        self.assertEqual(p["steps"][0]["route"]["transport"], "playwright")
        self.assertEqual(p["steps"][0]["selection"]["mode"], "situational")

    def test_local_gui_never_types_credentials_or_payment_and_confirms_irreversible_steps(self):
        tools = [self.gui_tool(), self.gui_tool("claude-in-chrome")]
        paused = self.bot(bot_status="paused")
        for action in ("login", "payment"):
            with self.subTest(action=action):
                p = self.plan([self.gui(screen_actions=["read", action])], [paused, self.host_seat()], gui_tools=tools,
                              host_ref="fixture-host", task_fit_policy=self.gui_ranking())
                self.assertIn("NO_ELIGIBLE_ROUTE", p["steps"][0]["errors"])
                self.assertIn("GUI_ACTION_NEEDS_BOT", str(p["steps"][0]["rejected_candidates"]))
        p = self.plan([self.gui(screen_actions=["read", "submit", "delete"])], [paused, self.host_seat()], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=self.gui_ranking())
        handoff = p["steps"][0]["handoff"]
        self.assertEqual(handoff["confirm_each"], ["delete", "submit"])
        self.assertTrue(any("Never type passwords" in rule for rule in handoff["rules"]))
        self.assertTrue(any("pointer-lock guard" in rule for rule in handoff["rules"]))
        cases = {"GUI_POINTER_LOCK_UNGUARDED": self.gui_tool(pointer_lock_guard=False),
                 "GUI_PLAYWRIGHT_NOT_HEADLESS_ISOLATED": self.gui_tool(headless=False),
                 "GUI_TOOL_HOST_MISMATCH": self.gui_tool(host_ref="other-host"),
                 "GUI_TOOL_STALE": self.gui_tool(observed_at="2026-09-23T09:00:00+00:00"),
                 "GUI_TOOL_HOST_UNSUPPORTED": self.gui_tool("claude-in-chrome", host_surface="codex")}
        for reason, tool in cases.items():
            with self.subTest(reason=reason):
                p = self.plan([self.gui()], [paused, self.host_seat()], gui_tools=[tool], host_ref="fixture-host",
                              task_fit_policy=self.gui_ranking())
                self.assertIn(reason, str(p["steps"][0]["rejected_candidates"]))
                self.assertIsNone(p["steps"][0]["route"])
        for bad in ({"screen_actions": []}, {"screen_actions": ["read", "read"]},
                    {"screen_actions": ["hack"]}, {"signed_in": "yes"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.plan([self.gui(**bad)], [paused])

    def test_bot_has_no_invented_effort(self):
        p = self.plan([self.gui()], [self.bot()])
        self.assertEqual(p["status"], "ready")
        self.assertIsNone(p["steps"][0]["route"]["requested_effort"])
        self.assertEqual(p["steps"][0]["route"]["vendor"], "xai")
        self.assertEqual(p["steps"][0]["handoff"]["mode"], "console")

    def test_bot_needs_included_subscription_usage_not_a_model_claim(self):
        for included in (None, False):
            with self.subTest(included=included):
                billing = dict(self.bot()["billing"], bot_usage_included=included,
                               model_included=True)
                p = self.plan([self.gui()], [self.bot(billing=billing)])
                self.assertEqual(p["status"], "blocked")
                self.assertIn("BOT_USAGE_INCLUSION_UNVERIFIED", str(p))
        billing = dict(self.bot()["billing"], model_included=None)
        self.assertEqual(self.plan([self.gui()], [self.bot(billing=billing)])["status"], "ready")

    def test_bot_credit_fallback_proof_is_not_required_while_usage_remains(self):
        billing = dict(self.bot()["billing"])
        billing.pop("paid_credit_fallback_disabled")
        billing["extra_usage_enabled"] = None
        p = self.plan([self.gui()], [self.bot(billing=billing)])
        self.assertEqual(p["status"], "ready", p["errors"])
        self.assertNotIn("PAID_CREDIT", str(p))
        quota = dict(self.bot()["quota"], used_pct=85)
        p = self.plan([self.gui()], [self.bot(billing=billing, quota=quota)])
        self.assertEqual(p["status"], "blocked")
        self.assertIn("INCLUDED_USAGE_CEILING", str(p))

    def test_xai_quota_must_match_exact_surface_transport_and_account(self):
        # A synthetic host route isolates quota binding from the unavailable CLI adapter.
        for surface, node, good in (("grok", step(surface="grok"), candidate(
                                        "grok", surface="grok", transport="host", effective_effort="low")),
                                    ("grok-bot", self.gui(), self.bot())):
            self.assertEqual(self.plan([node], [good])["status"], "ready")
            for field, wrong in (("surface", "grok-bot" if surface == "grok" else "grok"),
                                 ("transport", "cli" if surface == "grok-bot" else "bot"),
                                 ("account_ref", "other-account"), ("evidence", ""),
                                 ("state", "reset-unobserved")):
                with self.subTest(surface=surface, field=field):
                    bad = copy.deepcopy(good)
                    bad["quota"][field] = wrong
                    p = self.plan([node], [bad])
                    self.assertEqual(p["status"], "blocked")
                    self.assertIn("QUOTA_BINDING_UNVERIFIED", str(p))

    def test_held_bot_is_not_routed(self):
        p = self.plan([self.gui()], [self.bot(bot_status="ON HOLD")])
        self.assertIn("BOT_INACTIVE", str(p))

    def test_reported_roster_status_is_not_live_bot_evidence(self):
        reported = "active - reported in user-supplied 2026-09-24 snapshot; live access unverified"
        for status in (reported, "ACTIVE (reported)", None, 1):
            with self.subTest(status=status):
                p = self.plan([self.gui()], [self.bot(bot_status=status)])
                self.assertEqual(p["status"], "blocked")
                self.assertIn("BOT_INACTIVE", p["steps"][0]["rejected_candidates"][0]["reasons"])
        self.assertEqual(self.plan([self.gui()], [self.bot(bot_status="active")])["status"], "ready")

    def test_grok_and_bot_are_not_independent_verifiers(self):
        steps = [step(surface="grok"), self.gui(id="review", verify_of="read", depends_on=["read"])]
        p = self.plan(steps, [candidate("grok", surface="grok", transport="host",
                                        effective_effort="low"), self.bot()])
        self.assertIn("SAME_VENDOR_REVIEW", str(p))

    def test_writes_require_independent_review(self):
        self.assertIn("MISSING_REVIEW", str(self.plan([step(writes=True)])))

    def test_host_cannot_claim_model_switch(self):
        c = candidate(transport="host", effective_effort="high")
        self.assertIn("HOST_EFFORT_MISMATCH", str(self.plan(candidates=[c])))

    def test_requests_are_not_mutated(self):
        nodes = [step()]
        before = copy.deepcopy(nodes)
        self.plan(nodes)
        self.assertEqual(nodes, before)

    def test_writer_waits_when_required_reviewer_is_unroutable(self):
        p = self.plan([step(writes=True), step("review", verify_of="read", depends_on=["read"])])
        self.assertEqual(p["status"], "blocked")
        self.assertEqual(self.m.ready_steps(p, [], now=NOW), [])

    def test_old_run_or_changed_plan_evidence_is_rejected(self):
        p = self.plan([step(), step("summary", depends_on=["read"])])
        for wrong in ({"run_id": "old-run"}, {"plan_digest": "old-plan"}):
            events = self.events(p, {"id": "read", "status": "done", "verified": True, "evidence": ["old"]})
            events[0].update(wrong)
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                self.m.ready_steps(p, events, now=NOW)

    def test_local_cannot_hide_llm_spend(self):
        for binary in ("grok", "codex", "claude", "agy"):
            argv = [binary, "-p", "paid request"]
            p = self.plan([step(kind="local", skills=[], argv=argv, software=[binary])], [],
                          tools=[binary], tool_costs=[self.tool_cost(argv)])
            self.assertIn("LLM_CLI_AS_LOCAL", str(p))

    def test_unverified_wrapper_is_not_free(self):
        p = self.plan([step(kind="local", skills=[], argv=["python", "api.py"], software=["python"])],
                      [], tools=["python"])
        self.assertIn("LOCAL_COST_UNVERIFIED", str(p))

    def test_local_zero_quote_requires_explicit_transitive_effects_and_nonmetered_billing(self):
        argv = ["python", "fixed-local-fixture.py"]
        local = step(kind="local", skills=[], argv=argv, software=["python"])
        quote = self.tool_cost(argv)
        for change, reason in (({"transitive_effects_audited": False}, "LOCAL_EFFECTS_UNVERIFIED"),
                               ({"billing_mode": "metered"}, "SUBSCRIPTION_ONLY"),
                               ({"billing_mode": "unknown"}, "LOCAL_BILLING_UNVERIFIED"),
                               ({"billing_mode": "nonmetered", "upper_usd_per_attempt": 1},
                                "LOCAL_BILLING_UNVERIFIED")):
            with self.subTest(change=change):
                plan = self.plan([local], [], tools=["python"], tool_costs=[dict(quote, **change)])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn(reason, plan["steps"][0]["errors"])
        for removed, reason in (("transitive_effects_audited", "LOCAL_EFFECTS_UNVERIFIED"),
                                ("billing_mode", "LOCAL_BILLING_UNVERIFIED")):
            with self.subTest(removed=removed):
                incomplete = dict(quote)
                incomplete.pop(removed)
                plan = self.plan([local], [], tools=["python"], tool_costs=[incomplete])
                self.assertIn(reason, plan["steps"][0]["errors"])
        self.assertEqual(self.plan([local], [], tools=["python"], tool_costs=[quote])["status"], "ready")

    def test_gstack_bin_local_tool_handoff_requests_isolation(self):
        script = "C:/Users/fixture/.claude/skills/gstack/bin/gstack-config"
        for argv, software, flagged in (
                ([script, "get", "telemetry"], script, True),
                (["bash", script.replace("/", "\\"), "get", "telemetry"], "bash", True),
                (["sh", "/home/fixture/.claude/skills/gstack/bin/gstack-slug"], "sh", True),
                (["python", "/home/fixture/skills/gstack/bin"], "python", False),
                (["bash", "/fixture/skills/not-gstack/bin/tool"], "bash", False),
                (["python", "fixed-local-fixture.py"], "python", False)):
            with self.subTest(argv=argv):
                p = self.plan([step(kind="local", skills=[], argv=argv, software=[software])], [],
                              tools=[software], tool_costs=[self.tool_cost(argv)])
                self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
                handoff = p["steps"][0]["handoff"]
                self.assertEqual(handoff.get("gstack_isolation"), True if flagged else None)
                self.assertEqual(handoff["argv"], argv)

    def test_gstack_skill_host_and_orca_handoffs_carry_isolation_brief(self):
        self.catalog["review"] = {"name": "review", "path": "/fixture/review/SKILL.md",
                                  "description": "Pre-landing PR review. (gstack)"}
        self.catalog["qa"] = {"name": "qa", "path": "/home/fixture/.claude/skills/gstack/qa/SKILL.md",
                              "description": "QA"}
        for skills, transport, expected in ((["review"], "host", "required"),
                                            (["explain", "qa"], "host", "required"),
                                            (["review"], "orca", "best-effort"),
                                            (["explain"], "host", None),
                                            (["explain"], "orca", None)):
            with self.subTest(skills=skills, transport=transport):
                p = self.plan([step(skills=skills)], [candidate(transport=transport)])
                handoff = p["steps"][0]["handoff"]
                self.assertEqual(handoff.get("gstack_isolation"), expected)
                if expected is None:
                    self.assertNotIn("gstack_brief", handoff)
                    continue
                brief = handoff["gstack_brief"]
                for text in ("run_state.py\" gstack-env --run 'test-run'", "export line",
                             "TELEMETRY: off", "UPDATE_CHECK: false", "stop this node"):
                    self.assertIn(text, brief)
                self.assertEqual(brief.startswith("Orca cannot pass environment"), transport == "orca")
                if transport == "host":
                    self.assertEqual(p["status"], "ready", p["errors"])

    def test_gstack_bin_in_any_argv_element_requests_isolation(self):
        bin_dir = "/home/fixture/.claude/skills/gstack/bin/"
        for argv in (["bun", bin_dir + "gstack-gbrain-sync.ts"],
                     ["node", bin_dir + "gstack-render.ts"],
                     ["env", "bash", bin_dir + "gstack-config", "get", "telemetry"],
                     ["bash", "-c", bin_dir + "gstack-config get telemetry"],
                     ["bash", "-c", "cd /repo && ~/.claude/skills/gstack/bin/gstack-slug"],
                     ["python", "C:\\fixture\\.claude\\skills\\gstack\\bin\\gstack-detach"]):
            with self.subTest(argv=argv):
                p = self.plan([step(kind="local", skills=[], argv=argv, software=[argv[0]])], [],
                              tools=[argv[0]], tool_costs=[self.tool_cost(argv)])
                self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
                self.assertIs(p["steps"][0]["handoff"].get("gstack_isolation"), True)
        for argv in (["bash", "-c", "echo myskills/gstack/bin/x"], ["node", "/fixture/skills/gstack/binary/x.ts"]):
            self.assertFalse(self.m.gstack_command(argv))

    def test_simonk_runtime_paths_count_as_gstack(self):
        # D-117: the runtime moved to ~/.simonk/runtime and its state to ~/.simonk/state.
        for argv in (["bash", "-c", "~/.simonk/runtime/bin/gstack-config get telemetry"],
                     ["bash", "C:\\Users\\me\\.simonk\\runtime\\bin\\gstack-slug"]):
            with self.subTest(argv=argv):
                self.assertTrue(self.m.gstack_command(argv))
        for body in (b"mkdir -p ~/.simonk/state/sessions", b'cat "$HOME/.simonk/state/projects/x"',
                     b"_UPD=$(~/.simonk/runtime/bin/gstack-update-check || true)"):
            with self.subTest(body=body):
                self.assertTrue(self.m.GSTACK_REFERENCE.search(body))
        for argv in (["bash", "-c", "echo my.simonk/runtime/bin/x"], ["node", "/x/.simonk/runtimes/bin/y.ts"]):
            with self.subTest(argv=argv):
                self.assertFalse(self.m.gstack_command(argv))

    def gstack_root(self, folder):
        # Gstack-derived preambles as packaged in a plugin: no "(gstack)" suffix, no gstack path part.
        root = Path(folder) / "simonk-stack" / "skills"
        for name, body in (("qa", "_UPD=$(~/.claude/skills/gstack/bin/gstack-update-check || true)\n"),
                           ("ship", "mkdir -p ~/.gstack/sessions\n"),
                           ("learn", 'cat "${GSTACK_HOME:-$HOME/.gstack}/projects/x/learnings.jsonl"\n'),
                           ("explain", "Read the code and explain it.\n")):
            (root / name).mkdir(parents=True)
            (root / name / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Use when {name} is requested.\n---\n\n```bash\n{body}```\n",
                encoding="utf-8", newline="\n")
        return root

    def gstack_plan(self, catalog, name, transport="host"):
        c = candidate(transport=transport)
        return self.m.make_plan({"run_id": "r1", "steps": [step(skills=[name])], "budget": {}}, catalog,
                                {"candidates": [c], "tools": [], "observed_at": NOW}, NOW, fixture_registry([c]))

    def test_inventory_flags_gstack_preamble_skills_for_isolation(self):
        with tempfile.TemporaryDirectory(prefix="vibe-inventory-") as folder:
            root = self.gstack_root(folder)
            catalog = self.m.skill_inventory([root])["catalog"]
            shadow = Path(folder) / "shadow"
            (shadow / "explain").mkdir(parents=True)
            (shadow / "explain" / "SKILL.md").write_text(
                "---\nname: explain\ndescription: Shadowed copy.\n---\n\ntouch ~/.gstack/x\n", encoding="utf-8")
            shadowed = self.m.skill_inventory([root, shadow])["catalog"]["explain"]
        for name in ("qa", "ship", "learn"):
            self.assertIs(catalog[name].get("gstack"), True)
            for transport, level in (("host", "required"), ("orca", "best-effort")):
                with self.subTest(name=name, transport=transport):
                    handoff = self.gstack_plan(catalog, name, transport)["steps"][0]["handoff"]
                    self.assertEqual(handoff.get("gstack_isolation"), level)
                    self.assertIn("gstack-env --run 'r1'", handoff["gstack_brief"])
        self.assertNotIn("gstack", catalog["explain"])
        self.assertNotIn("gstack_isolation", self.gstack_plan(catalog, "explain")["steps"][0]["handoff"])
        self.assertNotIn("gstack", shadowed)
        self.assertIs(shadowed["alternatives"][0]["gstack"], True)
        self.assertTrue(self.m.gstack_skill(shadowed))
        self.assertTrue(self.m.gstack_skill({"path": "/x/qa/SKILL.md",
                                             "description": "Use for QA. (gstack) Voice triggers: run QA."}))

    def test_gstack_flag_keeps_inventory_and_non_gstack_plan_digests(self):
        with tempfile.TemporaryDirectory(prefix="vibe-inventory-") as folder:
            root = self.gstack_root(folder)
            after = self.m.skill_inventory([root])
            with patch.object(self.m, "GSTACK_REFERENCE", re.compile(rb"(?!)")):
                before = self.m.skill_inventory([root])  # Detection as it was before the flag.
        self.assertNotIn("gstack", before["catalog"]["qa"])
        self.assertIs(after["catalog"]["qa"]["gstack"], True)
        self.assertEqual(after["inventory_digest"], before["inventory_digest"])
        for transport in ("host", "orca"):
            with self.subTest(transport=transport):
                self.assertEqual(self.gstack_plan(after["catalog"], "explain", transport)["plan_digest"],
                                 self.gstack_plan(before["catalog"], "explain", transport)["plan_digest"])
                self.assertNotEqual(self.gstack_plan(after["catalog"], "qa", transport)["plan_digest"],
                                    self.gstack_plan(before["catalog"], "qa", transport)["plan_digest"])

    def test_gstack_brief_does_not_depend_on_install_path(self):
        self.catalog["review"] = {"name": "review", "path": "/fixture/review/SKILL.md",
                                  "description": "Pre-landing PR review. (gstack)"}
        first = self.plan([step(skills=["review"])], [candidate(transport="orca")])
        with patch.object(self.m, "SCRIPT_ROOT", Path("/other/install/vibe/scripts")):
            second = self.plan([step(skills=["review"])], [candidate(transport="orca")])
        brief = first["steps"][0]["handoff"]["gstack_brief"]
        self.assertEqual(second["steps"][0]["handoff"], first["steps"][0]["handoff"])
        self.assertNotIn(self.m.SCRIPT_ROOT.as_posix(), brief)
        self.assertIn("python -B \"<vibe skill folder>/scripts/run_state.py\" gstack-env --run 'test-run'", brief)

    def test_docs_pin_debate_version_and_state_gstack_limits(self):
        skill = (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue("`/ai-debate` >= 0.2.0" in skill)
        # The contract is an index plus topic files under references/orchestration/.
        refs = SCRIPT.parent.parent / "references"
        doc = "\n".join(path.read_text(encoding="utf-8") for path in
                        [refs / "orchestration.md", *sorted((refs / "orchestration").glob("*.md"))])
        for text in ("instruction-level", "274 lines", "gstack-detach", "gstack-repo-mode",
                     "repo classifier", "TASK_SPEC_CHANGED", "TASK_SPEC_MISMATCH"):
            with self.subTest(text=text):
                self.assertTrue(text in doc, text)
        self.assertFalse("46 lines" in doc)

    def test_metered_local_quote_requires_positive_authorized_budget(self):
        argv = ["python", "api.py"]
        local = step(kind="local", skills=[], argv=argv, software=["python"])
        quote = dict(self.tool_cost(argv), billing_mode="metered", upper_usd_per_attempt="0.25")
        blocked = self.plan([local], [], tools=["python"], tool_costs=[quote])
        self.assertIn("SUBSCRIPTION_ONLY", blocked["steps"][0]["errors"])
        allowed = self.plan([local], [], budget={"approved_usd": "0.5"},
                            tools=["python"], tool_costs=[quote])
        self.assertEqual(allowed["status"], "ready")
        self.assertEqual(allowed["budget"]["reserved_upper_usd"], 0.5)

    def test_local_test_cannot_replace_independent_review(self):
        argv = ["echo", "PASS"]
        p = self.plan([step(writes=True), step("test", kind="local", skills=[], argv=argv,
                      software=["echo"], verify_of="read", depends_on=["read"])],
                      tools=["echo"], tool_costs=[self.tool_cost(argv)])
        self.assertEqual(p["status"], "blocked")

    def test_nonfinite_quality_and_invalid_rank_are_rejected(self):
        for change in ({"quality_tier": float("nan")}, {"quality_tier": True},
                       {"resource_rank": float("nan")}, {"resource_rank": -1}):
            self.assertEqual(self.plan(candidates=[candidate(**change)])["status"], "blocked")

    def test_budget_comparison_does_not_round_up_authorization(self):
        c = candidate(billing={"mode": "api", "verified": True}, upper_usd_per_attempt="1")
        p = self.plan(candidates=[c], budget={"approved_usd": "0.9999999999999999999999", "max_attempts": 1})
        self.assertEqual(p["status"], "blocked")

    def test_bot_result_requires_actual_correlated_screenshot(self):
        import json
        bot_root = SCRIPT.parent.parent.parent / "vibe-bot"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            meta, result, evidence = root / "meta.json", root / "result.md", root / "evidence.json"
            meta.write_text(json.dumps({"nonce": "vb-1234abcd", "mode": "console", "target": "Console"}), encoding="utf-8")
            result.write_text("vb-1234abcd\n메뉴 경로: Settings > Status\n값: ready", encoding="utf-8")
            self.assertTrue(self.m.verify_bot_result(bot_root, meta, result, "vb-1234abcd"))
            evidence.write_text(json.dumps({"nonce": "vb-1234abcd", "target": "Console", "images": ["missing.png"]}), encoding="utf-8")
            self.assertTrue(self.m.verify_bot_result(bot_root, meta, result, "vb-1234abcd", evidence))

    def test_bot_positive_result_and_directory_escape(self):
        import base64
        import json
        bot_root = SCRIPT.parent.parent.parent / "vibe-bot"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            meta, result, evidence = root / "meta.json", root / "result.md", root / "evidence.json"
            meta.write_text(json.dumps({"nonce": "vb-1234abcd", "mode": "console", "target": "Console"}), encoding="utf-8")
            result.write_text("vb-1234abcd\n메뉴 경로: Settings > Status\n스크린샷: shot.png\n값: ready", encoding="utf-8")
            (root / "shot.png").write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
            evidence.write_text(json.dumps({"nonce": "vb-1234abcd", "target": "Console", "images": ["shot.png"]}), encoding="utf-8")
            self.assertEqual(self.m.verify_bot_result(bot_root, meta, result, "vb-1234abcd", evidence), [])
            evidence.write_text(json.dumps({"nonce": "vb-1234abcd", "target": "Console", "images": ["../outside.png"]}), encoding="utf-8")
            self.assertIn("BOT_SCREENSHOT_MISSING_OR_OUTSIDE_RUN",
                          self.m.verify_bot_result(bot_root, meta, result, "vb-1234abcd", evidence))

    def test_registered_transports_pass_planner_fixture_preflight(self):
        for surface in ("claude", "codex", "grok-bot"):
            with self.subTest(surface=surface):
                c = self.bot() if surface == "grok-bot" else candidate(surface=surface, transport="cli")
                s = self.gui() if surface == "grok-bot" else step(
                    surface=surface, skills=[], cli=cli_binding(surface))
                self.assertEqual(self.plan([s], [c])["status"], "ready")

    def test_direct_cli_preflight_rejects_nodes_its_adapter_cannot_execute(self):
        policy = {"mode": "balanced", "approved_usd": "0", "max_attempts": 2}
        for surface in ("claude", "codex"):
            with self.subTest(surface=surface):
                c = candidate(surface=surface, transport="cli")
                for change in ({"skills": ["explain"]}, {"software": ["rg"]},
                               {"writes": True}, {"verify_of": "producer"},
                               {"depends_on": ["producer"]}):
                    with self.subTest(change=change):
                        node = step(surface=surface, **dict({"skills": []}, **change))
                        errors, _, _ = self.m.assess_candidate(c, node, policy, NOW)
                        self.assertIn("CLI_NODE_UNSUPPORTED", errors)

    def test_direct_cli_preflight_requires_exact_binding_shape(self):
        for surface in ("claude", "codex"):
            with self.subTest(surface=surface):
                plan = self.plan([step(surface=surface, skills=[])], [candidate(surface=surface, transport="cli")])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn("CLI_BINDING_REQUIRED", str(plan))
                bad = dict(cli_binding(surface), account_ref="other-account")
                plan = self.plan([step(surface=surface, skills=[], cli=bad)],
                                 [candidate(surface=surface, transport="cli")])
                self.assertIn("CLI_BINDING_REQUIRED", str(plan))

    def test_direct_cli_preflight_allows_only_canonical_debate_edges(self):
        roles, _, _ = self.debate_fixture()
        policy = {"mode": "balanced", "approved_usd": "0", "max_attempts": 2}
        for surface, node_id in (("codex", "rebuttal-gpt"), ("claude", "rebuttal-claude")):
            with self.subTest(surface=surface):
                c = candidate(surface=surface, transport="cli")
                good = step(node_id, skills=[], cli=cli_binding(surface),
                            depends_on=[roles["proposer"], roles["challenger"]])
                errors, _, _ = self.m.assess_candidate(c, good, policy, NOW, debate=roles)
                self.assertNotIn("CLI_NODE_UNSUPPORTED", errors)
                extra = step(node_id, skills=[], cli=cli_binding(surface),
                             depends_on=[roles["proposer"], roles["challenger"], roles["judge"]])
                errors, _, _ = self.m.assess_candidate(c, extra, policy, NOW, debate=roles)
                self.assertIn("CLI_NODE_UNSUPPORTED", errors)

    def test_unimplemented_cli_and_orca_adapters_never_become_ready(self):
        for surface, transport in (("antigravity", "cli"), ("antigravity", "orca"),
                                   ("grok", "cli"), ("grok", "orca")):
            with self.subTest(surface=surface, transport=transport):
                c = candidate(surface=surface, transport=transport)
                c["quota"]["transport"] = transport
                plan = self.plan([step(surface=surface)], [c])
                self.assertEqual(plan["status"], "blocked")
                self.assertIn("EXECUTION_ADAPTER_UNAVAILABLE", str(plan))

    def test_grok_cli_remains_unavailable_even_with_full_subscription_evidence(self):
        good = candidate(surface="grok", transport="cli")
        p = self.plan([step(surface="grok")], [good])
        self.assertEqual(p["status"], "blocked")
        self.assertIn("EXECUTION_ADAPTER_UNAVAILABLE", str(p))

    def test_antigravity_host_requires_exact_quota_evidence_not_credit_proof(self):
        good = candidate(surface="antigravity", transport="host", effective_effort="low")
        good["quota"]["transport"] = "host"
        billing = dict(good["billing"])
        billing.pop("paid_credit_fallback_disabled")
        p = self.plan([step(surface="antigravity")], [dict(good, billing=billing)])
        self.assertNotIn("PAID_CREDIT", str(p))
        wrong_quota = dict(good["quota"], account_ref="other-account")
        p = self.plan([step(surface="antigravity")], [dict(good, quota=wrong_quota)])
        self.assertIn("QUOTA_BINDING_UNVERIFIED", str(p))

    def test_independent_review_succeeds_across_model_vendors(self):
        p = self.plan([step(writes=True), step("review", verify_of="read", depends_on=["read"])],
                      [candidate(), candidate("reviewer", surface="claude")])
        self.assertEqual(p["status"], "ready")
        self.assertNotEqual(p["steps"][0]["route"]["vendor"], p["steps"][1]["route"]["vendor"])

    def test_orca_unknown_model_never_passes_the_legacy_gate(self):
        p = self.plan([step(proc="research-deep", **{"class": "B"})], [candidate(transport="orca")])
        self.assertIn("ORCA_UNREGISTERED_PROCESS_OR_MODEL", p["errors"])

    def test_current_generation_models_stay_off_orca_until_lane_migration(self):
        # Lane migration is a separate decision; registering a model must not open an Orca lane.
        # D-67 added claude-opus-5-5 and gpt-6.1-sol; Simon's 2026-10-05 instruction added the class A
        # lanes claude-sonnet-5-5 and gpt-6-luna. These remain without a lane. D-125 (2026-11-16) gave grok-4.7
        # a lane; gpt-6.1-terra is registered without one. D-133 (2026-11-28) gave gemini-4-carbon an agy-only
        # ledger lane, which the Orca gate refuses like Neon's.
        for model in ("gpt-6-sol", "grok-4.5"):
            with self.subTest(model=model):
                node = {"id": "n", "proc": "research-deep", "class": "B",
                        "route": {"transport": "orca", "model": model, "requested_effort": "high"}}
                self.assertEqual(self.m._legacy_validation([node], {}),
                                 ["ORCA_UNREGISTERED_PROCESS_OR_MODEL"])
        for model in ("gemini-4-carbon", "gemini-4-neon"):
            with self.subTest(agy_only=model):
                node = {"id": "n", "proc": "research-deep", "class": "B",
                        "route": {"transport": "orca", "model": model, "requested_effort": "high"}}
                self.assertEqual(self.m._legacy_validation([node], {"quota_checked_vendors": ["gemini"]}),
                                 ["ORCA_DISPATCH_UNSUPPORTED"])

    def test_d125_lanes_pass_registration_and_stop_at_the_quota_gate(self):
        # D-125 (2026-11-16): the successor lanes are registered beside the legacy keys. Registration is not a
        # working route: with no quota evidence the next gate (G5) still fails closed.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}
        for model, effort in (("claude-fable-5-2", "high"), ("grok-4.7", "high")):
            with self.subTest(model=model, effort=effort):
                node = {"id": "n", "proc": "research-deep", "class": "B",
                        "route": {"transport": "orca", "model": model, "requested_effort": effort}}
                self.assertEqual(self.m._legacy_validation([node], {}), ["ORCA_G5"])
                self.assertEqual(self.m._legacy_validation([node], all_vendors), [])

    def test_d67_lanes_pass_registration_and_stop_at_the_quota_gate(self):
        # Registered is not runnable: with no quota evidence the next gate (G5) still fails closed.
        # D-101 (2026-10-12): gpt-6.1-sol, the other D-67 lane, was withdrawn by the owner. The Codex
        # lane of this check is now gpt-6-astra, which runs at xhigh only.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}
        for model, effort in (("claude-opus-5-5", "high"), ("claude-opus-5-5", "max"),
                              ("gpt-6.3-astra", "xhigh")):
            with self.subTest(model=model, effort=effort):
                node = {"id": "n", "proc": "research-deep", "class": "B",
                        "route": {"transport": "orca", "model": model, "requested_effort": effort}}
                self.assertEqual(self.m._legacy_validation([node], {}), ["ORCA_G5"])
                self.assertEqual(self.m._legacy_validation([node], all_vendors), [])
        # Orca caps the unknown Codex ids at xhigh (unknown-model fallback); ultracode is a prompt
        # keyword that a flag lane cannot carry. Neither opens with off_ladder either.
        for model, effort in (("gpt-6.1-sol", "max"), ("gpt-6.1-sol", "ultra"),
                              ("gpt-6.3-astra", "max"), ("gpt-6.3-astra", "ultra"),
                              ("claude-opus-5-5", "ultracode")):
            for off_ladder in (False, True):
                with self.subTest(model=model, effort=effort, off_ladder=off_ladder):
                    node = {"id": "n", "proc": "research-deep", "class": "B", "off_ladder": off_ladder,
                            "route": {"transport": "orca", "model": model, "requested_effort": effort}}
                    self.assertEqual(self.m._legacy_validation([node], all_vendors),
                                     ["ORCA_DISPATCH_UNSUPPORTED"])
        # D-130 (2026-11-16): the withdrawn D-67 lane stands again in the research and agentic
        # processes only, pinned to xhigh. Anywhere else it is still withdrawn.
        for proc, effort, want in (("research-deep", "xhigh", ["ORCA_LANE_WITHDRAWN"]), ("terminal-ci-git", "xhigh", ["ORCA_LANE_WITHDRAWN"]),
                                   ("research-deep", "high", ["ORCA_DISPATCH_UNSUPPORTED"]),
                                   ("claim-verify", "xhigh", ["ORCA_LANE_WITHDRAWN"])):
            with self.subTest(scoped="gpt-6.1-sol", proc=proc, effort=effort):
                node = {"id": "n", "proc": proc, "class": self.m._routing().PROC_BY_ID[proc][1],
                        "route": {"transport": "orca", "model": "gpt-6.1-sol", "requested_effort": effort}}
                self.assertEqual(self.m._legacy_validation([node], all_vendors), want)

    def test_d67_lanes_keep_every_zero_spend_gate_of_the_existing_flag_lanes(self):
        # D-67 minority guard: the new lanes must fail closed exactly like the existing flag lanes.
        # D-101 (2026-10-12) withdrew both Codex lanes of the old second pair (gpt-5.6-sol and
        # gpt-6.1-sol). gpt-6-astra @ xhigh, the only Codex lane left, is compared with the same
        # existing Claude flag lane instead.
        pairs = ((("claude", "claude-fable-5-1", "high"), ("claude", "claude-opus-5-5", "high")),
                 (("claude", "claude-fable-5-1", "high"), ("codex", "gpt-6.3-astra", "xhigh")))
        all_vendors = ["claude", "codex", "gemini", "grok"]

        def orca_plan(surface, model, effort, billing_changes=None, drop=(), **runtime):
            c = candidate(model=model, surface=surface, transport="orca",
                          effort_by_demand={"reasoning": effort})
            c["billing"].update(billing_changes or {})
            for key in drop:
                c["billing"].pop(key)
            return self.plan([step(proc="research-deep", demand="reasoning", **{"class": "B"})], [c], **runtime)

        def reasons(plan):
            self.assertEqual(plan["status"], "blocked")
            return sorted({r for c in plan["steps"][0]["rejected_candidates"] for r in c["reasons"]})

        for legacy, new in pairs:
            with self.subTest(legacy=legacy[1], new=new[1]):
                # No model-inclusion evidence: rejected before any route exists. An unknown
                # overage setting is information only (D-74) and adds no reason.
                drop = ("model_included", "included_model", "extra_usage_enabled")
                got = reasons(orca_plan(*new, drop=drop, quota_checked_vendors=all_vendors))
                self.assertIn("MODEL_INCLUSION_UNVERIFIED", got)
                self.assertNotIn("OVERAGE_UNVERIFIED", got)
                self.assertEqual(got, reasons(orca_plan(*legacy, drop=drop, quota_checked_vendors=all_vendors)))
                # Inclusion recorded for a different model (e.g. the predecessor) does not carry over.
                other = {"included_model": legacy[1]}
                self.assertIn("MODEL_INCLUSION_UNVERIFIED",
                              reasons(orca_plan(*new, other, quota_checked_vendors=all_vendors)))
                for changes in ({"api_fallback_disabled": None}, {"spend_control_reached": True}):
                    self.assertEqual(reasons(orca_plan(*new, changes, quota_checked_vendors=all_vendors)),
                                     reasons(orca_plan(*legacy, changes, quota_checked_vendors=all_vendors)))
                # Complete fixture billing but no quota evidence: still blocked by the Orca G5 gate.
                for surface, model, effort in (legacy, new):
                    p = orca_plan(surface, model, effort)
                    self.assertEqual(p["status"], "blocked")
                    self.assertEqual(p["errors"], ["ORCA_G5"])
                # Planner parity only; dispatch still needs the Orca launch certificate
                # (test_execute_orca covers its absence for these lanes).
                for surface, model, effort in (legacy, new):
                    p = orca_plan(surface, model, effort, quota_checked_vendors=all_vendors)
                    self.assertEqual(p["status"], "ready", p["errors"])
                    self.assertEqual(p["steps"][0]["route"]["model"], model)
                    self.assertEqual(p["steps"][0]["route"]["requested_effort"], effort)
                    self.assertEqual(p["steps"][0]["route"]["reserved_upper_usd"], 0.0)
        # D-101: with complete billing and quota evidence, the withdrawn Codex lanes still do not plan.
        p = orca_plan("codex", "gpt-5.6-sol", "high", quota_checked_vendors=all_vendors)
        self.assertEqual((p["status"], p["errors"]), ("blocked", ["ORCA_LANE_WITHDRAWN"]))
        # D-130: gpt-6.1-sol plans only for a RESEARCH or AGENTIC step. Its Orca process
        # (research-deep) also holds planning steps, so the planner scopes by task type.
        p = orca_plan("codex", "gpt-6.1-sol", "xhigh", quota_checked_vendors=all_vendors)
        self.assertEqual((p["status"], reasons(p)), ("blocked", ["MODEL_WITHDRAWN_BY_OWNER"]))
        for task_type in ("RESEARCH", "AGENTIC"):
            with self.subTest(scoped=task_type):
                c = candidate(model="gpt-6.2-sol", transport="orca", effort_by_demand={"reasoning": "xhigh"},
                              capabilities=["research", "reasoning"])
                p = self.plan([self.typed(task_type)], [c], quota_checked_vendors=all_vendors)
                self.assertEqual(p["status"], "ready", p["errors"])
                self.assertEqual(p["steps"][0]["route"]["model"], "gpt-6.2-sol")
        # gpt-6-astra below xhigh is not a lane effort any more, even though Orca would accept it.
        p = orca_plan("codex", "gpt-6.3-astra", "high", quota_checked_vendors=all_vendors)
        self.assertEqual((p["status"], p["errors"]), ("blocked", ["ORCA_DISPATCH_UNSUPPORTED"]))

    def test_current_class_a_lanes_pass_registration_and_stop_at_the_quota_gate(self):
        # Simon 2026-10-05 ("5.5로 전환해"): class A moved to gpt-6-luna and claude-sonnet-5-5.
        # D-101 (2026-10-12): the owner withdrew gpt-6-luna (no defect; its D-91 canary passed), so
        # only claude-sonnet-5-5 remains from that change.
        # Registered is not runnable: with no quota evidence the next gate (G5) still fails closed.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}

        def node(model, effort, **extra):
            return {"id": "n", "proc": "bulk-transform", "class": "A", **extra,
                    "route": {"transport": "orca", "model": model, "requested_effort": effort}}

        for model, effort in (("claude-sonnet-5-5", "medium"), ("claude-sonnet-5-5", "high")):
            with self.subTest(model=model, effort=effort):
                self.assertEqual(self.m._legacy_validation([node(model, effort)], {}), ["ORCA_G5"])
                self.assertEqual(self.m._legacy_validation([node(model, effort)], all_vendors), [])
        for model, effort in (("gpt-6-luna", "low"), ("gpt-6-luna", "medium"), ("gpt-5.6-luna", "low")):
            with self.subTest(withdrawn=model, effort=effort):
                self.assertEqual(self.m._legacy_validation([node(model, effort)], {}),
                                 ["ORCA_G5", "ORCA_LANE_WITHDRAWN"])
                self.assertEqual(self.m._legacy_validation([node(model, effort)], all_vendors),
                                 ["ORCA_LANE_WITHDRAWN"])
        # Sonnet 5.5 xhigh/max are off the policy ladder (token blow-up). Orca accepts them for an
        # unknown claude id, so only an explicit off_ladder opens them.
        for effort in ("xhigh", "max"):
            with self.subTest(model="claude-sonnet-5-5", effort=effort):
                self.assertEqual(self.m._legacy_validation([node("claude-sonnet-5-5", effort)], all_vendors),
                                 ["ORCA_DISPATCH_UNSUPPORTED"])
                self.assertEqual(self.m._legacy_validation(
                    [node("claude-sonnet-5-5", effort, off_ladder=True)], all_vendors), [])
        # Orca caps the unknown codex model gpt-6-luna at xhigh; ultra/ultracode never reach a flag lane.
        for model, effort in (("gpt-6-luna", "max"), ("gpt-6-luna", "ultra"),
                              ("claude-sonnet-5-5", "ultra"), ("claude-sonnet-5-5", "ultracode")):
            for off_ladder in (False, True):
                with self.subTest(model=model, effort=effort, off_ladder=off_ladder):
                    self.assertEqual(self.m._legacy_validation(
                        [node(model, effort, off_ladder=off_ladder)], all_vendors), ["ORCA_DISPATCH_UNSUPPORTED"])

    def test_current_class_a_lanes_keep_every_zero_spend_gate_of_their_legacy_lanes(self):
        # Same minority guard as D-67: each new class A lane fails closed exactly like its predecessor
        # on the same class A step and effort. D-99 (2026-10-12): claude-haiku-5-5 has no predecessor
        # lane, so it is compared with the existing class A Claude lane at their shared effort.
        # D-101 (2026-10-12): the Luna pair (gpt-5.6-luna, gpt-6-luna) is gone. Both lanes were
        # withdrawn by the owner and now stop at ORCA_LANE_WITHDRAWN (checked at the end).
        pairs = ((("claude", "claude-sonnet-5"), ("claude", "claude-sonnet-5-5"), "medium"),
                 (("claude", "claude-sonnet-5-5"), ("claude", "claude-haiku-5-5"), "medium"))
        all_vendors = ["claude", "codex", "gemini", "grok"]

        def orca_plan(surface, model, effort, billing_changes=None, drop=(), **runtime):
            c = candidate(model=model, surface=surface, transport="orca",
                          provider_efforts=["low", "medium", "high"], transport_efforts=["low", "medium", "high"],
                          effort_by_demand={"routine": effort})
            c["billing"].update(billing_changes or {})
            for key in drop:
                c["billing"].pop(key)
            return self.plan([step(proc="bulk-transform", **{"class": "A"})], [c], **runtime)

        def reasons(plan):
            self.assertEqual(plan["status"], "blocked")
            return sorted({r for c in plan["steps"][0]["rejected_candidates"] for r in c["reasons"]})

        for legacy, new, effort in pairs:
            with self.subTest(legacy=legacy[1], new=new[1]):
                drop = ("model_included", "included_model", "extra_usage_enabled")
                got = reasons(orca_plan(*new, effort, drop=drop, quota_checked_vendors=all_vendors))
                self.assertIn("MODEL_INCLUSION_UNVERIFIED", got)
                self.assertNotIn("OVERAGE_UNVERIFIED", got)
                self.assertEqual(got, reasons(orca_plan(*legacy, effort, drop=drop,
                                                        quota_checked_vendors=all_vendors)))
                # Inclusion recorded for the predecessor does not carry over to the successor.
                self.assertIn("MODEL_INCLUSION_UNVERIFIED",
                              reasons(orca_plan(*new, effort, {"included_model": legacy[1]},
                                                quota_checked_vendors=all_vendors)))
                for changes in ({"api_fallback_disabled": None}, {"spend_control_reached": True}):
                    self.assertEqual(reasons(orca_plan(*new, effort, changes, quota_checked_vendors=all_vendors)),
                                     reasons(orca_plan(*legacy, effort, changes, quota_checked_vendors=all_vendors)))
                for surface, model in (legacy, new):
                    p = orca_plan(surface, model, effort)
                    self.assertEqual(p["status"], "blocked")
                    self.assertEqual(p["errors"], ["ORCA_G5"])
                # Planner parity only; dispatch still needs the Orca launch certificate
                # (test_execute_orca covers its absence for these lanes).
                for surface, model in (legacy, new):
                    p = orca_plan(surface, model, effort, quota_checked_vendors=all_vendors)
                    self.assertEqual(p["status"], "ready", p["errors"])
                    self.assertEqual(p["steps"][0]["route"]["model"], model)
                    self.assertEqual(p["steps"][0]["route"]["requested_effort"], effort)
                    self.assertEqual(p["steps"][0]["route"]["reserved_upper_usd"], 0.0)
        for model in ("gpt-5.6-luna", "gpt-6-luna"):
            with self.subTest(withdrawn=model):
                p = orca_plan("codex", model, "low", quota_checked_vendors=all_vendors)
                self.assertEqual((p["status"], p["errors"]), ("blocked", ["ORCA_LANE_WITHDRAWN"]))

    def test_d99_haiku_lane_passes_registration_and_stops_at_the_quota_gate(self):
        # D-99 (2026-10-12): claude-haiku-5-5 entered class A as the Claude-side first fallback.
        # D-101 (same day): it is the first class A lane. The lane guards are the same either way.
        # Registered is not runnable: with no quota evidence the next gate (G5) still fails closed.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}

        def node(effort, **extra):
            return {"id": "n", "proc": "bulk-transform", "class": "A", **extra,
                    "route": {"transport": "orca", "model": "claude-haiku-5-5", "requested_effort": effort}}

        for effort in ("low", "medium"):
            with self.subTest(effort=effort):
                self.assertEqual(self.m._legacy_validation([node(effort)], {}), ["ORCA_G5"])
                self.assertEqual(self.m._legacy_validation([node(effort)], all_vendors), [])
        # high/xhigh/max are off the policy ladder. Orca accepts them for an unknown claude id, so
        # only an explicit off_ladder opens them.
        for effort in ("high", "xhigh", "max"):
            with self.subTest(effort=effort):
                self.assertEqual(self.m._legacy_validation([node(effort)], all_vendors),
                                 ["ORCA_DISPATCH_UNSUPPORTED"])
                self.assertEqual(self.m._legacy_validation([node(effort, off_ladder=True)], all_vendors), [])
        for effort in ("minimal", "ultra", "ultracode"):
            for off_ladder in (False, True):
                with self.subTest(effort=effort, off_ladder=off_ladder):
                    self.assertEqual(self.m._legacy_validation([node(effort, off_ladder=off_ladder)], all_vendors),
                                     ["ORCA_DISPATCH_UNSUPPORTED"])
        # The lane is for class A work only: it is not a coding lane.
        gates = [{"id": proc, "proc": proc, "class": "B",
                  "route": {"transport": "orca", "model": model, "requested_effort": "xhigh"}}
                 for proc, model in (("security-artifact-gate", "gpt-daybreak-blue-latest"),
                                     ("security-bizlogic-2nd", "gpt-6.3-astra"))]
        coding = {"id": "c", "proc": "coding", "class": "B",
                  "route": {"transport": "orca", "model": "claude-haiku-5-5", "requested_effort": "medium"}}
        self.assertEqual(self.m._legacy_validation([coding, *gates], all_vendors),
                         ["ORCA_CODING_LANE_NOT_ALLOWED"])

    def test_d101_gate_is_daybreak_at_one_pinned_position_and_g1_is_unchanged(self):
        # D-101 (2026-10-12, Simon's directive): the artifact gate is the deprecated Daybreak alias
        # again. LANE_DEPRECATED opens for exactly one position (the fixed security-artifact-gate at
        # its pinned effort). G1, G1_SEC_SAME_MODEL and the fixed-lane guard are unchanged, and the
        # five withdrawn GPT lanes get no new work.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}
        daybreak = "gpt-daybreak-blue-latest"

        def node(proc, model, effort, **extra):
            return {"id": proc, "proc": proc, "class": "B", **extra,
                    "route": {"transport": "orca", "model": model, "requested_effort": effort}}

        def errors(*nodes):
            return self.m._legacy_validation(list(nodes), all_vendors)

        gate = node("security-artifact-gate", daybreak, "xhigh")
        authz = node("security-bizlogic-2nd", "gpt-6.3-astra", "xhigh")
        coding = node("coding", "claude-opus-5-5", "high")
        self.assertEqual(errors(coding, gate, authz), [])
        self.assertEqual(self.m._legacy_validation([coding, gate, authz], {}), ["ORCA_G5"])
        self.assertEqual(errors(coding), ["ORCA_MISSING_SECURITY_GATE"])
        self.assertEqual(errors(gate), [])  # the pin itself is the one valid position.
        # G1: coding (or any writing step) on a Codex lane while the gate is the Codex Daybreak alias.
        got = errors(node("coding", "gpt-6.3-astra", "xhigh"), gate, authz)
        self.assertEqual(got, ["ORCA_CODING_LANE_NOT_ALLOWED", "ORCA_G1"])
        for model, effort in (("gpt-6.1-sol", "xhigh"), ("gpt-6-luna", "low"), ("gpt-5.6-sol", "high")):
            with self.subTest(coding=model):
                self.assertEqual(errors(node("coding", model, effort), gate, authz),
                                 ["ORCA_CODING_LANE_NOT_ALLOWED", "ORCA_G1", "ORCA_LANE_WITHDRAWN"])
        self.assertIn("ORCA_G1", errors(node("terminal-ci-git", "gpt-6.3-astra", "xhigh", writes=True), gate, authz))
        # G1 the other way: a Claude gate would grade Claude's own code. This is why Simon's Opus
        # fallback was not built; D-102 chose gpt-6-astra instead, and nothing relaxes G1.
        for claude_gate in ("claude-fable-5-1", "claude-opus-5-5"):
            with self.subTest(claude_gate=claude_gate):
                self.assertEqual(errors(coding, node("security-artifact-gate", claude_gate, "high"), authz),
                                 ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1"])
        # G1_SEC_SAME_MODEL: the artifact gate and the authorization gate must be different models.
        # gpt-6-astra on both gates is a route only as the D-102 fallback, with the planner's record
        # (see the D-102 tests). Without that record it is still rejected.
        self.assertEqual(errors(coding, node("security-artifact-gate", "gpt-6.3-astra", "xhigh"), authz),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL"])
        self.assertEqual(errors(coding, gate, node("security-bizlogic-2nd", daybreak, "xhigh")),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL", "ORCA_LANE_DEPRECATED"])
        # Outside the pin the deprecated alias is still rejected: every class, coding and a writing step.
        for proc, cls in (("research-deep", "B"), ("terminal-ci-git", "B"), ("bulk-transform", "A"),
                          ("claim-verify", "A-verify"), ("research-collect", "C-realtime"),
                          ("google-platform", "C-platform")):
            with self.subTest(outside=proc):
                self.assertEqual(errors(dict(node(proc, daybreak, "xhigh"), **{"class": cls})),
                                 ["ORCA_LANE_DEPRECATED"])
        self.assertEqual(errors(dict(node("synthesis", daybreak, "xhigh"), **{"class": "D"})),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_LANE_DEPRECATED"])
        self.assertEqual(errors(node("coding", daybreak, "xhigh"), gate, authz),
                         ["ORCA_CODING_LANE_NOT_ALLOWED", "ORCA_G1", "ORCA_LANE_DEPRECATED"])
        self.assertEqual(errors(node("terminal-ci-git", daybreak, "xhigh", writes=True), gate, authz),
                         ["ORCA_CODING_LANE_NOT_ALLOWED", "ORCA_G1", "ORCA_LANE_DEPRECATED"])
        # The pin is one effort. Another ladder effort, or an off-ladder one, is rejected at the gate
        # too, and Orca caps the alias at xhigh.
        self.assertEqual(errors(coding, node("security-artifact-gate", daybreak, "high"), authz),
                         ["ORCA_LANE_DEPRECATED"])
        self.assertEqual(errors(coding, node("security-artifact-gate", daybreak, "medium", off_ladder=True), authz),
                         ["ORCA_LANE_DEPRECATED"])
        for effort in ("max", "ultra"):
            with self.subTest(effort=effort):
                self.assertEqual(errors(coding, node("security-artifact-gate", daybreak, effort), authz),
                                 ["ORCA_DISPATCH_UNSUPPORTED"])
        # The withdrawn D-98 gate lane cannot take the gate back.
        self.assertEqual(errors(coding, node("security-artifact-gate", "gpt-6.1-sol", "xhigh"), authz),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_LANE_WITHDRAWN"])

    def test_d101_withdrawn_gpt_lanes_get_no_new_work_and_astra_runs_at_xhigh_only(self):
        # D-101 (Simon: "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh."): wiring check on
        # the Orca guard. Every withdrawn key is rejected in every class at an effort it used to accept,
        # and gpt-6-astra opens at xhigh only, with or without off_ladder.
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}

        def node(proc, cls, model, effort, **extra):
            return {"id": "n", "proc": proc, "class": cls, **extra,
                    "route": {"transport": "orca", "model": model, "requested_effort": effort}}

        import routing
        # D-130: gpt-6.1-sol (pinned to xhigh) stands again in its scoped processes only.
        # D-142 (2026-12-13): gpt-6.2-astra joins them; GPT-6.3 Astra took its seats.
        withdrawn = (("gpt-6.2-astra", "xhigh"), ("gpt-6-astra", "xhigh"), ("gpt-6.1-sol", "xhigh"), ("gpt-6-luna", "low"),
                     ("gpt-5.6-sol", "high"), ("gpt-5.6-terra", "medium"), ("gpt-5.6-luna", "low"))
        for model, effort in withdrawn:
            for proc, cls in (("bulk-transform", "A"), ("claim-verify", "A-verify"), ("research-deep", "B"),
                              ("research-collect", "C-realtime"), ("google-platform", "C-platform")):
                want = [] if proc in routing.WITHDRAWN_LANE_SCOPES.get(model, ()) else ["ORCA_LANE_WITHDRAWN"]
                with self.subTest(model=model, proc=proc):
                    self.assertEqual(self.m._legacy_validation([node(proc, cls, model, effort)], all_vendors), want)
                    self.assertEqual(self.m._legacy_validation(
                        [node(proc, cls, model, effort, off_ladder=True)], all_vendors), want)
        self.assertEqual(routing.WITHDRAWN_LANE_SCOPES, {})
        self.assertEqual({model for model, _effort in withdrawn} | {"gpt-6.1-terra"}, routing.WITHDRAWN_LANES)
        self.assertEqual(routing.active_codex_lanes(), ["gpt-6.3-astra", "gpt-6.2-sol"])
        for proc, cls in (("claim-verify", "A-verify"), ("research-deep", "B"), ("research-collect", "C-realtime")):
            with self.subTest(astra=proc):
                self.assertEqual(self.m._legacy_validation([node(proc, cls, "gpt-6.3-astra", "xhigh")], all_vendors), [])
                for effort in ("minimal", "low", "medium", "high", "max", "ultra"):
                    for off_ladder in (False, True):
                        self.assertEqual(self.m._legacy_validation(
                            [node(proc, cls, "gpt-6.3-astra", effort, off_ladder=off_ladder)], all_vendors),
                            ["ORCA_DISPATCH_UNSUPPORTED"], (effort, off_ladder))
        # A retry that moves a step onto a withdrawn or deprecated key is rejected by the re-validation.
        base = [{"proc": "research-deep", "lane": "gpt-6.3-astra", "class": "B"}]
        verify = [{"proc": "claim-verify", "lane": "gpt-6.3-astra", "class": "A-verify"}]
        for plan, proc, lane, code in ((verify, "claim-verify", "gpt-6.1-sol", "LANE_WITHDRAWN"),
                                       (base, "research-deep", "gpt-6-luna", "LANE_WITHDRAWN"),
                                       (base, "research-deep", "gpt-daybreak-blue-latest", "LANE_DEPRECATED")):
            with self.subTest(retry=lane):
                ok, violations, _notes, _new = routing.revalidate_for_retry(
                    plan, proc, lane, quota_checked_vendors=routing.VENDORS)
                self.assertFalse(ok)
                self.assertEqual(violations, [code])
        ok, violations, _notes, _new = routing.revalidate_for_retry(
            base, "research-deep", "gpt-6.2-sol", quota_checked_vendors=routing.VENDORS)
        self.assertTrue(ok, violations)
        ok, violations, _notes, _new = routing.revalidate_for_retry(
            base, "research-deep", "claude-fable-5-1", quota_checked_vendors=routing.VENDORS)
        self.assertTrue(ok, violations)
        # Derived tables: the per-process lane lists (class order, R1 promotion, writes -> coding),
        # exploration seconds and effort defaults never produce another GPT lane or a lower astra effort.
        retired = routing.WITHDRAWN_LANES | routing.DEPRECATED_LANES
        for proc, cls, _label, fixed in routing.PROCESSES:
            for falsifiable in (False, True):
                for writes in (False, True):
                    lanes = routing.lanes_for_proc(proc, cls, falsifiable, writes)
                    with self.subTest(proc=proc, falsifiable=falsifiable, writes=writes):
                        self.assertFalse(set(lanes) & retired)
                        self.assertLessEqual({l for l in lanes if routing.LANES[l]["vendor"] == "codex"},
                                             {"gpt-6.3-astra"})
        for proc in routing.explore_candidates():
            second = routing.lanes_for_proc(proc)[1]
            self.assertNotIn(second, retired)
            self.assertNotEqual(routing.LANES[second]["vendor"], "codex")
        for falsifiable in (False, True):
            self.assertEqual(routing.effort_for("gpt-6.3-astra", falsifiable), "xhigh")
        self.assertEqual(routing.ladder_for("gpt-6.3-astra"), ("xhigh", "xhigh"))
        # The only fixed process on a deprecated lane is the artifact gate, at its pinned effort.
        self.assertEqual([(p[0], p[3]) for p in routing.PROCESSES if p[3] and p[3][0] in retired],
                         [("security-artifact-gate", ("gpt-daybreak-blue-latest", "xhigh"))])

    def test_d101_planner_routes_the_gate_to_daybreak_and_the_packaged_registry_still_blocks_it(self):
        # Wiring check on the real plan path. With a registry that lists the alias as active, the
        # planner makes the pinned gate ready. With the packaged registry (lifecycle: deprecated) the
        # same candidate is still rejected with MODEL_NOT_ACTIVE: D-101 did not touch that guard.
        all_vendors = ["claude", "codex", "gemini", "grok"]
        daybreak = "gpt-daybreak-blue-latest"

        def gate_plan(model, demand="critical", proc="security-artifact-gate"):
            c = candidate(model=model, transport="orca", quality_tier=3)  # a critical step needs tier 3.
            return self.plan([step(proc=proc, demand=demand, **{"class": "B"})], [c],
                             quota_checked_vendors=all_vendors)

        ready = gate_plan(daybreak)
        self.assertEqual(ready["status"], "ready", ready["errors"])
        self.assertEqual((ready["steps"][0]["route"]["model"], ready["steps"][0]["route"]["requested_effort"]),
                         (daybreak, "xhigh"))
        self.assertEqual(ready["steps"][0]["route"]["reserved_upper_usd"], 0.0)
        # Not at another effort (reasoning demand maps to high in the fixture), not in another step.
        lower = gate_plan(daybreak, demand="reasoning")
        self.assertEqual((lower["status"], lower["errors"]), ("blocked", ["ORCA_LANE_DEPRECATED"]))
        other = gate_plan(daybreak, proc="research-deep")
        self.assertEqual((other["status"], other["errors"]), ("blocked", ["ORCA_LANE_DEPRECATED"]))
        # The withdrawn D-98 lane and Opus are not gate routes. D-130 reopened the D-98 lane for
        # research and agentic steps only, so the planner already rejects it for the gate.
        old = gate_plan("gpt-6.1-sol")
        self.assertEqual(old["status"], "blocked")
        self.assertEqual({r for c in old["steps"][0]["rejected_candidates"] for r in c["reasons"]},
                         {"MODEL_WITHDRAWN_BY_OWNER"})
        opus = self.plan([step(proc="security-artifact-gate", demand="reasoning", **{"class": "B"})],
                         [candidate(model="claude-opus-5-5", surface="claude", transport="orca", quality_tier=3)],
                         quota_checked_vendors=all_vendors)
        self.assertEqual((opus["status"], opus["errors"]), ("blocked", ["ORCA_FIXED_LANE_OVERRIDDEN"]))

        # Packaged registry: MODEL_NOT_ACTIVE keeps the gate candidate out, so the gate is not ready.
        now = production_registry_now()
        c = candidate(model=daybreak, transport="orca", quality_tier=3, observed_at=now)
        c["quota"]["observed_at"] = now
        packaged = self.m.make_plan(
            {"run_id": "d101-packaged", "steps": [step(proc="security-artifact-gate", demand="critical",
                                                       **{"class": "B"})]},
            self.catalog, {"candidates": [c], "tools": [], "observed_at": now,
                           "quota_checked_vendors": all_vendors}, now)
        self.assertEqual(packaged["status"], "blocked")
        reasons = {r for item in packaged["steps"][0]["rejected_candidates"] for r in item["reasons"]}
        self.assertIn("MODEL_NOT_ACTIVE", reasons)
        self.assertIsNone(packaged["steps"][0].get("route"))

    def test_d102_gate_fallback_is_astra_only_when_the_pinned_lane_cannot_stand(self):
        # D-102 (2026-10-12, Simon's ruling): when Daybreak cannot stand, gpt-6-astra @ xhigh takes the
        # artifact gate. The lane table opens that one fallback only with stated reasons, and waives
        # G1_SEC_SAME_MODEL only in that state. G1 and every other guard are unchanged.
        import routing
        all_vendors = {"quota_checked_vendors": ["claude", "codex", "gemini", "grok"]}
        daybreak, astra, gate_proc = "gpt-daybreak-blue-latest", "gpt-6.3-astra", "security-artifact-gate"
        self.assertEqual(routing.FIXED_FALLBACKS, {gate_proc: (astra, "xhigh")})
        self.assertEqual(routing.fixed_for(gate_proc), (daybreak, "xhigh"))  # the pin itself did not move.
        self.assertEqual(routing.fixed_fallback_for("security-bizlogic-2nd"), None)

        def node(proc, model, effort, **extra):
            return {"id": proc, "proc": proc, "class": "B", **extra,
                    "route": {"transport": "orca", "model": model, "requested_effort": effort}}

        def record(**changes):
            item = {"decision": "D-102", "fixed_lane": daybreak, "fallback_lane": astra,
                    "fallback_effort": "xhigh", "reasons": ["MODEL_NOT_ACTIVE"]}
            item.update(changes)
            return item

        def fallback_gate(model=astra, effort="xhigh", rejected=("MODEL_NOT_ACTIVE", "MODEL_UNAVAILABLE"), **changes):
            return node(gate_proc, model, effort, gate_fallback=record(**changes),
                        rejected_candidates=[{"candidate_id": "daybreak", "reasons": list(rejected)}])

        def errors(*nodes):
            return self.m._legacy_validation(list(nodes), all_vendors)

        authz = node("security-bizlogic-2nd", astra, "xhigh")
        coding = node("coding", "claude-opus-5-5", "high")
        self.assertEqual(errors(coding, fallback_gate(), authz), [])
        self.assertEqual(errors(fallback_gate(), authz), [])
        self.assertEqual(self.m._legacy_validation([coding, fallback_gate(), authz], {}), ["ORCA_G5"])
        # Without the planner's record the same placement is still rejected.
        self.assertEqual(errors(coding, node(gate_proc, astra, "xhigh"), authz),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL"])
        # A record must name this pin and this fallback, give reasons that mean "cannot stand",
        # and those reasons must be in the step's own rejection list.
        for label, bad in (
                ("empty reasons", fallback_gate(reasons=[])),
                ("reasons missing", fallback_gate(reasons=None)),
                ("not an availability reason", fallback_gate(reasons=["QUOTA_EXHAUSTED"],
                                                             rejected=("QUOTA_EXHAUSTED",))),
                ("a gate verdict is not a reason", fallback_gate(reasons=["GATE_BLOCK"], rejected=("GATE_BLOCK",))),
                ("reason not in the rejection list", fallback_gate(rejected=("QUOTA_EXHAUSTED",))),
                ("no rejection list", dict(fallback_gate(), rejected_candidates=None)),
                ("wrong pinned lane", fallback_gate(fixed_lane="gpt-6.1-sol")),
                ("wrong fallback lane", fallback_gate(fallback_lane="claude-opus-5-5")),
                ("record is not an object", dict(fallback_gate(), gate_fallback=["MODEL_NOT_ACTIVE"])),
                ("route is the pin itself", fallback_gate(model=daybreak)),
                ("Opus is not the fallback", fallback_gate(model="claude-opus-5-5", effort="high")),
                ("withdrawn lane is not the fallback", fallback_gate(model="gpt-6.1-sol"))):
            with self.subTest(record=label):
                self.assertEqual(errors(coding, bad, authz), ["ORCA_GATE_FALLBACK_INVALID"])
        # A record on a process without a declared fallback is rejected too.
        other = dict(node("security-bizlogic-2nd", astra, "xhigh"), gate_fallback=record(),
                     rejected_candidates=[{"candidate_id": "x", "reasons": ["MODEL_NOT_ACTIVE"]}])
        self.assertEqual(errors(coding, node(gate_proc, daybreak, "xhigh"), other), ["ORCA_GATE_FALLBACK_INVALID"])
        # The fallback runs at its pinned effort only.
        for effort in ("low", "high", "max"):
            with self.subTest(effort=effort):
                self.assertEqual(errors(coding, fallback_gate(effort=effort), authz), ["ORCA_DISPATCH_UNSUPPORTED"])
        # G1 is not waived: a Codex coding lane cannot be reviewed by the Codex fallback gate.
        self.assertEqual(errors(node("coding", astra, "xhigh"), fallback_gate(), authz),
                         ["ORCA_CODING_LANE_NOT_ALLOWED", "ORCA_G1"])
        self.assertIn("ORCA_G1", errors(node("terminal-ci-git", astra, "xhigh", writes=True), fallback_gate(), authz))
        # The waiver covers one state: the authorization gate on its own pinned lane.
        self.assertEqual(errors(coding, fallback_gate(), node("security-bizlogic-2nd", "claude-fable-5-1", "high")),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1"])
        self.assertEqual(errors(coding, fallback_gate(), node("security-bizlogic-2nd", daybreak, "xhigh")),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_LANE_DEPRECATED"])
        self.assertEqual(errors(coding, fallback_gate()), ["ORCA_MISSING_SECURITY_GATE"])

        # The lane-table API itself: reasons open the fallback, their absence or a wrong shape does not.
        plan = [{"proc": "coding", "lane": "claude-opus-5-5", "class": "B"},
                {"proc": gate_proc, "lane": astra, "class": "B"},
                {"proc": "security-bizlogic-2nd", "lane": astra, "class": "B"}]
        why = {gate_proc: ["MODEL_NOT_ACTIVE"]}
        ok, violations, notes = routing.validate_plan(plan, quota_checked_vendors=routing.VENDORS,
                                                      fixed_unavailable=why)
        self.assertTrue(ok, violations)
        self.assertTrue(any("D-102" in note and "G1_SEC_SAME_MODEL" in note for note in notes), notes)
        for closed in (None, {}, {gate_proc: []}, {gate_proc: [""]}, {gate_proc: "MODEL_NOT_ACTIVE"},
                       {"security-bizlogic-2nd": ["MODEL_NOT_ACTIVE"]}):
            with self.subTest(fixed_unavailable=closed):
                ok, violations, _notes = routing.validate_plan(plan, quota_checked_vendors=routing.VENDORS,
                                                               fixed_unavailable=closed)
                self.assertFalse(ok)
                self.assertLessEqual({"FIXED_LANE_OVERRIDDEN", "G1_SEC_SAME_MODEL"}, set(violations))
        with self.assertRaises(TypeError):
            routing.validate_plan(plan, quota_checked_vendors=routing.VENDORS, fixed_unavailable=[gate_proc])
        # Saying the pin cannot stand and then assigning it is a contradiction: nothing is dispatched.
        pinned = [plan[0], dict(plan[1], lane=daybreak), plan[2]]
        ok, violations, _notes = routing.validate_plan(pinned, quota_checked_vendors=routing.VENDORS,
                                                       fixed_unavailable=why)
        self.assertEqual((ok, violations), (False, ["FIXED_LANE_UNAVAILABLE"]))
        # A retry may move the gate onto the fallback only with the same reasons.
        base = [plan[0], dict(plan[1], lane=daybreak), plan[2]]
        ok, violations, _notes, _new = routing.revalidate_for_retry(
            base, gate_proc, astra, quota_checked_vendors=routing.VENDORS, fixed_unavailable=why)
        self.assertTrue(ok, violations)
        ok, violations, _notes, _new = routing.revalidate_for_retry(
            base, gate_proc, astra, quota_checked_vendors=routing.VENDORS)
        self.assertEqual((ok, violations), (False, ["FIXED_LANE_OVERRIDDEN", "G1_SEC_SAME_MODEL"]))

    def test_d102_planner_opens_the_fallback_from_its_own_rejections(self):
        # Wiring check on the real plan path. The planner records the fallback only when every
        # Daybreak Orca candidate offered for the gate step was rejected because the model cannot
        # stand. A host cannot ask for the fallback, and leaving Daybreak out does not open it.
        all_vendors = ["claude", "codex", "gemini", "grok"]
        daybreak, astra = "gpt-daybreak-blue-latest", "gpt-6.3-astra"

        def steps(**gate_changes):
            return [step("gate", proc="security-artifact-gate", demand="critical", surface="codex",
                         **{"class": "B"}, **gate_changes),
                    step("authz", proc="security-bizlogic-2nd", demand="critical", surface="codex",
                         **{"class": "B"})]

        def orca(name, model, **changes):
            return candidate(name, model=model, transport="orca", quality_tier=3, **changes)

        def gate_of(plan):
            return next(s for s in plan["steps"] if s["id"] == "gate")

        # Fixture registry (every model active). Daybreak reported unavailable: the fallback opens.
        plan = self.plan(steps(), [orca("astra", astra), orca("daybreak", daybreak, available=False)],
                         quota_checked_vendors=all_vendors)
        self.assertEqual(plan["status"], "ready", plan["errors"])
        gate = gate_of(plan)
        self.assertEqual((gate["route"]["model"], gate["route"]["requested_effort"]), (astra, "xhigh"))
        self.assertEqual(gate["gate_fallback"], {"decision": "D-102", "fixed_lane": daybreak,
                                                 "fallback_lane": astra, "fallback_effort": "xhigh",
                                                 "reasons": ["MODEL_UNAVAILABLE"]})
        self.assertNotIn("gate_fallback", next(s for s in plan["steps"] if s["id"] == "authz"))
        # Daybreak eligible: the planner does not treat another route as a fallback.
        both = self.plan(steps(), [orca("astra", astra), orca("daybreak", daybreak)],
                         quota_checked_vendors=all_vendors)
        self.assertNotIn("gate_fallback", gate_of(both))
        self.assertEqual((both["status"], both["errors"]),
                         ("blocked", ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL"]))
        # Daybreak not offered at all, or rejected for a reason that is not about availability.
        absent = self.plan(steps(), [orca("astra", astra)], quota_checked_vendors=all_vendors)
        self.assertNotIn("gate_fallback", gate_of(absent))
        self.assertEqual((absent["status"], absent["errors"]),
                         ("blocked", ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL"]))
        full = self.plan(steps(), [orca("astra", astra),
                                   orca("daybreak", daybreak, quota={"used_pct": 100, "observed_at": NOW})],
                         quota_checked_vendors=all_vendors)
        self.assertNotIn("gate_fallback", gate_of(full))
        self.assertEqual(full["status"], "blocked")
        # One eligible Daybreak candidate among several closes the fallback.
        mixed = self.plan(steps(), [orca("astra", astra), orca("daybreak-gone", daybreak, available=False),
                                    orca("daybreak-live", daybreak)], quota_checked_vendors=all_vendors)
        self.assertNotIn("gate_fallback", gate_of(mixed))
        self.assertEqual(mixed["status"], "blocked")
        # A request cannot supply the record.
        forged = self.plan(steps(gate_fallback={"decision": "D-102", "fixed_lane": daybreak, "fallback_lane": astra,
                                                "fallback_effort": "xhigh", "reasons": ["MODEL_NOT_ACTIVE"]}),
                           [orca("astra", astra)], quota_checked_vendors=all_vendors)
        self.assertNotIn("gate_fallback", gate_of(forged))
        self.assertEqual(forged["status"], "blocked")

        # Packaged registry: the alias is deprecated, so MODEL_NOT_ACTIVE is one of the recorded
        # reasons and the two-gate plan is ready on gpt-6-astra @ xhigh at $0.
        now = production_registry_now(astra)

        def live(name, model):
            c = orca(name, model, observed_at=now)
            c["quota"]["observed_at"] = now
            return c

        runtime = {"candidates": [live("astra", astra), live("daybreak", daybreak)], "tools": [],
                   "observed_at": now, "quota_checked_vendors": all_vendors}
        packaged = self.m.make_plan({"run_id": "d102-packaged", "steps": steps()}, self.catalog, runtime, now)
        self.assertEqual(packaged["status"], "ready", packaged["errors"])
        gate = gate_of(packaged)
        self.assertEqual((gate["route"]["model"], gate["route"]["requested_effort"],
                          gate["route"]["reserved_upper_usd"]), (astra, "xhigh", 0.0))
        self.assertIn("MODEL_NOT_ACTIVE", gate["gate_fallback"]["reasons"])
        self.assertLessEqual(set(gate["gate_fallback"]["reasons"]), self.m.GATE_UNAVAILABLE_REASONS)
        # The stored plan re-validates through the same function prepare_orca and execute_orca call.
        guards = {"quota_checked_vendors": all_vendors}
        self.assertEqual(self.m._legacy_validation(packaged["steps"], guards), [])
        tampered = copy.deepcopy(packaged["steps"])
        gate_of({"steps": tampered})["gate_fallback"]["reasons"] = ["QUOTA_EXHAUSTED"]
        self.assertEqual(self.m._legacy_validation(tampered, guards), ["ORCA_GATE_FALLBACK_INVALID"])
        stripped = copy.deepcopy(packaged["steps"])
        del gate_of({"steps": stripped})["gate_fallback"]
        self.assertEqual(self.m._legacy_validation(stripped, guards),
                         ["ORCA_FIXED_LANE_OVERRIDDEN", "ORCA_G1_SEC_SAME_MODEL"])
        # The record follows the route. It is not task intent and it is not sent to the worker,
        # but it is covered by the plan digest, so a stored plan cannot be edited into a fallback.
        import run_state
        without = copy.deepcopy(packaged)
        del gate_of(without)["gate_fallback"]
        self.assertEqual(run_state.spec_digest(packaged), run_state.spec_digest(without))
        self.assertNotIn("gate_fallback", run_state.task_spec(gate))
        run_state.validate_plan(packaged, now)
        with self.assertRaisesRegex(run_state.StateError, "PLAN_CHANGED"):
            run_state.validate_plan(without, now)

    def test_d102_direct_codex_cli_keeps_the_owner_gpt_rule(self):
        # D-101 withdrew five GPT models and pinned gpt-6-astra to xhigh. D-102 applies the same
        # rule to the other dispatched Codex transport, the direct CLI. A host session's own model
        # is not restricted.
        def cli_plan(model, demand="critical", transport="cli", task_type=None, **changes):
            if task_type:
                changes.setdefault("capabilities", list(self.m.TASK_TYPE_MAP[task_type]["needs"]))
            c = candidate("gpt", model=model, transport=transport, quality_tier=3, **changes)
            node = step(surface="codex", skills=[], demand=demand)
            if task_type:
                node.update(task_type=task_type, needs=list(self.m.TASK_TYPE_MAP[task_type]["needs"]))
            if transport == "cli":
                node["cli"] = cli_binding("codex")
            return self.plan([node], [c])

        def reasons(plan):
            return {r for item in plan["steps"][0]["rejected_candidates"] for r in item["reasons"]}

        ready = cli_plan("gpt-6.3-astra")
        self.assertEqual(ready["status"], "ready", ready["steps"][0]["rejected_candidates"])
        self.assertEqual(ready["steps"][0]["route"]["requested_effort"], "xhigh")
        for demand in ("routine", "reasoning"):  # the fixture maps these to low and high.
            with self.subTest(demand=demand):
                lower = cli_plan("gpt-6.3-astra", demand=demand)
                self.assertEqual(lower["status"], "blocked")
                self.assertEqual(reasons(lower), {"EFFORT_PINNED_BY_OWNER"})
        import routing
        for model in sorted(routing.WITHDRAWN_LANES):
            with self.subTest(model=model):
                plan = cli_plan(model)
                self.assertEqual(plan["status"], "blocked")
                self.assertEqual(reasons(plan), {"MODEL_WITHDRAWN_BY_OWNER"})
        for task_type in ("RESEARCH", "AGENTIC", "PLAN_ARCHITECTURE"):
            self.assertEqual(cli_plan("gpt-6.2-sol", task_type=task_type)["status"], "ready")
            self.assertEqual(reasons(cli_plan("gpt-6.1-sol", task_type=task_type)), {"MODEL_WITHDRAWN_BY_OWNER"})
        self.assertEqual(cli_plan("fixture-other", demand="routine")["status"], "ready")
        host = cli_plan("gpt-6.1-sol", demand="routine", transport="host", effective_effort="low")
        self.assertIn("MODEL_WITHDRAWN_BY_OWNER", reasons(host))

    def test_d106_complex_coding_runs_opus_at_xhigh_and_simple_coding_is_not_pinned(self):
        # D-106 (2026-10-18, owner directive): simple coding is Sonnet 5.5's, complex coding is
        # claude-opus-5-5 at xhigh. Dispatched transports are held to the pin; the host is not.
        def plan_for(task_type, demand, model="claude-opus-5-5", transport="cli", **changes):
            c = candidate("claude", surface="claude", model=model, transport=transport, quality_tier=3, **changes)
            node = step(surface="claude", skills=[], task_type=task_type, demand=demand,
                        needs=["code", "reasoning"], writes=False)
            if transport == "cli":
                node["cli"] = cli_binding("claude")
            return self.plan([node], [c])

        def reasons(plan):
            return {r for item in plan["steps"][0]["rejected_candidates"] for r in item["reasons"]}

        ready = plan_for("CODE_COMPLEX", "critical")  # the fixture maps critical to xhigh.
        self.assertEqual(ready["status"], "ready", ready["steps"][0]["rejected_candidates"])
        self.assertEqual(ready["steps"][0]["route"]["requested_effort"], "xhigh")
        high = plan_for("CODE_COMPLEX", "reasoning")  # reasoning maps to high.
        self.assertEqual(high["status"], "blocked")
        self.assertEqual(reasons(high), {"EFFORT_PINNED_BY_OWNER"})
        # Simple coding is not pinned, and Sonnet 5.5 takes it at a low effort.
        self.assertEqual(plan_for("CODE_SIMPLE", "routine")["status"], "ready")
        sonnet = plan_for("CODE_SIMPLE", "routine", model="claude-sonnet-5-5")
        self.assertEqual(sonnet["status"], "ready", sonnet["steps"][0]["rejected_candidates"])
        # Another model on a complex step and the host transport are not held to the Opus pin.
        self.assertEqual(plan_for("CODE_COMPLEX", "reasoning", model="claude-fable-5-1")["status"], "ready")
        host = plan_for("CODE_COMPLEX", "reasoning", transport="host", effective_effort="high")
        self.assertEqual(host["status"], "ready", host["steps"][0]["rejected_candidates"])
        # D-153: Opus 5.6 takes the Opus seat at the same pin; the 5.5 Orca lane keeps it.
        self.assertEqual(self.m.OWNER_TASK_EFFORTS, {"CODE_COMPLEX": {"claude-opus-5-6": "xhigh", "claude-opus-5-5": "xhigh"}})

    def test_cli_plan_round_trip_is_read_only(self):
        import json
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "explain").mkdir()
            (root / "explain" / "SKILL.md").write_text("---\nname: explain\ndescription: Explain\n---\n", encoding="utf-8")
            request, runtime = root / "request.json", root / "runtime.json"
            request.write_text(json.dumps({"run_id": "cli-test", "steps": [step()]}), encoding="utf-8")
            host = candidate(transport="host", effective_effort="low")
            runtime.write_text(json.dumps({"candidates": [host], "observed_at": NOW}), encoding="utf-8")
            registry_path = root / "registry.json"
            registry_path.write_text(json.dumps(fixture_registry([host])), encoding="utf-8")
            before = sorted(p.name for p in root.iterdir())
            cache_dir = SCRIPT.parent / "__pycache__"
            before_cache = sorted(p.name for p in cache_dir.glob("*.pyc"))
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", "--input", str(request),
                                     "--runtime", str(runtime), "--root", str(root), "--now", NOW,
                                     "--registry", str(registry_path)],
                                    capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "ready")
            self.assertEqual(sorted(p.name for p in root.iterdir()), before)
            self.assertEqual(sorted(p.name for p in cache_dir.glob("*.pyc")), before_cache)

    def test_cli_inventory_plain_python_does_not_write_bytecode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / "scripts"
            scripts.mkdir()
            for name in ("orchestrate.py", "model_registry.py", "agy_lanes.py"):
                shutil.copyfile(SCRIPT.with_name(name), scripts / name)
            skills = root / "skills"
            (skills / "explain").mkdir(parents=True)
            (skills / "explain" / "SKILL.md").write_text(
                "---\nname: explain\ndescription: Explain\n---\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(scripts / "orchestrate.py"), "inventory", "--root", str(skills)],
                capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "complete")
            self.assertFalse(list(scripts.rglob("*.pyc")))

    def test_packaged_cli_entrypoints_do_not_create_unreceipted_bytecode(self):
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / "scripts"
            scripts.mkdir()
            for source in SCRIPT.parent.glob("*.py"):
                shutil.copyfile(source, scripts / source.name)
            env = os.environ.copy()
            env.pop("PYTHONDONTWRITEBYTECODE", None)
            env.pop("PYTHONPYCACHEPREFIX", None)
            for name in ("orchestrate.py", "runtime_collect.py", "run_state.py",
                         "execute_orca.py", "execute_bot.py"):
                with self.subTest(entrypoint=name):
                    result = subprocess.run([sys.executable, str(scripts / name), "--help"],
                                            capture_output=True, text=True, encoding="utf-8",
                                            cwd=tmp, env=env, timeout=15)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertFalse(list(scripts.rglob("*.pyc")))

    def test_legacy_user_entrypoints_import_without_bytecode_or_effects(self):
        probe = (
            "import runpy, sys\n"
            "class StopProbe(Exception): pass\n"
            "def trace(frame, event, arg):\n"
            "    if event == 'call' and frame.f_code.co_filename == sys.argv[1] "
            "and frame.f_code.co_name in ('main', 'run'):\n"
            "        raise StopProbe\n"
            "    return trace\n"
            "sys.settrace(trace)\n"
            "try: runpy.run_path(sys.argv[1], run_name='__main__')\n"
            "except StopProbe: print('STOPPED')\n"
        )
        for name in ("make_intake.py", "make_decision_sheet.py", "selftest.py",
                     "aggregate_ledger.py", "adversarial_eval.py", "sync_skill_table.py"):
            with self.subTest(entrypoint=name), tempfile.TemporaryDirectory() as tmp:
                scripts = Path(tmp) / "scripts"
                scripts.mkdir()
                for source in SCRIPT.parent.glob("*.py"):
                    shutil.copyfile(source, scripts / source.name)
                env = os.environ.copy()
                env.pop("PYTHONDONTWRITEBYTECODE", None)
                env.pop("PYTHONPYCACHEPREFIX", None)
                result = subprocess.run([sys.executable, "-c", probe, str(scripts / name)],
                                        capture_output=True, text=True, encoding="utf-8",
                                        cwd=tmp, env=env, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "STOPPED")
                self.assertFalse(list(scripts.rglob("*.pyc")))

    def test_ready_requires_fresh_dispatch_time(self):
        p = self.plan()
        self.assertEqual(self.m.ready_steps(p, [], now="2026-09-23T10:16:00Z"), [])

    def test_missing_bot_metadata_cannot_downgrade_verification(self):
        root = SCRIPT.parent.parent.parent / "vibe-bot"
        self.assertIn("BOT_RESULT_OR_META_MISSING", self.m.verify_bot_result(
            root, "missing-meta.json", "missing-result.md", "vb-1234abcd"))

    def test_writer_output_unlocks_review_but_not_general_successors(self):
        nodes = [step(writes=True), step("review", verify_of="read", depends_on=["read"]),
                 step("publish-report", depends_on=["read"])]
        p = self.plan(nodes, [candidate(), candidate("reviewer", surface="claude")])
        events = self.events(p, {"id": "read", "status": "done", "verified": True, "evidence": ["tests pass"]})
        self.assertEqual(self.m.ready_steps(p, events, now=NOW), ["review"])
        events += self.events(p, {"id": "review", "status": "done", "verified": True, "evidence": ["review accepted"]})
        self.assertEqual(self.m.ready_steps(p, events, now=NOW), ["publish-report"])

    def test_review_barrier_covers_transitive_successors(self):
        nodes = [step(writes=True), step("review", verify_of="read", depends_on=["read"]),
                 step("test-artifact", verify_of="read", depends_on=["read"]),
                 step("finish", depends_on=["test-artifact"])]
        p = self.plan(nodes, [candidate(), candidate("reviewer", surface="claude")])
        events = self.events(p, *[{"id": name, "status": "done", "verified": True, "evidence": ["output"]}
                                  for name in ("read", "test-artifact")])
        self.assertEqual(self.m.ready_steps(p, events, now=NOW), ["review"])

    def test_default_planner_rejects_unregistered_runtime_model(self):
        c = candidate()
        p = self.m.make_plan({"run_id": "registry-check", "steps": [step()]}, self.catalog,
                             {"candidates": [c]}, NOW)
        self.assertEqual(p["status"], "blocked")
        self.assertIn("MODEL_NOT_REGISTERED", str(p))

    def test_planner_locks_registry_and_does_not_invent_resolved_model(self):
        now = production_registry_now()
        c = candidate(model="gpt-6-sol", observed_at=now, quota={"used_pct": 10, "observed_at": now})
        p = self.m.make_plan({"run_id": "registry-check", "steps": [step()]}, self.catalog,
                             {"candidates": [c]}, now)
        self.assertEqual(p["status"], "ready")
        self.assertIn("model_registry", p)
        self.assertEqual(p["steps"][0]["route"]["requested_model"], "gpt-6-sol")
        self.assertIsNone(p["steps"][0]["route"]["resolved_model"])

    def test_harness_ultra_is_not_an_ordinary_worker_effort(self):
        now = production_registry_now()
        c = candidate(model="gpt-6-sol", observed_at=now, quota={"used_pct": 10, "observed_at": now},
                      provider_efforts=["ultra"], transport_efforts=["ultra"],
                      effort_by_demand={"routine": "ultra"})
        p = self.m.make_plan({"run_id": "registry-check", "steps": [step()]}, self.catalog,
                             {"candidates": [c]}, now)
        self.assertEqual(p["status"], "blocked")

    def test_ready_rechecks_alias_access_and_registry_expiry(self):
        clock = datetime.fromisoformat(NOW)
        old = (clock - timedelta(seconds=899)).isoformat()
        boundary = (clock + timedelta(seconds=1)).isoformat()
        later = (clock + timedelta(seconds=3)).isoformat()
        for expiring in ("alias", "access", "registry"):
            with self.subTest(expiring=expiring):
                c = candidate()
                registry = fixture_registry([c])
                if expiring == "registry":
                    registry["checked_at"] = (clock - timedelta(days=7)
                                               + timedelta(seconds=1)).isoformat()
                else:
                    target = c["model"]
                    alias = copy.deepcopy(registry["models"][0])
                    alias.update(id="fixture-alias", id_namespace="provider-api-alias",
                                 documented_target=target, api_efforts=None)
                    if expiring == "access":
                        alias["requires_access_program"] = "fixture-access"
                        c["access_proof"] = {"program": "fixture-access", "verified": True,
                                             "account_ref": "test-account", "observed_at": old,
                                             "evidence": "authorized fixture"}
                    registry["models"].append(alias)
                    c.update(model=alias["id"], resolved_model=target,
                             resolution_observed_at=old if expiring == "alias" else NOW,
                             resolution_evidence="fixture resolution")
                p = self.m.make_plan({"run_id": "expiry-test", "steps": [step()]}, self.catalog,
                                     {"candidates": [c]}, NOW, registry)
                self.assertEqual(p["status"], "ready")
                self.assertEqual(self.m.ready_steps(p, [], now=NOW), ["read"])
                self.assertEqual(self.m.ready_steps(p, [], now=boundary), ["read"])
                self.assertEqual(self.m.ready_steps(p, [], now=later), [])

    def test_ready_requires_derived_validity_bound(self):
        p = self.plan()
        p["steps"][0]["route"].pop("valid_until", None)
        p["plan_digest"] = self.m.digest({k: v for k, v in p.items() if k != "plan_digest"})
        self.assertEqual(self.m.ready_steps(p, [], now=NOW), [])

    def typed(self, task_type="CODE_FIX", **changes):
        node = {"id": "read", "task": "Offline classification fixture", "task_type": task_type,
                "skills": ["explain"], "depends_on": [], "writes": False}
        node.update(changes)
        return node

    def test_typed_request_is_compiled_on_the_actual_plan_path(self):
        node = self.typed()
        before = copy.deepcopy(node)
        p = self.plan([node], [candidate(effective_effort="high")])
        self.assertEqual(node, before)
        self.assertEqual(p["status"], "ready")
        out = p["steps"][0]
        for key, expected in {"kind": "llm", "proc": "coding", "class": "B",
                              "needs": ["code"], "demand": "reasoning"}.items():
            self.assertEqual(out[key], expected)
        self.assertEqual(out["route"]["requested_effort"], "high")

    def test_typed_contract_rejects_unknown_types_and_conflicts(self):
        for change in ({"task_type": "UNKNOWN"}, {"task_type": None}, {"task_type": []},
                       {"kind": "local"}, {"proc": "bulk-transform"}, {"class": "A"},
                       {"needs": []}, {"needs": "code"}, {"demand": "routine"},
                       {"demand": "ultra"}, {"writes": "false"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.plan([self.typed(**change)])

    def test_typed_contract_requires_explicit_write_scope(self):
        node = self.typed()
        del node["writes"]
        with self.assertRaises(ValueError):
            self.plan([node])

    def test_typed_contract_allows_stronger_requirements_and_preserves_metadata(self):
        node = self.typed(demand="critical", needs=["code", "reasoning"],
                          parent_run_id="parent", orca={"task_id": "native-task"})
        p = self.plan([node], [candidate(quality_tier=3, effective_effort="xhigh")])
        self.assertEqual(p["status"], "ready")
        out = p["steps"][0]
        self.assertEqual(out["route"]["requested_effort"], "xhigh")
        self.assertEqual(out["parent_run_id"], "parent")
        self.assertEqual(out["orca"], {"task_id": "native-task"})

    def test_typed_writer_requires_same_dag_independent_review(self):
        writer = self.typed(writes=True)
        self.assertIn("MISSING_REVIEW", str(self.plan([writer])))
        reviewer = self.typed("CODE_REVIEW", id="review", depends_on=["read"], verify_of="read")
        self.assertEqual(self.plan([writer, reviewer])["status"], "blocked")
        p = self.plan([writer, reviewer], [candidate(effective_effort="high"),
                                           candidate("reviewer", surface="claude",
                                                     effective_effort="high")])
        self.assertEqual(p["status"], "ready")
        self.assertEqual(p["steps"][1]["verify_of"], "read")
        self.assertNotEqual(p["steps"][0]["route"]["vendor"], p["steps"][1]["route"]["vendor"])

    def test_typed_gui_does_not_grant_tool_bypass_or_bot_authority(self):
        node = self.typed("COMPUTER_USE", skills=["vibe-bot"])
        p = self.plan([node], [self.bot()])
        self.assertIn("PREFER_TOOL_ROUTE", str(p))
        self.assertIn("GUI_TARGET_REQUIRED", str(p))
        node.update(target="Offline Console", tool_route_available=False,
                    gui_reason="Fixture has no authorized CLI/API route")
        self.assertEqual(self.plan([node], [self.bot()])["status"], "ready")

    def test_typed_task_map_uses_only_existing_process_classes(self):
        import routing
        expected = {"CODE_NEW", "CODE_FIX", "CODE_REVIEW", "CODE_REVIEW_FINAL", "RESEARCH", "AGENTIC",
                    "COMPUTER_USE", "DESIGN_UI", "KOREAN_DOC", "BULK_LIGHT",
                    "REASONING_ABSTRACT", "VISION", "PLAN_ARCHITECTURE",
                    "CODE_COMPLEX", "CODE_SIMPLE", "WRITING", "IMAGE_GENERATION", "KOREAN_PROSE",
                    "CODE_CLEANUP"}
        self.assertEqual(set(self.m.TASK_TYPE_MAP), expected)
        for mapping in self.m.TASK_TYPE_MAP.values():
            self.assertEqual(routing.PROC_BY_ID[mapping["proc"]][1], mapping["class"])
            self.assertEqual(set(mapping), {"kind", "needs", "demand", "proc", "class"})

    def test_coding_nodes_carry_simple_is_the_best_and_reach_the_worker_task_text(self):
        # D-128 (Simon 2026-11-16): every coding node carries the rules as task intent.
        import run_state
        p = self.plan([self.typed("CODE_FIX", principles=["Keep the public API."])],
                      [candidate(effective_effort="high")])
        node = p["steps"][0]
        self.assertEqual(node["principles"][:len(self.m.SIMPLE_RULES)], list(self.m.SIMPLE_RULES))
        self.assertEqual(node["principles"][-1], "Keep the public API.")
        self.assertTrue(node["principles"][0].startswith("Simple is the best"))
        self.assertIn("Simple is the best", run_state.task_spec(node))
        # The rules are immutable intent: changing them is a different task, not a refresh.
        other = copy.deepcopy(p)
        other["steps"][0]["principles"] = other["steps"][0]["principles"][:-1]
        self.assertNotEqual(run_state.spec_digest(p), run_state.spec_digest(other))
        # A caller cannot drop the type's rules, and a type without rules gets none.
        dropped = self.plan([self.typed("CODE_FIX", principles=[])], [candidate(effective_effort="high")])
        self.assertEqual(dropped["steps"][0]["principles"], list(self.m.SIMPLE_RULES))
        self.assertTrue(any("restates the code" in rule for rule in self.m.SIMPLE_RULES))  # D-143
        plain = self.plan([self.typed("AGENTIC")], [candidate(effective_effort="high")])
        self.assertNotIn("principles", plain["steps"][0])
        # D-143: research collects references from every admitted vendor.
        research = self.plan([self.typed("RESEARCH", needs=["research", "reasoning"])],
                             [candidate(effective_effort="high")])
        self.assertEqual(research["steps"][0]["principles"], list(self.m.RESEARCH_RULES))
        self.assertTrue(any("community opinion and success cases" in rule for rule in self.m.RESEARCH_RULES))
        with self.assertRaisesRegex(ValueError, "principles"):
            self.plan([self.typed("CODE_FIX", principles=[""])])
        review = self.plan([self.typed("CODE_REVIEW")], [candidate(quality_tier=3, effective_effort="high")])
        rules = review["steps"][0]["principles"]
        self.assertEqual(rules[:len(self.m.REVIEW_RULES)], list(self.m.REVIEW_RULES))
        self.assertIn("CODE_CLEANUP", rules[len(self.m.REVIEW_RULES) - 1])
        # D-143: the first review is a panel that ends in one conclusion and its follow-up steps.
        self.assertTrue(any("settles disagreements in a debate" in rule for rule in rules))
        self.assertIn("follow-up steps", rules[-1])
        final = self.plan([self.typed("CODE_REVIEW_FINAL")], [candidate(quality_tier=3, effective_effort="high")])
        self.assertEqual(final["steps"][0]["principles"], list(self.m.REVIEW_RULES))

    def test_code_cleanup_is_a_reviewed_behavior_preserving_edit_step(self):
        # D-128: spaghetti and file-layout cleanup is its own step, never folded into feature work.
        with self.assertRaisesRegex(ValueError, "CODE_CLEANUP edits files"):
            self.plan([self.typed("CODE_CLEANUP")])
        cleanup = self.typed("CODE_CLEANUP", writes=True)
        alone = self.plan([cleanup], [candidate(quality_tier=3, effective_effort="high")])
        self.assertIn("MISSING_REVIEW", alone["steps"][0]["errors"])
        review = step("check", verify_of="read", depends_on=["read"])
        p = self.plan([cleanup, review], [candidate(quality_tier=3, effective_effort="high"),
                                          candidate("claude", surface="claude", effective_effort="low")])
        self.assertEqual(p["status"], "ready", [s["errors"] for s in p["steps"]])
        node = p["steps"][0]
        self.assertEqual((node["proc"], node["quality_floor"]), ("coding", 3))
        self.assertEqual(node["principles"], list(self.m.CLEANUP_RULES + self.m.ESCALATE_RULES))
        self.assertIn("REASONING_ABSTRACT", node["principles"][-1])  # D-143: wide changes ask first.
        for needle in ("Preserve behavior exactly", "files this run changed", "guard clauses",
                       "Do not over-simplify", "stops automatic merging"):
            self.assertTrue(any(needle in rule for rule in node["principles"]), needle)
        # Too weak a model cannot clean up: the quality floor is the complex-coding one.
        weak = self.plan([cleanup, review], [candidate(quality_tier=2, effective_effort="high"),
                                             candidate("claude", surface="claude", effective_effort="low")])
        self.assertIn("NO_ELIGIBLE_ROUTE", weak["steps"][0]["errors"])

    def test_task_specific_demand_avoids_max_for_every_coding_and_planning_node(self):
        for task_type, quality, expected_effort in (
            ("CODE_SIMPLE", 2, "low"), ("CODE_COMPLEX", 3, "high"),
            ("PLAN_ARCHITECTURE", 2, "high"),
        ):
            with self.subTest(task_type=task_type):
                p = self.plan([self.typed(task_type)],
                              [candidate(quality_tier=quality, effective_effort=expected_effort)])
                self.assertEqual(p["status"], "ready")
                self.assertEqual(p["steps"][0]["route"]["requested_effort"], expected_effort)
        critical = self.typed("CODE_COMPLEX", demand="critical")
        p = self.plan([critical], [candidate(quality_tier=3, effective_effort="xhigh")])
        self.assertEqual(p["steps"][0]["route"]["requested_effort"], "xhigh")

    def test_task_ranking_beats_resource_rank_and_records_the_selection(self):
        # D-127 (Simon 2026-11-16): the task table decides among gated candidates by default.
        generic = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0)
        opus = self.ranked_seat("opus", "claude-opus-5-5")
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, opus],
                      task_fit_policy=self.task_fit_fixture())
        self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
        node = p["steps"][0]
        self.assertEqual(node["route"]["candidate_id"], "opus")
        selection = node["selection"]
        self.assertEqual((selection["mode"], selection["rank"], selection["reason"]), ("ranked", 0, None))
        self.assertEqual(selection["policy_version"], "offline-rank-1")
        self.assertEqual(len(selection["policy_sha256"]), 64)
        self.assertNotIn("skipped", selection)
        self.assertNotIn("shadow_task_fit", node)

    def test_task_ranking_falls_to_the_next_rank_and_names_the_usage_block(self):
        policy = self.task_fit_fixture(models=("claude-opus-5-5", "claude-fable-5-2"))
        generic = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0)
        opus = self.ranked_seat("opus", "claude-opus-5-5", used=90)  # Over the D-74 ceiling.
        fable = self.ranked_seat("fable", "claude-fable-5-2")
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, opus, fable], task_fit_policy=policy)
        node = p["steps"][0]
        self.assertEqual(node["route"]["candidate_id"], "fable")
        self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 1))
        self.assertEqual(node["selection"]["skipped"][0]["model"], "claude-opus-5-5")
        self.assertIn("INCLUDED_USAGE_CEILING", node["selection"]["skipped"][0]["reasons"])
        # Rank beats quota pressure below the ceiling.
        warm = self.ranked_seat("opus", "claude-opus-5-5", used=84)
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, warm, fable], task_fit_policy=policy)
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "opus")

    def test_situational_when_unranked_out_of_window_or_every_ranked_route_is_blocked(self):
        generic = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0)
        opus = self.ranked_seat("opus", "claude-opus-5-5", used=90)
        policy = self.task_fit_fixture(models=("claude-opus-5-5", "claude-fable-5-2"))
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, opus], task_fit_policy=policy)
        node = p["steps"][0]
        self.assertEqual(p["status"], "ready")
        self.assertEqual(node["route"]["candidate_id"], "generic")
        self.assertEqual((node["selection"]["mode"], node["selection"]["reason"]),
                         ("situational", "RANKED_ROUTES_BLOCKED"))
        skipped = {item["model"]: item["reasons"] for item in node["selection"]["skipped"]}
        self.assertIn("INCLUDED_USAGE_CEILING", skipped["claude-opus-5-5"])
        self.assertEqual(skipped["claude-fable-5-2"], ["NOT_OFFERED"])
        cases = {"TASK_NOT_RANKED": (self.typed("CODE_FIX"), policy),
                 "RANKING_EXPIRED": (self.typed("PLAN_ARCHITECTURE"), self.task_fit_fixture(
                     checked_at="2026-09-21T10:00:00+00:00", valid_until="2026-09-22T10:00:00+00:00")),
                 "RANKING_NOT_YET_EFFECTIVE": (self.typed("PLAN_ARCHITECTURE"), self.task_fit_fixture(
                     checked_at="2026-09-24T10:00:00+00:00", valid_until="2026-09-25T10:00:00+00:00"))}
        fine = self.ranked_seat("opus", "claude-opus-5-5")
        for reason, (node_spec, fixture) in cases.items():
            with self.subTest(reason=reason):
                p = self.plan([node_spec], [generic, fine], task_fit_policy=fixture)
                self.assertEqual(p["steps"][0]["route"]["candidate_id"], "generic")  # resource_rank 0
                self.assertEqual((p["steps"][0]["selection"]["mode"], p["steps"][0]["selection"]["reason"]),
                                 ("situational", reason))
        # Nothing can run: the node is blocked and the selection explains the ranked side.
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [opus], task_fit_policy=policy)
        node = p["steps"][0]
        self.assertEqual(p["status"], "blocked")
        self.assertIn("NO_ELIGIBLE_ROUTE", node["errors"])
        self.assertEqual(node["selection"]["mode"], "situational")
        self.assertIn("INCLUDED_USAGE_CEILING", node["selection"]["skipped"][0]["reasons"])

    def test_task_ranking_never_outranks_money_or_an_owner_effort(self):
        generic = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0)
        metered = self.ranked_seat("opus", "claude-opus-5-5")
        metered["billing"] = {"mode": "api", "verified": True, "account_ref": "fixture-api"}
        metered["upper_usd_per_attempt"] = 0.1
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, metered], budget={"approved_usd": 1},
                      task_fit_policy=self.task_fit_fixture())
        node = p["steps"][0]
        self.assertEqual(node["route"]["candidate_id"], "generic")
        self.assertEqual(node["selection"]["mode"], "situational")
        self.assertEqual(node["selection"]["skipped"][0]["reasons"], ["COSTS_MORE"])
        # An entry with an effort ranks a candidate only at that effort.
        pinned = self.task_fit_fixture()
        pinned["profiles"]["PLAN_ARCHITECTURE"][0]["efforts"] = ["xhigh"]
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, self.ranked_seat("opus", "claude-opus-5-5")],
                      task_fit_policy=pinned)
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "generic")
        self.assertEqual(p["steps"][0]["selection"]["skipped"][0]["reasons"], ["EFFORT_NOT_RANKED"])
        # An unsafe ranked candidate stays rejected; the table never opens a gate.
        unpaid = self.ranked_seat("opus", "claude-opus-5-5")
        unpaid["billing"]["model_included"] = False
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [generic, unpaid], task_fit_policy=self.task_fit_fixture())
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "generic")
        self.assertIn("MODEL_INCLUSION_UNVERIFIED", p["steps"][0]["selection"]["skipped"][0]["reasons"])

    def test_scale_orders_transports_within_one_rank(self):
        host = self.ranked_seat("opus-host", "claude-opus-5-5")
        cli = self.ranked_seat("opus-cli", "claude-opus-5-5", transport="cli")
        policy = self.task_fit_fixture()
        binding = {"skills": [], "cli": cli_binding("claude")}
        for scale, expected in (("small", "opus-host"), ("large", "opus-cli")):
            with self.subTest(scale=scale):
                p = self.plan([self.typed("PLAN_ARCHITECTURE", scale=scale, **binding)], [cli, host],
                              task_fit_policy=policy)
                self.assertEqual(p["steps"][0]["route"]["candidate_id"], expected, p["steps"][0]["rejected_candidates"])
        p = self.plan([self.typed("PLAN_ARCHITECTURE", **binding)], [cli, host], task_fit_policy=policy)
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "opus-host")  # small is the default
        with self.assertRaisesRegex(ValueError, "scale"):
            self.plan([self.typed("PLAN_ARCHITECTURE", scale="huge")], [host], task_fit_policy=policy)

    def test_usage_balances_vendors_within_one_rank(self):
        # D-141: a same-rank candidate more than 10 points above the least-used one is passed over,
        # even when the scale order would prefer it; inside the tolerance the scale order decides.
        policy = self.task_fit_fixture()
        binding = {"skills": [], "cli": cli_binding("claude")}
        for host_used, cli_used, expected in ((40, 10, "opus-cli"), (20, 10, "opus-host"), (21, 10, "opus-cli")):
            with self.subTest(host=host_used, cli=cli_used):
                host = self.ranked_seat("opus-host", "claude-opus-5-5", used=host_used)
                cli = self.ranked_seat("opus-cli", "claude-opus-5-5", transport="cli", used=cli_used)
                p = self.plan([self.typed("PLAN_ARCHITECTURE", **binding)], [cli, host], task_fit_policy=policy)
                node = p["steps"][0]
                self.assertEqual(node["route"]["candidate_id"], expected, node["rejected_candidates"])
                self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 0))
                balance = node["selection"].get("usage_balance", [])
                if expected == "opus-cli":
                    self.assertEqual([(b["candidate_id"], b["used_pct"], b["least_used_pct"], b["tolerance_pct"])
                                      for b in balance], [("opus-host", host_used, cli_used, 10)])
                else:
                    self.assertEqual(balance, [])
        # Rank still beats usage: a rank-1 route never displaces a busier rank-0 route below the ceiling.
        two = self.task_fit_fixture(models=("claude-opus-5-5", "claude-fable-5-2"))
        busy = self.ranked_seat("opus", "claude-opus-5-5", used=80)
        idle = self.ranked_seat("fable", "claude-fable-5-2", used=0)
        p = self.plan([self.typed("PLAN_ARCHITECTURE")], [busy, idle], task_fit_policy=two)
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "opus")
        self.assertNotIn("usage_balance", p["steps"][0]["selection"])

    def test_situational_score_balances_vendors_before_resource_rank(self):
        # D-141: without a usable rank, the least-used vendors among the cheapest routes stay first.
        generic = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0, used=50)
        opus = self.ranked_seat("opus", "claude-opus-5-5", used=10)
        p = self.plan([self.typed("CODE_FIX")], [generic, opus], task_fit_policy=self.task_fit_fixture())
        node = p["steps"][0]
        self.assertEqual(node["route"]["candidate_id"], "opus")
        self.assertEqual((node["selection"]["mode"], node["selection"]["reason"]), ("situational", "TASK_NOT_RANKED"))
        self.assertEqual([b["candidate_id"] for b in node["selection"]["usage_balance"]], ["generic"])
        close = self.ranked_seat("generic", "fixture-generic", surface="codex", rank=0, used=15)
        p = self.plan([self.typed("CODE_FIX")], [close, opus], task_fit_policy=self.task_fit_fixture())
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "generic")  # resource_rank inside the tolerance

    def test_tool_ranking_orders_image_tools_and_a_blocked_prose_tool_names_the_fallback(self):
        image = self.typed("IMAGE_GENERATION", image_tool="codex-image", task="Draw an original blue circle")
        ranking = self.task_fit_fixture(task_type="IMAGE_GENERATION")
        ranking["profiles"] = {
            "IMAGE_GENERATION": [{"tool": "codex-image", "rank": 0, "basis": ["D-121"]},
                                 {"tool": "host-image", "rank": 1, "basis": ["D-32"]}],
            "KOREAN_PROSE": [{"tool": "agy-prose", "rank": 0, "basis": ["D-126"]}]}
        ranking["fallback_task_types"] = {"KOREAN_PROSE": "KOREAN_DOC"}
        tools = [codex_image_tool(), image_tool()]  # Codex used 42%, host 10%.
        p = self.plan([image], image_tools=tools, host_ref="fixture-host",
                      interaction_ref="fixture-interaction", task_fit_policy=ranking)
        self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
        self.assertEqual(p["steps"][0]["route"]["transport"], "codex-image")
        self.assertEqual((p["steps"][0]["selection"]["mode"], p["steps"][0]["selection"]["rank"]), ("ranked", 0))
        # Without a usable table the requested lane still decides: the less-used host tool never stands in.
        p = self.plan([image], image_tools=tools, host_ref="fixture-host", interaction_ref="fixture-interaction")
        self.assertEqual(p["steps"][0]["route"]["transport"], "codex-image")
        self.assertEqual(p["steps"][0]["selection"]["mode"], "situational")
        prose = self.typed("KOREAN_PROSE")
        review = step("check", verify_of="read", depends_on=["read"])
        p = self.plan([prose, review], prose_tools=[agy_prose_tool(quota=dict(agy_prose_tool()["quota"],
                                                                              used_pct=90))],
                      task_fit_policy=ranking)
        node = p["steps"][0]
        self.assertIn("KOREAN_PROSE_REQUIRES_VERIFIED_TOOL", node["errors"])
        self.assertIsNone(node["route"])
        self.assertEqual((node["selection"]["mode"], node["selection"]["reason"],
                          node["selection"]["fallback_task_type"]),
                         ("situational", "RANKED_ROUTES_BLOCKED", "KOREAN_DOC"))
        self.assertEqual(node["selection"]["skipped"][0]["tool"], "agy-prose")
        self.assertIn("PROSE_QUOTA_UNVERIFIED", node["selection"]["skipped"][0]["reasons"])

    def test_image_generation_is_never_a_text_vision_route(self):
        image = self.typed("IMAGE_GENERATION", image_tool="codex-image")
        for surface in ("claude", "codex"):
            with self.subTest(surface=surface):
                fake = candidate(surface=surface, capabilities=["image_generation", "vision"])
                blocked = self.plan([image], [fake])
                self.assertEqual(blocked["status"], "blocked")
                node = blocked["steps"][0]
                self.assertEqual(node["kind"], "image")
                self.assertEqual(node["needs"], ["image_generation"])
                self.assertIn("IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL", node["errors"])
                self.assertIsNone(node["route"])
                self.assertIsNone(node["handoff"])
        with self.assertRaisesRegex(ValueError, "Invalid step kind"):
            self.plan([step(kind="image")])

    def test_image_generation_requires_atomic_subscription_host_tool(self):
        image = self.typed("IMAGE_GENERATION", image_tool="host-image", task="Draw an original blue circle")
        tool = image_tool()
        p = self.plan([image], image_tools=[tool], host_ref="fixture-host",
                      interaction_ref="fixture-interaction")
        self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
        node = p["steps"][0]
        self.assertEqual(node["kind"], "image")
        self.assertEqual(node["route"]["tool_ref"], "fixture.image")
        self.assertEqual(node["route"]["model"], None)
        self.assertEqual(node["handoff"]["kind"], "host-image")
        self.assertEqual(self.m.ready_steps(p, [], NOW), ["read"])
        older_billing = copy.deepcopy(tool)
        older_billing["billing"]["observed_at"] = (
            datetime.fromisoformat(NOW) - timedelta(minutes=10)).isoformat()
        older_plan = self.plan([image], image_tools=[older_billing],
                               host_ref="fixture-host", interaction_ref="fixture-interaction")
        self.assertEqual(older_plan["steps"][0]["route"]["valid_until"],
                         (datetime.fromisoformat(NOW) + timedelta(minutes=5)).isoformat())
        for billing_change in ({"paid_credit_fallback_disabled": False},
                               {"extra_usage_enabled": True}):
            with self.subTest(informational=billing_change):  # D-74: not a gate.
                info = copy.deepcopy(tool)
                info["billing"].update(billing_change)
                self.assertEqual(self.plan([image], image_tools=[info], host_ref="fixture-host",
                                           interaction_ref="fixture-interaction")["status"], "ready")
        ceiling = copy.deepcopy(tool)
        ceiling["quota"]["used_pct"] = 85
        self.assertEqual(self.plan([image], image_tools=[ceiling], host_ref="fixture-host",
                                   interaction_ref="fixture-interaction")["status"], "blocked")
        for billing_change in ({"provider_hard_cap_enforced": False},
                               {"provider_hard_cap_usd": 1},
                               {"observed_at": None},
                               {"observed_at": "2026-09-01T00:00:00+00:00"},
                               {"image_included": False}):
            with self.subTest(billing_change=billing_change):
                unsafe = copy.deepcopy(tool)
                unsafe["billing"].update(billing_change)
                blocked = self.plan([image], image_tools=[unsafe], host_ref="fixture-host",
                                    interaction_ref="fixture-interaction")
                self.assertEqual(blocked["status"], "blocked")
                self.assertIsNone(blocked["steps"][0]["route"])
        wrong_host = self.plan([image], image_tools=[tool], host_ref="other-host",
                               interaction_ref="fixture-interaction")
        self.assertEqual(wrong_host["status"], "blocked")
        no_lookup = copy.deepcopy(tool)
        no_lookup["lookup_by_request"] = False
        self.assertEqual(self.plan([image], image_tools=[no_lookup], host_ref="fixture-host",
                                   interaction_ref="fixture-interaction")["status"], "blocked")

    def test_image_quota_requires_account_bound_evidence(self):
        image = self.typed("IMAGE_GENERATION", image_tool="host-image")
        for change in ({"evidence": []}, {"account_ref": None},
                       {"account_ref": "other-account"},
                       {"surface": "claude"}, {"transport": "cli"}):
            with self.subTest(change=change):
                tool = image_tool()
                tool["quota"].update(change)
                blocked = self.plan([image], image_tools=[tool], host_ref="fixture-host",
                                    interaction_ref="fixture-interaction")
                self.assertEqual(blocked["status"], "blocked")
                self.assertIn("IMAGE_QUOTA_UNVERIFIED", self.m.assess_image_tool(
                    tool, {"host_ref": "fixture-host", "interaction_ref": "fixture-interaction"},
                    image, NOW))

    def test_image_tool_malformed_billing_fails_closed(self):
        image = self.typed("IMAGE_GENERATION", image_tool="host-image")
        for billing in (None, [], "subscription"):
            with self.subTest(billing=billing):
                tool = image_tool(billing=billing)
                blocked = self.plan([image], image_tools=[tool], host_ref="fixture-host",
                                    interaction_ref="fixture-interaction")
                self.assertEqual(blocked["status"], "blocked")
                self.assertIsNone(blocked["steps"][0]["route"])
                self.assertIn("IMAGE_SUBSCRIPTION_HARD_CAP_UNVERIFIED",
                              blocked["steps"][0]["rejected_candidates"][0]["reasons"])
                self.assertIn("IMAGE_QUOTA_UNVERIFIED",
                              blocked["steps"][0]["rejected_candidates"][0]["reasons"])

    def test_codex_image_gen_routes_under_the_usage_gate_only(self):
        # D-121: no host context, provider hard cap or atomic adapter is required.
        image = self.typed("IMAGE_GENERATION", image_tool="codex-image", task="Draw an original blue circle")
        p = self.plan([image], image_tools=[codex_image_tool()])
        self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
        node = p["steps"][0]
        self.assertEqual(node["route"]["transport"], "codex-image")
        self.assertEqual(node["route"]["tool_ref"], "image_gen")
        self.assertEqual(node["route"]["vendor"], "openai")
        self.assertIsNone(node["route"]["model"])
        self.assertIsNone(node["route"]["host_ref"])
        self.assertEqual(node["handoff"]["kind"], "codex-image")
        self.assertEqual(node["handoff"]["runner"], "scripts/execute_codex_image.py")
        self.assertTrue(node["handoff"]["one_send"])
        self.assertEqual(self.m.ready_steps(p, [], NOW), ["read"])
        # Credit balances and overage settings stay information only (D-74).
        info = codex_image_tool()
        info["billing"]["buckets"]["codex"]["credits"] = {"has_credits": True, "balance": "9"}
        self.assertEqual(self.plan([image], image_tools=[info])["status"], "ready")

    def test_codex_image_gen_blocks_on_d74_conditions(self):
        image = self.typed("IMAGE_GENERATION", image_tool="codex-image")
        stale = (datetime.fromisoformat(NOW) - timedelta(minutes=30)).isoformat()
        cases = {
            "IMAGE_QUOTA_UNVERIFIED": [{"quota": {"used_pct": 85}}, {"quota": {"used_pct": None}},
                                       {"quota": {"used_pct": True}},
                                       {"quota": {"observed_at": stale}},
                                       {"quota": {"transport": "host-image"}},
                                       {"quota": {"account_ref": "other"}}],
            "IMAGE_CODEX_SUBSCRIPTION_UNVERIFIED": [{"billing": {"auth_method": "apikey"}},
                                                    {"billing": {"api_fallback_disabled": None}},
                                                    {"billing": {"verified": False}},
                                                    {"billing": {"observed_at": stale}}],
            "IMAGE_USAGE_LIMIT_REACHED": [{"billing": {"spend_control_reached": True}},
                                          {"billing": {"buckets": {"codex": {
                                              "rate_limit_reached_type": "primary"}}}}],
            "IMAGE_CODEX_TOOL_UNSUPPORTED": [{"surface": "claude"}, {"tool_ref": "other"}],
            "IMAGE_TOOL_UNOBSERVED": [{"available": False}, {"evidence": []}],
        }
        for reason, changes in cases.items():
            for change in changes:
                with self.subTest(reason=reason, change=change):
                    tool = codex_image_tool()
                    for key, value in change.items():
                        if isinstance(value, dict):
                            tool[key].update(value)
                        else:
                            tool[key] = value
                    blocked = self.plan([image], image_tools=[tool])
                    self.assertEqual(blocked["status"], "blocked")
                    self.assertIsNone(blocked["steps"][0]["route"])
                    self.assertIn(reason, self.m.assess_image_tool(tool, {}, image, NOW))
        claude_step = self.typed("IMAGE_GENERATION", surface="claude")
        self.assertIn("SURFACE_MISMATCH",
                      self.m.assess_image_tool(codex_image_tool(), {}, claude_step, NOW))

    def test_korean_prose_routes_to_neon_medium_under_the_usage_gate_with_a_fact_check(self):
        # D-126 (Simon 2026-11-16): D-107's Korean prose rule inside /vibe. One agy --print per
        # node through the runner, and a review step that fact-checks the draft (D-107).
        prose = self.typed("KOREAN_PROSE", task="Draft a Korean maintenance notice from the brief")
        review = step("check", task="Fact-check numbers, names and claims against the brief",
                      verify_of="read", depends_on=["read"])
        p = self.plan([prose, review], prose_tools=[agy_prose_tool()])
        self.assertEqual(p["status"], "ready", [s["errors"] for s in p["steps"]])
        node = p["steps"][0]
        self.assertEqual(node["kind"], "prose")
        self.assertEqual(node["route"]["transport"], "agy-prose")
        self.assertEqual(node["route"]["vendor"], "google")
        self.assertEqual(node["route"]["model"], "gemini-4-neon")
        self.assertEqual((node["route"]["requested_effort"], node["route"]["effective_effort"]), ("medium", None))
        self.assertEqual(node["handoff"]["kind"], "agy-prose")
        self.assertEqual(node["handoff"]["model"], "gemini-4-neon-medium")  # D-150 KOREAN_PROSE rank 0
        self.assertEqual(node["handoff"]["runner"], "scripts/execute_agy_prose.py")
        self.assertTrue(node["handoff"]["one_send"])
        self.assertEqual(node["handoff"]["fact_check"], "host-review-step")
        self.assertNotEqual(p["steps"][1]["route"]["vendor"], "google")
        # Without the review step the draft is not plannable (D-107 fact check).
        alone = self.plan([prose], prose_tools=[agy_prose_tool()])
        self.assertEqual(alone["status"], "blocked")
        self.assertIn("MISSING_REVIEW", alone["steps"][0]["errors"])
        # No prose tool: the node stays unresolved instead of falling back to a text model.
        none = self.plan([prose, review])
        self.assertIn("KOREAN_PROSE_REQUIRES_VERIFIED_TOOL", none["steps"][0]["errors"])
        self.assertIsNone(none["steps"][0]["route"])
        # KOREAN_DOC (reports, technical documents) stays on the LLM routes.
        self.assertEqual(self.m.TASK_TYPE_MAP["KOREAN_DOC"]["kind"], "llm")

    def test_korean_prose_blocks_on_d74_conditions(self):
        prose = self.typed("KOREAN_PROSE")
        review = step("check", verify_of="read", depends_on=["read"])
        stale = (datetime.fromisoformat(NOW) - timedelta(minutes=30)).isoformat()
        cases = {
            "PROSE_QUOTA_UNVERIFIED": [{"quota": {"used_pct": 85}}, {"quota": {"used_pct": None}},
                                       {"quota": {"used_pct": True}}, {"quota": {"observed_at": stale}},
                                       {"quota": {"transport": "cli"}}, {"quota": {"account_ref": "other"}},
                                       {"quota": {"bucket": ""}}],
            "PROSE_AGY_SUBSCRIPTION_UNVERIFIED": [{"billing": {"auth_method": "apikey"}},
                                                  {"billing": {"api_fallback_disabled": None}},
                                                  {"billing": {"verified": False}},
                                                  {"billing": {"mode": "unknown"}},
                                                  {"billing": {"observed_at": stale}}],
            "PROSE_AGY_TOOL_UNSUPPORTED": [{"surface": "codex"}, {"tool_ref": "gemini-4-hydrogen-high"},
                                           {"transport": "orca"}],
            "PROSE_TOOL_UNOBSERVED": [{"available": False}, {"evidence": []}],
        }
        for reason, changes in cases.items():
            for change in changes:
                with self.subTest(reason=reason, change=change):
                    tool = agy_prose_tool()
                    for key, value in change.items():
                        if isinstance(value, dict):
                            tool[key] = {**tool[key], **value}
                        else:
                            tool[key] = value
                    blocked = self.plan([prose, review], prose_tools=[tool])
                    self.assertEqual(blocked["status"], "blocked")
                    self.assertIsNone(blocked["steps"][0]["route"])
                    self.assertIn(reason, self.m.assess_agy_prose_tool(tool, prose, NOW))
        self.assertIn("SURFACE_MISMATCH", self.m.assess_agy_prose_tool(
            agy_prose_tool(), self.typed("KOREAN_PROSE", surface="claude"), NOW))
        # A prose step cannot pose as another task type, and vice versa.
        with self.assertRaises(ValueError):
            self.plan([self.typed("WRITING", kind="prose"), review], prose_tools=[agy_prose_tool()])

    def test_an_explicit_image_tool_never_takes_another_lane(self):
        # D-149: the host adapter never satisfies a Codex request, however little it is used, and vice versa.
        codex_request = self.typed("IMAGE_GENERATION", image_tool="codex-image")
        host = image_tool(quota={**image_tool()["quota"], "used_pct": 5})  # Codex is at 42%.
        hosts = {"host_ref": "fixture-host", "interaction_ref": "fixture-interaction"}
        node = self.plan([codex_request], image_tools=[codex_image_tool(), host], **hosts)["steps"][0]
        self.assertEqual((node["route"]["transport"], node["handoff"]["kind"]), ("codex-image", "codex-image"))
        self.assertIn({"candidate_id": "fixture-image", "reasons": ["CODEX_IMAGE_REQUESTED"]},
                      node["rejected_candidates"])
        busy = codex_image_tool(quota={**codex_image_tool()["quota"], "used_pct": 90})
        p = self.plan([codex_request], image_tools=[busy, host], **hosts)
        node = p["steps"][0]
        self.assertEqual((p["status"], node["route"], node["handoff"]), ("blocked", None, None))
        self.assertEqual(node["errors"], ["CODEX_IMAGE_NOT_ELIGIBLE", "IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL"])
        self.assertEqual(node["selection"]["on_blocked"], "ask Simon")
        node = self.plan([self.typed("IMAGE_GENERATION", image_tool="host-image")],
                         image_tools=[codex_image_tool(), host], **hosts)["steps"][0]
        self.assertEqual((node["route"]["transport"], node["handoff"]["kind"]), ("host-image", "host-image"))
        self.assertIn({"candidate_id": "codex:image_gen", "reasons": ["HOST_IMAGE_REQUESTED"]},
                      node["rejected_candidates"])

    def test_image_host_adapter_claims_once_and_never_auto_settles(self):
        import execute_image
        import run_state

        tool = image_tool()
        image = self.typed("IMAGE_GENERATION", image_tool="host-image", task="Draw an original blue circle")
        plan = self.plan([image], image_tools=[tool], host_ref="fixture-host",
                         interaction_ref="fixture-interaction")
        receipt = {"request_id": execute_image.request_identity(plan, "read"),
                   "handle": {"kind": "host-image", "id": "fixture-job",
                              "identity": execute_image.request_identity(plan, "read")},
                   "state": "succeeded", "observed_at": NOW,
                   "evidence": ["fixture output receipt"],
                   "result_sha256": hashlib.sha256(b"fixture image").hexdigest()}
        later = (datetime.fromisoformat(NOW) + timedelta(minutes=1)).isoformat()

        class Host:
            sends = 0
            lookups = 0

            def observe_image_tool(self):
                return copy.deepcopy(tool)

            def generate_once(self, **kwargs):
                self.sends += 1
                self.assert_args = kwargs
                return copy.deepcopy(receipt)

            def lookup_by_request(self, request_id):
                self.lookups += 1
                updated = copy.deepcopy(receipt)
                updated["observed_at"] = later
                return updated

        host = Host()
        with tempfile.TemporaryDirectory() as directory:
            store = run_state.Store(Path(directory) / "image.sqlite3")
            store.initialize()
            store.register(plan, NOW)
            first = execute_image.dispatch(plan, "read", store, host, NOW)
            second = execute_image.dispatch(plan, "read", store, host, later)
            self.assertEqual(first["status"], "succeeded")
            self.assertEqual(second["status"], "succeeded")
            self.assertEqual((host.sends, host.lookups), (1, 1))
            self.assertTrue(host.assert_args["subscription_only"])
            self.assertEqual(host.assert_args["provider_hard_cap_usd"], 0)
            self.assertFalse(first["verified"])
            self.assertIsNone(first["actual_usd"])
            store.reject(first["dispatch_id"], ["fixture rejection"], later)
            rejected = execute_image.dispatch(plan, "read", store, host, later)
            self.assertEqual(rejected["status"], "rejected")
            self.assertEqual((host.sends, host.lookups), (1, 2))
            receipt["result_sha256"] = hashlib.sha256(b"different image").hexdigest()
            with self.assertRaisesRegex(execute_image.ImageDispatchError,
                                        "IMAGE_TERMINAL_RECEIPT_CHANGED"):
                execute_image.dispatch(plan, "read", store, host, later)
            self.assertEqual(host.sends, 1)

    def test_image_host_adapter_rechecks_after_claim_and_holds_changed_cost(self):
        import execute_image
        import run_state

        tool = image_tool()
        image = self.typed("IMAGE_GENERATION", image_tool="host-image", task="Draw an original blue circle")
        plan = self.plan([image], image_tools=[tool], host_ref="fixture-host",
                         interaction_ref="fixture-interaction")

        class ChangedHost:
            observations = 0
            sends = 0
            lookups = 0

            def observe_image_tool(self):
                self.observations += 1
                result = copy.deepcopy(tool)
                if self.observations > 1:
                    result["billing"]["provider_hard_cap_enforced"] = False
                return result

            def generate_once(self, **kwargs):
                self.sends += 1
                raise AssertionError("must not send")

            def lookup_by_request(self, request_id):
                self.lookups += 1
                return None

        host = ChangedHost()
        with tempfile.TemporaryDirectory() as directory:
            store = run_state.Store(Path(directory) / "image.sqlite3")
            store.initialize()
            store.register(plan, NOW)
            with self.assertRaisesRegex(execute_image.ImageDispatchError,
                                        "IMAGE_HOST_REVALIDATION_FAILED"):
                execute_image.dispatch(plan, "read", store, host, NOW)
            self.assertEqual(host.sends, 0)
            self.assertEqual(store.ready("test-run", NOW), [])
            recovered = execute_image.reconcile(plan, "read", store, host, NOW)
            self.assertEqual(recovered["status"], "uncertain")
            repeat = execute_image.dispatch(plan, "read", store, host, NOW)
            self.assertEqual(repeat["status"], "uncertain")
            self.assertEqual((host.sends, host.lookups), (0, 2))

    def d143_review_policy(self, task_type="CODE_REVIEW", **extra):
        policy = self.task_fit_fixture(task_type=task_type, **extra)
        policy["profiles"] = {task_type: [
            {"model": "fixture-sol", "rank": 0, "basis": ["manufacturer"]},
            {"model": "fixture-opus", "rank": 0, "basis": ["manufacturer"]},
            {"model": "fixture-neon", "rank": 0, "basis": ["manufacturer"]},
            {"model": "fixture-sol2", "rank": 1, "basis": ["manufacturer"]}]}
        return policy

    def d143_seats(self, opus_used=10):
        return [self.ranked_seat("sol", "fixture-sol", surface="codex"),
                self.ranked_seat("sol2", "fixture-sol2", surface="codex"),
                self.ranked_seat("opus", "fixture-opus", surface="claude", used=opus_used),
                self.ranked_seat("neon", "fixture-neon", surface="antigravity")]

    def test_d143_panel_task_adds_the_best_admitted_route_of_every_other_vendor(self):
        node = self.typed("CODE_REVIEW", skills=[])
        p = self.plan([node], self.d143_seats(), task_fit_policy=self.d143_review_policy())
        s = p["steps"][0]
        self.assertEqual(p["status"], "ready", s["errors"])
        self.assertEqual(s["route"]["candidate_id"], "neon")
        self.assertEqual([m["candidate_id"] for m in s["panel"]], ["opus", "sol"])
        self.assertEqual([(m["vendor"], m["rank"]) for m in s["selection"]["panel"]],
                         [("anthropic", 0), ("openai", 0)])
        self.assertEqual(s["handoff"]["panel"]["members"], ["neon", "opus", "sol"])
        self.assertTrue(all(m["billing"]["mode"] == "subscription" for m in s["panel"]))
        # A vendor over the usage ceiling stays out of the panel; the plan still runs.
        p = self.plan([node], self.d143_seats(opus_used=90), task_fit_policy=self.d143_review_policy())
        s = p["steps"][0]
        self.assertEqual([m["candidate_id"] for m in s["panel"]], ["sol"])
        self.assertIn("INCLUDED_USAGE_CEILING", str(s["rejected_candidates"]))
        # Other task types keep one route.
        fix = self.d143_review_policy(task_type="CODE_FIX")
        p = self.plan([self.typed("CODE_FIX", skills=[])], self.d143_seats(), task_fit_policy=fix)
        self.assertNotIn("panel", p["steps"][0])
        self.assertNotIn("panel", p["steps"][0]["handoff"])

    def test_d143_complex_coding_names_the_reasoning_route_to_ask_first(self):
        policy = self.d143_review_policy(task_type="CODE_COMPLEX")
        policy["profiles"]["REASONING_ABSTRACT"] = [
            {"model": "fixture-fable", "rank": 0, "basis": ["manufacturer"]},
            {"model": "fixture-astra", "rank": 0, "basis": ["manufacturer"]},
            {"model": "fixture-sol", "rank": 1, "basis": ["manufacturer"]}]
        p = self.plan([self.typed("CODE_COMPLEX", skills=[])], self.d143_seats(), task_fit_policy=policy)
        s = p["steps"][0]
        self.assertEqual(p["status"], "ready", s["errors"])
        self.assertEqual(s["handoff"]["escalate_to"],
                         {"task_type": "REASONING_ABSTRACT", "first_rank": ["fixture-astra", "fixture-fable"]})
        self.assertEqual(s["principles"][-1], self.m.ESCALATE_RULES[-1])
        fix = self.d143_review_policy(task_type="CODE_FIX")
        p = self.plan([self.typed("CODE_FIX", skills=[])], self.d143_seats(), task_fit_policy=fix)
        self.assertNotIn("escalate_to", p["steps"][0]["handoff"])

    def test_d143_skill_hints_are_read_when_installed_and_reported_when_absent(self):
        policy = self.d143_review_policy(skill_hints={"CODE_REVIEW": ["explain", "no-such-skill"]})
        p = self.plan([self.typed("CODE_REVIEW", skills=[])], self.d143_seats(), task_fit_policy=policy)
        s = p["steps"][0]
        self.assertEqual(p["status"], "ready", s["errors"])
        self.assertEqual(s["skill_hints"], {"read": ["explain"], "absent": ["no-such-skill"]})
        self.assertEqual(s["skills"], [])
        self.assertIn(self.catalog["explain"]["path"], s["handoff"]["read_skills"])
        # A skill the caller already named is not repeated as a hint.
        p = self.plan([self.typed("CODE_REVIEW")], self.d143_seats(), task_fit_policy=policy)
        self.assertEqual(p["steps"][0]["skill_hints"]["read"], [])
        for bad in ({"CODE_REVIEW": ["Bad Name"]}, {"NOT_A_TYPE": ["explain"]}, {"CODE_REVIEW": []},
                    {"CODE_REVIEW": ["explain", "explain"]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.m.validate_task_fit_policy(dict(policy, skill_hints=bad))

    def test_d143_packaged_skill_hints_send_korean_prose_to_humanize_korean(self):
        policy = self.m.load_task_fit_policy()
        self.assertEqual(policy["skill_hints"]["KOREAN_PROSE"], ["humanize-korean"])
        self.assertIn("humanize-korean", policy["skill_hints"]["KOREAN_DOC"])
        self.assertIn("orchestration", policy["skill_hints"]["AGENTIC"])
        # D-145: research and design reference work reopens blocked pages with insane-search.
        for task_type in ("RESEARCH", "DESIGN_UI"):
            self.assertIn("insane-search", policy["skill_hints"][task_type])
        self.assertTrue(any("insane-search" in rule for rule in self.m.RESEARCH_RULES))
        self.assertTrue(set(self.m.RESEARCH_RULES) <= set(self.m.DESIGN_RULES))
        self.assertLessEqual(set(policy["skill_hints"]), set(policy["profiles"]))
        node = self.m.compile_task_type(self.typed("KOREAN_PROSE", skills=[]))
        self.assertEqual(node["principles"], list(self.m.PROSE_RULES))
        self.assertIn("humanize-korean", self.m.PROSE_RULES[0])

    def test_d143_bot_runs_only_when_the_screen_ranking_lists_it_or_simon_names_it(self):
        tools = [self.gui_tool(), self.gui_tool("computer-use")]
        ranking = self.gui_ranking()
        ranking["profiles"]["COMPUTER_USE"] = [
            {"tool": "playwright", "rank": 0, "basis": ["D-129"]}, {"tool": "computer-use", "rank": 1, "basis": ["D-129"]}]
        p = self.plan([self.gui()], [self.bot(), self.host_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        s = p["steps"][0]
        self.assertEqual(p["status"], "ready", s["errors"])
        self.assertEqual(s["route"]["transport"], "playwright")
        self.assertIn("BOT_NOT_RANKED", str(s["rejected_candidates"]))
        # Without the Bot in play the step does not need the vibe-bot skill.
        p = self.plan([self.gui(skills=[])], [self.host_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)
        self.assertNotIn("BOT_SKILL_REQUIRED", p["steps"][0]["errors"])
        # Simon names the Bot: it runs and needs its skill again.
        p = self.plan([self.gui(use_bot=True)], [self.bot(), self.host_seat()], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertEqual(p["steps"][0]["route"]["transport"], "bot")
        p = self.plan([self.gui(use_bot=True, skills=[])], [self.bot(), self.host_seat()], gui_tools=tools,
                      host_ref="fixture-host", task_fit_policy=ranking)
        self.assertIn("BOT_SKILL_REQUIRED", p["steps"][0]["errors"])
        with self.assertRaises(ValueError):
            self.plan([self.gui(use_bot="yes")], [self.host_seat()], gui_tools=tools, host_ref="fixture-host",
                      task_fit_policy=ranking)

    def test_packaged_ranking_follows_owner_orders_and_falls_to_the_next_rank(self):
        # D-127 with the packaged table, D-143 orders: Simon's ranks and efforts (D-153: Opus/Sonnet 5.6 seats).
        policy = self.m.load_task_fit_policy()
        now = (datetime.fromisoformat(policy["checked_at"]) + timedelta(minutes=1)).isoformat()

        def seat(name, model, used=10):
            c = candidate(name, surface="claude", model=model, quality_tier=3, resource_rank=0 if
                          model == "claude-sonnet-5-6" else 5, effective_effort="high", observed_at=now)
            c["quota"].update(used_pct=used, observed_at=now)
            return c

        def chosen(task_type, seats, effort="xhigh"):
            critical = self.m.TASK_TYPE_MAP[task_type]["demand"] == "critical"
            node = dict(self.typed(task_type), demand="critical" if critical else "reasoning")
            # A host runs at its own effort; these seats run at the effort Simon ranked (D-143, D-150).
            seats = [dict(c, effective_effort=effort, effort_by_demand=dict.fromkeys(self.m.DEMAND_TIER, effort),
                          provider_efforts=list(self.m.EFFORT_SCALE[1:5]), transport_efforts=list(self.m.EFFORT_SCALE[1:5]))
                     for c in seats]
            registry = dict(fixture_registry(seats), checked_at=now)
            p = self.m.make_plan({"run_id": "rank", "steps": [node], "budget": {}}, self.catalog,
                                 {"candidates": seats, "tools": [], "observed_at": now}, now, registry)
            self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
            return p["steps"][0]["route"]["model"], p["steps"][0]["selection"]

        team = [seat("sonnet", "claude-sonnet-5-6"), seat("fable", "claude-fable-5-2"),
                seat("opus", "claude-opus-5-6"), seat("haiku", "claude-haiku-5-5")]
        model, selection = chosen("CODE_COMPLEX", team)
        self.assertEqual((model, selection["mode"], selection["rank"]), ("claude-opus-5-6", "ranked", 0))
        self.assertEqual(selection["policy_version"], policy["version"])
        # D-150: each seat matches only at the effort Simon ranked for that type.
        self.assertEqual(chosen("CODE_SIMPLE", team, "medium")[0], "claude-sonnet-5-6")
        self.assertEqual(chosen("BULK_LIGHT", team, "low")[0], "claude-haiku-5-5")
        model, selection = chosen("REASONING_ABSTRACT", team, "high")
        self.assertEqual((model, selection["rank"]), ("claude-fable-5-2", 1))  # Rank 0 is Astra and Carbon.
        self.assertEqual(chosen("CODE_SIMPLE", team, "xhigh")[1]["mode"], "situational")  # No row at xhigh.
        busy = [seat("sonnet", "claude-sonnet-5-6"), seat("fable", "claude-fable-5-2"),
                seat("opus", "claude-opus-5-6", used=88)]
        model, selection = chosen("AGENTIC", busy)
        self.assertEqual((model, selection["rank"]), ("claude-sonnet-5-6", 1))
        self.assertIn("INCLUDED_USAGE_CEILING", {r for item in selection["skipped"] for r in item["reasons"]})
        self.assertEqual(policy["fallback_task_types"], {"KOREAN_PROSE": "KOREAN_DOC"})

    def test_packaged_ranking_uses_registered_models_and_covers_every_task_type(self):
        policy = self.m.load_task_fit_policy()
        models = {m["id"]: m for m in self.m.load_registry()["models"]}
        # D-129 put COMPUTER_USE in the table too: every task type is ranked.
        self.assertEqual(set(policy["profiles"]), set(self.m.TASK_TYPE_MAP))
        # D-143: Simon took Grok Bot and Claude in Chrome out of the screen-work order and set this one.
        self.assertEqual([e["tool"] for e in policy["profiles"]["COMPUTER_USE"]],
                         ["dots", "playwright", "codex-computer-use", "computer-use"])
        for profile, entries in policy["profiles"].items():
            kind = self.m.TASK_TYPE_MAP[profile]["kind"]
            self.assertEqual([e["rank"] for e in entries], sorted(e["rank"] for e in entries))
            for entry in entries:
                with self.subTest(profile=profile, entry=entry.get("model") or entry.get("tool")):
                    if kind in self.m.RANKING_TOOLS and "tool" in entry:
                        self.assertIn(entry["tool"], self.m.RANKING_TOOLS[kind])
                        continue
                    if kind in self.m.RANKING_TOOLS:
                        self.assertEqual(profile, "KOREAN_PROSE")  # D-143: the only kind that mixes both.
                    model = models[entry["model"]]
                    self.assertIn(model["surface"], {"claude", "codex", "antigravity"})
                    self.assertNotIn("generation", model)
                    self.assertLessEqual(set(entry.get("efforts", [])), set(model["api_efforts"]))
                    if model["vendor"] == "openai":
                        self.assertIn(model["id"], {"gpt-6.3-astra", "gpt-6.2-sol"})
        # D-150 (Simon's rank.5): research and agent work on Claude; new code and fixes start on Astra.
        # D-153: Opus 5.6 and Sonnet 5.6 hold the Opus 5.5 and Sonnet 5.5 seats.
        self.assertEqual([e["model"] for e in policy["profiles"]["RESEARCH"]],
                         ["claude-opus-5-6", "claude-fable-5-2", "claude-sonnet-5-6"])
        self.assertEqual([e["model"] for e in policy["profiles"]["AGENTIC"]],
                         ["claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2"])
        for profile in ("CODE_NEW", "CODE_FIX"):
            self.assertIn("gpt-6.3-astra", {e["model"] for e in policy["profiles"][profile] if e["rank"] == 0})
        self.assertIn("gpt-6.2-sol", {e["model"] for e in policy["profiles"]["CODE_SIMPLE"] if e["rank"] == 0})

    def test_legacy_generation_loses_only_to_an_equally_ranked_current_model(self):
        # Candidate-ID order let a legacy model beat an equally ranked current one.
        def seat(name, rank=1, used=10, **changes):
            c = candidate(name, model=name, resource_rank=rank, **changes)
            c["quota"]["used_pct"] = used
            return c

        def chosen(*seats):
            registry = fixture_registry(list(seats))
            for model in registry["models"]:
                if model["id"] == "a-old":
                    model["generation"] = "legacy"
            p = self.m.make_plan({"run_id": "tie", "steps": [step()], "budget": {}}, self.catalog,
                                 {"candidates": list(seats), "tools": [], "observed_at": NOW}, NOW, registry)
            self.assertEqual(p["status"], "ready", p["steps"][0]["errors"])
            return p["steps"][0]["route"]["candidate_id"]

        self.assertEqual(chosen(seat("a-old"), seat("b-new")), "b-new")
        self.assertEqual(chosen(seat("a-old", generation="current"), seat("b-new", generation="legacy")), "b-new")
        # Quota pressure under the 80% line no longer outranks the label.
        self.assertEqual(chosen(seat("a-old", used=5), seat("b-new", used=50)), "b-new")
        # Declared resource rank and the 80% quota guard still decide first.
        self.assertEqual(chosen(seat("a-old"), seat("b-new", rank=2)), "a-old")
        self.assertEqual(chosen(seat("a-old"), seat("b-new", used=90)), "a-old")

    def test_packaged_grok_47_beats_an_equally_ranked_legacy_grok_45(self):
        now = production_registry_now("grok-4.7")

        def grok(model):
            c = candidate("grok:" + model, surface="grok", model=model, observed_at=now,
                          effective_effort="high")
            c["quota"]["observed_at"] = now
            return c

        steps = [{"id": "fix", "task": "t", "task_type": "CODE_FIX", "skills": ["explain"],
                  "depends_on": [], "writes": False},
                 {"id": "plan", "task": "t", "task_type": "PLAN_ARCHITECTURE", "skills": ["explain"],
                  "depends_on": [], "writes": False}]
        p = self.m.make_plan({"run_id": "grok-tie", "steps": steps}, self.catalog,
                             {"candidates": [grok("grok-4.7"), grok("grok-4.5")]}, now)
        self.assertEqual(p["status"], "ready")
        self.assertEqual([s["route"]["candidate_id"] for s in p["steps"]], ["grok:grok-4.7"] * 2)

    def test_equal_rank_prefers_the_current_generation(self):
        policy = self.task_fit_fixture(models=("old-model",))
        policy["profiles"]["PLAN_ARCHITECTURE"].append({"model": "new-model", "rank": 0, "basis": ["manufacturer"]})
        old = self.ranked_seat("a-old", "old-model", rank=1)
        new = self.ranked_seat("b-new", "new-model", rank=1)
        registry = fixture_registry([old, new])
        for model in registry["models"]:
            if model["id"] == "old-model":
                model["generation"] = "legacy"
        p = self.m.make_plan({"run_id": "tie", "steps": [self.typed("PLAN_ARCHITECTURE")], "budget": {}},
                             self.catalog, {"candidates": [old, new], "tools": [], "observed_at": NOW}, NOW,
                             registry, policy)
        self.assertEqual(p["steps"][0]["route"]["candidate_id"], "b-new")
        self.assertEqual(p["steps"][0]["selection"]["mode"], "ranked")

    def test_sync_task_ranking_help_and_typos_print_usage_and_write_nothing(self):
        import sync_task_ranking
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "SKILL.md"
            stale = ("x\n" + sync_task_ranking.BEGIN + " stale -->\n| old |\n" + sync_task_ranking.END + "\n").encode()
            skill.write_bytes(stale)
            with patch.object(sync_task_ranking, "SKILL", str(skill)):
                for argv, rc in ((["--help"], 0), (["-h"], 0), (["--chek"], 2)):
                    with self.subTest(argv=argv):
                        out, err = io.StringIO(), io.StringIO()
                        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                            self.assertEqual(sync_task_ranking.main(argv), rc)
                        self.assertIn("usage: sync_task_ranking.py", out.getvalue() + err.getvalue())
                        self.assertEqual(skill.read_bytes(), stale)
                # The same stale file is rewritten without an option, so the cases above could fail.
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(sync_task_ranking.main([]), 0)
                self.assertNotEqual(skill.read_bytes(), stale)

    def test_skill_ranking_table_is_generated_from_the_policy_within_the_body_budget(self):
        # D-127: SKILL.md carries the generated table; the JSON is the only source.
        import sync_task_ranking
        text = (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        body = text.split("\n---\n", 1)[1].splitlines()
        self.assertLessEqual(len(body), 400)
        raw = self.m.TASK_FIT_PATH.read_bytes()
        block, _, _ = sync_task_ranking.current_block(text)
        self.assertEqual(block, sync_task_ranking.render(self.m.load_task_fit_policy(), raw))
        rows = [line for line in block.splitlines() if line.startswith("| `")]
        self.assertEqual(len(rows), len(self.m.TASK_TYPE_MAP))
        for row in rows:
            with self.subTest(row=row[:40]):
                for withdrawn in ("gpt-6-sol", "gpt-6-luna", "gpt-5.6"):
                    self.assertNotIn(withdrawn, row)
                self.assertNotIn("gpt-6.1", row)
                # Astra runs at its D-101 xhigh pin unless Simon ranked another effort for that one type (D-150).
                task = re.match(r"\| `(\w+)`", row).group(1)
                for effort in re.findall(r"`gpt-6\.3-astra` @(\w+)", row):
                    self.assertIn(effort, self.m.OWNER_EFFORT_EXCEPTIONS.get((task, "gpt-6.3-astra"), {"xhigh"}))
                if re.search(r"\bgpt-", row):  # A model id; "chatgpt-asset-chats" (D-149) is a skill.
                    self.assertRegex(row, r"gpt-6\.(?:3-astra` @|2-sol`)")
        self.assertNotIn("shadow-only", text)
        self.assertNotIn("Advisory starting points", text)

    def test_packaged_task_ranking_is_active_and_malformed_entries_fail_cleanly(self):
        policy = self.m.load_task_fit_policy()
        self.assertEqual((policy["schema_version"], policy["status"]), (2, "active"))
        entry_cases = {"efforts": [["high"]], "basis": [["manufacturer"]], "rank": True}
        for field, value in entry_cases.items():
            with self.subTest(field=field):
                malformed = self.task_fit_fixture()
                malformed["profiles"]["PLAN_ARCHITECTURE"][0][field] = value
                with self.assertRaisesRegex(ValueError, "Invalid task-fit entry"):
                    self.m.validate_task_fit_policy(malformed)
        cases = [
            ("unknown basis", lambda p: p["profiles"]["PLAN_ARCHITECTURE"][0].update(basis=["nope"]), "entry"),
            ("withdrawn GPT", lambda p: p["profiles"]["PLAN_ARCHITECTURE"][0].update(model="gpt-6.1-sol"), "withdrawn"),
            ("sol off its pin", lambda p: p["profiles"].update(RESEARCH=[
                {"model": "gpt-6.3-astra", "rank": 0, "basis": ["D-131"], "efforts": ["high"]}]), "pinned"),
            ("sol outside its tasks", lambda p: p["profiles"].update(WRITING=[
                {"model": "gpt-6.1-sol", "rank": 0, "basis": ["D-130"], "efforts": ["xhigh"]}]), "withdrawn"),
            ("astra off its pin", lambda p: p["profiles"]["PLAN_ARCHITECTURE"][0].update(model="gpt-6.3-astra"), "pinned"),
            ("duplicate", lambda p: p["profiles"]["PLAN_ARCHITECTURE"].append(
                dict(p["profiles"]["PLAN_ARCHITECTURE"][0], rank=1)), "Duplicate"),
            ("tool on a text type", lambda p: p["profiles"].update(
                WRITING=[{"tool": "agy-prose", "rank": 0, "basis": ["D-126"]}]), "entry"),
            ("unknown tool", lambda p: p["profiles"].update(
                IMAGE_GENERATION=[{"tool": "paid-api", "rank": 0, "basis": ["D-121"]}]), "tool"),
            ("model on the GUI type", lambda p: p["profiles"].update(
                COMPUTER_USE=[{"model": "claude-opus-5-5", "rank": 0, "basis": ["D-28"]}]), "entry"),
            ("unknown GUI tool", lambda p: p["profiles"].update(
                COMPUTER_USE=[{"tool": "headed-browser", "rank": 0, "basis": ["D-129"]}]), "tool"),
            ("unknown type", lambda p: p["profiles"].update(NOPE=[]), "profiles"),
            ("fallback to a tool type", lambda p: p.update(
                fallback_task_types={"PLAN_ARCHITECTURE": "KOREAN_DOC"}), "fallback"),
            ("shadow envelope", lambda p: p.update(schema_version=1, status="shadow-only"), "envelope"),
        ]
        for name, change, message in cases:
            with self.subTest(case=name):
                malformed = self.task_fit_fixture()
                change(malformed)
                with self.assertRaisesRegex(ValueError, message):
                    self.m.validate_task_fit_policy(malformed)

    def test_coding_quality_floor_is_independent_of_requested_effort(self):
        for task_type, insufficient_tier, required_floor in (
            ("CODE_SIMPLE", 1, 2), ("CODE_COMPLEX", 2, 3),
        ):
            with self.subTest(task_type=task_type):
                blocked = self.plan([self.typed(task_type)],
                                    [candidate(quality_tier=insufficient_tier)])
                self.assertEqual(blocked["status"], "blocked")
                self.assertIn("QUALITY_FLOOR", str(blocked))
                eligible = self.plan([self.typed(task_type)],
                                     [candidate(quality_tier=required_floor,
                                                effective_effort="high" if task_type == "CODE_COMPLEX" else "low")])
                self.assertEqual(eligible["status"], "ready")
                self.assertEqual(eligible["steps"][0]["quality_floor"], required_floor)
                with self.assertRaises(ValueError):
                    self.plan([self.typed(task_type, quality_floor=insufficient_tier)])
        with self.assertRaises(ValueError):
            self.plan([step(quality_floor="2")])

    def test_claude_and_codex_share_task_quality_and_subscription_guards(self):
        profiles = (("PLAN_ARCHITECTURE", 2, "high"),
                    ("CODE_SIMPLE", 2, "low"),
                    ("CODE_COMPLEX", 3, "high"),
                    ("WRITING", 2, "high"))
        for surface in ("claude", "codex"):
            other = "codex" if surface == "claude" else "claude"
            for task_type, minimum_tier, effort in profiles:
                with self.subTest(surface=surface, task_type=task_type):
                    node = self.typed(task_type, surface=surface)
                    steps = [node]
                    candidates = [candidate("writer", surface=surface, quality_tier=minimum_tier,
                                            capabilities=["code", "reasoning", "writing"],
                                            effective_effort=effort)]
                    if task_type == "WRITING":
                        steps.append(step("review", surface=other, verify_of="read",
                                          depends_on=["read"]))
                        candidates.append(candidate("reviewer", surface=other,
                                                    capabilities=["reasoning", "research"]))
                    ready = self.plan(steps, candidates)
                    self.assertEqual(ready["status"], "ready")
                    self.assertEqual(ready["steps"][0]["route"]["requested_effort"], effort)
                    self.assertEqual(ready["steps"][0]["route"]["surface"], surface)
                    self.assertEqual(ready["budget"]["reserved_upper_usd"], 0)
                    if task_type == "WRITING":
                        self.assertEqual(ready["steps"][1]["route"]["surface"], other)
                    if task_type.startswith("CODE_"):
                        self.assertEqual(ready["steps"][0]["quality_floor"], minimum_tier)
                    weak = copy.deepcopy(candidates)
                    weak[0]["quality_tier"] = minimum_tier - 1
                    self.assertIn("QUALITY_FLOOR", str(self.plan(steps, weak)))
                    unsafe = copy.deepcopy(candidates)
                    unsafe[0]["billing"]["model_included"] = False
                    self.assertIn("MODEL_INCLUSION_UNVERIFIED", str(self.plan(steps, unsafe)))

    def test_writing_requires_writing_capability_not_generic_reasoning(self):
        node = self.typed("WRITING")
        reviewer = step("review", verify_of="read", depends_on=["read"])
        review_route = candidate("reviewer", surface="claude")
        blocked = self.plan([node, reviewer], [candidate(), review_route])
        self.assertEqual(blocked["status"], "blocked")
        self.assertIn("CAPABILITY_MISMATCH", str(blocked))
        eligible = candidate(capabilities=["writing", "reasoning"], effective_effort="high")
        routed = self.plan([node, reviewer], [eligible, review_route])
        self.assertEqual(routed["status"], "ready")
        self.assertEqual(routed["steps"][0]["route"]["requested_effort"], "high")

    def test_typed_writing_requires_independent_review_even_without_file_edits(self):
        writer = self.typed("WRITING", writes=False)
        writer_route = candidate("writer", surface="claude",
                                 capabilities=["writing", "reasoning"], effective_effort="high")
        without_review = self.plan([writer], [writer_route])
        self.assertEqual(without_review["status"], "blocked")
        self.assertIn("MISSING_REVIEW", without_review["steps"][0]["errors"])

        reviewer = step("review", verify_of="read", depends_on=["read"])
        consumer = step("consume", depends_on=["read"])
        same_vendor = candidate("same-vendor-reviewer", surface="claude",
                                capabilities=["reasoning", "research"])
        not_independent = self.plan([writer, reviewer], [writer_route, same_vendor])
        self.assertEqual(not_independent["status"], "blocked")
        self.assertIn("SAME_VENDOR_REVIEW", str(not_independent))
        independent = candidate("reviewer", surface="codex",
                                capabilities=["reasoning", "research"])
        reviewed = self.plan([writer, reviewer, consumer], [writer_route, independent])
        self.assertEqual(reviewed["status"], "ready")
        self.assertNotEqual(reviewed["steps"][0]["route"]["vendor"],
                            reviewed["steps"][1]["route"]["vendor"])
        written = self.events(reviewed, {"id": "read", "status": "done",
                                         "verified": True, "evidence": ["fixture output"]})
        self.assertEqual(self.m.ready_steps(reviewed, written, now=NOW), ["review"])
        approved = written + self.events(reviewed, {"id": "review", "status": "done",
                                                  "verified": True, "evidence": ["fixture review"]})
        self.assertEqual(self.m.ready_steps(reviewed, approved, now=NOW), ["consume"])

    def test_untyped_requests_remain_backward_compatible(self):
        node = step()
        self.assertEqual(self.m.compile_task_type(node), node)
        self.assertEqual(self.plan([node])["status"], "ready")

    def test_missing_account_identity_cannot_become_a_route(self):
        for value in (None, "", "  ", 123):
            c = candidate()
            c["billing"]["account_ref"] = value
            with self.subTest(value=value):
                p = self.plan([self.typed()], [c])
                self.assertEqual(p["status"], "blocked")
                self.assertIn("ACCOUNT_UNVERIFIED", str(p))

    def test_ancestry_is_validated_and_preserved_in_plan(self):
        request = {"run_id": "parent", "ancestor_skills": ["vibe", "simonk", "model-router"],
                   "steps": [self.typed()]}
        runtime = {"candidates": [candidate()]}
        p = self.m.make_plan(request, self.catalog, runtime, NOW, fixture_registry(runtime["candidates"]))
        self.assertEqual(p.get("ancestor_skills"), request["ancestor_skills"])
        p["ancestor_skills"].append("changed-output")
        self.assertNotIn("changed-output", request["ancestor_skills"])
        for invalid in (None, "simonk", [None], [""], ["  "], [{}]):
            request["ancestor_skills"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.m.make_plan(request, self.catalog, runtime, NOW, fixture_registry(runtime["candidates"]))

    def test_read_only_code_review_cannot_masquerade_as_a_writer(self):
        reviewer = self.typed("CODE_REVIEW", writes=True)
        checker = self.typed("CODE_REVIEW", id="check", verify_of="read", depends_on=["read"])
        with self.assertRaises(ValueError):
            self.plan([reviewer, checker], [candidate(), candidate("reviewer", surface="claude")])


class GrokCliGuardRegression(unittest.TestCase):
    """Synthetic transport only; no model or billing mutation."""

    def test_native_grok_transport_stays_on_operational_hold(self):
        import execute_grok_cli as grok
        import run_state
        with self.assertRaisesRegex(run_state.StateError, "GROK_CLI_OPERATIONAL_HOLD"):
            grok.GrokCli("C:/untrusted/grok.exe", "fixture")

    def setUp(self):
        import execute_grok_cli as grok
        import run_state
        import runtime_collect
        self.grok, self.run_state = grok, run_state
        self.tmp = tempfile.TemporaryDirectory(prefix="vibe-grok-offline-")
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        binary = root / "grok.exe"
        binary.write_bytes(b"fixture")
        sha = hashlib.sha256(binary.read_bytes()).hexdigest()
        profile = root / "profile"
        profile.mkdir()
        profile_ref = runtime_collect.opaque("grok", str(profile))
        account_ref = runtime_collect.opaque("grok", profile_ref, "fixture-account")
        binding = {"executable": str(binary), "executable_sha256": sha,
                   "cwd": str(root), "profile_path": str(profile),
                   "profile_ref": profile_ref, "account_ref": account_ref,
                   "prompt_path": str(root / "prompt.txt"),
                   "result_path": str(root / "result.jsonl"),
                   "content_path": str(root / "result.txt")}
        c = candidate("grok-cli", surface="grok", transport="cli", model="grok-test")
        c["billing"]["account_ref"] = account_ref
        c["quota"]["account_ref"] = account_ref
        node = step("opening", surface="grok", skills=[], software=[],
                    task="Provide an independent position", cli=binding)
        # Exercise source mechanics only; production planner keeps Grok CLI unavailable.
        with patch.object(grok.orchestrate, "GUARDED_EXECUTION_ADAPTERS",
                          grok.orchestrate.GUARDED_EXECUTION_ADAPTERS | {("grok", "cli")}):
            self.plan = grok.orchestrate.make_plan({"run_id": "grok-fixture", "steps": [node],
                "budget": {"max_attempts": 1}}, {}, {"candidates": [c], "tools": []},
                NOW, fixture_registry([c]))
        self.assertEqual(self.plan["status"], "ready", self.plan["errors"])
        self.store = run_state.Store(root / "state.sqlite3")
        self.store.initialize()
        self.store.register(self.plan, now=NOW)

        class FakeGrok:
            def __init__(self):
                self.executable, self.sha256 = str(binary), sha
                self.observed = {"account_verified": True, "account_ref": account_ref,
                    "profile_ref": profile_ref, "local_tool_config_empty": True,
                    "auth": {"logged_in": True},
                    "billing": {"mode": "subscription", "extra_usage_enabled": False,
                                "on_demand_cap": "0", "prepaid_balance": "0"},
                    "models": [{"model": "grok-test", "transport_efforts": ["low"]}]}
                self.trace, self.sends = [], []

            def check_binary(self):
                return None

            def auth(self, binding, env, now):
                return copy.deepcopy(self.observed)

            def send(self, argv, binding, env):
                self.sends.append((argv, env, Path(binding["prompt_path"]).read_text(encoding="utf-8")))
                return 0, b"\n".join(json.dumps(e).encode() for e in self.trace) + b"\n"

        self.cli = FakeGrok()
        self.adapter = grok.Adapter(self.store, self.cli, clock=lambda: NOW)
        self.cert = {"verified": True, "subscription_only": True,
            "binding_sha256": grok.binding_digest(self.plan, "opening"),
            "account_ref": account_ref, "profile_ref": profile_ref,
            "billing": copy.deepcopy(c["billing"]), "quota": copy.deepcopy(c["quota"]),
            "model": "grok-test", "effort": "low", "observed_at": NOW,
            "valid_until": "2026-09-23T10:10:00+00:00",
            "evidence": ["fixture account-bound subscription proof"]}
        session = grok.request_id(self.plan, "opening")
        self.cli.trace = [
            {"type": "system", "subtype": "init", "session_id": session,
             "apiKeySource": "oauth", "model": "grok-test"},
            {"type": "assistant", "session_id": session,
             "message": {"model": "grok-test", "content": [{"type": "text", "text": "Position"}],
                         "stop_reason": "end_turn"}},
            {"type": "result", "session_id": session, "subtype": "success",
             "is_error": False, "stop_reason": "end_turn", "result": "Position",
             "num_turns": 1, "usage": {"input_tokens": 8, "output_tokens": 2,
                                      "server_tool_use": {"web_search_requests": 0}},
             "modelUsage": {"grok-test": {"modelCalls": 1}}}]

    def test_one_send_private_prompt_and_lookup_only_reentry(self):
        result = self.adapter.dispatch(self.plan, "opening", self.cert)
        self.assertEqual(result["state"], "succeeded", result)
        self.assertIsNone(result["actual_usd"])
        self.assertFalse(result["verified"])
        argv, env, prompt = self.cli.sends[0]
        for flag in ("--prompt-file", "--no-auto-update", "--no-subagents", "MCPTool"):
            self.assertIn(flag, argv)
        self.assertNotIn("Provide an independent position", " ".join(argv))
        self.assertNotIn("XAI_API_KEY", env)
        self.assertIn("Provide an independent position", prompt)
        self.assertEqual(self.adapter.dispatch(self.plan, "opening", None)["state"], "succeeded")
        self.assertEqual(len(self.cli.sends), 1)

    def test_missing_cost_proof_and_changed_account_block_before_send(self):
        for change in ({"paid_credit_fallback_disabled": None},
                       {"model_included": False}, {"extra_usage_enabled": True}):
            bad = copy.deepcopy(self.cert)
            bad["billing"].update(change)
            with self.assertRaises(self.run_state.StateError):
                self.adapter.dispatch(self.plan, "opening", bad)
        self.cli.observed["account_ref"] = "changed"
        with self.assertRaises(self.run_state.StateError):
            self.adapter.dispatch(self.plan, "opening", self.cert)
        self.cli.observed["account_ref"] = self.cert["account_ref"]
        self.cli.observed["local_tool_config_empty"] = False
        with self.assertRaises(self.run_state.StateError):
            self.adapter.dispatch(self.plan, "opening", self.cert)
        self.assertEqual(self.cli.sends, [])

    def test_tool_wrong_model_and_api_key_trace_rejected(self):
        for mutate in (
            lambda t: t[1]["message"]["content"].append({"type": "tool_use", "name": "run_terminal_cmd"}),
            lambda t: t[1]["message"].update(model="other-model"),
            lambda t: t[0].update(apiKeySource="user"),
        ):
            trace = copy.deepcopy(self.cli.trace)
            mutate(trace)
            raw = b"\n".join(json.dumps(e).encode() for e in trace) + b"\n"
            with self.assertRaises(self.run_state.StateError):
                self.grok.parse_result(raw, self.grok.request_id(self.plan, "opening"),
                                       "grok-test")

    def test_ambiguous_tool_trace_remains_uncertain_without_second_send(self):
        self.cli.trace[1]["message"]["content"].append(
            {"type": "tool_use", "name": "run_terminal_cmd"})
        first = self.adapter.dispatch(self.plan, "opening", self.cert)
        self.assertEqual(first["state"], "uncertain")
        again = self.adapter.dispatch(self.plan, "opening", None)
        self.assertEqual(again["dispatch_id"], first["dispatch_id"])
        self.assertEqual(again["state"], "uncertain")
        self.assertEqual(len(self.cli.sends), 1)

    def test_preexisting_lookalike_trace_without_capture_receipt_is_not_accepted(self):
        self.store.claim(self.plan["run_id"], "opening",
                         self.grok.request_id(self.plan, "opening"),
                         self.plan["plan_digest"], now=NOW)
        path = Path(self.plan["steps"][0]["cli"]["result_path"])
        path.write_bytes(b"\n".join(json.dumps(e).encode() for e in self.cli.trace) + b"\n")
        result = self.adapter.reconcile(self.plan, "opening")
        self.assertEqual(result["state"], "uncertain")
        self.assertEqual(self.cli.sends, [])


class TddGuardRegression(unittest.TestCase):
    def test_nested_python_tests_are_tests_without_weakening_source_gate(self):
        source_guard = SCRIPT.parents[3] / "skills-src/simon-tdd/scripts/tdd-guard-check.sh"
        bundle_guard = SCRIPT.parents[4] / "SimonKStack/skills/simon-tdd/scripts/tdd-guard-check.sh"
        guard = source_guard if source_guard.is_file() else bundle_guard
        self.assertTrue(guard.is_file(), "TDD guard must be present in source or candidate")
        bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else "bash"
        source = guard.read_text(encoding="utf-8").replace("\r", "")
        fixtures = (
            ("pkg/tool.py\npkg/test_tool.py", 0),
            ("pkg/test_tool.py", 0),
            ("test_tool.py", 0),
            ("pkg/tool.py", 1),
            ("pkg/tool.py\npkg/test_unrelated.py", 1),
        )
        for staged, expected in fixtures:
            with self.subTest(staged=staged):
                env = dict(os.environ, VIBE_GUARD_STAGED=staged)
                result = subprocess.run(
                    [bash, "-s"], input="git() { printf '%s\\n' \"$VIBE_GUARD_STAGED\"; }\n" + source,
                    text=True, encoding="utf-8", capture_output=True, env=env, timeout=15,
                )
                self.assertEqual(result.returncode, expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
