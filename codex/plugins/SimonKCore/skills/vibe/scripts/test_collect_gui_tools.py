"""D-129 local GUI tool observation: temporary files only, no browser or npx runs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect_gui_tools as m  # noqa: E402
import orchestrate  # noqa: E402
from test_orchestrate import candidate  # noqa: E402

NOW = "2026-11-16T03:00:00+00:00"


class CollectGuiToolsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="vibe-gui-tools-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "playwright-mcp.config.json"
        self.config.write_text(json.dumps({"browser": {"isolated": True, "launchOptions": {"headless": True}}}),
                               encoding="utf-8")
        self.claude_json = self.root / "claude.json"
        self.write_entry(["-y", "@playwright/mcp@latest", "--config", str(self.config)])
        self.browsers = self.root / "ms-playwright"
        self.browser("chromium-1234")
        self.paths = {"claude_json": self.claude_json, "browsers": self.browsers,
                      "guard": self.root / "guard.js"}

    def browser(self, name, complete=True, executable=True):
        build = self.browsers / name / "chrome-win64"
        build.mkdir(parents=True)
        if executable:
            (build / "chrome.exe").write_bytes(b"MZ")
        if complete:
            (self.browsers / name / "INSTALLATION_COMPLETE").write_text("", encoding="utf-8")

    def write_entry(self, args, extra=None):
        data = {"oauthAccount": {"emailAddress": "never-read@example.invalid"},
                "mcpServers": {"playwright": {"type": "stdio", "command": "npx", "args": args}}}
        data.update(extra or {})
        self.claude_json.write_text(json.dumps(data), encoding="utf-8")

    def runtime(self):
        host = candidate("host", surface="claude", observed_at=NOW)
        host["quota"]["observed_at"] = NOW
        return {"host_ref": "fixture-host", "candidates": [host]}

    def playwright(self, **kwargs):
        result = m.observe("fixture-host", now=NOW, paths=self.paths, **kwargs)
        return result, result["gui_tools"][0]

    def test_observes_headless_isolated_config_and_reports_the_missing_guard(self):
        result, tool = self.playwright()
        self.assertEqual((tool["transport"], tool["available"], tool["headless"], tool["isolated"]),
                         ("playwright", True, True, True))
        self.assertFalse(tool["pointer_lock_guard"])
        self.assertFalse(tool["version_pinned"])
        self.assertTrue(any("unpinned" in note for note in result["notes"]))
        self.assertNotIn("never-read", json.dumps(result))  # Only mcpServers.playwright is read.
        # The planner rejects it until the guard is in place.
        runtime = self.runtime()
        reasons = orchestrate.assess_gui_tool(tool, {"kind": "gui"}, runtime, NOW)
        self.assertEqual(reasons, ["GUI_POINTER_LOCK_UNGUARDED"])

    def test_install_adds_the_guard_once_with_a_backup_and_skips_present_chromium(self):
        runs = []
        changes = m.install(self.paths, run=lambda argv: runs.append(argv) or 0, stamp="20261116")
        self.assertEqual(runs, [])  # Chromium is already there.
        self.assertTrue(any("backed up" in c for c in changes))
        self.assertTrue((self.root / "playwright-mcp.config.json.bak-20261116").exists())
        config = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(config["browser"]["initScript"], [str(self.paths["guard"])])
        self.assertTrue(config["browser"]["isolated"])
        self.assertIn(m.GUARD_MARKER, self.paths["guard"].read_text(encoding="utf-8"))
        _, tool = self.playwright()
        self.assertTrue(tool["pointer_lock_guard"])
        self.assertEqual(orchestrate.assess_gui_tool(tool, {"kind": "gui"}, self.runtime(), NOW), [])
        self.assertEqual(m.install(self.paths, run=lambda argv: runs.append(argv) or 0), [])  # Idempotent.

    def test_missing_or_incomplete_chromium_runs_the_playwright_cli_and_must_produce_a_browser(self):
        import shutil
        shutil.rmtree(self.browsers / "chromium-1234")
        self.browser("chromium-1234", complete=False)  # An interrupted install is not a browser.
        self.browser("chromium-1235", executable=False)
        _, tool = self.playwright()
        self.assertFalse(tool["available"])

        def installer(argv):
            self.assertEqual(argv[1:], ["-y", "playwright", "install", "chromium"])
            self.browser("chromium-1300")
            return 0

        m.install(self.paths, run=installer, stamp="1")
        self.assertTrue(self.playwright()[1]["available"])
        shutil.rmtree(self.browsers / "chromium-1300")
        with self.assertRaises(m.GuiToolError) as raised:
            m.install(self.paths, run=lambda argv: 0, stamp="2")
        self.assertEqual(raised.exception.code, "CHROMIUM_INSTALL_FAILED")

    def test_install_refuses_to_rewrite_an_unreadable_config(self):
        for text in ('{"browser": {"isolated": true,}}', "[]"):
            with self.subTest(text=text):
                self.config.write_text(text, encoding="utf-8")
                with self.assertRaises(m.GuiToolError) as raised:
                    m.install(self.paths, run=lambda argv: 0, stamp="x")
                self.assertEqual(raised.exception.code, "PLAYWRIGHT_CONFIG_INVALID")
                self.assertEqual(self.config.read_text(encoding="utf-8"), text)
                self.assertFalse(self.paths["guard"].exists())

    def test_flags_count_and_unregistered_or_flag_only_setups_are_not_changed(self):
        self.write_entry(["@playwright/mcp@0.0.70", "--headless", "--isolated",
                          "--init-script", str(self.paths["guard"])])
        self.paths["guard"].write_text(m.GUARD_SCRIPT, encoding="utf-8")
        _, tool = self.playwright()
        self.assertTrue(tool["headless"] and tool["isolated"] and tool["pointer_lock_guard"] and tool["version_pinned"])
        self.write_entry(["@playwright/mcp@latest", "--headless"])
        with self.assertRaises(m.GuiToolError) as raised:
            m.install(self.paths, run=lambda argv: 0)
        self.assertEqual(raised.exception.code, "PLAYWRIGHT_CONFIG_NOT_USED")
        self.claude_json.write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
        result, tool = self.playwright()
        self.assertFalse(tool["available"])
        self.assertTrue(any("not registered" in note for note in result["notes"]))
        with self.assertRaises(m.GuiToolError) as raised:
            m.install(self.paths)
        self.assertEqual(raised.exception.code, "PLAYWRIGHT_MCP_NOT_REGISTERED")

    def test_session_tools_are_host_attested_and_need_simon_present(self):
        result = m.observe("fixture-host", chrome=True, computer_use=True, now=NOW, paths=self.paths)
        chrome = next(t for t in result["gui_tools"] if t["transport"] == "claude-in-chrome")
        self.assertFalse(chrome["interactive"])
        self.assertFalse(next(t for t in result["gui_tools"] if t["transport"] == "dots")["interactive"])
        self.assertIn("GUI_REQUIRES_INTERACTIVE_HOST",
                      orchestrate.assess_gui_tool(chrome, {"kind": "gui"}, self.runtime(), NOW))
        result = m.observe("fixture-host", interactive=True, chrome=True, now=NOW, paths=self.paths)
        chrome = next(t for t in result["gui_tools"] if t["transport"] == "claude-in-chrome")
        self.assertEqual(orchestrate.assess_gui_tool(chrome, {"kind": "gui"}, self.runtime(), NOW), [])
        # D-143 rank 0 (dots) is always listed; it needs Simon at the session like the other attested tools.
        self.assertEqual([t["transport"] for t in result["gui_tools"]], ["playwright", "claude-in-chrome", "dots"])
        dots = result["gui_tools"][-1]
        self.assertEqual((dots["surface"], dots["interactive"]), ("chatgpt", True))
        with self.assertRaises(m.GuiToolError):
            m.observe(" ", paths=self.paths)

    def test_codex_host_does_not_inherit_the_claude_registration(self):
        result = m.observe("fixture-host", host_surface="codex", now=NOW, paths=self.paths)
        self.assertFalse(result["gui_tools"][0]["available"])
        self.assertTrue(any("unverified" in note for note in result["notes"]))

    def codex_home(self, plugin=True, flag="1", node=True, pipe="\\\\.\\pipe\\codex-computer-use-fixture"):
        home = self.root / "codex"
        home.mkdir(exist_ok=True)
        node_exe = self.root / "node.exe"
        if node:
            node_exe.write_bytes(b"MZ")
        lines = ['[plugins."computer-use@openai-bundled"]', "enabled = %s" % ("true" if plugin else "false"), "",
                 "[mcp_servers.node_repl.env]", 'SKY_CUA_NATIVE_PIPE = "%s"' % flag,
                 "SKY_CUA_NATIVE_PIPE_DIRECTORY = '%s'" % pipe, "NODE_REPL_NODE_PATH = '%s'" % node_exe]
        (home / "config.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (home / "auth.json").write_text("never read", encoding="utf-8")
        return home

    def test_d143_codex_computer_use_probe_is_read_only_and_names_each_missing_part(self):
        runs = []

        def run(argv):
            runs.append(argv)
            return 0, "browser_use  stable  true\ncomputer_use  stable  true\n"
        pipes = {"codex-computer-use-fixture"}
        home = self.codex_home()
        real_read, opened = Path.read_text, []

        def watch(path, *args, **kwargs):
            opened.append(path.name)
            return real_read(path, *args, **kwargs)
        from unittest import mock
        with mock.patch.object(Path, "read_text", watch):
            facts = m.codex_computer_facts(home, run, pipes)
        self.assertEqual(facts, dict.fromkeys(m.CODEX_COMPUTER_FACTS, True))
        self.assertEqual([argv[1:] for argv in runs], [["features", "list"]])  # One read-only listing, nothing started.
        self.assertEqual(opened, ["config.toml"])  # Never auth.json.
        missing = {"feature": m.codex_computer_facts(home, lambda argv: (0, "computer_use stable false\n"), pipes),
                   "pipe": m.codex_computer_facts(home, run, set()),
                   "plugin": m.codex_computer_facts(self.codex_home(plugin=False), run, pipes),
                   "node_repl": m.codex_computer_facts(self.codex_home(flag="0"), run, pipes)}
        for key, result in missing.items():
            with self.subTest(missing=key):
                self.assertFalse(result[key])
        (self.root / "node.exe").unlink()
        self.assertFalse(m.codex_computer_facts(self.codex_home(node=False), run, pipes)["node_runtime"])
        self.assertEqual(m.pipe_name("\\\\.\\pipe\\codex-computer-use-x"), "codex-computer-use-x")

    def test_d143_terra_entry_binds_codex_usage_and_lists_what_is_missing(self):
        import runtime_collect
        from test_execute_codex_image import codex_raw
        raw = codex_raw(used=20)
        raw["limits"]["rateLimitsByLimitId"]["codex"]["primary"]["resetsAt"] = 1800000000  # After NOW.
        raw["models"] = {"data": [{"model": "gpt-6.1-terra", "supportedReasoningEfforts": [
            {"reasoningEffort": "medium"}, {"reasoningEffort": "high"}, {"reasoningEffort": "xhigh"}]}]}
        observation = runtime_collect.normalize("codex", raw, NOW, "/fixture/profile")
        facts = dict.fromkeys(m.CODEX_COMPUTER_FACTS, True)
        tool = m.codex_computer_tool(observation, facts, "fixture-host", True, NOW)
        self.assertTrue(tool["available"])
        # D-150: Simon ranks Terra screen work at medium.
        self.assertEqual((tool["transport"], tool["model"], tool["effort"]), ("codex-computer-use", "gpt-6.1-terra", "medium"))
        self.assertEqual((tool["quota"]["transport"], tool["quota"]["used_pct"]), ("codex-computer-use", 20))
        self.assertEqual(tool["quota"]["account_ref"], tool["billing"]["account_ref"])
        step = {"kind": "gui", "target": "Example Console"}
        self.assertEqual(orchestrate.assess_gui_tool(tool, step, {"host_ref": "fixture-host"}, NOW), [])
        result = m.observe("fixture-host", interactive=True, now=NOW, paths=self.paths,
                           codex_tool=m.codex_computer_tool(observation, dict(facts, pipe=False), "fixture-host", True, NOW))
        terra = next(t for t in result["gui_tools"] if t["transport"] == "codex-computer-use")
        self.assertFalse(terra["available"])
        self.assertTrue(any("pipe" in note for note in result["notes"]))
        raw["models"] = {"data": [{"model": "gpt-6.1-terra", "supportedReasoningEfforts": [
            {"reasoningEffort": "high"}, {"reasoningEffort": "xhigh"}]}]}  # Listed, but not at the ranked medium.
        unlisted = m.codex_computer_tool(runtime_collect.normalize("codex", raw, NOW, "/fixture/profile"), facts,
                                         "fixture-host", True, NOW)
        self.assertFalse(unlisted["available"] or unlisted["model_listed"])
        self.assertIn("GUI_CODEX_TERRA_UNVERIFIED",
                      orchestrate.assess_gui_tool(unlisted, step, {"host_ref": "fixture-host"}, NOW))
        apikey = m.codex_computer_tool({**observation, "auth": {"method": "apikey"}}, facts, "fixture-host", True, NOW)
        self.assertNotIn("billing", apikey)
        self.assertIn("GUI_CODEX_SUBSCRIPTION_UNVERIFIED",
                      orchestrate.assess_gui_tool(apikey, step, {"host_ref": "fixture-host"}, NOW))

    def test_browser_cache_follows_playwright_defaults_per_platform(self):
        home, local, custom = self.root / "home", self.root / "local", self.root / "custom"
        self.assertEqual(m.browser_cache("darwin", {}, home), home / "Library" / "Caches" / "ms-playwright")
        self.assertEqual(m.browser_cache("linux", {}, home), home / ".cache" / "ms-playwright")
        self.assertEqual(m.browser_cache("win32", {"LOCALAPPDATA": str(local)}, home), local / "ms-playwright")
        self.assertEqual(m.browser_cache("darwin", {"PLAYWRIGHT_BROWSERS_PATH": str(custom)}, home), custom)


if __name__ == "__main__":
    unittest.main()
