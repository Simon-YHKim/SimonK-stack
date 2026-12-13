"""Static check (hub D-145): skills that fetch web pages reopen blocked ones with insane-search.

A skill whose body tells the agent to fetch pages (WebFetch, r.jina.ai or `defuddle parse`), and the
skills that gather design or motion references from live sites, must name the `insane-search` skill,
so a 403, challenge page or empty shell is reopened instead of dropped. Frontmatter-only tool lists
are left to the gptaku-core session hook and CLAUDE.md section 21.
"""
import re
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "skills-src"
FETCH = re.compile(r"WebFetch|r\.jina\.ai|defuddle parse")
# They open live sites without naming a fetch tool in the body.
REFERENCE_SKILLS = ("design-consultation", "scrape", "simon-design-first", "simon-motion-reference",
                    "simon-research")


def body(text):
    """SKILL.md without its YAML frontmatter."""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def missing_fallback(root):
    missing = []
    for path in sorted(root.glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        name = path.parent.name
        if (FETCH.search(body(text)) or name in REFERENCE_SKILLS) and "insane-search" not in text:
            missing.append(name)
    return missing


class BlockedPageFallbackTests(unittest.TestCase):
    def test_every_fetching_skill_names_insane_search(self):
        self.assertEqual(missing_fallback(SRC), [])
        for name in REFERENCE_SKILLS:
            self.assertTrue((SRC / name / "SKILL.md").is_file(), name)

    def test_the_check_flags_a_new_fetching_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, text in {
                "fetcher": "---\nname: fetcher\n---\nUse WebFetch on each source.\n",
                "tool-list-only": "---\nname: tool-list-only\nallowed-tools:\n  - WebFetch\n---\nPlan.\n",
                "covered": "---\nname: covered\n---\nUse WebFetch; blocked pages go to insane-search.\n",
            }.items():
                (root / name).mkdir()
                (root / name / "SKILL.md").write_text(text, encoding="utf-8")
            self.assertEqual(missing_fallback(root), ["fetcher"])


if __name__ == "__main__":
    unittest.main()
