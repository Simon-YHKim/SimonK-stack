"""Central model facts must constrain, never fabricate, runtime capabilities."""
import copy
import ast
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

SCRIPT = Path(__file__).with_name("model_registry.py")
REFERENCES = SCRIPT.parent.parent / "references"
NOW = "2026-09-23T13:00:00+00:00"


def catalog_map_section(heading):
    text = (REFERENCES / "model-catalog-map.md").read_text(encoding="utf-8")
    return text.split("## " + heading, 1)[1].split("\n## ", 1)[0]


def catalog_map_rows():
    """CLI-name table rows: surface, CLI catalog name, registry ID, effort carried by the name."""
    rows = []
    for line in catalog_map_section("CLI name map").splitlines():
        if line.startswith("| `"):
            rows.append([cell.strip().strip("`") for cell in line.strip().strip("|").split("|")][:4])
    return rows


def module_literal(filename, name):
    """A top-level literal read without importing the module (no import side effects)."""
    tree = ast.parse(SCRIPT.with_name(filename).read_text(encoding="utf-8"))
    return next(node.value for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == name for target in node.targets))


def routing_lanes():
    return {key.value for key in module_literal("routing.py", "LANES").keys}


def routing_lane_vendors():
    return {lane: spec["vendor"] for lane, spec in ast.literal_eval(module_literal("routing.py", "LANES")).items()}


def evaluator_vendors():
    return ast.literal_eval(module_literal("adversarial_eval.py", "VENDOR_OF"))


def registry():
    return {
        "schema_version": 1, "version": "test-1", "checked_at": NOW,
        "sources": {"official": "https://developers.openai.com/api/docs/models/gpt-6-sol"},
        "models": [{"id": "gpt-6-sol", "surface": "codex", "vendor": "openai",
                    "id_namespace": "provider-api",
                    "lifecycle": "active", "api_efforts": ["low", "medium", "high"],
                    "aliases": ["sol"], "sources": ["official"],
                    "pricing": {"scope": "direct-api-standard-usd-per-million-tokens",
                                "input": "2", "cached_input": "0.2", "output": "10"}}],
    }


def candidate(**changes):
    c = {"id": "test-seat", "surface": "codex", "transport": "cli", "model": "gpt-6-sol",
         "lifecycle": "active", "available": True, "provider_efforts": ["low", "high", "ultra"],
         "transport_efforts": ["low", "high", "ultra"],
         "observed_at": NOW,
         "billing": {"mode": "unknown", "verified": False},
         "quota": {"used_pct": None, "observed_at": NOW}}
    c.update(changes)
    return c


def profiles_of(policy):
    return policy["profiles"].values()


class ModelRegistryTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Central model registry implementation is missing")
        spec = importlib.util.spec_from_file_location("vibe_model_registry", SCRIPT)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def bind(self, c=None, data=None):
        return self.m.constrain_runtime({"candidates": [c or candidate()]}, data or registry(), NOW)

    def test_unknown_model_cannot_become_active_from_runtime_claim(self):
        c = self.bind(candidate(model="gpt-made-up"))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("MODEL_NOT_REGISTERED", c["registry_errors"])

    def test_model_vendor_mismatch_is_rejected(self):
        c = self.bind(candidate(surface="claude"))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("MODEL_SURFACE_MISMATCH", c["registry_errors"])

    def test_efforts_intersect_api_and_runtime_not_harness_modes(self):
        c = self.bind()["candidates"][0]
        self.assertEqual(c["provider_efforts"], ["low", "high"])
        self.assertEqual(c["transport_efforts"], ["low", "high"])
        self.assertNotIn("ultra", c["provider_efforts"])

    def test_no_default_effort_when_runtime_did_not_observe_one(self):
        c = self.bind(candidate(provider_efforts=[], transport_efforts=[]))["candidates"][0]
        self.assertEqual(c["provider_efforts"], [])
        self.assertEqual(c["transport_efforts"], [])

    def test_alias_needs_explicit_observed_resolution(self):
        c = self.bind(candidate(model="sol"))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("ALIAS_RESOLUTION_UNVERIFIED", c["registry_errors"])

    def test_alias_locks_requested_and_resolved_models(self):
        c = self.bind(candidate(model="sol", resolved_model="gpt-6-sol",
                                resolution_observed_at=NOW, resolution_evidence="model/list"))["candidates"][0]
        self.assertTrue(c["available"])
        self.assertEqual(c["requested_model"], "sol")
        self.assertEqual(c["model"], "gpt-6-sol")

    def test_alias_resolution_has_a_runtime_not_catalog_ttl(self):
        c = self.bind(candidate(model="sol", resolved_model="gpt-6-sol",
                                resolution_observed_at="2026-09-23T12:44:59Z",
                                resolution_evidence="model/list"))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("ALIAS_RESOLUTION_STALE", c["registry_errors"])

    def test_model_ids_declare_their_namespace(self):
        data = registry()
        del data["models"][0]["id_namespace"]
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)

    def test_valid_until_is_the_earliest_required_evidence_expiry(self):
        old = (datetime.fromisoformat(NOW) - timedelta(seconds=899)).isoformat()
        expected = (datetime.fromisoformat(NOW) + timedelta(seconds=1)).isoformat()
        for field in ("runtime", "quota", "alias", "registry"):
            with self.subTest(field=field):
                c, data = candidate(valid_until="2099-01-01T00:00:00Z"), registry()
                if field == "runtime":
                    c["observed_at"] = old
                elif field == "quota":
                    c["quota"]["observed_at"] = old
                elif field == "alias":
                    c.update(model="sol", resolved_model="gpt-6-sol",
                             resolution_observed_at=old, resolution_evidence="model/list")
                else:
                    data["checked_at"] = (datetime.fromisoformat(NOW) - timedelta(days=7)
                                          + timedelta(seconds=1)).isoformat()
                self.assertEqual(self.bind(c, data)["candidates"][0]["valid_until"], expected)

    def test_missing_runtime_time_cannot_reuse_supplied_validity(self):
        c = candidate(valid_until="2099-01-01T00:00:00Z")
        del c["observed_at"]
        self.assertIsNone(self.bind(c)["candidates"][0]["valid_until"])

    def test_mismatched_resolved_model_is_rejected(self):
        c = self.bind(candidate(resolved_model="gpt-6-astra"))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("MODEL_RESOLUTION_MISMATCH", c["registry_errors"])

    def test_public_listing_does_not_grant_runtime_or_billing(self):
        c = self.bind(candidate(available=False))["candidates"][0]
        self.assertFalse(c["available"])
        self.assertEqual(c["billing"], {"mode": "unknown", "verified": False})
        self.assertIsNone(c["quota"]["used_pct"])
        self.assertNotIn("upper_usd_per_attempt", c)

    def test_retired_and_preview_are_not_silently_promoted(self):
        for state in ("retired", "preview"):
            data = registry()
            data["models"][0]["lifecycle"] = state
            self.assertFalse(self.bind(data=data)["candidates"][0]["available"])

    def test_runtime_deprecation_is_not_overwritten(self):
        self.assertFalse(self.bind(candidate(lifecycle="retired"))["candidates"][0]["available"])

    def test_registry_facts_have_finite_freshness(self):
        data = registry()
        data["checked_at"] = "2026-08-01T00:00:00Z"
        c = self.bind(data=data)["candidates"][0]
        self.assertFalse(c["available"])
        self.assertIn("REGISTRY_STALE", c["registry_errors"])

    def test_future_registry_is_not_fresh(self):
        data = registry()
        data["checked_at"] = "2026-09-24T00:00:00Z"
        self.assertFalse(self.bind(data=data)["candidates"][0]["available"])

    def test_observations_are_not_mutated(self):
        original = {"candidates": [candidate()]}
        saved = copy.deepcopy(original)
        result = self.m.constrain_runtime(original, registry(), NOW)
        self.assertEqual(original, saved)
        self.assertEqual(result["model_registry"]["version"], "test-1")
        self.assertEqual(len(result["model_registry"]["sha256"]), 64)

    def test_duplicate_models_and_alias_collisions_fail(self):
        data = registry()
        data["models"].append(copy.deepcopy(data["models"][0]))
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)
        data["models"][1]["id"] = "gpt-6-other"
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)

    def test_source_must_be_known_and_official_for_vendor(self):
        data = registry()
        data["sources"]["official"] = "https://example.invalid/untrusted"
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)
        data = registry()
        data["models"][0]["sources"] = ["missing"]
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)

    def test_price_scope_does_not_conflate_api_and_subscription(self):
        data = registry()
        data["models"][0]["pricing"]["scope"] = "subscription"
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)
        for bad in ("NaN", "Infinity", "-1", True):
            data = registry()
            data["models"][0]["pricing"]["input"] = bad
            with self.assertRaises(ValueError):
                self.m.validate_registry(data)

    def test_bot_has_provider_managed_model_effort_and_distinct_billing(self):
        c = candidate(surface="grok-bot", model=None, transport="bot", bot_id="fixture")
        out = self.bind(c)["candidates"][0]
        self.assertTrue(out["available"])
        self.assertIsNone(out["model"])
        self.assertEqual(out["provider_efforts"], [])
        self.assertEqual(out["billing"], c["billing"])

    def test_bot_cannot_claim_an_unverified_model(self):
        out = self.bind(candidate(surface="grok-bot", model="grok-4.7", transport="bot"))["candidates"][0]
        self.assertFalse(out["available"])
        self.assertIn("BOT_MODEL_CONTROL_UNVERIFIED", out["registry_errors"])

    def test_loader_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text('{"schema_version":1,"schema_version":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                self.m.load_registry(path)

    def test_packaged_registry_contains_current_four_vendors(self):
        data = self.m.load_registry()
        ids = {m["id"] for m in data["models"]}
        self.assertTrue({"gpt-6-astra", "gpt-6.1-sol", "gpt-6-sol", "gpt-6-luna", "claude-opus-5-5",
                         "claude-fable-5-1", "claude-fable-5-2", "claude-sonnet-5-5", "claude-sonnet-5",
                         "claude-haiku-5-5", "gpt-6.1-terra", "gemini-3.8-flash", "gemini-4-hydrogen",
                         "gemini-4-carbon", "grok-4.7", "claude-opus-5-6", "claude-sonnet-5-6", "gemini-helium"} <= ids)
        self.assertEqual({m["vendor"] for m in data["models"]}, {"openai", "anthropic", "google", "xai"})

    def test_gpt_61_sol_catalog_does_not_promote_unavailable_runtime(self):
        data = self.m.load_registry()
        model = next(m for m in data["models"] if m["id"] == "gpt-6.1-sol")
        self.assertEqual(model["api_efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual(model["context_tokens"], 1050000)
        self.assertEqual(model["max_output_tokens"], 128000)
        self.assertEqual(model["pricing"]["scope"], "direct-api-standard-usd-per-million-tokens")
        self.assertEqual(model["pricing"]["cached_input"], "0.1")
        observed_at = data["checked_at"]
        trial = candidate(model="gpt-6.1-sol", available=False, observed_at=observed_at,
                          billing={"mode": "unknown", "verified": False},
                          quota={"used_pct": None, "observed_at": observed_at})
        constrained = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        self.assertFalse(constrained["available"])
        self.assertFalse(constrained["billing"]["verified"])

    def test_sonnet_55_catalog_update_does_not_authorize_alias_dispatch(self):
        data = self.m.load_registry()
        models = {model["id"]: model for model in data["models"]}
        new = models["claude-sonnet-5-5"]
        self.assertEqual(new["released_at"], "2026-09-28")
        self.assertEqual(new["api_efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual(new["pricing"]["scope"], "direct-api-standard-usd-per-million-tokens")
        self.assertIsNone(new["pricing"]["cache_write"])
        # D-90 held this migration; Simon's 2026-10-05 instruction resumed it, pending a canary.
        self.assertEqual(data["legacy_lane_migration"]["claude-sonnet-5"],
                         {"candidate": "claude-sonnet-5-5", "status": "pending-transport-and-certificate"})
        observed_at = data["checked_at"]
        trial = candidate(surface="claude", model="sonnet", resolved_model=None, observed_at=observed_at,
                          quota={"used_pct": None, "observed_at": observed_at})
        result = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        # D-153: the sonnet alias now names Sonnet 5.6 (Claude Code 2.1.354+); it still authorizes nothing.
        self.assertEqual(result["model"], "claude-sonnet-5-6")
        self.assertFalse(result["available"])
        self.assertIn("ALIAS_RESOLUTION_UNVERIFIED", result["registry_errors"])

    def test_every_legacy_lane_has_an_explicit_migration_disposition(self):
        expected = routing_lanes()
        data = self.m.load_registry()
        self.assertEqual(set(data["legacy_lane_migration"]), expected)
        self.assertTrue(expected <= {m["id"] for m in data["models"]})

    def test_every_routing_lane_has_the_same_vendor_in_the_adversarial_evaluator(self):
        # A lane missing from VENDOR_OF silently drops out of G10 matchups (load_probes skips it).
        lanes, vendors = routing_lane_vendors(), evaluator_vendors()
        self.assertEqual(set(lanes) - set(vendors), set(), "routing.LANES key without a VENDOR_OF entry")
        self.assertEqual(set(vendors) - set(lanes), set(), "VENDOR_OF key that is not a routing lane")
        for lane, vendor in lanes.items():
            with self.subTest(lane=lane):
                self.assertEqual(vendors[lane], vendor)

    def test_eval_probes_carry_each_lane_successor_beside_the_legacy_lane(self):
        # D-67 adds lanes alongside legacy ones; old names stay because the eval ledger uses them.
        probes = json.loads((SCRIPT.parent.parent / "eval" / "probes.json").read_text(encoding="utf-8"))["probes"]
        lanes, vendors = routing_lanes(), evaluator_vendors()
        migration = self.m.load_registry()["legacy_lane_migration"]
        seen = set()
        for probe in probes:
            with self.subTest(probe=probe["id"]):
                self.assertTrue(set(probe["lanes"]) <= lanes, sorted(set(probe["lanes"]) - lanes))
                self.assertGreaterEqual(len({vendors[lane] for lane in probe["lanes"]}), 3)
                for lane in probe["lanes"]:
                    successor = migration[lane]["candidate"]
                    if successor != lane and successor in lanes:
                        self.assertIn(successor, probe["lanes"])
                seen.update(probe["lanes"])
        # D-101 (2026-10-12): the only Codex lane a probe may offer is gpt-6-astra. Withdrawn lanes and
        # the deprecated Daybreak alias (gate only) never enter a new matchup.
        self.assertTrue({"claude-opus-5", "claude-opus-5-5", "gpt-6.3-astra"} <= seen)
        retired = (ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANES"))
                   | ast.literal_eval(module_literal("routing.py", "DEPRECATED_LANES")))
        self.assertEqual(seen & retired, set())
        self.assertEqual({lane for lane in seen if vendors[lane] == "codex"}, {"gpt-6.3-astra", "gpt-6.2-sol"})

    def test_migration_cannot_reference_an_unknown_model(self):
        data = registry()
        data["legacy_lane_migration"] = {"gpt-6-sol": {"candidate": "invented", "status": "pending"}}
        with self.assertRaises(ValueError):
            self.m.validate_registry(data)

    def test_restricted_alias_needs_fresh_account_scoped_access(self):
        data = registry()
        alias = copy.deepcopy(data["models"][0])
        alias.update(id="gpt-daybreak-blue-latest", id_namespace="provider-api-alias", aliases=[],
                     documented_target="gpt-6-sol", api_efforts=None, requires_access_program="daybreak_blue")
        data["models"].append(alias)
        c = candidate(model=alias["id"], resolved_model="gpt-6-sol", resolution_observed_at=NOW,
                      resolution_evidence="model/list", billing={"mode": "unknown", "account_ref": "seat-a"})
        self.assertFalse(self.bind(c, data)["candidates"][0]["available"])
        c["access_proof"] = {"program": "daybreak_blue", "verified": True, "observed_at": NOW,
                             "evidence": "authorized catalog", "account_ref": "seat-a"}
        self.assertTrue(self.bind(c, data)["candidates"][0]["available"])
        for change in ({"account_ref": "seat-b"}, {"observed_at": "2026-09-22T00:00:00Z"}):
            wrong = copy.deepcopy(c)
            wrong["access_proof"].update(change)
            self.assertFalse(self.bind(wrong, data)["candidates"][0]["available"])

    def test_registry_and_task_fit_windows_cover_the_2026_10_21_recheck(self):
        # The 2026-10-18 facts (09:19 KST) would expire REGISTRY_STALE on 2026-10-25 09:19 KST.
        data = self.m.load_registry()
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        floor = datetime.fromisoformat("2026-10-21T21:00:00+09:00")
        checked = datetime.fromisoformat(data["checked_at"])
        self.assertGreaterEqual(checked, floor)
        self.assertGreaterEqual(datetime.fromisoformat(policy["checked_at"]), floor)
        # checked_at is the earliest evidence, never later than the policy's own reading.
        self.assertLessEqual(checked, datetime.fromisoformat(policy["checked_at"]))
        earliest = min(checked + timedelta(seconds=self.m.MAX_FACT_AGE_SECONDS),
                       datetime.fromisoformat(policy["valid_until"]))
        self.assertGreaterEqual(earliest, datetime.fromisoformat("2026-10-28T21:00:00+09:00"))

    def test_2026_10_12_provider_fact_changes_are_registered_and_fail_closed(self):
        # Three provider facts changed between the 2026-10-06 and 2026-10-12 rechecks.
        data = self.m.load_registry()
        models = {m["id"]: m for m in data["models"]}
        # Anthropic halved Sonnet 5.5 cache reads on 2026-10-07 ($0.20 -> $0.10 / MTok).
        self.assertEqual(models["claude-sonnet-5-5"]["pricing"]["cached_input"], "0.1")
        self.assertEqual(models["claude-sonnet-5"]["pricing"]["cached_input"], "0.2")
        # 2026-10-18: the latest-model page became the Gemini 4 Argon guide; the 3.8 Flash guide moved
        # to whats-new-gemini-3.8 (Last updated 2026-10-13). The efforts are unchanged.
        self.assertEqual(models["gemini-3.8-flash"]["source_updated_at"], "2026-10-13")
        # OpenAI marked the Daybreak Blue alias deprecated; no shutdown date or replacement ID yet.
        alias = models["gpt-daybreak-blue-latest"]
        self.assertEqual((alias["lifecycle"], alias["documented_target"]), ("deprecated", "gpt-5.6-sol"))
        # The refresh changed facts only. D-98 (same morning) moved the gate lane to gpt-6.1-sol and
        # D-101 (same afternoon, Simon's directive) moved it back; the alias itself stays deprecated
        # and the central planner still blocks it.
        self.assertEqual(data["legacy_lane_migration"]["gpt-daybreak-blue-latest"],
                         {"candidate": "gpt-daybreak-blue-latest", "status": "keep-security-pin-resolve-per-run"})
        observed_at = data["checked_at"]
        trial = candidate(model="gpt-daybreak-blue-latest", resolved_model="gpt-5.6-sol", observed_at=observed_at,
                          resolution_observed_at=observed_at, resolution_evidence="model/list",
                          billing={"mode": "unknown", "account_ref": "seat-a"},
                          quota={"used_pct": None, "observed_at": observed_at},
                          access_proof={"program": "daybreak_blue", "verified": True, "observed_at": observed_at,
                                        "evidence": "authorized catalog", "account_ref": "seat-a"})
        out = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        self.assertEqual(out["registry_errors"], ["MODEL_NOT_ACTIVE"])
        self.assertFalse(out["available"])

    def test_grok_45_is_registered_without_its_unverified_xhigh(self):
        data = self.m.load_registry()
        model = next(m for m in data["models"] if m["id"] == "grok-4.5")
        self.assertEqual((model["surface"], model["lifecycle"], model["generation"]),
                         ("grok", "active", "legacy"))
        self.assertEqual(model["api_efforts"], ["low", "medium", "high"])
        observed_at = data["checked_at"]
        trial = candidate(surface="grok", model="grok-4.5", observed_at=observed_at,
                          provider_efforts=["low", "high", "xhigh"], transport_efforts=["high", "xhigh"],
                          quota={"used_pct": None, "observed_at": observed_at})
        out = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        self.assertEqual(out["registry_errors"], [])
        self.assertEqual(out["provider_efforts"], ["low", "high"])
        self.assertEqual(out["transport_efforts"], ["high"])

    def test_registry_generation_reaches_the_candidate_and_replaces_runtime_claims(self):
        # The planner can prefer a current model only if the registry label survives binding.
        data = self.m.load_registry()
        observed_at = data["checked_at"]
        for model_id, claimed, expected in (("grok-4.5", None, "legacy"), ("grok-4.5", "current", "legacy"),
                                            ("grok-4.7", None, None), ("grok-4.7", "legacy", None)):
            with self.subTest(model=model_id, claimed=claimed):
                trial = candidate(surface="grok", model=model_id, observed_at=observed_at,
                                  quota={"used_pct": None, "observed_at": observed_at})
                at = next(m for m in data["models"] if m["id"] == trial["model"]).get("routing_checked_at", observed_at)
                trial["observed_at"] = trial["quota"]["observed_at"] = at
                if claimed is not None:
                    trial["generation"] = claimed
                out = self.m.constrain_runtime({"candidates": [trial]}, data, at)["candidates"][0]
                self.assertEqual(out["registry_errors"], [])
                if expected is None:
                    self.assertNotIn("generation", out)
                else:
                    self.assertEqual(out["generation"], expected)
        for trial in (candidate(model="gpt-made-up", generation="current"),
                      candidate(surface="grok-bot", model=None, generation="legacy")):
            with self.subTest(surface=trial["surface"], model=trial["model"]):
                self.assertNotIn("generation", self.bind(trial)["candidates"][0])

    def test_previous_generations_stay_active_and_are_labelled_legacy(self):
        models = {m["id"]: m for m in self.m.load_registry()["models"]}
        for model_id in ("claude-opus-5", "claude-sonnet-5", "gpt-5.6-sol", "gpt-5.6-terra",
                         "gpt-5.6-luna", "grok-4.6", "grok-4.5", "claude-fable-5-1", "gemini-3.8-flash",
                         # D-153 (2026-12-23): successors Opus 5.6, Sonnet 5.6 and Gemini Helium took their seats.
                         "claude-opus-5-5", "claude-sonnet-5-5", "gemini-4-hydrogen"):
            with self.subTest(model=model_id):
                self.assertEqual(models[model_id].get("generation"), "legacy")
                self.assertEqual(models[model_id]["lifecycle"], "active")
        for model_id in ("claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6", "gpt-6.1-sol",
                         "gpt-6-astra", "gpt-6.1-terra", "gemini-helium", "gemini-4-carbon", "grok-4.7"):
            with self.subTest(model=model_id):
                self.assertNotIn("generation", models[model_id])

    def test_cli_only_catalog_names_are_mapped_but_never_registered(self):
        data = self.m.load_registry()
        models = {m["id"]: m for m in data["models"]}
        keys = {key for m in data["models"] for key in [m["id"], *m.get("aliases", [])]}
        rows = catalog_map_rows()
        self.assertTrue({"grok-4.7-build-fast", "gemini-3.8-flash-high", "gemini-3.8-flash-medium",
                         "gemini-3.8-flash-low", "gemini-4-argon-high", "gemini-4-argon-low",
                         "claude-haiku-4-5-20251001", "claude-opus-5-5-high",
                         "claude-sonnet-5-5-medium"} <= {row[1] for row in rows})
        for surface, name, target, effort in rows:
            with self.subTest(name=name):
                self.assertNotIn(name, keys)
                if target != "unregistered":
                    self.assertEqual(models[target]["surface"], surface)
                    self.assertIn(effort, models[target]["api_efforts"])
        observed_at = data["checked_at"]
        for surface, name in (("grok", "grok-4.7-build-fast"), ("antigravity", "gemini-3.8-flash-high"),
                              ("claude", "claude-haiku-4-5-20251001"), ("antigravity", "claude-opus-5-5-high")):
            with self.subTest(runtime=name):
                trial = candidate(surface=surface, model=name, observed_at=observed_at,
                                  quota={"used_pct": None, "observed_at": observed_at})
                out = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
                self.assertFalse(out["available"])
                self.assertIn("MODEL_NOT_REGISTERED", out["registry_errors"])

    def test_pending_lane_migration_names_every_active_model_without_an_orca_lane(self):
        data = self.m.load_registry()
        unlaned = {m["id"] for m in data["models"] if m["lifecycle"] == "active"} - routing_lanes()
        # Simon's 2026-10-05 instruction gave claude-sonnet-5-5 and gpt-6-luna class A lanes;
        # D-99 (2026-10-12) gave claude-haiku-5-5 one.
        # D-125 (2026-11-16) gave grok-4.7, claude-fable-5-2 and gemini-4-hydrogen lanes; D-133 (2026-11-28)
        # gave gemini-4-carbon one when it took over Argon's agy roles. D-153 (2026-12-23) gave gemini-helium one;
        # claude-opus-5-6 and claude-sonnet-5-6 run as host or subagent routes and wait for an Orca canary.
        self.assertTrue({"gpt-6-sol", "grok-4.5"} <= unlaned)
        self.assertFalse({"claude-sonnet-5-5", "gpt-6-luna", "claude-haiku-5-5", "grok-4.7",
                          "claude-fable-5-2", "gemini-4-hydrogen", "gemini-4-carbon", "gemini-helium"} & unlaned)
        self.assertTrue({"claude-opus-5-6", "claude-sonnet-5-6"} <= unlaned)
        pending = catalog_map_section("Lane migration pending")
        self.assertIn("ORCA_UNREGISTERED_PROCESS_OR_MODEL", pending)
        for model_id in sorted(unlaned):
            with self.subTest(model=model_id):
                self.assertIn("`" + model_id + "`", pending)

    def test_d67_lanes_passed_canary_but_still_pending_certificate(self):
        # D-67 adds lanes alongside the legacy keys; registration is not a working route.
        # 2.14.2: the read-only canary (2026-10-04) passed for both lanes, but native send and the
        # account/billing certificate are still missing, so they stay pending (not keep-*).
        # D-101 (2026-10-12): Simon withdrew gpt-6.1-sol and the other non-Astra GPT lanes. The keys
        # stay for the ledger; their migrations are held, and only claude-opus-5-5 is still pending.
        data = self.m.load_registry()
        migration = data["legacy_lane_migration"]
        for lane in ("claude-opus-5-5", "gpt-6.1-sol"):
            self.assertIn(lane, routing_lanes())
        self.assertEqual(migration["claude-opus-5-5"],
                         {"candidate": "claude-opus-5-5", "status": "pending-transport-and-certificate"})
        for legacy in ("claude-opus-5", "gpt-5.6-sol", "gpt-5.6-terra", "grok-4.6"):
            self.assertIn(legacy, routing_lanes())  # ledger.py rejects rows whose lane is not in LANES.
        self.assertEqual(migration["claude-opus-5"],
                         {"candidate": "claude-opus-5-5", "status": "pending-transport-and-certificate"})
        withdrawn = {"candidate": "gpt-6-astra", "status": "held-withdrawn-by-owner"}
        for lane in ("gpt-6.1-sol", "gpt-5.6-sol", "gpt-5.6-terra"):
            with self.subTest(withdrawn=lane):
                self.assertEqual(migration[lane], dict(withdrawn, candidate="gpt-6.3-astra" if lane.endswith("terra") else "gpt-6.2-sol"))
        # The class A work of the two Luna lanes went to claude-haiku-5-5.
        for lane in ("gpt-6-luna", "gpt-5.6-luna"):
            with self.subTest(withdrawn=lane):
                self.assertEqual(migration[lane], {"candidate": "claude-haiku-5-5", "status": "held-withdrawn-by-owner"})
        self.assertNotIn("gpt-6-sol", {v["candidate"] for v in migration.values()})
        self.assertEqual(migration["grok-4.6"], {"candidate": "grok-4.7", "status": "pending-quota-and-canary"})
        certificate = {k for k, v in migration.items() if v["status"] == "pending-transport-and-certificate"}
        # 2026-10-12: D-99 added claude-haiku-5-5; D-101 withdrew every GPT lane except gpt-6-astra and
        # returned the Daybreak key to its own keep-* pin.
        self.assertEqual(certificate, {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5", "claude-sonnet-5-5",
                                       "claude-haiku-5-5"})
        section = catalog_map_section("Lane migration pending")
        rows = {line.split("|")[1].strip(): line for line in section.splitlines() if line.startswith("| `")}
        pending = " ".join(section.split())
        self.assertIn("launch.requested", pending)
        self.assertIn("2026-10-04", pending)
        self.assertIn("`claude-opus-5-5`", pending)
        self.assertIn("`pending-transport-and-certificate`", rows["`claude-opus-5-5`"])
        self.assertNotIn("pending-transport-and-canary", rows["`claude-opus-5-5`"])
        # The table row of a withdrawn lane states its held status, not a pending route.
        for lane in ("gpt-6.1-sol", "gpt-6-luna"):
            with self.subTest(row=lane):
                self.assertIn("`held-withdrawn-by-owner`", rows["`" + lane + "`"])
                self.assertNotIn("pending-", rows["`" + lane + "`"])

    def test_simon_261005_class_a_uses_current_lanes_canary_passed_pending_certificate(self):
        # Simon 2026-10-05 ("5.5로 전환해"): class A moves to the current-generation lanes, added
        # beside the legacy keys like D-67. Both passed the read-only canary (D-91, run_0a369252175f)
        # but are not running lanes until the launch certificate exists.
        lanes = ast.literal_eval(module_literal("routing.py", "LANES"))
        classes = ast.literal_eval(module_literal("routing.py", "CLASS_LANES"))
        # D-99 (2026-10-12) put claude-haiku-5-5 into class A; D-101 (same day, Simon's directive)
        # withdrew gpt-6-luna, so Haiku leads and Sonnet 5.5 and Opus 5.5 follow in the same order.
        self.assertEqual([lane for lane in classes["A"] if lane != "claude-haiku-5-5"],
                         ["claude-sonnet-5-5", "claude-opus-5-5"])
        listed = {lane for order in classes.values() for lane in order}
        listed |= set(ast.literal_eval(module_literal("routing.py", "PROCESS_LANES"))["coding"])
        for legacy in ("gpt-5.6-luna", "claude-sonnet-5", "gpt-6-luna"):
            with self.subTest(legacy=legacy):
                self.assertIn(legacy, lanes)  # ledger.py rejects rows whose lane is not in LANES.
                self.assertNotIn(legacy, listed)
                self.assertIn("원장 호환용(우선순위 밖)", lanes[legacy]["ctx"])
        # lane: (vendor, std, top, efforts Orca 1.4.218 accepts). The gpt-6-luna key keeps its lane
        # facts for ledger rows even though D-101 withdrew it from routing.
        expected = {
            "claude-sonnet-5-5": ("claude", "medium", "high", ("low", "medium", "high", "xhigh", "max")),
            "gpt-6-luna": ("codex", "low", "medium", ("minimal", "low", "medium", "high", "xhigh")),
        }
        migration = self.m.load_registry()["legacy_lane_migration"]
        for lane, (vendor, std, top, orca) in expected.items():
            with self.subTest(lane=lane):
                spec = lanes[lane]
                self.assertEqual((spec["cli"], spec["vendor"], spec["effort_style"], spec["dispatch"]),
                                 (vendor, vendor, "flag", "orca"))
                self.assertEqual((spec["std"], spec["top"], spec["orca_efforts"]), (std, top, orca))
                self.assertNotIn("quota_bucket", spec)  # Sonnet 5.5 uses the general claude weekly quota.
        self.assertEqual(migration["claude-sonnet-5-5"],
                         {"candidate": "claude-sonnet-5-5", "status": "pending-transport-and-certificate"})
        self.assertEqual(migration["claude-sonnet-5"],
                         {"candidate": "claude-sonnet-5-5", "status": "pending-transport-and-certificate"})
        # D-101: withdrawn by the owner, not for a defect. The D-91 canary passed and stays on record.
        for lane in ("gpt-6-luna", "gpt-5.6-luna"):
            self.assertEqual(migration[lane], {"candidate": "claude-haiku-5-5", "status": "held-withdrawn-by-owner"})
        self.assertIn("결함 아님", lanes["gpt-6-luna"]["ctx"])
        section = catalog_map_section("Lane migration pending")
        rows = {line.split("|")[1].strip(): line for line in section.splitlines() if line.startswith("| `")}
        blocked = next(b for b in section.split("\n- ") if "ORCA_UNREGISTERED_PROCESS_OR_MODEL" in b)
        blocked = blocked.split("ORCA_UNREGISTERED_PROCESS_OR_MODEL")[0]
        self.assertIn("`pending-transport-and-certificate`", rows["`claude-sonnet-5-5`"])
        self.assertNotIn("pending-transport-and-canary", rows["`claude-sonnet-5-5`"])
        self.assertIn("`held-withdrawn-by-owner`", rows["`gpt-6-luna`"])
        for lane in expected:
            with self.subTest(row=lane):
                self.assertNotIn("`" + lane + "`", blocked)
        self.assertIn("run_0a369252175f", " ".join(section.split()))

    def test_task_fit_policy_owner_ranking(self):
        # D-143 (2026-12-13, Simon's ranking editor), D-150 (rank.5, Simon's picks from the D-147 report) and
        # D-151 (rank.6: Sol low -> medium on CODE_SIMPLE and CODE_FIX, where low sat under the quality floor):
        # Simon chose every rank and effort. The table orders candidates only; measured included usage and
        # measured capability decide at plan time, so the notes state the orchestration structure and make no
        # availability claims.
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        # D-153 (rank.7): a generation swap only. Opus 5.6, Sonnet 5.6 and Gemini Helium take the seats of
        # Opus 5.5, Sonnet 5.5 and Hydrogen at the same ranks and efforts.
        self.assertEqual(policy["version"], "2026-12-23-rank.7")
        start, end = (datetime.fromisoformat(policy[k]) for k in ("checked_at", "valid_until"))
        self.assertEqual(end - start, timedelta(days=7))
        self.assertFalse([row for rows in profiles_of(policy) for row in rows if "argon" in str(row)])
        profiles = policy["profiles"]

        def rank(task, number):
            return [(row.get("model") or row["tool"]) + "@" + "/".join(row.get("efforts", ["any"]))
                    for row in profiles[task] if row["rank"] == number]

        def order(task):
            return [rank(task, n) for n in range(1 + max(row["rank"] for row in profiles[task]))]
        astra, sol = "gpt-6.3-astra", "gpt-6.2-sol"
        opus, fable, sonnet, haiku = "claude-opus-5-6", "claude-fable-5-2", "claude-sonnet-5-6", "claude-haiku-5-5"
        neon, carbon, hydrogen = "gemini-4-neon", "gemini-4-carbon", "gemini-helium"
        expected = {
            "PLAN_ARCHITECTURE": [[astra + "@xhigh", carbon + "@high"], [fable + "@high"], [opus + "@xhigh", neon + "@high"]],
            "REASONING_ABSTRACT": [[astra + "@xhigh", carbon + "@high"], [fable + "@high"], [neon + "@high", opus + "@xhigh"]],
            "CODE_COMPLEX": [[opus + "@xhigh"], [astra + "@xhigh"], [fable + "@high", neon + "@high"]],
            "CODE_NEW": [[astra + "@xhigh"], [sonnet + "@xhigh"], [sol + "@medium"]],
            "CODE_FIX": [[astra + "@xhigh", opus + "@high"], [sol + "@medium"], [neon + "@high"]],
            "CODE_CLEANUP": [[astra + "@high", sonnet + "@high"], [sol + "@high"], [hydrogen + "@medium"]],
            "CODE_SIMPLE": [[sonnet + "@medium", sol + "@medium"], [hydrogen + "@medium"], [haiku + "@medium"]],
            "CODE_REVIEW": [[sol + "@high", neon + "@high"], [opus + "@high"], [hydrogen + "@medium"]],
            "CODE_REVIEW_FINAL": [[astra + "@xhigh", carbon + "@high"], [opus + "@xhigh"], [fable + "@high"]],
            "RESEARCH": [[opus + "@high"], [fable + "@high"], [sonnet + "@medium"]],
            "AGENTIC": [[opus + "@xhigh"], [sonnet + "@xhigh"], [fable + "@high"]],
            "WRITING": [[neon + "@medium"], [astra + "@medium"]],
            "KOREAN_DOC": [[sol + "@xhigh", opus + "@high"]],
            "KOREAN_PROSE": [["gemini-4-neon-medium@any"], ["gemini-4-carbon-medium@any"], [opus + "@medium"]],
            "BULK_LIGHT": [[hydrogen + "@medium", haiku + "@low"], [sol + "@low"], [sonnet + "@medium"]],
            "DESIGN_UI": [[opus + "@high"], [astra + "@high"], [fable + "@high", neon + "@high"]],
            "VISION": [[opus + "@medium"], [fable + "@high"], [haiku + "@medium"]],
        }
        for task, value in expected.items():
            with self.subTest(task=task):
                self.assertEqual(order(task), value)
        self.assertEqual([row["tool"] for row in profiles["COMPUTER_USE"]],
                         ["dots", "playwright", "codex-computer-use", "computer-use"])
        # D-149: the ChatGPT web lane first; Codex image_gen only when the request names it.
        self.assertEqual([(row["tool"], row["rank"], row["basis"]) for row in profiles["IMAGE_GENERATION"]],
                         [("chatgpt-web", 0, ["D-149"]), ("codex-image", 1, ["D-121"]), ("host-image", 2, ["D-32"])])
        # Single-vendor first ranks are Simon's choice; vendor balance (D-141) starts at their second rank.
        vendor = lambda name: name.split("-", 1)[0]
        single = {task for task, rows in profiles.items() if all("model" in r for r in rows)
                  and len({vendor(r["model"]) for r in rows if r["rank"] == 0}) == 1}
        self.assertEqual(single, {"CODE_COMPLEX", "CODE_NEW", "RESEARCH", "AGENTIC", "WRITING", "DESIGN_UI", "VISION"})
        # Every Gemini row has an agy lane that takes the task at the ranked effort, and every lane serves a row:
        # the lanes follow the table (D-150), so a lane nobody ranks is dead weight in every snapshot.
        import agy_lanes
        self.assertFalse([(task, row["model"]) for task, rows in profiles.items() for row in rows
                          if row.get("model", "").startswith("gemini-") and not row.get("efforts")])
        seats = {(row["model"] + "-" + effort, task) for task, rows in profiles.items() for row in rows
                 if row.get("model", "").startswith("gemini-") for effort in row["efforts"]}
        lanes = {(slug, task) for slug, tasks in agy_lanes.ADVISORY_MODELS.items() for task in tasks}
        self.assertEqual([slug for slug, tasks in agy_lanes.ADVISORY_MODELS.items() if not tasks], [])
        self.assertEqual(seats - {(slug, "KOREAN_PROSE") for slug in agy_lanes.PROSE_MODELS}, lanes)
        self.assertEqual(tuple(row["tool"] for row in profiles["KOREAN_PROSE"] if "tool" in row), agy_lanes.PROSE_MODELS)
        notes = " ".join(policy["notes"])
        for needle in ("D-143", "D-150", "오케스트레이션 구조", "실제 포함 사용량", "selection.skipped"):
            self.assertIn(needle, notes)
        for claim in ("못 쓴다", "쓸 수 없", "바로 사용", "후보가 없", "포함되지 않", "not included"):
            self.assertNotIn(claim, notes)

    def test_d106_coding_lane_and_opus_xhigh_only_inside_coding(self):
        # D-106 (Simon, 2026-10-18): complex coding = Opus 5.5 xhigh, Sonnet 5.5 is for simple coding.
        import routing
        # D-125 (2026-11-16) moved the Fable seat to its successor claude-fable-5-2; the order is unchanged.
        self.assertEqual(routing.PROCESS_LANES["coding"],
                         ["claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5"])
        self.assertEqual(routing.PROCESS_EFFORTS, {"coding": {"claude-opus-5-5": "xhigh"}})
        opus = "claude-opus-5-5"
        for falsifiable in (False, True):
            with self.subTest(falsifiable=falsifiable):
                self.assertEqual(routing.effort_for(opus, falsifiable, proc="coding"), "xhigh")
        # Outside coding the Opus ladder (high / max) is unchanged.
        self.assertEqual((routing.effort_for(opus, False), routing.effort_for(opus, True)), ("high", "max"))
        self.assertEqual(routing.effort_for(opus, False, proc="research-deep"), "high")
        self.assertEqual(routing.validate_effort(opus, "xhigh", proc="coding"), "xhigh")
        with self.assertRaises(ValueError):
            routing.validate_effort(opus, "xhigh")
        with self.assertRaises(ValueError):
            routing.validate_effort(opus, "xhigh", proc="research-deep")
        argv = routing.dispatch_argv(opus, "xhigh", "t", "n", "current", proc="coding")
        self.assertEqual(argv[argv.index("--effort") + 1], "xhigh")
        coding = [{"proc": "coding", "class": "B", "lane": opus, "effort": "xhigh", "writes": True}]
        ok, violations, _ = routing.validate_plan(coding)
        self.assertNotIn("EFFORT_NOT_ALLOWED", violations)
        other = [{"proc": "research-deep", "class": "B", "lane": opus, "effort": "xhigh"}]
        self.assertIn("EFFORT_NOT_ALLOWED", routing.validate_plan(other)[1])
        # Sonnet stays allowed in coding (simple coding), and every coding lane is still Claude (G1).
        self.assertTrue(all(routing.LANES[l]["vendor"] == "claude" for l in routing.PROCESS_LANES["coding"]))
        self.assertEqual(routing.lanes_for_proc("coding")[0], opus)

    def test_catalog_map_states_lane_dispositions_and_legacy_routing_as_built(self):
        migration = self.m.load_registry()["legacy_lane_migration"]
        keep = sorted(k for k, v in migration.items() if v["status"].startswith("keep-"))
        # D-90: a held migration is stopped with written resume conditions.
        held = sorted(k for k, v in migration.items() if v["status"].startswith("held-"))
        self.assertEqual(len(keep) + len(held)
                         + sum(v["status"].startswith("pending-") for v in migration.values()),
                         len(migration))
        self.assertTrue(keep)
        # Simon's 2026-10-05 instruction resumed the first held entry (claude-sonnet-5, D-90).
        # D-101 (2026-10-12) holds the five GPT lanes the owner withdrew; the Daybreak key is a keep-*
        # pin again. The held-* checks below stay generic for any future hold.
        # D-142 (2026-12-13) holds gpt-6.2-astra as well: GPT-6.3 Astra took its seats.
        self.assertEqual(held, ["gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra", "gpt-6-astra", "gpt-6-luna", "gpt-6.1-sol", "gpt-6.1-terra",
                                "gpt-6.2-astra"])
        self.assertEqual(set(held), ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANES")))
        # D-125 (2026-11-16): the two successors keep their predecessors' statuses.
        self.assertEqual(keep, ["claude-fable-5-1", "claude-fable-5-2", "gemini-3.8-flash", "gemini-4-argon",
                                "gemini-4-carbon", "gemini-4-hydrogen", "gemini-4-neon", "gemini-helium",
                                "gpt-daybreak-blue-latest"])
        pending = " ".join(catalog_map_section("Lane migration pending").split())
        self.assertNotIn("every `legacy_lane_migration` entry is still pending", pending)
        for model_id in keep:
            with self.subTest(keep=model_id):
                self.assertIn("`" + model_id + "`", pending)
        for model_id in held:
            with self.subTest(held=model_id):
                self.assertIn("`" + model_id + "`", pending)
                self.assertIn("`" + migration[model_id]["status"] + "`", pending)
                self.assertIn("재개 조건", pending)
        # Host routes can pick a legacy model; the map must not say registration never routes.
        text = (REFERENCES / "model-catalog-map.md").read_text(encoding="utf-8")
        self.assertNotIn("Registration is not routing", text)
        self.assertIn("generation: legacy", " ".join(catalog_map_section("Registered legacy entries").split()))

    def test_d101_gpt_side_is_astra_xhigh_only_in_every_active_routing_position(self):
        # D-101 (2026-10-12, Simon: "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh."):
        # inventory guard. It fails if any active routing position, output rule, eval probe or task-fit
        # row names a Codex-vendor lane other than gpt-6-astra. The one allowed exception is the
        # deprecated Daybreak alias as the fixed security-artifact-gate pin.
        lanes = ast.literal_eval(module_literal("routing.py", "LANES"))
        classes = ast.literal_eval(module_literal("routing.py", "CLASS_LANES"))
        process_lanes = ast.literal_eval(module_literal("routing.py", "PROCESS_LANES"))
        fixed = {p[0]: p[3] for p in ast.literal_eval(module_literal("routing.py", "PROCESSES")) if p[3]}
        coordinator = ast.literal_eval(module_literal("routing.py", "COORDINATOR"))
        rules = ast.literal_eval(module_literal("routing.py", "OUTPUT_RULES"))
        withdrawn = ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANES"))
        deprecated = ast.literal_eval(module_literal("routing.py", "DEPRECATED_LANES"))
        pins = ast.literal_eval(module_literal("routing.py", "DEPRECATED_LANE_PINS"))
        pinned_effort = ast.literal_eval(module_literal("routing.py", "EFFORT_PINNED"))
        astra, daybreak, gate = "gpt-6.3-astra", "gpt-daybreak-blue-latest", "security-artifact-gate"
        codex = {lane for lane, spec in lanes.items() if spec["vendor"] == "codex"}

        # Every Codex key is exactly one of: the single working lane, the deprecated gate alias, withdrawn.
        self.assertEqual(withdrawn, {"gpt-6.2-astra", "gpt-6-astra", "gpt-6.1-terra", "gpt-6.1-sol", "gpt-6-luna", "gpt-5.6-sol", "gpt-5.6-terra",
                                     "gpt-5.6-luna"})
        self.assertEqual(deprecated, {daybreak})
        self.assertEqual(codex, {astra, "gpt-6.2-sol"} | deprecated | withdrawn)
        self.assertFalse(withdrawn & deprecated)
        self.assertEqual(pins, {daybreak: gate})
        # D-130 (2026-11-16): gpt-6.1-sol stands again in two processes only, also pinned to xhigh.
        scopes = ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANE_SCOPES"))
        self.assertEqual(scopes, {})
        # D-142: the withdrawn gpt-6.2-astra keeps its xhigh pin for ledger replays.
        self.assertEqual(pinned_effort, {"gpt-6-astra": "xhigh", astra: "xhigh", "gpt-6.2-astra": "xhigh", "gpt-6.1-sol": "xhigh"})
        self.assertEqual((lanes["gpt-6.1-sol"]["std"], lanes["gpt-6.1-sol"]["top"]), ("xhigh", "xhigh"))
        self.assertEqual((lanes[astra]["std"], lanes[astra]["top"]), ("xhigh", "xhigh"))
        self.assertEqual(lanes[astra]["orca_efforts"][-1], "xhigh")

        positions = {"class " + name + " #" + str(i + 1): lane
                     for name, order in classes.items() for i, lane in enumerate(order)}
        positions.update({"process " + name + " #" + str(i + 1): lane
                          for name, order in process_lanes.items() for i, lane in enumerate(order)})
        positions.update({"fixed " + proc: lane for proc, (lane, _effort) in fixed.items()})
        positions["coordinator"] = coordinator[0]
        positions.update({"output rule " + lane: lane for lane in rules})
        probes = json.loads((SCRIPT.parent.parent / "eval" / "probes.json").read_text(encoding="utf-8"))["probes"]
        positions.update({"probe " + probe["id"] + " #" + str(i + 1): lane
                          for probe in probes for i, lane in enumerate(probe["lanes"])})
        self.assertGreater(len(positions), 100)  # the sweep really covers the tables.
        for where, lane in sorted(positions.items()):
            with self.subTest(position=where, lane=lane):
                self.assertIn(lane, lanes)
                self.assertNotIn(lane, withdrawn)
                if lanes[lane]["vendor"] == "codex" and lane not in (astra, "gpt-6.2-sol"):
                    # The only exception: Daybreak as the fixed gate, and its gate output rule.
                    self.assertEqual(lane, daybreak)
                    self.assertIn(where, ("fixed " + gate, "output rule " + daybreak))
        # Fixed efforts: every GPT position that names an effort names xhigh.
        self.assertEqual(coordinator, (astra, "xhigh"))
        self.assertEqual(fixed["security-bizlogic-2nd"], (astra, "xhigh"))
        self.assertEqual(fixed[gate], (daybreak, "xhigh"))

        # Final class lists (D-101). B, A-verify and D are unchanged. Coding is Opus -> Fable -> Sonnet
        # under D-106 (Simon, 2026-10-18); it is still Claude only, so the gates stay on another vendor.
        self.assertEqual(classes["A"], ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"])
        # D-125 (2026-11-16) replaced the Fable, Grok and Gemini seats with their successors in place.
        self.assertEqual(classes["B"], [astra, "claude-fable-5-2", "claude-opus-5-5"])
        self.assertEqual(classes["A-verify"], [astra, "claude-fable-5-2", "claude-opus-5-5"])
        self.assertEqual(classes["C-realtime"], ["grok-4.7", "claude-opus-5-5", astra])
        self.assertEqual(classes["C-platform"], ["gemini-helium", "claude-opus-5-5", astra])  # D-153
        self.assertEqual(classes["D"], ["claude-opus-5-5"])
        self.assertEqual(process_lanes["coding"], ["claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5"])
        # A quota demotion past gpt-6-astra lands on a Claude lane, never on another GPT lane.
        for name, order in classes.items():
            if astra in order[:-1]:
                with self.subTest(demotion=name):
                    self.assertEqual(lanes[order[order.index(astra) + 1]]["vendor"], "claude")

        # Task-fit rows: an OpenAI model row is gpt-6-astra at xhigh, or gpt-6.1-sol at xhigh in the
        # two D-130 rows.
        registry = self.m.load_registry()
        vendor_of = {m["id"]: m["vendor"] for m in registry["models"]}
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        gpt_rows = 0
        for profile, entries in policy["profiles"].items():
            for entry in entries:
                if "model" not in entry:
                    continue  # Tool transports (D-121 image, D-126 prose).
                with self.subTest(profile=profile, model=entry["model"]):
                    self.assertIn(entry["model"], vendor_of)
                    self.assertNotIn(entry["model"], withdrawn | deprecated)
                    if vendor_of[entry["model"]] == "openai":
                        gpt_rows += 1
                        self.assertIn(entry["model"], {astra, "gpt-6.2-sol"})
        self.assertGreaterEqual(gpt_rows, 12)

        # Withdrawn keys stay readable for ledger rows and say why they are out.
        for lane in sorted(withdrawn):
            with self.subTest(withdrawn=lane):
                self.assertIn("원장 호환용(우선순위 밖)", lanes[lane]["ctx"])
                self.assertEqual(evaluator_vendors()[lane], "codex")
                self.assertEqual(registry["legacy_lane_migration"][lane]["status"], "held-withdrawn-by-owner")
                self.assertIn(registry["legacy_lane_migration"][lane]["candidate"], {astra, "gpt-6.2-sol", "claude-haiku-5-5"})
        # Withdrawal is a routing decision, not a provider fact: the models stay active in the registry.
        models = {m["id"]: m for m in registry["models"]}
        for lane in sorted(withdrawn):
            self.assertEqual(models[lane]["lifecycle"], "active")

    def test_d101_artifact_gate_returns_to_daybreak_as_the_only_deprecated_position(self):
        # D-101 (2026-10-12, Simon: "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자."):
        # the artifact gate is the deprecated Daybreak alias again. The provider fact and the central
        # planner block are untouched; Opus is not a gate lane (the D-102 fallback is gpt-6-astra).
        lanes = ast.literal_eval(module_literal("routing.py", "LANES"))
        classes = ast.literal_eval(module_literal("routing.py", "CLASS_LANES"))
        coding = ast.literal_eval(module_literal("routing.py", "PROCESS_LANES"))["coding"]
        fixed = {p[0]: p[3] for p in ast.literal_eval(module_literal("routing.py", "PROCESSES")) if p[3]}
        gate = "gpt-daybreak-blue-latest"
        self.assertEqual(fixed["security-artifact-gate"], (gate, "xhigh"))
        self.assertEqual(fixed["security-bizlogic-2nd"], ("gpt-6.3-astra", "xhigh"))
        # G1_SEC_SAME_MODEL: the two gates are different models. G1: both are Codex and the coding
        # lanes are Claude only, so the gate never grades its own vendor's work.
        self.assertNotEqual(fixed["security-artifact-gate"][0], fixed["security-bizlogic-2nd"][0])
        gate_vendors = {lanes[fixed[p][0]]["vendor"] for p in ("security-artifact-gate", "security-bizlogic-2nd")}
        self.assertEqual(gate_vendors, {"codex"})
        self.assertFalse({lanes[lane]["vendor"] for lane in coding} & gate_vendors)
        self.assertEqual(lanes[gate]["orca_efforts"][-1], "xhigh")  # the pinned effort is the Orca cap.

        # The alias holds no other position.
        elsewhere = {lane for order in classes.values() for lane in order} | set(coding)
        elsewhere |= {lane for proc, (lane, _effort) in fixed.items() if proc != "security-artifact-gate"}
        elsewhere.add(ast.literal_eval(module_literal("routing.py", "COORDINATOR"))[0])
        self.assertNotIn(gate, elsewhere)
        self.assertEqual(ast.literal_eval(module_literal("routing.py", "DEPRECATED_LANES")), {gate})
        self.assertIn("deprecated", lanes[gate]["ctx"])
        self.assertIn("게이트 고정 전용", lanes[gate]["ctx"])
        rules = ast.literal_eval(module_literal("routing.py", "OUTPUT_RULES"))
        self.assertNotIn("gpt-6.1-sol", rules)  # the gate's output rule moved back with the gate.
        self.assertIn("GATE: BLOCK", rules[gate]["allow"])
        self.assertIn("FAIL", rules[gate]["deny"])
        self.assertIn("LANE_DEPRECATED", rules[gate]["deny"])
        self.assertIn("references/security-artifact-gate.md",
                      SCRIPT.with_name("routing.py").read_text(encoding="utf-8"))

        data = self.m.load_registry()
        self.assertEqual(data["version"], "2026-12-23.1")
        # D-138: docs.x.ai 301s to docs.grok.com; no xAI source keeps the old host.
        xai = [url for key, url in data["sources"].items() if key.startswith("x_")]
        self.assertEqual(len(xai), 6)
        self.assertTrue(all(url.startswith("https://docs.grok.com/") for url in xai), xai)
        self.assertEqual((data["checked_at"], data["data_as_of"]), ("2026-11-16T00:08:40+09:00", "2026-12-23"))
        models = {m["id"]: m for m in data["models"]}
        self.assertEqual(models[gate]["lifecycle"], "deprecated")  # the move does not revive the alias.
        migration = data["legacy_lane_migration"]
        self.assertEqual(migration[gate], {"candidate": gate, "status": "keep-security-pin-resolve-per-run"})
        # MODEL_NOT_ACTIVE is unchanged: the packaged registry still blocks an alias candidate.
        observed_at = data["checked_at"]
        trial = candidate(model=gate, resolved_model="gpt-5.6-sol", observed_at=observed_at,
                          resolution_observed_at=observed_at, resolution_evidence="model/list",
                          billing={"mode": "unknown", "account_ref": "seat-a"},
                          quota={"used_pct": None, "observed_at": observed_at},
                          access_proof={"program": "daybreak_blue", "verified": True, "observed_at": observed_at,
                                        "evidence": "authorized catalog", "account_ref": "seat-a"})
        out = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        self.assertEqual(out["registry_errors"], ["MODEL_NOT_ACTIVE"])
        self.assertFalse(out["available"])
        # Both canary records stay: D-98 as history, D-101 as the current evidence.
        self.assertTrue(any(n.startswith("D-98(") and "ctx_ff39c4a979ba" in n for n in data["notes"]))
        note = next(n for n in data["notes"] if n.startswith("D-101("))
        for needle in ("gpt 6.1 sol은 너무 느려서 빼기로 결정", "보안게이트는 데이브레이크로 할려했는데 그게 안돼면 opus 5.5로 하자.",
                       "gpt 쪽은 astra 말고는 쓰지마. gpt 를 넣어야한다면 astra xhigh.",
                       "run_b08adccb4ec8", "ctx_41243c1a0d26", "launch.requested == launch.effective",
                       "CWE-89", "CWE-78", "CWE-22", "CWE-502", "MODEL_NOT_ACTIVE", "심은 샘플 1건",
                       "예고 없이 사라질 수 있다", "'GPT-5'", "결함 때문이 아니다", "D-91 canary",
                       "held-withdrawn-by-owner", "재개 조건", "canary 를 돌리지 않은 것", "구현하지 않았다",
                       "G1 과 충돌", "Simon 의 판정이 필요하다"):
            with self.subTest(note=needle):
                self.assertIn(needle, note)
        section = " ".join(catalog_map_section("Lane migration pending").split())
        for needle in ("D-101", "ctx_41243c1a0d26", "`held-withdrawn-by-owner`", "재개 조건",
                       "`keep-security-pin-resolve-per-run`", "D-98", "ctx_ff39c4a979ba"):
            with self.subTest(section=needle):
                self.assertIn(needle, section)

    def test_d101_gate_reference_states_the_rubric_fail_closed_rules_and_the_d102_fallback(self):
        # The rules are a written contract for whoever reads the gate output; no script parses it.
        path = REFERENCES / "security-artifact-gate.md"
        self.assertTrue(path.is_file(), "security artifact gate reference is missing")
        raw = path.read_text(encoding="utf-8")
        text = " ".join(raw.split())
        self.assertIn("**`gpt-daybreak-blue-latest` @ `xhigh`**", text)
        self.assertNotIn("**`gpt-6.1-sol` @ `xhigh`**", text)
        pinned = text.split("## Pinned lane", 1)[1].split("## Before each run", 1)[0]
        for needle in ("D-101", "Simon's directive", "gpt 6.1 sol은 너무 느려서 빼기로 결정",
                       "The alias works on this account today", "still marks the alias deprecated",
                       "`MODEL_NOT_ACTIVE`", "cannot route this gate to Daybreak", "**LANE_DEPRECATED**",
                       "Anywhere else it is still rejected", "`keep-security-pin-resolve-per-run`"):
            with self.subTest(pinned=needle):
                self.assertIn(needle, pinned)
        for cwe in ("CWE-89", "CWE-78", "CWE-22", "CWE-502", "CWE-798", "CWE-327", "CWE-918"):
            with self.subTest(rubric=cwe):
                self.assertIn("| " + cwe + " |", raw)
        rubric = text.split("## Rubric", 1)[1].split("## Required output", 1)[0]
        self.assertIn("Authentication or authorization bypass", rubric)
        self.assertIn("Unsafe file or permission handling", rubric)
        shape = text.split("## Required output", 1)[1].split("## Fail-closed rules", 1)[0]
        self.assertIn("The first line is exactly `GATE: BLOCK` or `GATE: PASS`", shape)
        self.assertIn("one finding per line: `CWE-<n> | <location> | <reason>`", shape)
        rules = text.split("## Fail-closed rules", 1)[1].split("## Fallback:", 1)[0]
        self.assertIn("**FAIL, never PASS**", rules)
        for needle in ("**Empty output**", "**Refusal or blocked output**", "**Missing first line**",
                       "**Ambiguous verdict**", "Do not read silence as a pass",
                       "never a reason to ask the fallback for a second opinion",
                       "Nothing in the scripts parses gate output today"):
            with self.subTest(rule=needle):
                self.assertIn(needle, rules)
        self.assertIn("The gate never grades work made by its own vendor", text)
        # Before each run: the catalog check. A missing alias sends the gate to the fallback through a
        # re-plan; an empty or blocked output after a run is a FAIL, not a fallback.
        before = text.split("## Before each run", 1)[1].split("## Rubric", 1)[0]
        for needle in ("~/.codex/models_cache.json", "still listed", "no retirement or upgrade entry",
                       "Daybreak cannot stand", "Do not start the gate on it", "`available: false`",
                       "the gate **FAILS**", "It never passes", "empty or blocked",
                       "not a reason to hand the same run to the fallback",
                       "No script performs this catalog check today"):
            with self.subTest(before=needle):
                self.assertIn(needle, before)
        # D-102: the fallback is decided. The document states when it opens, what stays guarded and its limits.
        self.assertNotIn("## Open item", text)
        self.assertNotIn("Needs Simon's ruling", text)
        fallback = text.split("## Fallback:", 1)[1].split("## Replacement rule", 1)[0]
        for needle in ("**Decided and implemented.**", "D-102", "Simon's ruling", "`FIXED_FALLBACKS`",
                       "The pin does not move", "(a) `claude-opus-5-5`", "Not chosen",
                       "(b) `gpt-6-astra` takes both security gates", "**Chosen.**",
                       "A host cannot ask for the fallback",
                       "`GATE_UNAVAILABLE_REASONS`", "`MODEL_NOT_ACTIVE`", "`MODEL_UNAVAILABLE`",
                       "`available: false`", "The planner drops a `gate_fallback` field",
                       "A quota state, a stale registry or a gate verdict",
                       "**G1_SEC_SAME_MODEL is waived in exactly one state**", "**G1 is not waived.**",
                       "`FIXED_LANE_UNAVAILABLE`", "`ORCA_GATE_FALLBACK_INVALID`",
                       "no longer independent checks", "not a cyber-specialised model",
                       "trusts a runtime candidate like every other observation",
                       "not checked against the pin or the fallback"):
            with self.subTest(fallback=needle):
                self.assertIn(needle, fallback)
        # The reasons the document lists are the ones the planner accepts.
        spec = importlib.util.spec_from_file_location("vibe_orchestrate_gate_reasons", SCRIPT.with_name("orchestrate.py"))
        orchestrate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orchestrate)
        for reason in sorted(orchestrate.GATE_UNAVAILABLE_REASONS):
            with self.subTest(reason=reason):
                self.assertIn("`" + reason + "`", fallback)
        replacement = text.split("## Replacement rule", 1)[1].split("## Canary records", 1)[0]
        for needle in ("newer cyber model", "~/.codex/models_cache.json", "same seeded canary",
                       "tier-1 record", "No automatic promotion"):
            with self.subTest(replacement=needle):
                self.assertIn(needle, replacement)
        canary = text.split("## Canary records", 1)[1]
        for needle in ("run_3607f8833d7e", "ctx_56f442610119", "\"unknown\"",
                       "run_b08adccb4ec8", "ctx_41243c1a0d26", "run_8f7a27febc38", "ctx_ff39c4a979ba",
                       "`launch.requested == launch.effective`", "`GATE: BLOCK`", "one seeded sample",
                       "not proof of parity", "about 30 seconds", "\"GPT-5\"", "may disappear without notice",
                       "not because of a defect"):
            with self.subTest(canary=needle):
                self.assertIn(needle, canary)
        # validate_skill E012: a reference file must not link to another reference file.
        self.assertNotRegex(raw, r"\]\((?!https?://)[^)]*\)")
        skill = (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("(references/security-artifact-gate.md)", skill)

    def test_d99_haiku_55_is_registered_with_both_price_tiers(self):
        # D-99 (2026-10-12): facts re-read from the official pages; the price depends on prompt length.
        data = self.m.load_registry()
        haiku = next(m for m in data["models"] if m["id"] == "claude-haiku-5-5")
        self.assertEqual((haiku["surface"], haiku["vendor"], haiku["lifecycle"], haiku["id_namespace"]),
                         ("claude", "anthropic", "active", "provider-api"))
        self.assertNotIn("generation", haiku)
        self.assertEqual((haiku["released_at"], haiku["retirement_not_before"]), ("2026-10-07", "2027-10-07"))
        self.assertEqual((haiku["context_tokens"], haiku["max_output_tokens"]), (1000000, 128000))
        self.assertEqual(haiku["api_efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual((haiku["thinking"], haiku["aliases"]), ("adaptive", ["haiku"]))
        self.assertIn("2.1.293", haiku["transport_note"])
        self.assertIn("default effort is medium", haiku["transport_note"])
        pricing = haiku["pricing"]
        self.assertEqual(pricing["scope"], "direct-api-standard-usd-per-million-tokens")
        # Prompts up to 100,000 tokens pay the base prices.
        self.assertEqual((pricing["input"], pricing["cached_input"], pricing["output"]), ("0.1", "0.01", "0.5"))
        # Prompts over 100,000 tokens pay the single tier: five times the base prices.
        self.assertEqual(pricing["tiers"], [{"above_input_tokens": 100000, "input": "0.5", "cached_input": "0.05",
                                             "output": "2.5", "cache_write": None}])
        for field in ("input", "cached_input", "output"):
            with self.subTest(field=field):
                self.assertEqual(Decimal(pricing["tiers"][0][field]), 5 * Decimal(pricing[field]))
        # Each tier has two cache-write durations; one field cannot hold both, so the note carries them.
        self.assertIsNone(pricing["cache_write"])
        for needle in ("over 100,000 tokens", "exactly 100,000 tokens pays the base prices",
                       "including cache reads and cache writes", "each request is priced on its own",
                       "$0.125/MTok", "$0.20/MTok", "$0.625/MTok", "$1/MTok"):
            with self.subTest(note=needle):
                self.assertIn(needle, pricing["note"])
        self.assertEqual((data["sources"]["cl_haiku55"], data["sources"]["cl_haiku55_news"]),
                         ("https://platform.claude.com/docs/en/models/haiku-5-5/overview",
                          "https://www.anthropic.com/claude-haiku-5-5"))
        self.assertTrue({"cl_haiku55", "cl_haiku55_news", "cl_models", "cl_effort", "cl_pricing",
                         "cl_lifecycle", "cl_billing"} <= set(haiku["sources"]))
        # Schema: the threshold is a non-negative integer and tier prices are finite numbers.
        for field, bad in (("above_input_tokens", "100000"), ("above_input_tokens", -1),
                           ("above_input_tokens", 100000.0), ("above_input_tokens", True),
                           ("input", "NaN"), ("output", "-2.5")):
            with self.subTest(field=field, bad=bad):
                broken = copy.deepcopy(data)
                entry = next(m for m in broken["models"] if m["id"] == "claude-haiku-5-5")
                entry["pricing"]["tiers"][0][field] = bad
                with self.assertRaises(ValueError):
                    self.m.validate_registry(broken)
        # The exact ID binds and efforts intersect; a public listing grants no billing or access.
        observed_at = haiku["routing_checked_at"]
        trial = candidate(surface="claude", model="claude-haiku-5-5", observed_at=observed_at,
                          provider_efforts=["low", "medium", "ultra"], transport_efforts=["low", "ultracode"],
                          quota={"used_pct": None, "observed_at": observed_at})
        out = self.m.constrain_runtime({"candidates": [trial]}, data, observed_at)["candidates"][0]
        self.assertEqual(out["registry_errors"], [])
        self.assertEqual((out["provider_efforts"], out["transport_efforts"]), (["low", "medium"], ["low"]))
        self.assertEqual(out["billing"], {"mode": "unknown", "verified": False})
        # The haiku alias varies by provider: without a fresh matching resolution it never dispatches.
        for resolved, expected in ((None, "ALIAS_RESOLUTION_UNVERIFIED"),
                                   ("claude-haiku-4-5", "MODEL_RESOLUTION_MISMATCH")):
            with self.subTest(resolved=resolved):
                alias = candidate(surface="claude", model="haiku", resolved_model=resolved, observed_at=observed_at,
                                  quota={"used_pct": None, "observed_at": observed_at})
                result = self.m.constrain_runtime({"candidates": [alias]}, data, observed_at)["candidates"][0]
                self.assertEqual(result["model"], "claude-haiku-5-5")
                self.assertFalse(result["available"])
                self.assertIn(expected, result["registry_errors"])

    def test_d99_class_a_adds_haiku_55_and_d101_makes_it_the_first_lane(self):
        # D-99: registered beside the other lanes after its canary (run_8f7a27febc38), then the
        # Claude-side first fallback. D-101 (same day, Simon's directive) withdrew gpt-6-luna, so it is
        # now the first class A lane. Sonnet 5.5 stays, and it is still not a running lane without the
        # certificate. No canary was run for the new order.
        lanes = ast.literal_eval(module_literal("routing.py", "LANES"))
        classes = ast.literal_eval(module_literal("routing.py", "CLASS_LANES"))
        coding = ast.literal_eval(module_literal("routing.py", "PROCESS_LANES"))["coding"]
        fixed = {p[0]: p[3] for p in ast.literal_eval(module_literal("routing.py", "PROCESSES")) if p[3]}
        new = "claude-haiku-5-5"
        self.assertEqual(classes["A"], [new, "claude-sonnet-5-5", "claude-opus-5-5"])
        # Class B, A-verify and D are untouched by D-99 (D-125 later moved their Fable seat to 5.2).
        self.assertEqual(classes["B"], ["gpt-6.3-astra", "claude-fable-5-2", "claude-opus-5-5"])
        self.assertEqual(classes["A-verify"], ["gpt-6.3-astra", "claude-fable-5-2", "claude-opus-5-5"])
        self.assertEqual(classes["D"], ["claude-opus-5-5"])
        elsewhere = {lane for name, order in classes.items() if name != "A" for lane in order} | set(coding)
        elsewhere |= {lane for lane, _effort in fixed.values()}
        self.assertNotIn(new, elsewhere)
        spec = lanes[new]
        self.assertEqual((spec["cli"], spec["vendor"], spec["effort_style"], spec["dispatch"]),
                         ("claude", "claude", "flag", "orca"))
        self.assertEqual((spec["std"], spec["top"]), ("low", "medium"))
        self.assertEqual(spec["orca_efforts"], ("low", "medium", "high", "xhigh", "max"))
        self.assertEqual(spec["orca_efforts"], lanes["claude-sonnet-5-5"]["orca_efforts"])
        self.assertNotIn("quota_bucket", spec)  # the general claude weekly quota.
        self.assertTrue(spec["ctx"].startswith("canary 통과 · 인증서 전"), spec["ctx"])
        self.assertEqual(evaluator_vendors()[new], "claude")

        data = self.m.load_registry()
        migration = data["legacy_lane_migration"]
        self.assertEqual(migration[new], {"candidate": new, "status": "pending-transport-and-certificate"})
        self.assertEqual(migration["claude-sonnet-5-5"],
                         {"candidate": "claude-sonnet-5-5", "status": "pending-transport-and-certificate"})
        note = next(n for n in data["notes"] if n.startswith("D-99("))
        for needle in ("run_8f7a27febc38", "ctx_cd78cf210447", "launch.requested == launch.effective",
                       "message.model claude-haiku-5-5", "2,3,5,6,7", "ERROR=5 WARN=7 INFO=9 DEBUG=3",
                       "선두 레인이 아니다", "Sonnet 5.5 는 그대로 남는다", "쿼터 절감은 미측정",
                       "별도 비교 근거가 필요하다"):
            with self.subTest(note=needle):
                self.assertIn(needle, note)
        section = catalog_map_section("Lane migration pending")
        rows = {line.split("|")[1].strip(): line for line in section.splitlines() if line.startswith("| `")}
        self.assertIn("`pending-transport-and-certificate`", rows["`" + new + "`"])
        self.assertIn("ctx_cd78cf210447", " ".join(section.split()))
        # A registry ID is no longer a CLI-only catalog name.
        self.assertNotIn(new, {row[1] for row in catalog_map_rows()})
        # D-99 left the shadow task-fit policy alone. D-101 named it in CODE_SIMPLE (rank 0); D-106
        # took it out again because no coding lane carries Haiku (class A keeps it first).
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        named = {profile for profile, entries in policy["profiles"].items()
                 if new in {entry.get("model") for entry in entries}}
        # D-127 ranked it first for the class A bulk type only; D-143 (Simon's ranking) named it nowhere;
        # D-150 (rank.5) ranks it as this session's subagent for simple code, bulk work and image reading.
        self.assertEqual(named, {"CODE_SIMPLE", "BULK_LIGHT", "VISION"})
        # Eval probes offer it for class A problems only.
        probes = json.loads((SCRIPT.parent.parent / "eval" / "probes.json").read_text(encoding="utf-8"))["probes"]
        for probe in probes:
            with self.subTest(probe=probe["id"]):
                self.assertEqual(new in probe["lanes"], probe["class"] == "A")


    def test_d125_latest_vendor_models_take_their_predecessors_seats(self):
        # D-125 (2026-11-16, Simon: latest per-vendor models chosen from official facts and public reports):
        # generation upgrades added beside the legacy keys (ADD_ALONGSIDE_KEEP_LEGACY). GPT stays Astra only.
        lanes = ast.literal_eval(module_literal("routing.py", "LANES"))
        classes = ast.literal_eval(module_literal("routing.py", "CLASS_LANES"))
        coding = ast.literal_eval(module_literal("routing.py", "PROCESS_LANES"))["coding"]
        rules = ast.literal_eval(module_literal("routing.py", "OUTPUT_RULES"))
        data = self.m.load_registry()
        models = {m["id"]: m for m in data["models"]}
        migration = data["legacy_lane_migration"]
        # D-153 (2026-12-23): Gemini Helium succeeds Hydrogen, so both Gemini keys now point at it.
        for old, new in (("claude-fable-5-1", "claude-fable-5-2"), ("grok-4.6", "grok-4.7"),
                         ("gemini-3.8-flash", "gemini-helium"), ("gemini-4-hydrogen", "gemini-helium")):
            with self.subTest(old=old):
                self.assertIn(old, lanes)  # ledger.py rejects rows whose lane is not in LANES.
                self.assertEqual(migration[old]["candidate"], new)
                self.assertEqual(migration[new]["candidate"], new)
                self.assertEqual(migration[new]["status"], migration[old]["status"])
                for name, order in list(classes.items()) + [("coding", coding)]:
                    self.assertNotIn(old, order, name)
                self.assertEqual((lanes[new]["vendor"], lanes[new]["cli"], lanes[new]["effort_style"],
                                  lanes[new]["dispatch"]),
                                 (lanes[old]["vendor"], lanes[old]["cli"], lanes[old]["effort_style"],
                                  lanes[old]["dispatch"]))
                self.assertEqual(models[old].get("generation"), "legacy")
                self.assertEqual(models[old]["lifecycle"], "active")
                self.assertNotIn("generation", models[new])
        self.assertEqual(classes["B"][1], "claude-fable-5-2")
        self.assertEqual(classes["A-verify"][1], "claude-fable-5-2")
        self.assertEqual(coding[1], "claude-fable-5-2")
        self.assertEqual(classes["C-realtime"][0], "grok-4.7")
        self.assertEqual(classes["C-platform"][0], "gemini-helium")
        # The output rules follow the first seat of each C class.
        self.assertIn("grok-4.7", rules)
        self.assertIn("gemini-helium", rules)
        self.assertNotIn("gemini-4-hydrogen", rules)
        self.assertNotIn("grok-4.6", rules)
        self.assertNotIn("gemini-3.8-flash", rules)
        # Fable 5.2 keeps its own quota bucket; the Claude Code alias moved off 5.1.
        self.assertEqual(lanes["claude-fable-5-2"]["quota_bucket"], "fableWeekly")
        self.assertEqual(models["claude-fable-5-2"]["aliases"], ["fable"])
        self.assertEqual(models["claude-fable-5-1"]["aliases"], [])
        self.assertEqual(models["claude-fable-5-2"]["pricing"]["input"], "8")
        self.assertEqual(models["claude-fable-5-2"]["pricing"]["output"], "40")
        self.assertEqual(lanes["gemini-4-hydrogen"]["orca_efforts"], ("low", "medium", "high", "xhigh"))
        self.assertEqual(models["gemini-4-hydrogen"]["api_efforts"], ["low", "medium", "high", "xhigh"])
        self.assertEqual(lanes["gemini-helium"]["orca_efforts"], ("low", "medium", "high", "xhigh"))
        self.assertEqual(models["gemini-helium"]["api_efforts"], ["minimal", "low", "medium", "high", "xhigh"])
        # D-133 (2026-11-28): Carbon reached paid Pro in Antigravity and took Argon's agy roles. Its lane is a
        # ledger entry like Neon's: agy only, never dispatched through Orca.
        self.assertEqual((lanes["gemini-4-carbon"]["dispatch"], lanes["gemini-4-carbon"]["orca_efforts"]),
                         ("unavailable", ("low", "medium", "high")))
        self.assertEqual(migration["gemini-4-carbon"]["status"], "keep-model-orca-unverified")
        self.assertEqual(models["gemini-4-carbon"]["lifecycle"], "active")
        working_codex = ({lane for lane, spec in lanes.items() if spec["vendor"] == "codex"}
                         - ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANES"))
                         - ast.literal_eval(module_literal("routing.py", "DEPRECATED_LANES")))
        self.assertEqual(working_codex, {"gpt-6.3-astra", "gpt-6.2-sol"})

    def test_registry_and_task_fit_windows_cover_the_2026_11_16_recheck(self):
        data = self.m.load_registry()
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        floor = datetime.fromisoformat("2026-11-16T00:00:00+09:00")
        checked = datetime.fromisoformat(data["checked_at"])
        self.assertGreaterEqual(checked, floor)
        self.assertLessEqual(checked, datetime.fromisoformat(policy["checked_at"]))
        earliest = min(checked + timedelta(seconds=self.m.MAX_FACT_AGE_SECONDS),
                       datetime.fromisoformat(policy["valid_until"]))
        self.assertGreaterEqual(earliest, datetime.fromisoformat("2026-11-23T00:00:00+09:00"))

    def test_d142_astra_seat_is_gpt_6_3_and_persistent_is_not_a_worker_effort(self):
        # D-142 (2026-12-13): GPT-6.3 Astra took every Astra seat. Its "persistent" reasoning keeps working
        # for up to a day on one request, so it must stay a harness mode that no worker or registry effort uses.
        data = self.m.load_registry()
        models = {m["id"]: m for m in data["models"]}
        self.assertIn("persistent", self.m.HARNESS_MODES)
        self.assertEqual(models["gpt-6.3-astra"]["api_efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual(models["gpt-6.2-astra"].get("generation"), "legacy")
        self.assertNotIn("routing_checked_at", models["gpt-6.2-astra"])
        broken = copy.deepcopy(data)
        next(m for m in broken["models"] if m["id"] == "gpt-6.3-astra")["api_efforts"].append("persistent")
        with self.assertRaises(ValueError):
            self.m.validate_registry(broken)
        policy = json.loads((REFERENCES / "task-fit-policy.json").read_text(encoding="utf-8"))
        ranked = [(task, row["model"]) for task, rows in policy["profiles"].items() for row in rows if "model" in row]
        self.assertNotIn("gpt-6.2-astra", {model for _, model in ranked})
        astra_tasks = sorted(task for task, model in ranked if model == "gpt-6.3-astra")
        # D-150 (Simon's rank.5) puts Astra on the coding rows and takes it off RESEARCH, VISION and KOREAN_PROSE.
        self.assertEqual(astra_tasks, ["CODE_CLEANUP", "CODE_COMPLEX", "CODE_FIX", "CODE_NEW", "CODE_REVIEW_FINAL",
                                       "DESIGN_UI", "PLAN_ARCHITECTURE", "REASONING_ABSTRACT", "WRITING"])
        # Astra stays at the D-101 xhigh pin except where Simon ranked another effort for one task type.
        efforts = {task: row["efforts"] for task, rows in policy["profiles"].items() for row in rows
                   if row.get("model") == "gpt-6.3-astra"}
        self.assertEqual({task: value for task, value in efforts.items() if value != ["xhigh"]},
                         {"CODE_CLEANUP": ["high"], "WRITING": ["medium"], "DESIGN_UI": ["high"]})
        import orchestrate
        self.assertEqual({task for task, model in orchestrate.OWNER_EFFORT_EXCEPTIONS if model == "gpt-6.3-astra"},
                         {"KOREAN_PROSE", "CODE_CLEANUP", "WRITING", "DESIGN_UI"})
        withdrawn = ast.literal_eval(module_literal("routing.py", "WITHDRAWN_LANES"))
        self.assertIn("gpt-6.2-astra", withdrawn)
        self.assertNotIn("gpt-6.3-astra", withdrawn)
        self.assertEqual(ast.literal_eval(module_literal("routing.py", "COORDINATOR")), ("gpt-6.3-astra", "xhigh"))

if __name__ == "__main__":
    unittest.main()
