"""Offline Codex probe regressions: gate, one send, receipts and runtime binding. Never launches Codex."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
import unittest.mock
from datetime import datetime, timedelta, timezone

import codex_probe
import codex_receipts
import orchestrate
import runtime_collect

NOW = "2026-12-13T08:00:00+00:00"
LATER = "2026-12-13T08:00:30+00:00"
RESET = int(datetime(2026, 12, 20, 2, 20, tzinfo=timezone.utc).timestamp())
EFFORTS = ["low", "medium", "high", "xhigh", "max"]
THREAD = "019b1c2d-3e4f-7a5b-8c9d-0e1f2a3b4c5d"
CLI_VERSION = "0.177.4"


def raw_observation(used=10, kind="chatgpt", email="fixture@example.test", reset=RESET, spend=False,
                    reached=None, models=("gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra"), agent=None):
    return {"initialize": {"userAgent": agent or ("vibe-metadata/%s (Windows 10.0; x86_64) unknown" % CLI_VERSION)},
            "account": {"account": {"type": kind, "planType": "prolite", **({"email": email} if email else {})}},
            "models": {"data": [{"model": m, "supportedReasoningEfforts": [{"reasoningEffort": e} for e in EFFORTS]}
                                for m in models]},
            "limits": {"rateLimitsByLimitId": {"codex": {
                "primary": {"usedPercent": used, "resetsAt": reset, "windowDurationMins": 10080},
                "credits": {"hasCredits": False, "unlimited": False, "balance": "0"},
                "spendControlReached": spend, "rateLimitReachedType": reached}}}}


def observation(now=NOW, **changes):
    return runtime_collect.normalize("codex", raw_observation(**changes), now, "C:/fixture/.codex")


def events(text="VIBE-CANARY-OK", item_type="agent_message"):
    rows = [{"type": "thread.started", "thread_id": THREAD}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"id": "i0", "type": "reasoning", "text": "thinking"}},
            {"type": "item.completed", "item": {"id": "i1", "type": item_type, "text": text}},
            {"type": "turn.completed", "usage": {"input_tokens": 1200, "output_tokens": 9}}]
    return b"".join(json.dumps(row).encode() + b"\n" for row in rows)


def rollout(model="gpt-6.2-sol", effort="xhigh", bucket="codex", items=("reasoning", "message"),
            thread=THREAD, settings=True):
    rows = [{"type": "session_meta", "payload": {"id": thread, "cli_version": CLI_VERSION,
                                                 "originator": "codex_exec", "model_provider": "openai"}},
            {"type": "turn_context", "payload": {"model": model, "effort": effort, "turn_id": "t1"}}]
    if settings:
        rows.append({"type": "event_msg", "payload": {"type": "thread_settings_applied", "thread_settings": {
            "model": model, "reasoning_effort": effort, "service_tier": "default", "model_provider_id": "openai"}}})
    rows += [{"type": "response_item", "payload": {"type": kind}} for kind in items]
    rows.append({"type": "event_msg", "payload": {"type": "token_count", "rate_limits": {
        "limit_id": bucket, "primary": {"used_percent": 11.0}, "credits": None}}})
    return b"".join(json.dumps(row).encode() + b"\n" for row in rows)


class FakeTransport:
    command = ["C:/fixture/codex.exe"]

    def __init__(self, before=None, after=None, stdout=None, rollout_bytes=None, failure=None, rc=0):
        self.rc = rc
        self.views = [before or observation(), after or observation(now=LATER, used=11)]
        self.stdout = events() if stdout is None else stdout
        self.rollout_bytes = rollout() if rollout_bytes is None else rollout_bytes
        self.failure, self.sends, self.observed = failure, [], 0

    def observe(self, now):
        view = self.views[min(self.observed, 1)]
        self.observed += 1
        return copy.deepcopy(view)

    def run(self, argv, cwd, prompt):
        self.sends.append({"argv": list(argv), "cwd": cwd, "prompt": prompt, "cwd_entries": os.listdir(cwd)})
        if self.failure:
            raise self.failure
        return self.rc, self.stdout

    def rollout(self, thread_id, started, finished):
        self.rollout_request = thread_id
        return self.rollout_bytes


def receipt(model="gpt-6.2-sol", effort="xhigh", probed=NOW, hours=24, **changes):
    obs = observation()
    start = datetime.fromisoformat(probed)
    item = {"schema_version": 1, "kind": "vibe-codex-probe", "model": model, "effort": effort,
            "result": "answered", "tool_free": True, "requested": {"model": model, "effort": effort},
            "effective": {"model": model, "effort": effort, "service_tier": "default"},
            "account_ref": obs["account_ref"], "profile_ref": obs["profile_ref"], "auth_method": "chatgpt",
            "billing_mode": "subscription", "cli_version": CLI_VERSION,
            "catalog_sha256": codex_receipts.catalog_digest(obs["models"]), "quota_bucket": "codex",
            "thread_id": THREAD, "canary": {"text": "VIBE-CANARY-OK", "non_empty": True},
            "probed_at": probed, "valid_until": (start + timedelta(hours=hours)).isoformat()}
    item.update(changes)
    return item


def fixture_policy(checked="2026-12-13T05:00:00+00:00", until="2026-12-20T05:00:00+00:00"):
    return {"status": "active", "checked_at": checked, "valid_until": until, "profiles": {
        "RESEARCH": [{"model": "gpt-6.3-astra", "rank": 0, "efforts": ["xhigh"]},
                     {"model": "claude-opus-5-5", "rank": 0, "efforts": ["xhigh"]}],
        "AGENTIC": [{"model": "gpt-6.2-sol", "rank": 0}],
        "VISION": [{"model": "gpt-6.1-terra", "rank": 0, "efforts": ["xhigh"]}]}}


def fixture_registry():
    return {"models": [{"id": m, "surface": "codex", "lifecycle": "active", "api_efforts": EFFORTS}
                       for m in ("gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra")]
            + [{"id": "claude-opus-5-5", "surface": "claude", "lifecycle": "active", "api_efforts": EFFORTS}]}


class GateTests(unittest.TestCase):
    def test_open_gate_reads_usage(self):
        self.assertEqual(codex_probe.gate(observation(), "gpt-6.2-sol", "xhigh"), ([], 10.0))

    def test_usage_at_or_above_ceiling_refused(self):
        self.assertEqual(codex_probe.gate(observation(used=85), "gpt-6.2-sol", "xhigh")[0], ["USAGE_CEILING"])
        self.assertEqual(codex_probe.gate(observation(used=84.9), "gpt-6.2-sol", "xhigh")[0], [])

    def test_unknown_usage_refused(self):
        past = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())
        self.assertEqual(codex_probe.gate(observation(reset=past), "gpt-6.2-sol", "xhigh")[0], ["USAGE_UNKNOWN"])
        empty = observation()
        empty["quota_windows"] = []
        self.assertEqual(codex_probe.gate(empty, "gpt-6.2-sol", "xhigh")[0], ["USAGE_UNKNOWN"])

    def test_unknown_billing_refused(self):
        reasons, _ = codex_probe.gate(observation(kind="apiKey"), "gpt-6.2-sol", "xhigh")
        self.assertIn("BILLING_NOT_SUBSCRIPTION", reasons)
        mode = observation()
        mode["billing"]["mode"] = "unknown"
        self.assertEqual(codex_probe.gate(mode, "gpt-6.2-sol", "xhigh")[0], ["BILLING_NOT_SUBSCRIPTION"])
        method = observation()
        method["auth"]["method"] = "apiKey"
        self.assertEqual(codex_probe.gate(method, "gpt-6.2-sol", "xhigh")[0], ["BILLING_NOT_SUBSCRIPTION"])

    def test_missing_account_refused(self):
        self.assertEqual(codex_probe.gate(observation(email=None), "gpt-6.2-sol", "xhigh")[0], ["ACCOUNT_UNVERIFIED"])

    def test_reached_limit_refused(self):
        for changes in ({"spend": True}, {"reached": "primary"}):
            self.assertEqual(codex_probe.gate(observation(**changes), "gpt-6.2-sol", "xhigh")[0],
                             ["USAGE_LIMIT_REACHED"], changes)

    def test_model_or_effort_outside_catalog_refused(self):
        self.assertEqual(codex_probe.gate(observation(), "gpt-9", "xhigh")[0], ["MODEL_NOT_IN_CATALOG"])
        self.assertEqual(codex_probe.gate(observation(), "gpt-6.2-sol", "ultra")[0], ["MODEL_NOT_IN_CATALOG"])

    def test_failed_observation_refused(self):
        self.assertEqual(codex_probe.gate({"surface": "codex", "state": "error"}, "gpt-6.2-sol", "xhigh")[0],
                         ["OBSERVATION_FAILED"])

    def test_cli_version_from_user_agent(self):
        self.assertEqual(observation()["cli_version"], CLI_VERSION)
        self.assertIsNone(observation(agent="garbled")["cli_version"])


class ProbeLaneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="vibe-probe-test-")
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.clock = iter([NOW, NOW, LATER, LATER, LATER, LATER])

    def run_lane(self, transport, model="gpt-6.2-sol", effort="xhigh"):
        return codex_probe.probe_lane(transport, model, effort, self.dir, clock=lambda: next(self.clock))

    def test_refusal_sends_nothing(self):
        transport = FakeTransport(before=observation(used=90))
        summary, code = self.run_lane(transport)
        self.assertEqual((summary["status"], code, summary["reasons"]), ("refused", 3, ["USAGE_CEILING"]))
        self.assertEqual(transport.sends, [])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_success_writes_receipt_after_one_guarded_send(self):
        transport = FakeTransport()
        summary, code = self.run_lane(transport)
        self.assertEqual((summary["status"], code), ("probed", 0))
        self.assertEqual(len(transport.sends), 1)
        send = transport.sends[0]
        argv = send["argv"]
        self.assertEqual(send["prompt"], codex_receipts.CANARY_PROMPT)
        self.assertEqual(send["cwd_entries"], [])
        self.assertFalse(Path(send["cwd"]).exists())
        for flag in (["--sandbox", "read-only"], ["--disable", "plugins"], ["--disable", "shell_tool"],
                     ["--disable", "hooks"], ["-m", "gpt-6.2-sol"], ["-c", 'model_reasoning_effort="xhigh"'],
                     ["-C", send["cwd"]]):
            self.assertTrue(any(argv[i:i + 2] == flag for i in range(len(argv))), flag)
        self.assertIn("--ignore-user-config", argv)
        self.assertIn("--ignore-rules", argv)
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", argv)
        self.assertEqual(transport.rollout_request, THREAD)
        saved = json.loads((self.dir / "gpt-6.2-sol@xhigh.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["effective"]["model"], "gpt-6.2-sol")
        self.assertEqual(saved["effective"]["effort"], "xhigh")
        self.assertEqual(saved["quota_bucket"], "codex")
        self.assertEqual(saved["usage_before"]["bucket_used_pct"], 10.0)
        self.assertEqual(saved["usage_after"]["bucket_used_pct"], 11.0)
        self.assertEqual(saved["cli_version"], CLI_VERSION)
        self.assertTrue(saved["canary"]["matches_expected"])
        self.assertEqual(datetime.fromisoformat(saved["valid_until"]) - datetime.fromisoformat(saved["probed_at"]),
                         timedelta(hours=24))
        self.assertEqual(codex_receipts.check_receipt(saved, observation(), {"model": "gpt-6.2-sol",
                         "transport_efforts": EFFORTS}, LATER), [])

    def test_tool_use_in_stream_rejected_without_retry(self):
        transport = FakeTransport(stdout=events(item_type="command_execution"))
        summary, code = self.run_lane(transport)
        self.assertEqual((summary["status"], code, len(transport.sends)), ("failed", 4, 1))
        self.assertFalse((self.dir / "gpt-6.2-sol@xhigh.json").exists())

    def test_send_exception_is_uncertain_and_not_retried(self):
        transport = FakeTransport(failure=OSError("pipe"))
        summary, code = self.run_lane(transport)
        self.assertEqual((summary["reasons"], code, len(transport.sends)), (["SEND_UNCERTAIN"], 4, 1))

    def test_failed_exec_is_not_retried(self):
        transport = FakeTransport(rc=1)
        summary, code = self.run_lane(transport)
        self.assertEqual((summary["reasons"], code, len(transport.sends)), (["EXEC_FAILED"], 4, 1))

    def test_cwd_inside_a_repository_or_not_empty_is_refused(self):
        repo = self.dir / "repo"
        (repo / ".git").mkdir(parents=True)
        busy = self.dir / "busy"
        busy.mkdir()
        (busy / "notes.txt").write_text("private", encoding="utf-8")
        for folder in (repo / "work", busy):
            folder.mkdir(exist_ok=True)
            transport = FakeTransport()
            with unittest.mock.patch.object(codex_probe.tempfile, "mkdtemp", return_value=str(folder)):
                summary, code = self.run_lane(transport)
            self.assertEqual((summary["reasons"], code, transport.sends), (["PRIVATE_EMPTY_CWD_REQUIRED"], 3, []))
            self.clock = iter([NOW, NOW, LATER, LATER, LATER, LATER])

    def test_effective_model_or_effort_mismatch_rejected(self):
        for kwargs in ({"model": "gpt-6.1-sol"}, {"effort": "high"}):
            self.clock = iter([NOW, NOW, LATER, LATER, LATER, LATER])
            transport = FakeTransport(rollout_bytes=rollout(**kwargs))
            summary, code = self.run_lane(transport)
            self.assertEqual((summary["reasons"], code), (["EFFECTIVE_MISMATCH"], 4), kwargs)
        self.assertEqual(list(self.dir.glob("*.json")), [])

    def test_tool_call_in_rollout_rejected(self):
        transport = FakeTransport(rollout_bytes=rollout(items=("reasoning", "function_call", "message")))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["TOOL_USED"])

    def test_unobserved_bucket_rejected(self):
        transport = FakeTransport(rollout_bytes=rollout(bucket="codex_other"))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["BUCKET_UNBOUND"])

    def test_account_change_after_send_rejected(self):
        transport = FakeTransport(after=observation(now=LATER, email="other@example.test"))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["ACCOUNT_CHANGED"])

    def test_cli_or_catalog_change_rejected(self):
        transport = FakeTransport(after=observation(now=LATER, agent="vibe-metadata/0.178.0 (Windows) x"))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["CLI_VERSION_UNVERIFIED"])
        self.clock = iter([NOW, NOW, LATER, LATER, LATER, LATER])
        transport = FakeTransport(after=observation(now=LATER, models=("gpt-6.3-astra", "gpt-6.2-sol")))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["CATALOG_CHANGED"])

    def test_rollout_of_other_thread_rejected(self):
        transport = FakeTransport(rollout_bytes=rollout(thread="019b0000-0000-7000-8000-000000000000"))
        self.assertEqual(self.run_lane(transport)[0]["reasons"], ["ROLLOUT_THREAD_MISMATCH"])


class ReceiptTests(unittest.TestCase):
    candidate = {"model": "gpt-6.2-sol", "transport_efforts": EFFORTS}

    def check(self, item, obs=None, now=LATER):
        return codex_receipts.check_receipt(item, obs or observation(), self.candidate, now)

    def test_fresh_receipt_is_valid(self):
        self.assertEqual(self.check(receipt()), [])

    def test_freshness_window(self):
        self.assertEqual(self.check(receipt(), now="2026-12-14T08:00:00+00:00"), ["RECEIPT_STALE"])
        self.assertEqual(self.check(receipt(probed="2026-12-13T09:00:00+00:00")), ["RECEIPT_STALE"])
        self.assertEqual(self.check(receipt(hours=25)), ["RECEIPT_STALE"])

    def test_mismatches(self):
        self.assertEqual(self.check(receipt(account_ref="other")), ["RECEIPT_ACCOUNT_MISMATCH"])
        self.assertEqual(self.check(receipt(profile_ref="other")), ["RECEIPT_ACCOUNT_MISMATCH"])
        self.assertEqual(self.check(receipt(), obs=observation(models=("gpt-6.2-sol",))), ["RECEIPT_CATALOG_CHANGED"])
        self.assertEqual(self.check(receipt(cli_version="0.170.0")), ["RECEIPT_CLI_CHANGED"])
        self.assertEqual(self.check(receipt(quota_bucket="elsewhere")), ["RECEIPT_BUCKET_UNOBSERVED"])
        self.assertEqual(self.check(receipt(effective={"model": "gpt-6.1-sol", "effort": "xhigh"})),
                         ["RECEIPT_EFFECTIVE_MISMATCH"])
        self.assertEqual(self.check(receipt(canary={"text": "", "non_empty": True})), ["RECEIPT_NOT_ANSWERED"])
        self.assertEqual(self.check(receipt(tool_free=False)), ["RECEIPT_NOT_ANSWERED"])
        self.assertEqual(self.check(receipt(auth_method="apikey")), ["RECEIPT_BILLING_UNVERIFIED"])
        self.assertEqual(self.check(receipt(model="gpt-6.3-astra")), ["RECEIPT_MODEL_MISMATCH"])
        unknown = observation()
        unknown["cli_version"] = None
        self.assertEqual(self.check(receipt(), obs=unknown), ["RECEIPT_CLI_CHANGED"])
        self.assertEqual(self.check(receipt(cli_version=None), obs=unknown), ["RECEIPT_CLI_CHANGED"])
        narrow = dict(self.candidate, transport_efforts=["high"])
        self.assertEqual(codex_receipts.check_receipt(receipt(), observation(), narrow, LATER),
                         ["RECEIPT_EFFORT_UNSUPPORTED"])

    def test_malformed_receipt(self):
        self.assertEqual(self.check({"model": "gpt-6.2-sol"}), ["RECEIPT_SHAPE"])
        self.assertEqual(self.check(receipt(kind="other")), ["RECEIPT_SHAPE"])

    def test_load_receipts_skips_unreadable(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a@xhigh.json").write_text(json.dumps(receipt()), encoding="utf-8")
            Path(folder, "b@xhigh.json").write_text("{not json", encoding="utf-8")
            self.assertEqual(len(codex_receipts.load_receipts(folder)), 1)
            self.assertEqual(codex_receipts.load_receipts(Path(folder, "missing")), [])


class RankingTests(unittest.TestCase):
    def test_ranked_lanes_skip_withdrawn_and_fill_bare_entries(self):
        lanes = codex_receipts.ranked_codex_lanes(fixture_policy(), fixture_registry(), withdrawn={"gpt-6.1-terra"})
        self.assertEqual(lanes, [("gpt-6.2-sol", "xhigh"), ("gpt-6.3-astra", "xhigh")])
        pinned = codex_receipts.ranked_codex_lanes(fixture_policy(), fixture_registry(), pinned={"gpt-6.2-sol": "high"})
        self.assertIn(("gpt-6.2-sol", "high"), pinned)
        self.assertIn(("gpt-6.1-terra", "xhigh"), pinned)

    def test_ranked_models_need_a_current_policy(self):
        self.assertEqual(codex_receipts.ranked_codex_models(fixture_policy(), fixture_registry(), NOW, {"gpt-6.1-terra"}),
                         {"gpt-6.3-astra", "gpt-6.2-sol"})
        self.assertEqual(codex_receipts.ranked_codex_models(fixture_policy(until="2026-12-13T06:00:00+00:00"),
                                                            fixture_registry(), NOW), set())
        self.assertEqual(codex_receipts.ranked_codex_models(fixture_policy(checked="2026-12-13T09:00:00+00:00"),
                                                            fixture_registry(), NOW), set())

    def test_packaged_policy_ranks_astra_and_sol_not_terra(self):
        import routing
        from model_registry import load_registry
        lanes = codex_receipts.ranked_codex_lanes(orchestrate.load_task_fit_policy(), load_registry(),
                                                  routing.WITHDRAWN_LANES, routing.EFFORT_PINNED)
        self.assertIn(("gpt-6.3-astra", "xhigh"), lanes)
        self.assertIn(("gpt-6.2-sol", "xhigh"), lanes)
        self.assertFalse({m for m, _ in lanes} & routing.WITHDRAWN_LANES)


class BindingTests(unittest.TestCase):
    def snap(self, receipts, ranked=frozenset({"gpt-6.2-sol", "gpt-6.3-astra"}), obs=None):
        result = runtime_collect.snapshot([obs or observation()], LATER, registry=fixture_registry(),
                                          receipts=receipts, ranked_models=ranked)
        return {c["id"]: c for c in result["candidates"]}

    def test_fresh_receipt_binds_the_candidate(self):
        sol = self.snap([receipt()])["codex:gpt-6.2-sol"]
        self.assertIs(sol["available"], True)
        self.assertEqual(sol["pending_evidence"], [])
        self.assertEqual(sorted(sol["transport_efforts"]), sorted(EFFORTS))
        self.assertEqual(sol["probe"]["efforts"], ["xhigh"])
        self.assertEqual(sol["effort_by_demand"], dict.fromkeys(("routine", "reasoning", "critical"), "xhigh"))
        self.assertEqual((sol["quota"]["used_pct"], sol["quota"]["bucket"], sol["quota"]["state"]),
                         (10.0, "codex", "observed"))
        self.assertEqual(sol["quota"]["expires_at"], receipt()["valid_until"])
        billing = sol["billing"]
        self.assertEqual((billing["mode"], billing["verified"], billing["model_included"], billing["included_model"],
                          billing["api_fallback_disabled"]), ("subscription", True, True, "gpt-6.2-sol", True))
        self.assertEqual(sol["capabilities"], ["code", "reasoning", "writing"])
        self.assertEqual(sol["quality_tier"], 3)
        self.assertIs(self.snap([receipt()])["codex:gpt-6.3-astra"]["available"], False)

    def test_demand_effort_prefers_probed_xhigh(self):
        astra = self.snap([receipt("gpt-6.3-astra", "high"), receipt("gpt-6.3-astra", "xhigh")])["codex:gpt-6.3-astra"]
        self.assertEqual(astra["probe"]["efforts"], ["high", "xhigh"])
        self.assertEqual(set(astra["effort_by_demand"].values()), {"xhigh"})
        only_high = self.snap([receipt("gpt-6.3-astra", "high")])["codex:gpt-6.3-astra"]
        self.assertEqual(set(only_high["effort_by_demand"].values()), {"high"})

    def test_quota_follows_the_fresh_observation(self):
        sol = self.snap([receipt()], obs=observation(used=40))["codex:gpt-6.2-sol"]
        self.assertEqual(sol["quota"]["used_pct"], 40.0)

    def test_unranked_model_keeps_task_policy_pending(self):
        sol = self.snap([receipt()], ranked=frozenset())["codex:gpt-6.2-sol"]
        self.assertEqual((sol["available"], sol["pending_evidence"]), (False, ["task-policy"]))

    def test_stale_or_missing_receipts_keep_metadata_only(self):
        legacy = self.snap(None)["codex:gpt-6.2-sol"]
        self.assertEqual(legacy["pending_evidence"], list(codex_receipts.PENDING))
        for receipts in ([], [receipt(probed="2026-12-12T07:00:00+00:00")], [receipt(account_ref="x")]):
            sol = self.snap(receipts)["codex:gpt-6.2-sol"]
            self.assertEqual({k: v for k, v in sol.items() if k != "probe"}, legacy, receipts)
            self.assertNotEqual(sol["probe"]["status"], "bound")

    def test_conflicting_buckets_do_not_bind(self):
        obs = observation()
        obs["quota_windows"].append(dict(obs["quota_windows"][0], bucket="codex_other"))
        both = [receipt(), receipt(effort="high", quota_bucket="codex_other")]
        sol = self.snap(both, obs=obs)["codex:gpt-6.2-sol"]
        self.assertEqual((sol["available"], sol["probe"]["reasons"]), (False, ["RECEIPT_BUCKET_CONFLICT"]))

    def planner_step(self, account_ref):
        item = dict(orchestrate.TASK_TYPE_MAP["CODE_REVIEW"], id="review", task="Review the supplied diff",
                    task_type="CODE_REVIEW", depends_on=[], writes=False, skills=[])
        item["cli"] = {"executable": "C:/fixture/codex.exe", "executable_sha256": "a" * 64,
                       "cwd": "C:/fixture/private", "profile_path": "C:/fixture/.codex",
                       "profile_ref": "fixture-profile", "account_ref": account_ref,
                       "result_path": "C:/fixture/private/r.jsonl", "content_path": "C:/fixture/private/r.txt"}
        return item

    def test_planner_admits_only_the_bound_candidate(self):
        policy = {"mode": "quality", "approved_usd": "0", "max_attempts": 1}
        bound = self.snap([receipt()])["codex:gpt-6.2-sol"]
        errors, effort, _ = orchestrate.assess_candidate(bound, self.planner_step(bound["billing"]["account_ref"]),
                                                         policy, LATER)
        self.assertEqual((errors, effort), ([], "xhigh"))
        legacy = self.snap(None)["codex:gpt-6.2-sol"]
        errors, _, _ = orchestrate.assess_candidate(legacy, self.planner_step(legacy["billing"]["account_ref"]),
                                                    policy, LATER)
        self.assertIn("MODEL_UNAVAILABLE", errors)
        busy = self.snap([receipt()], obs=observation(used=90))["codex:gpt-6.2-sol"]
        errors, _, _ = orchestrate.assess_candidate(busy, self.planner_step(busy["billing"]["account_ref"]),
                                                    policy, LATER)
        self.assertIn("INCLUDED_USAGE_CEILING", errors)


    def d150_policy(self, task, model, efforts):
        return {"schema_version": 2, "version": "offline-d150", "status": "active", "checked_at": NOW,
                "valid_until": "2026-12-20T00:00:00+00:00", "sources": {"owner": "https://fixture.invalid/ranking"},
                "profiles": {task: [{"model": model, "rank": 0, "efforts": efforts, "basis": ["owner"]}]}}

    def test_d150_each_probed_ranked_effort_gets_its_own_seat(self):
        import run_state
        seats = list(self.snap([receipt(effort="low"), receipt(effort="high"), receipt()]).values())
        policy = self.d150_policy("CODE_REVIEW", "gpt-6.2-sol", ["high", "medium", "low"])
        offered = orchestrate.ranked_effort_variants(seats, {"task_type": "CODE_REVIEW"}, policy, LATER)
        copies = {c["id"]: c for c in offered[len(seats):]}
        # Only an effort a fresh receipt ran gets a seat (no medium); the base effort is not copied.
        self.assertEqual(sorted(copies), ["codex:gpt-6.2-sol@high", "codex:gpt-6.2-sol@low"])
        high = copies["codex:gpt-6.2-sol@high"]
        self.assertEqual((high["effort_by_demand"], high["quality_tier"], high["billing"], high["quota"]),
                         (dict.fromkeys(codex_receipts.DEMANDS, "high"), 3, seats[1]["billing"], seats[1]["quota"]))
        self.assertEqual(copies["codex:gpt-6.2-sol@low"]["quality_tier"], 1)
        # Offering the result again adds nothing: a copy is not copied again.
        again = orchestrate.ranked_effort_variants(offered, {"task_type": "CODE_REVIEW"}, policy, LATER)
        self.assertEqual([c["id"] for c in again], [c["id"] for c in offered])
        # A malformed probe record offers no copy and does not stop planning.
        odd = [dict(c, probe=dict(c["probe"], efforts=[["high"], {"low": 1}, "high"])) for c in seats]
        self.assertEqual([c["id"] for c in orchestrate.ranked_effort_variants(odd, {"task_type": "CODE_REVIEW"},
                                                                               policy, LATER)[len(odd):]],
                         ["codex:gpt-6.2-sol@high"])
        for bad in ("high", None, {"high": 1}):
            weird = [dict(c, probe=dict(c["probe"], efforts=bad)) for c in seats]
            self.assertEqual(orchestrate.ranked_effort_variants(weird, {"task_type": "CODE_REVIEW"}, policy, LATER),
                             weird)
        # A metadata-only candidate gets no copy, however the table ranks it.
        legacy = list(self.snap(None).values())
        self.assertEqual(orchestrate.ranked_effort_variants(legacy, {"task_type": "CODE_REVIEW"}, policy, LATER), legacy)
        # The plan runs Sol at the ranked effort, and the Store accepts the copy's ID.
        step = self.planner_step(high["billing"]["account_ref"])
        # The packaged registry with its routing facts dated at this fixture's clock: a later refresh of the
        # packaged dates (D-153 moved them to 2026-12-23) must not make this 2026-12-13 fixture stale.
        import model_registry
        registry = model_registry.load_registry()
        for model in registry["models"]:
            if "routing_checked_at" in model:
                model["routing_checked_at"] = NOW
        plan = orchestrate.make_plan({"run_id": "d150-codex", "steps": [step]}, {},
                                     {"observed_at": LATER, "candidates": seats}, LATER, registry, policy)
        node = plan["steps"][0]
        self.assertEqual(plan["status"], "ready", node["errors"])
        self.assertEqual((node["route"]["candidate_id"], node["route"]["requested_effort"], node["selection"]["rank"]),
                         ("codex:gpt-6.2-sol@high", "high", 0))
        run_state.validate_plan(plan, LATER)

    def test_d150_astra_copies_follow_the_owner_effort_pin(self):
        seats = list(self.snap([receipt("gpt-6.3-astra", "high"), receipt("gpt-6.3-astra", "xhigh")]).values())
        policy = {"mode": "quality", "approved_usd": "0", "max_attempts": 1}
        for task, errors in (("DESIGN_UI", []), ("CODE_REVIEW", ["EFFORT_PINNED_BY_OWNER"])):
            with self.subTest(task=task):
                offered = orchestrate.ranked_effort_variants(
                    seats, {"task_type": task}, self.d150_policy(task, "gpt-6.3-astra", ["high"]), LATER)
                copy = next(c for c in offered if c["id"] == "codex:gpt-6.3-astra@high")
                step = dict(self.planner_step(copy["billing"]["account_ref"]), task_type=task,
                            **{k: orchestrate.TASK_TYPE_MAP[task][k] for k in ("demand", "needs")})
                found, effort, _ = orchestrate.assess_candidate(copy, step, policy, LATER)
                self.assertEqual(([e for e in found if e == "EFFORT_PINNED_BY_OWNER"], effort), (errors, "high"))

if __name__ == "__main__":
    unittest.main()
