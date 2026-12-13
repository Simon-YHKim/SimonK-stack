"""Hub D-149: the ChatGPT web image lane, planner to runner. Offline: no ChatGPT, no network.

The browser test drives the pinned launcher against routed in-memory pages in headless Chromium and
is skipped when Playwright is not installed (CI); every other test runs without a browser.
"""
from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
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

# Text that names the Codex image tool (D-121 lane): the whole token image_gen, or Codex/코덱스 followed by
# image/이미지. A same-sentence negation of another mention does not cancel it.
CODEX_DIRECTIVES = (
    "Codex image_gen으로 만들어", "Use Codex image_gen for the hero art. Avoid Codex for copy.",
    "Use Codex image_gen for the hero art and avoid Codex for the copy",
    "codex image gen, please: three icons", "Codex's image_gen for the map", "Use image_gen for the icons",
    "코덱스 이미지로 아이콘 그려 줘", "코덱스 이미지 생성으로 아이콘 세트 만들어", "image_gen으로 스프라이트 뽑아 줘",
    "Codex image generation for the title card, please", "Codex 이미지로 배경 만들어",
    "카피는 Codex 쓰지 말고 배경은 Codex 이미지로 그려 줘",
)
# Mentions, references, negations and other work stay on the ChatGPT web lane.
WEB_REQUESTS = (
    "Create an icon for an image-generation app.", "Codex 이미지 가이드를 참고해 배경을 그려 줘",
    "Draw the image generation pipeline diagram", "Generate a sprite sheet for my image_generation demo",
    "Make a logo for a codex-style notebook app", "Codex로 만든 스타일 가이드를 참고해 배경 그려 줘",
    "Avoid Codex for copy", "make icons without Codex", "Don't use Codex image_gen; draw it in the web UI",
    "Use ChatGPT instead of Codex image_gen", "Not Codex image_gen: use the ChatGPT tabs",
    "Codex 말고 ChatGPT로 그려 줘", "Codex image_gen 말고 웹으로 해 줘", "Codex 이미지 토큰 아끼게 배경 시안 만들어",
    "배경 시안 만들어 줘", "Use Codex to create the README. Draw the icon in ChatGPT.",
    "The Codex image docs say PNG; draw it in ChatGPT",
)
# A Codex request phrased with a verb only: the text backstop does not catch it, so the coordinator sets
# image_tool: codex-image (vibe SKILL.md). Missing it keeps the web default, the safe direction.
NEEDS_IMAGE_TOOL = (
    "Generate the icon with Codex", "Use Codex to generate an image of the castle", "Have Codex draw the title card",
    "Codex로 배경을 그려 줘", "ChatGPT 대신 Codex로 그려 줘",
)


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


def load_launcher(skill_root):
    """The skill's open_chats module, for tests only: they write journals exactly as the launcher does."""
    scripts = Path(skill_root) / "scripts"
    saved = sys.modules.pop("pro_model", None)
    sys.path.insert(0, str(scripts))
    try:
        spec = importlib.util.spec_from_file_location("d149_open_chats", scripts / "open_chats.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(scripts))
        sys.modules.pop("pro_model", None)
        if saved is not None:
            sys.modules["pro_model"] = saved
    return module


def copy_skill(root):
    target = Path(root) / "skills" / orchestrate.CHATGPT_ASSET_SKILL
    shutil.copytree(SKILL_SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return target


def catalog_for(skill_root):
    return orchestrate.discover_skills([str(Path(skill_root).parent)])


def make_plan(steps, catalog, now=NOW, image_tools=(), policy=None, run_id="d149-run"):
    registry = fixtures.fixture_registry([])
    registry["checked_at"] = now
    runtime = {"candidates": [], "tools": [], "observed_at": now, "image_tools": list(image_tools)}
    request = {"run_id": run_id, "steps": steps, "budget": {}}
    return orchestrate.make_plan(request, catalog, runtime, now, registry,
                                 policy if policy is not None else window_policy(now))


def redigest(plan):
    plan["plan_digest"] = orchestrate.digest({k: v for k, v in plan.items() if k != "plan_digest"})
    return plan


def link_dir(link, target):
    """A directory junction on Windows (no privilege needed), a symlink elsewhere."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def outputs(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = ex.main(list(argv))
    return code, [json.loads(line) for line in out.getvalue().splitlines() if line.startswith("{")]


def call(*argv):
    code, lines = outputs(*argv)
    return code, lines[-1] if lines else None


class FakeProcess:
    pid = 4242

    def __init__(self, code=0):
        self.code = code

    def wait(self):
        return self.code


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
        # The executable code is pinned too, not only SKILL.md.
        self.assertEqual(handoff["skill"]["files"], {rel: ex.file_sha256(self.skill / rel)
                                                     for rel in ("scripts/open_chats.py", "scripts/pro_model.py")})
        self.assertIn(handoff["skill"]["path"], node["skill_paths"])
        # The skill is also the IMAGE_GENERATION hint (D-148 card); it is read once.
        self.assertEqual(node["skill_hints"], {"read": [orchestrate.CHATGPT_ASSET_SKILL], "absent": []})
        self.assertEqual(handoff["read_skills"].count(handoff["skill"]["path"]), 1)
        billing = node["route"]["billing"]
        self.assertEqual((billing["mode"], billing["attended"], billing["api_fallback_disabled"],
                          node["route"]["reserved_upper_usd"], node["route"]["actual_usd"]),
                         ("subscription", True, True, 0.0, None))
        self.assertEqual(node["rejected_candidates"], [])  # Codex was never assessed, let alone chosen.
        self.assertNotIn(self.codex["id"], json.dumps(node))

    def test_explicit_codex_directives_keep_the_d121_lane(self):
        cases = [image_step(task) for task in CODEX_DIRECTIVES]
        # A separate "avoid Codex" directive in another field does not cancel the explicit request.
        cases.append(image_step("Use Codex image_gen for the hero art", acceptance=["Avoid Codex for copy."]))
        for step in cases:
            with self.subTest(task=step["task"]):
                plan = make_plan([step], self.catalog, image_tools=[self.codex])
                node = plan["steps"][0]
                self.assertEqual(plan["status"], "ready", node["errors"])
                self.assertEqual(node["image_request"], {"tool": "codex-image", "source": "text"})
                self.assertEqual((node["handoff"]["kind"], node["handoff"]["runner"], node["handoff"]["one_send"]),
                                 ("codex-image", "scripts/execute_codex_image.py", True))
                self.assertEqual((node["selection"]["mode"], node["selection"]["rank"]), ("ranked", 1))
                self.assertIn({"rank": 0, "tool": "chatgpt-web", "reasons": ["CODEX_IMAGE_REQUESTED"]},
                              node["selection"]["skipped"])
                # Codex never reads the web lane's skill, though it is the task type's hint.
                self.assertEqual((node["skill_hints"]["read"], node["handoff"]["read_skills"]), ([], []))

    def test_mentions_and_turned_down_codex_stay_on_the_web(self):
        for task in WEB_REQUESTS:
            with self.subTest(task=task):
                node = make_plan([image_step(task)], self.catalog, image_tools=[self.codex])["steps"][0]
                self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                                 ({"tool": "chatgpt-web", "source": "default"}, "chatgpt-web"))

    def test_a_verb_only_codex_request_needs_the_explicit_field(self):
        for task in NEEDS_IMAGE_TOOL:
            with self.subTest(task=task):
                node = make_plan([image_step(task)], self.catalog, image_tools=[self.codex])["steps"][0]
                self.assertEqual(node["image_request"], {"tool": "chatgpt-web", "source": "default"})
                node = make_plan([image_step(task, image_tool="codex-image")], self.catalog,
                                 image_tools=[self.codex])["steps"][0]
                self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                                 ({"tool": "codex-image", "source": "image_tool"}, "codex-image"))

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

    def test_missing_launcher_code_blocks_the_plan(self):
        (self.skill / "scripts" / "pro_model.py").unlink()
        plan = make_plan([image_step()], catalog_for(self.skill), image_tools=[self.codex])
        node = plan["steps"][0]
        self.assertEqual((plan["status"], node["errors"], node["handoff"], node["rejected_candidates"]),
                         ("blocked", ["IMAGE_GENERATION_REQUIRES_VERIFIED_TOOL", "IMAGE_WEB_LAUNCHER_MISSING"],
                          None, []))
        self.assertEqual(node["selection"]["on_blocked"], "ask Simon")

    def test_explicit_image_tool_wins_over_the_text(self):
        node = make_plan([image_step("Codex image_gen으로 만들어", image_tool="chatgpt-web")], self.catalog,
                         image_tools=[self.codex])["steps"][0]
        self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                         ({"tool": "chatgpt-web", "source": "image_tool"}, "chatgpt-web"))
        node = make_plan([image_step(image_tool="codex-image")], self.catalog, image_tools=[self.codex])["steps"][0]
        self.assertEqual((node["image_request"], node["handoff"]["kind"]),
                         ({"tool": "codex-image", "source": "image_tool"}, "codex-image"))
        with self.assertRaisesRegex(ValueError, "image_tool must be chatgpt-web, codex-image or host-image"):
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
        self.pin = plan["steps"][0]["handoff"]["skill"]
        self.brief = self.root / "work" / "assets.json"
        self.brief.parent.mkdir()
        self.write_brief(["배경", "주인공", "아이콘"])
        self.images = self.root / "work" / "assets-images"
        self.journal = self.brief.with_name(self.brief.name + ".chats.json")
        self.status_file = self.brief.with_name(self.brief.name + ".vibe.json")
        self.launcher = load_launcher(self.skill)

    def write_brief(self, names):
        areas = [{"name": n, "sample": n + " 대표 시안 한 장.", "finals": [n + " 밤 버전"]} for n in names]
        self.brief.write_text(json.dumps({"style": "평면 일러스트", "areas": areas}, ensure_ascii=False),
                              encoding="utf-8")

    def args(self, command, *extra, plan=None):
        return (command, "--plan", str(plan or self.plan), "--node", "art", "--brief", str(self.brief), *extra)

    def start(self, submit=True, plan=None, extra=()):
        with patch.object(ex, "launch", return_value=FakeProcess(0)) as launch:
            code, out = call(*self.args("run", *(["--submit"] if submit else []), *extra, plan=plan))
        self.assertEqual((code, out["launcher_exit"]), (0, 0))
        return launch.call_args

    def record(self, statuses):
        prompts = self.launcher.read_brief(self.brief)
        journal = self.launcher.Journal(self.journal)
        for name, status in statuses.items():
            journal.record(name, prompts[name], status)

    def image(self, name, data=b"\x89PNG fixture"):
        self.images.mkdir(exist_ok=True)
        (self.images / name).write_bytes(data)
        return str(self.images / name)

    def confirm_all(self):
        self.record({"배경": "submit-clicked", "주인공": "submit-clicked", "아이콘": "submit-clicked"})
        for name, file in (("배경", "bg.png"), ("주인공", "hero.png"), ("아이콘", "icon.png")):
            self.assertEqual(call(*self.args("confirm", "--area", name, "--file", self.image(file)))[0], 0)
        self.assertEqual(call(*self.args("status"))[1]["state"], "complete")

    def test_check_resolves_the_bound_skill_and_counts_tabs(self):
        code, out = call(*self.args("check"))
        self.assertEqual(code, 0, out)
        self.assertEqual((Path(out["skill"]), Path(out["launcher"])),
                         ((self.skill / "SKILL.md").resolve(), (self.skill / "scripts" / "open_chats.py").resolve()))
        self.assertEqual((out["areas"], out["pending"], out["tabs_to_open"]), (3, 3, 3))
        self.write_brief([str(i) for i in range(7)])
        self.assertEqual(call(*self.args("check"))[1]["tabs_to_open"], 5)

    def test_run_starts_the_pinned_launcher_once_and_reports_no_completion(self):
        argv = self.start()[0][0]
        scripts = (self.skill / "scripts").resolve()
        self.assertEqual(argv, [sys.executable, "-B", "-E", "-P", "-c", ex.BOOTSTRAP,
                                str(scripts / "open_chats.py"), self.pin["files"]["scripts/open_chats.py"],
                                str(scripts / "pro_model.py"), self.pin["files"]["scripts/pro_model.py"],
                                str(self.brief.resolve()), "--tabs", "3", "--require-journal", "--submit"])
        status = json.loads(self.status_file.read_text(encoding="utf-8"))
        self.assertEqual((status["run_id"], status["node"], status["areas"]), ("d149-run", "art", {}))
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        self.assertEqual(status["dispatch"], {"run_id": "d149-run", "node": "art", "plan_digest": plan["plan_digest"],
                                              "areas": {n: ex.prompt_digest(p) for n, p in
                                                        self.launcher.read_brief(self.brief).items()}})
        self.assertEqual(json.loads(self.journal.read_text(encoding="utf-8")), {})  # Initialized before dispatch.
        with patch.object(ex, "launch", return_value=FakeProcess(1)):
            self.assertEqual(call(*self.args("run", "--tabs", "2"))[0], 4)
        # A launcher that cannot start is exit 4, and nothing claims it was launched.
        with patch.object(ex, "launch", side_effect=FileNotFoundError("python")):
            code, lines = outputs(*self.args("run"))
        self.assertEqual((code, lines[-1]["error"]), (4, "IMAGE_WEB_LAUNCH_FAILED"))
        self.assertFalse(any(line.get("launched") for line in lines))
        # An edited plan fails its digest; a re-digested one still fails the no-fallback rule.
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        plan["steps"][0]["handoff"]["auto_fallback"] = "codex-image"
        for edited, expected in ((plan, (2, "IMAGE_WEB_PLAN_CHANGED")),
                                 (redigest(json.loads(json.dumps(plan))), (2, "IMAGE_WEB_ROUTE_REQUIRED"))):
            self.plan.write_text(json.dumps(edited), encoding="utf-8")
            with self.subTest(expected=expected), patch.object(ex, "launch") as launch:
                code, out = call(*self.args("run"))
                self.assertEqual((code, out["error"]), expected)
                launch.assert_not_called()

    def test_bootstrap_runs_only_the_pinned_bytes(self):
        skill = ex.bound_skill(self.pin)
        argv = ex.launcher_argv(skill, self.brief.resolve(), 3, False) + ["--check"]
        (self.root / "pro_model.py").write_text("raise SystemExit('planted helper ran')\n", encoding="utf-8")

        def launched():
            done = subprocess.run(argv, cwd=self.root, capture_output=True, timeout=60)
            return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

        code, out, err = launched()  # Started by /vibe, the launcher needs the journal `run` creates.
        self.assertNotEqual(code, 0)
        self.assertIn("작업 기록", err)
        self.assertNotIn("영역", out)
        self.journal.write_text("{}", encoding="utf-8")
        code, out, err = launched()  # The working folder's pro_model.py is never imported.
        self.assertEqual(code, 0, err)
        self.assertIn("영역 3개", out)
        for relpath in ("scripts/pro_model.py", "scripts/open_chats.py"):
            path = self.skill / relpath
            original = path.read_bytes()
            path.write_bytes(original + b"\n# changed after the plan\n")
            try:
                code, out, err = launched()
            finally:
                path.write_bytes(original)
            with self.subTest(relpath=relpath):
                self.assertNotEqual(code, 0)
                self.assertIn("IMAGE_WEB_SKILL_CHANGED", err)
                self.assertNotIn("영역", out)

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

    def test_stale_confirmations_never_count(self):
        self.start()
        self.confirm_all()
        # The chat was reopened with another prompt: the old confirmation is not for it.
        entries = json.loads(self.journal.read_text(encoding="utf-8"))
        original = entries["배경"]["digest"]
        entries["배경"]["digest"] = "0" * 64
        self.journal.write_text(json.dumps(entries), encoding="utf-8")
        area = call(*self.args("status"))[1]["areas"][0]
        self.assertEqual((area["state"], area["problems"]),
                         ("waiting_review", ["BRIEF_CHANGED_AFTER_OPEN", "CONFIRMATION_DOES_NOT_MATCH_THIS_CHAT"]))
        entries["배경"]["digest"] = original
        self.journal.write_text(json.dumps(entries), encoding="utf-8")
        # The brief changed after the chat opened: never final, whatever was confirmed.
        text = self.brief.read_text(encoding="utf-8")
        self.brief.write_text(text.replace("배경 대표", "배경 수정"), encoding="utf-8")
        out = call(*self.args("status"))[1]
        self.assertEqual((out["state"], out["areas"][0]["state"]), ("waiting_user", "waiting_review"))
        self.assertIn("BRIEF_CHANGED_AFTER_OPEN", out["areas"][0]["problems"])
        self.brief.write_text(text, encoding="utf-8")
        self.assertEqual(call(*self.args("status"))[1]["state"], "complete")
        # A confirmation written without run, node and prompt binding does not count.
        status = json.loads(self.status_file.read_text(encoding="utf-8"))
        status["areas"]["주인공"] = {k: v for k, v in status["areas"]["주인공"].items() if k != "prompt_digest"}
        self.status_file.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(call(*self.args("status"))[1]["areas"][1]["state"], "waiting_review")
        # Another run of the same brief starts without the earlier confirmations.
        other = self.root / "plan-2.json"
        other.write_text(json.dumps(make_plan([image_step()], catalog_for(self.skill), now=self.now,
                                              run_id="d149-run-2")), encoding="utf-8")
        self.assertEqual(call(*self.args("status", plan=other))[1]["error"], "IMAGE_WEB_NOT_STARTED")
        with patch.object(ex, "launch") as launch:  # Every chat is already open: nothing is sent again.
            self.assertEqual(call(*self.args("run", "--submit", plan=other))[1]["launched"], False)
        launch.assert_not_called()
        self.assertEqual(json.loads(self.status_file.read_text(encoding="utf-8"))["areas"], {})
        out = call(*self.args("status", plan=other))[1]
        self.assertEqual((out["run_id"], out["state"], out["counts"]), ("d149-run-2", "waiting_user", {"waiting_review": 3}))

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
        status = json.loads(self.status_file.read_text(encoding="utf-8"))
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

    def test_changed_skill_code_is_refused_everywhere(self):
        self.start()
        self.record({"배경": "submit-clicked"})
        for relpath in ("SKILL.md", "scripts/open_chats.py", "scripts/pro_model.py"):
            path = self.skill / relpath
            original = path.read_bytes()
            path.write_bytes(original + b"\n# changed after the plan\n")
            # The status file is not a source of the pin: rewriting it to the new hash changes nothing.
            status = json.loads(self.status_file.read_text(encoding="utf-8"))
            status["skill"]["sha256"] = ex.file_sha256(self.skill / "SKILL.md")
            status["skill"]["files"] = {rel: ex.file_sha256(self.skill / rel) for rel in status["skill"]["files"]}
            self.status_file.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
            for command, extra in (("check", ()), ("run", ()), ("status", ()),
                                   ("confirm", ("--area", "배경", "--file", self.image("bg.png")))):
                with self.subTest(relpath=relpath, command=command), patch.object(ex, "launch") as launch:
                    code, out = call(*self.args(command, *extra))
                    self.assertEqual((code, out["error"], out["detail"]), (3, "IMAGE_WEB_SKILL_CHANGED", relpath))
                    launch.assert_not_called()
            path.write_bytes(original)

    def test_code_outside_the_skill_is_refused(self):
        scripts = self.skill / "scripts"
        elsewhere = self.root / "elsewhere"
        shutil.copytree(scripts, elsewhere)
        shutil.rmtree(scripts)
        link_dir(scripts, elsewhere)  # Same bytes, same hashes, but outside the skill folder.
        code, out = call(*self.args("check"))
        self.assertEqual((code, out["error"], out["detail"]), (3, "IMAGE_WEB_LAUNCHER_OUTSIDE_SKILL",
                                                               "scripts/open_chats.py"))

    def test_redirected_images_folder_is_refused(self):
        self.start()
        self.record({"배경": "submit-clicked"})
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "bg.png").write_bytes(b"\x89PNG elsewhere")
        link_dir(self.images, elsewhere)
        for command, extra in (("check", ()), ("run", ()), ("status", ()),
                               ("confirm", ("--area", "배경", "--file", "bg.png"))):
            with self.subTest(command=command), patch.object(ex, "launch") as launch:
                code, out = call(*self.args(command, *extra))
                self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_IMAGES_REDIRECTED"))
                launch.assert_not_called()
        self.assertEqual(json.loads(self.status_file.read_text(encoding="utf-8"))["areas"], {})

    def test_missing_journal_stops_everything_until_simon_resets_it(self):
        self.start()
        self.record({"배경": "submit-clicked"})
        self.assertEqual(call(*self.args("confirm", "--area", "배경", "--file", self.image("bg.png")))[0], 0)
        self.journal.unlink()
        for extra in (("--submit",), ()):  # Drafts too: a draft run would recreate an empty journal.
            with self.subTest(extra=extra), patch.object(ex, "launch") as launch:
                code, out = call(*self.args("run", *extra))
                self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_JOURNAL_MISSING"))
                launch.assert_not_called()
        self.assertFalse(self.journal.exists())
        # After checking the open chats, Simon resets it explicitly; the reset is recorded.
        argv = self.start(submit=False, extra=("--reset-journal",))[0][0]
        self.assertIn("--require-journal", argv)
        self.assertEqual(json.loads(self.journal.read_text(encoding="utf-8")), {})
        status = json.loads(self.status_file.read_text(encoding="utf-8"))
        self.assertIn("journal_reset_at", status)
        self.assertEqual(status["areas"], {})  # The old confirmation can never match a new chat.
        self.record({"배경": "submit-clicked"})  # A new chat with the same prompt.
        self.assertEqual(call(*self.args("status"))[1]["areas"][0]["state"], "waiting_review")
        code, out = call(*self.args("run", "--reset-journal"))
        self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_JOURNAL_PRESENT"))

    def test_removing_an_unconfirmed_area_never_completes_the_node(self):
        self.start()
        self.record({"배경": "submit-clicked", "주인공": "submit-clicked", "아이콘": "submit-clicked"})
        for name, file in (("배경", "bg.png"), ("주인공", "hero.png")):
            self.assertEqual(call(*self.args("confirm", "--area", name, "--file", self.image(file)))[0], 0)
        self.write_brief(["배경", "주인공"])  # The unapproved 아이콘 leaves the brief.
        out = call(*self.args("status"))[1]
        self.assertEqual((out["state"], [a["name"] for a in out["areas"]]), ("waiting_user", ["배경", "주인공", "아이콘"]))
        self.assertEqual((out["areas"][2]["state"], out["areas"][2]["problems"]),
                         ("waiting_review", ["AREA_REMOVED_FROM_BRIEF"]))
        # Running the same plan again keeps the area set the run started with.
        with patch.object(ex, "launch") as launch:
            self.assertEqual(call(*self.args("run", "--submit"))[1]["launched"], False)
        launch.assert_not_called()
        self.assertEqual(call(*self.args("status"))[1]["state"], "waiting_user")
        # Simon can still approve it from its chat; only then is the node complete.
        code, out = call(*self.args("confirm", "--area", "아이콘", "--file", self.image("icon.png")))
        self.assertEqual((code, out["state"]), (0, "final"))
        self.assertEqual(call(*self.args("status"))[1]["state"], "complete")
        # The recorded set belongs to this run, node and plan: a status file that names another is refused.
        status = json.loads(self.status_file.read_text(encoding="utf-8"))
        status["dispatch"]["plan_digest"] = "0" * 64
        self.status_file.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(call(*self.args("status"))[1]["error"], "IMAGE_WEB_STATUS_INVALID")

    def test_no_command_runs_skill_code_in_the_runner(self):
        marker = self.root / "skill-code-ran"
        for relpath in ("scripts/open_chats.py", "scripts/pro_model.py"):
            path = self.skill / relpath
            path.write_bytes(path.read_bytes() + f"\nopen({str(marker)!r}, 'a').write({relpath!r})\n".encode())
        plan = make_plan([image_step()], catalog_for(self.skill), now=self.now)  # Pins the changed bytes.
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        self.journal.write_text("{}", encoding="utf-8")
        self.assertEqual(call(*self.args("check"))[0], 0)
        self.start()
        Path(self.journal).write_text(json.dumps({"배경": {"digest": ex.prompt_digest(
            ex.brief_prompts(self.brief)["배경"]), "status": "submit-clicked"}}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(call(*self.args("confirm", "--area", "배경", "--file", self.image("bg.png")))[0], 0)
        self.assertEqual(call(*self.args("status"))[1]["counts"], {"final": 1, "not_opened": 2})
        self.assertFalse(marker.exists())

    def test_the_runner_reads_a_brief_exactly_as_the_launcher_does(self):
        briefs = [{"style": "평면", "areas": [{"name": " 배경 ", "sample": " 밤 하늘 ", "finals": [" 낮 ", "새벽"]},
                                            {"name": "아이콘", "sample": "작은 별"}]},
                  {"areas": [{"name": "a", "sample": "b", "finals": []}]}]
        for brief in briefs:
            self.brief.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8-sig")
            self.assertEqual(ex.brief_prompts(self.brief), self.launcher.read_brief(self.brief))
        for bad in ([], {"areas": []}, {"style": 1, "areas": [{"name": "a", "sample": "b"}]},
                    {"areas": [{"name": "a", "sample": " "}]}, {"areas": [{"name": "a", "sample": "b", "finals": "c"}]},
                    {"areas": [{"name": "a", "sample": "b"}, {"name": " a", "sample": "c"}]}):
            self.brief.write_text(json.dumps(bad), encoding="utf-8")
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.launcher.read_brief(self.brief)
                with self.assertRaises(ex.Refused) as caught:
                    ex.brief_prompts(self.brief)
                self.assertEqual(caught.exception.code, "IMAGE_WEB_BRIEF_INVALID")

    def test_state_writes_are_exclusive_locked_and_fail_closed(self):
        # A hard link planted at any predictable temporary name is never written through.
        victim = self.root / "victim.txt"
        victim.write_bytes(b"untouched")
        for target in (self.status_file, self.journal):
            for name in (target.name + ".tmp", target.stem + ".tmp", target.name + ".part"):
                os.link(victim, target.with_name(name))
        self.start()
        self.record({"배경": "submit-clicked"})  # The launcher's journal write, same rule.
        self.assertEqual(call(*self.args("confirm", "--area", "배경", "--file", self.image("bg.png")))[0], 0)
        self.assertEqual(victim.read_bytes(), b"untouched")
        self.assertEqual(sorted(p.name for p in self.brief.parent.iterdir() if p.name.startswith(".")), [])
        # One writer at a time: a held lock refuses, naming the file, and writes nothing.
        lock = self.brief.with_name(self.brief.name + ".vibe.lock")
        lock.write_text("1", encoding="utf-8")
        before = self.status_file.read_bytes()
        with patch.object(ex, "LOCK_WAIT_SECONDS", .1):
            for command, extra in (("confirm", ("--area", "배경", "--file", "bg.png")), ("run", ())):
                with self.subTest(command=command), patch.object(ex, "launch") as launch:
                    code, out = call(*self.args(command, *extra))
                    self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_STATUS_LOCKED"))
                    self.assertIn(lock.name, out["detail"])
                    launch.assert_not_called()
        self.assertEqual(self.status_file.read_bytes(), before)
        lock.unlink()
        # A failed write is a structured refusal (exit 4), not a traceback, and leaves the old file.
        with patch.object(ex.tempfile, "mkstemp", side_effect=PermissionError("denied")):
            code, out = call(*self.args("confirm", "--area", "배경", "--file", "bg.png"))
        self.assertEqual((code, out["error"], out["detail"]), (4, "IMAGE_WEB_STATE_WRITE_FAILED",
                                                              self.status_file.name + ": PermissionError"))
        self.assertEqual(self.status_file.read_bytes(), before)
        self.assertFalse(lock.exists())
        # So is a lock whose PID cannot be written; the lock does not stay behind.
        with patch.object(ex.os, "fdopen", side_effect=OSError(28, "No space left on device")):
            code, out = call(*self.args("confirm", "--area", "배경", "--file", "bg.png"))
        self.assertEqual((code, out["error"], out["detail"]), (4, "IMAGE_WEB_STATE_WRITE_FAILED", lock.name + ": OSError"))
        self.assertFalse(lock.exists())

    def test_wrong_route_is_a_plan_error(self):
        self.assertEqual(call(*self.args("status"))[1]["error"], "IMAGE_WEB_NOT_STARTED")
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        plan["steps"][0]["handoff"]["kind"] = "codex-image"
        self.plan.write_text(json.dumps(redigest(plan)), encoding="utf-8")
        for command in ("check", "status"):
            with self.subTest(command=command):
                code, out = call(*self.args(command))
                self.assertEqual((code, out["error"]), (2, "IMAGE_WEB_ROUTE_REQUIRED"))


PICKER = '<button data-testid="model-switcher-dropdown-button">6 Pro</button>'
# Sending empties the composer, as ChatGPT does when it takes a message.
FORM = PICKER + """<textarea id="prompt-textarea"></textarea>
<button data-testid="send-button" onclick="const t = document.querySelector('textarea'); window.sent.push(t.value);
t.value = ''">Send</button>
<script>window.sent = [];</script>"""
PNG = "iVBORw0KGgo="  # The 8-byte PNG signature.


@unittest.skipUnless(async_playwright, "Playwright is not installed")
class BrowserTests(unittest.IsolatedAsyncioTestCase):
    """Six areas through the pinned launcher: five tabs, the sixth after one closes, and a real download
    from that later tab through the launcher's handler. Pages are routed in memory; nothing reaches
    chatgpt.com."""

    async def test_six_areas_five_tabs_then_user_confirmation(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        skill = copy_skill(root)
        now = datetime.now(timezone.utc).isoformat()
        plan_file = root / "plan.json"
        plan = make_plan([image_step()], catalog_for(skill), now=now)
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        brief = root / "work" / "assets.json"
        brief.parent.mkdir()
        names = ["하늘 배경", "숲 배경", "주인공", "동료", "적", "아이콘"]
        brief.write_text(json.dumps({"style": "평면 일러스트", "areas": [
            {"name": n, "sample": n + " 대표 시안.", "finals": ["밤 버전"]} for n in names]}, ensure_ascii=False),
            encoding="utf-8")
        plan_args = ("--plan", str(plan_file), "--node", "art", "--brief", str(brief))
        code, out = call("check", *plan_args)
        self.assertEqual((code, out["pending"], out["tabs_to_open"]), (0, 6, 5))
        with patch.object(ex, "launch", return_value=FakeProcess(0)):
            self.assertEqual(call("run", "--submit", *plan_args)[0], 0)
        launcher = load_launcher(skill)
        prompts = launcher.read_brief(brief)
        journal_path = brief.with_name(brief.name + ".chats.json")
        images = brief.parent / "assets-images"

        pw = await async_playwright().start()
        self.addAsyncCleanup(pw.stop)
        browser = await pw.chromium.launch()
        self.addAsyncCleanup(browser.close)
        ctx = await browser.new_context()
        await ctx.route("**/*", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=FORM))
        downloads = await launcher.set_manual_download_folder(ctx, images)  # As open_chats() does.
        closed = asyncio.Event()

        async def sent(n):
            async with asyncio.timeout(15):
                while sum(e["status"] == "submit-clicked" for e in launcher.Journal(journal_path).entries.values()) < n:
                    await asyncio.sleep(.02)

        task = asyncio.create_task(launcher.dispatch(ctx, prompts, launcher.Journal(journal_path), 5, True, closed))
        await sent(5)
        self.assertEqual(len(ctx.pages), 5)
        self.assertFalse(task.done())
        out = call("status", *plan_args)[1]
        self.assertEqual((out["state"], out["counts"]), ("waiting_user", {"waiting_review": 5, "not_opened": 1}))
        (images / "a.png").write_bytes(b"png")
        code, out = call("confirm", *plan_args, "--area", "아이콘", "--file", "a.png")
        self.assertEqual((code, out["error"]), (3, "IMAGE_WEB_AREA_NOT_SENT"))
        await ctx.pages[0].close()
        await asyncio.wait_for(task, 15)
        self.assertEqual(len(ctx.pages), 5)
        later = ctx.pages[-1]  # Opened after the first tab closed.
        self.assertEqual(await later.evaluate("window.sent"), [prompts["아이콘"]])
        out = call("status", *plan_args)[1]
        self.assertEqual((out["state"], out["counts"]), ("waiting_user", {"waiting_review": 6}))
        # Simon downloads the approved icon from that later tab with the page's own link.
        await later.evaluate("""data => { const a = document.createElement('a'); a.id = 'dl';
            a.download = 'icon.png'; a.href = 'data:image/png;base64,' + data; a.textContent = 'Download';
            document.body.append(a); }""", PNG)
        await later.click("#dl")
        icon = images / "icon.png"
        async with asyncio.timeout(10):
            while not icon.is_file():
                await asyncio.sleep(.02)
        await downloads.finish()  # Every copy finished; none was lost.
        self.assertEqual(icon.read_bytes(), b"\x89PNG\r\n\x1a\n")
        for index, name in enumerate(names):
            if name == "아이콘":
                file = "icon.png"
            else:
                file = f"{index}.png"
                (images / file).write_bytes(b"png" + bytes([index]))
            code, out = call("confirm", *plan_args, "--area", name, "--file", file)
            self.assertEqual(code, 0, out)
            expected = "complete" if index == len(names) - 1 else "waiting_user"
            self.assertEqual(call("status", *plan_args)[1]["state"], expected)


if __name__ == "__main__":
    unittest.main()
