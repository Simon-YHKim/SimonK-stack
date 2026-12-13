#!/usr/bin/env python3
"""Guarded Codex CLI generation probe: one tiny tool-free turn per ranked (model, effort).

Before any send (D-74): a ChatGPT login with a verified account, subscription
billing, fresh Codex usage below 85% on every bucket and no reached limit, read
from the app-server (account/read, account/rateLimits/read: no model turn).
~/.codex/auth.json is never read. The turn runs in a fresh, empty temp folder
with a fixed canary prompt, a read-only sandbox, tools and plugins disabled and
no API key in the environment: one send, no retry. The CLI's rollout for that
thread names the effective model, effort and usage bucket. The receipt goes to
the vibe state folder, where runtime_collect binds it (codex_receipts).

Exit codes: 0 every lane has a fresh receipt; 2 setup error; 3 a gate refused
(nothing sent); 4 a send ran but was not verified (no receipt, no retry).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.dont_write_bytecode = True
SCRIPT_ROOT = Path(__file__).resolve().parent
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
import codex_receipts
import execute_codex_cli
import orchestrate
import runtime_collect
from model_registry import load_registry
from run_state import StateError

EXEC_TIMEOUT = 600
ROLLOUT_LIMIT = 8 * 1024 * 1024
LOCK_STALE_SECONDS = 900
THREAD_ID = re.compile(r"[0-9A-Fa-f][0-9A-Fa-f-]{7,63}\Z")
# Beyond the executor's hooks/apps/plugins: no shell, browser, computer, image or sub-agent
# tools, and no fast tier, so the canary cannot read files or spend more than a plain turn.
# --ignore-rules keeps approved command prefixes (local paths) out of the prompt.
DISABLED_FEATURES = ("hooks", "apps", "plugins", "shell_tool", "browser_use", "computer_use",
                     "image_generation", "multi_agent", "fast_mode")


class ProbeError(Exception):
    pass


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def all_usage(observation):
    """Highest used percent over every reported bucket, or None when any window is unmeasured."""
    windows = observation.get("quota_windows", [])
    known = bool(windows) and all(w.get("state") == "observed" and type(w.get("used_pct")) in (int, float)
                                  for w in windows)
    return max(w["used_pct"] for w in windows) if known else None


def gate(observation, model, effort):
    """D-74 pre-send gate: (reasons, used_pct). Any reason means nothing is sent."""
    if (not isinstance(observation, dict) or observation.get("surface") != "codex"
            or observation.get("state") != "ok"):
        return ["OBSERVATION_FAILED"], None
    reasons = []
    if observation.get("account_verified") is not True or not observation.get("account_ref"):
        reasons.append("ACCOUNT_UNVERIFIED")
    if (observation.get("auth", {}).get("method") != "chatgpt"
            or observation.get("billing", {}).get("mode") != "subscription"):
        reasons.append("BILLING_NOT_SUBSCRIPTION")
    used = all_usage(observation)
    if used is None:
        reasons.append("USAGE_UNKNOWN")
    elif used >= orchestrate.INCLUDED_USAGE_CEILING_PCT:
        reasons.append("USAGE_CEILING")
    if orchestrate.usage_limit_reached(observation.get("billing")):
        reasons.append("USAGE_LIMIT_REACHED")
    if not any(m.get("model") == model and effort in m.get("transport_efforts", [])
               for m in observation.get("models", [])):
        reasons.append("MODEL_NOT_IN_CATALOG")
    return reasons, used


def exec_argv(command, cwd, model, effort):
    disabled = [flag for feature in DISABLED_FEATURES for flag in ("--disable", feature)]
    return [*command, "exec", "--json", "--ignore-user-config", "--ignore-rules", *disabled,
            "--skip-git-repo-check", "--sandbox", "read-only", "-C", cwd,
            "-m", model, "-c", 'model_reasoning_effort="%s"' % effort, "-"]


def event_types(raw):
    kinds = []
    for line in raw.decode("utf-8", "replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            kinds.append("<invalid>")
            continue
        kind = event.get("type") if isinstance(event, dict) else None
        item = event.get("item") if isinstance(event, dict) else None
        if isinstance(item, dict):
            kind = "%s:%s" % (kind, item.get("type"))
        if kind not in kinds:
            kinds.append(str(kind))
    return kinds[:40]


def parse_rollout(raw, thread_id):
    """Effective model, effort, tier, CLI version and usage bucket from one thread's rollout."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= ROLLOUT_LIMIT:
        raise ProbeError("ROLLOUT_BOUNDS")
    metas, contexts, settings, rates, items = [], [], [], [], set()
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            raise ProbeError("ROLLOUT_INVALID") from None
        if not isinstance(record, dict):
            continue
        kind, payload = record.get("type"), record.get("payload")
        payload = payload if isinstance(payload, dict) else {}
        if kind == "session_meta":
            metas.append(payload)
        elif kind == "turn_context":
            contexts.append(payload)
        elif kind == "response_item":
            items.add(str(payload.get("type")))
        elif kind == "event_msg" and payload.get("type") == "thread_settings_applied":
            settings.append(runtime_collect.obj(payload.get("thread_settings")))
        elif kind == "event_msg" and payload.get("type") == "token_count":
            if isinstance(payload.get("rate_limits"), dict):
                rates.append(payload["rate_limits"])
    if len(metas) != 1 or thread_id not in (metas[0].get("id"), metas[0].get("session_id")):
        raise ProbeError("ROLLOUT_THREAD_MISMATCH")
    if not contexts:
        raise ProbeError("ROLLOUT_TURN_CONTEXT_MISSING")
    models = {c.get("model") for c in contexts} | {s["model"] for s in settings if "model" in s}
    efforts = {c.get("effort") for c in contexts} | {s["reasoning_effort"] for s in settings
                                                    if "reasoning_effort" in s}
    tiers = sorted({str(s.get("service_tier")) for s in settings if "service_tier" in s})
    providers = sorted({str(s.get("model_provider_id")) for s in settings if "model_provider_id" in s}
                       | ({str(metas[0]["model_provider"])} if metas[0].get("model_provider") else set()))
    tools = sorted(t for t in items if t.endswith("_call") or t.endswith("_call_output"))
    rate = rates[-1] if rates else {}
    return {"model": next(iter(models)) if len(models) == 1 else None,
            "effort": next(iter(efforts)) if len(efforts) == 1 else None,
            "models": sorted(map(str, models)), "efforts": sorted(map(str, efforts)),
            "service_tier": tiers[0] if len(tiers) == 1 else (tiers or None),
            "model_provider": providers[0] if len(providers) == 1 else (providers or None),
            "cli_version": metas[0].get("cli_version"), "originator": metas[0].get("originator"),
            "bucket": runtime_collect.identifier(rate.get("limit_id")),
            "bucket_used_pct": runtime_collect.percent(runtime_collect.obj(rate.get("primary")).get("used_percent")),
            "tool_free": not tools, "tool_items": tools}


class LiveCodex:
    """The installed Codex CLI, the same resolution and child environment as runtime_collect."""
    def __init__(self):
        self.command = runtime_collect.resolve_command("codex")
        self.env = runtime_collect.child_env(os.environ, "codex")
        self.home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser().resolve()

    def observe(self, now):
        raw, profile = runtime_collect.LocalBackend().collect("codex")
        return runtime_collect.normalize("codex", raw, now, profile)

    def run(self, argv, cwd, prompt):
        with runtime_collect.Probe(argv, timeout=EXEC_TIMEOUT, cwd=cwd, env=self.env) as probe:
            view = memoryview(prompt.encode("utf-8"))
            while view:
                view = view[probe.process.stdin.write(view):]
            probe.process.stdin.close()
            output = bytearray()
            while True:
                line = probe.line()
                if not line:
                    break
                output.extend(line)
            rc = probe.process.wait(timeout=max(0.01, probe.deadline - time.monotonic()))
        return rc, bytes(output)

    def rollout(self, thread_id, started, finished):
        """Only this thread's rollout file: dated folders of the send, never auth.json."""
        if not THREAD_ID.fullmatch(thread_id):
            raise ProbeError("THREAD_ID_INVALID")
        days = {moment.astimezone(zone).strftime("%Y/%m/%d")
                for moment in map(codex_receipts.instant, (started, finished))
                for zone in (timezone.utc, None)}
        found = [path for day in sorted(days)
                 for path in (self.home / "sessions" / day).glob("rollout-*-%s.jsonl" % thread_id)]
        if len(found) != 1 or found[0].is_symlink() or found[0].stat().st_size > ROLLOUT_LIMIT:
            raise ProbeError("ROLLOUT_NOT_FOUND")
        return found[0].read_bytes()


def write_receipt(directory, receipt):
    path = codex_receipts.receipt_path(directory, receipt["model"], receipt["effort"])
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    return path


def probe_lane(transport, model, effort, directory, clock=utc_now):
    """One gated send for one lane. Returns (summary, exit code); writes a receipt only on success."""
    lane = "%s@%s" % (model, effort)
    started = clock()
    before = transport.observe(started)
    reasons, used_before = gate(before, model, effort)
    if reasons:
        return {"lane": lane, "status": "refused", "sent": False, "reasons": reasons,
                "usage_before_pct": used_before}, 3
    cwd = Path(tempfile.mkdtemp(prefix="vibe-codex-probe-")).resolve()
    try:
        if any((parent / ".git").exists() for parent in (cwd, *cwd.parents)) or any(cwd.iterdir()):
            return {"lane": lane, "status": "refused", "sent": False,
                    "reasons": ["PRIVATE_EMPTY_CWD_REQUIRED"]}, 3
        sent_at = clock()

        def failed(reason, **extra):
            return {"lane": lane, "status": "failed", "sent": True, "reasons": [reason],
                    "usage_before_pct": used_before, **extra}, 4
        try:
            rc, raw = transport.run(exec_argv(transport.command, str(cwd), model, effort),
                                    str(cwd), codex_receipts.CANARY_PROMPT)
        except (runtime_collect.CollectorError, OSError, subprocess.SubprocessError, ValueError):
            return failed("SEND_UNCERTAIN")  # Unknown acceptance never earns a second send.
        if rc != 0 or not isinstance(raw, bytes) or not raw:
            return failed("EXEC_FAILED", event_types=event_types(raw or b""))
        try:
            thread_id, text, usage = execute_codex_cli.parse_result(raw)
        except StateError as exc:
            return failed(str(exc), event_types=event_types(raw))
        finished = clock()
        try:
            rollout = parse_rollout(transport.rollout(thread_id, sent_at, finished), thread_id)
            after = transport.observe(clock())
        except (ProbeError, runtime_collect.CollectorError, OSError, ValueError) as exc:
            return failed(str(exc) or "ROLLOUT_OR_USAGE_UNREADABLE")
        if not text.strip():
            return failed("NOT_ANSWERED")
        if rollout["model"] != model or rollout["effort"] != effort:
            return failed("EFFECTIVE_MISMATCH", effective={"models": rollout["models"], "efforts": rollout["efforts"]})
        if not rollout["tool_free"]:
            return failed("TOOL_USED", tool_items=rollout["tool_items"])
        if (after.get("state") != "ok" or after.get("account_verified") is not True
                or after.get("account_ref") != before.get("account_ref")
                or after.get("profile_ref") != before.get("profile_ref")
                or after.get("auth", {}).get("method") != "chatgpt"
                or after.get("billing", {}).get("mode") != "subscription"):
            return failed("ACCOUNT_CHANGED")
        version = before.get("cli_version")
        if not version or after.get("cli_version") != version or rollout["cli_version"] not in (None, version):
            return failed("CLI_VERSION_UNVERIFIED")
        catalog = codex_receipts.catalog_digest(before.get("models", []))
        if codex_receipts.catalog_digest(after.get("models", [])) != catalog:
            return failed("CATALOG_CHANGED")
        bucket = rollout["bucket"]
        bucket_before, _ = codex_receipts.bucket_usage(before, bucket) if bucket else (None, [])
        bucket_after, windows = codex_receipts.bucket_usage(after, bucket) if bucket else (None, [])
        if not bucket or not windows:
            return failed("BUCKET_UNBOUND")
        probed = codex_receipts.instant(started)
        receipt = {
            "schema_version": codex_receipts.SCHEMA_VERSION, "kind": codex_receipts.KIND,
            "model": model, "effort": effort, "result": "answered", "tool_free": True,
            "requested": {"model": model, "effort": effort},
            "effective": {"model": rollout["model"], "effort": rollout["effort"],
                          "service_tier": rollout["service_tier"], "model_provider": rollout["model_provider"],
                          "source": "codex rollout turn_context + thread_settings_applied"},
            "account_ref": before["account_ref"], "profile_ref": before["profile_ref"],
            "auth_method": "chatgpt", "billing_mode": "subscription", "plan": before.get("auth", {}).get("plan"),
            "cli_version": version, "catalog_sha256": catalog, "quota_bucket": bucket,
            "usage_before": {"bucket_used_pct": bucket_before, "max_used_pct": used_before,
                             "observed_at": before["observed_at"]},
            "usage_after": {"bucket_used_pct": bucket_after, "max_used_pct": all_usage(after),
                            "observed_at": after["observed_at"]},
            "rollout_rate_limit": {"limit_id": bucket, "primary_used_pct": rollout["bucket_used_pct"]},
            "usage_units": {"input": usage["input_tokens"], "output": usage["output_tokens"]},
            "thread_id": thread_id,
            "canary": {"prompt": codex_receipts.CANARY_PROMPT,
                       "prompt_sha256": hashlib.sha256(codex_receipts.CANARY_PROMPT.encode("utf-8")).hexdigest(),
                       "text": text[:2000], "non_empty": True,
                       "matches_expected": text.strip() == codex_receipts.CANARY_EXPECTED},
            "probed_at": started, "valid_until": (probed + codex_receipts.VALIDITY).isoformat(),
            "evidence": ["app-server account/read + account/rateLimits/read before and after (no model turn)",
                         "codex exec --json --ignore-rules, read-only sandbox, disabled " + ",".join(DISABLED_FEATURES)
                         + ", empty temp cwd, child_env without API key, one send",
                         "rollout %s: model %s effort %s tier %s bucket %s"
                         % (thread_id[:8], rollout["model"], rollout["effort"], rollout["service_tier"], bucket)]}
        path = write_receipt(directory, receipt)
        return {"lane": lane, "status": "probed", "sent": True, "receipt": str(path),
                "requested": receipt["requested"], "effective": receipt["effective"],
                "usage_before": receipt["usage_before"], "usage_after": receipt["usage_after"],
                "bucket": bucket, "canary_text": text[:200],
                "matches_expected": receipt["canary"]["matches_expected"]}, 0
    finally:
        shutil.rmtree(cwd, ignore_errors=True)  # The temp folder this probe created.


def acquire_lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / ".probe.lock"
    for _ in range(2):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return lock
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime < LOCK_STALE_SECONDS:
                    return None
                lock.unlink()  # A stale lock of this tool, older than any probe can run.
            except FileNotFoundError:
                continue
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lane", action="append", default=[], help="model@effort; default: every ranked Codex lane")
    parser.add_argument("--force", action="store_true", help="Probe even when a fresh receipt exists")
    parser.add_argument("--dry-run", action="store_true", help="Run the D-74 gate only; send nothing")
    parser.add_argument("--state-dir", type=Path, help="Receipt folder (default: %%LOCALAPPDATA%%/SimonK/vibe/codex-probe)")
    args = parser.parse_args(argv)
    import routing
    now = utc_now()
    try:
        policy, registry = orchestrate.load_task_fit_policy(), load_registry()
        directory = args.state_dir or codex_receipts.state_dir()
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": "SETUP_FAILED", "detail": type(exc).__name__}))
        return 2
    if not codex_receipts.policy_current(policy, now):
        print(json.dumps({"error": "TASK_POLICY_NOT_CURRENT"}))
        return 2
    ranked = codex_receipts.ranked_codex_lanes(policy, registry, routing.WITHDRAWN_LANES, routing.EFFORT_PINNED)
    lanes = [tuple(item.split("@", 1)) for item in args.lane] if args.lane else ranked
    unranked = ["@".join(lane) for lane in lanes if lane not in ranked]
    if unranked:
        print(json.dumps({"error": "LANE_NOT_RANKED", "lanes": unranked, "ranked": ["%s@%s" % l for l in ranked]}))
        return 3
    lock = None if args.dry_run else acquire_lock(directory)
    if not args.dry_run and lock is None:
        print(json.dumps({"error": "PROBE_BUSY"}))
        return 3
    results, code = [], 0
    try:
        transport = LiveCodex()
        current = transport.observe(utc_now())
        receipts = codex_receipts.load_receipts(directory)
        for model, effort in lanes:
            efforts = next((m.get("transport_efforts", []) for m in current.get("models", [])
                            if m.get("model") == model), [])
            fresh = [r for r in receipts if r.get("model") == model and r.get("effort") == effort
                     and not codex_receipts.check_receipt(r, current, {"model": model, "transport_efforts": efforts},
                                                          utc_now())]
            if fresh and not args.force:
                results.append({"lane": "%s@%s" % (model, effort), "status": "fresh",
                                "valid_until": fresh[0]["valid_until"]})
                continue
            if args.dry_run:
                reasons, used = gate(current, model, effort)
                results.append({"lane": "%s@%s" % (model, effort), "status": "would-refuse" if reasons else "would-probe",
                                "reasons": reasons, "usage_pct": used})
                code = max(code, 3 if reasons else 0)
                continue
            summary, lane_code = probe_lane(transport, model, effort, directory)
            results.append(summary)
            code = max(code, lane_code)
    except (runtime_collect.CollectorError, OSError, ValueError) as exc:
        results.append({"error": "SETUP_FAILED", "detail": getattr(exc, "code", type(exc).__name__)})
        code = max(code, 2)
    finally:
        if lock is not None:
            lock.unlink()
    print(json.dumps({"checked_at": now, "policy_version": policy["version"], "results": results},
                     ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
