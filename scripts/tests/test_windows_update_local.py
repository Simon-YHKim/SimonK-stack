"""Windows user-home installer (scripts/windows) against disposable homes only.

Every case passes -UserHome/-CodexHome/-ReleasesDir/-RepoRoot inside a temporary
directory, so the real ~/.claude, ~/.codex and Releases folders are never read or
written. No package build, model call or network access happens here.
"""
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts" / "windows"
PWSH = shutil.which("pwsh")
CORE = Path("candidate-safety/plugins/SimonKCore/skills")
# Junction name -> (home-relative link, candidate-relative target)
LINKS = {
    "claude-vibe": (".claude/skills/vibe", CORE / "vibe"),
    "claude-vibe-bot": (".claude/skills/vibe-bot", CORE / "vibe-bot"),
    "claude-model-router": (".claude/skills/model-router", CORE / "model-router"),
    "claude-simonk": (".claude/skills/simonk", CORE / "simonk"),
    "claude-multi-terminal-dispatcher": (".claude/skills/multi-terminal-dispatcher", CORE / "multi-terminal-dispatcher"),
    "claude-qa": (".claude/skills/qa", Path("candidate-safety/plugins/SimonKStack/skills/qa")),
    "codex-vibe": (".codex/skills/vibe", Path("codex-subset-safety/plugins/SimonKCore/skills/vibe")),
    "codex-vibe-bot": (".codex/skills/vibe-bot", Path("codex-subset-safety/plugins/SimonKCore/skills/vibe-bot")),
}
# Skills agy reads through ~/.gemini/antigravity-cli/skills symlinks (it does not follow junctions).
AGY = ["vibe", "vibe-bot", "model-router", "simonk", "multi-terminal-dispatcher", "qa"]
OLD = "20260101-vibe-100-aaaaaaa"
NEW = "20260102-vibe-110-bbbbbbb"


def skill_md(name, version):
    return f"---\nname: {name}\nversion: {version}\n---\nfixture {name}\n".encode()


@unittest.skipUnless(PWSH and os.name == "nt", "Windows PowerShell 7 is required")
class WindowsUpdateLocalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="winstall-test-", ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.home = self.root / "home"
        self.codex = self.home / ".codex"
        self.releases = self.root / "releases"
        self.repo = self.root / "repo"
        self.archive_root = self.home / ".claude" / "flat-link-archive"
        (self.home / ".claude" / "skills").mkdir(parents=True)
        (self.codex / "skills").mkdir(parents=True)
        self.releases.mkdir()
        self.make_repo()
        self.make_candidate(OLD, self.commit_a, "1.0.0")
        self.make_candidate(NEW, "b" * 40, "1.1.0")
        for name, (link, rel) in LINKS.items():
            self.junction(self.home / link, self.candidate(OLD) / rel)
        self.config = self.codex / "config.toml"
        self.config.write_bytes(
            ('model = "fixture"\n\n[[skills.config]]\n# fixture comment\n'
             f'path = "{self.vibe_path(OLD)}"\nenabled = false\n').encode())
        for skill in ("careful", "freeze"):
            target = self.home / ".claude" / "skills" / skill
            target.mkdir()
            (target / "SKILL.md").write_bytes(skill_md(skill, "0.2.0"))

    # ------------------------------------------------------------ fixtures

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True,
                              text=True, encoding="utf-8").stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def write(self, relative, data):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def make_repo(self):
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", "false")
        for skill in ("vibe", "vibe-bot", "model-router", "simonk", "multi-terminal-dispatcher", "qa"):
            self.write(f"skills-src/{skill}/SKILL.md", skill_md(skill, "1.0.0"))
        for skill in ("careful", "freeze"):
            self.write(f"skills-src/{skill}/SKILL.md", skill_md(skill, "0.2.0"))
        self.write("distribution/skills-release.v1.json", b"{}\n")
        self.write("distribution/plugin-inputs.v1.json", json.dumps(
            {"schema_version": 1, "plugins": {"SimonKCore": {"name": "simonk-core", "commit": "c" * 40}}}).encode())
        self.write("docs/INSTALL.md", b"# fixture\n")
        self.commit_a = self.commit("fixture A")

    def candidate(self, tag):
        return self.releases / f"{tag}-candidate"

    def vibe_path(self, tag):
        return str(self.candidate(tag) / CORE / "vibe" / "SKILL.md").replace("\\", "/")

    def make_candidate(self, tag, main, version):
        for name, (link, rel) in LINKS.items():
            folder = self.candidate(tag) / rel
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "SKILL.md").write_bytes(skill_md(rel.name, version))
        (self.releases / f"{tag}-receipts.json").write_text(json.dumps({"main": main}), encoding="utf-8")

    @staticmethod
    def junction(link, target):
        import _winapi
        link.parent.mkdir(parents=True, exist_ok=True)
        _winapi.CreateJunction(str(target), str(link))

    def targets(self):
        return {name: os.path.realpath(self.home / link) for name, (link, _) in LINKS.items()}

    def expected(self, tag):
        return {name: os.path.realpath(self.candidate(tag) / rel) for name, (_, rel) in LINKS.items()}

    def run_script(self, script, *args, timeout=180):
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(SCRIPTS / script), *args],
                                capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=timeout, cwd=self.root, env=env)
        self.assertTrue(result.stdout.strip(), result.stderr)
        return result.returncode, json.loads(result.stdout)

    def junctions(self, *args):
        return self.run_script("install-junctions.ps1", "-UserHome", str(self.home), "-CodexHome", str(self.codex),
                               "-ReleasesDir", str(self.releases), *args)

    def update(self, *args, physical="careful,freeze"):
        return self.run_script("update-local.ps1", "-RepoRoot", str(self.repo), "-Ref", "HEAD", "-NoFetch",
                               "-UserHome", str(self.home), "-CodexHome", str(self.codex),
                               "-ReleasesDir", str(self.releases), "-PhysicalSkills", physical, *args)

    # ------------------------------------------------------------ cases

    def test_all_scripts_parse_without_errors(self):
        check = self.root / "parse.ps1"
        check.write_text("param([string] $Dir)\n$n = 0\n"
                         "foreach ($f in Get-ChildItem -LiteralPath $Dir -File) { $t = $null; $e = $null\n"
                         "    $null = [Management.Automation.Language.Parser]::ParseFile($f.FullName, [ref]$t, [ref]$e)\n"
                         "    $n += $e.Count }\n$n\n", encoding="utf-8")
        result = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(check), str(SCRIPTS)],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.stdout.strip(), "0", result.stderr)
        names = sorted(p.name for p in SCRIPTS.iterdir())
        self.assertEqual(names, ["SimonKLocalInstall.psm1", "build-candidate.ps1", "install-junctions.ps1",
                                 "install-physical.ps1", "install-runtime.ps1", "update-local.ps1"])

    def test_junction_preview_changes_nothing(self):
        before, config = self.targets(), self.config.read_bytes()
        rc, data = self.junctions("-Tag", NEW)
        self.assertEqual((rc, data["status"], data["old_tag"]), (0, "preview", OLD), data)
        self.assertEqual({e["action"] for e in data["entries"]}, {"swap"})
        self.assertEqual(len(data["entries"]), 8)
        self.assertEqual(data["config"]["action"], "replace")
        self.assertEqual(self.targets(), before)
        self.assertEqual(self.config.read_bytes(), config)
        self.assertFalse(self.archive_root.exists())

    def test_junction_apply_switches_links_config_and_archives_old_links(self):
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual((rc, data["status"]), (0, "installed"), data)
        self.assertEqual(self.targets(), self.expected(NEW))
        text = self.config.read_text(encoding="utf-8")
        self.assertEqual(text.count(self.vibe_path(NEW)), 1)
        self.assertNotIn(self.vibe_path(OLD), text)
        archive = self.archive_root / f"vibe-{NEW}"
        manifest = json.loads((archive / "manifest.json").read_text(encoding="utf-8-sig"))
        self.assertEqual((manifest["state"], manifest["old_tag"]), ("installed", OLD))
        self.assertTrue((archive / "codex-config.toml.before").is_file())
        for name, (_, rel) in LINKS.items():
            self.assertEqual(os.path.realpath(archive / name), os.path.realpath(self.candidate(OLD) / rel))
        rc, again = self.junctions("-Tag", NEW)
        self.assertEqual((rc, again["status"]), (0, "unchanged"), again)

    def test_first_install_archives_plain_folder_creates_links_and_appends_config(self):
        for link, _ in LINKS.values():
            os.rmdir(self.home / link)  # removes only the junction itself
        plain = self.home / ".claude" / "skills" / "vibe"
        plain.mkdir()
        (plain / "SKILL.md").write_bytes(b"old physical copy")
        self.config.write_bytes(b'model = "fixture"')
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual((rc, data["status"], data["mode"]), (0, "installed", "first-install"), data)
        actions = {e["name"]: e["action"] for e in data["entries"]}
        self.assertEqual(actions.pop("claude-vibe"), "archive-directory")
        self.assertEqual(set(actions.values()), {"create"})
        self.assertEqual(self.targets(), self.expected(NEW))
        archive = self.archive_root / f"vibe-{NEW}"
        self.assertEqual((archive / "claude-vibe" / "SKILL.md").read_bytes(), b"old physical copy")
        text = self.config.read_text(encoding="utf-8")
        self.assertTrue(text.startswith('model = "fixture"\n\n[[skills.config]]\n'), text)
        self.assertEqual(text.count(self.vibe_path(NEW)), 1)
        self.assertTrue(text.endswith("enabled = false\n"))

    def test_changed_topology_is_refused_before_any_move(self):
        stray = self.root / "stray-qa"
        stray.mkdir()
        (stray / "SKILL.md").write_bytes(b"stray")
        qa = self.home / ".claude" / "skills" / "qa"
        os.rmdir(qa)  # removes only the junction itself
        self.junction(qa, stray)
        before, config = self.targets(), self.config.read_bytes()
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual((rc, data["error"]), (2, "TOPOLOGY_CHANGED"), data)
        self.assertEqual(self.targets(), before)
        self.assertEqual(self.config.read_bytes(), config)
        self.assertFalse(self.archive_root.exists())

    def test_open_vibe_run_is_refused_and_closed_runs_pass(self):
        db = self.home / "AppData" / "Local" / "SimonK" / "vibe" / "runs.sqlite3"
        db.parent.mkdir(parents=True)
        db.write_bytes(b"")
        tool = self.candidate(OLD) / CORE / "vibe" / "scripts" / "run_state.py"
        tool.parent.mkdir()
        snapshot = {"runs": [{"run_id": "fixture-run", "closed": 0}], "accounts": [], "attempts": [],
                    "budget": {"halted": False}}
        tool.write_text(f"import json\nprint(json.dumps({snapshot!r}))\n", encoding="utf-8")
        before = self.targets()
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual((rc, data["error"]), (2, "VIBE_RUN_OPEN"), data)
        self.assertIn("fixture-run", data["detail"])
        self.assertEqual(self.targets(), before)
        snapshot["runs"][0]["closed"] = 2
        tool.write_text(f"import json\nprint(json.dumps({snapshot!r}))\n", encoding="utf-8")
        rc, data = self.junctions("-Tag", NEW)
        self.assertEqual((rc, data["status"], data["run_guard"]["blocked"]), (0, "preview", False), data)

    def test_failure_after_links_rolls_everything_back(self):
        config = self.config.read_bytes()
        os.chmod(self.config, stat.S_IREAD)
        self.addCleanup(os.chmod, self.config, stat.S_IREAD | stat.S_IWRITE)
        before = self.targets()
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual(rc, 2, data)
        self.assertEqual(self.targets(), before)
        self.assertEqual(self.config.read_bytes(), config)
        archive = self.archive_root / f"vibe-{NEW}"
        manifest = json.loads((archive / "manifest.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(manifest["state"], "rolled-back")
        self.assertEqual(len(list(archive.glob("*-failed-new-link"))), 8)
        # A retry after the cause is fixed goes to a fresh archive; the rolled-back one is kept.
        os.chmod(self.config, stat.S_IREAD | stat.S_IWRITE)
        rc, data = self.junctions("-Tag", NEW, "-Apply")
        self.assertEqual((rc, data["status"]), (0, "installed"), data)
        self.assertEqual(Path(data["archive"]).name, f"vibe-{NEW}-2")
        self.assertEqual(self.targets(), self.expected(NEW))
        self.assertTrue((archive / "manifest.json").is_file())

    def test_physical_sync_replaces_only_differing_skills(self):
        careful = self.home / ".claude" / "skills" / "careful"
        freeze = self.home / ".claude" / "skills" / "freeze"
        old_bytes = skill_md("careful", "0.1.0").replace(b"\n", b"\r\n")
        (careful / "SKILL.md").write_bytes(old_bytes)
        freeze_mtime = (freeze / "SKILL.md").stat().st_mtime_ns
        common = ("-RepoRoot", str(self.repo), "-Ref", "HEAD", "-NoFetch", "-UserHome", str(self.home),
                  "-Skills", "careful,freeze", "-ArchiveTag", "t1")
        rc, data = self.run_script("install-physical.ps1", *common)
        self.assertEqual(rc, 0, data)
        actions = {s["skill"]: (s["state"], s["action"]) for s in data["skills"]}
        self.assertEqual(actions, {"careful": ("differs", "replace"), "freeze": ("same", "none")})
        self.assertEqual((careful / "SKILL.md").read_bytes(), old_bytes)
        rc, data = self.run_script("install-physical.ps1", *common, "-Apply")
        self.assertEqual((rc, data["status"]), (0, "installed"), data)
        self.assertEqual((careful / "SKILL.md").read_bytes(), skill_md("careful", "0.2.0"))
        self.assertEqual((self.archive_root / "careful-t1" / "SKILL.md").read_bytes(), old_bytes)
        self.assertEqual((freeze / "SKILL.md").stat().st_mtime_ns, freeze_mtime)
        self.assertFalse((self.archive_root / "freeze-t1").exists())

    # ------------------------------------------------------------ companions (humanize-korean)

    HK = {
        "SKILL.md": skill_md("humanize-korean", "2.5.4"),
        "LICENSE": b"MIT fixture\n",
        "UPSTREAM.json": b"{}\n",
        "references/rules.md": b"rules\n",
        "scripts/prepare_monolith_input.py": b"print('fixture')\n",
        "claude-agents/humanize-monolith.md": b"---\nname: humanize-monolith\n---\nnew monolith\n",
        "claude-agents/korean-ai-tell-taxonomist.md": b"---\nname: korean-ai-tell-taxonomist\n---\nnew\n",
        "codex/SKILL.codex.md": b"---\nname: humanize-korean\n---\ncodex edition\n",
        "codex/agents/openai.yaml": b"interface:\n  display_name: Fixture\n",
        "evals/cases.json": b"{}\n",
    }
    CODEX_HK = {"SKILL.md": "codex/SKILL.codex.md", "agents/openai.yaml": "codex/agents/openai.yaml",
                "LICENSE": "LICENSE", "UPSTREAM.json": "UPSTREAM.json", "references/rules.md": "references/rules.md",
                "scripts/prepare_monolith_input.py": "scripts/prepare_monolith_input.py"}

    def add_humanize(self):
        for rel, data in self.HK.items():
            self.write(f"skills-src/humanize-korean/{rel}", data)
        self.commit("humanize-korean fixture")
        self.agents = self.home / ".claude" / "agents"
        self.codex_hk = self.home / ".agents" / "skills" / "humanize-korean"
        self.agents.mkdir(parents=True)
        self.old_agent = b"old monolith\r\n"
        (self.agents / "humanize-monolith.md").write_bytes(self.old_agent)
        (self.agents / "humanize-monolith.md.bak.20260910-111855").write_bytes(b"older backup")
        (self.agents / "unrelated.md").write_bytes(b"someone else's agent")
        self.codex_hk.mkdir(parents=True)
        (self.codex_hk / "SKILL.md").write_bytes(b"old codex edition 2.3.2")

    def physical(self, *args):
        return self.run_script("install-physical.ps1", "-RepoRoot", str(self.repo), "-Ref", "HEAD", "-NoFetch",
                               "-UserHome", str(self.home), "-Skills", "humanize-korean", "-ArchiveTag", "t2", *args)

    @staticmethod
    def tree(root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}

    def test_physical_companions_install_agents_and_codex_edition(self):
        self.add_humanize()
        rc, data = self.physical()
        self.assertEqual((rc, data["status"]), (0, "preview"), data)
        skill = data["skills"][0]
        self.assertEqual((skill["state"], skill["action"], skill["pending"]), ("missing", "replace", True), skill)
        self.assertEqual({c["name"]: (c["state"], c["action"]) for c in skill["companions"]}, {
            "claude-agent:humanize-monolith.md": ("differs", "replace"),
            "claude-agent:korean-ai-tell-taxonomist.md": ("missing", "install"),
            "codex-skill:humanize-korean": ("differs", "replace")})
        self.assertEqual((self.agents / "humanize-monolith.md").read_bytes(), self.old_agent)
        self.assertFalse(self.archive_root.exists())

        rc, data = self.physical("-Apply")
        self.assertEqual((rc, data["status"]), (0, "installed"), data)
        claude = self.home / ".claude" / "skills" / "humanize-korean"
        self.assertEqual(self.tree(claude), self.HK)
        self.assertEqual((self.agents / "humanize-monolith.md").read_bytes(), self.HK["claude-agents/humanize-monolith.md"])
        self.assertEqual((self.agents / "korean-ai-tell-taxonomist.md").read_bytes(),
                         self.HK["claude-agents/korean-ai-tell-taxonomist.md"])
        self.assertEqual((self.archive_root / "humanize-korean-agents-t2" / "humanize-monolith.md").read_bytes(),
                         self.old_agent)
        self.assertEqual((self.agents / "humanize-monolith.md.bak.20260910-111855").read_bytes(), b"older backup")
        self.assertEqual((self.agents / "unrelated.md").read_bytes(), b"someone else's agent")
        self.assertEqual(self.tree(self.codex_hk), {k: self.HK[v] for k, v in self.CODEX_HK.items()})
        self.assertEqual((self.archive_root / "humanize-korean-codex-t2" / "SKILL.md").read_bytes(),
                         b"old codex edition 2.3.2")
        self.assertEqual(sorted(p.name for p in self.archive_root.iterdir()),
                         ["humanize-korean-agents-t2", "humanize-korean-codex-t2"])

        rc, again = self.physical()
        self.assertEqual(rc, 0, again)
        self.assertFalse(again["skills"][0]["pending"], again)
        self.assertEqual({c["action"] for c in again["skills"][0]["companions"]}, {"none"})

    def test_companion_of_wrong_type_is_refused_before_any_move(self):
        self.add_humanize()
        (self.agents / "korean-ai-tell-taxonomist.md").mkdir()
        rc, data = self.physical("-Apply")
        self.assertEqual((rc, data["error"]), (2, "COMPANION_REFUSED"), data)
        self.assertFalse((self.home / ".claude" / "skills" / "humanize-korean").exists())
        self.assertEqual((self.agents / "humanize-monolith.md").read_bytes(), self.old_agent)
        self.assertEqual(self.tree(self.codex_hk), {"SKILL.md": b"old codex edition 2.3.2"})
        self.assertFalse(self.archive_root.exists())

    def test_companion_failure_rolls_back_skill_and_agents(self):
        self.add_humanize()
        handle = open(self.codex_hk / "SKILL.md", "rb")  # an open file blocks moving its folder
        self.addCleanup(handle.close)
        rc, data = self.physical("-Apply")
        self.assertEqual((rc, data["status"]), (2, "blocked"), data)
        self.assertFalse((self.home / ".claude" / "skills" / "humanize-korean").exists())
        self.assertEqual((self.agents / "humanize-monolith.md").read_bytes(), self.old_agent)
        self.assertFalse((self.agents / "korean-ai-tell-taxonomist.md").exists())
        handle.close()
        self.assertEqual(self.tree(self.codex_hk), {"SKILL.md": b"old codex edition 2.3.2"})
        self.assertTrue(list(self.archive_root.glob("humanize-korean-t2-failed-new*")))

    def test_update_local_reports_and_verifies_companions(self):
        self.add_humanize()
        rc, data = self.update(physical="humanize-korean")
        self.assertEqual((rc, data["status"]), (0, "preview"), data)
        self.assertEqual(data["junctions"]["action"], "none")
        self.assertIn("install companion claude-agent:korean-ai-tell-taxonomist.md at "
                      f"{self.agents / 'korean-ai-tell-taxonomist.md'} (missing)", data["would"])
        self.assertFalse(data["verify"]["ok"])
        self.assertIn("companion codex-skill:humanize-korean is differs", data["verify"]["problems"])
        rc, _ = self.physical("-Apply")
        self.assertEqual(rc, 0)
        rc, data = self.update(physical="humanize-korean")
        self.assertEqual((rc, data["status"]), (0, "current"), data)
        self.assertTrue(data["verify"]["ok"], data["verify"])
        (self.agents / "humanize-monolith.md").write_bytes(b"edited by hand")
        rc, data = self.update(physical="humanize-korean")
        self.assertEqual((rc, data["status"]), (0, "preview"), data)
        self.assertIn("companion claude-agent:humanize-monolith.md is differs", data["verify"]["problems"])

    def test_update_local_is_current_when_only_docs_changed(self):
        self.write("docs/INSTALL.md", b"# fixture\n\nnew paragraph\n")
        self.commit("docs only")
        before = self.targets()
        rc, data = self.update()
        self.assertEqual((rc, data["status"]), (0, "current"), data)
        self.assertEqual(data["junctions"]["reason"], "candidate_inputs_unchanged")
        self.assertEqual(data["junctions"]["linked_bytes_equal_main"], "8/8")
        self.assertTrue(data["verify"]["ok"], data["verify"])
        self.assertTrue(data["verify"]["codex_config"]["matches_junction"])
        self.assertEqual(self.targets(), before)

    def test_update_local_plans_physical_only_when_unlinked_skill_changed(self):
        self.write("skills-src/careful/SKILL.md", skill_md("careful", "0.2.1"))
        self.commit("careful 0.2.1")
        rc, data = self.update()
        self.assertEqual((rc, data["status"]), (0, "preview"), data)
        self.assertEqual((data["junctions"]["action"], data["junctions"]["reason"]), ("none", "linked_skills_unchanged"))
        physical = {s["skill"]: s["action"] for s in data["physical"]}
        self.assertEqual(physical, {"careful": "replace", "freeze": "none"})
        self.assertEqual(data["candidate"]["action"], "none")

    def test_update_local_default_physical_skills_install_vibe_update(self):
        self.write("skills-src/vibe-update/SKILL.md", skill_md("vibe-update", "0.1.0"))
        self.commit("vibe-update 0.1.0")
        rc, data = self.run_script("update-local.ps1", "-RepoRoot", str(self.repo), "-Ref", "HEAD", "-NoFetch",
                                   "-UserHome", str(self.home), "-CodexHome", str(self.codex),
                                   "-ReleasesDir", str(self.releases))  # No -PhysicalSkills: the defaults.
        self.assertEqual(rc, 0, data)
        physical = {s["skill"]: (s["state"], s["action"]) for s in data["physical"]}
        self.assertEqual(sorted(physical), ["ai-debate", "careful", "freeze", "guard", "humanize-korean", "unfreeze",
                                            "vibe-update"])
        self.assertEqual(physical["vibe-update"], ("missing", "replace"))

    def test_update_local_plans_build_and_low_memory_apply_changes_nothing(self):
        self.write("skills-src/vibe/SKILL.md", skill_md("vibe", "1.1.0"))
        sha = self.commit("vibe 1.1.0")
        rc, data = self.update()
        self.assertEqual((rc, data["status"]), (0, "preview"), data)
        # First (uncached) version lookup must return vibe, not the last grep hit (vibe-bot).
        self.assertEqual((data["main"]["vibe"], data["main"]["vibe_bot"]), ("1.1.0", "1.0.0"))
        self.assertEqual(data["junctions"]["action"], "update")
        self.assertEqual(data["candidate"]["action"], "build")
        self.assertRegex(data["candidate"]["tag"], r"^\d{8}-vibe-110-" + sha[:7] + "$")
        self.assertTrue(any(w.startswith("BLOCKED now: PLUGIN_PINS_REQUIRED") for w in data["would"]), data["would"])
        before, config = self.targets(), self.config.read_bytes()
        rc, data = self.update("-Apply", "-MinFreeMemoryGB", "1000000")
        self.assertEqual((rc, data["status"], data["error"]), (2, "blocked", "LOW_MEMORY"), data)
        self.assertEqual(self.targets(), before)
        self.assertEqual(self.config.read_bytes(), config)
        self.assertEqual(sorted(p.name for p in self.releases.iterdir() if p.name.endswith("-candidate")),
                         sorted([f"{OLD}-candidate", f"{NEW}-candidate"]))


    # ------------------------------------------------------------ agy (D-151)

    def agy_config(self):
        return self.home / ".gemini" / "config" / "skills.json"

    def agy_link(self, name):
        return self.home / ".gemini" / "antigravity-cli" / "skills" / name

    def test_agy_apply_links_and_lists_claude_skills_then_stays_put(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        rc, data = self.update()
        self.assertEqual((rc, data["status"]), (0, "current"), data)
        agy = data["agy"]
        self.assertEqual((agy["present"], agy["absent"], agy["config"]["state"], agy["pending"]),
                         (True, AGY, "missing", True), agy)
        self.assertEqual(len(data["would"]), len(AGY) + 1, data["would"])
        self.assertFalse(self.agy_config().exists())  # Preview writes nothing.
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["status"]), (0, "current"), data)
        agy = data["agy"]
        self.assertEqual((agy["ok"], agy["pending"], agy["config"]["state"]), (AGY, False, "ok"), agy)
        claude = self.home / ".claude" / "skills"
        for name in AGY:
            link = self.agy_link(name)
            self.assertTrue(link.is_symlink(), name)
            target = os.readlink(link).removeprefix("\\\\?\\")
            self.assertEqual(os.path.normcase(target), os.path.normcase(str(claude / name)))
            self.assertTrue((link / "SKILL.md").is_file(), name)  # symlink -> junction -> candidate
        self.assertEqual(json.loads(self.agy_config().read_text(encoding="utf-8")),
                         {"entries": [{"path": str(claude), "exclude": AGY}]})
        config = self.agy_config().read_bytes()
        self.assertFalse(config.startswith(b"\xef\xbb\xbf"))
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["pending"]), (0, False), data)
        self.assertNotIn("applied", data["agy"])
        self.assertEqual(self.agy_config().read_bytes(), config)

    def test_agy_apply_extends_the_users_config_and_keeps_the_rest(self):
        (self.home / ".gemini" / "antigravity-cli" / "skills").mkdir(parents=True)
        own = self.agy_link("simonk")
        own.mkdir()  # The user's own folder: reported, never replaced.
        self.agy_config().parent.mkdir(parents=True)
        original = {"entries": [{"path": str(self.home / ".claude" / "skills").upper(), "exclude": ["hyperframes", "vibe"]},
                                {"path": "C:\\elsewhere\\skills", "include_only": ["orca-cli"]}], "note": "keep"}
        self.agy_config().write_text(json.dumps(original), encoding="utf-8")
        rc, data = self.update("-Apply")
        self.assertEqual(rc, 0, data)
        agy = data["agy"]
        self.assertEqual((agy["other"], agy["pending"]), (["simonk"], False), agy)
        self.assertTrue(own.is_dir() and not own.is_symlink())
        doc = json.loads(self.agy_config().read_text(encoding="utf-8"))
        self.assertEqual(doc["entries"][0], {"path": original["entries"][0]["path"],
                                             "exclude": ["hyperframes", "vibe", "vibe-bot", "model-router", "simonk",
                                                         "multi-terminal-dispatcher", "qa"]})
        self.assertEqual((doc["entries"][1], doc["note"]), (original["entries"][1], "keep"))
        self.assertEqual(json.loads(Path(agy["backup"]).read_text(encoding="utf-8")), original)
        self.assertTrue(Path(agy["backup"]).is_relative_to(self.archive_root))

    def test_agy_apply_appends_after_the_users_entries_and_respects_include_only(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        others = [{"path": "C:\\elsewhere\\skills", "include_only": ["orca-cli"]}]
        self.agy_config().write_text(json.dumps({"entries": others}), encoding="utf-8")
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["config"]["state"]), (0, "ok"), data)
        claude = str(self.home / ".claude" / "skills")
        self.assertEqual(json.loads(self.agy_config().read_text(encoding="utf-8"))["entries"],
                         others + [{"path": claude, "exclude": AGY}])
        # An include_only entry for ~/.claude/skills is the user's choice: reported, never widened.
        narrowed = {"entries": [{"path": claude, "include_only": ["vibe"]}]}
        self.agy_config().write_text(json.dumps(narrowed), encoding="utf-8")
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["config"]["state"], data["agy"]["pending"]), (0, "include-only", False), data)
        self.assertEqual(json.loads(self.agy_config().read_text(encoding="utf-8")), narrowed)

    def test_agy_invalid_config_is_reported_and_left_alone(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        self.agy_config().write_bytes(b"{not json")
        before = self.targets()
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["status"]), (2, "current"), data)
        self.assertTrue(data["agy"]["error"].startswith("AGY_CONFIG_INVALID:"), data["agy"])
        self.assertEqual(self.agy_config().read_bytes(), b"{not json")
        self.assertFalse(self.agy_link("vibe").parent.exists())  # No link before the config is readable.
        self.assertEqual(self.targets(), before)

    def test_agy_include_only_from_scratch_links_only_allowed_names(self):
        # Review: links must not widen an include_only entry (agy reads the link folder separately).
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        narrowed = json.dumps({"entries": [{"path": str(self.home / ".claude" / "skills"), "include_only": ["vibe"]}]})
        self.agy_config().write_text(narrowed, encoding="utf-8")
        self.agy_link("simonk").mkdir(parents=True)  # The user's own folder: other, not an outside link.
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["config"]["state"], data["agy"]["pending"]), (0, "include-only", False), data)
        self.assertEqual((data["agy"]["ok"], data["agy"]["other"], data["agy"]["outside"]), (["vibe"], ["simonk"], []), data["agy"])
        self.assertEqual(data["agy"]["skipped"], ["vibe-bot", "model-router", "multi-terminal-dispatcher", "qa"])
        self.assertEqual(sorted(p.name for p in self.agy_link("vibe").parent.iterdir()), ["simonk", "vibe"])
        self.assertEqual(self.agy_config().read_text(encoding="utf-8"), narrowed)

    def test_agy_config_broken_after_setup_is_reported_with_all_links_present(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.assertEqual(self.update("-Apply")[0], 0)
        for broken in (b"{not json", b'[{"entries": []}]', b"\xff\xfe{}",
                       json.dumps({"entries": [{"path": "C:\\bad\u0000path"}]}).encode()):
            with self.subTest(broken=broken):
                self.agy_config().write_bytes(broken)
                rc, data = self.update()
                self.assertEqual((rc, data["agy"]["config"]["state"], data["agy"]["pending"]), (0, "invalid", True), data)
                self.assertTrue(data["would"][0].startswith("agy: fix or move"), data["would"])
                rc, data = self.update("-Apply")
                self.assertEqual((rc, data["status"]), (2, "current"), data)
                self.assertTrue(data["agy"]["error"].startswith("AGY_CONFIG_INVALID:"), data["agy"])
                self.assertEqual(self.agy_config().read_bytes(), broken)

    def test_agy_config_too_deep_to_rewrite_is_left_alone(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        deep = {}
        for _ in range(110):
            deep = {"k": deep}
        original = json.dumps({"entries": [], "meta": deep}).encode()
        self.agy_config().write_bytes(original)
        rc, data = self.update("-Apply")
        self.assertEqual(rc, 2, data)
        self.assertTrue(data["agy"]["error"].startswith("AGY_CONFIG_UNSUPPORTED:"), data["agy"])
        self.assertEqual(self.agy_config().read_bytes(), original)

    def test_agy_config_changed_while_running_is_not_overwritten(self):
        # Every config read appends a byte, as if the user saved the file in between.
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        self.agy_config().write_text(json.dumps({"entries": []}), encoding="utf-8")
        module = str(SCRIPTS / "SimonKLocalInstall.psm1").replace("'", "''")
        script = (f"$m = Import-Module '{module}' -Force -PassThru; "
                  "& $m { $script:orig = ${function:Get-SkAgyConfigPlan}; "
                  "Set-Item function:script:Get-SkAgyConfigPlan { $p = & $script:orig @args; "
                  "[IO.File]::AppendAllText($args[0], ' '); $p } }; "
                  f"try {{ Sync-SkAgy -UserHome '{self.home}' -ArchiveDir '{self.root / 'arch'}' -Apply | Out-Null; 'NO-ERROR' }} "
                  "catch { $_.Exception.Message }")
        out = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=120).stdout.strip()
        self.assertTrue(out.startswith("AGY_CONFIG_CHANGED:"), out)
        self.assertEqual(json.loads(self.agy_config().read_text(encoding="utf-8")), {"entries": []})
        self.assertFalse(self.agy_link("vibe").exists())

    def test_agy_links_outside_a_later_include_only_are_reported_not_removed(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.assertEqual(self.update("-Apply")[0], 0)
        narrowed = json.dumps({"entries": [{"path": str(self.home / ".claude" / "skills"), "include_only": ["vibe"]}]})
        self.agy_config().write_text(narrowed, encoding="utf-8")
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["ok"], data["agy"]["outside"], data["agy"]["pending"]), (0, ["vibe"], AGY[1:], False), data)
        self.assertTrue(all(self.agy_link(name).is_symlink() for name in AGY))
        self.assertEqual(self.agy_config().read_text(encoding="utf-8"), narrowed)

    def test_agy_symlinked_config_is_updated_through_the_link(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        real = self.root / "dotfiles" / "skills.json"
        real.parent.mkdir()
        real.write_text(json.dumps({"entries": []}), encoding="utf-8")
        os.symlink(real, self.agy_config())
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["pending"]), (0, False), data)
        self.assertTrue(self.agy_config().is_symlink())
        self.assertEqual(json.loads(real.read_text(encoding="utf-8")),
                         {"entries": [{"path": str(self.home / ".claude" / "skills"), "exclude": AGY}]})

    def test_agy_rewrite_shorter_than_the_original_leaves_no_tail(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        self.agy_config().write_text(json.dumps({"entries": []}, indent=60) + " " * 4000, encoding="utf-8")
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["agy"]["pending"]), (0, False), data)
        text = self.agy_config().read_text(encoding="utf-8")
        self.assertLess(len(text), 1000)
        self.assertEqual(json.loads(text)["entries"][0]["exclude"], AGY)

    def test_agy_new_config_that_appears_meanwhile_is_kept(self):
        # The plan saw no skills.json; the user's file appears before the installer publishes its own.
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        theirs = '{"entries": [], "mine": true}'
        module = str(SCRIPTS / "SimonKLocalInstall.psm1").replace("'", "''")
        script = (f"$m = Import-Module '{module}' -Force -PassThru; "
                  "& $m { $script:orig = ${function:Get-SkAgyConfigPlan}; $script:calls = 0; "
                  "Set-Item function:script:Get-SkAgyConfigPlan { $p = & $script:orig @args; $script:calls++; "
                  f"if ($script:calls -eq 2) {{ [IO.File]::WriteAllText($args[0], '{theirs}') }}; $p }} }}; "
                  f"try {{ Sync-SkAgy -UserHome '{self.home}' -ArchiveDir '{self.root / 'arch'}' -Apply | Out-Null; 'NO-ERROR' }} "
                  "catch { $_.Exception.Message }")
        out = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=120).stdout.strip()
        self.assertTrue(out.startswith("AGY_CONFIG_CHANGED:"), out)
        self.assertEqual(self.agy_config().read_text(encoding="utf-8"), theirs)
        self.assertEqual(sorted(p.name for p in self.agy_config().parent.iterdir()), ["skills.json"])  # No temp left.

    def test_agy_links_follow_an_include_only_narrowed_just_before_linking(self):
        # The second config read (the plan) narrows the list, as if the user saved it right then.
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.agy_config().parent.mkdir(parents=True)
        claude = str(self.home / ".claude" / "skills")
        self.agy_config().write_text(json.dumps({"entries": [{"path": claude, "include_only": ["vibe", "vibe-bot"]}]}),
                                     encoding="utf-8")
        narrowed = json.dumps({"entries": [{"path": claude, "include_only": ["vibe"]}]}).replace("'", "''")
        module = str(SCRIPTS / "SimonKLocalInstall.psm1").replace("'", "''")
        script = (f"$m = Import-Module '{module}' -Force -PassThru; "
                  "& $m { $script:orig = ${function:Get-SkAgyConfigPlan}; $script:calls = 0; "
                  "Set-Item function:script:Get-SkAgyConfigPlan { $p = & $script:orig @args; $script:calls++; "
                  f"if ($script:calls -eq 2) {{ [IO.File]::WriteAllText($args[0], '{narrowed}') }}; $p }} }}; "
                  f"try {{ Sync-SkAgy -UserHome '{self.home}' -ArchiveDir '{self.root / 'arch'}' -Apply | Out-Null; 'NO-ERROR' }} "
                  "catch { $_.Exception.Message }")
        out = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=120).stdout.strip()
        self.assertEqual(out, "NO-ERROR")
        self.assertEqual(sorted(p.name for p in self.agy_link("vibe").parent.iterdir()), ["vibe"])

    def test_agy_waits_when_the_current_install_fails_verification(self):
        (self.home / ".gemini" / "antigravity-cli").mkdir(parents=True)
        self.config.write_bytes(self.config.read_bytes().replace(OLD.encode(), NEW.encode()))
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["status"], data["verify"]["ok"]), (2, "current", False), data)
        self.assertEqual(data["agy"]["skipped_reason"], "install verification failed")
        self.assertFalse(self.agy_config().exists())
        self.assertFalse(self.agy_link("vibe").parent.exists())

    def test_agy_absent_changes_nothing(self):
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["status"], data["agy"]["present"], data["agy"]["pending"]),
                         (0, "current", False, False), data)
        self.assertFalse((self.home / ".gemini").exists())

    # ------------------------------------------------------------ vendor CLI update task (D-152)

    TASK = "SimonK-VendorCliUpdate-" + re.sub(r"[^\w.-]", "_", os.environ.get("USERNAME", ""))

    def cli_task(self, steps, task=None, script=True, pythonw=True):
        """Runs the task functions with Get/Register-ScheduledTask replaced; the real scheduler is never touched."""
        updater = self.home / ".claude" / "skills" / "vibe-update" / "scripts" / "vibe_update.py"
        if script:
            updater.parent.mkdir(parents=True, exist_ok=True)
            updater.write_text("# fixture\n", encoding="utf-8")
        exe = self.root / "py" / "pythonw.exe"
        if pythonw:
            exe.parent.mkdir(parents=True, exist_ok=True)
            exe.write_bytes(b"")
        module = str(SCRIPTS / "SimonKLocalInstall.psm1").replace("'", "''")
        fake = json.dumps(task).replace("'", "''") if task else ""
        home = str(self.home).replace("'", "''")
        # The fakes live in the module's own scope: a global function would lose to the ScheduledTasks module
        # once it autoloads, and the real scheduler would be written (seen 12-20). The guard stops the script
        # before any Sync call when a fake does not resolve inside the module.
        lines = [
            "$ErrorActionPreference = 'Stop'",
            f"$global:FakeTask = $(if ('{fake}') {{ '{fake}' | ConvertFrom-Json }} else {{ $null }})",
            "$global:Registered = [Collections.Generic.List[object]]::new()",
            f"$m = Import-Module '{module}' -Force -PassThru",
            "& $m {",
            "  $null = New-ScheduledTaskTrigger -AtLogOn  # autoload ScheduledTasks before the fakes shadow it",
            "  function script:Get-ScheduledTask { [CmdletBinding()] param($TaskName, $TaskPath) $global:FakeTask }",
            "  function script:Register-ScheduledTask { [CmdletBinding()] param($TaskName, $TaskPath, $Action, $Trigger,"
            " $Settings, $Principal, $Description, [switch] $Force)",
            "    $global:Registered.Add([pscustomobject]@{ name = $TaskName; path = $TaskPath; execute = $Action.Execute;"
            " arguments = $Action.Arguments; cwd = $Action.WorkingDirectory;"
            " triggers = @($Trigger | ForEach-Object { $_.CimClass.CimClassName }); delay = @($Trigger)[0].Delay;"
            " every = @($Trigger)[1].Repetition.Interval; limit = $Settings.ExecutionTimeLimit;"
            " multiple = [string] $Settings.MultipleInstances; logon = [string] $Principal.LogonType;"
            " run = [string] $Principal.RunLevel; user = $Principal.UserId })",
            "    $global:FakeTask = [pscustomobject]@{ Actions = @($Action); Triggers = @($Trigger); Settings = $Settings;"
            " Principal = $Principal; Description = $Description; State = 'Ready' } }",
            "  foreach ($n in 'Get-ScheduledTask', 'Register-ScheduledTask') {",
            "    if ((Get-Command $n).Source -ne 'SimonKLocalInstall') { throw \"FAKE_NOT_ACTIVE: $n\" } }",
            "}",
            "$out = [ordered]@{}",
        ]
        for i, apply in enumerate(steps):
            flag = " -Apply" if apply else ""
            lines.append(f"try {{ $out['s{i}'] = Sync-SkCliUpdateTask -UserHome '{home}' -ProfileDir '{home}' "
                         f"-Pythonw '{str(exe).replace(chr(39), chr(39) * 2)}'{flag} }} "
                         f"catch {{ $out['s{i}'] = @{{ error = $_.Exception.Message }} }}")
        lines.append("$out.registered = @($global:Registered.ToArray())")
        lines.append("$out | ConvertTo-Json -Depth 8 -Compress")
        path = self.root / "cli-task.ps1"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(path)], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1]), str(updater), str(exe)

    def user(self):
        domain, name = os.environ.get("USERDOMAIN"), os.environ.get("USERNAME", "")
        return f"{domain}\\{name}" if domain else name

    def test_cli_update_task_registers_hidden_update_clis_runs_once_then_stays_put(self):
        out, updater, pythonw = self.cli_task([False, True, True])
        self.assertEqual((out["s0"]["state"], out["s0"]["pending"], out["s0"]["name"]), ("missing", True, self.TASK))
        self.assertIn(f"schedule: register {self.TASK}", out["s0"]["actions"][0])
        self.assertEqual(out["s1"]["state"], "ok", out)
        self.assertEqual(out["s1"]["applied"], [f"missing -> registered {self.TASK}"])
        self.assertEqual((out["s2"]["state"], out["s2"]["pending"]), ("ok", False))
        self.assertEqual(len(out["registered"]), 1, out["registered"])  # the third run registers nothing
        task = out["registered"][0]
        self.assertEqual((task["name"], task["path"], task["user"]), (self.TASK, "\\", self.user()))
        self.assertEqual(task["execute"], pythonw)  # pythonw: no console window
        self.assertEqual(task["arguments"], f'-B "{updater}" update-clis')
        self.assertEqual(task["cwd"], str(Path(updater).parent))
        self.assertEqual(task["triggers"], ["MSFT_TaskLogonTrigger", "MSFT_TaskDailyTrigger"])
        self.assertEqual((task["delay"], task["every"], task["limit"]), ("PT10M", "PT6H", "PT2H"))
        self.assertEqual((task["multiple"], task["logon"], task["run"]), ("IgnoreNew", "Interactive", "Limited"))

    def test_cli_update_task_with_another_definition_is_replaced(self):
        mine = {"UserId": self.user()}
        old = {"Actions": [{"Execute": "python.exe", "Arguments": "old"}], "Description": "SimonK D-152 old",
               "Principal": mine, "State": "Ready"}
        out, _, _ = self.cli_task([False, True], task=old)
        self.assertEqual(out["s0"]["state"], "differs")
        self.assertIn(f"schedule: update {self.TASK}", out["s0"]["actions"][0])
        self.assertEqual((out["s1"]["state"], len(out["registered"])), ("ok", 1))

    def test_cli_update_task_with_only_the_action_right_is_repaired(self):
        # Same action and description, but one trigger and the old one-hour limit: not current.
        out, updater, pythonw = self.cli_task([False])
        spec = out["s0"]["spec"]
        partial = {"Actions": [{"Execute": pythonw, "Arguments": spec["arguments"], "WorkingDirectory": str(Path(updater).parent)}],
                   "Description": spec["description"], "Principal": {"UserId": self.user(), "LogonType": "Interactive",
                                                                     "RunLevel": "Limited"},
                   "Triggers": [{"CimClass": {"CimClassName": "MSFT_TaskLogonTrigger"}, "Delay": "PT10M"}],
                   "Settings": {"MultipleInstances": "IgnoreNew", "ExecutionTimeLimit": "PT1H"}, "State": "Ready"}
        out, _, _ = self.cli_task([False], task=partial)
        self.assertEqual(out["s0"]["state"], "differs")

    def test_cli_update_task_of_another_account_or_disabled_by_hand_is_left_alone(self):
        theirs = {"Actions": [], "Description": "x", "Principal": {"UserId": "OTHERPC\\someone-else"}, "State": "Ready"}
        out, _, _ = self.cli_task([False, True], task=theirs)
        self.assertEqual((out["s0"]["state"], out["s0"]["pending"]), ("foreign", True))
        self.assertTrue(out["s1"]["error"].startswith("CLI_UPDATE_TASK_FOREIGN:"), out)
        self.assertEqual(out["registered"], [])
        off = {"Actions": [], "Description": "x", "Principal": {"UserId": self.user()}, "State": "Disabled"}
        out, _, _ = self.cli_task([True], task=off)
        self.assertEqual((out["s0"]["state"], out["s0"]["pending"], out["registered"]), ("disabled", False, []))

    def test_cli_update_task_waits_until_vibe_update_is_installed(self):
        out, _, _ = self.cli_task([True], script=False)
        self.assertEqual((out["s0"]["state"], out["s0"]["pending"], out["registered"]), ("waiting", False, []))

    def test_cli_update_task_without_pythonw_is_an_error_not_a_skip(self):
        out, _, _ = self.cli_task([False, True], pythonw=False)
        self.assertEqual((out["s0"]["state"], out["s0"]["pending"]), ("blocked", True))
        self.assertIn("pythonw.exe not found", out["s0"]["actions"][0])
        self.assertTrue(out["s1"]["error"].startswith("CLI_UPDATE_TASK_BLOCKED:"), out)
        self.assertEqual(out["registered"], [])

    def test_cli_update_task_is_left_alone_for_a_home_that_is_not_this_account(self):
        rc, data = self.update()
        self.assertEqual((data["cli_update_task"]["state"], data["cli_update_task"]["pending"]), ("skip", False), data)
        self.assertFalse([w for w in data.get("would") or [] if w.startswith("schedule:")], data)
        rc, data = self.update("-Apply")
        self.assertEqual((rc, data["cli_update_task"]["state"]), (0, "skip"), data)

if __name__ == "__main__":
    unittest.main()
