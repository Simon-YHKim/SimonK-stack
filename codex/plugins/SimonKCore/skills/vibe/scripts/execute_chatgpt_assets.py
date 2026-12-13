#!/usr/bin/env python3
"""Run the ChatGPT web image lane (hub D-149) for a planned IMAGE_GENERATION node.

The bound chatgpt-asset-chats skill opens visible ChatGPT tabs, at most five at a time, and checks
GPT-6 Pro before every send. Simon revises, approves and downloads in those tabs. This runner sends
nothing itself, never retries and never falls back to Codex image_gen or a paid API. An open tab or
a sent sample is not a finished asset: an area is final only after `confirm` records the files Simon
approved and downloaded for that chat, and the node is complete only when every area the run started
with is final.

    python execute_chatgpt_assets.py check   --plan plan.json --node art --brief C:/work/assets.json
    python execute_chatgpt_assets.py run     --plan plan.json --node art --brief C:/work/assets.json --submit
    python execute_chatgpt_assets.py status  --plan plan.json --node art --brief C:/work/assets.json
    python execute_chatgpt_assets.py confirm --plan plan.json --node art --brief C:/work/assets.json \
        --area 배경 --file bg.png

The plan pins SKILL.md, scripts/open_chats.py and scripts/pro_model.py by SHA-256. Every command checks
those bytes against the digest-checked plan (never against the status file). No command runs skill code
in this process: `run` starts the launcher in a separate interpreter that loads the same pinned bytes,
with no script or working folder on its import path, and the others read the brief and the journal
themselves. `run` stays alive while the browser is open; start it in the background.
`confirm --file` takes paths inside `<brief stem>-images/` (relative paths are read from that folder).

Exit codes: 0 ok, 2 usage or plan problem, 3 refused, 4 the launcher or a state write failed.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.dont_write_bytecode = True
import orchestrate
import run_state

# The launcher's journal statuses (open_chats.py) and what each means for Simon's review.
STATE_BY_JOURNAL = {"draft": "draft_open", "submit-clicked": "waiting_review",
                    "check-chat-before-retry": "uncertain_check_chat"}
SENT = ("submit-clicked", "check-chat-before-retry")
LAUNCHER, HELPER = orchestrate.CHATGPT_WEB_CODE
LOCK_WAIT_SECONDS = 10
HEX64 = re.compile(r"[0-9a-f]{64}")
# Run in a separate interpreter (-B -E -P: no bytecode, no PYTHON* variables, no script or working
# folder on sys.path). It loads the helper and the launcher from bytes it checks against the plan's
# hashes itself, so a file swapped after the runner's own check is not executed either.
BOOTSTRAP = """
import hashlib, sys, types
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass
def load(name, path, digest):
    with open(path, "rb") as source:
        data = source.read()
    if hashlib.sha256(data).hexdigest() != digest:
        sys.exit("IMAGE_WEB_SKILL_CHANGED: " + path)
    module = types.ModuleType(name)
    module.__file__ = path
    if name != "__main__":
        sys.modules[name] = module
    exec(compile(data, path, "exec"), module.__dict__)
launcher, launcher_sha, helper, helper_sha = sys.argv[1:5]
sys.argv = [launcher] + sys.argv[5:]
load("pro_model", helper, helper_sha)
load("__main__", launcher, launcher_sha)
"""


class Refused(Exception):
    def __init__(self, code, exit_code=3, detail=None):
        super().__init__(code)
        self.code, self.exit_code, self.detail = code, exit_code, detail


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def emit(value):
    print(json.dumps(value, ensure_ascii=False, sort_keys=True), flush=True)


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def brief_paths(brief):
    """The files the launcher derives from the brief path, plus this runner's status and lock files."""
    brief = Path(brief).resolve()
    return {"brief": brief, "journal": brief.with_name(brief.name + ".chats.json"),
            "status": brief.with_name(brief.name + ".vibe.json"),
            "lock": brief.with_name(brief.name + ".vibe.lock"),
            "images": brief.parent / (brief.stem + "-images")}


def write_atomic(path, data):
    """Replace path through a temporary file created exclusively beside it (O_EXCL, unique name), so a
    link planted at a predictable temporary name is never followed. Swapping the folder itself between
    checks needs write access to Simon's files: the trust model of bound_skill below."""
    descriptor, scratch = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(scratch, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(scratch)
        raise


def write_json(path, value):
    try:
        write_atomic(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    except OSError as exc:
        raise Refused("IMAGE_WEB_STATE_WRITE_FAILED", 4, f"{path.name}: {type(exc).__name__}") from None


@contextlib.contextmanager
def status_lock(paths):
    """One writer of the status file at a time (`run`, `confirm`); a lock left behind names its file."""
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    while True:
        try:
            descriptor = os.open(paths["lock"], os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise Refused("IMAGE_WEB_STATUS_LOCKED", detail=str(paths["lock"]) + " exists; delete it only "
                              "when no other command for this brief is running") from None
            time.sleep(.05)
        except OSError as exc:
            raise Refused("IMAGE_WEB_STATE_WRITE_FAILED", 4, f"{paths['lock'].name}: {type(exc).__name__}") from None
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(str(os.getpid()))
    except OSError as exc:
        with contextlib.suppress(OSError):
            os.close(descriptor)  # Still open only when fdopen itself failed.
        with contextlib.suppress(OSError):
            os.unlink(paths["lock"])
        raise Refused("IMAGE_WEB_STATE_WRITE_FAILED", 4, f"{paths['lock'].name}: {type(exc).__name__}") from None
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.unlink(paths["lock"])


def inside(path, folder):
    return path == folder or path.is_relative_to(folder)


def images_root(paths):
    """`<brief stem>-images` next to the brief; refused when it is a link or junction to another place."""
    images = paths["images"]
    isjunction = getattr(os.path, "isjunction", lambda _: False)  # Python 3.12+; realpath catches it too.
    if os.path.lexists(images) and (images.is_symlink() or isjunction(images) or os.path.normcase(
            os.path.realpath(images)) != os.path.normcase(str(images))):
        raise Refused("IMAGE_WEB_IMAGES_REDIRECTED", detail=str(images))
    return images


def bound_skill(skill):
    """The skill the plan pinned (D-149): SKILL.md, the launcher and its helper, byte for byte.

    Trust model (D-149 review, kept by decision): the pin comes from the plan the planner made from the
    installed skill's catalog hash; these bytes are hashed again here, and the bootstrap hashes them
    once more before they run. Forging a matching plan needs write access to Simon's files, and with
    that access the skill itself could be edited; D-121's executor trusts its plan the same way. The
    hashes are only checked here: no skill code runs in this process."""
    files = skill.get("files") if isinstance(skill, dict) else None
    if (not isinstance(skill, dict) or skill.get("name") != orchestrate.CHATGPT_ASSET_SKILL
            or not isinstance(skill.get("path"), str) or not isinstance(skill.get("sha256"), str)
            or not isinstance(files, dict) or sorted(files) != sorted(orchestrate.CHATGPT_WEB_CODE)
            or not all(isinstance(v, str) and HEX64.fullmatch(v) for v in files.values())):
        raise Refused("IMAGE_WEB_ROUTE_REQUIRED", 2)
    skill_md = Path(skill["path"])
    if skill_md.name != "SKILL.md" or not skill_md.is_file():
        raise Refused("IMAGE_WEB_SKILL_NOT_FOUND")
    if file_sha256(skill_md) != skill["sha256"]:
        raise Refused("IMAGE_WEB_SKILL_CHANGED", detail="SKILL.md")
    root = skill_md.resolve().parent
    code = {}
    for relpath in orchestrate.CHATGPT_WEB_CODE:
        path = (root / relpath).resolve()
        if not inside(path, root):
            raise Refused("IMAGE_WEB_LAUNCHER_OUTSIDE_SKILL", detail=relpath)
        if not path.is_file():
            raise Refused("IMAGE_WEB_LAUNCHER_MISSING", detail=relpath)
        if file_sha256(path) != files[relpath]:
            raise Refused("IMAGE_WEB_SKILL_CHANGED", detail=relpath)
        code[relpath] = path
    return {"skill_md": skill_md.resolve(), "code": code, "files": dict(files)}


def words(value):
    return isinstance(value, str) and bool(value.strip())


def brief_prompts(path):
    """Each area's first message, built exactly as open_chats.read_brief builds it (a test holds the two
    equal), so the runner reads a brief without running skill code."""
    if not path.is_file():
        raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, "brief not found")
    try:
        brief = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, str(exc)) from None
    areas = brief.get("areas") if isinstance(brief, dict) else None
    if (not isinstance(brief, dict) or not isinstance(brief.get("style", ""), str)
            or not isinstance(areas, list) or not areas):
        raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, "a JSON object with a string style and at least one area")
    prompts = {}
    for area in areas:
        if not isinstance(area, dict) or not all(words(area.get(k)) for k in ("name", "sample")):
            raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, "every area needs a name and a sample")
        name = area["name"].strip()
        finals = area.get("finals", [])
        if name in prompts or not isinstance(finals, list) or not all(map(words, finals)):
            raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, name + ": unique name, finals a list of strings")
        lines = [f"에셋 영역: {name}", brief.get("style", "").strip(), area["sample"].strip(),
                 "지금은 대표 시안 이미지 한 장만 생성해 줘. 수정 의견은 이 채팅에서 줄게."]
        if finals:
            lines += ["내가 이 시안을 명시적으로 승인한 뒤 만들 최종 에셋:",
                      *(f"- {item.strip()}" for item in finals),
                      "승인 전에는 위 목록을 생성하지 말아 줘. 승인 후 같은 시안을 기준으로 각 변형을 별도 이미지로 만들어 줘."]
        prompts[name] = "\n".join(line for line in lines if line)
    return prompts


def prompt_digest(prompt):
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def read_journal(path):
    """The launcher's journal: {area: {"digest", "status"}}; missing means nothing was opened."""
    try:
        entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, ValueError) as exc:
        raise Refused("IMAGE_WEB_JOURNAL_INVALID", detail=str(exc)) from None
    if not isinstance(entries, dict) or not all(isinstance(e, dict) for e in entries.values()):
        raise Refused("IMAGE_WEB_JOURNAL_INVALID")
    return entries


def planned_node(plan_path, node_id, fresh):
    try:
        plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused("IMAGE_WEB_PLAN_UNREADABLE", 2, str(exc)) from None
    if not isinstance(plan, dict):
        raise Refused("IMAGE_WEB_PLAN_UNREADABLE", 2)
    if fresh:
        try:
            run_state.validate_plan(plan, utc_now())
        except run_state.StateError as exc:
            raise Refused("IMAGE_WEB_" + exc.code, 2) from None
    elif plan.get("plan_digest") != orchestrate.digest({k: v for k, v in plan.items() if k != "plan_digest"}):
        raise Refused("IMAGE_WEB_PLAN_CHANGED", 2)
    node = next((s for s in plan.get("steps", []) if isinstance(s, dict) and s.get("id") == node_id), None)
    route = (node or {}).get("route") or {}
    handoff = (node or {}).get("handoff") or {}
    if (node is None or node.get("kind") != "image" or node.get("errors")
            or route.get("transport") != orchestrate.CHATGPT_WEB_TRANSPORT
            or (route.get("billing") or {}).get("api_fallback_disabled") is not True
            or handoff.get("kind") != orchestrate.CHATGPT_WEB_TRANSPORT
            or handoff.get("completion") != "user-confirmed" or handoff.get("auto_fallback") is not None):
        raise Refused("IMAGE_WEB_ROUTE_REQUIRED", 2)
    return plan, node


def prepare(args, fresh, pending=True):
    plan, node = planned_node(args.plan, args.node, fresh)
    skill = bound_skill(node["handoff"].get("skill"))
    paths = brief_paths(args.brief)
    prompts = brief_prompts(paths["brief"])
    entries = read_journal(paths["journal"])
    ctx = {"plan": plan, "node": node, "skill": skill, "paths": paths, "prompts": prompts, "entries": entries}
    if pending:
        ctx["pending"] = []
        for name, prompt in prompts.items():
            if name not in entries:
                ctx["pending"].append(name)
            elif entries[name].get("digest") != prompt_digest(prompt):
                # An opened area's prompt changed; revisions belong in its own chat.
                raise Refused("IMAGE_WEB_BRIEF_CHANGED", detail=name)
    ctx["limit"] = min(orchestrate.MAX_WEB_TABS, node["handoff"].get("max_tabs", orchestrate.MAX_WEB_TABS))
    return ctx


def check(args):
    ctx = prepare(args, fresh=False)
    paths = ctx["paths"]
    images_root(paths)
    emit({"ok": True, "command": "check", "node": args.node, "skill": str(ctx["skill"]["skill_md"]),
          "launcher": str(ctx["skill"]["code"][LAUNCHER]), "brief": str(paths["brief"]),
          "areas": len(ctx["prompts"]), "pending": len(ctx["pending"]),
          "tabs_to_open": min(ctx["limit"], len(ctx["pending"])), "images_dir": str(paths["images"]),
          "journal": str(paths["journal"]), "status_file": str(paths["status"])})
    return 0


def launcher_argv(skill, brief, tabs, submit):
    """The pinned launcher with the pinned helper, loaded by BOOTSTRAP from bytes it checks itself. The
    launcher refuses to open anything when the journal this runner created is gone (--require-journal)."""
    argv = [sys.executable, "-B", "-E", "-P", "-c", BOOTSTRAP,
            str(skill["code"][LAUNCHER]), skill["files"][LAUNCHER],
            str(skill["code"][HELPER]), skill["files"][HELPER], str(brief), "--tabs", str(tabs),
            "--require-journal"]
    return argv + (["--submit"] if submit else [])


def launch(argv, cwd):
    """Start the launcher; it owns the browser and writes straight to this process's streams."""
    return subprocess.Popen(argv, cwd=cwd)


def run_key(plan, node):
    return plan["run_id"], node["id"], plan["plan_digest"]


def run(args):
    ctx = prepare(args, fresh=True)
    paths, plan, node = ctx["paths"], ctx["plan"], ctx["node"]
    images_root(paths)
    with status_lock(paths):
        previous = load_status(paths["status"], required=False)
        journal_missing = not paths["journal"].exists()
        if args.reset_journal and not journal_missing:
            raise Refused("IMAGE_WEB_JOURNAL_PRESENT", detail="--reset-journal only recreates a missing journal")
        if previous is not None and journal_missing and not args.reset_journal:
            raise Refused("IMAGE_WEB_JOURNAL_MISSING", detail=(
                "A previous run opened chats for this brief and its journal is gone. Check those ChatGPT chats, "
                "then rerun with --reset-journal; nothing opens or sends until then."))
        dispatched = (previous or {}).get("dispatch")
        same_run = (isinstance(dispatched, dict)
                    and (dispatched.get("run_id"), dispatched.get("node"), dispatched.get("plan_digest"))
                    == run_key(plan, node))
        # The run's area set only grows: an area later removed from the brief still has to be final.
        areas = dict(dispatched["areas"]) if same_run else {}
        areas.update({name: prompt_digest(prompt) for name, prompt in ctx["prompts"].items()})
        tabs = min(args.tabs or ctx["limit"], ctx["limit"], max(1, len(ctx["pending"])))
        if journal_missing:  # Created before any tab opens, so losing it later is detectable.
            write_json(paths["journal"], {})
        status = {"schema_version": 3, "run_id": plan["run_id"], "plan_digest": plan["plan_digest"],
                  "node": node["id"], "brief": str(paths["brief"]), "submit": bool(args.submit), "tabs": tabs,
                  "started_at": utc_now(),
                  # A record of the plan's pin only; every command reads the pin from the plan.
                  "skill": {"name": orchestrate.CHATGPT_ASSET_SKILL, "path": str(ctx["skill"]["skill_md"]),
                            "sha256": node["handoff"]["skill"]["sha256"], "files": ctx["skill"]["files"]},
                  "dispatch": {"run_id": plan["run_id"], "node": node["id"], "plan_digest": plan["plan_digest"],
                               "areas": areas},
                  # A reset journal starts new chats: no earlier confirmation may match one of them.
                  "areas": previous["areas"] if same_run and not args.reset_journal else {}}
        if args.reset_journal:
            status["journal_reset_at"] = utc_now()  # Simon checked the open chats first.
        elif same_run and previous.get("journal_reset_at"):
            status["journal_reset_at"] = previous["journal_reset_at"]
        write_json(paths["status"], status)
    if not ctx["pending"]:
        emit({"ok": True, "command": "run", "launched": False, "reason": "NOTHING_PENDING",
              "status_file": str(paths["status"])})
        return 0
    try:
        process = launch(launcher_argv(ctx["skill"], paths["brief"], tabs, args.submit), str(paths["brief"].parent))
    except OSError as exc:
        raise Refused("IMAGE_WEB_LAUNCH_FAILED", 4, type(exc).__name__) from None
    emit({"ok": True, "command": "run", "launched": True, "pid": process.pid, "tabs": tabs,
          "submit": bool(args.submit), "pending": len(ctx["pending"]), "status_file": str(paths["status"]),
          "note": "Open tabs and sent samples are not final assets; report `status`, never completion."})
    code = process.wait()
    emit({"ok": code == 0, "command": "run", "launcher_exit": code})
    return 0 if code == 0 else 4


def load_status(path, required=True):
    if not path.is_file():
        if required:
            raise Refused("IMAGE_WEB_NOT_STARTED")
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Refused("IMAGE_WEB_STATUS_INVALID") from None
    dispatched = value.get("dispatch") if isinstance(value, dict) else None
    if (not isinstance(value, dict) or not isinstance(value.get("areas"), dict)
            or not isinstance(dispatched, dict) or not isinstance(dispatched.get("areas"), dict)
            or not all(isinstance(k, str) and isinstance(v, str) and HEX64.fullmatch(v)
                       for k, v in dispatched["areas"].items())):
        raise Refused("IMAGE_WEB_STATUS_INVALID")
    return value


def recorded(images, item):
    """A confirmed file still has the bytes Simon approved."""
    try:
        path = (images / item["name"]).resolve(strict=True)
        return (inside(path, images) and path.is_file()
                and path.stat().st_size == item["size"] and file_sha256(path) == item["sha256"])
    except (OSError, KeyError, TypeError):
        return False


def area_digest(ctx, status, name):
    """The prompt digest an area must carry: from the brief, or from the run's start if it was removed."""
    prompt = ctx["prompts"].get(name)
    return prompt_digest(prompt) if prompt is not None else status["dispatch"]["areas"].get(name)


def area_states(ctx, status, images):
    plan, node, entries = ctx["plan"], ctx["node"], ctx["entries"]
    planned = status["dispatch"]["areas"]
    areas = []
    # Judged on every area the run started with, plus any added since; never only on the current brief.
    for name in list(planned) + [n for n in ctx["prompts"] if n not in planned]:
        entry, digest = entries.get(name), area_digest(ctx, status, name)
        item, problems = {"name": name}, []
        if name not in ctx["prompts"]:
            problems.append("AREA_REMOVED_FROM_BRIEF")
        if entry is None:
            state = "not_opened"
        else:
            state = STATE_BY_JOURNAL.get(entry.get("status"), "uncertain_check_chat")
            if entry.get("digest") != digest:
                problems.append("BRIEF_CHANGED_AFTER_OPEN")
        confirmed = status["areas"].get(name)
        if isinstance(confirmed, dict):
            # A confirmation counts only for this run, this node and the prompt this chat was opened with.
            if (entry is None or (confirmed.get("run_id"), confirmed.get("node")) != (plan["run_id"], node["id"])
                    or not confirmed.get("prompt_digest") == entry.get("digest") == digest):
                problems.append("CONFIRMATION_DOES_NOT_MATCH_THIS_CHAT")
            elif not isinstance(confirmed.get("files"), list) or not confirmed["files"]:
                problems.append("CONFIRMATION_WITHOUT_FILES")
            else:
                missing = [f.get("name") for f in confirmed["files"] if not recorded(images, f)]
                if missing:
                    problems.append("CONFIRMED_FILE_MISSING_OR_CHANGED:" + ",".join(map(str, missing)))
                else:
                    state = "final"
                    item["files"] = confirmed["files"]
        item["state"] = state
        if problems:
            item["problems"] = problems
        areas.append(item)
    return areas


def status_context(args):
    ctx = prepare(args, fresh=False, pending=False)
    status = load_status(ctx["paths"]["status"])
    key = run_key(ctx["plan"], ctx["node"])
    if (status.get("run_id"), status.get("node"), status.get("plan_digest")) != key:
        raise Refused("IMAGE_WEB_NOT_STARTED", detail="the status file belongs to another run, node or plan; "
                                                      "start this plan's node with `run` first")
    dispatched = status["dispatch"]
    if (dispatched.get("run_id"), dispatched.get("node"), dispatched.get("plan_digest")) != key:
        raise Refused("IMAGE_WEB_STATUS_INVALID", detail="the recorded area set belongs to another run")
    return ctx, status


def show_status(args):
    ctx, status = status_context(args)
    images = images_root(ctx["paths"])
    areas = area_states(ctx, status, images)
    if areas and all(a["state"] == "final" for a in areas):
        node_state = "complete"
    elif any(a["state"] != "not_opened" for a in areas):
        node_state = "waiting_user"
    else:
        node_state = "not_started"
    counts = {}
    for a in areas:
        counts[a["state"]] = counts.get(a["state"], 0) + 1
    emit({"ok": True, "command": "status", "run_id": status.get("run_id"), "node": status.get("node"),
          "state": node_state, "counts": counts, "areas": areas, "images_dir": str(images)})
    return 0


def confirm(args):
    paths = brief_paths(args.brief)
    with status_lock(paths):  # Read, check and write the status file as one step.
        ctx, status = status_context(args)
        entries = ctx["entries"]
        if args.area not in ctx["prompts"] and args.area not in status["dispatch"]["areas"]:
            raise Refused("IMAGE_WEB_AREA_UNKNOWN", detail=args.area)
        entry = entries.get(args.area) or {}
        if entry.get("status") in SENT:
            sent_by = "launcher"
        elif entry.get("status") == "draft" and args.user_sent:
            sent_by = "user"  # Opened as a draft; Simon pressed send in the tab.
        else:
            raise Refused("IMAGE_WEB_AREA_NOT_SENT", detail=args.area)
        digest = area_digest(ctx, status, args.area)
        if entry.get("digest") != digest:
            raise Refused("IMAGE_WEB_BRIEF_CHANGED", detail=args.area)
        images = images_root(paths)
        if not images.is_dir():
            raise Refused("IMAGE_WEB_FILE_OUTSIDE_IMAGES", detail=str(images))
        files, seen = [], set()
        for raw in args.file:
            candidate = Path(raw) if Path(raw).is_absolute() else images / raw
            try:
                path = candidate.resolve(strict=True)
            except OSError:
                raise Refused("IMAGE_WEB_FILE_NOT_FOUND", detail=raw) from None
            if path == images or not inside(path, images):
                raise Refused("IMAGE_WEB_FILE_OUTSIDE_IMAGES", detail=raw)
            info = path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
                raise Refused("IMAGE_WEB_FILE_EMPTY_OR_NOT_REGULAR", detail=raw)
            name = path.relative_to(images).as_posix()
            if name not in seen:
                seen.add(name)
                files.append({"name": name, "sha256": file_sha256(path), "size": info.st_size})
        status["areas"][args.area] = {"confirmed_at": utc_now(), "sent_by": sent_by,
                                      "run_id": ctx["plan"]["run_id"], "node": ctx["node"]["id"],
                                      "prompt_digest": digest, "files": files}
        write_json(paths["status"], status)
    emit({"ok": True, "command": "confirm", "area": args.area, "state": "final", "files": files,
          "status_file": str(paths["status"])})
    return 0


COMMANDS = {"check": check, "run": run, "status": show_status, "confirm": confirm}


def parser():
    top = argparse.ArgumentParser(description="ChatGPT web image lane (D-149) for a planned /vibe node.")
    sub = top.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        cmd = sub.add_parser(name)
        cmd.add_argument("--plan", required=True)
        cmd.add_argument("--node", required=True)
        cmd.add_argument("--brief", required=True)
        if name == "run":
            cmd.add_argument("--submit", action="store_true", help="send each area's first sample request")
            cmd.add_argument("--tabs", type=int, choices=range(1, orchestrate.MAX_WEB_TABS + 1))
            cmd.add_argument("--reset-journal", action="store_true",
                             help="recreate a missing journal after Simon checked the chats already open")
        if name == "confirm":
            cmd.add_argument("--area", required=True)
            cmd.add_argument("--file", action="append", required=True)
            cmd.add_argument("--user-sent", action="store_true", help="a draft area Simon sent from the tab")
    return top


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    args = parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except Refused as exc:
        result = {"ok": False, "command": args.command, "error": exc.code}
        if exc.detail:
            result["detail"] = exc.detail
        emit(result)
        return exc.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
