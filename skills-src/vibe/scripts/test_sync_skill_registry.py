"""D-148 P1: skill cards, the generated registry and what the planner derives from it. Offline only."""
import contextlib
import copy
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import orchestrate
import sync_skill_registry as reg
from test_orchestrate import NOW, candidate, fixture_registry

SKILLS_ROOT = Path(__file__).resolve().parent.parent.parent
COORDINATORS = {"vibe", "simonk", "app-dev-orchestrator", "dev-orchestrator",
                "autoplan", "security-orchestrator", "phase4-game-orchestrator"}
SKILL = ("---\nname: alpha\ndescription: Use when testing the registry pin.\nallowed-tools: Read\n"
         "version: 1.0.0\n---\n\n# alpha\n\nBody line one.\n")


def run_main(*args, root=SKILLS_ROOT):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = reg.main(list(args), root=root)
    return code, out.getvalue()


def good_card(**changes):
    card = {"role": "leaf", "task_types": ["CODE_FIX"], "phase": "build", "priority": 10,
            "inputs": "A bug", "outputs": "A fix", "evidence": "The test passes", "portable": True,
            "digest": "", "visibility": "named", "source_sha256": "0" * 64}
    card.update(changes)
    return card


def swap_priority(registry, first, second):
    swapped = copy.deepcopy(registry)
    skills = swapped["skills"]
    skills[first]["priority"], skills[second]["priority"] = skills[second]["priority"], skills[first]["priority"]
    return swapped


class PackagedRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = orchestrate.load_skill_registry()
        self.table = orchestrate.load_task_fit_policy()["skill_hints"]

    def test_derived_hints_equal_the_task_fit_table_for_every_typed_task(self):
        derived = orchestrate.registry_skill_hints(self.registry)
        self.assertEqual(len(self.table), 17)  # D-149 added the IMAGE_GENERATION row.
        for task_type in orchestrate.TASK_TYPE_MAP:
            with self.subTest(task_type=task_type):
                self.assertEqual(derived.get(task_type, []), self.table.get(task_type, []))
        # The comparison can fail: swapping two priorities reorders the CODE_FIX row.
        swapped = orchestrate.registry_skill_hints(swap_priority(self.registry, "investigate", "debug"))
        self.assertNotEqual(swapped["CODE_FIX"], self.table["CODE_FIX"])

    def test_packaged_registry_passes_check(self):
        code, out = run_main("--check")
        self.assertEqual(code, 0, out)
        self.assertEqual(len([n for n, c in self.registry["skills"].items() if c["origin"] == "repo"]), 30)  # D-149: chatgpt-asset-chats.
        self.assertEqual(len([n for n, c in self.registry["skills"].items() if c["origin"] == "external"]), 5)

    def test_coordinators_come_from_recipe_cards(self):
        self.assertEqual(orchestrate.registry_coordinators(self.registry), COORDINATORS)

    def plan(self, steps, catalog, ancestors=(), **options):
        strong = candidate("strong", effective_effort="high", quality_tier=3,
                           capabilities=["reasoning", "code", "research", "vision", "writing"])
        runtime = {"candidates": [candidate(), strong], "tools": [], "observed_at": NOW}
        request = {"run_id": "registry-fixture", "steps": steps, "ancestor_skills": list(ancestors)}
        return orchestrate.make_plan(request, catalog, runtime, NOW, fixture_registry(runtime["candidates"]),
                                     **options)

    def test_read_skills_are_byte_identical_for_typed_nodes(self):
        catalog = orchestrate.skill_inventory([SKILLS_ROOT])["catalog"]
        steps = [{"id": t.lower().replace("_", "-"), "task": "Registry parity fixture", "task_type": t,
                  "skills": [], "depends_on": [], "writes": t == "CODE_CLEANUP"}
                 for t in orchestrate.TASK_TYPE_MAP]
        from_registry = self.plan(copy.deepcopy(steps), catalog)
        from_table = self.plan(copy.deepcopy(steps), catalog,
                               task_fit_policy=orchestrate.load_task_fit_policy())
        ids = [s["id"] for s in steps]
        self.assertEqual([s["id"] for s in from_registry["steps"]], ids)
        self.assertEqual([s["id"] for s in from_table["steps"]], ids)
        handoffs_read = 0
        for a, b in zip(from_registry["steps"], from_table["steps"]):
            with self.subTest(task_type=a["task_type"]):
                self.assertEqual(a["skill_hints"], b["skill_hints"])
                self.assertEqual(json.dumps(a["skill_paths"]).encode(), json.dumps(b["skill_paths"]).encode())
                self.assertEqual(a["handoff"] is None, b["handoff"] is None)
                if a["handoff"]:
                    self.assertEqual(json.dumps(a["handoff"]["read_skills"]).encode(),
                                     json.dumps(b["handoff"]["read_skills"]).encode())
                    handoffs_read += bool(a["handoff"]["read_skills"])
        self.assertGreaterEqual(handoffs_read, 10)
        # The comparison can fail: a reordered card changes the CODE_FIX handoff.
        swapped = self.plan(copy.deepcopy(steps), catalog,
                            skill_registry=swap_priority(self.registry, "investigate", "debug"))
        fix = [s for s in swapped["steps"] if s["task_type"] == "CODE_FIX"][0]
        table_fix = [s for s in from_table["steps"] if s["task_type"] == "CODE_FIX"][0]
        self.assertNotEqual(fix["handoff"]["read_skills"], table_fix["handoff"]["read_skills"])

    def coordinator_plan(self, skill, ancestors=(), **options):
        catalog = {name: {"name": name, "path": "/fixture/" + name + "/SKILL.md", "description": name}
                   for name in ("autoplan", "explain", "vibe")}
        step = {"id": "plan", "task": "Review the plan", "kind": "llm", "skills": [skill],
                "needs": ["reasoning"], "demand": "routine", "depends_on": [], "writes": False}
        return self.plan([step], catalog, ancestors, **options)["steps"][0]

    def test_autoplan_binding_reuses_the_coordinator(self):
        step = self.coordinator_plan("autoplan")
        self.assertEqual(step["errors"], [])
        self.assertTrue(step["handoff"]["reuse_coordinator"])
        self.assertFalse(self.coordinator_plan("explain")["handoff"]["reuse_coordinator"])
        leaf = copy.deepcopy(self.registry)
        leaf["skills"]["autoplan"]["role"] = "leaf"
        self.assertFalse(self.coordinator_plan("autoplan", skill_registry=leaf)["handoff"]["reuse_coordinator"])

    def test_ancestor_skills_still_yield_recursive_skill(self):
        self.assertIn("RECURSIVE_SKILL", self.coordinator_plan("autoplan", ancestors=["autoplan"])["errors"])
        self.assertIn("RECURSIVE_SKILL", self.coordinator_plan("vibe")["errors"])
        self.assertNotIn("RECURSIVE_SKILL", self.coordinator_plan("autoplan")["errors"])


def pinned(front):
    return reg.pinned_view(("---\nname: alpha\n" + front + "allowed-tools: Read\n---\n\nBody.\n").encode())


PINNED_BASE = "---\nname: alpha\nallowed-tools: Read\n---\n\nBody.\n"


class PinnedViewTests(unittest.TestCase):
    """Each fixture states the exact pinned text, so a wrong span (too short or too long) fails."""

    def test_folded_text_that_looks_like_a_key_stays_inside_its_own_value(self):
        removed = "description: >\n  Use when testing.\n  when_to_use: folded text, not a key\n"
        self.assertEqual(pinned(removed), PINNED_BASE)
        kept = "notes: >\n  Details.\n  when_to_use: belongs to notes\n"
        self.assertEqual(pinned("description: Use when testing.\n" + kept),
                         PINNED_BASE.replace("allowed-tools", kept + "allowed-tools"))

    def test_spaced_and_quoted_keys_are_unpinned(self):
        for front in ("description : >\n  Use when testing.\n  More folded text.\n",
                      '"description": "Use when testing."\n',
                      "'when_to_use' : |\n  Line one.\n  # block content, not a comment\n",
                      'description: "Use when \\"quoted\\"\n  and continued"\n',
                      "description: 'It''s\n  continued'\n",
                      "description:\n  Use when testing,\n  on the next lines.\n"):
            with self.subTest(front=front):
                self.assertEqual(pinned(front), PINNED_BASE)

    def test_adjacent_comments_stay_pinned(self):
        for value in ('description: "Use when testing."\n', "description: Use when\n  testing more.\n"):
            front = value + "  # indented comment after the value\n# top-level comment\n"
            with self.subTest(value=value):
                self.assertEqual(pinned(front), PINNED_BASE.replace(
                    "allowed-tools", "  # indented comment after the value\n# top-level comment\nallowed-tools"))
                self.assertEqual(pinned(front.replace("testing", "probing")), pinned(front))
                self.assertNotEqual(pinned(front.replace("indented comment", "edited comment")), pinned(front))


class CardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="vibe-registry-test-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "skills-src"
        self.root.mkdir()
        self.skill = self.root / "alpha" / "SKILL.md"
        self.skill.parent.mkdir()
        self.skill.write_bytes(SKILL.encode())
        self.card = self.root / "alpha" / reg.CARD_FILE
        self.card.write_bytes(reg.dump_json(good_card(source_sha256=reg.source_sha256(self.skill.read_bytes()))))
        references = self.root / "vibe" / "references"
        references.mkdir(parents=True)
        self.external = references / "external-skill-cards.json"
        self.external.write_bytes(reg.dump_json({"schema_version": 1, "cards": {}}))
        self.policy = references / "task-fit-policy.json"
        self.policy.write_bytes(reg.dump_json({"skill_hints": {"CODE_FIX": ["alpha"]}}))
        code, out = run_main(root=self.root)
        self.assertEqual(code, 0, out)

    def check(self):
        return run_main("--check", root=self.root)

    def edit_skill(self, old, new):
        self.skill.write_bytes(SKILL.replace(old, new).encode())

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "-C", str(self.root), *args], check=True, capture_output=True, timeout=60)

    def test_body_edit_stales_the_card_and_a_description_edit_does_not(self):
        self.assertEqual(self.check()[0], 0)
        self.edit_skill("testing the registry pin.", "testing the pin with a shorter description.")
        self.assertEqual(self.check()[0], 0)
        self.edit_skill("Body line one.", "Body line One.")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("stale card", out)
        self.edit_skill("allowed-tools: Read", "allowed-tools: Read, Bash")
        self.assertEqual(self.check()[0], 1)
        self.skill.write_bytes(SKILL.replace("\n", "\r\n").encode())
        self.assertEqual(self.check()[0], 0)

    def test_hand_edits_to_the_registry_or_the_hint_table_fail_check(self):
        registry = self.root / reg.REGISTRY
        original = registry.read_bytes()
        registry.write_bytes(original.replace(b'"priority": 10', b'"priority": 11'))
        self.assertEqual(self.check()[0], 1)
        registry.write_bytes(original.replace(b"\n", b"\r\n"))
        self.assertEqual(self.check()[0], 0)  # a CRLF checkout of the same registry is not drift
        registry.write_bytes(original)
        self.policy.write_bytes(reg.dump_json({"skill_hints": {"CODE_FIX": ["alpha", "beta"]}}))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("CODE_FIX", out)
        self.policy.write_bytes(reg.dump_json({"skill_hints": {"CODE_FIX": ["alpha"], "CODE_NEW": []}}))
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("CODE_NEW", out)

    def test_failed_generation_leaves_the_registry_byte_identical(self):
        registry = self.root / reg.REGISTRY
        before = registry.read_bytes()
        card = reg.read_json(self.card.read_bytes())
        self.card.write_bytes(reg.dump_json(dict(card, task_types=["CODE_NEW"])))
        code, out = run_main(root=self.root)
        self.assertEqual(code, 1)
        self.assertIn("not written", out)
        self.assertEqual(registry.read_bytes(), before)

    def test_refresh_shows_the_diff_and_only_repin_moves_the_pin(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        # A later revision that cannot be normalized must not hide the pinned one.
        self.skill.write_bytes(b"no frontmatter\n")
        self.git("commit", "-qam", "broken")
        self.edit_skill("Body line one.", "Body line One.")
        code, out = run_main("--refresh", "alpha", root=self.root)
        self.assertEqual(code, 1)
        self.assertIn("-Body line one.", out)
        self.assertIn("+Body line One.", out)
        self.assertEqual(self.check()[0], 1)
        code, out = run_main("--refresh", "alpha", "--repin", root=self.root)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(run_main("--refresh", "alpha", root=self.root)[0], 0)

    def test_validator_rejects_bad_cards(self):
        self.assertEqual(reg.validate_card("alpha", good_card()), [])
        cases = [("unknown task_type", good_card(task_types=["NOT_A_TYPE"])),
                 ("exceeds", good_card(digest="x" * 1201)),
                 ("8 lines", good_card(digest="\n".join(["rule"] * 9))),
                 ("'AskUserQuestion'", good_card(digest="Call AskUserQuestion first.")),
                 ("'Skill tool'", good_card(digest="Load it with the Skill tool.")),
                 ("'Agent('", good_card(digest="Spawn Agent(review).")),
                 ("a card has the fields", dict(good_card(), extra=1)),
                 ("a card has the fields", {k: v for k, v in good_card().items() if k != "role"}),
                 ("role must", good_card(role="boss")),
                 ("phase must", good_card(phase="later")),
                 ("portable must", good_card(portable="yes")),
                 ("evidence must", good_card(evidence="")),
                 ("source_sha256 must", good_card(source_sha256="abc"))]
        for expected, card in cases:
            with self.subTest(expected=expected):
                problems = reg.validate_card("alpha", card)
                self.assertTrue(any(expected in p for p in problems), problems)
        self.assertEqual(reg.validate_card("alpha", good_card(digest="x" * 1200)), [])
        optional = ("phase", "inputs", "outputs", "evidence", "portable")
        self.assertEqual(reg.validate_card("alpha", {k: v for k, v in good_card().items() if k not in optional}), [])
        self.assertTrue(reg.validate_card("ext", good_card(), external=True))
        self.assertEqual(reg.validate_card("ext", good_card(source_sha256=None), external=True), [])

    def test_validator_rejects_unknown_skill_names(self):
        ghost = self.root / "ghost"
        ghost.mkdir()
        (ghost / reg.CARD_FILE).write_bytes(reg.dump_json(good_card()))
        self.external.write_bytes(reg.dump_json({"schema_version": 1, "cards": {
            "Bad Name": good_card(source_sha256=None), "alpha": good_card(source_sha256=None)}}))
        _, _, problems = reg.collect(self.root)
        for expected in ("ghost: unknown skill", "'Bad Name': unknown skill name", "alpha: lives in this repo"):
            with self.subTest(expected=expected):
                self.assertTrue(any(p.startswith(expected) for p in problems), problems)
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("registry was not written", out)

    def outside_skill(self, folder):
        """A valid skill 'beta' outside skills-src whose card pin is stale, so a repin would write it."""
        folder.mkdir()
        (folder / "SKILL.md").write_bytes(SKILL.replace("name: alpha", "name: beta").encode())
        (folder / reg.CARD_FILE).write_bytes(reg.dump_json(good_card()))
        return (folder / reg.CARD_FILE).read_bytes()

    def test_refresh_accepts_only_one_skill_directory_name(self):
        before = self.outside_skill(self.base / "outside")
        for name in ("../outside", "..", "alpha/../../outside", str(self.base / "outside"), "Alpha", ""):
            with self.subTest(name=name):
                code, out = run_main("--refresh", name, "--repin", root=self.root)
                self.assertEqual(code, 2, out)
        self.assertEqual((self.base / "outside" / reg.CARD_FILE).read_bytes(), before)

    def test_a_linked_skill_directory_is_refused(self):
        target = self.base / "elsewhere"
        before = self.outside_skill(target)
        link = self.root / "beta"
        try:
            os.symlink(target, link, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("symlinks unavailable")
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        self.addCleanup(os.rmdir if os.name == "nt" else os.unlink, link)
        _, _, problems = reg.collect(self.root)
        self.assertTrue(any(p.startswith("'beta': not a skill directory") for p in problems), problems)
        self.assertEqual(run_main("--refresh", "beta", "--repin", root=self.root)[0], 2)
        self.assertEqual((target / reg.CARD_FILE).read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
