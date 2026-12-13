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
ROLES = ("leaf", "guard", "pipeline", "recipe")
PHASES = ("intake", "plan", "build", "review", "qa", "ship", "report")
VISIBILITY = ("entry", "named", "vibe-only")
SHORT_MAX_CHARS = 200
DIGEST_MAX_CHARS = 1200
DIGEST_MAX_LINES = 8
CLAUDE_ONLY_TERMS = ("AskUserQuestion", "Skill tool", "Agent(")
# A description-only edit must not stale a card; any other frontmatter or body edit must.
UNPINNED_KEYS = ("description", "when_to_use")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
GIT_HISTORY_LIMIT = 200


def pinned_view(raw):
    """The SKILL.md text a card pins: LF line endings, without the description and when_to_use keys."""
    lines = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("SKILL.md has no frontmatter")
    end = lines.index("---", 1)
    kept, skipping = [], False
    for line in lines[1:end]:
        if skipping and (not line or line[0] in " \t"):
            continue
        skipping = any(line.startswith(key + ":") for key in UNPINNED_KEYS)
        if not skipping:
            kept.append(line)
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
    """Problems with one card; an empty list means the card is valid."""
    if not isinstance(card, dict) or set(card) != set(FIELDS):
        return [name + ": a card has exactly the fields " + ", ".join(FIELDS)]
    problems = []

    def one_of(field, allowed):
        if not isinstance(card[field], str) or card[field] not in allowed:
            problems.append(name + ": " + field + " must be one of " + ", ".join(allowed))

    one_of("role", ROLES)
    one_of("phase", PHASES)
    one_of("visibility", VISIBILITY)
    types = card["task_types"]
    if not isinstance(types, list) or any(not isinstance(t, str) or t not in orchestrate.TASK_TYPE_MAP
                                          for t in types):
        problems.append(name + ": unknown task_type in " + repr(types))
    elif len(set(types)) != len(types):
        problems.append(name + ": task_types repeat")
    if type(card["priority"]) is not int or not 0 <= card["priority"] <= 999:
        problems.append(name + ": priority must be an integer from 0 to 999")
    for field in ("inputs", "outputs", "evidence"):
        value = card[field]
        if not isinstance(value, str) or not value.strip() or "\n" in value or len(value) > SHORT_MAX_CHARS:
            problems.append(name + ": " + field + " must be one line of 1 to " + str(SHORT_MAX_CHARS) + " characters")
    if type(card["portable"]) is not bool:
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


def collect(root):
    """(cards by name, source file hashes, problems) for one skills root."""
    cards, sources, problems = {}, {}, []
    for path in sorted(root.glob("*/" + CARD_FILE)):
        name, raw = path.parent.name, path.read_bytes()
        sources[path.relative_to(root).as_posix()] = file_sha256(raw)
        skill = path.parent / "SKILL.md"
        if skill_name(skill) != name:
            problems.append(name + ": unknown skill (no SKILL.md named " + repr(name) + " beside the card)")
            continue
        try:
            card = read_json(raw)
        except ValueError as exc:
            problems.append(name + ": " + str(exc))
            continue
        found = validate_card(name, card)
        if not found and card["source_sha256"] != source_sha256(skill.read_bytes()):
            found.append(name + ": stale card, SKILL.md changed since its pin; run --refresh " + name)
        problems += found
        if not found:
            cards[name] = dict({field: card[field] for field in FIELDS}, origin="repo")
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
            cards[name] = dict({field: card[field] for field in FIELDS}, origin="external")
    return dict(sorted(cards.items())), sources, problems


def build(root):
    cards, sources, problems = collect(root)
    return {"schema_version": 1, "generated_by": GENERATOR, "sources": sources, "skills": cards}, problems


def hint_drift(registry, root):
    """Task types whose skill_hints row in task-fit-policy.json differs from the cards (lock until P5)."""
    table = read_json((root / POLICY).read_bytes()).get("skill_hints", {})
    derived = orchestrate.registry_skill_hints(registry)
    return sorted(t for t in set(table) | set(derived) if table.get(t, []) != derived.get(t, []))


def sync(root, check):
    registry, problems = build(root)
    for problem in problems:
        print(problem)
    if problems:
        print("FAIL: fix the cards above; the registry was not written")
        return 1
    status, path, fresh = 0, root / REGISTRY, dump_json(registry)
    if (path.read_bytes() if path.is_file() else None) != fresh:
        if check:
            print("FAIL: " + REGISTRY.as_posix() + " differs from the cards; run sync_skill_registry.py")
            status = 1
        else:
            path.write_bytes(fresh)
            print("Rewrote " + REGISTRY.as_posix() + " from " + str(len(registry["skills"])) + " cards")
    drift = hint_drift(registry, root)
    if drift:
        print("FAIL: task-fit-policy.json skill_hints differ from the cards for " + ", ".join(drift)
              + "; change the cards' task_types or priority, not the table")
        status = 1
    if status == 0:
        print("OK: " + str(len(registry["skills"])) + " cards, registry and skill_hints in sync")
    return status


def pinned_text(skill, pin):
    """The pinned SKILL.md view from Git history, or None when no recent commit matches the pin."""
    try:
        log = subprocess.run(["git", "log", "--format=%H", "-n", str(GIT_HISTORY_LIMIT), "--", skill.name],
                             cwd=skill.parent, capture_output=True, check=True, timeout=60)
        for commit in log.stdout.decode("ascii").split():
            shown = subprocess.run(["git", "show", commit + ":./" + skill.name], cwd=skill.parent,
                                   capture_output=True, timeout=60)
            if shown.returncode == 0 and source_sha256(shown.stdout) == pin:
                return pinned_view(shown.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
        pass
    return None


def refresh(root, name, repin):
    """Show what changed since the pin; only --repin moves the pin (the anti rubber-stamp gate)."""
    card_path, skill = root / name / CARD_FILE, root / name / "SKILL.md"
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
    if args.repin and not args.refresh:
        parser.error("--repin needs --refresh NAME")
    root = Path(root)
    if args.refresh:
        return refresh(root, args.refresh, args.repin)
    return sync(root, args.check)


if __name__ == "__main__":
    raise SystemExit(main())
