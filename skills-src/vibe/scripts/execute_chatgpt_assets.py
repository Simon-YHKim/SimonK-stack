#!/usr/bin/env python3
"""Run the ChatGPT web image lane (hub D-149) for a planned IMAGE_GENERATION node.

The bound chatgpt-asset-chats skill opens visible ChatGPT tabs, at most five at a time, and checks
GPT-6 Pro before every send. Simon revises, approves and downloads in those tabs. This runner sends
nothing itself, never retries and never falls back to Codex image_gen or a paid API. An open tab or
a sent sample is not a finished asset: an area is final only after `confirm` records the files Simon
approved and downloaded, and the node is complete only when every area is final.

    python execute_chatgpt_assets.py check   --plan plan.json --node art --brief C:/work/assets.json
    python execute_chatgpt_assets.py run     --plan plan.json --node art --brief C:/work/assets.json --submit
    python execute_chatgpt_assets.py status  --brief C:/work/assets.json
    python execute_chatgpt_assets.py confirm --brief C:/work/assets.json --area 배경 --file bg.png

`run` stays alive while the browser is open; start it in the background. `confirm --file` takes
paths inside `<brief stem>-images/` (relative paths are read from that folder).

Exit codes: 0 ok, 2 usage or plan problem, 3 refused, 4 the launcher failed.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.dont_write_bytecode = True
import orchestrate
import run_state

# The launcher's journal statuses (open_chats.py) and what each means for Simon's review.
STATE_BY_JOURNAL = {"draft": "draft_open", "submit-clicked": "waiting_review",
                    "check-chat-before-retry": "uncertain_check_chat"}
SENT = ("submit-clicked", "check-chat-before-retry")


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


def load_launcher(skill_dir):
    """Import the bound skill's own open_chats.py (read_brief, Journal) without writing bytecode."""
    skill_dir = skill_dir.resolve()
    launcher = (skill_dir / "scripts" / "open_chats.py").resolve()
    helper = (skill_dir / "scripts" / "pro_model.py").resolve()
    if not inside(launcher, skill_dir) or not inside(helper, skill_dir):
        raise Refused("IMAGE_WEB_LAUNCHER_OUTSIDE_SKILL")
    if not launcher.is_file() or not helper.is_file():
        raise Refused("IMAGE_WEB_LAUNCHER_MISSING")
    saved_path, saved_flag = list(sys.path), sys.dont_write_bytecode
    saved_helper = sys.modules.pop("pro_model", None)
    try:
        sys.path.insert(0, str(launcher.parent))
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("chatgpt_asset_open_chats", launcher)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Refused("IMAGE_WEB_LAUNCHER_UNLOADABLE", detail=type(exc).__name__) from None
    finally:
        sys.path[:] = saved_path
        sys.dont_write_bytecode = saved_flag
        sys.modules.pop("pro_model", None)
        if saved_helper is not None:
            sys.modules["pro_model"] = saved_helper
    if not callable(getattr(module, "read_brief", None)) or not callable(getattr(module, "Journal", None)):
        raise Refused("IMAGE_WEB_LAUNCHER_UNLOADABLE", detail="read_brief/Journal")
    return launcher, module


def bound_skill(skill):
    """The skill the plan bound (D-149): same name, same SKILL.md bytes, launcher inside it."""
    if (not isinstance(skill, dict) or skill.get("name") != orchestrate.CHATGPT_ASSET_SKILL
            or not isinstance(skill.get("path"), str) or not isinstance(skill.get("sha256"), str)):
        raise Refused("IMAGE_WEB_ROUTE_REQUIRED", 2)
    skill_md = Path(skill["path"])
    if skill_md.name != "SKILL.md" or not skill_md.is_file():
        raise Refused("IMAGE_WEB_SKILL_NOT_FOUND")
    if file_sha256(skill_md) != skill["sha256"]:
        raise Refused("IMAGE_WEB_SKILL_CHANGED")
    launcher, module = load_launcher(skill_md.parent)
    return skill_md.resolve(), launcher, module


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


def prepare(args, fresh):
    plan, node = planned_node(args.plan, args.node, fresh)
    skill_md, launcher, module = bound_skill(node["handoff"].get("skill"))
    paths = brief_paths(args.brief)
    prompts = read_prompts(module, paths["brief"])
    journal = read_journal(module, paths["journal"])
    try:
        pending = list(journal.pending(prompts))
    except ValueError as exc:  # An opened area's prompt changed; revisions belong in its own chat.
        raise Refused("IMAGE_WEB_BRIEF_CHANGED", detail=str(exc)) from None
    limit = min(orchestrate.MAX_WEB_TABS, node["handoff"].get("max_tabs", orchestrate.MAX_WEB_TABS))
    return {"plan": plan, "node": node, "skill_md": skill_md, "launcher": launcher, "paths": paths,
            "prompts": prompts, "pending": pending, "limit": limit}


def check(args):
    ctx = prepare(args, fresh=False)
    paths = ctx["paths"]
    emit({"ok": True, "command": "check", "node": args.node, "skill": str(ctx["skill_md"]),
          "launcher": str(ctx["launcher"]), "brief": str(paths["brief"]), "areas": len(ctx["prompts"]),
          "pending": len(ctx["pending"]), "tabs_to_open": min(ctx["limit"], len(ctx["pending"])),
          "images_dir": str(paths["images"]), "journal": str(paths["journal"]),
          "status_file": str(paths["status"])})
    return 0


def launch(argv, cwd):
    """The launcher owns the browser; its output goes straight to this process's streams."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.call(argv, cwd=cwd, env=env)


def run(args):
    ctx = prepare(args, fresh=True)
    paths, plan, node = ctx["paths"], ctx["plan"], ctx["node"]
    previous = load_status(paths["status"], required=False)
    tabs = min(args.tabs or ctx["limit"], ctx["limit"], max(1, len(ctx["pending"])))
    status = {"schema_version": 1, "run_id": plan["run_id"], "plan_digest": plan["plan_digest"],
              "node": node["id"], "skill": {"name": orchestrate.CHATGPT_ASSET_SKILL,
                                           "path": str(ctx["skill_md"]),
                                           "sha256": node["handoff"]["skill"]["sha256"]},
              "brief": str(paths["brief"]), "submit": bool(args.submit), "tabs": tabs, "started_at": utc_now(),
              "areas": previous.get("areas", {}) if previous else {}}
    write_json(paths["status"], status)
    if not ctx["pending"]:
        emit({"ok": True, "command": "run", "launched": False, "reason": "NOTHING_PENDING",
              "status_file": str(paths["status"])})
        return 0
    argv = [sys.executable, str(ctx["launcher"]), str(paths["brief"]), "--tabs", str(tabs)]
    if args.submit:
        argv.append("--submit")
    emit({"ok": True, "command": "run", "launched": True, "tabs": tabs, "submit": bool(args.submit),
          "pending": len(ctx["pending"]), "status_file": str(paths["status"]),
          "note": "Open tabs and sent samples are not final assets; report `status`, never completion."})
    code = launch(argv, str(ctx["launcher"].parent.parent))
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
    if (not isinstance(value, dict) or not isinstance(value.get("areas"), dict)
            or not isinstance(value.get("skill"), dict)):
        raise Refused("IMAGE_WEB_STATUS_INVALID")
    return value


def recorded(images, item):
    """A confirmed file still has the bytes Simon approved."""
    try:
        path = (images / item["name"]).resolve(strict=True)
        return (inside(path, images.resolve()) and path.is_file()
                and path.stat().st_size == item["size"] and file_sha256(path) == item["sha256"])
    except (OSError, KeyError, TypeError):
        return False


def area_states(status, module, prompts, journal, images):
    areas = []
    for name, prompt in prompts.items():
        entry = journal.entries.get(name)
        item, problems = {"name": name}, []
        if entry is None:
            state = "not_opened"
        else:
            state = STATE_BY_JOURNAL.get(entry.get("status"), "uncertain_check_chat")
            if entry.get("digest") != module.Journal.digest(prompt):
                problems.append("BRIEF_CHANGED_AFTER_OPEN")
        confirmed = status["areas"].get(name)
        if isinstance(confirmed, dict) and isinstance(confirmed.get("files"), list) and confirmed["files"]:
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
    paths = brief_paths(args.brief)
    status = load_status(paths["status"])
    _, _, module = bound_skill(dict(status["skill"], name=orchestrate.CHATGPT_ASSET_SKILL))
    prompts = read_prompts(module, paths["brief"])
    journal = read_journal(module, paths["journal"])
    return paths, status, module, prompts, journal


def show_status(args):
    paths, status, module, prompts, journal = status_context(args)
    areas = area_states(status, module, prompts, journal, paths["images"])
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
          "state": node_state, "counts": counts, "areas": areas, "images_dir": str(paths["images"])})
    return 0


def confirm(args):
    paths, status, module, prompts, journal = status_context(args)
    if args.area not in prompts:
        raise Refused("IMAGE_WEB_AREA_UNKNOWN", detail=args.area)
    entry = journal.entries.get(args.area) or {}
    if entry.get("status") in SENT:
        sent_by = "launcher"
    elif entry.get("status") == "draft" and args.user_sent:
        sent_by = "user"  # Opened as a draft; Simon pressed send in the tab.
    else:
        raise Refused("IMAGE_WEB_AREA_NOT_SENT", detail=args.area)
    if entry.get("digest") != module.Journal.digest(prompts[args.area]):
        raise Refused("IMAGE_WEB_BRIEF_CHANGED", detail=args.area)
    images = paths["images"].resolve()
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
    status["areas"][args.area] = {"confirmed_at": utc_now(), "sent_by": sent_by, "files": files}
    write_json(paths["status"], status)
    emit({"ok": True, "command": "confirm", "area": args.area, "state": "final", "files": files,
          "status_file": str(paths["status"])})
    return 0


COMMANDS = {"check": check, "run": run, "status": show_status, "confirm": confirm}


def parser():
    top = argparse.ArgumentParser(description="ChatGPT web image lane (D-149) for a planned /vibe node.")
    sub = top.add_subparsers(dest="command", required=True)
    for name in ("check", "run"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--plan", required=True)
        cmd.add_argument("--node", required=True)
        cmd.add_argument("--brief", required=True)
        if name == "run":
            cmd.add_argument("--submit", action="store_true", help="send each area's first sample request")
            cmd.add_argument("--tabs", type=int, choices=range(1, orchestrate.MAX_WEB_TABS + 1))
    cmd = sub.add_parser("status")
    cmd.add_argument("--brief", required=True)
    cmd = sub.add_parser("confirm")
    cmd.add_argument("--brief", required=True)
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
