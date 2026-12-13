#!/usr/bin/env python3
"""Run the ChatGPT web image lane (hub D-149) for a planned IMAGE_GENERATION node.

The bound chatgpt-asset-chats skill opens visible ChatGPT tabs, at most five at a time, and checks
GPT-6 Pro before every send. Simon revises, approves and downloads in those tabs. This runner sends
nothing itself, never retries and never falls back to Codex image_gen or a paid API. An open tab or
a sent sample is not a finished asset: an area is final only after `confirm` records the files Simon
approved and downloaded for that chat, and the node is complete only when every area is final.

    python execute_chatgpt_assets.py check   --plan plan.json --node art --brief C:/work/assets.json
    python execute_chatgpt_assets.py run     --plan plan.json --node art --brief C:/work/assets.json --submit
    python execute_chatgpt_assets.py status  --plan plan.json --node art --brief C:/work/assets.json
    python execute_chatgpt_assets.py confirm --plan plan.json --node art --brief C:/work/assets.json \
        --area 배경 --file bg.png

The plan pins SKILL.md, scripts/open_chats.py and scripts/pro_model.py by SHA-256. Every command checks
those bytes against the digest-checked plan (never against the status file) and runs only them: the
launcher starts in a separate interpreter that loads the same pinned bytes, with no script or working
folder on its import path. `run` stays alive while the browser is open; start it in the background.
`confirm --file` takes paths inside `<brief stem>-images/` (relative paths are read from that folder).

Exit codes: 0 ok, 2 usage or plan problem, 3 refused, 4 the launcher failed or could not start.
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
import types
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
    """The files the launcher derives from the brief path, plus this runner's status file."""
    brief = Path(brief).resolve()
    return {"brief": brief, "journal": brief.with_name(brief.name + ".chats.json"),
            "status": brief.with_name(brief.name + ".vibe.json"),
            "images": brief.parent / (brief.stem + "-images")}


def write_json(path, value):
    scratch = path.with_name(path.name + ".tmp")
    scratch.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    os.replace(scratch, path)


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


def load_launcher(code):
    """open_chats.py (read_brief, Journal, ...) from the verified bytes; its `import pro_model` gets the
    verified helper. Nothing is imported from the skill folder and no bytecode is written."""
    def module_from(name, relpath):
        path, data = code[relpath]
        module = types.ModuleType(name)
        module.__file__ = str(path)
        exec(compile(data, str(path), "exec", dont_inherit=True), module.__dict__)
        return module

    saved = sys.modules.pop("pro_model", None)
    try:
        sys.modules["pro_model"] = module_from("pro_model", HELPER)
        module = module_from("chatgpt_asset_open_chats", LAUNCHER)
    except Exception as exc:
        raise Refused("IMAGE_WEB_LAUNCHER_UNLOADABLE", detail=type(exc).__name__) from None
    finally:
        sys.modules.pop("pro_model", None)
        if saved is not None:
            sys.modules["pro_model"] = saved
    if not callable(getattr(module, "read_brief", None)) or not callable(getattr(module, "Journal", None)):
        raise Refused("IMAGE_WEB_LAUNCHER_UNLOADABLE", detail="read_brief/Journal")
    return module


def bound_skill(skill):
    """The skill the plan pinned (D-149): SKILL.md, the launcher and its helper, byte for byte."""
    files = skill.get("files") if isinstance(skill, dict) else None
    if (not isinstance(skill, dict) or skill.get("name") != orchestrate.CHATGPT_ASSET_SKILL
            or not isinstance(skill.get("path"), str) or not isinstance(skill.get("sha256"), str)
            or not isinstance(files, dict) or sorted(files) != sorted(orchestrate.CHATGPT_WEB_CODE)
            or not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in files.values())):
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
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != files[relpath]:
            raise Refused("IMAGE_WEB_SKILL_CHANGED", detail=relpath)
        code[relpath] = (path, data)
    return {"skill_md": skill_md.resolve(), "code": code, "files": dict(files), "module": load_launcher(code)}


def read_prompts(module, brief):
    if not brief.is_file():
        raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, "brief not found")
    try:
        return module.read_brief(brief)
    except (ValueError, OSError, TypeError, AttributeError) as exc:
        raise Refused("IMAGE_WEB_BRIEF_INVALID", 2, str(exc)) from None


def read_journal(module, path):
    try:
        return module.Journal(path)
    except (ValueError, OSError, TypeError) as exc:
        raise Refused("IMAGE_WEB_JOURNAL_INVALID", detail=str(exc)) from None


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
    module, paths = skill["module"], brief_paths(args.brief)
    prompts = read_prompts(module, paths["brief"])
    journal = read_journal(module, paths["journal"])
    ctx = {"plan": plan, "node": node, "skill": skill, "module": module, "paths": paths,
           "prompts": prompts, "journal": journal}
    if pending:
        try:
            ctx["pending"] = list(journal.pending(prompts))
        except ValueError as exc:  # An opened area's prompt changed; revisions belong in its own chat.
            raise Refused("IMAGE_WEB_BRIEF_CHANGED", detail=str(exc)) from None
    ctx["limit"] = min(orchestrate.MAX_WEB_TABS, node["handoff"].get("max_tabs", orchestrate.MAX_WEB_TABS))
    return ctx


def check(args):
    ctx = prepare(args, fresh=False)
    paths = ctx["paths"]
    images_root(paths)
    emit({"ok": True, "command": "check", "node": args.node, "skill": str(ctx["skill"]["skill_md"]),
          "launcher": str(ctx["skill"]["code"][LAUNCHER][0]), "brief": str(paths["brief"]),
          "areas": len(ctx["prompts"]), "pending": len(ctx["pending"]),
          "tabs_to_open": min(ctx["limit"], len(ctx["pending"])), "images_dir": str(paths["images"]),
          "journal": str(paths["journal"]), "status_file": str(paths["status"])})
    return 0


def launcher_argv(skill, brief, tabs, submit):
    """The pinned launcher with the pinned helper, loaded by BOOTSTRAP from bytes it checks itself."""
    argv = [sys.executable, "-B", "-E", "-P", "-c", BOOTSTRAP,
            str(skill["code"][LAUNCHER][0]), skill["files"][LAUNCHER],
            str(skill["code"][HELPER][0]), skill["files"][HELPER], str(brief), "--tabs", str(tabs)]
    return argv + (["--submit"] if submit else [])


def launch(argv, cwd):
    """Start the launcher; it owns the browser and writes straight to this process's streams."""
    return subprocess.Popen(argv, cwd=cwd)


def run(args):
    ctx = prepare(args, fresh=True)
    paths, plan, node = ctx["paths"], ctx["plan"], ctx["node"]
    images_root(paths)
    previous = load_status(paths["status"], required=False)
    if previous is not None and not paths["journal"].exists() and args.submit:
        raise Refused("IMAGE_WEB_JOURNAL_MISSING", detail=(
            "A previous run opened chats for this brief and its journal is gone. Check those ChatGPT chats "
            "before anything is sent again; without --submit the tabs open as unsent drafts."))
    same_run = previous is not None and (previous.get("run_id"), previous.get("node")) == (plan["run_id"], node["id"])
    tabs = min(args.tabs or ctx["limit"], ctx["limit"], max(1, len(ctx["pending"])))
    if not paths["journal"].exists():  # Created before any tab opens, so losing it later is detectable.
        write_json(paths["journal"], {})
    status = {"schema_version": 2, "run_id": plan["run_id"], "plan_digest": plan["plan_digest"],
              "node": node["id"], "brief": str(paths["brief"]), "submit": bool(args.submit), "tabs": tabs,
              "started_at": utc_now(),
              # A record of the plan's pin only; every command reads the pin from the plan.
              "skill": {"name": orchestrate.CHATGPT_ASSET_SKILL, "path": str(ctx["skill"]["skill_md"]),
                        "sha256": node["handoff"]["skill"]["sha256"], "files": ctx["skill"]["files"]},
              "areas": previous["areas"] if same_run else {}}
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
    if not isinstance(value, dict) or not isinstance(value.get("areas"), dict):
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


def area_states(ctx, status, images):
    plan, node, module, journal = ctx["plan"], ctx["node"], ctx["module"], ctx["journal"]
    areas = []
    for name, prompt in ctx["prompts"].items():
        entry, digest = journal.entries.get(name), module.Journal.digest(prompt)
        item, problems = {"name": name}, []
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
    if (status.get("run_id"), status.get("node")) != (ctx["plan"]["run_id"], ctx["node"]["id"]):
        raise Refused("IMAGE_WEB_NOT_STARTED", detail="the status file belongs to another run or node; "
                                                      "start this plan's node with `run` first")
    return ctx, status


def show_status(args):
    ctx, status = status_context(args)
    images = images_root(ctx["paths"])
    areas = area_states(ctx, status, images)
    if all(a["state"] == "final" for a in areas):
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
    ctx, status = status_context(args)
    paths, prompts, journal = ctx["paths"], ctx["prompts"], ctx["journal"]
    if args.area not in prompts:
        raise Refused("IMAGE_WEB_AREA_UNKNOWN", detail=args.area)
    entry = journal.entries.get(args.area) or {}
    if entry.get("status") in SENT:
        sent_by = "launcher"
    elif entry.get("status") == "draft" and args.user_sent:
        sent_by = "user"  # Opened as a draft; Simon pressed send in the tab.
    else:
        raise Refused("IMAGE_WEB_AREA_NOT_SENT", detail=args.area)
    digest = ctx["module"].Journal.digest(prompts[args.area])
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
    status["areas"][args.area] = {"confirmed_at": utc_now(), "sent_by": sent_by, "run_id": ctx["plan"]["run_id"],
                                  "node": ctx["node"]["id"], "prompt_digest": digest, "files": files}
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
