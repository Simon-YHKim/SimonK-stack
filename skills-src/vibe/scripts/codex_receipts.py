#!/usr/bin/env python3
"""Codex CLI probe receipts: validation and planner binding, no I/O beyond reading receipts.

A receipt (written by codex_probe.py) proves that one tiny, tool-free `codex exec`
turn ran for one (model, effort) on this ChatGPT subscription login, which usage
bucket the turn drew from, and which model and effort the CLI's own rollout
recorded. runtime_collect binds a fresh, matching receipt to its metadata
observation; the planner and execute_codex_cli still gate every dispatch on live
included usage (D-74). A missing, stale or mismatched receipt changes nothing.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA_VERSION = 1
KIND = "vibe-codex-probe"
# 24 hours, or sooner when the CLI version or the model catalog changes. The planner
# re-reads usage every 15 minutes anyway; the receipt only has to attest the
# account, model, effort and bucket binding, which a CLI or catalog update can move.
VALIDITY = timedelta(hours=24)
PENDING = ("generation-probe", "model-billing", "model-quota-binding", "task-policy")
PROBE_CLEARS = frozenset(PENDING[:3])
DEMANDS = ("routine", "reasoning", "critical")
EFFORT_ORDER = ("none", "low", "medium", "high", "xhigh", "max")
EFFORT_TIER = {"none": 1, "low": 1, "medium": 2, "high": 3, "xhigh": 3, "max": 3}
# The exec lane is text in, text out: no browsing, no image input, no tools.
CAPABILITIES = ("code", "reasoning", "writing")
CANARY_EXPECTED = "VIBE-CANARY-OK"
CANARY_PROMPT = ("This is an automated connectivity check. Do not run commands, read files or use any tool. "
                 "Reply with exactly this one line and nothing else: " + CANARY_EXPECTED)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\Z")
MAX_RECEIPTS = 64
MAX_RECEIPT_BYTES = 256 * 1024


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timestamp without timezone")
    return result


def state_dir(env=None):
    """%LOCALAPPDATA%/SimonK/vibe/codex-probe, the vibe state convention (runs.sqlite3 lives beside it)."""
    env = os.environ if env is None else env
    base = env.get("LOCALAPPDATA") if os.name == "nt" else (
        env.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state"))
    if not base or not os.path.isabs(base):
        raise OSError("user state folder unavailable")
    return Path(base) / "SimonK" / "vibe" / "codex-probe"


def receipt_path(directory, model, effort):
    if not NAME.fullmatch(model or "") or effort not in EFFORT_ORDER:
        raise ValueError("invalid lane")
    return Path(directory) / ("%s@%s.json" % (model, effort))


def catalog_digest(models):
    """Digest of the observed Codex catalog: any added, removed or re-efforted model changes it."""
    rows = sorted((m["model"], sorted(m.get("transport_efforts", []))) for m in models
                  if isinstance(m, dict) and isinstance(m.get("model"), str))
    return hashlib.sha256(json.dumps(rows).encode("utf-8")).hexdigest()


def policy_current(policy, now):
    try:
        return (isinstance(policy, dict) and policy.get("status") == "active"
                and instant(policy["checked_at"]) <= instant(now) <= instant(policy["valid_until"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def ranked_codex_lanes(policy, registry, withdrawn=(), pinned=None):
    """(model, effort) pairs the task-fit table ranks on Codex, minus owner-withdrawn lanes."""
    codex = {m["id"] for m in registry.get("models", []) if m.get("surface") == "codex"}
    pinned, lanes, bare = pinned or {}, set(), set()
    for entries in policy.get("profiles", {}).values():
        for entry in entries:
            model = entry.get("model")
            if model not in codex or model in withdrawn:
                continue
            efforts = entry.get("efforts")
            if efforts:
                lanes.update((model, effort) for effort in efforts)
            else:
                bare.add(model)
    for model in bare - {m for m, _ in lanes}:
        lanes.add((model, pinned.get(model, "xhigh")))
    return sorted(lanes)


def ranked_codex_models(policy, registry, now, withdrawn=()):
    if not policy_current(policy, now):
        return set()
    return {model for model, _ in ranked_codex_lanes(policy, registry, withdrawn)}


def load_receipts(directory):
    """Every readable receipt in the folder; unreadable or oversized files are skipped, never trusted."""
    folder = Path(directory)
    if not folder.is_dir():
        return []
    result = []
    for path in sorted(folder.glob("*@*.json"))[:MAX_RECEIPTS]:
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_RECEIPT_BYTES:
                continue
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError):
            continue
        if isinstance(value, dict):
            result.append(value)
    return result


def bucket_usage(observation, bucket):
    """(used_pct or None, windows) for one bucket; one unmeasured window leaves usage unknown."""
    windows = [w for w in observation.get("quota_windows", []) if w.get("bucket") == bucket]
    known = bool(windows) and all(w.get("state") == "observed" and type(w.get("used_pct")) in (int, float)
                                  for w in windows)
    return (max(w["used_pct"] for w in windows) if known else None), windows


def check_receipt(receipt, observation, candidate, now):
    """Reasons a receipt cannot vouch for this candidate now; empty means it can."""
    reasons = []
    try:
        model, effort = receipt["model"], receipt["effort"]
        effective, requested, canary = receipt["effective"], receipt["requested"], receipt["canary"]
        if (receipt.get("schema_version") != SCHEMA_VERSION or receipt.get("kind") != KIND
                or not isinstance(effective, dict) or not isinstance(requested, dict)
                or not isinstance(canary, dict)):
            return ["RECEIPT_SHAPE"]
        if model != candidate.get("model"):
            reasons.append("RECEIPT_MODEL_MISMATCH")
        if (requested.get("model") != model or requested.get("effort") != effort
                or effective.get("model") != model or effective.get("effort") != effort):
            reasons.append("RECEIPT_EFFECTIVE_MISMATCH")
        if (receipt.get("result") != "answered" or receipt.get("tool_free") is not True
                or canary.get("non_empty") is not True or not str(canary.get("text", "")).strip()):
            reasons.append("RECEIPT_NOT_ANSWERED")
        if (not observation.get("account_verified") or not observation.get("account_ref")
                or receipt.get("account_ref") != observation.get("account_ref")
                or receipt.get("profile_ref") != observation.get("profile_ref")):
            reasons.append("RECEIPT_ACCOUNT_MISMATCH")
        if (receipt.get("auth_method") != "chatgpt" or receipt.get("billing_mode") != "subscription"
                or observation.get("auth", {}).get("method") != "chatgpt"
                or observation.get("billing", {}).get("mode") != "subscription"):
            reasons.append("RECEIPT_BILLING_UNVERIFIED")
        if receipt.get("catalog_sha256") != catalog_digest(observation.get("models", [])):
            reasons.append("RECEIPT_CATALOG_CHANGED")
        if not observation.get("cli_version") or receipt.get("cli_version") != observation.get("cli_version"):
            reasons.append("RECEIPT_CLI_CHANGED")
        start, end, current = instant(receipt["probed_at"]), instant(receipt["valid_until"]), instant(now)
        if not start <= current < end or end - start > VALIDITY:
            reasons.append("RECEIPT_STALE")
        bucket = receipt.get("quota_bucket")
        if not isinstance(bucket, str) or not NAME.fullmatch(bucket) or not bucket_usage(observation, bucket)[1]:
            reasons.append("RECEIPT_BUCKET_UNOBSERVED")
        if effort not in candidate.get("transport_efforts", []):
            reasons.append("RECEIPT_EFFORT_UNSUPPORTED")
    except (KeyError, TypeError, ValueError, AttributeError):
        return ["RECEIPT_SHAPE"]
    return reasons


def bind(candidate, observation, receipts, ranked_models, now):
    """Turn a metadata-only Codex CLI candidate into an evidenced one when fresh receipts match."""
    c = copy.deepcopy(candidate)
    mine = [r for r in receipts if isinstance(r, dict) and r.get("model") == c.get("model")]
    checked = [(r, check_receipt(r, observation, c, now)) for r in mine]
    valid = [r for r, reasons in checked if not reasons]
    if not valid:
        c["probe"] = {"status": "stale-or-mismatched" if mine else "missing",
                      "reasons": sorted({x for _, reasons in checked for x in reasons})}
        return c
    buckets = {r["quota_bucket"] for r in valid}
    if len(buckets) != 1:
        c["probe"] = {"status": "stale-or-mismatched", "reasons": ["RECEIPT_BUCKET_CONFLICT"]}
        return c
    bucket = buckets.pop()
    used, windows = bucket_usage(observation, bucket)
    efforts = sorted({r["effort"] for r in valid}, key=EFFORT_ORDER.index)
    preferred = "xhigh" if "xhigh" in efforts else efforts[-1]
    ends = [r["valid_until"] for r in valid] + [w["resets_at"] for w in windows if w.get("resets_at")]
    expires = min(ends, key=instant)
    now_seen, account, model = observation["observed_at"], observation["account_ref"], c["model"]
    probes = ["%s@%s thread %s at %s" % (model, r["effort"], str(r.get("thread_id", ""))[:8], r["probed_at"])
              for r in valid]
    evidence = ("%s:account/read+account/rateLimits/read; codex-probe %s; rollout model/effort matched; "
                "bucket %s; account, profile, catalog and cli %s matched; child_env passes no API key (D-74)"
                % (observation["source"], ", ".join(probes), bucket, observation.get("cli_version")))
    billing = copy.deepcopy(observation["billing"])
    billing.update(mode="subscription", verified=True, auth_method="chatgpt", account_ref=account,
                   api_fallback_disabled=True, model_included=True, included_model=model,
                   observed_at=now_seen, evidence=evidence)
    pending = [p for p in c.get("pending_evidence", []) if p not in PROBE_CLEARS]
    if model in ranked_models:
        pending = [p for p in pending if p != "task-policy"]
    # Efforts stay the fresh catalog's: billing and the bucket are per model, and the KOREAN_PROSE
    # length ladder (D-143) runs below the ranked effort. probe.efforts names what actually ran.
    c.update(effort_by_demand=dict.fromkeys(DEMANDS, preferred), capabilities=list(CAPABILITIES),
             quality_tier=EFFORT_TIER[preferred], resource_rank=1, resolved_model=model,
             evidence=evidence, billing=billing, pending_evidence=pending, available=not pending,
             quota={"used_pct": used, "observed_at": now_seen, "expires_at": expires, "bucket": bucket,
                    "account_ref": account, "surface": "codex", "transport": "cli",
                    "state": "observed" if used is not None else "unobserved", "evidence": evidence},
             probe={"status": "bound", "efforts": efforts,
                    "receipts": [{"effort": r["effort"], "probed_at": r["probed_at"],
                                  "valid_until": r["valid_until"]} for r in valid]})
    return c
