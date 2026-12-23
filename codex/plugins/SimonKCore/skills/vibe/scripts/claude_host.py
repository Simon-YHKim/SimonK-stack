"""Hub D-138: evidence that the current interactive Claude Code session may run a /vibe node itself.

The planner already accepts a `transport=host` candidate, but nothing produced one, so every
Claude route came out NOT_OFFERED. This module builds that candidate from local, non-secret
facts only. It never calls a model, logs in, changes a setting or opens a credentials file.

Facts and where they come from:
- account and plan: `claude auth status --json` (claude.ai first-party login, subscriptionType)
- which session: CLAUDE_CODE_SESSION_ID and CLAUDE_CODE_ENTRYPOINT, exported by Claude Code to
  the tool processes it starts (the collector runs as one of them); the entrypoint must be a
  terminal or desktop session, or (D-139) an Orca chat tab, never a -p or SDK worker run
- model and effort: that session's own transcript, newest main-chain assistant record
  (`message.model`, `requestedModel`, `effort`, `entrypoint`, `timestamp`); CLAUDE_EFFORT must agree
- included usage: the AI Usage Widget statusLine bridge record (Claude Code's documented
  `rate_limits.five_hour` / `seven_day` used_percentage), bound to the same config directory
- model inclusion: INCLUDED_MODELS below, from Anthropic's published plan pages
- other Claude models (D-143): the same session runs them as subagents through its Agent tool
  (`model` alias plus `effort`) on the same login and limits; subagent_candidates() offers them

API-key environment variables are checked by name only; their values are never read or stored.
"""
from __future__ import annotations

import hashlib
import json
import ntpath
import os
import re
from datetime import datetime, timezone
from pathlib import Path

INTERACTIVE_ENTRYPOINTS = frozenset({"cli", "claude-desktop"})  # Same allowlist as ai-debate --host-session.
# D-139: an Orca chat tab runs the session through the Agent SDK on the same plan login, and plan
# logins still draw subscription limits from -p and the SDK (support.claude.com 15036540, paused
# split). The one silent charge there, Fable on usage credits, is held by INCLUDED_MODELS.
# sdk-cli (-p), sdk-ts and sdk-py stay out: nobody is attending those runs.
HOST_ENTRYPOINTS = INTERACTIVE_ENTRYPOINTS | {"orca"}
# Any of these switches Claude Code off the subscription login (D-74 api_fallback_disabled).
API_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "AWS_BEARER_TOKEN_BEDROCK",
           "ANTHROPIC_PROFILE", "ANTHROPIC_FEDERATION_RULE_ID",
           "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
# These can put the host on another login than the stored one `claude auth status` reports, so the
# account and plan evidence would describe the wrong credential (same list as the usage widget's env.ts).
IDENTITY_ENV = ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_OAUTH_REFRESH_TOKEN", "CLAUDE_CODE_OAUTH_SCOPES",
                "CLAUDE_CODE_OAUTH_CLIENT_ID", "CLAUDE_CODE_CUSTOM_OAUTH_URL", "ANTHROPIC_ORGANIZATION_ID")
SESSION_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TAIL_BYTES = 4 * 1024 * 1024
TURN_TTL_SECONDS = 15 * 60  # Same 15-minute window the planner gives every runtime observation.
WINDOWS = ("five_hour", "seven_day")
# research: this session and its Agent-tool subagents carry WebSearch/WebFetch, and blocked public pages
# go through insane-search (D-145), so the host and its subagents can take RESEARCH steps.
CAPABILITIES = ["code", "reasoning", "writing", "vision", "research"]
EFFORT_TIER = {"low": 1, "medium": 2, "high": 3, "xhigh": 3, "max": 3}
MODEL_TIER_CAP = {"claude-haiku-5-5": 2}  # Configured: the small model never takes critical work.
BRIDGE_DEFAULT_MARKER = "~/.claude default"  # aiuw-claude-bridge.cjs keyForConfigDir(null)

# Positive inclusion evidence for interactive Claude Code on a claude.ai plan (D-74 model_included).
# A model or plan missing here stays unverified. Facts expire after FACT_TTL_DAYS like the registry's.
FACT_TTL_DAYS = 7
ATTENDED = sorted(INTERACTIVE_ENTRYPOINTS)
INCLUDED_MODELS: dict[str, dict] = {
    # D-153: model-config's default table reads "Pro, Max, Ultra, Team, and Anthropic API | Opus 5.6" and its native
    # 1M window needs no [1m] (Opus 4.7 and later); "Use Claude Code v2.1.354 or later with Opus 5.6 and Sonnet 5.6".
    # Read 2026-12-23 08:17:02 KST, HTTP 200 (model-config.md).
    "claude-opus-5-6": {"plans": ["pro", "max", "ultra", "team"],
                        "checked_at": "2026-12-23T08:17:02+09:00",
                        "source": "https://code.claude.com/docs/en/model-config"},
    # "The session and weekly limits are shared across all models" and "The Opus and Sonnet limits each apply only
    # to requests to that model family" (errors). Re-read 2026-12-23 08:17:02 KST, HTTP 200 (errors.md).
    "claude-sonnet-5-6": {"plans": ["pro", "max", "ultra", "team", "enterprise"],
                          "checked_at": "2026-12-23T08:17:02+09:00",
                          "source": "https://code.claude.com/docs/en/errors"},
    # Opus 5.5 is still Active (legacy) and Enterprise's default; the same shared-limit sentences cover it, and it
    # is reached by its exact ID (the opus alias means Opus 5.6 from 2.1.354). Re-read 2026-12-23 08:17:02 KST.
    "claude-opus-5-5": {"plans": ["pro", "max", "ultra", "team", "enterprise"],
                        "checked_at": "2026-12-23T08:17:02+09:00",
                        "source": "https://code.claude.com/docs/en/errors"},
    "claude-sonnet-5-5": {"plans": ["pro", "max", "ultra", "team", "enterprise"],
                          "checked_at": "2026-12-23T08:17:02+09:00",
                          "source": "https://code.claude.com/docs/en/errors"},
    # Max and Ultra: "Fable models are included as a standard part of your plan" and "You can use up to 50% of
    # your weekly usage limits on Fable models at no extra cost"; past that, usage credits. Pro and standard
    # seats: not in the plan's limits. Re-read 2026-12-23 08:25:41 KST, HTTP 200. seven_day counts every model, so
    # below 50% there the Fable share is below 50% too; an unattended run (-p, SDK, Orca tab) is refused
    # because it would not ask before credits.
    "claude-fable-5-2": {"plans": ["max", "ultra"], "checked_at": "2026-12-23T08:25:41+09:00",
                         "source": "https://support.claude.com/en/articles/15424964",
                         "weekly_share_pct": 50, "entrypoints": ATTENDED},
}
# Subagent-only inclusion (D-150): sub-agents "send their own requests, which count toward the same usage limits
# as your main conversation", and the built-in claude-code-guide and web-fetch subagents run on Haiku (sub-agents).
# No page states plan inclusion for Haiku as the main model, so the host transport still has no fact for it.
SUBAGENT_INCLUDED_MODELS: dict[str, dict] = {
    # Re-read 2026-12-23 08:17:02 KST, HTTP 200 (sub-agents.md): "It also sends its own requests, which count
    # toward the same [usage limits] as your main conversation."
    "claude-haiku-5-5": {"plans": ["pro", "max", "ultra", "team", "enterprise"],
                         "checked_at": "2026-12-23T08:17:02+09:00",
                         "source": "https://code.claude.com/docs/en/sub-agents"},
}
# Known gaps, shown in the evidence instead of a bare "no fact".
NOT_INCLUDED = {
    "claude-haiku-5-5": "no published per-plan inclusion statement for Haiku as the main model (checked 2026-12-23)",
}
# D-143/D-150: models this session may run as subagents (Agent tool `model` alias) and the efforts it can pass.
# D-153: an alias names a model only on the Claude Code versions that resolve it to that model (model-config:
# "v2.1.354 | `opus` resolves to Opus 5.6 and `sonnet` to Sonnet 5.6"; fable is Fable 5.2 from 2.1.321, haiku is
# Haiku 5.5 on the Anthropic API from 2.1.293). Measured 2026-12-23 08:22 KST: a 2.1.353 session's opus and sonnet
# subagents ran claude-opus-5-5 and claude-sonnet-5-5, a 2.1.356 session's ran claude-opus-5-6 and claude-sonnet-5-6.
# A host whose version is unknown or outside a model's range gets no candidate for that model.
SUBAGENT_ALIASES = {"claude-opus-5-6": "opus", "claude-sonnet-5-6": "sonnet", "claude-fable-5-2": "fable",
                    "claude-haiku-5-5": "haiku"}
ALIAS_VERSIONS = {"claude-opus-5-6": ((2, 1, 354), None), "claude-sonnet-5-6": ((2, 1, 354), None),
                  "claude-fable-5-2": ((2, 1, 321), None), "claude-haiku-5-5": ((2, 1, 293), None)}
# Bounded parts: an unbounded run of digits would hit int()'s digit limit (ValueError) instead of None.
VERSION_RE = re.compile(r"(\d{1,9})\.(\d{1,9})\.(\d{1,9})")
AGENT_EFFORTS = ("low", "medium", "high", "xhigh", "max")
# The effort a subagent candidate offers by default. D-150: the planner adds one copy per effort a ranked seat
# asks for (orchestrate.ranked_effort_variants), so a high or medium seat runs at that effort.
SUBAGENT_EFFORT = "xhigh"


class HostError(Exception):
    def __init__(self, code):
        super().__init__(code)  # A fixed code only; never provider text or paths.
        self.code = code


def opaque(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def iso(value):
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            number = value / 1000 if value > 1e12 else value
            return datetime.fromtimestamp(number, timezone.utc).isoformat()
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.isoformat() if parsed.tzinfo else None
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def age_seconds(stamp, now):
    return (datetime.fromisoformat(now) - datetime.fromisoformat(stamp)).total_seconds()


def bridge_keys(config_dir, custom_dir):
    """Keys aiuw-claude-bridge.cjs may have used for this profile, exact path first."""
    keys = []
    if isinstance(config_dir, str) and config_dir.strip():
        full = ntpath.normpath(config_dir.strip()).replace("/", "\\")
        full = full.rstrip("\\") if len(full) > 3 else full
        keys.append(hashlib.sha256(full.lower().encode("utf-8")).hexdigest()[:16])
    if not custom_dir:
        keys.append(hashlib.sha256(BRIDGE_DEFAULT_MARKER.encode("utf-8")).hexdigest()[:16])
    return keys


def latest_turn(lines, session_id):
    """Newest main-chain assistant record of this session, read from the end."""
    for line in reversed(lines):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict) or record.get("type") != "assistant" or record.get("isSidechain"):
            continue
        message = record.get("message")
        if record.get("sessionId") != session_id or not isinstance(message, dict):
            continue
        if isinstance(message.get("model"), str) and message["model"].startswith("claude-"):
            return record
    return None


def read_tail(path, limit=TAIL_BYTES):
    with open(path, "rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        handle.seek(max(0, size - limit))
        data = handle.read()
    # D-140: JSON Lines records end at "\n" only. str.splitlines() also breaks at U+2028, U+2029 and
    # NEL, which JSON.stringify leaves raw inside strings, so the newest turn could be skipped.
    lines = [line.rstrip("\r") for line in data.decode("utf-8", errors="replace").split("\n")]
    lines = [line for line in lines if line]
    return lines[1:] if size > limit else lines


def usage(records, keys, now):
    """(used_pct, observed_at, evidence, expires_at, seven_day_pct) from the freshest matching bridge record.

    Unknown values are None.

    Both the exact-path key and the default marker can have a file; a leftover one must not hide a
    newer reading, so every matching record is read and the latest capture wins.
    """
    if isinstance(records, dict) or records is None:
        records = [records]
    readings = [reading(record, keys, now) for record in records]
    dated = [r for r in readings if r[1] is not None]
    if not dated:
        return readings[0] if readings else (None, None, "bridge record missing", None, None)
    return max(dated, key=lambda r: (r[1], -1 if r[0] is None else r[0]))


def reading(record, keys, now):
    if not isinstance(record, dict) or record.get("v") != 1 or record.get("configDirHash") not in keys:
        return None, None, "bridge record missing or bound to another profile", None, None
    limits = record.get("rate_limits") if isinstance(record.get("rate_limits"), dict) else {}
    used, seen, resets_at = [], [], []
    for name in WINDOWS:
        window = limits.get(name)
        if not isinstance(window, dict):
            return None, None, "bridge lacks " + name, None, None
        pct, resets, captured = window.get("used_percentage"), window.get("resets_at"), iso(window.get("captured_at"))
        if (isinstance(pct, bool) or not isinstance(pct, (int, float)) or not 0 <= pct <= 100 or captured is None
                or not isinstance(resets, (int, float)) or resets <= datetime.fromisoformat(now).timestamp()):
            return None, captured, name + " unobserved since its reset", None, None  # Reset passed: unknown, not zero.
        used.append(float(pct))
        seen.append(captured)
        resets_at.append(iso(resets))
    # The reading describes the current windows only: it expires at the earliest reset.
    return (max(used), min(seen), "statusLine rate_limits five_hour/seven_day via AI Usage Widget bridge",
            min(resets_at), used[WINDOWS.index("seven_day")])


def observe(env, auth, transcript_lines, bridge_records, settings, now):
    """Pure evidence check. Returns an observation; raises HostError when this is no usable host."""
    session_id = env.get("CLAUDE_CODE_SESSION_ID", "")
    if env.get("CLAUDECODE") != "1" or not SESSION_RE.fullmatch(session_id):
        raise HostError("host-session-unknown")
    if env.get("CLAUDE_CODE_ENTRYPOINT") not in HOST_ENTRYPOINTS:
        raise HostError("host-not-interactive")  # -p bills Fable to usage credits without asking.
    if any(env.get(name) for name in IDENTITY_ENV):
        raise HostError("host-identity-override")  # auth status would describe the stored login instead.
    if not isinstance(auth, dict) or auth.get("loggedIn") is not True:
        raise HostError("host-logged-out")
    if auth.get("authMethod") != "claude.ai" or auth.get("apiProvider") != "firstParty":
        raise HostError("host-not-subscription")
    if transcript_lines is None:
        raise HostError("host-transcript-missing")
    turn = latest_turn(transcript_lines, session_id)
    if turn is None:
        raise HostError("host-turn-missing")
    turn_at = iso(turn.get("timestamp"))
    if turn_at is None or not 0 <= age_seconds(turn_at, now) <= TURN_TTL_SECONDS:
        raise HostError("host-turn-stale")
    if turn.get("entrypoint") not in HOST_ENTRYPOINTS:
        raise HostError("host-not-interactive")
    model, requested = turn["message"]["model"], turn.get("requestedModel")
    if requested is not None and requested != model:
        raise HostError("host-model-mismatch")  # A fallback answered; the session is not on its model.
    effort = turn.get("effort")
    if effort not in EFFORT_TIER:
        raise HostError("host-effort-unknown")
    if env.get("CLAUDE_EFFORT") and env["CLAUDE_EFFORT"] != effort:
        raise HostError("host-effort-mismatch")
    api_env = sorted(name for name in API_ENV if env.get(name))
    layers = settings if isinstance(settings, list) else [settings]
    helper = any(isinstance(layer, dict) and bool(layer.get("apiKeyHelper")) for layer in layers)
    email = auth.get("email")
    account_ref = opaque("claude", auth.get("configDirectory"), email.strip()) if isinstance(email, str) and email.strip() else None
    keys = bridge_keys(auth.get("configDirectory"), bool(env.get("CLAUDE_CONFIG_DIR")))
    used, used_at, used_note, used_until, seven_day = usage(bridge_records, keys, now)
    return {"surface": "claude", "source": "claude-host-session", "transport": "host", "state": "ok",
            "observed_at": now, "host_ref": opaque("claude-host", session_id), "account_ref": account_ref,
            "account_verified": account_ref is not None, "plan": auth.get("subscriptionType"),
            "plan_tier": auth.get("planTier"), "model": model, "effort": effort, "turn_at": turn_at,
            "entrypoint": turn["entrypoint"], "cli_version": cli_version(turn.get("version")),
            "api_env": api_env, "api_key_helper": helper,
            "quota": {"used_pct": used, "observed_at": used_at, "expires_at": used_until, "note": used_note,
                      "seven_day_pct": seven_day}}


def inclusion(model, plan, plan_tier, now, entrypoint=None, seven_day=None, transport="host"):
    fact = INCLUDED_MODELS.get(model) or (SUBAGENT_INCLUDED_MODELS.get(model) if transport == "host-subagent" else None)
    if not fact:
        return False, NOT_INCLUDED.get(model, "no published inclusion fact for " + model)
    if not 0 <= age_seconds(fact["checked_at"], now) <= FACT_TTL_DAYS * 86400:
        return False, "inclusion fact for %s is older than %d days; re-read %s" % (model, FACT_TTL_DAYS, fact["source"])
    if plan not in fact["plans"] and plan_tier not in fact["plans"]:
        return False, "%s is not listed for plan %s" % (model, plan_tier or plan)
    if "entrypoints" in fact and entrypoint not in fact["entrypoints"]:
        return False, "%s counts as included only in an attended session, not entrypoint %s (%s)" % (
            model, entrypoint, fact["source"])
    share = fact.get("weekly_share_pct")
    if share is not None and (seven_day is None or seven_day >= share):
        return False, "%s is included up to %d%% of the weekly limit; seven_day is %s (%s)" % (
            model, share, "unobserved" if seven_day is None else "%g%%" % seven_day, fact["source"])
    return True, fact["source"]


def candidate(observation, registry):
    """Planner candidate for this session, or None. Missing proof stays visible as a plan reason."""
    if not isinstance(observation, dict) or observation.get("state") != "ok":
        return None
    facts = {m["id"]: m for m in registry["models"]}
    model, effort = observation["model"], observation["effort"]
    fact = facts.get(model)
    if not fact or fact.get("surface") != "claude":
        return None
    # The helper cannot change a running host: every demand maps to the effort it runs at.
    return build(observation, model, fact, "host", [effort], effort, effort, [])


def cli_version(value):
    """(major, minor, patch) from the transcript's Claude Code version, or None when it is missing or odd."""
    match = VERSION_RE.fullmatch(value) if isinstance(value, str) else None
    return tuple(int(part) for part in match.groups()) if match else None


def alias_resolves(model, version):
    """D-153: True only when this Claude Code version resolves the model's alias to that exact model."""
    low, high = ALIAS_VERSIONS.get(model, (None, None))
    if version is None or low is None:
        return False
    return tuple(version) >= low and (high is None or tuple(version) < high)


def subagent_candidates(observation, registry):
    """D-143: the other Claude models this session can run as subagents, each with its own evidence."""
    if not isinstance(observation, dict) or observation.get("state") != "ok":
        return []
    facts = {m["id"]: m for m in registry["models"]}
    version = observation.get("cli_version")
    found = []
    for model, alias in SUBAGENT_ALIASES.items():
        fact = facts.get(model)
        if not fact or fact.get("surface") != "claude" or not alias_resolves(model, version):
            continue
        efforts = [e for e in AGENT_EFFORTS if e in (fact.get("api_efforts") or [])]
        note = ("subagent: this session's Agent tool runs %s (model %s on Claude Code %s, effort %s); subagent requests "
                "count toward the same usage limits (https://code.claude.com/docs/en/sub-agents)"
                % (model, alias, ".".join(map(str, version)), SUBAGENT_EFFORT))
        c = build(observation, model, fact, "host-subagent", efforts, SUBAGENT_EFFORT, None, [note])
        c["agent_model"] = alias
        found.append(c)
    return found


def build(observation, model, fact, transport, transport_efforts, effort, effective, extra_evidence):
    included, why = inclusion(model, observation["plan"], observation["plan_tier"], observation["observed_at"],
                              observation.get("entrypoint"), observation["quota"].get("seven_day_pct"), transport)
    no_fallback = not observation["api_env"] and not observation["api_key_helper"]
    account = observation["account_ref"]
    evidence = ["claude auth status --json: claude.ai firstParty, plan %s" % (observation["plan_tier"] or observation["plan"]),
                "session transcript newest main-chain turn %s: model %s, effort %s, entrypoint %s"
                % (observation["turn_at"], model, effort, observation.get("entrypoint", "unknown")),
                "inclusion: " + why,
                "api fallback: " + ("none (no API env, no apiKeyHelper)" if no_fallback
                                    else "present: " + ", ".join(observation["api_env"] + (["apiKeyHelper"] if observation["api_key_helper"] else [])))]
    evidence += extra_evidence
    tier = min(EFFORT_TIER[effort], MODEL_TIER_CAP.get(model, 3))
    quota = observation["quota"]
    kind = "host" if transport == "host" else "subagent"
    return {"id": "claude:%s:%s" % (kind, model), "surface": "claude", "transport": transport,
            "host_ref": observation["host_ref"], "model": model, "resolved_model": model,
            "requested_model": model, "lifecycle": fact["lifecycle"], "available": True,
            "observed_at": observation["turn_at"], "evidence": "; ".join(evidence),
            "capabilities": list(CAPABILITIES), "quality_tier": tier, "resource_rank": 1,
            "provider_efforts": list(fact.get("api_efforts") or []), "transport_efforts": list(transport_efforts),
            "effort_by_demand": dict.fromkeys(("routine", "reasoning", "critical"), effort),
            "requested_effort": effort, "effective_effort": effective,
            "billing": {"mode": "subscription", "verified": account is not None, "account_ref": account,
                        "auth_method": "claude.ai", "model_included": included, "included_model": model if included else None,
                        "api_fallback_disabled": no_fallback, "observed_at": observation["observed_at"],
                        "evidence": evidence},
            "quota": {"used_pct": quota["used_pct"], "observed_at": quota["observed_at"],
                      "expires_at": quota["expires_at"],
                      "bucket": "claude:five_hour,seven_day", "account_ref": account, "surface": "claude",
                      "transport": transport, "state": "observed" if quota["used_pct"] is not None else "unobserved",
                      "evidence": quota["note"]}}


def local_inputs(env, auth):
    """Read the transcript tail, bridge record and user settings for observe(). Paths come from auth."""
    session_id = env.get("CLAUDE_CODE_SESSION_ID", "")
    lines = None
    projects = auth.get("projectsDirectory") if isinstance(auth, dict) else None
    if SESSION_RE.fullmatch(session_id) and isinstance(projects, str) and projects:
        matches = sorted(Path(projects).glob("*/" + session_id + ".jsonl"))
        if len(matches) == 1:
            lines = read_tail(matches[0])
    records, settings = [], None
    local = env.get("LOCALAPPDATA")
    if local and isinstance(auth, dict):
        for key in bridge_keys(auth.get("configDirectory"), bool(env.get("CLAUDE_CONFIG_DIR"))):
            path = Path(local) / "AIUsageWidget" / "bridge" / "claude" / (key + ".json")
            if path.is_file() and path.stat().st_size <= 256 * 1024:
                records.append(json.loads(path.read_text(encoding="utf-8-sig")))
    # User settings plus project and local settings from the host's working directory upward
    # (the collector runs as the host's Bash tool process, so its cwd is the host's).
    config = auth.get("configDirectory") if isinstance(auth, dict) else None
    paths = [Path(config) / "settings.json"] if isinstance(config, str) else []
    for folder in [Path.cwd(), *Path.cwd().parents]:
        paths += [folder / ".claude" / "settings.json", folder / ".claude" / "settings.local.json"]
    settings = [json.loads(path.read_text(encoding="utf-8-sig")) for path in dict.fromkeys(paths) if path.is_file()]
    return lines, records, settings
