"""Offline D-131 examples using the packaged registry, policy and actual agy collector shape."""
import unittest
from datetime import datetime, timedelta

import agy_lanes
import orchestrate
import runtime_collect
from test_execute_agy_prose import agy_raw
from test_orchestrate import candidate, cli_binding


def inputs():
    now = (datetime.fromisoformat(orchestrate.load_task_fit_policy()["checked_at"]) + timedelta(minutes=1)).isoformat()
    raw = dict(agy_raw(), _agy_models=list(agy_lanes.MODELS))
    runtime = runtime_collect.snapshot([runtime_collect.normalize("antigravity", raw, now, "/fixture/agy")], now)
    for model, effort, surface, transport in (("gpt-6.2-sol", "xhigh", "codex", "host"),
                                              ("gpt-6.3-astra", "xhigh", "codex", "cli"),
                                              ("claude-opus-5-5", "xhigh", "claude", "host")):
        c = candidate(model, surface=surface, model=model, transport=transport, quality_tier=3, observed_at=now,
                      effective_effort=effort, effort_by_demand=dict.fromkeys(orchestrate.DEMAND_TIER, effort))
        c["quota"]["observed_at"] = now
        runtime["candidates"].append(c)

    def node(ident, task, **fields):
        return dict({"id": ident, "task_type": task, "task": ident, "writes": False}, **fields)

    request = {"run_id": "d131-example", "steps": [
        node("implement", "CODE_NEW", surface="codex", writes=True),
        # D-150 ranks RESEARCH on Claude only; the read-only Astra seat is now the CODE_FIX diagnosis.
        node("diagnose", "CODE_FIX", surface="codex", scale="large", cli=cli_binding("codex")),
        node("design", "PLAN_ARCHITECTURE", surface="antigravity"),
        node("batch", "BULK_LIGHT", surface="antigravity"),
        node("opinion", "REASONING_ABSTRACT", surface="antigravity"),
        node("draft", "KOREAN_PROSE"),
        node("check-code", "CODE_REVIEW_FINAL", surface="claude", verify_of="implement", depends_on=["implement"]),
        node("check-prose", "KOREAN_DOC", surface="claude", verify_of="draft", depends_on=["draft"])]}
    return request, runtime, now


class D131Routes(unittest.TestCase):
    def test_shared_plan_assigns_both_gpt_lanes_and_three_gemini_families(self):
        req, runtime, now = inputs()
        plan = orchestrate.make_plan(req, {}, runtime, now)
        self.assertEqual(plan["status"], "ready", [(s["id"], s["errors"]) for s in plan["steps"]])
        routes = {s["id"]: s["route"]["model"] for s in plan["steps"]}
        self.assertEqual([routes[key] for key in ("implement", "diagnose", "design", "batch", "opinion", "draft")],
                         ["gpt-6.2-sol", "gpt-6.3-astra", agy_lanes.CARBON, agy_lanes.HELIUM,
                          agy_lanes.CARBON, agy_lanes.NEON])
        # D-150: Carbon runs at high, Helium (D-153, Hydrogen's seat) and the Neon prose lane at medium.
        self.assertEqual([s["route"]["requested_effort"] for s in plan["steps"] if s["id"] in ("design", "batch", "draft")],
                         ["high", "medium", "medium"])
        # The writing step's Astra seat is a read-only CLI, so it falls back to the Sol host and says why.
        implement = next(s for s in plan["steps"] if s["id"] == "implement")
        self.assertEqual(implement["selection"]["mode"], "situational")
        self.assertEqual(orchestrate.ready_steps(plan, [], now)[:2], ["implement", "diagnose"])

    def test_ineligible_orca_writer_does_not_mask_eligible_sol_host(self):
        req, runtime, now = inputs()
        host = next(c for c in runtime["candidates"] if c["model"] == "gpt-6.2-sol")
        native = dict(host, id="preferred-native", transport="orca", resource_rank=0)
        runtime["candidates"].append(native)
        step = orchestrate.make_plan(req, {}, runtime, now)["steps"][0]
        self.assertEqual(step["route"]["transport"], "host")
        self.assertTrue(any(c["candidate_id"] == native["id"] and "ORCA_CODING_LANE_NOT_ALLOWED" in c["reasons"]
                            for c in step["rejected_candidates"]))

    def test_prose_draft_uses_neon_medium_then_carbon_medium_under_the_usage_ceiling(self):
        req, runtime, now = inputs()
        self.assertEqual(sorted(t["tool_ref"] for t in runtime["prose_tools"]),
                         ["gemini-4-carbon-medium", "gemini-4-neon-medium"])
        draft = next(s for s in orchestrate.make_plan(req, {}, runtime, now)["steps"] if s["id"] == "draft")
        self.assertEqual((draft["route"]["model"], draft["selection"]["rank"]), (agy_lanes.NEON, 0))
        self.assertEqual(draft["handoff"]["model"], "gemini-4-neon-medium")
        # Without the Neon lane, Carbon medium drafts at rank 1 and the skipped Neon rank is named.
        neon = next(t for t in runtime["prose_tools"] if t["tool_ref"] == "gemini-4-neon-medium")
        runtime["prose_tools"].remove(neon)
        draft = next(s for s in orchestrate.make_plan(req, {}, runtime, now)["steps"] if s["id"] == "draft")
        self.assertEqual((draft["route"]["model"], draft["selection"]["rank"], draft["handoff"]["model"]),
                         (agy_lanes.CARBON, 1, "gemini-4-carbon-medium"))
        self.assertEqual([item["rank"] for item in draft["selection"]["skipped"]], [0])
        runtime["prose_tools"].append(neon)
        # agy reports one Gemini usage for both families here, so the ceiling closes both prose lanes.
        for tool in runtime["prose_tools"]:
            tool["quota"]["used_pct"] = 85
        draft = next(s for s in orchestrate.make_plan(req, {}, runtime, now)["steps"] if s["id"] == "draft")
        self.assertIsNone(draft["route"])
        self.assertEqual(draft["errors"], ["KOREAN_PROSE_REQUIRES_VERIFIED_TOOL"])
        runtime["prose_tools"][0]["quota"]["used_pct"] = None
        draft = next(s for s in orchestrate.make_plan(req, {}, runtime, now)["steps"] if s["id"] == "draft")
        self.assertIsNone(draft["route"])

    def test_computer_use_rank_3_is_this_claude_session_on_opus_medium_or_above(self):
        # D-143 (Simon 2026-12-13) replaced the D-131 Astra seat: local Computer Use is rank 3 on this
        # Claude session's Opus 5.5; a Codex session's own Computer Use is the Terra lane (rank 2).
        # D-150 ranks it at medium. The session cannot lower its own effort, so medium or above stands.
        req, runtime, now = inputs()
        seat = next(c for c in runtime["candidates"] if c["model"] == "claude-opus-5-5")
        seat["host_ref"] = "current"
        tool = {"id": "cu", "transport": "computer-use", "host_surface": "claude", "host_ref": "current",
                "observed_at": now, "available": True, "interactive": True, "evidence": ["fixture tool inventory"]}
        runtime.update(host_ref="current", gui_tools=[tool])
        req["steps"] = [dict(id="screen", task_type="COMPUTER_USE", writes=False, skills=["vibe-bot"],
                             target="fixture window", gui_reason="screen-only", tool_route_available=False)]
        catalog = {"vibe-bot": {"name": "vibe-bot", "path": "/fixture/bot"}}
        def node():
            return orchestrate.make_plan(req, catalog, runtime, now)["steps"][0]
        chosen = node()
        self.assertEqual((chosen["route"]["model"], chosen["route"]["requested_effort"], chosen["selection"]["rank"]),
                         ("claude-opus-5-5", "xhigh", 3))
        self.assertEqual([item["tool"] for item in chosen["selection"]["skipped"]],
                         ["dots", "playwright", "codex-computer-use"])
        seat["host_ref"] = "another"
        self.assertIsNone(node()["route"])
        for effort in ("medium", "high", "max"):
            seat.update(host_ref="current", effective_effort=effort)
            self.assertEqual(node()["route"]["requested_effort"], effort)
        seat["effective_effort"] = "low"
        self.assertIn("GUI_HOST_MODEL_NOT_RANKED", str(node()["rejected_candidates"]))
        seat["effective_effort"] = "xhigh"
        tool["host_surface"] = "codex"
        self.assertIn("GUI_TOOL_HOST_UNSUPPORTED", str(node()["rejected_candidates"]))
