"""Hub D-149: the ChatGPT web image lane, planner to runner. Offline: no ChatGPT, no network.

The browser test drives the bound launcher against routed in-memory pages in headless Chromium and
is skipped when Playwright is not installed (CI); every other test runs without a browser.
"""
from __future__ import annotations

import asyncio
import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import execute_chatgpt_assets as ex  # noqa: E402
import orchestrate  # noqa: E402
import test_orchestrate as fixtures  # noqa: E402

try:
    from playwright.async_api import async_playwright
except ImportError:  # CI does not install Playwright.
    async_playwright = None

SKILL_SOURCE = SCRIPTS.parents[1] / "chatgpt-asset-chats"
NOW = fixtures.NOW


def window_policy(now):
    """The packaged table, made effective at `now` (the file's own window moves with each review)."""
    policy = json.loads(orchestrate.TASK_FIT_PATH.read_text(encoding="utf-8"))
    start = datetime.fromisoformat(now) - timedelta(hours=1)
    policy["checked_at"], policy["valid_until"] = start.isoformat(), (start + timedelta(days=7)).isoformat()
    return policy


def image_step(task="배경·캐릭터 시안을 만들어 줘", **changes):
    node = {"id": "art", "task": task, "task_type": "IMAGE_GENERATION", "depends_on": [], "writes": False}
    node.update(changes)
    return node


def copy_skill(root):
    target = Path(root) / "skills" / orchestrate.CHATGPT_ASSET_SKILL
    shutil.copytree(SKILL_SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return target


def catalog_for(skill_root):
    return orchestrate.discover_skills([str(Path(skill_root).parent)])


def make_plan(steps, catalog, now=NOW, image_tools=(), policy=None):
    registry = fixtures.fixture_registry([])
    registry["checked_at"] = now
    runtime = {"candidates": [], "tools": [], "observed_at": now, "image_tools": list(image_tools)}
    request = {"run_id": "d149-run", "steps": steps, "budget": {}}
    return orchestrate.make_plan(request, catalog, runtime, now, registry,
                                 policy if policy is not None else window_policy(now))


def call(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = ex.main(list(argv))
    lines = [json.loads(line) for line in out.getvalue().splitlines() if line.startswith("{")]
    return code, lines[-1] if lines else None


class PlannerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.skill = copy_skill(temp.name)
        self.catalog = catalog_for(self.skill)
        self.codex = fixtures.codex_image_tool()  # Eligible under the D-74 gate (42% used).

    def test_plain_asset_request_goes_to_chatgpt_web_even_with_codex_eligible(self):
        plan = make_plan([image_step()], self.catalog, image_tools=[self.codex])
        node = plan["steps"][0]
        self.assertEqual(plan["status"], "ready", node["errors"])
        self.assertEqual(node["image_request"], {"tool": "chatgpt-web", "source": "default"})
        self.assertEqual((node["route"]["transport"], node["route"]["model"], node["route"]["vendor"]),
                         ("chatgpt-web", "gpt-6-pro", "openai"))
        self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 0))
        handoff = node["handoff"]
        self.assertEqual((handoff["kind"], handoff["runner"], handoff["max_tabs"], handoff["completion"],
                          handoff["auto_fallback"], handoff["model_check"]),
                         ("chatgpt-web", "scripts/execute_chatgpt_assets.py", 5, "user-confirmed", None,
                          "GPT-6 Pro before every send"))
        skill_md = self.skill / "SKILL.md"
        self.assertEqual((handoff["skill"]["name"], Path(handoff["skill"]["path"]), handoff["skill"]["sha256"]),
                         (orchestrate.CHATGPT_ASSET_SKILL, skill_md.resolve(), ex.file_sha256(skill_md)))
        self.assertIn(handoff["skill"]["path"], node["skill_paths"])
        billing = node["route"]["billing"]
        self.assertEqual((billing["mode"], billing["attended"], billing["api_fallback_disabled"],
                          node["route"]["reserved_upper_usd"], node["route"]["actual_usd"]),
                         ("subscription", True, True, 0.0, None))
        self.assertEqual(node["rejected_candidates"], [])  # Codex was never assessed, let alone chosen.
        self.assertNotIn(self.codex["id"], json.dumps(node))

    def test_naming_codex_image_gen_keeps_the_d121_lane(self):
        for task in ("Codex image_gen으로 만들어", "코덱스 이미지로 아이콘 그려 줘", "image_gen으로 배경 만들어"):
            with self.subTest(task=task):
                plan = make_plan([image_step(task)], self.catalog, image_tools=[self.codex])
                node = plan["steps"][0]
                self.assertEqual(plan["status"], "ready", node["errors"])
                self.assertEqual(node["image_request"], {"tool": "codex-image", "source": "text"})
                self.assertEqual((node["handoff"]["kind"], node["handoff"]["runner"], node["handoff"]["one_send"]),
                                 ("codex-image", "scripts/execute_codex_image.py", True))
                self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 1))
                self.assertIn({"rank": 0, "tool": "chatgpt-web", "reasons": ["CODEX_IMAGE_REQUESTED"]},
                              node["selection"]["skipped"])
        # Turning Codex down, or the token-saving reason for this lane, does not choose it.
        for task in ("Codex 이미지 토큰 아끼게 배경 시안 만들어", "codex 말고 ChatGPT로 캐릭터 시안", "make icons without Codex"):
            with self.subTest(task=task):
                node = make_plan([image_step(task)], self.catalog, image_tools=[self.codex])["steps"][0]
                self.assertEqual(node["image_request"]["tool"], "chatgpt-web")

    def test_missing_skill_blocks_and_never_picks_codex(self):
        for catalog in ({}, {orchestrate.CHATGPT_ASSET_SKILL: dict(self.catalog[orchestrate.CHATGPT_ASSET_SKILL],
                                                                     sha256=None)}):
            with self.subTest(catalog=bool(catalog)):
                plan = make_plan([image_step()], catalog, image_tools=[self.codex])
                node = plan["steps"][0]
                self.assertEqual(plan["status"], "blocked")
                self.assertEqual(node["errors"], ["IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL", "IMAGE_WEB_SKILL_NOT_FOUND"])
                self.assertIsNone(node["route"])
                self.assertIsNone(node["handoff"])
                self.assertEqual(node["rejected_candidates"], [])
                self.assertEqual((node["selection"]["mode"], node["selection"]["reason"], node["selection"]["on_blocked"]),
                                 ("situational", "IMAGE_WEB_SKILL_NOT_FOUND", "ask Simon"))

    def test_explicit_image_tool_wins_over_the_text(self):
        node = make_plan([image_step("Codex image_gen으로 만들어", image_tool="chatgpt-web")], self.catalog,
                         image_tools=[self.codex])["steps"][0]
        self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                         ({"tool": "chatgpt-web", "source": "image_tool"}, "chatgpt-web"))
        node = make_plan([image_step(image_tool="codex-image")], self.catalog, image_tools=[self.codex])["steps"][0]
        self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                         ({"tool": "codex-image", "source": "image_tool"}, "codex-image"))
        with self.assertRaisesRegex(ValueError, "image_tool must be chatgpt-web or codex-image"):
            make_plan([image_step(image_tool="paid-api")], self.catalog)

    def test_planner_writes_the_choice_and_a_request_cannot_supply_it(self):
        node = make_plan([image_step(image_request={"tool": "codex-image", "source": "image_tool"})],
                         self.catalog)["steps"][0]
        self.assertEqual(node["image_request"], {"tool": "chatgpt-web", "source": "default"})


class RunnerTests(unittest.TestCase):
    """Runner states without a browser: the journal is written as the launcher writes it."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skill = copy_skill(self.root)
        self.now = datetime.now(timezone.utc).isoformat()
        plan = make_plan([image_step()], catalog_for(self.skill), now=self.now)
        self.assertEqual(plan["status"], "ready", plan["steps"][0]["errors"])
        self.plan = self.root / "plan.json"
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        self.brief = self.root / "work" / "assets.json"
        self.brief.parent.mkdir()
        self.write_brief(["배경", "주인공", "아이콘"])
        self.images = self.root / "work" / "assets-images"
        _, self.launcher = ex.load_launcher(self.skill)

    def write_brief(self, names):
        areas = [{"name": n, "sample": n + " 대표 시안 한 장.", "finals": [n + " 밤 버전"]} for n in names]
        self.brief.write_text(json.dumps({"style": "평면 일러스트", "areas": areas}, ensure_ascii=False),
                              encoding="utf-8")

    def args(self, command, *extra):
        if command in ("check", "run"):
            return (command, "--plan", str(self.plan), "--node", "art", "--brief", str(self.brief), *extra)
        return (command, "--brief", str(self.brief), *extra)

    def start(self, submit=True):
        with patch.object(ex, "launch", return_value=0) as launch:
            code, out = call(*self.args("run", *(["--submit"] if submit else [])))
        self.assertEqual((code, out["launcher_exit"]), (0, 0))
        return launch.call_args

    def record(self, statuses):
        prompts = self.launcher.read_brief(self.brief)
        journal = self.launcher.Journal(self.brief.with_name(self.brief.name + ".chats.json"))
        for name, status in statuses.items():
            journal.record(name, prompts[name], status)

    def image(self, name, data=b"\x89PNG fixture"):
        self.images.mkdir(exist_ok=True)
        (self.images / name).write_bytes(data)
        return str(self.images / name)

    def test_check_resolves_the_bound_skill_and_counts_tabs(self):
        code, out = call(*self.args("check"))
        self.assertEqual(code, 0, out)
        self.assertEqual((Path(out["skill"]), Path(out["launcher"])),
                         ((self.skill / "SKILL.md").resolve(), (self.skill / "scripts" / "open_chats.py").resolve()))
        self.assertEqual((out["areas"], out["pending"], out["tabs_to_open"]), (3, 3, 3))
        self.write_brief([str(i) for i in range(7)])
        self.assertEqual(call(*self.args("check"))[1]["tabs_to_open"], 5)

    def test_run_starts_the_bound_launcher_once_and_reports_no_completion(self):
        argv = self.start()[0][0]
        self.assertEqual(argv, [sys.executable, str((self.skill / "scripts" / "open_chats.py").resolve()),
                                str(self.brief.resolve()), "--tabs", "3", "--submit"])
        status = json.loads(self.brief.with_name("assets.json.vibe.json").read_text(encoding="utf-8"))
        self.assertEqual((status["run_id"], status["node"], status["areas"]), ("d149-run", "art", {}))
        with patch.object(ex, "launch", return_value=1):
            self.assertEqual(call(*self.args("run", "--tabs", "2"))[0], 4)
        stale = json.loads(self.plan.read_text(encoding="utf-8"))
        stale["steps"][0]["handoff"]["auto_fallback"] = "codex-image"
        self.plan.write_text(json.dumps(stale), encoding="utf-8")
        with patch.object(ex, "launch") as launch:
            self.assertEqual(call(*self.args("run"))[1]["error"], "IMAGE_WEB_PLAN_CHANGED")
        launch.assert_not_called()

    def test_never_complete_before_every_area_is_confirmed(self):
        self.start()
        code, out = call(*self.args("status"))
        self.assertEqual((code, out["state"], out["counts"]), (0, "not_started", {"not_opened": 3}))
        self.record({"배경": "submit-clicked", "주인공": "submit-clicked", "아이콘": "check-chat-before-retry"})
        out = call(*self.args("status"))[1]
        self.assertEqual(out["state"], "waiting_user")
        self.assertEqual([a["state"] for a in out["areas"]], ["waiting_review", "waiting_review", "uncertain_check_chat"])
        code, out = call(*self.args("confirm", "--area", "배경", "--file", self.image("bg.png")))
        self.assertEqual((code, out["state"]), (0, "final"))
        out = call(*self.args("status"))[1]
        self.assertEqual((out["state"], out["counts"]),
                         ("waiting_user", {"final": 1, "waiting_review": 1, "uncertain_check_chat": 1}))
        call(*self.args("confirm", "--area", "주인공", "--file", "hero.png", "--file", self.image("hero.png")))
        self.assertEqual(call(*self.args("status"))[1]["state"], "waiting_user")
        call(*self.args("confirm", "--area", "아이콘", "--file", self.image("icon (2).png")))
        out = call(*self.args("status"))[1]
        self.assertEqual((out["state"], out["counts"]), ("complete", {"final": 3}))
        self.assertEqual(out["areas"][1]["files"][0]["name"], "hero.png")  # One record per file.
        # A confirmed file that changes afterwards no longer counts as delivered.
        (self.images / "bg.png").write_bytes(b"edited")
        out = call(*self.args("status"))[1]
        self.assertEqual((out["state"], out["areas"][0]["state"]), ("waiting_user", "waiting_review"))
        self.assertIn("CONFIRMED_FILE_MISSING_OR_CHANGED:bg.png", out["areas"][0]["problems"])

    def test_confirm_refusals(self):
        self.start(submit=False)
        self.record({"배경": "submit-clicked", "주인공": "draft"})
        cases = [(("--area", "아이콘", "--file", self.image("a.png")), "IMAGE_WEB_AREA_NOT_SENT"),
                 (("--area", "주인공", "--file", self.image("b.png")), "IMAGE_WEB_AREA_NOT_SENT"),
                 (("--area", "없는 영역", "--file", self.image("c.png")), "IMAGE_WEB_AREA_UNKNOWN"),
                 (("--area", "배경", "--file", str(self.brief)), "IMAGE_WEB_FILE_OUTSIDE_IMAGES"),
                 (("--area", "배경", "--file", "../assets.json"), "IMAGE_WEB_FILE_OUTSIDE_IMAGES"),
                 (("--area", "배경", "--file", self.image("empty.png", b"")), "IMAGE_WEB_FILE_EMPTY_OR_NOT_REGULAR"),
                 (("--area", "배경", "--file", str(self.images)), "IMAGE_WEB_FILE_OUTSIDE_IMAGES"),
                 (("--area", "배경", "--file", "missing.png"), "IMAGE_WEB_FILE_NOT_FOUND")]
        for extra, error in cases:
            with self.subTest(error=error, extra=extra[1]):
                code, out = call(*self.args("confirm", *extra))
                self.assertEqual((code, out["ok"], out["error"]), (3, False, error))
        status = json.loads(self.brief.with_name("assets.json.vibe.json").read_text(encoding="utf-8"))
        self.assertEqual(status["areas"], {})
        # A draft that Simon sent from the tab is confirmed only when that is said explicitly.
        code, out = call(*self.args("confirm", "--area", "주인공", "--file", self.image("b.png"), "--user-sent"))
        self.assertEqual((code, out["state"]), (0, "final"))
        # Revisions to an opened area belong in its chat, not in a rewritten brief.
        self.brief.write_text(self.brief.read_text(encoding="utf-8").replace("배경 대표", "배경 수정"), encoding="utf-8")
        self.assertEqual(call(*self.args("check"))[1]["error"], "IMAGE_WEB_BRIEF_CHANGED")
        self.assertEqual(call(*self.args("confirm", "--area", "배경", "--file", self.image("d.png")))[1]["error"],
                         "IMAGE_WEB_BRIEF_CHANGED")
        self.assertIn("BRIEF_CHANGED_AFTER_OPEN", call(*self.args("status"))[1]["areas"][0]["problems"])

    def test_a_changed_skill_is_refused_everywhere(self):
        self.start()
        self.record({"배경": "submit-clicked"})
        skill_md = self.skill / "SKILL.md"
        skill_md.write_bytes(skill_md.read_bytes() + b"\nchanged\n")
        for command, extra in (("check", ()), ("run", ()), ("status", ()),
                               ("confirm", ("--area", "배경", "--file", self.image("bg.png")))):
            with self.subTest(command=command), patch.object(ex, "launch") as launch:
                code, out = call(*self.args(command, *extra))
                self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_SKILL_CHANGED"))
                launch.assert_not_called()

    def test_launcher_outside_the_skill_is_refused(self):
        outside = self.root / "elsewhere.py"
        outside.write_text("raise SystemExit('must not load')\n", encoding="utf-8")
        launcher = self.skill / "scripts" / "open_chats.py"
        launcher.unlink()
        try:
            launcher.symlink_to(outside)
        except OSError as exc:  # Windows without symlink rights.
            self.skipTest("symlinks unavailable: " + type(exc).__name__)
        with self.assertRaises(ex.Refused) as caught:
            ex.load_launcher(self.skill)
        self.assertEqual(caught.exception.code, "IMAGE_WEB_LAUNCHER_OUTSIDE_SKILL")

    def test_wrong_route_is_a_plan_error(self):
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        plan["steps"][0]["handoff"]["kind"] = "codex-image"
        plan["plan_digest"] = orchestrate.digest({k: v for k, v in plan.items() if k != "plan_digest"})
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        code, out = call(*self.args("check"))
        self.assertEqual((code, out["error"]), (2, "IMAGE_WEB_ROUTE_REQUIRED"))
        self.assertEqual(call(*self.args("status"))[1]["error"], "IMAGE_WEB_NOT_STARTED")


PICKER = '<button data-testid="model-switcher-dropdown-button">6 Pro</button>'
FORM = PICKER + """<textarea id="prompt-textarea"></textarea>
<button data-testid="send-button" onclick="window.sent.push(document.querySelector('textarea').value)">Send</button>
<script>window.sent = [];</script>"""


@unittest.skipUnless(async_playwright, "Playwright is not installed")
class BrowserTests(unittest.IsolatedAsyncioTestCase):
    """Six areas through the bound launcher: five tabs, the sixth after one closes. Pages are routed
    in memory; nothing reaches chatgpt.com."""

    async def test_six_areas_five_tabs_then_user_confirmation(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        skill = copy_skill(root)
        now = datetime.now(timezone.utc).isoformat()
        plan_file = root / "plan.json"
        plan_file.write_text(json.dumps(make_plan([image_step()], catalog_for(skill), now=now)), encoding="utf-8")
        brief = root / "work" / "assets.json"
        brief.parent.mkdir()
        names = ["하늘 배경", "숲 배경", "주인공", "동료", "적", "아이콘"]
        brief.write_text(json.dumps({"style": "평면 일러스트", "areas": [
            {"name": n, "sample": n + " 대표 시안.", "finals": ["밤 버전"]} for n in names]}, ensure_ascii=False),
            encoding="utf-8")
        plan_args = ("--plan", str(plan_file), "--node", "art", "--brief", str(brief))
        code, out = call("check", *plan_args)
        self.assertEqual((code, out["pending"], out["tabs_to_open"]), (0, 6, 5))
        with patch.object(ex, "launch", return_value=0):
            self.assertEqual(call("run", "--submit", *plan_args)[0], 0)
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        _, launcher = ex.load_launcher(Path(plan["steps"][0]["handoff"]["skill"]["path"]).parent)
        prompts = launcher.read_brief(brief)
        journal_path = brief.with_name(brief.name + ".chats.json")

        pw = await async_playwright().start()
        self.addAsyncCleanup(pw.stop)
        browser = await pw.chromium.launch()
        self.addAsyncCleanup(browser.close)
        ctx = await browser.new_context()
        await ctx.route("**/*", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=FORM))
        closed = asyncio.Event()

        async def sent(n):
            async with asyncio.timeout(15):
                while sum(e["status"] == "submit-clicked" for e in launcher.Journal(journal_path).entries.values()) < n:
                    await asyncio.sleep(.02)

        task = asyncio.create_task(launcher.dispatch(ctx, prompts, launcher.Journal(journal_path), 5, True, closed))
        await sent(5)
        self.assertEqual(len(ctx.pages), 5)
        self.assertFalse(task.done())
        out = call("status", "--brief", str(brief))[1]
        self.assertEqual((out["state"], out["counts"]), ("waiting_user", {"waiting_review": 5, "not_opened": 1}))
        images = brief.parent / "assets-images"
        images.mkdir()
        (images / "a.png").write_bytes(b"png")
        code, out = call("confirm", "--brief", str(brief), "--area", "아이콘", "--file", "a.png")
        self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_AREA_NOT_SENT"))
        await ctx.pages[0].close()
        await asyncio.wait_for(task, 15)
        self.assertEqual(len(ctx.pages), 5)
        self.assertEqual(await ctx.pages[-1].evaluate("window.sent"), [prompts["아이콘"]])
        out = call("status", "--brief", str(brief))[1]
        self.assertEqual((out["state"], out["counts"]), ("waiting_user", {"waiting_review": 6}))
        for index, name in enumerate(names):
            (images / f"{index}.png").write_bytes(b"png" + bytes([index]))
            code, out = call("confirm", "--brief", str(brief), "--area", name, "--file", f"{index}.png")
            self.assertEqual(code, 0, out)
            expected = "complete" if index == len(names) - 1 else "waiting_user"
            self.assertEqual(call("status", "--brief", str(brief))[1]["state"], expected)


if __name__ == "__main__":
    unittest.main()
