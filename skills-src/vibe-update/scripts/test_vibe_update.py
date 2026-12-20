"""Offline tests for vibe_update.py. Every child process is faked."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
from unittest import mock  # noqa: E402
from datetime import datetime, timedelta  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vibe_update as vu  # noqa: E402

MAIN = "a" * 40
INSTALLED = "b" * 40
NOW = datetime(2026, 12, 13, 15, 0, tzinfo=vu.KST)
TOOLS = {"git", "gh", "pwsh", "orca", "claude", "codex", "agy", "grok"}
DEFAULTS_PS1 = "[string[]] $PhysicalSkills = @('ai-debate', 'careful', 'freeze', 'guard', 'unfreeze'),\n"


def ok(payload="", rc=0):
    if not isinstance(payload, (bytes, str)):
        payload = json.dumps(payload)
    return vu.Result(rc, payload.encode("utf-8") if isinstance(payload, str) else payload, b"")


class FakeRunner:
    """Routes each argv to the first handler whose predicate matches; records every call."""

    def __init__(self, handlers=(), tools=TOOLS):
        self.handlers = list(handlers)
        self.tools = set(tools)
        self.calls = []

    def which(self, name):
        return "/fake/bin/" + name if name in self.tools else None

    def run(self, argv, cwd=None, timeout=120):
        argv = [str(a) for a in argv]
        self.calls.append(argv)
        for predicate, result in self.handlers:
            if predicate(argv):
                return result(argv) if callable(result) else result
        return vu.Result(1, b"", b"unhandled")


def has(*parts):
    return lambda argv: all(any(p == a or p in a for a in argv) for p in parts)


def git_handlers(update_local_report=None, rev_count="3", ancestor=0, tree=b"", blobs=None):
    blobs = dict(blobs or {})
    blobs.setdefault("scripts/windows/update-local.ps1", DEFAULTS_PS1.encode())
    blobs.setdefault("scripts/windows/SimonKLocalInstall.psm1", b"# module\n")

    def cat(argv):
        spec = argv[-1]
        path = spec.split(":", 1)[1]
        return ok(blobs[path]) if path in blobs else vu.Result(128, b"", b"missing")

    return [
        (has("fetch"), ok()),
        (has("rev-parse"), ok(MAIN + "\n")),
        (has("remote", "get-url"), ok("https://github.com/owner/repo.git\n")),
        (has("cat-file"), cat),
        (has("rev-list", "--count"), ok(rev_count + "\n")),
        (has("merge-base"), vu.Result(ancestor, b"", b"")),
        (has("ls-tree"), ok(tree)),
        (has("check-runs"), ok({"check_runs": [{"name": "ci", "status": "completed", "conclusion": "success"}]})),
        (has("-File", "update-local.ps1"), ok(update_local_report or {})),
    ]


def context(runner, tmp, **kw):
    kw.setdefault("repo", tmp)
    kw.setdefault("home", tmp)
    kw.setdefault("vibe_dir", Path(tmp) / "vibe")
    kw.setdefault("now", NOW)
    return vu.Context(runner, **kw)


def preview_report(status="preview", installed=INSTALLED, would=None, problems=()):
    return {"status": status, "installed": {"state": "junction", "tag": "old-tag", "main": installed},
            "would": would if would is not None else ["build candidate new from aaaaaaa",
                                                      "verify: vibe + vibe-bot selftests"],
            "verify": {"ok": not problems, "problems": list(problems)}, "agy": {"absent": [], "other": []}}


class HelperTests(unittest.TestCase):
    def test_child_env_forces_agy_no_update(self):
        runner = vu.Runner(env={"AGY_CLI_DISABLE_AUTO_UPDATE": "false", "PATH": "x"})
        self.assertEqual(runner.env["AGY_CLI_DISABLE_AUTO_UPDATE"], "true")
        self.assertEqual(runner.env["PYTHONDONTWRITEBYTECODE"], "1")

    def test_vtuple_orders_numerically(self):
        self.assertGreater(vu.vtuple("v1.111.0.0"), vu.vtuple("1.91.9.0"))
        self.assertEqual(vu.vtuple("no version"), ())

    def test_git_blob_id_matches_git(self):
        # `printf 'hello\n' | git hash-object --stdin`
        self.assertEqual(vu.git_blob_id(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_default_physical_skills_from_script(self):
        self.assertEqual(vu.default_physical_skills(DEFAULTS_PS1),
                         ["ai-debate", "careful", "freeze", "guard", "unfreeze"])
        self.assertIsNone(vu.default_physical_skills("param()"))

    def test_github_slug_accepts_https_and_ssh(self):
        self.assertEqual(vu.github_slug("https://github.com/a/b.git"), ("a", "b"))
        self.assertEqual(vu.github_slug("git@github.com:a/b.git"), ("a", "b"))
        self.assertIsNone(vu.github_slug("https://example.com/a/b"))


class PinTests(unittest.TestCase):
    def test_vendor_pin_json(self):
        doc = {"schema": "simonk-vendor-pin/v1", "upstream": {
            "repo": "https://github.com/epoko77-ai/im-not-ai", "tag": "v2.5.4", "commit": "0" * 40}}
        pin = vu.parse_pin(json.dumps(doc).encode())
        self.assertEqual(pin, {"repo": "https://github.com/epoko77-ai/im-not-ai", "tag": "v2.5.4",
                               "commit": "0" * 40})

    def test_key_value_text(self):
        pin = vu.parse_pin(b"repository: https://github.com/a/b\nversion: 1.2.3  # pinned\n")
        self.assertEqual((pin["repo"], pin["tag"], pin["commit"]), ("https://github.com/a/b", "1.2.3", None))

    def test_without_repo_or_ref_is_none(self):
        self.assertIsNone(vu.parse_pin(b'{"tag": "v1.0.0"}'))
        self.assertIsNone(vu.parse_pin(b'{"repo": "https://github.com/a/b"}'))


class UpstreamTests(unittest.TestCase):
    TAGS = ("1" * 40 + "\trefs/tags/v1.2.0\n" + "2" * 40 + "\trefs/tags/v1.10.0\n"
            + "3" * 40 + "\trefs/tags/v1.10.0^{}\n" + "4" * 40 + "\trefs/tags/v2.0.0-rc1\n")

    def test_tag_fallback_without_gh_picks_highest_stable_and_peels(self):
        runner = FakeRunner([(has("ls-remote"), ok(self.TAGS))], tools={"git"})
        ctx = context(runner, ".")
        latest = vu.latest_release(ctx, "https://github.com/o/r")
        self.assertEqual((latest["tag"], latest["source"], latest["commit"]), ("v1.10.0", "tags", "3" * 40))

    def test_github_release_preferred_unless_prerelease(self):
        runner = FakeRunner([(has("ls-remote"), ok(self.TAGS)),
                             (has("releases/latest"), ok({"tag_name": "v2.0.0-rc1", "prerelease": True}))])
        self.assertEqual(vu.latest_release(context(runner, "."), "https://github.com/o/r")["tag"], "v1.10.0")
        runner = FakeRunner([(has("ls-remote"), ok(self.TAGS)), (has("releases/latest"), ok({"tag_name": "v1.2.0"}))])
        self.assertEqual(vu.latest_release(context(runner, "."), "https://github.com/o/r")["source"], "github-release")

    def test_ci_state(self):
        def state(runs):
            runner = FakeRunner([(has("check-runs"), ok({"check_runs": runs}))])
            return vu.ci_state(context(runner, "."), ("o", "r"), MAIN)["state"]
        good = {"name": "a", "status": "completed", "conclusion": "success"}
        self.assertEqual(state([good, dict(good, conclusion="skipped")]), "green")
        self.assertEqual(state([good, dict(good, conclusion="failure")]), "failed")
        self.assertEqual(state([good, {"name": "b", "status": "in_progress"}]), "pending")
        self.assertEqual(state([]), "unknown")


class StackTests(unittest.TestCase):
    def run_stack(self, report, rev_count="3"):
        with tempfile.TemporaryDirectory() as tmp:
            runner = FakeRunner(git_handlers(report, rev_count))
            ctx = context(runner, tmp)
            try:
                return vu.check_simonk_stack(ctx), runner
            finally:
                ctx.close()

    def test_main_ahead_is_changed(self):
        area, runner = self.run_stack(preview_report())
        self.assertEqual(area["status"], "changed")
        self.assertIn("3커밋 앞섬", area["changes"][0])
        self.assertFalse(any("verify:" in c for c in area["changes"]))
        preview = [c for c in runner.calls if "-File" in c][0]
        self.assertIn("-NoFetch", preview)
        self.assertNotIn("-Apply", preview)
        self.assertEqual(preview[preview.index("-Ref") + 1], MAIN)

    def test_current_is_same(self):
        area, _ = self.run_stack(preview_report(status="current", installed=MAIN, would=[]))
        self.assertEqual(area["status"], "same")

    def test_verify_problem_is_changed(self):
        area, _ = self.run_stack(preview_report(status="current", installed=MAIN, would=[],
                                                problems=["physical careful is differs"]))
        self.assertEqual(area["status"], "changed")

    def test_agy_setup_pending_is_changed(self):
        report = preview_report(status="current", installed=MAIN, would=[])
        report["agy"] = {"present": True, "absent": [], "other": [], "pending": True,
                         "actions": ["agy: create skills.json with ~/.claude/skills (excluding vibe)"]}
        area, _ = self.run_stack(report)
        self.assertEqual(area["status"], "changed")
        self.assertTrue(any(c.startswith("agy 스킬 설정: ") for c in area["changes"]), area["changes"])
        report["agy"] = {"present": True, "absent": [], "other": [], "outside": ["vibe-bot"], "pending": False}
        area, _ = self.run_stack(report)
        self.assertTrue(any("include_only 밖" in c for c in area["changes"]), area["changes"])

    def test_blocked_and_garbage_are_unknown(self):
        blocked, _ = self.run_stack({"status": "blocked", "error": "LOCKED"})
        self.assertEqual(blocked["status"], "unknown")
        with tempfile.TemporaryDirectory() as tmp:
            handlers = git_handlers()
            handlers[-1] = (has("-File"), ok("not json"))
            ctx = context(FakeRunner(handlers), tmp)
            self.assertEqual(vu.check_simonk_stack(ctx)["status"], "unknown")
            ctx.close()

    def test_no_pwsh_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = context(FakeRunner(git_handlers(preview_report()), tools=TOOLS - {"pwsh"}), tmp)
            self.assertEqual(vu.check_simonk_stack(ctx)["status"], "unknown")


class GstackTests(unittest.TestCase):
    PIN = {"upstream": "https://github.com/garrytan/gstack", "upstream_commit": "c" * 40,
           "upstream_version": "1.91.9.0"}

    def run_gstack(self, installed_version, release="v1.111.0.0"):
        with tempfile.TemporaryDirectory() as tmp:
            if installed_version:
                marker = Path(tmp) / ".simonk" / "runtime"
                marker.mkdir(parents=True)
                (marker / "VERSION").write_text(installed_version + "\n", encoding="utf-8")
            tags = "".join("%s\trefs/tags/%s\n" % (str(i) * 40, t)
                           for i, t in enumerate(["v1.91.9.0", "v1.100.0.0", release]))
            handlers = git_handlers(blobs={"runtime/RUNTIME.json": json.dumps(self.PIN).encode()})
            handlers.insert(0, (has("ls-remote"), ok(tags)))
            handlers.insert(0, (has("releases/latest"), ok({"tag_name": release})))
            handlers.insert(0, (has("compare"), ok("1445\n")))
            return vu.check_gstack(context(FakeRunner(handlers), tmp))

    def test_newer_release_is_changed_with_counts(self):
        area = self.run_gstack("1.91.9.0")
        self.assertEqual(area["status"], "changed")
        self.assertIn("v1.111.0.0", area["changes"][0])
        self.assertIn("1445", area["changes"][0])
        self.assertEqual(area["details"]["newer_tags"], 2)

    def test_same_release_is_same(self):
        self.assertEqual(self.run_gstack("1.91.9.0", release="v1.91.9.0")["status"], "same")

    def test_missing_runtime_is_unknown(self):
        area = self.run_gstack(None, release="v1.91.9.0")
        self.assertEqual(area["status"], "unknown")


def write_vibe(tmp, valid_until="2026-12-20T11:14:40+09:00", checked="2026-12-13T10:00:00+09:00"):
    vibe = Path(tmp) / "vibe"
    (vibe / "references").mkdir(parents=True)
    (vibe / "scripts").mkdir(parents=True)
    registry = {"version": "r1", "checked_at": checked, "models": [
        {"id": "gpt-6.3-astra", "surface": "codex", "routing_checked_at": checked},
        {"id": "gpt-6.2-sol", "surface": "codex", "routing_checked_at": checked},
        {"id": "gemini-4-neon", "surface": "antigravity", "routing_checked_at": checked},
        {"id": "grok-4.7", "surface": "grok", "routing_checked_at": checked}]}
    policy = {"version": "p1", "valid_until": valid_until, "profiles": {
        "CODING": [{"model": "gpt-6.3-astra", "rank": 0, "efforts": ["xhigh"]},
                   {"model": "gpt-6.2-sol", "rank": 1}],
        "KOREAN_PROSE": [{"model": "gemini-4-neon", "rank": 0, "efforts": ["xhigh"]}],
        "GUI": [{"tool": "playwright", "rank": 0}]}}
    (vibe / "references" / "model-registry.json").write_text(json.dumps(registry), encoding="utf-8")
    (vibe / "references" / "task-fit-policy.json").write_text(json.dumps(policy), encoding="utf-8")
    (vibe / "scripts" / "claude_host.py").write_text(
        "FACT_TTL_DAYS = 7\nINCLUDED_MODELS = {'opus': {'checked_at': %r}}\n" % checked, encoding="utf-8")
    (vibe / "scripts" / "runtime_collect.py").write_text("# fixture: the collector runs as a faked child\n",
                                                          encoding="utf-8")
    return vibe


def model_handlers(codex=("gpt-6.3-astra", "gpt-6.2-sol"), agy=("gemini-4-neon-xhigh",), ranking_rc=0,
                   watch=None):
    observations = [
        {"surface": "codex", "state": "ok", "models": [{"model": m} for m in codex]},
        {"surface": "grok", "state": "ok", "models": [{"model": "grok-4.7"}]}]
    agy_text = "Fetching available models...\n" + "".join("%s\tDisplay\n" % m for m in agy)
    return [
        (has("model_registry.py"), ok({"valid": True, "version": "r1"})),
        (has("sync_task_ranking.py"), vu.Result(ranking_rc, b"", b"")),
        (has("model_watch.py"), ok({"candidates": watch or {}})),
        (has("runtime_collect.py"), ok({"observations": observations})),
        (lambda a: a[0].endswith("agy") and a[1:] == ["models"], ok(agy_text)),
    ]


class ModelTests(unittest.TestCase):
    def run_models(self, handlers=None, now=NOW, previous=None, **vibe_kw):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp, **vibe_kw)
            runner = FakeRunner(handlers or model_handlers())
            ctx = context(runner, tmp, vibe_dir=vibe, now=now, previous=previous)
            return vu.check_models(ctx), runner

    def test_clean_catalogs_are_same(self):
        area, runner = self.run_models()
        self.assertEqual(area["status"], "same", area)
        self.assertTrue(all("/usage" not in " ".join(c) for c in runner.calls))
        collect = [c for c in runner.calls if any("runtime_collect" in a for a in c)][0]
        self.assertNotIn("antigravity", collect)

    def test_unknown_model_and_missing_routed_model(self):
        area, _ = self.run_models(model_handlers(codex=("gpt-6.3-astra", "gpt-7-nova")))
        text = " ".join(area["changes"])
        self.assertIn("codex:gpt-7-nova", text)
        self.assertIn("codex:gpt-6.2-sol", text)

    def test_agy_orchestrator_modes_are_listed_apart_and_new_slugs_still_flagged(self):
        modes = ("gemini-pro-orchestrator", "gemini-pro-orchestrator-neon", "gemini-pro-orchestrator-argon")
        area, _ = self.run_models(model_handlers(agy=("gemini-4-neon-xhigh",) + modes))
        self.assertEqual(area["status"], "same", area)
        self.assertEqual(area["details"]["agy_modes"]["slugs"], sorted(modes))
        self.assertIn(vu.AGY_MODE_HEADING, " ".join(area["notes"]))
        self.assertNotIn("orchestrator", " ".join(area["changes"]))
        # Modes are neither new models nor vanished ones; a new model slug still is.
        previous = {"snapshot": {"catalogs": {"antigravity": ["gemini-4-neon-xhigh", "gemini-pro-orchestrator-old"]}}}
        area, _ = self.run_models(model_handlers(agy=("gemini-4-neon-xhigh", "gemini-5-foo-high") + modes),
                                  previous=previous)
        self.assertEqual(area["status"], "changed", area)
        text = " ".join(area["changes"])
        self.assertIn("antigravity:gemini-5-foo(새)", text)
        self.assertNotIn("orchestrator", text)
        self.assertIn("참고(" + vu.AGY_MODE_HEADING, vu.area_line("models", area))

    def test_agy_effort_variant_missing(self):
        area, _ = self.run_models(model_handlers(agy=("gemini-4-neon-high",)))
        self.assertIn("antigravity:gemini-4-neon-xhigh", " ".join(area["changes"]))

    def test_expired_ranking_window(self):
        area, _ = self.run_models(valid_until="2026-12-12T00:00:00+09:00")
        self.assertIn("만료", " ".join(area["changes"]))

    def test_registry_fact_expiring_soon(self):
        area, _ = self.run_models(now=NOW, checked="2026-12-07T00:00:00+09:00")
        self.assertIn("곧 만료", " ".join(area["changes"]))

    def test_stale_registry_fact(self):
        area, _ = self.run_models(now=NOW + timedelta(days=8))
        self.assertIn("REGISTRY_STALE", " ".join(area["changes"]))

    def test_catalog_error_is_unknown_not_same(self):
        handlers = model_handlers()
        handlers[3] = (has("runtime_collect.py"), ok({"observations": [
            {"surface": "codex", "state": "error", "error_code": "auth-missing"}]}))
        area, _ = self.run_models(handlers)
        self.assertEqual(area["status"], "unknown")
        self.assertIn("auth-missing", " ".join(area["unknown"]))

    def test_ranking_mismatch_and_review_ready(self):
        area, _ = self.run_models(model_handlers(ranking_rc=1, watch={"x": "review_ready"}))
        text = " ".join(area["changes"])
        self.assertIn("순위표", text)
        self.assertIn("검토 준비 1건", text)

    def test_vanished_model_against_previous_run(self):
        previous = {"snapshot": {"catalogs": {"grok": ["grok-4.7", "grok-4.6"]}}}
        area, _ = self.run_models(previous=previous)
        self.assertIn("grok:grok-4.6", " ".join(area["changes"]))


AGY_HELP = vu.Result(0, b"", b"Usage: agy usage [flags]\n\nShow account quota usage\n")  # agy prints help on stderr


class VendorTests(unittest.TestCase):
    def run_vendor(self, versions, previous=None, agy_help=AGY_HELP):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp)
            handlers = [(lambda a, n=n: a[0].endswith("/" + n) and a[-1] == "--version", ok("%s %s\n" % (n, v)))
                        for n, v in versions.items()]
            handlers.append((has("usage", "--help"), agy_help))
            handlers.append((has("check_tooling.py"), ok({"clis": [{"tool": "codex", "state": "최신"}]})))
            runner = FakeRunner(handlers)
            (vibe / "scripts" / "check_tooling.py").write_text("", encoding="utf-8")
            return vu.check_vendor_cli(context(runner, tmp, vibe_dir=vibe, previous=previous)), runner

    VERSIONS = {"claude": "2.1.346", "codex": "0.177.4", "agy": "1.5.30", "grok": "1.0.112"}

    def test_known_versions_are_same_and_grok_never_updates(self):
        area, runner = self.run_vendor(self.VERSIONS)
        self.assertEqual(area["status"], "same", area)
        grok = [c for c in runner.calls if c[0].endswith("/grok")][0]
        self.assertIn("--no-auto-update", grok)

    def test_any_agy_version_with_the_usage_command_is_same(self):
        # D-152: no version list; a new agy is fine while `agy usage` exists.
        area, runner = self.run_vendor(dict(self.VERSIONS, agy="9.9.9"))
        self.assertEqual(area["status"], "same", area)
        self.assertIn(["/fake/bin/agy", "usage", "--help"], runner.calls)

    def test_agy_without_the_usage_command_is_changed(self):
        general = vu.Result(0, b"", b"Usage of agy:\n  --add-dir  Add a directory\n")
        area, _ = self.run_vendor(self.VERSIONS, agy_help=general)
        self.assertIn("agy 1.5.30 에 `agy usage` 명령 없음", " ".join(area["changes"]))
        area, _ = self.run_vendor(self.VERSIONS, agy_help=vu.Result(None, b"", b"timeout"))
        self.assertIn("agy usage 명령 확인 불가", area["unknown"])

    def test_agy_help_with_the_pathext_case_is_the_usage_command(self):
        # shutil.which returns "agy.EXE"; the scheduled run read that as "no usage command" (12-20).
        for name in (b"agy.EXE", b"AGY.exe", b"C:\\Users\\x\\AppData\\Local\\agy\\bin\\agy.EXE"):
            with self.subTest(name=name):
                area, _ = self.run_vendor(self.VERSIONS, agy_help=vu.Result(0, b"", b"Usage: " + name + b" usage [flags]\n"))
                self.assertFalse([c for c in area["changes"] if "agy usage" in c], area)
                self.assertNotIn("agy usage 명령 확인 불가", area["unknown"])

    def test_version_moved_since_last_run(self):
        area, _ = self.run_vendor(self.VERSIONS, previous={"snapshot": {"vendor_versions": {"claude": "2.1.300"}}})
        self.assertIn("claude 2.1.300 → 2.1.346", area["changes"])


NO_AGY = TOOLS - {"agy", "claude"}


class UpdateClisTests(unittest.TestCase):
    """D-152: update-clis runs only the vendors' own updaters (Grok is out, D-151)."""

    def fake(self, before, after, fail=(), tools=TOOLS, probe_rc=0, agy_help=AGY_HELP):
        state = {name: before.get(name) for name in ("claude", "codex", "agy")}
        self.state = state

        def version(argv):
            name = argv[0].rsplit("/", 1)[-1]
            return ok("%s %s\n" % (name, state[name])) if state.get(name) else vu.Result(1, b"", b"x")

        def update(argv):
            name = argv[0].rsplit("/", 1)[-1]
            if name in fail:
                state[name] = after.get(name, state[name])  # a cleanup failure after the new version landed
                return vu.Result(1, b"", b"\x1b[31mnpm ERR! EBUSY: resource busy\x1b[0m\n")
            state[name] = after.get(name, state[name])
            return ok("Checking for updates...\nUpdated.\n")

        handlers = [(lambda a: a[-1] == "--version", version),
                    (lambda a: a[1:] == ["update"], update),
                    (has("usage", "--help"), agy_help),
                    (has("codex_probe.py"), vu.Result(probe_rc, b"probe done\n", b""))]
        return FakeRunner(handlers, tools=tools)

    def run_update(self, runner, previous=None):
        with tempfile.TemporaryDirectory() as tmp:
            return vu.update_clis(context(runner, tmp), previous)

    def test_updates_each_vendor_once_and_renews_codex_receipts_after_a_codex_change(self):
        runner = self.fake({"claude": "2.1.346", "codex": "0.177.4", "agy": "1.6.1"},
                           {"claude": "2.1.350", "codex": "0.178.0"})
        doc = self.run_update(runner)
        updates = [c for c in runner.calls if c[1:] == ["update"]]
        self.assertEqual([c[0] for c in updates], ["/fake/bin/claude", "/fake/bin/codex", "/fake/bin/agy"])
        self.assertFalse(any(c[0].endswith("/grok") for c in runner.calls))
        self.assertEqual(vu.cli_changes(doc), ["claude 2.1.346 → 2.1.350", "codex 0.177.4 → 0.178.0"])
        self.assertEqual([f["id"] for f in doc["followups"]], ["codex-probe", "agy-usage-command"])
        probe = [c for c in runner.calls if any("codex_probe.py" in a for a in c)][0]
        self.assertEqual(probe[1], "-B")
        self.assertEqual(vu.cli_exit_code(doc), 1)
        self.assertIn("codex: 0.177.4 → 0.178.0", vu.cli_summary(doc, "s.json"))

    def test_nothing_new_runs_no_probe_and_exits_zero(self):
        versions = {"claude": "2.1.346", "codex": "0.177.4", "agy": "1.6.1"}
        runner = self.fake(versions, {})
        doc = self.run_update(runner)
        self.assertFalse(any("codex_probe.py" in a for c in runner.calls for a in c))
        self.assertEqual(vu.cli_exit_code(doc), 0)
        self.assertIn("agy: 1.6.1 그대로", vu.cli_summary(doc, "s.json"))

    def test_a_failed_updater_is_reported_and_the_rest_still_run(self):
        runner = self.fake({"claude": "2.1.346", "codex": "0.177.4", "agy": "1.6.1"}, {"agy": "1.6.2"},
                           fail=("codex",))
        doc = self.run_update(runner)
        codex = doc["clis"][1]
        self.assertEqual((codex["ok"], codex["rc"], codex["after"]), (False, 1, "0.177.4"))
        self.assertEqual(codex["detail"], "npm ERR! EBUSY: resource busy")  # control codes removed
        self.assertEqual(doc["clis"][2]["after"], "1.6.2")
        self.assertEqual(vu.cli_exit_code(doc), 3)
        self.assertIn("codex: 업데이트 실패(rc 1)", vu.cli_summary(doc, "s.json"))

    def test_missing_vendor_is_skipped_and_a_probe_refusal_needs_a_look(self):
        runner = self.fake({"claude": "2.1.346", "codex": "0.177.4"}, {"codex": "0.178.0"},
                           tools=TOOLS - {"agy"}, probe_rc=3)
        doc = self.run_update(runner)
        self.assertEqual((doc["clis"][2]["ok"], doc["clis"][2]["detail"]), (None, "설치 안 됨"))
        self.assertEqual([f["id"] for f in doc["followups"]], ["codex-probe"])
        self.assertEqual(vu.cli_exit_code(doc), 2)

    def test_agy_without_usage_command_after_update_needs_a_look(self):
        general = vu.Result(0, b"", b"Usage of agy:\n")
        doc = self.run_update(self.fake({"agy": "1.6.1"}, {"agy": "1.7.0"}, agy_help=general))
        self.assertEqual(doc["followups"][-1]["ok"], False)
        self.assertEqual(vu.cli_exit_code(doc), 2)

    def test_a_codex_version_change_renews_receipts_even_when_its_updater_failed(self):
        runner = self.fake({"codex": "0.177.4"}, {"codex": "0.178.0"}, fail=("codex",), tools=NO_AGY)
        doc = self.run_update(runner)
        self.assertEqual([f["id"] for f in doc["followups"]], ["codex-probe"])
        self.assertIsNone(doc["codex_probe_pending"])
        self.assertEqual(vu.cli_exit_code(doc), 3)

    def test_a_refused_probe_is_retried_on_later_runs_until_it_passes(self):
        doc = self.run_update(self.fake({"codex": "0.177.4"}, {"codex": "0.178.0"}, probe_rc=3, tools=NO_AGY))
        self.assertEqual((doc["codex_probe_pending"], vu.cli_exit_code(doc)), ("0.178.0", 2))
        again = self.run_update(self.fake({"codex": "0.178.0"}, {}, probe_rc=3, tools=NO_AGY), previous=doc)
        self.assertEqual([f["id"] for f in again["followups"]], ["codex-probe"])
        self.assertEqual(again["codex_probe_pending"], "0.178.0")
        done = self.run_update(self.fake({"codex": "0.178.0"}, {}, tools=NO_AGY), previous=again)
        self.assertEqual((done["codex_probe_pending"], vu.cli_exit_code(done)), (None, 0))
        quiet = self.run_update(self.fake({"codex": "0.178.0"}, {}, tools=NO_AGY), previous=done)
        self.assertEqual(quiet["followups"], [])

    def test_an_unreadable_version_after_an_update_still_checks_agy_and_needs_a_look(self):
        runner = self.fake({"agy": "1.6.1"}, {"agy": None})
        doc = self.run_update(runner)
        self.assertEqual((doc["clis"][2]["ok"], doc["clis"][2]["after"]), (True, None))
        self.assertEqual([f["id"] for f in doc["followups"]], ["agy-usage-command"])
        self.assertEqual(vu.cli_exit_code(doc), 2)

    def npm_codex(self, tmp, latest="0.179.0", installed="0.179.0", npm_rc=0):
        """A Codex npm shim with its package folder, and npm/codex handlers (D-152, 2026-12-20)."""
        shim = Path(tmp) / "npm" / "codex.cmd"
        exe = shim.parent / "node_modules" / "@openai" / "codex" / "vendor" / "bin" / "codex.exe"
        exe.parent.mkdir(parents=True)
        shim.write_text("@echo off\n", encoding="utf-8")
        exe.write_bytes(b"")
        state = {"codex": installed}

        def update(argv):
            state["codex"] = latest
            return ok("Updated.\n")

        handlers = [(lambda a: a[0] == str(shim) and a[-1] == "--version", lambda a: ok("codex-cli %s\n" % state["codex"])),
                    (lambda a: a[0] == str(shim) and a[1:] == ["update"], update),
                    (has("view", "@openai/codex", "version"), vu.Result(npm_rc, (latest + "\n").encode(), b"")),
                    (has("codex_probe.py"), vu.Result(0, b"probe done\n", b""))]
        runner = FakeRunner(handlers, tools={"codex", "npm"})
        runner.which = lambda name: str(shim) if name == "codex" else ("/fake/bin/npm" if name == "npm" else None)
        return runner, shim, exe

    def codex_row(self, doc):
        return next(r for r in doc["clis"] if r["cli"] == "codex")

    def test_npm_codex_already_latest_is_not_reinstalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner, shim, _ = self.npm_codex(tmp)
            doc = vu.update_clis(context(runner, tmp))
        self.assertNotIn([str(shim), "update"], runner.calls)
        row = self.codex_row(doc)
        self.assertEqual((row["ok"], row["after"], row.get("deferred")), (True, "0.179.0", False))
        self.assertIn("이미 최신(npm 0.179.0)", row["detail"])
        self.assertEqual(vu.cli_exit_code(doc), 0)

    def test_npm_codex_update_waits_while_its_program_is_running(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner, shim, exe = self.npm_codex(tmp, latest="0.180.0")
            with mock.patch.object(vu, "file_in_use", side_effect=lambda f: Path(f) == exe):
                doc = vu.update_clis(context(runner, tmp))
        self.assertNotIn([str(shim), "update"], runner.calls)
        row = self.codex_row(doc)
        self.assertEqual((row["ok"], row["after"], row["deferred"]), (None, "0.179.0", True))
        self.assertIn("codex.exe 사용 중", row["detail"])
        self.assertIn("0.180.0", row["detail"])
        self.assertEqual(vu.cli_exit_code(doc), 2)

    def test_npm_codex_with_a_newer_release_and_nothing_running_is_updated(self):
        for latest, npm_rc in (("0.180.0", 0), ("0.180.0", 1)):  # npm view failing still updates
            with self.subTest(npm_rc=npm_rc), tempfile.TemporaryDirectory() as tmp:
                runner, shim, _ = self.npm_codex(tmp, latest=latest, npm_rc=npm_rc)
                with mock.patch.object(vu, "file_in_use", return_value=False):
                    doc = vu.update_clis(context(runner, tmp))
                self.assertIn([str(shim), "update"], runner.calls)
                self.assertEqual(self.codex_row(doc)["after"], "0.180.0")
                self.assertEqual([f["id"] for f in doc["followups"]], ["codex-probe"])

    @unittest.skipUnless(os.name == "nt", "Windows locks running program files")
    def test_file_in_use_sees_a_running_program_and_writes_nothing(self):
        self.assertTrue(vu.file_in_use(sys.executable))  # this interpreter is running
        with tempfile.TemporaryDirectory() as tmp:
            idle = Path(tmp) / "idle.exe"
            idle.write_bytes(b"MZ")
            self.assertFalse(vu.file_in_use(idle))
            self.assertEqual(idle.read_bytes(), b"MZ")

    def test_history_keeps_the_last_runs_only(self):
        doc = self.run_update(self.fake({"claude": "1.0.0"}, {"claude": "1.0.1"}))
        old = {"history": [{"at": str(i), "changes": [], "failed": []} for i in range(60)] + ["junk"]}
        merged = vu.with_history(doc, old)
        self.assertEqual(len(merged["history"]), vu.CLI_HISTORY)
        self.assertEqual(merged["history"][-1]["changes"], ["claude 1.0.0 → 1.0.1"])

    def test_main_update_clis_writes_its_own_state_file(self):
        runner = self.fake({"claude": "2.1.346", "codex": "0.177.4", "agy": "1.6.1"}, {"agy": "1.6.2"})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(vu, "Runner", return_value=runner):
            state = Path(tmp) / "cli.json"
            rc = vu.main(["update-clis", "--state", str(state), "--vibe-dir", str(write_vibe(tmp))])
            data = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(rc, 1)
        self.assertEqual((data["mode"], len(data["history"])), ("update-clis", 1))

    @unittest.skipUnless(os.name == "nt", "Windows console flags")
    def test_without_a_console_children_get_a_hidden_one_their_children_inherit(self):
        import ctypes
        for window, hidden in ((0, True), (1234, False)):
            with mock.patch.object(ctypes.windll.kernel32, "GetConsoleWindow", return_value=window), \
                    mock.patch.object(vu.subprocess, "run") as run:
                run.return_value = mock.Mock(returncode=0, stdout=b"", stderr=b"")
                vu.Runner().run(["git", "--version"])
            kwargs = run.call_args.kwargs
            if hidden:  # pythonw (the scheduled task): a hidden console, never CREATE_NO_WINDOW
                self.assertEqual(kwargs["creationflags"], vu.subprocess.CREATE_NEW_CONSOLE)
                self.assertEqual((kwargs["startupinfo"].wShowWindow,
                                  kwargs["startupinfo"].dwFlags & vu.subprocess.STARTF_USESHOWWINDOW),
                                 (0, vu.subprocess.STARTF_USESHOWWINDOW))
            else:  # a terminal: children share it
                self.assertNotIn("creationflags", kwargs)
                self.assertNotIn("startupinfo", kwargs)


class OrcaTests(unittest.TestCase):
    def run_orca(self, kinds, skills):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp)
            (vibe / "scripts" / "check_tooling.py").write_text("", encoding="utf-8")
            plan = {"plan": {"skills": [{"ops": [{"kind": k}]} for k in kinds]}}
            handlers = [(has("--dry-run"), ok(plan)), (has("--version"), ok("1.4.290\n")),
                        (has("check_tooling.py"), ok({"clis": [], "orca_skills": skills}))]
            return vu.check_orca(context(FakeRunner(handlers), tmp, vibe_dir=vibe))

    def test_all_keep_is_same(self):
        area = self.run_orca(["keep", "keep"], {"state": "변경 없음", "pending": False})
        self.assertEqual(area["status"], "same", area)

    def test_planned_update_and_unreviewed_list(self):
        area = self.run_orca(["keep", "update"], {"state": "미확인 변경", "pending": True, "added": ["x"],
                                                  "removed": [], "changed": [], "pending_digest": "d"})
        self.assertEqual(area["status"], "changed")
        self.assertEqual(len(area["changes"]), 2)


class CopyTests(unittest.TestCase):
    def make(self, root, files):
        for rel, data in files.items():
            path = Path(root) / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def test_compare_copy_states(self):
        want = {"SKILL.md": vu.git_blob_id(b"a\n"), "scripts/x.py": vu.git_blob_id(b"b\n")}
        with tempfile.TemporaryDirectory() as tmp:
            self.make(tmp, {"SKILL.md": b"a\n", "scripts/x.py": b"b\n", "scripts/__pycache__/x.cpython-312.pyc": b"\0"})
            self.assertEqual(vu.compare_copy(Path(tmp), want)["state"], "same")
            self.make(tmp, {"SKILL.md": b"a\r\n"})
            result = vu.compare_copy(Path(tmp), want)
            self.assertEqual((result["state"], result["changed"], result["eol"]), ("differs", [], ["SKILL.md"]))
            self.make(tmp, {"SKILL.md": b"z\r\n"})
            result = vu.compare_copy(Path(tmp), want)
            self.assertEqual((result["changed"], result["eol"]), (["SKILL.md"], []))
            self.make(tmp, {"SKILL.md": b"a\n", "extra.txt": b"x"})
            self.assertEqual(vu.compare_copy(Path(tmp), want)["extra"], ["extra.txt"])
        self.assertEqual(vu.compare_copy(Path("."), {".simonk-no-install": "0" * 40})["state"], "no-install")

    def test_scan_skips_unknown_dot_and_link_names(self):
        index = {"alpha": {"SKILL.md": vu.git_blob_id(b"new\n")}}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / ".claude" / "skills"
            self.make(base, {"alpha/SKILL.md": b"old\n", "other/SKILL.md": b"x", ".hidden/SKILL.md": b"x"})
            report = vu.scan_copies(tmp, index)
            self.assertEqual(list(report[".claude/skills"]), ["alpha"])
            self.assertEqual(report[".claude/skills"]["alpha"]["state"], "differs")
            original = vu.is_link_like
            vu.is_link_like = lambda p: Path(p).name == "alpha"
            try:
                self.assertEqual(vu.scan_copies(tmp, index)[".claude/skills"], {})
            finally:
                vu.is_link_like = original

    def test_agents_copy_of_a_codex_edition_skill_is_compared_to_that_edition(self):
        src = {"SKILL.md": b"claude\n", "LICENSE": b"mit\n", "references/r.md": b"r\n",
               "codex/SKILL.codex.md": b"codex\n", "codex/agents/openai.yaml": b"y\n",
               "claude-agents/a.md": b"agent\n", "evals/cases.json": b"{}\n"}
        index = {"hk": {rel: vu.git_blob_id(data) for rel, data in src.items()}}
        codex = {"SKILL.md": b"codex\n", "LICENSE": b"mit\n", "references/r.md": b"r\n", "agents/openai.yaml": b"y\n"}
        with tempfile.TemporaryDirectory() as tmp:
            self.make(Path(tmp) / ".claude" / "skills" / "hk", src)
            self.make(Path(tmp) / ".agents" / "skills" / "hk", codex)
            report = vu.scan_copies(tmp, index)
            self.assertEqual(report[".claude/skills"]["hk"]["state"], "same")
            self.assertEqual(report[".agents/skills"]["hk"]["state"], "same", report[".agents/skills"]["hk"])
            # The Claude SKILL.md in the Codex folder is drift.
            self.make(Path(tmp) / ".agents" / "skills" / "hk", {"SKILL.md": b"claude\n"})
            self.assertEqual(vu.scan_copies(tmp, index)[".agents/skills"]["hk"]["changed"], ["SKILL.md"])
        self.assertEqual(vu.codex_edition({"SKILL.md": "1"}), {"SKILL.md": "1"})
        collide = vu.codex_edition({"codex/SKILL.codex.md": "1", "codex/LICENSE": "2", "LICENSE": "3"})
        self.assertIsNone(collide["LICENSE"])

    def test_area_uses_installed_commit_tree_and_splits_line_endings(self):
        oid = vu.git_blob_id(b"new\n").encode()
        tree = (b"100644 blob " + oid + b"\tskills-src/alpha/SKILL.md\0"
                + b"100644 blob " + oid + b"\tskills-src/beta/SKILL.md\0")
        with tempfile.TemporaryDirectory() as tmp:
            self.make(Path(tmp) / ".claude" / "skills", {"alpha/SKILL.md": b"old\n", "beta/SKILL.md": b"new\r\n"})
            runner = FakeRunner(git_handlers(tree=tree))
            ctx = context(runner, tmp)
            ctx.cache["installed_commit"] = MAIN
            area = vu.check_skill_copies(ctx)
            self.assertEqual(area["status"], "changed")
            self.assertEqual(sorted(area["details"]["drift"][".claude/skills"]), ["alpha", "beta"])
            self.assertIn("내용 1개(alpha) · 줄끝(CRLF)만 1개", area["changes"][0])
            listed = [c for c in runner.calls if "ls-tree" in c][0]
            self.assertIn(MAIN, listed)


KEY = "insane-search@gptaku-plugins"
CODEX_ON = '[mcp_servers.x]\napi_key = "sk-secret-value"\n\n[plugins."%s"]\nenabled = true\n' % KEY


class PluginTests(unittest.TestCase):
    def run_plugins(self, installed="0.19.1", release="v0.19.1", codex=CODEX_ON):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            plugins = home / ".claude" / "plugins"
            skill = home.joinpath(*SPEC["cache"], installed or "0.19.1", "skills", "insane-search")
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("x", encoding="utf-8")
            fixture_link(home / SPEC["stable"], skill)  # The stable junction is already current.
            doc = {"version": 2, "plugins": {KEY: [{"scope": "user", "version": installed}] if installed else []}}
            (plugins / "installed_plugins.json").write_text(json.dumps(doc), encoding="utf-8")
            if codex is not None:
                (home / ".codex").mkdir()
                (home / ".codex" / "config.toml").write_text(codex, encoding="utf-8")
            handlers = [(has("releases/latest"), ok({"tag_name": release})),
                        (has("ls-remote"), ok("1" * 40 + "\trefs/tags/%s\n" % release))]
            return vu.check_plugins(context(FakeRunner(handlers), tmp))

    def test_current_version_is_same(self):
        area = self.run_plugins()
        self.assertEqual(area["status"], "same", area)
        self.assertTrue(area["details"]["insane-search"]["codex_enabled"])
        self.assertNotIn("sk-secret-value", json.dumps(area))

    def test_older_install_reports_documented_update_path(self):
        area = self.run_plugins(installed="0.18.0")
        self.assertEqual(area["status"], "changed")
        self.assertIn("0.18.0 < 최신 v0.19.1", area["changes"][0])
        self.assertIn("claude plugin marketplace update gptaku-plugins", area["changes"][0])
        self.assertIn("claude plugin update insane-search@gptaku-plugins", area["changes"][0])

    def test_version_compare_is_numeric(self):
        self.assertEqual(self.run_plugins(installed="0.19.9", release="v0.19.10")["status"], "changed")
        self.assertEqual(self.run_plugins(installed="0.19.10", release="v0.19.9")["status"], "same")
        self.assertEqual(self.run_plugins(installed="0.20.0", release="v0.19.1")["status"], "same")

    def test_missing_install_record_is_changed(self):
        self.assertIn("설치 기록 없음", " ".join(self.run_plugins(installed=None)["changes"]))

    def test_codex_disabled_missing_and_absent(self):
        off = CODEX_ON.replace("enabled = true", "enabled = false")
        self.assertIn("꺼짐", " ".join(self.run_plugins(codex=off)["changes"]))
        self.assertIn("없음", " ".join(self.run_plugins(codex='[plugins."other@x"]\nenabled = true\n')["changes"]))
        self.assertEqual(self.run_plugins(codex=None)["status"], "unknown")

    def test_codex_fallback_reader_without_valid_toml(self):
        broken = 'not = valid = toml\n[plugins."%s"]\nenabled = true\n[next]\nenabled = false\n' % KEY
        self.assertIs(vu.codex_plugin_enabled(broken, KEY), True)
        self.assertIsNone(vu.codex_plugin_enabled("broken = = x\n", KEY))

    def test_apply_never_plans_a_plugin_update(self):
        area = self.run_plugins(installed="0.18.0")
        ctx = context(FakeRunner(), ".")
        ids = [a["id"] for a in vu.plan_actions(ctx, {"plugins": area})]
        self.assertFalse(any("update" in i for i in ids))


SPEC = vu.WATCHED_PLUGINS[0]


def fixture_link(path, target):
    """Make a directory link without the code under test: a junction on Windows, a symlink elsewhere."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(path))
    else:
        os.symlink(str(target), str(path), target_is_directory=True)


class LinkTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.cache = self.home.joinpath(*SPEC["cache"])
        for version in ("0.9.0", "0.16.0", "0.19.1"):
            self.skill(version)
        (self.cache / "0.20.0").mkdir()  # Newer name, but no SKILL.md: must not win.
        self.skill("latest")  # Not a version folder.
        self.stable = self.home / SPEC["stable"]

    def tearDown(self):
        self._tmp.cleanup()

    def skill(self, version):
        folder = self.cache / version / "skills" / "insane-search"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("v" + version, encoding="utf-8")
        return folder

    def vendor(self, parent):
        return self.home / parent / "insane-search"

    def test_newest_is_highest_version_with_skill_md(self):
        version, folder = vu.newest_cache(self.home, SPEC)
        self.assertEqual(version, "0.19.1")
        self.assertEqual(folder, self.cache / "0.19.1" / "skills" / "insane-search")

    def test_check_plans_but_changes_nothing(self):
        fixture_link(self.stable, self.cache / "0.16.0" / "skills" / "insane-search")
        gone = self.home / "deleted-cache"
        gone.mkdir()
        fixture_link(self.vendor(".agents/skills"), gone)
        gone.rmdir()  # The link now dangles, like the old 0.16.0 cache link.
        (self.home / ".grok" / "skills").mkdir(parents=True)
        plan = vu.inspect_links(self.home, SPEC)
        self.assertEqual([op["label"] for op in plan["ops"]],
                         ["~/.simonk/outside/insane-search", "~/.agents/skills/insane-search",
                          "~/.grok/skills/insane-search"])
        self.assertIn("다른 버전(0.16.0)", " ".join(t for _, t in plan["findings"]))
        self.assertTrue(vu.same_path(vu.link_target(self.stable), self.cache / "0.16.0" / "skills" / "insane-search"))
        self.assertFalse(os.path.lexists(self.vendor(".grok/skills")))

    def test_apply_repoints_stable_and_recreates_vendor_links(self):
        old = self.cache / "0.16.0" / "skills" / "insane-search"
        fixture_link(self.stable, old)
        gone = self.home / "deleted-cache"
        gone.mkdir()
        fixture_link(self.vendor(".agents/skills"), gone)
        gone.rmdir()
        (self.home / ".grok" / "skills").mkdir(parents=True)
        (self.home / ".codex" / "skills").mkdir(parents=True)
        plan = vu.inspect_links(self.home, SPEC)
        result = vu.execute_links(context(FakeRunner(), str(self.home)), {"ops": plan["ops"]})
        self.assertTrue(result["ok"], result)
        self.assertEqual(len(result["changed"]), 3)
        self.assertEqual((self.stable / "SKILL.md").read_text(encoding="utf-8"), "v0.19.1")
        self.assertEqual((old / "SKILL.md").read_text(encoding="utf-8"), "v0.16.0")  # Target kept.
        for parent in (".agents/skills", ".grok/skills"):
            self.assertEqual(vu.link_state(self.vendor(parent), self.stable), "ok")
            self.assertEqual((self.vendor(parent) / "SKILL.md").read_text(encoding="utf-8"), "v0.19.1")
        self.assertFalse(os.path.lexists(self.vendor(".gemini/skills")))  # No parent: not created.
        self.assertFalse(os.path.lexists(self.vendor(".codex/skills")))  # Codex uses the plugin.
        self.assertEqual(vu.inspect_links(self.home, SPEC)["ops"], [])

    def test_real_folders_are_refused_and_kept(self):
        self.stable.mkdir(parents=True)
        (self.stable / "keep.txt").write_text("x", encoding="utf-8")
        plan = vu.inspect_links(self.home, SPEC)
        self.assertIn("실제 폴더", plan["refused"])
        grok = self.vendor(".grok/skills")
        grok.mkdir(parents=True)
        (grok / "keep.txt").write_text("y", encoding="utf-8")
        result = vu.execute_links(context(FakeRunner(), str(self.home)), {"ops": [
            {"path": str(grok), "target": str(self.stable), "kind": "junction", "label": "grok",
             "target_label": "stable", "needs_parent": True}]})
        self.assertEqual(result["changed"], [])
        self.assertTrue((self.stable / "keep.txt").is_file())
        self.assertTrue((grok / "keep.txt").is_file())

    def test_remove_link_never_deletes_a_real_folder(self):
        empty = self.home / "empty-real-folder"
        empty.mkdir()
        with self.assertRaises(OSError):
            vu.remove_link(empty)
        self.assertTrue(empty.is_dir())

    def test_refused_action_is_skipped_by_apply(self):
        self.stable.mkdir(parents=True)
        (self.home / ".grok" / "skills").mkdir(parents=True)
        area = vu.new_area("plugins")
        area["details"] = {"insane-search": {"links": vu.inspect_links(self.home, SPEC)}}
        ctx = context(FakeRunner(), str(self.home))
        actions = vu.apply_actions(ctx, {"plugins": area})
        self.assertEqual(actions[0]["id"], "plugin-links:insane-search")
        self.assertIn("실제 폴더", actions[0]["result"]["skipped"])
        self.assertFalse(os.path.lexists(self.vendor(".grok/skills")))


class ApplyTests(unittest.TestCase):
    def areas(self, ci="green", status="preview", drift=(), would=None, ops=("keep",), agy=None):
        stack = vu.new_area("simonk_stack")
        stack["details"] = {"main": MAIN, "ci": {"state": ci}, "script": "/tmp/update-local.ps1",
                            "physical_defaults": ["ai-debate", "careful"], "installed_is_ancestor": True,
                            "report": {"status": status, "would": would or [], "agy": agy or {}}}
        copies = vu.new_area("skill_copies")
        copies["details"] = {"drift": {".claude/skills": {n: {} for n in drift}, ".agents/skills": {"zeta": {}}}}
        orca = vu.new_area("orca")
        orca["details"] = {"planned_ops": list(ops), "exe": "/fake/orca"}
        return {"simonk_stack": stack, "skill_copies": copies, "orca": orca}

    def plan(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp)
            (vibe / "scripts" / "orca_skills.py").write_text("", encoding="utf-8")
            ctx = context(FakeRunner(), tmp, vibe_dir=vibe, plugin_pins="/pins")
            return vu.plan_actions(ctx, self.areas(**kw))

    def test_green_preview_runs_official_installer(self):
        action = self.plan()[0]
        self.assertIsNone(action["refused"])
        argv = action["argv"]
        for flag in ("-Apply", "-Selftest", "-NoFetch", "-PluginPins"):
            self.assertIn(flag, argv)
        self.assertNotIn("-PhysicalSkills", argv)

    def test_ci_not_green_refuses(self):
        for state in ("pending", "failed", "unknown"):
            action = self.plan(ci=state)[0]
            self.assertIsNone(action["argv"])
            self.assertIn(state, action["refused"])

    def test_blocked_preview_refuses(self):
        self.assertIn("LOW_MEMORY", self.plan(would=["BLOCKED now: LOW_MEMORY (1 GB free)"])[0]["refused"])

    def test_drift_on_current_install_adds_only_claude_names(self):
        argv = self.plan(status="current", drift=("alpha", "careful"))[0]["argv"]
        physical = argv[argv.index("-PhysicalSkills") + 1]
        self.assertEqual(physical, "ai-debate,careful,alpha")
        self.assertNotIn("zeta", physical)

    def test_current_without_drift_does_nothing(self):
        self.assertEqual(self.plan(status="current"), [])
        self.assertEqual(self.plan(status="current", agy={"present": False, "pending": False}), [])

    def test_current_install_with_agy_setup_pending_runs_installer(self):
        # D-151: a PC where agy was installed later gets its links and skills.json from update-local -Apply.
        action = self.plan(status="current", agy={"present": True, "pending": True, "absent": ["vibe"]})[0]
        self.assertEqual(action["id"], "update-local")
        self.assertIsNone(action["refused"])
        self.assertIn("-Apply", action["argv"])
        self.assertNotIn("-PhysicalSkills", action["argv"])
        broken = {"present": True, "pending": True, "config": {"state": "invalid"}}
        self.assertEqual(self.plan(status="current", agy=broken), [])

    def test_orca_sync_only_when_dry_run_plans_update(self):
        actions = self.plan(status="current", ops=("keep", "update"))
        self.assertEqual([a["id"] for a in actions], ["orca-skills-sync"])
        self.assertIn("--sync", actions[0]["argv"])


class RunTests(unittest.TestCase):
    def test_check_mode_never_applies_and_state_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp)
            handlers = git_handlers(preview_report()) + model_handlers()
            runner = FakeRunner(handlers)
            ctx = context(runner, tmp, vibe_dir=vibe, mode="check")
            doc = vu.run(ctx)
            ctx.close()
            self.assertEqual(doc["actions"], [])
            self.assertEqual([a["id"] for a in doc["planned"]], ["update-local"])
            self.assertIn("apply 하면: update-local -Apply -Selftest", vu.summary(doc, "s.json"))
            self.assertFalse(any("-Apply" in c or "--sync" in c for c in runner.calls))
            self.assertTrue(all("/usage" not in " ".join(c) for c in runner.calls))
            path = Path(tmp) / "state" / "vibe-update.json"
            vu.write_state(path, doc)
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(vu.read_state(path)["mode"], "check")
            self.assertEqual(set(doc["areas"]), set(vu.AREA_IDS))

    def test_apply_executes_and_rechecks(self):
        with tempfile.TemporaryDirectory() as tmp:
            vibe = write_vibe(tmp)
            state = {"n": 0}

            def update_local(argv):
                if "-Apply" in argv:
                    state["n"] += 1
                    return ok({"status": "installed"})
                return ok(preview_report() if state["n"] == 0 else
                          preview_report(status="current", installed=MAIN, would=[]))
            handlers = git_handlers() + model_handlers()
            handlers[8] = (has("-File"), update_local)
            ctx = context(FakeRunner(handlers), tmp, vibe_dir=vibe, mode="apply", plugin_pins="/pins")
            doc = vu.run(ctx)
            ctx.close()
            action = doc["actions"][0]
            self.assertEqual((action["id"], action["result"]["ok"]), ("update-local", True))
            self.assertEqual(doc["areas"]["simonk_stack"]["status"], "same")

    def test_summary_and_exit_codes(self):
        same, unknown, changed = vu.new_area("orca"), vu.new_area("gstack"), vu.new_area("models")
        unknown["unknown"].append("gh 없음")
        changed["changes"].append("x")
        for area in (same, unknown, changed):
            vu.settle(area)
        doc = {"mode": "check", "finished_at": NOW.isoformat(), "actions": [],
               "areas": {"orca": same, "gstack": unknown, "models": changed}}
        text = vu.summary(doc, "state.json")
        self.assertIn("- gstack 업스트림: 확인 불가(gh 없음)", text)
        self.assertIn("- Orca: 그대로", text)
        self.assertIn("- 모델·카탈로그: 바뀜(x)", text)
        self.assertEqual(vu.exit_code(doc), 2)
        doc["areas"].pop("gstack")
        self.assertEqual(vu.exit_code(doc), 1)
        doc["actions"] = [{"id": "orca-skills-sync", "result": {"ok": False}}]
        self.assertEqual(vu.exit_code(doc), 3)

    def test_linked_worktree_is_refused_before_any_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
            state = Path(tmp) / "state.json"
            with open(os.devnull, "w") as sink:
                saved, sys.stderr = sys.stderr, sink
                try:
                    with self.assertRaises(SystemExit) as caught:
                        vu.main(["check", "--repo", tmp, "--state", str(state)])
                finally:
                    sys.stderr = saved
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(state.exists())

    def test_broken_area_is_unknown(self):
        original = vu.CHECKS["orca"]
        vu.CHECKS["orca"] = lambda ctx: 1 / 0
        try:
            areas = vu.run_checks(context(FakeRunner(), "."), {"orca"})
        finally:
            vu.CHECKS["orca"] = original
        self.assertEqual(areas["orca"]["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
