#!/usr/bin/env python3
"""Build references/skill-registry.json from the skill cards (D-148 P1).

The cards are the source: skills-src/<name>/vibe.json for a skill in this repo and
references/external-skill-cards.json for a skill installed from elsewhere. The registry is
derived, so edit the cards and rerun this script. See references/skill-registry.md.
"""
import argparse
import difflib
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

# Plain Python entrypoints must not add unreceipted bytecode to a bundle.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import orchestrate  # noqa: E402

SKILLS_ROOT = HERE.parent.parent
GENERATOR = "skills-src/vibe/scripts/sync_skill_registry.py"
CARD_FILE = "vibe.json"
EXTERNAL = Path("vibe", "references", "external-skill-cards.json")
REGISTRY = Path("vibe", "references", "skill-registry.json")
POLICY = Path("vibe", "references", "task-fit-policy.json")
FIELDS = ("role", "task_types", "phase", "priority", "inputs", "outputs", "evidence",
          "portable", "digest", "visibility", "source_sha256")
REQUIRED_FIELDS = ("role", "task_types", "priority", "digest", "visibility", "source_sha256")
ROLES = ("leaf", "guard", "pipeline", "recipe")
PHASES = ("intake", "plan", "build", "review", "qa", "ship", "report")
VISIBILITY = ("entry", "named", "vibe-only")
SHORT_MAX_CHARS = 200
DIGEST_MAX_CHARS = 1200
DIGEST_MAX_LINES = 8
CLAUDE_ONLY_TERMS = ("AskUserQuestion", "Skill tool", "Agent(")
# A description-only edit must not stale a card; any other frontmatter or body edit must.
UNPINNED_KEY = re.compile(r"""(?P<q>["']?)(?:description|when_to_use)(?P=q)[ \t]*:(?=[ \t]|$)""")
SKILL_DIR = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _scalar_end(lines, j, block):
    """Index after the last line of the block (or plain multi-line) scalar whose lines start at j.

    A block scalar keeps the indentation of its first line and may hold '#'; a plain scalar
    continues on any indented line and ends at a comment line."""
    end, indent = j, None
    for k in range(j, len(lines)):
        line = lines[k]
        if not line.strip():
            continue
        depth = len(line) - len(line.lstrip(" \t"))
        if indent is None:
            indent = depth if block else 1
        if depth == 0 or depth < indent or (not block and line.lstrip().startswith("#")):
            break
        end = k + 1
    return end


def _quoted_end(lines, i, text):
    """Index after the line holding the closing quote of the scalar that opens at text[0] on lines[i]."""
    quote, line, k = text[0], text, 1
    while True:
        while k < len(line):
            if quote == '"' and line[k] == "\\":
                k += 2
            elif line[k] == quote and quote == "'" and line[k + 1:k + 2] == "'":
                k += 2
            elif line[k] == quote:
                return i + 1
            else:
                k += 1
        i += 1
        if i >= len(lines):
            raise ValueError("SKILL.md frontmatter has an unterminated quoted value")
        line, k = lines[i], 0


def _value_end(lines, i, after_colon):
    """Index after the source span of the top-level value whose key is on lines[i]."""
    text = after_colon.lstrip(" \t")
    if text[:1] in ("|", ">"):
        return _scalar_end(lines, i + 1, block=True)
    if text[:1] in ('"', "'"):
        return _quoted_end(lines, i, text)
    if text and not text.startswith("#"):
        return _scalar_end(lines, i + 1, block=False)
    first = next((k for k in range(i + 1, len(lines)) if lines[k].strip()), None)
    if first is None or lines[first][0] not in " \t" or lines[first].lstrip().startswith("#"):
        return i + 1
    nested = lines[first].lstrip(" \t")
    if nested[:1] in ('"', "'"):
        return _quoted_end(lines, first, nested)
    return _scalar_end(lines, first, block=False)


def pinned_view(raw):
    """The SKILL.md text a card pins: LF line endings, without the source spans of the top-level
    description and when_to_use entries. Every other byte of the file is kept."""
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("SKILL.md has no frontmatter")
    end = lines.index("---", 1)
    front, kept, i = lines[1:end], [], 0
    while i < len(front):
        match = UNPINNED_KEY.match(front[i])
        if match:
            i = _value_end(front, i, front[i][match.end():])
        else:
            kept.append(front[i])
            i += 1
    return "\n".join(lines[:1] + kept + lines[end:])


def source_sha256(raw):
    return hashlib.sha256(pinned_view(raw).encode("utf-8")).hexdigest()


def file_sha256(raw):
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def read_json(raw):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key " + repr(key))
            result[key] = value
        return result
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)


def dump_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def validate_card(name, card, external=False):
    """Problems with one card; an empty list means the card is valid. Fields outside
    REQUIRED_FIELDS are optional and checked only when present."""
    if (not isinstance(card, dict) or not set(REQUIRED_FIELDS) <= set(card)
            or not set(card) <= set(FIELDS)):
        return [name + ": a card has the fields " + ", ".join(REQUIRED_FIELDS) + " and may add "
                + ", ".join(f for f in FIELDS if f not in REQUIRED_FIELDS)]
    problems = []

    def one_of(field, allowed):
        if not isinstance(card[field], str) or card[field] not in allowed:
            problems.append(name + ": " + field + " must be one of " + ", ".join(allowed))

    one_of("role", ROLES)
    one_of("visibility", VISIBILITY)
    if "phase" in card:
        one_of("phase", PHASES)
    types = card["task_types"]
    if not isinstance(types, list) or any(not isinstance(t, str) or t not in orchestrate.TASK_TYPE_MAP
                                          for t in types):
        problems.append(name + ": unknown task_type in " + repr(types))
    elif len(set(types)) != len(types):
        problems.append(name + ": task_types repeat")
    if type(card["priority"]) is not int or not 0 <= card["priority"] <= 999:
        problems.append(name + ": priority must be an integer from 0 to 999")
    for field in ("inputs", "outputs", "evidence"):
        value = card.get(field)
        if field in card and (not isinstance(value, str) or not value.strip() or "\n" in value
                              or len(value) > SHORT_MAX_CHARS):
            problems.append(name + ": " + field + " must be one line of 1 to " + str(SHORT_MAX_CHARS) + " characters")
    if "portable" in card and type(card["portable"]) is not bool:
        problems.append(name + ": portable must be true or false")
    digest = card["digest"]
    if not isinstance(digest, str):
        problems.append(name + ": digest must be a string")
    else:
        if len(digest) > DIGEST_MAX_CHARS or len(digest.splitlines()) > DIGEST_MAX_LINES:
            problems.append(name + ": digest exceeds " + str(DIGEST_MAX_LINES) + " lines or "
                            + str(DIGEST_MAX_CHARS) + " characters")
        problems += [name + ": digest names the Claude-only term " + repr(term)
                     for term in CLAUDE_ONLY_TERMS if term in digest]
    pin = card["source_sha256"]
    if external and pin is not None:
        problems.append(name + ": an external card has source_sha256 null (its SKILL.md is not in this repo)")
    if not external and not (isinstance(pin, str) and SHA256.match(pin)):
        problems.append(name + ": source_sha256 must be 64 lowercase hex characters")
    return problems


def skill_name(path):
    try:
        return orchestrate._skill_metadata(path.read_bytes())["name"]
    except (OSError, ValueError, UnicodeError):
        return None


def skill_file(root, name, filename):
    """root/name/filename when name is one skill directory and no link redirects the resolved path."""
    if not isinstance(name, str) or not SKILL_DIR.fullmatch(name):
        return None
    path = Path(root).resolve() / name / filename
    return path if path.resolve() == path else None


def card_fields(card, origin):
    return dict({field: card[field] for field in FIELDS if field in card}, origin=origin)


def collect(root):
    """(cards by name, source file hashes, problems) for one skills root."""
    cards, sources, problems = {}, {}, []
    for found_path in sorted(root.glob("*/" + CARD_FILE)):
        name = found_path.parent.name
        path, skill = skill_file(root, name, CARD_FILE), skill_file(root, name, "SKILL.md")
        if path is None or skill is None:
            problems.append(repr(name) + ": not a skill directory inside skills-src (bad name or a link)")
            continue
        raw = path.read_bytes()
        sources[name + "/" + CARD_FILE] = file_sha256(raw)
        if skill_name(skill) != name:
            problems.append(name + ": unknown skill (no SKILL.md named " + repr(name) + " beside the card)")
            continue
        try:
            card = read_json(raw)
            found = validate_card(name, card)
            if not found and card["source_sha256"] != source_sha256(skill.read_bytes()):
                found.append(name + ": stale card, SKILL.md changed since its pin; run --refresh " + name)
        except ValueError as exc:
            found = [name + ": " + str(exc)]
        problems += found
        if not found:
            cards[name] = card_fields(card, "repo")
    external = root / EXTERNAL
    raw = external.read_bytes()
    sources[EXTERNAL.as_posix()] = file_sha256(raw)
    try:
        data = read_json(raw)
    except ValueError as exc:
        return {}, sources, problems + [EXTERNAL.as_posix() + ": " + str(exc)]
    if not isinstance(data, dict) or set(data) != {"schema_version", "cards"} or data["schema_version"] != 1 \
            or not isinstance(data["cards"], dict):
        return {}, sources, problems + [EXTERNAL.as_posix() + ": expected {schema_version: 1, cards: {...}}"]
    for name, card in data["cards"].items():
        if not orchestrate.SKILL_HINT_NAME.fullmatch(name):
            problems.append(repr(name) + ": unknown skill name")
            continue
        if (root / name / "SKILL.md").is_file():
            problems.append(name + ": lives in this repo, so its card belongs in " + name + "/" + CARD_FILE)
            continue
        found = validate_card(name, card, external=True)
        problems += found
        if not found:
            cards[name] = card_fields(card, "external")
    return dict(sorted(cards.items())), sources, problems


def build(root):
    cards, sources, problems = collect(root)
    return {"schema_version": 1, "generated_by": GENERATOR, "sources": sources, "skills": cards}, problems


def hint_drift(registry, root):
    """Task types whose skill_hints row in task-fit-policy.json differs from the cards (lock until P5)."""
    table = read_json((root / POLICY).read_bytes()).get("skill_hints", {})
    derived = orchestrate.registry_skill_hints(registry)
    return sorted(t for t in set(table) | set(derived)
                  if t not in table or t not in derived or table[t] != derived[t])


def sync(root, check):
    """Validate, check skill_hints parity, then write; a failed run leaves the registry untouched."""
    registry, problems = build(root)
    for problem in problems:
        print(problem)
    if problems:
        print("FAIL: fix the cards above; the registry was not written")
        return 1
    drift = hint_drift(registry, root)
    if drift:
        print("FAIL: task-fit-policy.json skill_hints differ from the cards for " + ", ".join(drift)
              + "; change the cards' task_types or priority, not the table. The registry was not written")
        return 1
    path, fresh = root / REGISTRY, dump_json(registry)
    if (path.read_bytes().replace(b"\r\n", b"\n") if path.is_file() else None) != fresh:
        if check:
            print("FAIL: " + REGISTRY.as_posix() + " differs from the cards; run sync_skill_registry.py")
            return 1
        path.write_bytes(fresh)
        print("Rewrote " + REGISTRY.as_posix() + " from " + str(len(registry["skills"])) + " cards")
    print("OK: " + str(len(registry["skills"])) + " cards, registry and skill_hints in sync")
    return 0


def pinned_text(skill, pin):
    """The pinned SKILL.md view from the file's Git history, or None when no revision matches the pin."""
    try:
        log = subprocess.run(["git", "log", "--format=%H", "--", skill.name],
                             cwd=skill.parent, capture_output=True, check=True, timeout=60)
        commits = log.stdout.decode("ascii").split()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    for commit in commits:
        try:
            shown = subprocess.run(["git", "show", commit + ":./" + skill.name], cwd=skill.parent,
                                   capture_output=True, timeout=60)
            if shown.returncode == 0 and source_sha256(shown.stdout) == pin:
                return pinned_view(shown.stdout)
        except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
            continue
    return None


def refresh(root, name, repin):
    """Show what changed since the pin; only --repin moves the pin (the anti rubber-stamp gate)."""
    card_path, skill = skill_file(root, name, CARD_FILE), skill_file(root, name, "SKILL.md")
    if card_path is None or skill is None:
        print(repr(name) + ": not a skill directory inside skills-src (give one directory name, no links)")
        return 2
    if not card_path.is_file() or not skill.is_file():
        print(name + ": no repo card; external cards have no pin")
        return 2
    card = read_json(card_path.read_bytes())
    current = pinned_view(skill.read_bytes())
    current_sha = hashlib.sha256(current.encode("utf-8")).hexdigest()
    if card.get("source_sha256") == current_sha:
        print(name + ": SKILL.md matches its pin; nothing to review")
        return 0
    before = pinned_text(skill, card.get("source_sha256"))
    if before is None:
        print(name + ": no Git revision matches the pinned hash; review the whole SKILL.md before re-pinning")
    else:
        sys.stdout.writelines(difflib.unified_diff(before.splitlines(True), current.splitlines(True),
                                                   "pinned " + str(card.get("source_sha256"))[:12],
                                                   "current " + current_sha[:12]))
        print()
    if not repin:
        print("Review the change above and update the card if it changes what the card says; "
              "then rerun with --refresh " + name + " --repin")
        return 1
    card["source_sha256"] = current_sha
    card_path.write_bytes(dump_json(card))
    print(name + ": pinned " + current_sha[:12])
    return sync(root, check=False)


def main(argv=None, root=SKILLS_ROOT):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Build the /vibe skill registry from the skill cards (D-148).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="only compare; exit 1 on an invalid or stale card, registry drift or skill_hints drift")
    mode.add_argument("--refresh", metavar="NAME", help="show what changed in NAME's SKILL.md since its pin")
    parser.add_argument("--repin", action="store_true", help="with --refresh: pin the current SKILL.md")
    args = parser.parse_args(argv)
    if args.repin and args.refresh is None:
        parser.error("--repin needs --refresh NAME")
    root = Path(root)
    if args.refresh is not None:
        return refresh(root, args.refresh, args.repin)
    return sync(root, args.check)


if __name__ == "__main__":
    raise SystemExit(main())
