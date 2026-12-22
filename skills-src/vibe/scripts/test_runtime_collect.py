"""Metadata collection never becomes authorization or a generation request."""
import copy
import importlib.util
import contextlib
import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from unittest import mock
from pathlib import Path

SCRIPT = Path(__file__).with_name("runtime_collect.py")
NOW = "2026-09-23T13:00:00+00:00"


def codex_raw():
    return {"initialize": {"codexHome": "/fixture/profile"},
            "account": {"account": {"type": "chatgpt", "planType": "pro", "email": "fixture@example.invalid"}},
            "models": {"data": [{"id": "gpt-6-sol", "model": "gpt-6-sol",
                                   "supportedReasoningEfforts": [{"reasoningEffort": "low"},
                                                                 {"reasoningEffort": "ultra"}]}]},
            "limits": {"rateLimits": {"limitId": "codex", "primary": {"usedPercent": 52,
                                       "windowDurationMins": 10080, "resetsAt": 1790400000},
                                      "credits": {"hasCredits": False, "unlimited": False, "balance": "0"},
                                      "spendControlReached": False}}}


def grok_raw():
    return {"subscriptionTier": "SuperGrokHeavy", "accountId": "fixture-account",
            "billing": {"creditUsagePercent": 100, "currentPeriod": {"type": "WEEKLY",
                          "end": "2026-09-26T14:12:19Z"}, "onDemandCap": "0", "onDemandUsed": "0",
                        "prepaidBalance": "0"}}


GROK_MODEL_LIST = """Default model: grok-4.6
Available models:
  - grok-4.7
  - grok-4.7-build-fast
  * grok-4.6 (default)
"""

# Shape printed by grok 1.0.46 `--no-auto-update models` on 2026-10-02.
GROK_1046_MODEL_LIST = """You are logged in with grok.com.

Default model: grok-4.7

Available models:
  * grok-4.7 (default)
  - grok-4.7-build-fast
  - grok-4.6
  - grok-4.5
"""


def agy_raw():
    return {"status": "SUCCESS", "num_turns": 0,
            "usage": {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0,
                      "cache_read_tokens": 0, "total_tokens": 0},
            "command": {"name": "usage", "data": {"groups": [
                {"name": "Gemini Models", "buckets": [{"id": "gemini-weekly", "window": "weekly",
                    "remaining_fraction": 0.75, "reset_time": "2026-09-26T00:48:24Z"}]},
                {"name": "Claude and GPT models", "buckets": [{"id": "3p-weekly", "window": "weekly",
                    "remaining_fraction": 0.9, "reset_time": "2026-09-26T00:48:24Z"}]}]}}}


class RuntimeCollectionTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Runtime collector is not implemented")
        spec = importlib.util.spec_from_file_location("runtime_collect", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def parse(self, surface, raw):
        return self.m.normalize(surface, raw, NOW, "fixture-profile")

    def collect_agy(self, *outputs):
        with mock.patch.object(self.m, "resolve_command", return_value=["fixture"]), \
             mock.patch.object(self.m, "run_text", side_effect=list(outputs)) as run:
            result = self.m.collect_all(["antigravity"], now=NOW)
        return result["observations"][0], [c.args[0] for c in run.call_args_list]

    def test_codex_observations_preserve_efforts_but_do_not_authorize(self):
        out = self.parse("codex", codex_raw())
        self.assertEqual(out["models"][0]["transport_efforts"], ["low", "ultra"])
        self.assertEqual(out["quota_windows"][0]["used_pct"], 52)
        self.assertEqual(out["billing"]["credits"]["balance"], "0")
        self.assertIsNone(out["billing"]["extra_usage_enabled"])
        self.assertFalse(out["billing"]["verified"])
        self.assertFalse(out["generation_verified"])
        self.assertTrue(out["account_verified"])

    def test_raw_identity_and_unknown_fields_never_escape(self):
        raw = codex_raw()
        raw["token"] = "never-copy-this-secret"
        raw["account"]["account"]["token"] = "never-copy-this-secret"
        text = json.dumps(self.parse("codex", raw))
        for value in ("never-copy-this-secret", "fixture@example.invalid", "/fixture/profile"):
            self.assertNotIn(value, text)

    def test_same_profile_is_not_same_account(self):
        one = self.parse("codex", codex_raw())
        changed = codex_raw()
        changed["account"]["account"]["email"] = "second@example.invalid"
        two = self.parse("codex", changed)
        self.assertNotEqual(one["account_ref"], two["account_ref"])
        self.assertEqual(one["profile_ref"], two["profile_ref"])

    def test_missing_identity_is_not_verified(self):
        raw = codex_raw()
        del raw["account"]["account"]["email"]
        out = self.parse("codex", raw)
        self.assertIsNone(out["account_ref"])
        self.assertFalse(out["account_verified"])

    def test_codex_named_buckets_are_not_conflated_or_double_counted(self):
        raw = codex_raw()
        raw["limits"]["rateLimitsByLimitId"] = {
            "codex": copy.deepcopy(raw["limits"]["rateLimits"]),
            "premium": {"primary": {"usedPercent": 100, "windowDurationMins": 300}}}
        windows = self.parse("codex", raw)["quota_windows"]
        self.assertEqual(len(windows), 2)
        self.assertEqual({w["bucket"]: w["used_pct"] for w in windows}, {"codex": 52, "premium": 100})

    def test_grok_missing_overage_flag_stays_unknown(self):
        out = self.parse("grok", grok_raw())
        self.assertEqual(out["quota_windows"][0]["used_pct"], 100)
        self.assertIsNone(out["billing"]["extra_usage_enabled"])
        self.assertEqual(out["billing"]["on_demand_cap"], "0")
        self.assertFalse(out["billing"]["verified"])

    def test_grok_official_outer_overage_flag_is_preserved_without_authorizing(self):
        # xAI's ACP billing response places onDemandEnabled beside config.
        for observed, expected in ((False, False), (True, True), (None, None),
                                   (0, None), ("false", None)):
            with self.subTest(observed=observed):
                raw = {"subscriptionTier": "SuperGrok Heavy",
                       "onDemandEnabled": observed,
                       "config": copy.deepcopy(grok_raw()["billing"])}
                # A stale/legacy nested value must not override the outer flag.
                raw["config"]["onDemandEnabled"] = not observed
                out = self.parse("grok", raw)
                self.assertIs(out["billing"]["extra_usage_enabled"], expected)
                self.assertFalse(out["billing"]["verified"])
                self.assertFalse(out["account_verified"])
                self.assertFalse(out["generation_verified"])

    def test_grok_conflicting_outer_overage_aliases_stay_unknown(self):
        raw = grok_raw()
        raw["onDemandEnabled"] = False
        raw["on_demand_enabled"] = True
        out = self.parse("grok", raw)
        self.assertIsNone(out["billing"]["extra_usage_enabled"])
        self.assertFalse(out["billing"]["verified"])

    def test_grok_conflicting_legacy_overage_aliases_stay_unknown(self):
        raw = grok_raw()
        raw["billing"]["onDemandEnabled"] = False
        raw["billing"]["on_demand_enabled"] = True
        out = self.parse("grok", raw)
        self.assertIsNone(out["billing"]["extra_usage_enabled"])
        self.assertFalse(out["billing"]["verified"])

    def test_grok_legacy_nested_overage_flag_remains_supported(self):
        raw = grok_raw()
        raw["billing"]["onDemandEnabled"] = False
        out = self.parse("grok", raw)
        self.assertIs(out["billing"]["extra_usage_enabled"], False)
        self.assertFalse(out["billing"]["verified"])

    def test_grok_cli_model_list_is_metadata_not_execution_authority(self):
        raw = grok_raw()
        raw["_grok_models_text"] = GROK_MODEL_LIST
        out = self.parse("grok", raw)
        self.assertEqual({entry["model"] for entry in out["models"]},
                         {"grok-4.7", "grok-4.7-build-fast", "grok-4.6"})
        self.assertTrue(all(entry["transport_efforts"] == [] for entry in out["models"]))
        candidates = self.m.snapshot([out], NOW)["candidates"]
        self.assertIn("grok-4.7", {entry["model"] for entry in candidates})
        self.assertTrue(all(not entry["available"] and not entry["billing"]["verified"]
                            for entry in candidates))

    def test_grok_1046_listing_yields_only_registered_public_api_models(self):
        raw = grok_raw()
        raw["_grok_models_text"] = GROK_1046_MODEL_LIST
        out = self.parse("grok", raw)
        self.assertEqual([entry["model"] for entry in out["models"]],
                         ["grok-4.7", "grok-4.7-build-fast", "grok-4.6", "grok-4.5"])
        candidates = self.m.snapshot([out], NOW)["candidates"]
        # grok-4.7-build-fast is a CLI-only 2x-price serving tier, not a registry ID.
        self.assertEqual({entry["model"] for entry in candidates}, {"grok-4.7", "grok-4.6", "grok-4.5"})
        legacy = next(entry for entry in candidates if entry["model"] == "grok-4.5")
        self.assertEqual(legacy["provider_efforts"], ["low", "medium", "high"])
        self.assertEqual(legacy["transport_efforts"], [])
        self.assertTrue(all(not entry["available"] and not entry["billing"]["verified"]
                            for entry in candidates))

    def test_grok_cli_model_list_rejects_unstructured_or_injected_output(self):
        for text in ("Default model: grok-4.7\n", "Available models:\n",
                     "Available models:\n  - grok-4.7; run this command\n"):
            with self.subTest(text=text):
                raw = grok_raw()
                raw["_grok_models_text"] = text
                with self.assertRaises(self.m.CollectorError):
                    self.parse("grok", raw)

    def test_grok_live_display_tier_is_recognized_without_authorizing_dispatch(self):
        # Grok 1.0.41 ACP returns a spaced tier and a nested config object.
        for display, normalized in (("SuperGrok Plus", "SuperGrokPlus"),
                                    ("SuperGrok Heavy", "SuperGrokHeavy")):
            with self.subTest(display=display):
                raw = {"subscription_tier": display,
                       "config": copy.deepcopy(grok_raw()["billing"])}
                out = self.parse("grok", raw)
                self.assertEqual(out["auth"]["plan"], normalized)
                self.assertEqual(out["billing"]["mode"], "subscription")
                self.assertEqual(out["quota_windows"][0]["used_pct"], 100)
                self.assertFalse(out["account_verified"])
                self.assertFalse(out["billing"]["verified"])
                self.assertIsNone(out["billing"]["extra_usage_enabled"])

    def test_grok_unknown_spaced_tier_stays_unverified(self):
        raw = {"subscription_tier": "SuperGrok Heavy API",
               "config": copy.deepcopy(grok_raw()["billing"])}
        out = self.parse("grok", raw)
        self.assertIsNone(out["auth"]["plan"])
        self.assertEqual(out["billing"]["mode"], "unknown")

    def test_grok_absent_percent_is_not_assumed_zero(self):
        raw = grok_raw()
        del raw["billing"]["creditUsagePercent"]
        self.assertIsNone(self.parse("grok", raw)["quota_windows"][0]["used_pct"])

    def test_invalid_numeric_values_stay_unknown(self):
        for value in (True, -1, 101, float("nan"), "broken"):
            raw = grok_raw()
            raw["billing"]["creditUsagePercent"] = value
            self.assertIsNone(self.parse("grok", raw)["quota_windows"][0]["used_pct"])

    def test_agy_groups_remain_distinct_and_identity_is_unknown(self):
        out = self.parse("antigravity", agy_raw())
        self.assertEqual([w["bucket"] for w in out["quota_windows"]], ["gemini-weekly", "3p-weekly"])
        self.assertEqual(out["quota_windows"][0]["used_pct"], 25)
        self.assertIsNone(out["account_ref"])
        self.assertFalse(out["billing"]["verified"])

    def test_agy_requires_zero_turns_all_zero_tokens_and_usage_command(self):
        variants = []
        for key, value in (("num_turns", 1), ("num_turns", False), ("status", "FAILED")):
            raw = agy_raw()
            raw[key] = value
            variants.append(raw)
        for value in (1, None, "0", False):
            raw = agy_raw()
            raw["usage"]["total_tokens"] = value
            variants.append(raw)
        raw = agy_raw()
        raw["command"]["name"] = "prompt"
        variants.append(raw)
        for raw in variants:
            with self.subTest(raw=raw), self.assertRaises(self.m.CollectorError):
                self.parse("antigravity", raw)

    def test_claude_subscription_does_not_prove_free_fable(self):
        out = self.parse("claude", {"loggedIn": True, "authMethod": "claude.ai",
                                   "apiProvider": "firstParty", "subscriptionType": "max",
                                   "email": "fixture@example.invalid"})
        self.assertTrue(out["account_verified"])
        self.assertEqual(out["billing"]["mode"], "subscription")
        self.assertEqual(out["quota_windows"], [])
        self.assertEqual(out["models"], [])
        self.assertFalse(out["billing"]["verified"])

    def test_expired_quota_does_not_gain_freshness_by_collection(self):
        raw = grok_raw()
        raw["billing"]["currentPeriod"]["end"] = "2026-09-22T00:00:00Z"
        w = self.parse("grok", raw)["quota_windows"][0]
        self.assertIsNone(w["used_pct"])
        self.assertEqual(w["state"], "reset-unobserved")

    def test_snapshot_is_consumable_by_planner_but_not_execution_proof(self):
        snapshot = self.m.snapshot([self.parse("codex", codex_raw())], NOW)
        self.assertEqual(snapshot["observed_at"], NOW)
        self.assertEqual(len(snapshot["candidates"]), 1)
        c = snapshot["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIsNone(c["effective_effort"])
        self.assertEqual(c["billing"]["account_ref"], snapshot["observations"][0]["account_ref"])
        self.assertNotIn("ultra", c["provider_efforts"])

    def test_snapshot_offers_codex_image_gen_under_the_usage_gate(self):
        # Hub D-121: a ChatGPT-login Codex observation becomes a planner image tool.
        import orchestrate
        snapshot = self.m.snapshot([self.parse("codex", codex_raw())], NOW)
        self.assertEqual(len(snapshot["image_tools"]), 1)
        tool = snapshot["image_tools"][0]
        self.assertEqual((tool["transport"], tool["tool_ref"], tool["quota"]["used_pct"]),
                         ("codex-image", "image_gen", 52))
        self.assertEqual(tool["billing"]["account_ref"], snapshot["observations"][0]["account_ref"])
        self.assertEqual(orchestrate.assess_image_tool(tool, {}, {}, NOW), [])
        plan = orchestrate.make_plan({"run_id": "image-fixture", "steps": [{
            "id": "draw", "task_type": "IMAGE_GENERATION", "task": "Draw a circle",
            "image_tool": "codex-image",  # D-149: the Codex lane only when it is named.
            "skills": [], "depends_on": [], "writes": False}]}, {}, snapshot, NOW)
        self.assertEqual(plan["status"], "ready", plan["steps"][0]["errors"])
        self.assertEqual(plan["steps"][0]["handoff"]["kind"], "codex-image")
        over = codex_raw()
        over["limits"]["rateLimits"]["primary"]["usedPercent"] = 90
        tool = self.m.snapshot([self.parse("codex", over)], NOW)["image_tools"][0]
        self.assertIn("IMAGE_QUOTA_UNVERIFIED", orchestrate.assess_image_tool(tool, {}, {}, NOW))
        # One unmeasured codex window makes the whole usage unknown (PR #197 review).
        partial = codex_raw()
        partial["limits"]["rateLimits"]["secondary"] = {"usedPercent": None,
                                                        "windowDurationMins": 300}
        tool = self.m.snapshot([self.parse("codex", partial)], NOW)["image_tools"][0]
        self.assertIsNone(tool["quota"]["used_pct"])
        self.assertIn("IMAGE_QUOTA_UNVERIFIED", orchestrate.assess_image_tool(tool, {}, {}, NOW))

    def test_no_codex_image_tool_without_a_verified_chatgpt_login(self):
        api_key = codex_raw()
        api_key["account"] = {"account": {"type": "apiKey"}}
        no_usage = codex_raw()
        no_usage["limits"] = {"rateLimitsByLimitId": {}}
        observations = [self.parse("codex", api_key), self.parse("codex", no_usage),
                        self.parse("grok", grok_raw()),
                        {"surface": "codex", "observed_at": NOW, "state": "error"}]
        for observation in observations:
            with self.subTest(observation=observation.get("auth")):
                self.assertIsNone(self.m.codex_image_tool(observation))
        self.assertEqual(self.m.snapshot(observations, NOW)["image_tools"], [])

    def test_error_report_never_echoes_raw_exception(self):
        class Broken:
            def collect(self, surface):
                raise OSError("sensitive-token-value")
        result = self.m.collect_all(["codex"], backend=Broken(), now=NOW)
        self.assertEqual(result["observations"][0]["state"], "error")
        self.assertNotIn("sensitive-token-value", json.dumps(result))

    def test_rpc_rejects_generation_or_mutation_before_writing(self):
        with self.m.Rpc([sys.executable, "-c", "import time; time.sleep(3)"], timeout=1) as rpc:
            for method in ("turn/start", "session/prompt", "account/login/start", "thread/start"):
                with self.subTest(method=method), self.assertRaises(self.m.CollectorError):
                    rpc.request(method, {})

    def test_real_rpc_correlates_ids_and_ignores_notifications(self):
        program = ('import sys,json\n'
                   'for line in sys.stdin:\n'
                   ' m=json.loads(line)\n'
                   ' if m.get("method")=="initialize":\n'
                   '  print(json.dumps({"id":99,"result":{"wrong":True}}),flush=True)\n'
                   '  print(json.dumps({"id":m["id"],"result":{"protocolVersion":1}}),flush=True)\n'
                   ' elif m.get("method")=="_x.ai/billing":\n'
                   '  print(json.dumps({"method":"ignored","params":{"secret":"do-not-print"}}),flush=True)\n'
                   '  print(json.dumps({"id":m["id"],"result":{"ok":True}}),flush=True)\n')
        with self.m.Rpc([sys.executable, "-u", "-c", program], timeout=2) as rpc:
            self.assertEqual(rpc.request("initialize", {}), {"protocolVersion": 1})
            self.assertEqual(rpc.request("_x.ai/billing", {}), {"ok": True})
        self.assertIsNotNone(rpc.process.poll())

    def test_orphaned_grandchild_cannot_hold_stdout_cleanup_open(self):
        program = ('import subprocess,sys,json\n'
                   'm=json.loads(sys.stdin.readline())\n'
                   'subprocess.Popen([sys.executable,"-c","import time; time.sleep(4)"],stdout=sys.stdout)\n'
                   'print(json.dumps({"id":m["id"],"result":{}}),flush=True)\n')
        started = time.monotonic()
        # Fresh packaged files can make Windows child startup exceed 300 ms.
        with self.m.Rpc([sys.executable, "-u", "-c", program], timeout=2) as rpc:
            rpc.request("initialize", {})
            rpc.process.wait(timeout=1)
        self.assertLess(time.monotonic() - started, 3.5)
        self.assertFalse(rpc.reader.is_alive())

    def test_unexpected_server_request_does_not_echo_large_id(self):
        program = ('import sys,json,time\n'
                   'sys.stdin.readline()\n'
                   'print(json.dumps({"id":"x"*70000,"method":"fs/read","params":{}}),flush=True)\n'
                   'time.sleep(4)\n')
        started = time.monotonic()
        with self.assertRaises(self.m.CollectorError) as ctx:
            with self.m.Rpc([sys.executable, "-u", "-c", program], timeout=2) as rpc:
                rpc.request("initialize", {})
        self.assertEqual(ctx.exception.code, "server-request-forbidden")
        self.assertLess(time.monotonic() - started, 3.5)

    def test_child_environment_uses_allowlist_not_secret_denylist(self):
        env = self.m.child_env({"PATH": "safe-path", "HOME": "/fixture", "CODEX_HOME": "/fixture/codex",
                               "GROK_AUTH_PROVIDER_COMMAND": "must-not-run", "NODE_OPTIONS": "--require bad",
                               "NEW_PROVIDER_SECRET": "secret", "OPENAI_API_KEY": "secret"}, "codex")
        self.assertEqual(env["CODEX_HOME"], "/fixture/codex")
        self.assertEqual(env["PATH"], "safe-path")
        self.assertFalse(any(k in env for k in ("GROK_AUTH_PROVIDER_COMMAND", "NODE_OPTIONS", "NEW_PROVIDER_SECRET", "OPENAI_API_KEY")))

    def test_agy_child_environment_disables_the_auto_updater_with_true(self):
        # agy honours only "true"; "1" is ignored and runs its background updater (2026-10-12).
        env = self.m.child_env({"PATH": "p", "GEMINI_API_KEY": "secret", "GOOGLE_API_KEY": "secret"},
                               "antigravity")
        self.assertEqual(env["AGY_CLI_DISABLE_AUTO_UPDATE"], "true")
        self.assertFalse({"GEMINI_API_KEY", "GOOGLE_API_KEY"} & set(env))

    def agy_prose_raw(self, family=0.95, gemini=0.8, family_bucket=True):
        raw = agy_raw()
        raw["_agy_models"] = ["gemini-4-neon-medium", "gemini-4-carbon-high", "gemini-helium-medium",
                             "gemini-4-neon-xhigh"]
        groups = raw["command"]["data"]["groups"]
        groups[0]["buckets"] = [{"id": "gemini-weekly", "window": "weekly", "remaining_fraction": gemini,
                                 "reset_time": "2026-09-26T00:48:24Z"},
                                {"id": "gemini-5h", "window": "5h", "remaining_fraction": gemini,
                                 "reset_time": "2026-09-26T00:48:24Z"}]
        if family_bucket:
            groups.append({"name": "Gemini 4 Carbon", "buckets": [
                {"id": "gemini-carbon-wtu-weekly", "window": "weekly", "remaining_fraction": family,
                 "reset_time": "2026-09-26T00:48:24Z"}]})
        return raw

    def test_d133_retired_argon_window_does_not_block_other_families(self):
        # An agy install that still reports the separate Argon window (D-126 shape) must not make
        # Neon unknown: the window is a known, inapplicable family (Codex review, PR #217).
        raw = self.agy_prose_raw(family_bucket=False)
        raw["_agy_models"] = ["gemini-4-neon-medium", "gemini-helium-medium"]
        raw["command"]["data"]["groups"].append({"name": "Gemini 4 Argon", "buckets": [
            {"id": "gemini-argon-wtu-weekly", "window": "weekly", "remaining_fraction": 0.1,
             "reset_time": "2026-09-26T00:48:24Z"}]})
        obs = self.parse("antigravity", raw)
        self.assertIn("gemini-argon-wtu-weekly", [w["bucket"] for w in obs["quota_windows"]])
        tool = self.m.agy_prose_tool(obs, "gemini-4-neon-medium")
        self.assertAlmostEqual(tool["quota"]["used_pct"], 20, places=3)
        self.assertEqual(tool["quota"]["bucket"], "gemini-5h,gemini-weekly")
        import agy_lanes
        self.assertFalse(agy_lanes.unknown_bucket("gemini-argon-wtu-weekly"))
        self.assertFalse(agy_lanes.applicable_bucket("gemini-argon-wtu-weekly", "gemini-4-neon-medium"))
        self.assertTrue(agy_lanes.unknown_bucket("gemini-new-pool"))

    def test_d131_other_family_and_unknown_window_cannot_open_a_lane(self):
        raw = self.agy_prose_raw()
        obs = self.parse("antigravity", raw)
        # Positive control: with the shared Gemini windows both lanes open.
        for slug in ("gemini-4-neon-medium", "gemini-helium-medium"):
            self.assertEqual(self.m.agy_prose_tool(obs, slug)["tool_ref"], slug)
        obs["quota_windows"] = [w for w in obs["quota_windows"] if "carbon" in w["bucket"]]
        self.assertIsNone(self.m.agy_prose_tool(obs, "gemini-4-neon-medium"))
        self.assertIsNone(self.m.agy_prose_tool(obs, "gemini-helium-medium"))
        # D-150: a slug the catalog lists but no lane uses (Neon xhigh) never becomes a tool.
        self.assertIsNone(self.m.agy_prose_tool(self.parse("antigravity", raw), "gemini-4-neon-xhigh"))
        obs = self.parse("antigravity", raw)
        self.assertIsNone(self.m.agy_prose_tool(dict(obs, agy_model_slugs=[])))
        obs["quota_windows"].append({"bucket": "gemini-new-pool", "used_pct": None})
        self.assertIsNone(self.m.agy_prose_tool(obs)["quota"]["used_pct"])

    def test_agy_prose_tool_uses_the_family_bucket_and_the_usage_gate_fields(self):
        # D-126: Pro plans reported a separate family bucket (Argon then, Carbon since D-133); it is the usage.
        tool = self.m.agy_prose_tool(self.parse("antigravity", self.agy_prose_raw(family=0.95, gemini=0.2)), "gemini-4-carbon-high")
        self.assertEqual(tool["id"], "agy:gemini-4-carbon-high")
        self.assertEqual((tool["surface"], tool["transport"], tool["tool_ref"]),
                         ("antigravity", "agy-prose", "gemini-4-carbon-high"))
        self.assertAlmostEqual(tool["quota"]["used_pct"], 80, places=3)
        self.assertEqual(tool["quota"]["bucket"], "gemini-5h,gemini-carbon-wtu-weekly,gemini-weekly")
        self.assertEqual(tool["billing"]["auth_method"], "google-account")
        self.assertTrue(tool["billing"]["api_fallback_disabled"])
        self.assertEqual(tool["billing"]["account_ref"], tool["quota"]["account_ref"])
        # Plans that fold the family into the shared Gemini bucket count the gemini-* windows.
        ultra = self.m.agy_prose_tool(self.parse("antigravity", self.agy_prose_raw(gemini=0.6, family_bucket=False)))
        self.assertAlmostEqual(ultra["quota"]["used_pct"], 40, places=3)
        self.assertEqual(ultra["quota"]["bucket"], "gemini-5h,gemini-weekly")
        # The snapshot carries it for the planner.
        snap = self.m.snapshot([self.parse("antigravity", self.agy_prose_raw())], NOW,
                               {"models": [], "sources": {}})
        # D-150: both prose lanes the catalog lists become tools; Carbon medium is not in this catalog.
        self.assertEqual([t["id"] for t in snap["prose_tools"]], ["agy:gemini-4-neon-medium"])

    def test_agy_prose_tool_needs_zero_token_usage_and_measured_windows(self):
        raw = self.agy_prose_raw()
        raw["command"]["data"]["groups"][-1]["buckets"][0]["remaining_fraction"] = None
        unknown = self.m.agy_prose_tool(self.parse("antigravity", raw), "gemini-4-carbon-high")
        self.assertIsNone(unknown["quota"]["used_pct"])  # The planner and the runner refuse None.
        for broken in ({"surface": "codex"}, {"state": "error"}, {"collection": {"zero_token_verified": None}},
                       {"profile_ref": None}, {"quota_windows": []}):
            with self.subTest(broken=broken):
                obs = self.parse("antigravity", self.agy_prose_raw())
                obs.update(broken)
                self.assertIsNone(self.m.agy_prose_tool(obs))
        self.assertIsNone(self.m.agy_prose_tool(self.parse("codex", codex_raw())))

    def test_codex_preserves_nonprimary_billing_facts(self):
        raw = codex_raw()
        raw["limits"]["rateLimitsByLimitId"] = {"premium": {"credits": {"hasCredits": True,
            "unlimited": False, "balance": "5"}, "spendControlReached": True}}
        billing = self.parse("codex", raw)["billing"]["buckets"]
        self.assertEqual(billing["premium"]["credits"]["balance"], "5")
        self.assertTrue(billing["premium"]["spend_control_reached"])

    def test_codex_rejects_unrepresentable_billing_buckets(self):
        # Silently dropping a paid bucket can make a clear legacy bucket look safe.
        for buckets in (
            {"premium/credits": {"credits": {"hasCredits": True,
                "unlimited": False, "balance": "5"}}},
            {"premium": "malformed"},
            ["malformed"],
        ):
            with self.subTest(buckets=buckets):
                raw = codex_raw()
                raw["limits"]["rateLimitsByLimitId"] = buckets
                with self.assertRaisesRegex(self.m.CollectorError, "billing-shape-unknown"):
                    self.parse("codex", raw)

    def test_codex_conflicting_balance_aliases_do_not_appear_zero(self):
        raw = codex_raw()
        raw["limits"]["rateLimits"]["credits"]["balance"] = {"val": "0", "value": "5"}
        out = self.parse("codex", raw)
        self.assertIsNone(out["billing"]["credits"]["balance"])
        self.assertEqual(self.m.amount({"val": "0", "value": "0.00"}), "0")

    def test_codex_backend_uses_same_connection_and_detects_account_change(self):
        parent = self
        class FakeRpc:
            methods = []
            reads = 0
            def __init__(self, argv, **kwargs):
                parent.assertEqual(argv[-2:], ["app-server", "--stdio"])
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                pass
            def send(self, message):
                parent.assertEqual(message["method"], "initialized")
            def request(self, method, params):
                self.methods.append(method)
                if method == "initialize":
                    return {"codexHome": str(Path.home() / ".codex")}
                if method == "account/read":
                    parent.assertIs(params["refreshToken"], False)
                    self.reads += 1
                    return {"account": {"type": "chatgpt", "email": str(self.reads) + "@example.invalid"}}
                return {}
        with mock.patch.object(self.m, "resolve_command", return_value=["fixture"]), \
             mock.patch.object(self.m, "Rpc", FakeRpc), \
             mock.patch.dict(os.environ, {"USERPROFILE": str(Path.home()), "HOME": str(Path.home())}, clear=True):
            result = self.m.collect_all(["codex"], now=NOW)
        self.assertEqual(result["observations"][0]["error_code"], "account-changed")
        self.assertEqual(FakeRpc.methods.count("account/read"), 2)

    def test_grok_fallback_only_on_method_not_found(self):
        parent = self
        for error in (-32601, -32000):
            methods = []
            class FakeRpc:
                def __init__(self, argv, **kwargs):
                    parent.assertEqual(argv[-3:], ["agent", "--no-leader", "stdio"])
                def __enter__(self):
                    return self
                def __exit__(self, *exc):
                    pass
                def request(self, method, params):
                    methods.append(method)
                    if method == "initialize":
                        return {"protocolVersion": 1}
                    if method == "_x.ai/billing":
                        raise parent.m.CollectorError("rpc-error", error)
                    return grok_raw()
            with self.subTest(error=error), mock.patch.object(self.m, "resolve_command", return_value=["fixture"]), \
                 mock.patch.object(self.m, "Rpc", FakeRpc), \
                 mock.patch.object(self.m, "run_text", return_value=(GROK_MODEL_LIST, 0)):
                result = self.m.collect_all(["grok"], now=NOW)
                self.assertEqual("x.ai/billing" in methods, error == -32601)
                self.assertEqual(result["observations"][0]["state"], "ok" if error == -32601 else "error")

    def test_grok_backend_reads_model_catalog_without_prompt_and_fails_closed(self):
        class FakeRpc:
            def __init__(self, argv, **kwargs):
                self.argv = argv
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                pass
            def request(self, method, params):
                if method == "initialize":
                    return {"protocolVersion": 1}
                return grok_raw()
        for rc, state in ((0, "ok"), (1, "error")):
            with self.subTest(rc=rc), mock.patch.object(self.m, "resolve_command", return_value=["fixture"]), \
                 mock.patch.object(self.m, "Rpc", FakeRpc), \
                 mock.patch.object(self.m, "run_text", return_value=(GROK_MODEL_LIST, rc)) as run:
                result = self.m.collect_all(["grok"], now=NOW)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0], ["fixture", "--no-auto-update", "models"])
            self.assertEqual(result["observations"][0]["state"], state)

    USAGE_HELP = ("Usage: agy.exe usage [flags]\n\nShow account quota usage\n", 0)

    def test_agy_usage_is_read_with_its_own_subcommand_never_a_prompt(self):
        # D-152: agy 1.6.1 measured 2026-12-20: `agy usage --json` answers with conversation_id "",
        # num_turns 0 and zero tokens; no version list and no prompt argument.
        observed, calls = self.collect_agy(self.USAGE_HELP, (json.dumps(agy_raw()), 0),
                                           ("gemini-4-neon-medium\tNeon", 0))
        self.assertEqual(observed["state"], "ok")
        self.assertTrue(observed["collection"]["zero_token_verified"])
        self.assertFalse(observed["generation_verified"])
        self.assertFalse(observed["billing"]["verified"])
        self.assertEqual(calls, [["fixture", "usage", "--help"], ["fixture", "usage", "--json"],
                                 ["fixture", "models"]])
        self.assertFalse(any("-p" in c or "--print" in c or "/usage" in c for c in calls))

    def test_agy_help_check_reads_stderr_where_agy_prints_its_help(self):
        # agy 1.6.1 writes `usage --help` to stderr (measured 2026-12-20); stdout alone is empty.
        with mock.patch.object(self.m, "resolve_command", return_value=["fixture"]), \
             mock.patch.object(self.m, "run_text", side_effect=[self.USAGE_HELP, ("[]", 0)]) as run:
            self.m.collect_all(["antigravity"], now=NOW)
        self.assertIs(run.call_args_list[0].kwargs.get("merge_stderr"), True)
        self.assertFalse(run.call_args_list[1].kwargs.get("merge_stderr", False))
        script = "import sys; sys.stderr.write('Usage: agy usage [flags]')"
        env = self.m.child_env(os.environ, "antigravity")
        with tempfile.TemporaryDirectory() as cwd:
            self.assertEqual(self.m.run_text([sys.executable, "-c", script], cwd, env, merge_stderr=True)[0],
                             "Usage: agy usage [flags]")
            self.assertEqual(self.m.run_text([sys.executable, "-c", script], cwd, env)[0], "")

    def test_agy_help_names_itself_in_any_case_or_with_its_folder(self):
        # shutil.which returns "agy.EXE" (PATHEXT case); agy echoes the name it was started with (12-20).
        for name in ("agy", "agy.exe", "agy.EXE", "AGY.Exe", "C:\\Users\\x\\AppData\\Local\\agy\\bin\\agy.EXE"):
            with self.subTest(name=name):
                observed, calls = self.collect_agy(("Usage: %s usage [flags]\n" % name, 0), ("[]", 0))
                self.assertEqual(calls[1:2], [["fixture", "usage", "--json"]], observed)

    def test_agy_without_the_usage_subcommand_is_never_asked_for_usage(self):
        general = ("Usage of agy.exe:\n  --add-dir   Add a directory\n", 0)
        for output in (general, ("Usage: agy.exe usage [flags]", 1), ("", 0)):
            with self.subTest(output=output):
                observed, calls = self.collect_agy(output)
                self.assertEqual(observed["error_code"], "usage-command-missing")
                self.assertEqual(calls, [["fixture", "usage", "--help"]])

    def test_agy_usage_answers_that_spent_or_opened_anything_are_refused(self):
        turn = agy_raw()
        turn["num_turns"] = 1
        tokens = agy_raw()
        tokens["usage"]["output_tokens"] = 7
        conversation = agy_raw()
        conversation["conversation_id"] = "c0ffee"
        other = agy_raw()
        other["command"]["name"] = "help"
        for label, output, code in (("turn", (json.dumps(turn), 0), "unsafe-usage-response"),
                                    ("tokens", (json.dumps(tokens), 0), "unsafe-usage-response"),
                                    ("conversation", (json.dumps(conversation), 0), "unsafe-usage-response"),
                                    ("command", (json.dumps(other), 0), "unsafe-usage-response"),
                                    ("text", ("not json", 0), "invalid-json"),
                                    ("list", ("[]", 0), "unsafe-usage-response"),
                                    ("exit", (json.dumps(agy_raw()), 1), "cli-failed")):
            with self.subTest(label=label):
                observed, _ = self.collect_agy(self.USAGE_HELP, output, ("", 0))
                self.assertEqual(observed["error_code"], code)

    def test_agy_disabled_window_is_neither_a_limit_nor_a_reading(self):
        # 2026-12-20: weekly hit, so agy switched the 5-hour limit off (remaining 0.99998, disabled).
        raw = self.agy_prose_raw(gemini=0.0, family_bucket=False)
        five = next(b for g in raw["command"]["data"]["groups"] for b in g["buckets"] if b["id"] == "gemini-5h")
        five.update(disabled=True, remaining_fraction=0.9999866485595703)
        obs = self.parse("antigravity", raw)
        found = next(w for w in obs["quota_windows"] if w["bucket"] == "gemini-5h")
        self.assertEqual((found["state"], found["used_pct"]), ("disabled", None))
        tool = self.m.agy_prose_tool(obs)
        self.assertEqual(tool["quota"]["used_pct"], 100)  # The weekly window still binds.
        self.assertEqual(tool["quota"]["bucket"], "gemini-weekly")
        self.assertEqual(tool["quota"]["disabled_buckets"], ["gemini-5h"])
        # A switched-off window never blocks: an exhausted-but-disabled 5h leaves the weekly reading.
        raw = self.agy_prose_raw(gemini=0.3, family_bucket=False)
        five = next(b for g in raw["command"]["data"]["groups"] for b in g["buckets"] if b["id"] == "gemini-5h")
        five.update(disabled=True, remaining_fraction=0)
        self.assertAlmostEqual(self.m.agy_prose_tool(self.parse("antigravity", raw))["quota"]["used_pct"], 70,
                               places=3)
        # Only disabled windows left: no reading, no tool.
        raw = self.agy_prose_raw(family_bucket=False)
        for group in raw["command"]["data"]["groups"]:
            for bucket in group["buckets"]:
                bucket["disabled"] = True
        self.assertIsNone(self.m.agy_prose_tool(self.parse("antigravity", raw)))

    def test_agy_windows_bind_through_their_named_group(self):
        # The real 1.6.1 shape: two groups with model lists. The Claude/GPT group's windows never
        # limit a Gemini lane, and an unfamiliar bucket ID in another named group cannot block it.
        raw = agy_raw()
        groups = raw["command"]["data"]["groups"]
        groups[0]["description"] = ("Models within this group: Gemini Neon, Gemini Carbon, Gemini Helium, "
                                    "Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)")
        groups[0]["buckets"].append({"id": "gemini-5h", "window": "5h", "remaining_fraction": 0.5})
        groups[1]["description"] = "Models within this group: Claude Opus 5.5, Claude Sonnet 5.5"
        groups[1]["buckets"][0]["remaining_fraction"] = 0.0
        groups.append({"name": "Gemini Helium", "description": "Models within this group: Gemini Helium",
                       "buckets": [{"id": "gemini-new-pool", "window": "weekly", "remaining_fraction": 0.0}]})
        raw["_agy_models"] = ["gemini-4-neon-medium", "gemini-4-carbon-high"]
        obs = self.parse("antigravity", raw)
        self.assertEqual([g["name"] for g in obs["quota_groups"]],
                         ["Gemini Models", "Claude and GPT models", "Gemini Helium"])
        self.assertEqual(obs["quota_groups"][1]["models"], ["claude opus 5.5", "claude sonnet 5.5"])
        self.assertEqual(obs["quota_groups"][0]["buckets"], ["gemini-weekly", "gemini-5h"])
        for slug in ("gemini-4-neon-medium", "gemini-4-carbon-high"):
            with self.subTest(slug=slug):
                tool = self.m.agy_prose_tool(obs, slug)
                self.assertEqual(tool["quota"]["used_pct"], 50)  # max(25, 50); 3p 100% and Helium ignored
                self.assertEqual(tool["quota"]["bucket"], "gemini-5h,gemini-weekly")
                self.assertEqual(tool["quota"]["groups"], ["Gemini Models"])
        # Without model lists the bucket-ID rule still applies, so the unknown pool stays unknown.
        for group in raw["command"]["data"]["groups"]:
            group.pop("description")
        self.assertIsNone(self.m.agy_prose_tool(self.parse("antigravity", raw))["quota"]["used_pct"])

    def test_d153_helium_lane_reads_its_own_group_and_family_windows(self):
        # D-153: Helium slugs have no "4-" (gemini-helium-medium). Reading the family from a fixed field gave
        # "medium", so a Helium lane matched no group and no family window and its quota went unread.
        import agy_lanes
        self.assertEqual([agy_lanes.family_of(s) for s in ("gemini-4-neon-high", "gemini-helium-medium",
                                                            "gemini-4-carbon-high", "gemini-4-hydrogen-low")],
                         ["neon", "helium", "carbon", "hydrogen"])
        self.assertTrue(agy_lanes.applicable_bucket("gemini-helium-wtu-weekly", "gemini-helium-medium"))
        self.assertFalse(agy_lanes.applicable_bucket("gemini-hydrogen-wtu-weekly", "gemini-helium-medium"))
        self.assertFalse(agy_lanes.unknown_bucket("gemini-helium-5h"))
        self.assertIn("gemini-helium-medium", agy_lanes.MODELS)
        self.assertNotIn("gemini-4-hydrogen-medium", agy_lanes.MODELS)
        raw = agy_raw()
        groups = raw["command"]["data"]["groups"]
        groups[0]["description"] = ("Models within this group: Gemini Neon, Gemini Carbon, Gemini Helium, "
                                    "Gemini Hydrogen, Orchestrator (Neon), Orchestrator (Carbon)")
        groups.append({"name": "Gemini Helium", "description": "Models within this group: Gemini Helium",
                       "buckets": [{"id": "gemini-new-pool", "window": "weekly", "remaining_fraction": 0.3}]})
        raw["_agy_models"] = ["gemini-4-neon-medium", "gemini-helium-medium", "gemini-4-hydrogen-medium"]
        obs = self.parse("antigravity", raw)
        helium = self.m.agy_prose_tool(obs, "gemini-helium-medium")["quota"]
        # Both groups list Helium, so both bind it: the shared 25% and its own pool's 70%.
        self.assertEqual(helium["used_pct"], 70)
        self.assertEqual(helium["groups"], ["Gemini Helium", "Gemini Models"])
        self.assertEqual(self.m.agy_prose_tool(obs, "gemini-4-neon-medium")["quota"]["used_pct"], 25)
        # The retired Hydrogen lane is no longer a tool even when agy still lists the slug.
        self.assertIsNone(self.m.agy_prose_tool(obs, "gemini-4-hydrogen-medium"))

    def test_agy_group_list_decides_over_the_bucket_id(self):
        # The two rules disagree here: an unfamiliar bucket ID in the group that lists Neon binds to the
        # Neon lane, and a shared-looking "gemini-weekly" in a group that lists only Helium does not.
        raw = agy_raw()
        raw["command"]["data"]["groups"] = [
            {"name": "Gemini Models", "description": "Models within this group: Gemini Neon",
             "buckets": [{"id": "pool-weekly", "window": "weekly", "remaining_fraction": 0.2}]},
            {"name": "Gemini Helium", "description": "Models within this group: Gemini Helium",
             "buckets": [{"id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.0}]}]
        raw["_agy_models"] = ["gemini-4-neon-medium", "gemini-helium-medium"]
        obs = self.parse("antigravity", raw)
        neon = self.m.agy_prose_tool(obs, "gemini-4-neon-medium")["quota"]
        self.assertEqual((neon["used_pct"], neon["bucket"], neon["groups"]), (80, "pool-weekly", ["Gemini Models"]))
        helium = self.m.agy_prose_tool(obs, "gemini-helium-medium")["quota"]
        self.assertEqual((helium["used_pct"], helium["bucket"]), (100, "gemini-weekly"))

    def test_agy_disabled_unfamiliar_bucket_does_not_make_the_lane_unknown(self):
        raw = agy_raw()
        raw["command"]["data"]["groups"] = [
            {"name": "Gemini Models", "buckets": [
                {"id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.6},
                {"id": "gemini-new-pool", "window": "5h", "disabled": True, "remaining_fraction": 0.1}]}]
        raw["_agy_models"] = ["gemini-4-neon-medium"]
        quota = self.m.agy_prose_tool(self.parse("antigravity", raw), "gemini-4-neon-medium")["quota"]
        self.assertEqual((quota["used_pct"], quota["bucket"]), (40, "gemini-weekly"))
        # Enabled, the same unfamiliar bucket may limit the lane, so it stays unknown.
        raw["command"]["data"]["groups"][0]["buckets"][1].pop("disabled")
        quota = self.m.agy_prose_tool(self.parse("antigravity", raw), "gemini-4-neon-medium")["quota"]
        self.assertIsNone(quota["used_pct"])

    def test_agy_group_text_is_bounded_and_cleaned(self):
        name, models = self.m.agy_group({"name": "Gemini\x1b Models" + "x" * 200,
                                         "description": "Models within this group: Gemini Neon,\u202e Evil, , "
                                         + ", ".join("m%d" % i for i in range(50))})
        self.assertTrue(name.startswith("Gemini Models") and len(name) <= 80)
        self.assertIn("gemini neon", models)
        self.assertEqual(len(models), 32)
        self.assertTrue(all("\u202e" not in m and m for m in models))
        self.assertEqual(self.m.agy_group({"name": 5, "description": None}), (None, []))

    def test_expired_deadline_cannot_consume_already_queued_response(self):
        with self.m.Rpc([sys.executable, "-c", "import time; time.sleep(3)"], timeout=1) as rpc:
            rpc.messages.put(b'{"id":1,"result":{}}\n')
            rpc.deadline = time.monotonic() - 1
            with self.assertRaises(self.m.CollectorError) as ctx:
                rpc.line()
            self.assertEqual(ctx.exception.code, "timeout")

    def test_observation_snapshot_is_rejected_by_actual_planner(self):
        import orchestrate
        data = self.m.snapshot([self.parse("codex", codex_raw())], NOW)
        plan = orchestrate.make_plan({"run_id": "collector-fixture", "steps": [{"id": "read", "kind": "llm",
            "skills": [], "demand": "routine", "writes": False}]}, {}, data, NOW)
        self.assertEqual(plan["status"], "blocked")
        self.assertIn("BILLING_UNVERIFIED", str(plan))
        self.assertEqual(orchestrate.ready_steps(plan, [], NOW), [])

    def test_output_limit_and_timeout_terminate_own_probe(self):
        programs = [('import sys; sys.stdout.write("x"*20000); sys.stdout.flush()', "output-limit"),
                    ('import time; time.sleep(5)', "timeout")]
        for program, code in programs:
            with self.subTest(code=code):
                with self.assertRaises(self.m.CollectorError) as ctx:
                    with self.m.Rpc([sys.executable, "-u", "-c", program], timeout=2, max_bytes=1000) as rpc:
                        rpc.request("initialize", {})
                self.assertEqual(ctx.exception.code, code)
                self.assertIsNotNone(rpc.process.poll())



SESSION = "0f0e0d0c-0b0a-4908-8706-050403020100"
CONFIG = "C:\\Users\\fixture\\.claude"


def host_env(**extra):
    env = {"CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": SESSION, "CLAUDE_CODE_ENTRYPOINT": "cli",
           "CLAUDE_EFFORT": "xhigh"}
    env.update(extra)
    return env


def host_auth(**extra):
    auth = {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty",
            "email": "fixture@example.invalid", "subscriptionType": "max", "planTier": "max_20x",
            "configDirectory": CONFIG, "projectsDirectory": CONFIG + "\\projects"}
    auth.update(extra)
    return auth


def turn(model="claude-opus-5-5", effort="xhigh", at="2026-09-23T12:59:00Z", **extra):
    record = {"type": "assistant", "sessionId": SESSION, "isSidechain": False, "entrypoint": "cli",
              "timestamp": at, "effort": effort, "requestedModel": model, "version": "2.1.356",
              "message": {"role": "assistant", "model": model}}
    record.update(extra)
    return json.dumps(record)


def bridge(key="9b1d3b14b1b8e2d3", five=40, seven=20, captured_ms=1790168370000, resets=1790200000):
    windows = {name: {"used_percentage": pct, "resets_at": resets, "captured_at": captured_ms}
               for name, pct in (("five_hour", five), ("seven_day", seven))}
    return {"v": 1, "configDirHash": key, "rate_limits": windows}


class ClaudeHostTests(unittest.TestCase):
    """D-138: the interactive host session becomes a candidate only on its own evidence."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("runtime_collect", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.h = self.m.claude_host
        self.key = self.h.bridge_keys(CONFIG, False)[0]
        self.included = mock.patch.dict(self.h.INCLUDED_MODELS, {
            "claude-opus-5-5": {"plans": ["max", "pro"], "checked_at": "2026-09-23T10:00:00+00:00",
                                "source": "https://fixture.invalid/plans"}}, clear=True)
        self.included.start()
        self.addCleanup(self.included.stop)

    def observe(self, env=None, auth=None, lines=None, record=None, settings=None):
        return self.h.observe(env or host_env(), auth or host_auth(),
                              [turn()] if lines is None else lines,
                              bridge(self.key) if record is None else record, settings or {}, NOW)

    def code(self, **kwargs):
        with self.assertRaises(self.h.HostError) as ctx:
            self.observe(**kwargs)
        return ctx.exception.code

    def registry(self):
        return {"schema_version": 1, "version": "offline-fixture", "checked_at": NOW,
                "sources": {"anthropic": "https://platform.claude.com/docs/en/models/overview"},
                "models": [{"id": m, "surface": "claude", "vendor": "anthropic", "id_namespace": "provider-api",
                            "lifecycle": "active", "api_efforts": ["low", "medium", "high", "xhigh", "max"],
                            "aliases": [], "sources": ["anthropic"], "pricing": None}
                           for m in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-opus-5-6", "claude-sonnet-5-6",
                                     "claude-haiku-5-5")]}

    def plan(self, candidate, writes=True):
        import orchestrate
        # A writing step needs its review step; no other vendor is offered, so only fix can route.
        request = {"run_id": "host-fixture", "steps": [
            {"id": "fix", "kind": "llm", "task_type": "CODE_FIX", "scale": "small", "skills": [],
             "demand": "reasoning", "writes": writes},
            {"id": "review", "kind": "llm", "task_type": "CODE_REVIEW", "scale": "small", "skills": [],
             "demand": "reasoning", "writes": False, "depends_on": ["fix"], "verify_of": "fix"}]}
        runtime = {"observed_at": NOW, "candidates": [candidate], "host_ref": candidate["host_ref"]}
        return orchestrate.make_plan(request, {}, runtime, NOW, self.registry())

    def test_bridge_keys_match_the_widget_bridge(self):
        # aiuw-claude-bridge.cjs keyForConfigDir: lower-cased backslash path without a trailing
        # separator, else its default marker. (Checked against the installed bridge's own key on 2026-12-05.)
        self.assertEqual(self.h.bridge_keys("C:\\Users\\fixture\\.claude", False),
                         ["ef2ce08962dabecf", "e3833e2e684672f5"])
        self.assertEqual(self.h.bridge_keys("C:/USERS/fixture/.claude/", True), ["ef2ce08962dabecf"])

    def test_host_candidate_routes_a_writing_fix_step(self):
        c = self.h.candidate(self.observe(), self.registry())
        self.assertEqual((c["id"], c["transport"], c["effective_effort"], c["quality_tier"]),
                         ("claude:host:claude-opus-5-5", "host", "xhigh", 3))
        self.assertEqual(c["quota"]["used_pct"], 40.0)
        self.assertTrue(c["billing"]["model_included"] and c["billing"]["api_fallback_disabled"])
        self.assertNotIn("fixture@example.invalid", json.dumps(c))
        plan = self.plan(c)
        route = plan["steps"][0]["route"]
        self.assertEqual(route["candidate_id"], "claude:host:claude-opus-5-5", plan["steps"][0])
        self.assertEqual(route["effective_effort"], "xhigh")

    def test_snapshot_offers_host_and_reports_its_failure(self):
        h = self.h

        class Backend:
            def __init__(self, result):
                self.result = result

            def collect_host(self, host, now):
                if isinstance(self.result, Exception):
                    raise self.result
                return self.result

        ok = self.m.collect_all([], Backend(self.observe()), NOW, host="claude")
        self.assertEqual(ok["host_ref"], ok["candidates"][0]["host_ref"])
        bad = self.m.collect_all([], Backend(h.HostError("host-not-interactive")), NOW, host="claude")
        self.assertEqual(bad["candidates"], [])
        self.assertEqual((bad["observations"][0]["state"], bad["observations"][0]["error_code"]),
                         ("error", "host-not-interactive"))
        self.assertNotIn("host_ref", bad)

    def test_identity_failures_offer_no_candidate(self):
        self.assertEqual(self.code(env=host_env(CLAUDECODE="")), "host-session-unknown")
        self.assertEqual(self.code(env=host_env(CLAUDE_CODE_SESSION_ID="../x")), "host-session-unknown")
        self.assertEqual(self.code(env=host_env(CLAUDE_CODE_ENTRYPOINT="sdk-cli")), "host-not-interactive")
        self.assertEqual(self.code(auth=host_auth(authMethod="console")), "host-not-subscription")
        self.assertEqual(self.code(auth=host_auth(loggedIn=False)), "host-logged-out")
        self.assertEqual(self.code(lines=[]), "host-turn-missing")
        self.assertEqual(self.code(lines=[turn(at="2026-09-23T12:40:00Z")]), "host-turn-stale")
        self.assertEqual(self.code(lines=[turn(requestedModel="claude-fable-5-2")]), "host-model-mismatch")
        self.assertEqual(self.code(env=host_env(CLAUDE_EFFORT="high")), "host-effort-mismatch")
        self.assertEqual(self.code(lines=[turn(effort=None)]), "host-effort-unknown")
        self.assertEqual(self.code(lines=[turn(entrypoint="sdk-ts")]), "host-not-interactive")
        self.assertEqual(self.code(env=host_env(CLAUDE_CODE_OAUTH_TOKEN="set")), "host-identity-override")

    def test_orca_chat_tab_is_a_host_but_unattended_runs_are_not(self):
        # D-139: an Orca chat tab (entrypoint orca) runs on the plan login like a terminal session.
        orca_env, orca_turn = host_env(CLAUDE_CODE_ENTRYPOINT="orca"), turn(entrypoint="orca")
        obs = self.observe(env=orca_env, lines=[orca_turn])
        self.assertEqual(obs["entrypoint"], "orca")
        c = self.h.candidate(obs, self.registry())
        self.assertIn("entrypoint orca", c["evidence"])
        self.assertEqual(self.plan(c)["steps"][0]["route"]["candidate_id"], "claude:host:claude-opus-5-5")
        # Fable bills usage credits silently outside a terminal; it stays out on inclusion, not on entrypoint.
        registry = self.registry()
        registry["models"].append(dict(registry["models"][0], id="claude-fable-5-2"))
        fable = self.h.candidate(self.observe(env=orca_env, lines=[turn(model="claude-fable-5-2", entrypoint="orca")]),
                                 registry)
        self.assertFalse(fable["billing"]["model_included"])
        # Headless -p and SDK worker runs stay refused, from either the process or the transcript.
        for ep in ("sdk-cli", "sdk-ts", "sdk-py", "", "ORCA", "orca-worker"):
            with self.subTest(entrypoint=ep):
                self.assertEqual(self.code(env=host_env(CLAUDE_CODE_ENTRYPOINT=ep), lines=[orca_turn]),
                                 "host-not-interactive")
                self.assertEqual(self.code(env=orca_env, lines=[turn(entrypoint=ep)]), "host-not-interactive")
        self.assertIn("entrypoint cli", self.h.candidate(self.observe(), self.registry())["evidence"])

    def test_transcript_lines_split_only_at_newlines(self):
        # D-140: JSON.stringify leaves U+2028, U+2029 and NEL raw inside strings; splitlines() cut the
        # newest record there, so an older turn's model and effort were reported.
        import tempfile
        older = turn(model="claude-sonnet-5-5", effort="high", at="2026-09-23T12:58:00Z")
        newest = json.dumps({**json.loads(turn()), "message": {"role": "assistant", "model": "claude-opus-5-5",
                                                               "content": "a b c\x85d"}},
                            ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.jsonl"
            path.write_bytes((older + "\r\n" + newest + "\n").encode("utf-8"))
            lines = self.h.read_tail(path)
            self.assertEqual(len(lines), 2)
            obs = self.observe(lines=lines, env=host_env(CLAUDE_EFFORT=""))
            self.assertEqual((obs["model"], obs["effort"]), ("claude-opus-5-5", "xhigh"))
            # A tail cut mid-file still drops its partial first line.
            self.assertEqual(self.h.read_tail(path, limit=len(newest.encode("utf-8")) + 5), [newest])

    def test_newest_main_chain_turn_wins_over_subagents(self):
        lines = [turn(model="claude-sonnet-5-5", at="2026-09-23T12:50:00Z"), turn(),
                 turn(model="claude-haiku-5-5", isSidechain=True),
                 turn(model="claude-sonnet-5-5", sessionId="other")]
        self.assertEqual(self.observe(lines=lines)["model"], "claude-opus-5-5")

    def test_missing_proof_stays_visible_in_the_plan(self):
        cases = {
            "API_FALLBACK_UNVERIFIED": dict(env=host_env(ANTHROPIC_API_KEY="set")),
            "QUOTA_UNKNOWN": dict(record=bridge("0000000000000000")),
            "INCLUDED_USAGE_CEILING": dict(record=bridge(self.key, five=86)),
            "MODEL_INCLUSION_UNVERIFIED": dict(auth=host_auth(subscriptionType="free", planTier="free")),
        }
        for reason, kwargs in cases.items():
            with self.subTest(reason=reason):
                plan = self.plan(self.h.candidate(self.observe(**kwargs), self.registry()))
                fix = plan["steps"][0]
                self.assertIsNone(fix["route"])
                self.assertIn(reason, json.dumps(fix["rejected_candidates"]))
        helper = self.h.candidate(self.observe(settings={"apiKeyHelper": "x"}), self.registry())
        self.assertFalse(helper["billing"]["api_fallback_disabled"])
        project = self.h.candidate(self.observe(settings=[{}, {"apiKeyHelper": "x"}]), self.registry())
        self.assertFalse(project["billing"]["api_fallback_disabled"])

    def test_freshest_bridge_record_wins(self):
        default = self.h.bridge_keys(CONFIG, False)[1]
        old_low = bridge(self.key, five=10, seven=5, captured_ms=1790168000000)
        new_high = bridge(default, five=90, seven=5, captured_ms=1790168370000)
        for order in ([old_low, new_high], [new_high, old_low]):
            self.assertEqual(self.observe(record=order)["quota"]["used_pct"], 90.0)
        other = bridge("0000000000000000", five=5, seven=5, captured_ms=1790168390000)
        self.assertEqual(self.observe(record=[other, old_low])["quota"]["used_pct"], 10.0)

    def test_reading_expires_at_the_next_reset(self):
        import orchestrate
        reset = 1790168460  # 60 s after NOW: the reading describes a window about to end.
        obs = self.observe(record=bridge(self.key, resets=reset))
        c = self.h.candidate(obs, self.registry())
        self.assertEqual(c["quota"]["expires_at"], "2026-09-23T13:01:00+00:00")
        step = orchestrate.compile_task_type({"id": "fix", "task_type": "CODE_FIX", "scale": "small", "writes": True})
        policy = {"mode": "balanced", "approved_usd": "0", "max_attempts": 2}
        before, _, _ = orchestrate.assess_candidate(c, step, policy, NOW)
        after, _, _ = orchestrate.assess_candidate(c, step, policy, "2026-09-23T13:01:01+00:00")
        self.assertNotIn("QUOTA_STALE", before)
        self.assertIn("QUOTA_STALE", after)
        plan = self.plan(c)
        self.assertLessEqual(plan["steps"][0]["route"]["valid_until"], "2026-09-23T13:01:00+00:00")

    def test_reset_window_is_unknown_not_zero(self):
        record = bridge(self.key, resets=1790160000)  # Before NOW: reset happened, new usage unobserved.
        self.assertIsNone(self.observe(record=record)["quota"]["used_pct"])

    def test_effort_sets_tier_and_small_model_is_capped(self):
        low = self.h.candidate(self.observe(env=host_env(CLAUDE_EFFORT="medium"),
                                            lines=[turn(effort="medium")]), self.registry())
        self.assertEqual((low["quality_tier"], low["effort_by_demand"]["critical"]), (2, "medium"))
        with mock.patch.dict(self.h.INCLUDED_MODELS, {"claude-haiku-5-5": {
                "plans": ["max"], "checked_at": "2026-09-23T10:00:00+00:00", "source": "x"}}):
            haiku = self.h.candidate(self.observe(lines=[turn(model="claude-haiku-5-5")]), self.registry())
        self.assertEqual(haiku["quality_tier"], 2)


    def test_inclusion_facts_expire_and_fable_is_gated_by_its_weekly_share(self):
        h = self.h
        self.included.stop()
        self.addCleanup(self.included.start)
        fact = h.INCLUDED_MODELS["claude-opus-5-5"]
        self.assertIn("max", fact["plans"])
        self.assertTrue(fact["source"].startswith("https://code.claude.com/"))
        fresh = (datetime.fromisoformat(fact["checked_at"]) + timedelta(days=1)).isoformat()
        stale = (datetime.fromisoformat(fact["checked_at"]) + timedelta(days=8)).isoformat()
        self.assertEqual(h.inclusion("claude-opus-5-5", "max", "max_20x", fresh)[0], True)
        self.assertIn("older than 7 days", h.inclusion("claude-opus-5-5", "max", "max_20x", stale)[1])
        # D-143 facts (support.claude.com 15424964): Max and Ultra include Fable up to 50% of the weekly
        # limit, in an attended session only; Sonnet draws the shared plan limits on every plan.
        fable = h.INCLUDED_MODELS["claude-fable-5-2"]
        fresh = (datetime.fromisoformat(fable["checked_at"]) + timedelta(days=1)).isoformat()
        self.assertEqual(h.inclusion("claude-fable-5-2", "max", "max_20x", fresh, "cli", 20.0), (True, fable["source"]))
        self.assertIn("weekly limit", h.inclusion("claude-fable-5-2", "max", "max_20x", fresh, "cli", 50.0)[1])
        self.assertIn("unobserved", h.inclusion("claude-fable-5-2", "max", "max_20x", fresh, "cli", None)[1])
        self.assertIn("attended", h.inclusion("claude-fable-5-2", "max", "max_20x", fresh, "orca", 20.0)[1])
        self.assertIn("not listed", h.inclusion("claude-fable-5-2", "pro", "pro", fresh, "cli", 20.0)[1])
        self.assertTrue(h.inclusion("claude-sonnet-5-5", "pro", "pro", fresh, "cli", 99.0)[0])
        self.assertNotIn("claude-fable-5-2", h.NOT_INCLUDED)

    @contextlib.contextmanager
    def subagent_facts(self):
        with mock.patch.dict(self.h.INCLUDED_MODELS, {
                "claude-sonnet-5-6": {"plans": ["max"], "checked_at": "2026-09-23T10:00:00+00:00",
                                      "source": "https://fixture.invalid/errors"},
                "claude-fable-5-2": {"plans": ["max"], "checked_at": "2026-09-23T10:00:00+00:00",
                                     "source": "https://fixture.invalid/fable", "weekly_share_pct": 50,
                                     "entrypoints": ["cli", "claude-desktop"]}}), \
                mock.patch.dict(self.h.SUBAGENT_INCLUDED_MODELS, {
                    "claude-haiku-5-5": {"plans": ["max"], "checked_at": "2026-09-23T10:00:00+00:00",
                                         "source": "https://fixture.invalid/sub-agents"}}):
            yield

    def subagent_registry(self):
        registry = self.registry()
        registry["models"].append(dict(registry["models"][0], id="claude-fable-5-2"))
        return registry

    def ranked_plan(self, candidates, task_type="CODE_SIMPLE", order=("claude-sonnet-5-6", "claude-opus-5-5")):
        import orchestrate
        policy = {"schema_version": 2, "version": "offline-subagent", "status": "active",
                  "checked_at": NOW, "valid_until": "2026-09-30T00:00:00+00:00",
                  "sources": {"owner": "https://fixture.invalid/ranking"},
                  "profiles": {task_type: [{"model": m, "rank": r, "efforts": ["xhigh"], "basis": ["owner"]}
                                           for r, m in enumerate(order)]}}
        request = {"run_id": "subagent-fixture", "steps": [
            {"id": "read", "kind": "llm", "task_type": task_type, "skills": [], "writes": False}]}
        runtime = {"observed_at": NOW, "candidates": candidates, "host_ref": candidates[0]["host_ref"]}
        return orchestrate.make_plan(request, {}, runtime, NOW, self.subagent_registry(), policy)

    def test_d143_host_offers_other_claude_models_as_subagents(self):
        with self.subagent_facts():
            obs = self.observe(record=bridge(self.key, five=40, seven=20))
            subs = {c["model"]: c for c in self.h.subagent_candidates(obs, self.subagent_registry())}
            self.assertEqual(set(subs), {"claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2", "claude-haiku-5-5"})
            # D-150: Haiku is included as a subagent (sub-agents page), not as this session's main model.
            self.assertEqual(subs["claude-haiku-5-5"]["agent_model"], "haiku")
            self.assertTrue(subs["claude-haiku-5-5"]["billing"]["model_included"])
            self.assertEqual(subs["claude-haiku-5-5"]["quality_tier"], 2)  # MODEL_TIER_CAP
            self.assertFalse(self.h.inclusion("claude-haiku-5-5", "max", "max_20x", NOW)[0])
            self.assertTrue(self.h.inclusion("claude-haiku-5-5", "max", "max_20x", NOW, transport="host-subagent")[0])
            sonnet = subs["claude-sonnet-5-6"]
            self.assertEqual((sonnet["id"], sonnet["transport"], sonnet["agent_model"], sonnet["requested_effort"],
                              sonnet["effective_effort"]),
                             ("claude:subagent:claude-sonnet-5-6", "host-subagent", "sonnet", "xhigh", None))
            self.assertEqual(sonnet["host_ref"], obs["host_ref"])
            self.assertEqual(sonnet["billing"]["account_ref"], self.h.candidate(obs, self.subagent_registry())["billing"]["account_ref"])
            self.assertTrue(sonnet["billing"]["model_included"])
            self.assertTrue(subs["claude-fable-5-2"]["billing"]["model_included"])
            self.assertIn("sub-agents", sonnet["evidence"])
            # The ranked subagent wins over the host's own model, with the Agent tool call in the handoff.
            host = self.h.candidate(obs, self.subagent_registry())
            plan = self.ranked_plan([host, *subs.values()])
            node = plan["steps"][0]
            self.assertEqual(plan["status"], "ready", node["errors"])
            self.assertEqual((node["route"]["candidate_id"], node["route"]["transport"]),
                             ("claude:subagent:claude-sonnet-5-6", "host-subagent"))
            self.assertEqual(node["handoff"]["agent"], {"model": "sonnet", "effort": "xhigh"})
            self.assertEqual(node["selection"]["rank"], 0)

    def test_d150_a_ranked_seat_effort_runs_the_subagent_at_that_effort(self):
        import orchestrate
        import run_state
        with self.subagent_facts():
            obs = self.observe(record=bridge(self.key, five=40, seven=20))
            host = self.h.candidate(obs, self.subagent_registry())
            subs = self.h.subagent_candidates(obs, self.subagent_registry())
            for efforts, tier in ((["medium"], 2), (["high"], 3), (["low"], 1)):
                with self.subTest(efforts=efforts):
                    policy = {"schema_version": 2, "version": "offline-d150", "status": "active",
                              "checked_at": NOW, "valid_until": "2026-09-30T00:00:00+00:00",
                              "sources": {"owner": "https://fixture.invalid/ranking"},
                              "profiles": {"BULK_LIGHT": [{"model": "claude-sonnet-5-6", "rank": 0, "efforts": efforts,
                                                           "basis": ["owner"]}]}}
                    request = {"run_id": "d150-fixture", "steps": [
                        {"id": "bulk", "kind": "llm", "task_type": "BULK_LIGHT", "skills": [], "writes": False}]}
                    runtime = {"observed_at": NOW, "candidates": [host, *subs], "host_ref": host["host_ref"]}
                    plan = orchestrate.make_plan(request, {}, runtime, NOW, self.subagent_registry(), policy)
                    node = plan["steps"][0]
                    self.assertEqual(plan["status"], "ready", node["errors"])
                    effort = efforts[0]
                    self.assertEqual(node["route"]["candidate_id"], "claude:subagent:claude-sonnet-5-6@" + effort)
                    self.assertEqual(node["route"]["requested_effort"], effort)
                    self.assertEqual(node["handoff"]["agent"], {"model": "sonnet", "effort": effort})
                    self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 0))
                    run_state.validate_plan(plan, NOW)  # The variant ID is a valid route for the Store.
                    copy = orchestrate.ranked_effort_variants(runtime["candidates"], node, policy, NOW)[-1]
                    self.assertEqual((copy["quality_tier"], copy["effort_by_demand"]["critical"]), (tier, effort))
            # A runtime that already carries a copy gets no second one with the same ID.
            policy["profiles"]["BULK_LIGHT"][0]["efforts"] = ["medium", "low"]  # Two copies per model.
            once = orchestrate.ranked_effort_variants([host, *subs], {"task_type": "BULK_LIGHT"}, policy, NOW)
            twice = orchestrate.ranked_effort_variants(once, {"task_type": "BULK_LIGHT"}, policy, NOW)
            self.assertEqual([c["id"] for c in twice], [c["id"] for c in once])
            self.assertEqual(len({c["id"] for c in once}), len(once))
            self.assertFalse([c["id"] for c in once if c["id"].count("@") > 1])
            odd = [{"id": ["not", "hashable"], "transport": "host-subagent"}, *subs]
            self.assertEqual(orchestrate.ranked_effort_variants(odd, {"task_type": "BULK_LIGHT"}, policy, NOW)[0], odd[0])
            # Without a table the runtime is offered unchanged.
            self.assertEqual(orchestrate.ranked_effort_variants([host, *subs], {"task_type": "BULK_LIGHT"}, None, NOW),
                             [host, *subs])
            # An effort the model's registry entry does not list adds nothing.
            narrow = [dict(c, provider_efforts=["xhigh"]) for c in subs]
            policy["profiles"]["BULK_LIGHT"][0]["efforts"] = ["medium"]
            self.assertEqual(orchestrate.ranked_effort_variants(narrow, {"task_type": "BULK_LIGHT"}, policy, NOW), narrow)

    def test_host_and_subagents_take_research_steps(self):
        with self.subagent_facts():
            obs = self.observe(record=bridge(self.key, five=40, seven=20))
            host = self.h.candidate(obs, self.subagent_registry())
            subs = self.h.subagent_candidates(obs, self.subagent_registry())
            for c in (host, *subs):
                self.assertIn("research", c["capabilities"], c["id"])
            plan = self.ranked_plan([host, *subs], task_type="RESEARCH",
                                    order=("claude-opus-5-5", "claude-sonnet-5-6"))
            node = plan["steps"][0]
            self.assertEqual(plan["status"], "ready", node["errors"])
            self.assertEqual(node["route"]["model"], "claude-opus-5-5")

    def test_d153_subagent_aliases_follow_the_host_claude_code_version(self):
        # model-config: from v2.1.354 opus and sonnet resolve to Opus 5.6 and Sonnet 5.6; measured 2026-12-23 08:22 KST
        # (2.1.353 subagents ran claude-opus-5-5/claude-sonnet-5-5, 2.1.356 ran claude-opus-5-6/claude-sonnet-5-6).
        with self.subagent_facts():
            for version, expected in (("2.1.356", {"claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2", "claude-haiku-5-5"}),
                                      ("2.1.354", {"claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2", "claude-haiku-5-5"}),
                                      ("2.1.353", {"claude-fable-5-2", "claude-haiku-5-5"}),
                                      ("2.1.320", {"claude-haiku-5-5"}),
                                      ("2.1.292", set()),
                                      ("2.1.356-beta", set()), (None, set()), (12, set())):
                with self.subTest(version=version):
                    obs = self.observe(lines=[turn(version=version)], record=bridge(self.key, five=40, seven=20))
                    self.assertEqual({c["model"] for c in self.h.subagent_candidates(obs, self.subagent_registry())}, expected)
            self.assertEqual(self.h.cli_version("2.1.356"), (2, 1, 356))
            self.assertIsNone(self.h.cli_version("2.1"))
            # Codex review: a very long digit run is an odd version (None), not an int() ValueError.
            self.assertIsNone(self.h.cli_version("2.1." + "9" * 4301))
            obs = self.observe(lines=[turn(version="2.1." + "9" * 4301)], record=bridge(self.key, five=40, seven=20))
            self.assertEqual(self.h.subagent_candidates(obs, self.subagent_registry()), [])
            obs = self.observe(record=bridge(self.key, five=40, seven=20))
            offered = self.h.subagent_candidates(obs, self.subagent_registry())
            # Each model goes out under the alias that names it on this version (Codex review: a swapped alias
            # would send an Opus seat to Sonnet).
            self.assertEqual({c["model"]: c["agent_model"] for c in offered},
                             {"claude-opus-5-6": "opus", "claude-sonnet-5-6": "sonnet", "claude-fable-5-2": "fable",
                              "claude-haiku-5-5": "haiku"})
            sonnet = [c for c in offered if c["agent_model"] == "sonnet"][0]
            self.assertIn("Claude Code 2.1.356", sonnet["evidence"])
            # No alias can reach Opus 5.5 or Sonnet 5.5 as a subagent; they stay host or Orca models.
            self.assertFalse({"claude-opus-5-5", "claude-sonnet-5-5"} & set(self.h.SUBAGENT_ALIASES))

    def test_d143_fable_subagent_stops_at_half_the_weekly_limit(self):
        with self.subagent_facts():
            for seven, included in ((49.0, True), (50.0, False), (80.0, False)):
                with self.subTest(seven_day=seven):
                    obs = self.observe(record=bridge(self.key, five=10, seven=seven))
                    fable = [c for c in self.h.subagent_candidates(obs, self.subagent_registry())
                             if c["model"] == "claude-fable-5-2"][0]
                    self.assertIs(fable["billing"]["model_included"], included)
            obs = self.observe(record=bridge(self.key, five=10, seven=60))
            plan = self.ranked_plan([self.h.candidate(obs, self.subagent_registry()),
                                     *self.h.subagent_candidates(obs, self.subagent_registry())],
                                    task_type="REASONING_ABSTRACT", order=("claude-fable-5-2", "claude-opus-5-5"))
            node = plan["steps"][0]
            self.assertEqual(plan["status"], "ready", node["errors"])
            self.assertEqual(node["route"]["model"], "claude-opus-5-5")
            self.assertEqual(node["selection"]["rank"], 1)
            self.assertIn("MODEL_INCLUSION_UNVERIFIED", str(node["rejected_candidates"]))
            # An Orca chat tab (SDK) never runs Fable, even under the share.
            orca = self.observe(env=host_env(CLAUDE_CODE_ENTRYPOINT="orca"), lines=[turn(entrypoint="orca")],
                                record=bridge(self.key, five=10, seven=10))
            fable = [c for c in self.h.subagent_candidates(orca, self.subagent_registry())
                     if c["model"] == "claude-fable-5-2"][0]
            self.assertFalse(fable["billing"]["model_included"])


if __name__ == "__main__":
    unittest.main()
