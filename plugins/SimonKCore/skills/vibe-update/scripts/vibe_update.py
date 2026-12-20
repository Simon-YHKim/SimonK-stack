#!/usr/bin/env python3
"""vibe-update: what changed for the /vibe stack on this PC, and the safe updates.

check (default) reads only. It writes one state file, vibe-update.json under
%LOCALAPPDATA%/SimonK/vibe (check_tooling.py keeps its own Orca skill snapshot and
model_watch.py its lock file; those belong to /vibe).

apply runs the same check, then only these actions:
  - scripts/windows/update-local.ps1 -Apply -Selftest from the reviewed origin/main
    bytes, when update-local's own preview has work (main ahead of the installed
    commit, or a physical copy that differs) or a ~/.claude/skills copy drifted,
    and every check run on that main commit is green;
  - orca_skills.py --sync, when Orca's dry-run plans an update;
  - for an installed plugin skill (insane-search): point the stable junction at the
    newest cache version and recreate missing or broken vendor links. Links only:
    a real folder is never deleted or replaced.
It never re-pins gstack, hand-copies a skill, installs a vendor CLI or plugin, or edits routing.

update-clis (D-152) runs only the vendors' own updaters: `claude update`, `codex update`,
`agy update` (Grok is out, D-151). After a Codex version change it re-runs /vibe's
codex_probe.py, whose receipts are bound to the CLI version; after agy it checks that the
`agy usage` command /vibe reads quota with is there. The scheduled task SimonK-VendorCliUpdate-<user>
that update-local.ps1 -Apply registers runs it every six hours with no window. It writes
vibe-cli-update.json beside vibe-update.json.

Every child process gets AGY_CLI_DISABLE_AUTO_UPDATE=true. Unknown stays unknown.
Exit: 0 nothing changed, 1 something changed, 2 something could not be checked,
3 an apply action (or a vendor updater) failed.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # Never add bytecode to a receipt-verified skill tree.

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

SCHEMA = 1
SKILL_ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))
SOON = timedelta(hours=48)
AREAS = (("simonk_stack", "SimonK-stack"), ("gstack", "gstack 업스트림"), ("orca", "Orca"),
         ("models", "모델·카탈로그"), ("vendor_cli", "벤더 CLI"), ("skill_copies", "스킬 실사본"),
         ("third_party", "외부 스킬 고정"), ("plugins", "외부 플러그인"))
AREA_IDS = tuple(a for a, _ in AREAS)
SKILL_HOMES = (".claude/skills", ".agents/skills", ".codex/skills")
CLAUDE_HOME = ".claude/skills"
CHILD_ENV = {"AGY_CLI_DISABLE_AUTO_UPDATE": "true", "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1"}
VENDORS = ("claude", "codex", "agy", "grok")
CATALOG_SURFACES = ("codex", "antigravity", "grok")  # Claude Code has no model-list command.
COLLECT_SURFACES = ("codex", "grok")  # agy's raw `agy models` list is read directly (no /usage call).
# D-152: the vendors' own updaters; nothing else is installed. Grok is out (D-151).
CLI_UPDATERS = (("claude", ("update",)), ("codex", ("update",)), ("agy", ("update",)))
CLI_UPDATE_TIMEOUT = 900
CODEX_NPM_PACKAGE = "@openai/codex"
CLI_STATE = "vibe-cli-update.json"
CLI_HISTORY = 50
# agy prints its help on stderr; an agy without the subcommand prints its general help instead.
# agy names itself as it was started: "agy", "agy.exe" or "agy.EXE" (shutil.which takes the PATHEXT case),
# sometimes with its folder, so the name, extension and case are free.
AGY_USAGE_HELP = re.compile(r"Usage:\s+(?:\S*[\\/])?agy(?:\.exe)?\s+usage\b", re.IGNORECASE)
CONTROL = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|[\x00-\x08\x0b-\x1f\x7f]")
EFFORT_SUFFIX = re.compile(r"-(?:minimal|low|medium|high|xhigh|max)$")
SLUG = re.compile(r"[a-z0-9][a-z0-9._-]{0,120}$")
# agy's built-in planner+executor modes (a Carbon/Neon/Argon planner with Hydrogen executing), not models.
AGY_MODE = re.compile(r"gemini-pro-orchestrator(?:-[a-z0-9]+)*$")
AGY_MODE_HEADING = "agy 전용 모드 (계획+실행 묶음, 순위표 밖)"
AGY_MODE_REASON = "/vibe 가 오케스트레이터이고 agy 레인은 읽기 전용 브리프라 쓰지 않음"
VERSION_RE = re.compile(r"(\d+\.\d+\.\d+(?:\.\d+)?)")
STABLE_TAG = re.compile(r"v?\d+(?:\.\d+)+$")
GITHUB = re.compile(r"(?:https?://github\.com/|git@github\.com:)([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$")
HEX40 = re.compile(r"[0-9a-f]{40}$")
PIN_NAME = re.compile(r"(?i)^\.?(?:upstream(?:[-_.]?(?:pin|lock))?|vendor[-_.]?pin|pin)"
                      r"\.(?:json|ya?ml|toml|txt)$")
PYCACHE = re.compile(r"(^|/)__pycache__/[^/]+\.pyc$")
# Installed plugins whose only home is the plugin itself (not vendored in skills-src).
WATCHED_PLUGINS = (
    {"skill": "insane-search", "key": "insane-search@gptaku-plugins",
     "repo": "https://github.com/fivetaku/insane-search",
     "update": "claude plugin marketplace update gptaku-plugins → "
               "claude plugin update insane-search@gptaku-plugins → 새 세션",
     # apply keeps a stable junction on the newest cache version and the vendor links on it.
     # ~/.codex/skills gets no link: Codex loads the enabled plugin itself.
     "cache": (".claude", "plugins", "cache", "gptaku-plugins", "insane-search"),
     "stable": ".simonk/outside/insane-search",
     "links": ((".agents/skills", "symlink"), (".grok/skills", "junction"), (".gemini/skills", "junction"),
               (".gemini/antigravity/skills", "junction"))},
)
GREEN = {"success", "neutral", "skipped"}
MAX_ITEMS = 4


# ------------------------------------------------------------------ processes

class Result:
    __slots__ = ("rc", "out", "err")

    def __init__(self, rc, out=b"", err=b""):
        self.rc, self.out, self.err = rc, out, err

    def text(self):
        return self.out.decode("utf-8", "replace")


def hidden_console():
    """Popen options that keep every window hidden when this process has no console (D-152).

    The scheduled update-clis run starts from pythonw. A console child started with CREATE_NO_WINDOW
    would still open a visible window for each console grandchild (npm, the agy installer), so each
    child gets its own hidden console instead, which its children inherit (as tools\\run-hidden.vbs
    does for the agy update task). With a console of our own, children simply share it.
    """
    if os.name != "nt":
        return {}
    try:
        import ctypes
        if ctypes.windll.kernel32.GetConsoleWindow():
            return {}
    except (AttributeError, OSError):
        pass
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 0  # SW_HIDE
    return {"creationflags": subprocess.CREATE_NEW_CONSOLE, "startupinfo": info}


class Runner:
    """The only door to child processes, so tests can replace it."""

    def __init__(self, env=None):
        base = dict(os.environ if env is None else env)
        base.update(CHILD_ENV)
        self.env = base

    def which(self, name):
        return shutil.which(name)

    def run(self, argv, cwd=None, timeout=120):
        argv = [str(a) for a in argv]
        if os.name == "nt" and Path(argv[0]).suffix.lower() in (".cmd", ".bat"):
            argv = ["cmd", "/c"] + argv  # npm shims; argv stays a list, no shell string.
        try:
            p = subprocess.run(argv, cwd=cwd, env=self.env, capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=timeout, check=False, **hidden_console())
        except FileNotFoundError:
            return Result(None, b"", b"not found")
        except subprocess.TimeoutExpired:
            return Result(None, b"", b"timeout")
        except OSError as exc:
            return Result(None, b"", str(exc).encode("utf-8", "replace"))
        return Result(p.returncode, p.stdout, p.stderr)


def parse_json(data):
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig", "replace")
    text = data.strip()
    if not text:
        raise ValueError("empty output")
    try:
        return json.loads(text)
    except ValueError:
        start = text.find("{")
        if start < 0:
            raise
        return json.loads(text[start:])


# ------------------------------------------------------------------ small helpers

def now_kst():
    return datetime.now(KST).replace(microsecond=0)


def instant(value):
    stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timestamp without zone")
    return stamp


def short(sha):
    return sha[:7] if isinstance(sha, str) else "?"


def vtuple(tag):
    """'v1.111.0.0' -> (1, 111, 0, 0); numeric, never lexicographic."""
    match = re.search(r"\d+(?:\.\d+)+", str(tag))
    return tuple(int(x) for x in match.group(0).split(".")) if match else ()


def first_version(text):
    match = VERSION_RE.search(text or "")
    return match.group(1) if match else None


def git_blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def is_link_like(path):
    """Symlinks and Windows junctions (any reparse point) count as links."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def clip(items, limit=MAX_ITEMS):
    items = list(items)
    if len(items) <= limit:
        return ", ".join(items)
    return ", ".join(items[:limit]) + " 외 %d" % (len(items) - limit)


def new_area(area_id):
    return {"area": area_id, "status": "same", "changes": [], "unknown": [], "notes": [], "details": {}}


def settle(area):
    area["status"] = "changed" if area["changes"] else ("unknown" if area["unknown"] else "same")
    return area


def load_module(directory, name):
    """Import a /vibe helper by file path; its own imports resolve in its folder."""
    path = Path(directory) / (name + ".py")
    if not path.is_file():
        raise ImportError(name + ".py missing")
    key = "_vibe_update_%s_%s" % (name, hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:10])
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(directory))
    try:
        spec.loader.exec_module(module)
    finally:
        try:
            sys.path.remove(str(directory))
        except ValueError:
            pass
    sys.modules[key] = module
    return module


# ------------------------------------------------------------------ context

class Context:
    def __init__(self, runner, mode="check", repo=None, plugin_pins=None, vibe_dir=None,
                 home=None, previous=None, now=None):
        self.runner = runner
        self.mode = mode
        self.repo = Path(repo) if repo else None
        self.plugin_pins = plugin_pins
        self.vibe_dir = Path(vibe_dir) if vibe_dir else SKILL_ROOT.parent / "vibe"
        self.home = Path(home) if home else Path.home()
        self.previous = previous or {}
        self.now = now or now_kst()
        self.python = sys.executable
        self.tmp = None
        self.cache = {}

    @property
    def snapshot_prev(self):
        return self.previous.get("snapshot") or {}

    def tool(self, name):
        key = "which:" + name
        if key not in self.cache:
            self.cache[key] = self.runner.which(name)
        return self.cache[key]

    def git(self, *args, timeout=120):
        git = self.tool("git")
        if not git or not self.repo:
            return Result(None, b"", b"git or repo missing")
        return self.runner.run([git, "-C", str(self.repo), *args], timeout=timeout)

    def scripts(self):
        return self.vibe_dir / "scripts"

    def workdir(self):
        if self.tmp is None:
            self.tmp = tempfile.mkdtemp(prefix="vibe-update-")
        return Path(self.tmp)

    def close(self):
        if self.tmp:
            shutil.rmtree(self.tmp, ignore_errors=True)
            self.tmp = None


def main_commit(ctx):
    """Fetch once, then the origin/main commit (cached)."""
    if "main" in ctx.cache:
        return ctx.cache["main"]
    info = {"sha": None, "fetched": False, "error": None}
    if not ctx.repo:
        info["error"] = "SimonK-stack 클론 경로 없음(--repo 로 한 번 지정)"
    elif not ctx.tool("git"):
        info["error"] = "git 없음"
    else:
        info["fetched"] = ctx.git("fetch", "-q", "origin", timeout=300).rc == 0
        r = ctx.git("rev-parse", "--verify", "-q", "origin/main^{commit}")
        sha = r.text().strip() if r.rc == 0 else ""
        if HEX40.match(sha):
            info["sha"] = sha
        else:
            info["error"] = "origin/main 을 읽지 못함"
    ctx.cache["main"] = info
    return info


def read_blob(ctx, commit, path):
    r = ctx.git("cat-file", "blob", "%s:%s" % (commit, path))
    return r.out if r.rc == 0 else None


def skills_index(ctx, commit):
    """{skill: {relative path: blob id or None}} for skills-src at commit."""
    key = "index:" + commit
    if key in ctx.cache:
        return ctx.cache[key]
    r = ctx.git("ls-tree", "-r", "-z", commit, "--", "skills-src/")
    if r.rc != 0:
        ctx.cache[key] = None
        return None
    index = {}
    for entry in r.out.split(b"\0"):
        if not entry or b"\t" not in entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        parts = meta.decode("ascii", "replace").split()
        path = raw_path.decode("utf-8", "replace")
        match = re.match(r"skills-src/([^/]+)/(.+)$", path)
        if not match or len(parts) != 3:
            continue
        ok = parts[1] == "blob" and parts[0] in ("100644", "100755")
        index.setdefault(match.group(1), {})[match.group(2)] = parts[2] if ok else None
    ctx.cache[key] = index
    return index


# ------------------------------------------------------------------ CI and upstream lookups

def github_slug(url):
    match = GITHUB.match((url or "").strip())
    return (match.group(1), match.group(2)) if match else None


def ci_state(ctx, slug, sha):
    """green | pending | failed | unknown, from every check run on the commit."""
    gh = ctx.tool("gh")
    if not gh or not slug or not sha:
        return {"state": "unknown", "reason": "gh 없음" if not gh else "저장소/커밋 미상"}
    r = ctx.runner.run([gh, "api", "repos/%s/%s/commits/%s/check-runs?per_page=100" % (slug[0], slug[1], sha)],
                       timeout=60)
    if r.rc != 0:
        return {"state": "unknown", "reason": "gh api 실패(rc=%s)" % r.rc}
    try:
        runs = parse_json(r.out).get("check_runs") or []
    except ValueError:
        return {"state": "unknown", "reason": "gh 응답 해석 실패"}
    if not runs:
        return {"state": "unknown", "reason": "체크 실행 0건"}
    pending = sorted(c.get("name", "?") for c in runs if c.get("status") != "completed")
    failed = sorted(c.get("name", "?") for c in runs
                    if c.get("status") == "completed" and c.get("conclusion") not in GREEN)
    names = sorted(c.get("name", "?") for c in runs)
    if failed:
        return {"state": "failed", "checks": names, "failed": failed}
    if pending:
        return {"state": "pending", "checks": names, "pending": pending}
    return {"state": "green", "checks": names}


def ls_remote_tags(ctx, url):
    key = "tags:" + url
    if key in ctx.cache:
        return ctx.cache[key]
    git = ctx.tool("git")
    tags = None
    if git:
        r = ctx.runner.run([git, "ls-remote", "--tags", url], timeout=90)
        if r.rc == 0:
            tags = {}
            for line in r.text().splitlines():
                if "\t" not in line:
                    continue
                sha, ref = line.split("\t", 1)
                if not ref.startswith("refs/tags/"):
                    continue
                name = ref[len("refs/tags/"):]
                if name.endswith("^{}"):
                    tags[name[:-3]] = sha  # The peeled commit wins over the tag object.
                else:
                    tags.setdefault(name, sha)
    ctx.cache[key] = tags
    return tags


def latest_release(ctx, url):
    """Newest stable release tag: GitHub's latest release, else the highest stable tag."""
    key = "latest:" + url
    if key in ctx.cache:
        return ctx.cache[key]
    slug = github_slug(url)
    tags = ls_remote_tags(ctx, url)
    result = {"tag": None, "source": None, "commit": None, "error": None}
    gh = ctx.tool("gh")
    if gh and slug:
        r = ctx.runner.run([gh, "api", "repos/%s/%s/releases/latest" % slug], timeout=60)
        if r.rc == 0:
            try:
                data = parse_json(r.out)
                if (isinstance(data.get("tag_name"), str) and not data.get("prerelease")
                        and not data.get("draft")):
                    result.update(tag=data["tag_name"], source="github-release")
            except ValueError:
                pass
    if result["tag"] is None and tags:
        stable = [t for t in tags if STABLE_TAG.match(t)]
        if stable:
            result.update(tag=max(stable, key=vtuple), source="tags")
    if result["tag"] is None:
        result["error"] = "릴리스·태그를 읽지 못함"
    elif tags:
        result["commit"] = tags.get(result["tag"])
    ctx.cache[key] = result
    return result


def commits_behind(ctx, slug, base, head):
    gh = ctx.tool("gh")
    if not gh or not slug or not base or not head:
        return None
    r = ctx.runner.run([gh, "api", "repos/%s/%s/compare/%s...%s" % (slug[0], slug[1], base, head),
                        "--jq", ".ahead_by"], timeout=90)
    text = r.text().strip()
    return int(text) if r.rc == 0 and text.isdigit() else None


# ------------------------------------------------------------------ area: SimonK-stack

def default_physical_skills(script_text):
    match = re.search(r"\[string\[\]\]\s*\$PhysicalSkills\s*=\s*@\(([^)]*)\)", script_text or "")
    return re.findall(r"'([a-z0-9-]+)'", match.group(1)) if match else None


def extract_update_local(ctx, sha):
    """Write update-local.ps1 and its module from origin/main bytes into a private folder."""
    folder = ctx.workdir() / ("update-local-" + sha[:12])
    folder.mkdir(exist_ok=True)
    for name in ("update-local.ps1", "SimonKLocalInstall.psm1"):
        data = read_blob(ctx, sha, "scripts/windows/" + name)
        if data is None:
            return None
        (folder / name).write_bytes(data)
    return folder / "update-local.ps1"


def update_local_argv(ctx, script, sha):
    argv = [ctx.tool("pwsh"), "-NoProfile", "-NonInteractive", "-File", str(script),
            "-RepoRoot", str(ctx.repo), "-Ref", sha, "-NoFetch"]
    if ctx.plugin_pins:
        argv += ["-PluginPins", str(ctx.plugin_pins)]
    return argv


def check_simonk_stack(ctx):
    area = new_area("simonk_stack")
    main = main_commit(ctx)
    if main["error"]:
        area["unknown"].append(main["error"])
        return settle(area)
    sha = main["sha"]
    d = area["details"]
    d["main"] = sha
    if not main["fetched"]:
        area["notes"].append("fetch 실패 — 마지막으로 받은 origin/main 기준")
    origin = ctx.git("remote", "get-url", "origin").text().strip()
    d["slug"] = github_slug(origin)
    if not ctx.tool("pwsh"):
        area["unknown"].append("PowerShell 7(pwsh) 없음 — update-local.ps1 미리보기 불가")
        return settle(area)
    script = extract_update_local(ctx, sha)
    if script is None:
        area["unknown"].append("main 에 scripts/windows/update-local.ps1 없음")
        return settle(area)
    d["physical_defaults"] = default_physical_skills(script.read_text(encoding="utf-8", errors="replace"))
    d["script"] = str(script)
    r = ctx.runner.run(update_local_argv(ctx, script, sha), timeout=900)
    try:
        report = parse_json(r.out)
    except ValueError:
        area["unknown"].append("update-local 미리보기 출력 해석 실패(rc=%s)" % r.rc)
        return settle(area)
    d["report"] = report
    status = report.get("status")
    installed = report.get("installed") or {}
    inst = installed.get("main") or None
    d["installed_tag"], d["installed_commit"] = installed.get("tag"), inst
    ctx.cache["installed_commit"] = inst
    if inst and HEX40.match(inst) and inst != sha:
        count = ctx.git("rev-list", "--count", "%s..%s" % (inst, sha))
        d["ahead"] = int(count.text().strip()) if count.rc == 0 and count.text().strip().isdigit() else None
        anc = ctx.git("merge-base", "--is-ancestor", inst, sha)
        d["installed_is_ancestor"] = {0: True, 1: False}.get(anc.rc)
    d["ci"] = ci_state(ctx, d["slug"], sha)
    if status == "blocked":
        area["unknown"].append("update-local 미리보기 막힘(%s)" % report.get("error", "?"))
        return settle(area)
    verify = report.get("verify") or {}
    for problem in verify.get("problems") or []:
        area["changes"].append("설치 확인 문제: " + str(problem))
    agy = report.get("agy") or {}
    if agy.get("absent") or agy.get("other"):
        area["changes"].append("agy 스킬 링크 이상: " + clip(list(agy.get("absent") or []) + list(agy.get("other") or [])))
    if agy.get("outside"):
        area["changes"].append("agy 링크가 include_only 밖(그대로 둠): " + clip(list(agy["outside"])))
    if agy.get("pending") and not agy.get("absent"):
        area["changes"].append("agy 스킬 설정: " + clip(list(agy.get("actions") or [])))
    if status == "preview":
        if inst and inst != sha:
            ahead = d.get("ahead")
            area["changes"].append("main %s 이 설치본 %s 보다 %s커밋 앞섬"
                                   % (short(sha), short(inst), ahead if ahead is not None else "?"))
        for item in report.get("would") or []:
            if not str(item).startswith("verify:"):
                area["changes"].append("update-local: " + str(item))
    elif status == "current":
        area["notes"].append("설치 %s = main %s" % (installed.get("tag") or short(inst), short(sha)))
    else:
        area["unknown"].append("update-local 상태 %r" % status)
    return settle(area)


# ------------------------------------------------------------------ area: gstack

def check_gstack(ctx):
    area = new_area("gstack")
    d = area["details"]
    main = main_commit(ctx)
    if main["error"]:
        area["unknown"].append(main["error"])
        return settle(area)
    raw = read_blob(ctx, main["sha"], "runtime/RUNTIME.json")  # install_runtime.py's default --pin
    try:
        pin = json.loads(raw.decode("utf-8")) if raw else None
    except ValueError:
        pin = None
    if not isinstance(pin, dict) or not pin.get("upstream") or not pin.get("upstream_version"):
        area["unknown"].append("runtime/RUNTIME.json 을 읽지 못함")
        return settle(area)
    version, commit, url = pin["upstream_version"], pin.get("upstream_commit"), pin["upstream"]
    d.update(pin_version=version, pin_commit=commit, upstream=url)
    marker = ctx.home / ".simonk" / "runtime" / "VERSION"
    try:
        installed = marker.read_text(encoding="utf-8").strip()
    except OSError:
        installed = None
    d["installed_version"] = installed
    if installed is None:
        area["unknown"].append("설치 런타임 VERSION 없음(~/.simonk/runtime)")
    elif installed != version:
        area["changes"].append("설치 런타임 %s ≠ 고정 %s (재설치는 install_runtime.py --apply --force, 별도 승인)"
                               % (installed, version))
    latest = latest_release(ctx, url)
    d["latest"] = latest
    if latest["error"]:
        area["unknown"].append("업스트림 " + latest["error"])
        return settle(area)
    tags = ls_remote_tags(ctx, url) or {}
    newer = sorted((t for t in tags if STABLE_TAG.match(t) and vtuple(t) > vtuple(version)), key=vtuple)
    d["newer_tags"] = len(newer)
    if vtuple(latest["tag"]) > vtuple(version):
        behind = commits_behind(ctx, github_slug(url), commit, latest["tag"])
        d["commits_behind"] = behind
        fresh = "새 릴리스 " if ctx.snapshot_prev.get("gstack_latest") not in (None, latest["tag"]) else ""
        area["changes"].append("%s고정 %s → 최신 %s (%d개 태그·%s커밋 뒤; 재고정은 PR·리뷰)"
                               % (fresh, version, latest["tag"], len(newer),
                                  behind if behind is not None else "?"))
    else:
        area["notes"].append("고정 %s = 최신 %s" % (version, latest["tag"]))
    return settle(area)


# ------------------------------------------------------------------ area: Orca

def tooling_report(ctx):
    """check_tooling.py --json once per run (it keeps its own Orca snapshot)."""
    if "tooling" in ctx.cache:
        return ctx.cache["tooling"]
    script = ctx.scripts() / "check_tooling.py"
    result = None
    if script.is_file():
        r = ctx.runner.run([ctx.python, "-B", str(script), "--json"], timeout=600)
        try:
            result = parse_json(r.out)
        except ValueError:
            result = None
    ctx.cache["tooling"] = result
    return result


def orca_dry_run(ctx, exe):
    r = ctx.runner.run([exe, "skills", "update", "--all", "--dry-run", "--json"], timeout=120)
    if r.rc != 0:
        raise ValueError("dry-run rc=%s" % r.rc)
    payload = parse_json(r.out)
    try:
        ops = load_module(ctx.scripts(), "orca_skills").update_operations(payload)
    except ImportError:
        ops = [op.get("kind") for skill in payload["plan"]["skills"] for op in skill["ops"]]
    return ops


def check_orca(ctx):
    area = new_area("orca")
    d = area["details"]
    exe = ctx.tool("orca")
    if not exe:
        area["unknown"].append("orca 없음")
        return settle(area)
    exe = str(Path(exe).resolve())
    d["exe"] = exe
    r = ctx.runner.run([exe, "--version"], timeout=60)
    version = first_version(r.text()) if r.rc == 0 else None
    d["version"] = version
    if version is None:
        area["unknown"].append("orca --version 실패")
    else:
        before = ctx.snapshot_prev.get("orca_version")
        if before and before != version:
            area["changes"].append("Orca %s → %s" % (before, version))
    try:
        ops = orca_dry_run(ctx, exe)
        d["planned_ops"] = ops
        pending = [k for k in ops if k != "keep"]
        if not ops:
            area["notes"].append("설치된 Orca 스킬 없음")
        elif pending:
            area["changes"].append("Orca 스킬 갱신 대기 %d건(%s)" % (len(pending), clip(sorted(set(pending)))))
    except (ValueError, KeyError, TypeError) as exc:
        area["unknown"].append("Orca 스킬 dry-run 확인 불가(%s)" % exc)
    tooling = tooling_report(ctx)
    skills = (tooling or {}).get("orca_skills")
    if not isinstance(skills, dict):
        area["unknown"].append("check_tooling.py 결과 없음")
    else:
        d["catalog"] = {k: skills.get(k) for k in ("state", "detail", "added", "removed", "changed",
                                                     "pending_digest")}
        state = skills.get("state")
        if skills.get("pending"):
            area["changes"].append("Orca 스킬 목록 미확인 변경(추가 %s · 삭제 %s · 설명 %s; 읽은 뒤 check_tooling.py --ack-skills)"
                                   % (clip(skills.get("added") or []) or "0", clip(skills.get("removed") or []) or "0",
                                      clip(skills.get("changed") or []) or "0"))
        elif state == "미확인":
            area["unknown"].append("Orca 스킬 목록 미확인(%s)" % skills.get("detail", ""))
    return settle(area)


# ------------------------------------------------------------------ area: vendor CLIs

def agy_usage_command(ctx, exe):
    """True when this agy has the `usage` subcommand /vibe reads quota with (D-152); None if unknown."""
    r = ctx.runner.run([exe, "usage", "--help"], timeout=60)
    if r.rc is None:
        return None
    return r.rc == 0 and AGY_USAGE_HELP.search(r.text() + "\n" + r.err.decode("utf-8", "replace")) is not None


def check_vendor_cli(ctx):
    area = new_area("vendor_cli")
    d = area["details"]
    versions = {}
    before = ctx.snapshot_prev.get("vendor_versions") or {}
    for name in VENDORS:
        exe = ctx.tool(name)
        if not exe:
            area["unknown"].append(name + " 없음")
            continue
        argv = [exe, "--no-auto-update", "--version"] if name == "grok" else [exe, "--version"]
        r = ctx.runner.run(argv, timeout=60)
        version = first_version(r.text() or r.err.decode("utf-8", "replace")) if r.rc == 0 else None
        versions[name] = version
        if version is None:
            area["unknown"].append(name + " --version 실패")
        elif before.get(name) and before[name] != version:
            area["changes"].append("%s %s → %s" % (name, before[name], version))
    d["versions"] = versions
    rows = {row.get("tool"): row for row in ((tooling_report(ctx) or {}).get("clis") or [])}
    codex = rows.get("codex") or {}
    d["codex_latest"] = codex.get("latest")
    if codex.get("state") == "뒤처짐":
        area["changes"].append("codex %s < 최신 %s (update-clis 가 `codex update` 로 갱신)"
                               % (codex.get("installed"), codex.get("latest")))
    if versions.get("agy"):
        found = agy_usage_command(ctx, ctx.tool("agy"))
        if found is None:
            area["unknown"].append("agy usage 명령 확인 불가")
        elif not found:
            area["changes"].append("agy %s 에 `agy usage` 명령 없음 → /vibe agy 레인 막힘(D-152)" % versions["agy"])
    return settle(area)


# ------------------------------------------------------------------ update-clis (D-152)

def cli_version(ctx, exe):
    r = ctx.runner.run([exe, "--version"], timeout=60)
    return first_version(r.text() or r.err.decode("utf-8", "replace")) if r.rc == 0 else None


def last_line(r):
    text = r.text() + "\n" + r.err.decode("utf-8", "replace")
    lines = [CONTROL.sub("", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return lines[-1][:200] if lines else ""


def npm_codex_root(exe):
    """The npm package folder behind a Codex npm shim (codex.cmd), or None for any other install."""
    p = Path(exe)
    root = p.parent / "node_modules" / "@openai" / "codex"
    return root if p.suffix.lower() in (".cmd", ".ps1", ".bat", "") and root.is_dir() else None


def file_in_use(path):
    """True when Windows refuses write access to a running program file. Nothing is written."""
    if os.name != "nt":
        return False
    try:
        with open(path, "r+b"):
            return False
    except PermissionError:
        return True
    except OSError:
        return False


def codex_update_gate(ctx, exe, before):
    """Why `codex update` should not run now, as (kind, detail), or None (D-152).

    `codex update` reinstalls the npm package even when it is already the latest, and npm cannot
    replace codex.exe while any Codex session runs (EBUSY, seen 2026-12-20 with six sessions open).
    So an npm install is skipped when npm has nothing newer, and waits for a later run while its
    program files are in use. Other installs run their own updater unchanged.
    """
    root = npm_codex_root(exe)
    if root is None:
        return None
    npm = ctx.tool("npm")
    latest = None
    if npm:
        r = ctx.runner.run([npm, "view", CODEX_NPM_PACKAGE, "version"], timeout=120)
        latest = first_version(r.text()) if r.rc == 0 else None
    if latest and before and vtuple(latest) <= vtuple(before):
        return "latest", "이미 최신(npm %s) · 재설치 안 함" % latest
    busy = sorted({f.name for f in root.rglob("*.exe") if file_in_use(f)})
    if busy:
        return "busy", "Codex 실행 중(%s 사용 중) · %s 설치는 다음 실행에 다시" % (", ".join(busy), latest or "새 버전")
    return None


def update_clis(ctx, previous=None):
    """Run each installed vendor's own updater once; record versions before and after."""
    started = ctx.now
    rows = []
    for name, args in CLI_UPDATERS:
        exe = ctx.tool(name)
        row = {"cli": name, "before": None, "after": None, "ok": None, "rc": None, "detail": "설치 안 됨"}
        if exe:
            row["before"] = cli_version(ctx, exe)
            gate = codex_update_gate(ctx, exe, row["before"]) if name == "codex" else None
            if gate:
                kind, detail = gate
                row.update(ok=True if kind == "latest" else None, detail=detail, after=row["before"],
                           deferred=kind == "busy")
            else:
                r = ctx.runner.run([exe, *args], timeout=CLI_UPDATE_TIMEOUT)
                row.update(ok=r.rc == 0, rc=r.rc, detail=last_line(r), after=cli_version(ctx, exe))
        rows.append(row)
    by = {row["cli"]: row for row in rows}
    followups = []
    codex = by["codex"]
    pending = (previous or {}).get("codex_probe_pending")
    pending = pending if isinstance(pending, str) else None
    changed = bool(codex["before"] and codex["after"] and codex["after"] != codex["before"])
    if codex["after"] and (changed or pending):
        # /vibe binds Codex routes to probe receipts of the exact CLI version; renew them now
        # instead of leaving every Codex route MODEL_UNAVAILABLE until someone notices. A changed
        # version counts even when the updater exited nonzero. The probe runs its own D-74 usage
        # gate (exit 3 = refused, nothing sent); until it passes, every run tries again.
        r = ctx.runner.run([ctx.python, "-B", str(ctx.scripts() / "codex_probe.py")], timeout=1800)
        followups.append({"id": "codex-probe", "ok": r.rc == 0, "rc": r.rc, "detail": last_line(r)})
        pending = None if r.rc == 0 else codex["after"]
    if by["agy"]["ok"] is not None:
        found = agy_usage_command(ctx, ctx.tool("agy"))
        followups.append({"id": "agy-usage-command", "ok": found, "rc": None,
                          "detail": {True: "있음", False: "없음 → /vibe agy 레인 막힘", None: "확인 불가"}[found]})
    return {"schema_version": SCHEMA, "tool": "vibe-update", "mode": "update-clis",
            "started_at": started.isoformat(), "finished_at": now_kst().isoformat(),
            "clis": rows, "followups": followups, "codex_probe_pending": pending}


def cli_changes(doc):
    return ["%s %s → %s" % (r["cli"], r["before"], r["after"]) for r in doc["clis"]
            if r["before"] and r["after"] and r["before"] != r["after"]]


def cli_exit_code(doc):
    if any(r["ok"] is False for r in doc["clis"]):
        return 3
    if any(r.get("deferred") for r in doc["clis"]):
        return 2  # an update is waiting for its program to close; the next run tries again
    if any(f["ok"] is not True for f in doc["followups"]):
        return 2
    if any(r["ok"] is not None and not r["after"] for r in doc["clis"]):
        return 2  # installed, but its version could not be read after the update
    return 1 if cli_changes(doc) else 0


def cli_summary(doc, path):
    lines = ["vibe-update update-clis · %s KST" % doc["finished_at"][:16].replace("T", " ")]
    for r in doc["clis"]:
        if r["ok"] is None:
            lines.append("%s: %s" % (r["cli"], r["detail"]))
        elif not r["ok"]:
            lines.append("%s: 업데이트 실패(rc %s) %s · %s" % (r["cli"], r["rc"], r["before"], r["detail"]))
        elif r["before"] != r["after"]:
            lines.append("%s: %s → %s" % (r["cli"], r["before"], r["after"]))
        else:
            lines.append("%s: %s 그대로" % (r["cli"], r["after"] or "버전 확인 불가"))
    for f in doc["followups"]:
        lines.append("%s: %s%s" % (f["id"], "통과" if f["ok"] else "확인 필요",
                                   " · " + str(f["detail"]) if f["detail"] else ""))
    lines.append("상태 파일: %s" % path)
    return "\n".join(lines)


def with_history(doc, previous):
    entry = {"at": doc["finished_at"], "changes": cli_changes(doc),
             "failed": [r["cli"] for r in doc["clis"] if r["ok"] is False]}
    history = [h for h in (previous.get("history") or []) if isinstance(h, dict)]
    return dict(doc, history=(history + [entry])[-CLI_HISTORY:])


# ------------------------------------------------------------------ area: models

def registry_index(registry):
    index = {}
    for model in registry.get("models") or []:
        index[model["id"]] = model
        for alias in model.get("aliases") or []:
            if isinstance(alias, str):
                index.setdefault(alias, model)
    return index


def routed_models(policy):
    found = {}
    for entries in (policy.get("profiles") or {}).values():
        for entry in entries or []:
            if isinstance(entry, dict) and entry.get("model"):
                found.setdefault(entry["model"], set()).update(entry.get("efforts") or [])
    return found


def catalog_ids(surface, ids):
    return {EFFORT_SUFFIX.sub("", i) for i in ids} if surface == "antigravity" else set(ids)


def split_agy_modes(surface, listed):
    """(models, modes): agy's orchestrator modes leave the model comparison; other slugs stay."""
    if surface != "antigravity":
        return list(listed), []
    modes = sorted(m for m in listed if AGY_MODE.match(m))
    return [m for m in listed if not AGY_MODE.match(m)], modes


def window_items(label, until, now):
    if until is None:
        return []
    if now > until:
        return ["%s 만료(%s)" % (label, until.strftime("%m-%d %H:%M"))]
    if until - now < SOON:
        return ["%s 곧 만료(%s)" % (label, until.strftime("%m-%d %H:%M"))]
    return []


def agy_catalog(ctx):
    exe = ctx.tool("agy")
    if not exe:
        return None
    r = ctx.runner.run([exe, "models"], timeout=120)
    if r.rc != 0:
        return None
    slugs = []
    for line in r.text().splitlines():
        parts = line.split()
        if parts and SLUG.match(parts[0]) and (len(parts) > 1 or "\t" in line):
            slugs.append(parts[0])
    return sorted(set(slugs)) or None


def collect_catalogs(ctx):
    """{surface: [ids]} or {surface: {'error': code}}: runtime_collect for Codex/Grok, `agy models` raw."""
    script = ctx.scripts() / "runtime_collect.py"
    catalogs = {}
    argv = [ctx.python, "-B", str(script)]
    for surface in COLLECT_SURFACES:
        argv += ["--surface", surface]
    r = ctx.runner.run(argv, timeout=600) if script.is_file() else Result(None)
    try:
        observations = parse_json(r.out).get("observations") or []
    except ValueError:
        observations = []
    seen = {o.get("surface"): o for o in observations if isinstance(o, dict)}
    for surface in COLLECT_SURFACES:
        o = seen.get(surface)
        if o is None:
            catalogs[surface] = {"error": "runtime_collect 결과 없음"}
        elif o.get("state") != "ok":
            catalogs[surface] = {"error": o.get("error_code") or "error"}
        else:
            catalogs[surface] = sorted({m.get("model") for m in o.get("models") or [] if m.get("model")})
    raw = agy_catalog(ctx)
    catalogs["antigravity"] = raw if raw is not None else {"error": "agy models 실패"}
    return catalogs


def check_models(ctx):
    area = new_area("models")
    d = area["details"]
    refs = ctx.vibe_dir / "references"
    try:
        registry = json.loads((refs / "model-registry.json").read_text(encoding="utf-8"))
        policy = json.loads((refs / "task-fit-policy.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        area["unknown"].append("/vibe 레지스트리·순위표를 읽지 못함(%s)" % ctx.vibe_dir)
        return settle(area)
    now = ctx.now
    scripts = ctx.scripts()
    r = ctx.runner.run([ctx.python, "-B", str(scripts / "model_registry.py"), "--check"], timeout=120)
    try:
        d["registry_check"] = parse_json(r.out)
        if d["registry_check"].get("valid") is not True:
            area["changes"].append("레지스트리 검사 실패: " + str(d["registry_check"].get("error")))
    except ValueError:
        area["unknown"].append("model_registry.py --check 실행 실패")
    r = ctx.runner.run([ctx.python, "-B", str(scripts / "sync_task_ranking.py"), "--check"], timeout=120)
    d["ranking_check_rc"] = r.rc
    if r.rc == 1:
        area["changes"].append("SKILL.md 순위표가 task-fit-policy.json 과 어긋남")
    elif r.rc != 0:
        area["unknown"].append("sync_task_ranking.py --check 실패(rc=%s)" % r.rc)
    try:
        until = instant(policy["valid_until"])
        d["ranking_valid_until"] = policy["valid_until"]
        area["changes"] += window_items("순위표 %s" % policy.get("version"), until, now)
    except (KeyError, ValueError):
        area["unknown"].append("순위표 valid_until 없음")
    index = registry_index(registry)
    routed = routed_models(policy)
    stale, expiries = [], []
    for model in sorted(routed):
        fact = index.get(model)
        if fact is None:
            area["changes"].append("순위표 모델 %s 이 레지스트리에 없음" % model)
            continue
        try:
            expiry = instant(fact.get("routing_checked_at") or registry["checked_at"]) + timedelta(days=7)
        except (KeyError, ValueError):
            area["unknown"].append("%s 사실 시각 없음" % model)
            continue
        expiries.append(expiry)
        if now > expiry:
            stale.append(model)
    if stale:
        area["changes"].append("REGISTRY_STALE: %s" % clip(stale))
    elif expiries:
        area["changes"] += window_items("레지스트리 사실", min(expiries), now)
        d["registry_valid_until"] = min(expiries).isoformat()
    try:
        host = load_module(scripts, "claude_host")
        for model, fact in sorted(host.INCLUDED_MODELS.items()):
            until = instant(fact["checked_at"]) + timedelta(days=host.FACT_TTL_DAYS)
            area["changes"] += window_items("Claude 호스트 포함 사실(%s)" % model, until, now)
    except Exception:  # noqa: BLE001
        area["unknown"].append("claude_host 포함 사실 확인 불가")
    r = ctx.runner.run([ctx.python, "-B", str(scripts / "model_watch.py"), "status"], timeout=120)
    try:
        watch = parse_json(r.out).get("candidates") or {}
        d["watch_counts"] = {s: sum(1 for v in watch.values() if v == s) for s in sorted(set(watch.values()))}
        ready = sorted(k for k, v in watch.items() if v == "review_ready")
        if ready:
            area["changes"].append("모델 공지 검토 준비 %d건(model_watch.py status)" % len(ready))
        known = ctx.snapshot_prev.get("model_watch_keys")
        if known is not None:
            fresh = sorted(set(watch) - set(known))
            if fresh:
                area["changes"].append("새 모델 공지 후보 %d건" % len(fresh))
        d["watch_keys"] = sorted(watch)
    except ValueError:
        area["unknown"].append("model_watch.py status 실패")
    catalogs = collect_catalogs(ctx)
    d["catalogs"] = catalogs
    previous = ctx.snapshot_prev.get("catalogs") or {}
    outside, missing, gone, modes = [], [], [], []
    for surface in CATALOG_SURFACES:
        listed = catalogs.get(surface)
        if isinstance(listed, dict):
            area["unknown"].append("%s 카탈로그 확인 불가(%s)" % (surface, listed.get("error")))
            continue
        listed, found = split_agy_modes(surface, listed)
        modes += found
        ids = catalog_ids(surface, listed)
        before = previous.get(surface)
        before_ids = catalog_ids(surface, split_agy_modes(surface, before)[0]) if isinstance(before, list) else None
        outside += ["%s:%s%s" % (surface, m, "(새)" if before_ids is not None and m not in before_ids else "")
                    for m in sorted(ids - set(index))]
        if before_ids is not None:
            gone += ["%s:%s" % (surface, m) for m in sorted(before_ids - ids)]
        for model, efforts in sorted(routed.items()):
            fact = index.get(model)
            if not fact or fact.get("surface") != surface:
                continue
            if model not in ids:
                missing.append("%s:%s" % (surface, model))
            elif surface == "antigravity" and efforts:
                missing += ["%s:%s-%s" % (surface, model, e) for e in sorted(efforts)
                            if "%s-%s" % (model, e) not in set(listed)]
    if outside:
        area["changes"].append("레지스트리 밖 모델 %d개(%s; 라우팅은 Simon 순위표로)" % (len(outside), clip(outside)))
    if missing:
        area["changes"].append("카탈로그에서 빠진 순위표 모델: " + clip(missing))
    if gone:
        area["changes"].append("지난 확인 뒤 카탈로그에서 사라짐: " + clip(gone))
    if modes:  # Listed for the record; no action is needed, so they never count as a change.
        d["agy_modes"] = {"heading": AGY_MODE_HEADING, "reason": AGY_MODE_REASON, "slugs": modes}
        area["notes"].append("%s %d개(%s) — %s" % (AGY_MODE_HEADING, len(modes), clip(modes), AGY_MODE_REASON))
    d["catalog_scope"] = "codex·agy·grok (Claude Code 는 모델 목록 명령이 없음)"
    return settle(area)


# ------------------------------------------------------------------ area: physical skill copies

def walk_files(root):
    files, links = {}, []
    stack = [str(root)]
    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            rel = os.path.relpath(entry.path, str(root)).replace(os.sep, "/")
            if is_link_like(entry.path):
                links.append(rel)
            elif entry.is_dir(follow_symlinks=False):
                stack.append(entry.path)
            elif entry.is_file(follow_symlinks=False):
                files[rel] = entry.path
    return files, sorted(links)


def compare_copy(path, want):
    """Installed bytes against skills-src blob ids; generated __pycache__ is ignored.

    A file whose only difference is CRLF line endings lands in "eol", not "changed"."""
    result = {"state": "same", "changed": [], "eol": [], "missing": [], "extra": [], "links": []}
    if ".simonk-no-install" in want:
        result["state"] = "no-install"
        return result
    if any(oid is None for oid in want.values()):
        result["state"] = "unsupported"
        return result
    have, links = walk_files(path)
    have = {rel: p for rel, p in have.items() if not PYCACHE.search(rel)}
    for rel, oid in want.items():
        if rel not in have:
            result["missing"].append(rel)
        else:
            try:
                with open(have[rel], "rb") as stream:
                    data = stream.read()
            except OSError:
                result["changed"].append(rel)
                continue
            if git_blob_id(data) != oid:
                lf = data.replace(b"\r\n", b"\n")
                result["eol" if lf != data and git_blob_id(lf) == oid else "changed"].append(rel)
    result["extra"] = sorted(set(have) - set(want))
    result["links"] = links
    if result["changed"] or result["eol"] or result["missing"] or result["extra"] or links:
        result["state"] = "differs"
    return result


def codex_edition(files):
    """What install-physical.ps1 puts in ~/.agents/skills/<name> for a skill with a Codex edition.

    codex/SKILL.codex.md becomes SKILL.md, the rest of codex/ loses its prefix, and every other
    file except SKILL.md, claude-agents/ and evals/ is shared. Same rule as Get-SkCompanionSpecs;
    a collision makes the copy unsupported (None) instead of guessing."""
    if "codex/SKILL.codex.md" not in files:
        return files
    mapped = {}
    for rel, oid in files.items():
        if rel == "codex/SKILL.codex.md":
            key = "SKILL.md"
        elif rel.startswith("codex/"):
            key = rel[len("codex/"):]
        elif rel != "SKILL.md" and not rel.startswith(("claude-agents/", "evals/")):
            key = rel
        else:
            continue
        mapped[key] = None if key in mapped else oid
    return mapped


def copy_want(rel_home, files):
    return codex_edition(files) if rel_home == ".agents/skills" else files


def scan_copies(home, index):
    """{home dir: {skill: comparison}} for physical folders named like a skills-src skill."""
    report = {}
    for rel_home in SKILL_HOMES:
        base = Path(home) / rel_home
        if not base.is_dir():
            continue
        found = {}
        for entry in sorted(base.iterdir(), key=lambda p: p.name):
            if entry.name.startswith(".") or entry.name not in index or is_link_like(entry):
                continue
            if entry.is_dir():
                found[entry.name] = compare_copy(entry, copy_want(rel_home, index[entry.name]))
        report[rel_home] = found
    return report


def check_skill_copies(ctx):
    area = new_area("skill_copies")
    d = area["details"]
    main = main_commit(ctx)
    if main["error"]:
        area["unknown"].append(main["error"])
        return settle(area)
    base = ctx.cache.get("installed_commit")
    d["basis"] = "installed" if base else "main"
    if not base:
        base = main["sha"]
        area["notes"].append("설치 커밋 미상 — main 기준 비교")
    index = skills_index(ctx, base)
    if index is None:
        area["unknown"].append("skills-src 목록을 읽지 못함(%s)" % short(base))
        return settle(area)
    main_index = skills_index(ctx, main["sha"]) if base != main["sha"] else index
    scanned = scan_copies(ctx.home, index)
    d["commit"] = base
    drift, intentional, unsupported = {}, [], []
    for rel_home, skills in scanned.items():
        for name, result in skills.items():
            if result["state"] == "no-install":
                intentional.append(name)
            elif result["state"] == "unsupported":
                unsupported.append(name)
            elif result["state"] == "differs":
                entry = {k: result[k][:5] for k in ("changed", "eol", "missing", "extra", "links")}
                entry["content"] = bool(result["changed"] or result["missing"] or result["extra"]
                                        or result["links"])
                if main_index and base != main["sha"] and name in main_index:
                    entry["equals_main"] = compare_copy(Path(ctx.home) / rel_home / name,
                                                        copy_want(rel_home, main_index[name]))["state"] == "same"
                drift.setdefault(rel_home, {})[name] = entry
    d["checked"] = {h: len(s) for h, s in scanned.items()}
    d["drift"] = drift
    d["intentional"] = sorted(set(intentional))
    for rel_home, skills in sorted(drift.items()):
        content = sorted(n for n, e in skills.items() if e["content"])
        eol_only = sorted(n for n, e in skills.items() if not e["content"])
        parts = (["내용 %d개(%s)" % (len(content), clip(content))] if content else []) + (
            ["줄끝(CRLF)만 %d개" % len(eol_only)] if eol_only else [])
        area["changes"].append("~/%s 실사본 %d개가 skills-src(%s)와 다름: %s"
                               % (rel_home, len(skills), short(base), " · ".join(parts)))
    if unsupported:
        area["unknown"].append("비교할 수 없는 항목(링크·서브모듈) 포함: " + clip(sorted(set(unsupported))))
    if intentional:
        area["notes"].append(".simonk-no-install 예외: " + clip(sorted(set(intentional))))
    return settle(area)


# ------------------------------------------------------------------ area: third-party pins

def _find(obj, keys, test, depth=0):
    if not isinstance(obj, dict) or depth > 3:
        return None
    for key in keys:
        value = obj.get(key)
        if isinstance(value, str) and test(value.strip()):
            return value.strip()
    for value in obj.values():
        if isinstance(value, dict):
            found = _find(value, keys, test, depth + 1)
            if found:
                return found
    return None


def parse_pin(data):
    """Tolerant reader: a GitHub repo URL plus a tag and/or commit, from JSON or key: value text."""
    text = data.decode("utf-8-sig", "replace") if isinstance(data, bytes) else str(data)
    try:
        doc = json.loads(text)
    except ValueError:
        doc = {}
        for line in text.splitlines():
            match = re.match(r"\s*([A-Za-z_][\w.-]*)\s*[:=]\s*[\"']?([^\"'#]+?)[\"']?\s*(?:#.*)?$", line)
            if match:
                doc.setdefault(match.group(1).lower(), match.group(2).strip())
    if not isinstance(doc, dict):
        return None
    scope = doc.get("upstream") if isinstance(doc.get("upstream"), dict) else doc
    repo = (_find(scope, ("repo", "repository", "url", "source", "upstream", "homepage"),
                  lambda v: bool(github_slug(v)))
            or _find(doc, ("repo", "repository", "url", "source", "upstream", "homepage"),
                     lambda v: bool(github_slug(v))))
    if not repo:
        return None
    tag_keys = ("tag", "release", "version", "ref", "upstream_tag", "upstream_version")
    commit_keys = ("commit", "sha", "revision", "rev", "upstream_commit")
    tag = (_find(scope, tag_keys, lambda v: bool(vtuple(v))) or _find(doc, tag_keys, lambda v: bool(vtuple(v))))
    commit = (_find(scope, commit_keys, lambda v: bool(HEX40.match(v)))
              or _find(doc, commit_keys, lambda v: bool(HEX40.match(v))))
    if not tag and not commit:
        return None
    return {"repo": repo, "tag": tag, "commit": commit}


def check_third_party(ctx):
    area = new_area("third_party")
    d = area["details"]
    main = main_commit(ctx)
    if main["error"]:
        area["unknown"].append(main["error"])
        return settle(area)
    r = ctx.git("ls-tree", "-r", "-z", "--name-only", main["sha"], "--", "skills-src/")
    if r.rc != 0:
        area["unknown"].append("skills-src 목록을 읽지 못함")
        return settle(area)
    pins = []
    for raw in r.out.split(b"\0"):
        parts = raw.decode("utf-8", "replace").split("/")
        if len(parts) == 3 and PIN_NAME.match(parts[2]):
            pins.append((parts[1], "/".join(parts)))
    d["pins"] = {}
    for name, path in pins:
        pin = parse_pin(read_blob(ctx, main["sha"], path) or b"")
        if pin is None:
            area["unknown"].append("%s: 고정 파일에서 저장소·태그를 읽지 못함" % name)
            continue
        latest = latest_release(ctx, pin["repo"])
        d["pins"][name] = {"file": path, "pin": pin, "latest": latest}
        if latest["error"]:
            area["unknown"].append("%s: 업스트림 %s" % (name, latest["error"]))
        elif pin["tag"]:
            if vtuple(latest["tag"]) > vtuple(pin["tag"]):
                area["changes"].append("%s: 고정 %s → 최신 %s (재고정은 PR·리뷰)" % (name, pin["tag"], latest["tag"]))
        elif latest.get("commit") and latest["commit"] != pin["commit"]:
            area["changes"].append("%s: 고정 커밋 %s ≠ 최신 %s(%s)"
                                   % (name, short(pin["commit"]), latest["tag"], short(latest["commit"])))
        elif not latest.get("commit"):
            area["unknown"].append("%s: 최신 태그 커밋 미상" % name)
    if not pins:
        area["notes"].append("고정 파일 0개")
    return settle(area)


# ------------------------------------------------------------------ area: installed external plugins

def plugin_version(installed_doc, key):
    """Installed Claude plugin version from installed_plugins.json (v2 list or older dict shapes)."""
    plugins = installed_doc.get("plugins") if isinstance(installed_doc.get("plugins"), dict) else installed_doc
    entry = plugins.get(key)
    entries = entry if isinstance(entry, list) else [entry]
    versions = [e["version"] for e in entries if isinstance(e, dict) and isinstance(e.get("version"), str)]
    if not versions:
        return None
    user = [e["version"] for e in entries if isinstance(e, dict) and e.get("scope") == "user" and e.get("version")]
    return (user or sorted(versions, key=vtuple))[-1]


def codex_plugin_enabled(text, key):
    """True/False from config.toml's [plugins."<key>"] enabled; None when the table is absent.

    Only this one value leaves the function; the rest of the file is never stored or printed."""
    try:
        import tomllib
        table = (tomllib.loads(text).get("plugins") or {}).get(key)
        if isinstance(table, dict):
            return table.get("enabled") is True
        return None
    except Exception:  # noqa: BLE001 - tomllib missing or the file does not parse: read the one table
        pass
    header = re.compile(r'^\s*\[\s*plugins\s*\.\s*"%s"\s*\]\s*(?:#.*)?$' % re.escape(key))
    inside = None
    for line in text.splitlines():
        if header.match(line):
            inside = False
            continue
        if inside is not None:
            if re.match(r"^\s*\[", line):
                break
            match = re.match(r"^\s*enabled\s*=\s*(true|false)\b", line)
            if match:
                inside = match.group(1) == "true"
    return inside


def link_target(path):
    try:
        target = os.readlink(str(path))
    except (OSError, ValueError, NotImplementedError):
        return None
    return target[4:] if target.startswith("\\\\?\\") else target


def same_path(a, b):
    if a is None or b is None:
        return False
    norm = lambda p: os.path.normcase(os.path.normpath(os.path.abspath(str(p))))  # noqa: E731
    return norm(a) == norm(b)


def link_state(path, want):
    """absent | ok | broken | elsewhere | folder, for a path that should be a link to `want`."""
    path = str(path)
    if not os.path.lexists(path):
        return "absent"
    if not is_link_like(path):
        return "folder"  # A real folder or file: never deleted or replaced.
    if same_path(link_target(path), want):
        return "ok"
    return "elsewhere" if os.path.exists(path) else "broken"


def newest_cache(home, spec):
    """(version, skill folder) of the highest cache version that holds SKILL.md, compared as versions."""
    try:
        entries = list(os.scandir(Path(home).joinpath(*spec["cache"])))
    except OSError:
        return None
    best = None
    for entry in entries:
        if not VERSION_RE.fullmatch(entry.name) or not entry.is_dir():
            continue
        skill = Path(entry.path) / "skills" / spec["skill"]
        if (skill / "SKILL.md").is_file() and (best is None or vtuple(entry.name) > vtuple(best[0])):
            best = (entry.name, skill)
    return best


def version_in(path):
    parts = [p for p in re.split(r"[\\/]+", path or "") if VERSION_RE.fullmatch(p)]
    return parts[-1] if parts else None


def inspect_links(home, spec):
    """Read-only plan for the stable link and the vendor links of one plugin skill."""
    name = spec["skill"]
    stable = Path(home) / spec["stable"]
    stable_label = "~/" + spec["stable"]
    plan = {"newest": None, "stable": {"path": str(stable), "label": stable_label}, "vendors": [],
            "ops": [], "refused": None, "findings": [], "notes": []}
    newest = newest_cache(home, spec)
    if newest is None:
        plan["refused"] = "%s 캐시에 SKILL.md 가 있는 버전 폴더 없음" % name
        plan["findings"].append(("unknown", plan["refused"]))
        return plan
    plan["newest"] = newest[0]
    state = link_state(stable, newest[1])
    plan["stable"].update(state=state, target=version_in(link_target(stable)))
    if state == "folder":
        plan["refused"] = "%s 가 실제 폴더" % stable_label
        plan["findings"].append(("change", "%s 가 링크가 아닌 실제 폴더라 건드리지 않음" % stable_label))
    elif state != "ok":
        plan["ops"].append({"path": str(stable), "target": str(newest[1]), "kind": "junction",
                            "label": stable_label, "target_label": "캐시 " + newest[0]})
        now = {"absent": "없음", "broken": "지워진 대상(캐시 %s)을 가리킴" % plan["stable"]["target"],
               "elsewhere": "다른 버전(%s)을 가리킴" % plan["stable"]["target"]}[state]
        plan["findings"].append(("change", "%s %s → apply 가 최신 캐시 %s 로 다시 연결" % (stable_label, now, newest[0])))
    else:
        plan["notes"].append("%s → 캐시 %s" % (stable_label, newest[0]))
    for parent, kind in spec["links"]:
        path = Path(home) / parent / name
        label = "~/%s/%s" % (parent, name)
        row = {"path": str(path), "label": label, "parent": (Path(home) / parent).is_dir()}
        plan["vendors"].append(row)
        if not row["parent"]:
            row["state"] = "no-parent"
            continue
        row["state"] = state = link_state(path, stable)
        if state == "folder":
            plan["findings"].append(("change", "%s 가 링크가 아닌 실제 폴더라 건드리지 않음" % label))
        elif state == "elsewhere":
            plan["findings"].append(("change", "%s 가 고정 링크가 아닌 곳(%s)을 가리킴 — 보고만"
                                     % (label, version_in(link_target(path)) or "다른 경로")))
        elif state in ("absent", "broken"):
            plan["ops"].append({"path": str(path), "target": str(stable), "kind": kind, "label": label,
                                "target_label": stable_label, "needs_parent": True})
            now = "없음" if state == "absent" else "지워진 대상(%s)을 가리킴" % (
                "캐시 " + version_in(link_target(path)) if version_in(link_target(path)) else "대상 미상")
            plan["findings"].append(("change", "%s %s → apply 가 %s 로 다시 만듦" % (label, now, stable_label)))
    return plan


def check_plugins(ctx):
    area = new_area("plugins")
    d = area["details"]
    try:
        installed_doc = json.loads((ctx.home / ".claude" / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        installed_doc = None
    config = ctx.home / ".codex" / "config.toml"  # Never ~/.codex/auth.json.
    try:
        codex_text = config.read_text(encoding="utf-8")
    except OSError:
        codex_text = None
    for spec in WATCHED_PLUGINS:
        name, key = spec["skill"], spec["key"]
        row = d.setdefault(name, {"key": key, "repo": spec["repo"]})
        installed = plugin_version(installed_doc, key) if isinstance(installed_doc, dict) else None
        row["installed"] = installed
        latest = latest_release(ctx, spec["repo"])
        row["latest"] = latest.get("tag")
        if not isinstance(installed_doc, dict):
            area["unknown"].append("installed_plugins.json 을 읽지 못함")
        elif installed is None:
            area["changes"].append("%s: Claude 플러그인 설치 기록 없음(%s)" % (name, key))
        elif latest["error"]:
            area["unknown"].append("%s: 업스트림 %s" % (name, latest["error"]))
        elif vtuple(installed) < vtuple(latest["tag"]):
            area["changes"].append("%s %s < 최신 %s (갱신은 사람이: %s; 자동 실행 안 함)"
                                   % (name, installed, latest["tag"], spec["update"]))
        else:
            area["notes"].append("%s %s (최신 %s)" % (name, installed, latest["tag"]))
        if codex_text is None:
            area["unknown"].append("Codex config.toml 없음")
        else:
            enabled = codex_plugin_enabled(codex_text, key)
            row["codex_enabled"] = enabled
            if enabled is None:
                area["changes"].append('%s: Codex config.toml 에 [plugins."%s"] 없음' % (name, key))
            elif not enabled:
                area["changes"].append("%s: Codex 에서 꺼짐(enabled = false)" % name)
        links = inspect_links(ctx.home, spec)
        row["links"] = {k: v for k, v in links.items() if k not in ("findings", "notes")}
        for kind, text in links["findings"]:
            area["changes" if kind == "change" else "unknown"].append(text)
        area["notes"] += links["notes"]
    return settle(area)


CHECKS = {"simonk_stack": check_simonk_stack, "gstack": check_gstack, "orca": check_orca,
          "models": check_models, "vendor_cli": check_vendor_cli, "skill_copies": check_skill_copies,
          "third_party": check_third_party, "plugins": check_plugins}


def run_checks(ctx, only=None):
    areas = {}
    for area_id in AREA_IDS:  # simonk_stack first: skill_copies needs its installed commit.
        if only and area_id not in only and not (area_id == "simonk_stack" and "skill_copies" in only):
            continue
        try:
            areas[area_id] = CHECKS[area_id](ctx)
        except Exception as exc:  # noqa: BLE001 - one broken area must not hide the others
            area = new_area(area_id)
            area["unknown"].append("점검 중 오류: %s" % type(exc).__name__)
            areas[area_id] = settle(area)
    if only:
        areas = {k: v for k, v in areas.items() if k in only}
    return areas


# ------------------------------------------------------------------ apply

def plan_actions(ctx, areas):
    """Decide the safe actions; refusals are recorded with their reason."""
    actions = []
    stack = areas.get("simonk_stack")
    copies = areas.get("skill_copies")
    drift = sorted(((copies or {}).get("details", {}).get("drift") or {}).get(CLAUDE_HOME, {}))
    if stack is not None:
        d = stack["details"]
        report = d.get("report") or {}
        # D-151: update-local -Apply also sets agy up (symlinks + skills.json) on a current install.
        agy = report.get("agy") or {}
        # A skills.json the installer cannot read needs a person, not another apply.
        agy_pending = bool(agy.get("pending")) and (agy.get("config") or {}).get("state") != "invalid"
        work = report.get("status") == "preview" or (report.get("status") == "current" and (drift or agy_pending))
        if work:
            action = {"id": "update-local", "argv": None, "refused": None, "drift_skills": drift}
            blocked = [w for w in report.get("would") or [] if str(w).startswith("BLOCKED now")]
            physical = None
            if drift:
                defaults = d.get("physical_defaults")
                physical = None if defaults is None else list(dict.fromkeys(defaults + drift))
            if (d.get("ci") or {}).get("state") != "green":
                action["refused"] = "main %s CI %s" % (short(d.get("main")), (d.get("ci") or {}).get("state", "unknown"))
            elif blocked:
                action["refused"] = "; ".join(blocked)
            elif d.get("installed_is_ancestor") is False:
                action["refused"] = "설치 커밋이 main 계보 밖"
            elif drift and physical is None:
                action["refused"] = "update-local 기본 실사본 목록을 읽지 못함"
            else:
                argv = update_local_argv(ctx, d["script"], d["main"]) + ["-Apply", "-Selftest"]
                if physical:
                    argv += ["-PhysicalSkills", ",".join(physical)]
                action["argv"] = argv
            actions.append(action)
    orca = areas.get("orca")
    if orca is not None:
        ops = orca["details"].get("planned_ops") or []
        if any(k != "keep" for k in ops):
            script = ctx.scripts() / "orca_skills.py"
            actions.append({"id": "orca-skills-sync", "refused": None if script.is_file() else "orca_skills.py 없음",
                            "argv": [ctx.python, "-B", str(script), "--orca", orca["details"]["exe"], "--sync"]})
    plugins = areas.get("plugins")
    for name, row in sorted(((plugins or {}).get("details") or {}).items()):
        links = row.get("links") if isinstance(row, dict) else None
        if links and links.get("ops"):
            actions.append({"id": "plugin-links:" + name, "refused": links.get("refused"), "argv": None,
                            "ops": links["ops"]})
    return actions


def remove_link(path):
    """Remove the link itself and never what it points at: no recursion, links only."""
    path = str(path)
    if not is_link_like(path):
        raise OSError("not a link, left in place: %s" % path)
    try:
        os.rmdir(path)  # Windows junction or directory symlink ([IO.Directory]::Delete, non-recursive).
    except OSError:
        os.unlink(path)  # POSIX symlink.


def make_link(ctx, path, target, kind):
    path, target = str(path), str(target)
    if os.name != "nt":
        os.symlink(target, path, target_is_directory=True)
        return "symlink"
    if kind == "symlink":
        try:
            os.symlink(target, path, target_is_directory=True)
            return "symlink"
        except OSError:
            pass  # Needs Developer Mode or admin; a junction reads the same for every vendor.
    try:
        import _winapi
        _winapi.CreateJunction(target, path)
    except (ImportError, AttributeError):
        r = ctx.runner.run(["cmd", "/c", "mklink", "/J", path, target], timeout=60)
        if r.rc != 0:
            raise OSError("mklink /J failed (rc=%s)" % r.rc)
    return "junction"


def execute_links(ctx, action):
    done, left, failed = [], [], []
    for op in action["ops"]:
        label = op["label"]
        try:
            if op.get("needs_parent") and not Path(op["path"]).parent.is_dir():
                left.append(label + ": 상위 skills 폴더 없음")
                continue
            state = link_state(op["path"], op["target"])
            if state == "ok":
                continue
            if state == "folder":
                left.append(label + ": 실제 폴더라 건드리지 않음")
                continue
            if state != "absent":
                remove_link(op["path"])
            Path(op["path"]).parent.mkdir(parents=True, exist_ok=True)
            kind = make_link(ctx, op["path"], op["target"], op["kind"])
            if link_state(op["path"], op["target"]) != "ok":
                raise OSError("link does not resolve to its target")
            done.append("%s → %s (%s)" % (label, op["target_label"], kind))
        except OSError as exc:
            failed.append("%s: %s" % (label, exc))
    return {"ok": not failed, "status": "updated" if done else "current", "changed": done, "left": left,
            "failed": failed}


def execute(ctx, action):
    if action["id"].startswith("plugin-links:"):
        return execute_links(ctx, action)
    r = ctx.runner.run(action["argv"], timeout=1800)
    outcome = {"rc": r.rc}
    try:
        doc = parse_json(r.out)
    except ValueError:
        doc = {}
    if action["id"] == "update-local":
        outcome.update(status=doc.get("status"), error=doc.get("error"), message=doc.get("message"))
        outcome["ok"] = r.rc == 0 and doc.get("status") in ("installed", "current")
    else:
        sync = doc.get("skill_update") or {}
        outcome.update(status=sync.get("status"))
        outcome["ok"] = r.rc == 0 and sync.get("status") in ("updated", "current")
    return outcome


def apply_actions(ctx, areas):
    actions = plan_actions(ctx, areas)
    for action in actions:
        if action["refused"]:
            action["result"] = {"ok": None, "skipped": action["refused"]}
        else:
            action["result"] = execute(ctx, action)
    return actions


# ------------------------------------------------------------------ state and output

def state_path(explicit=None):
    if explicit:
        return Path(explicit)
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "SimonK" / "vibe" / "vibe-update.json"


def read_state(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and data.get("schema_version") == SCHEMA else {}
    except (OSError, ValueError):
        return {}


def write_state(path, doc):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=False, default=str) + "\n").encode("utf-8")
    fd, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=".vibe-update-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def snapshot(areas, previous):
    snap = dict(previous.get("snapshot") or {})
    if "vendor_cli" in areas:
        versions = areas["vendor_cli"]["details"].get("versions") or {}
        old = dict(snap.get("vendor_versions") or {})
        old.update({k: v for k, v in versions.items() if v})
        snap["vendor_versions"] = old
    if "orca" in areas and areas["orca"]["details"].get("version"):
        snap["orca_version"] = areas["orca"]["details"]["version"]
    if "gstack" in areas and (areas["gstack"]["details"].get("latest") or {}).get("tag"):
        snap["gstack_latest"] = areas["gstack"]["details"]["latest"]["tag"]
    if "models" in areas:
        d = areas["models"]["details"]
        if "watch_keys" in d:
            snap["model_watch_keys"] = d["watch_keys"]
        catalogs = dict(snap.get("catalogs") or {})
        catalogs.update({k: v for k, v in (d.get("catalogs") or {}).items() if isinstance(v, list)})
        snap["catalogs"] = catalogs
    return snap


def area_line(area_id, area):
    label = dict(AREAS)[area_id]
    parts = []
    if area["changes"]:
        parts.append("바뀜(%s)" % "; ".join(area["changes"][:MAX_ITEMS]
                                           + (["외 %d건" % (len(area["changes"]) - MAX_ITEMS)]
                                              if len(area["changes"]) > MAX_ITEMS else [])))
    if area["unknown"]:
        parts.append("확인 불가(%s)" % "; ".join(area["unknown"][:MAX_ITEMS]))
    if not parts:
        parts.append("그대로" + (" · " + "; ".join(area["notes"]) if area["notes"] else ""))
    elif area["notes"]:
        parts.append("참고(%s)" % "; ".join(area["notes"]))
    return "- %s: %s" % (label, " · ".join(parts))


def action_line(action):
    result = action.get("result") or {}
    if result.get("skipped"):
        return "- %s 건너뜀: %s" % (action["id"], result["skipped"])
    status = "성공" if result.get("ok") else "실패"
    if "changed" in result:  # Link maintenance runs in-process.
        parts = result["changed"] + ["남김 " + x for x in result.get("left") or []] + [
            "실패 " + x for x in result.get("failed") or []]
        return "- %s %s: %s" % (action["id"], status, "; ".join(parts) or "바꿀 것 없음")
    return "- %s %s (rc=%s, %s)" % (action["id"], status, result.get("rc"), result.get("status") or result.get("error"))


def planned_text(planned):
    if not planned:
        return "할 일 없음"
    parts = []
    for action in planned:
        if action["refused"]:
            parts.append("%s 안 함(%s)" % (action["id"], action["refused"]))
        elif action["id"] == "update-local":
            drift = action.get("drift_skills") or []
            parts.append("update-local -Apply -Selftest" + (" + 실사본 %d개 재설치" % len(drift) if drift else ""))
        else:
            parts.append(action["id"])
    return "; ".join(parts)


def summary(doc, path):
    lines = ["vibe-update %s · %s KST" % (doc["mode"], doc["finished_at"][:16].replace("T", " "))]
    for area_id in AREA_IDS:
        if area_id in doc["areas"]:
            lines.append(area_line(area_id, doc["areas"][area_id]))
    if doc["mode"] == "check":
        lines.append("조치: 없음(check 는 읽기만 한다) · apply 하면: %s" % planned_text(doc.get("planned")))
    elif not doc["actions"]:
        lines.append("조치: 할 일 없음")
    else:
        lines.append("조치:")
        lines += [action_line(a) for a in doc["actions"]]
    lines.append("상태 파일: %s" % path)
    return "\n".join(lines)


def exit_code(doc):
    if any((a.get("result") or {}).get("ok") is False for a in doc["actions"]):
        return 3
    statuses = {a["status"] for a in doc["areas"].values()}
    if "unknown" in statuses or any(a["unknown"] for a in doc["areas"].values()):
        return 2
    return 1 if "changed" in statuses else 0


def run(ctx, only=None):
    started = ctx.now
    areas = run_checks(ctx, only)
    actions, planned = [], []
    if ctx.mode == "check":
        planned = plan_actions(ctx, areas)  # Recorded only; check never executes an action.
    else:
        actions = apply_actions(ctx, areas)
        redo = set()
        for action in actions:
            if (action.get("result") or {}).get("ok") is not None:
                redo |= ({"simonk_stack", "skill_copies"} if action["id"] == "update-local" else
                         {"plugins"} if action["id"].startswith("plugin-links:") else {"orca"})
        if redo:
            for key in [k for k in ctx.cache if not k.startswith("which:")]:
                del ctx.cache[key]
            ctx.now = now_kst()
            areas.update(run_checks(ctx, redo))
    return {"schema_version": SCHEMA, "tool": "vibe-update", "mode": ctx.mode,
            "started_at": started.isoformat(), "finished_at": now_kst().isoformat(),
            "config": {"repo": str(ctx.repo) if ctx.repo else None,
                       "plugin_pins": str(ctx.plugin_pins) if ctx.plugin_pins else None,
                       "vibe_dir": str(ctx.vibe_dir)},
            "areas": areas, "planned": planned, "actions": actions, "snapshot": snapshot(areas, ctx.previous)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("mode", nargs="?", choices=("check", "apply", "update-clis"), default="check")
    parser.add_argument("--repo", help="Persistent SimonK-stack clone (fetch only); remembered in the state file")
    parser.add_argument("--plugin-pins", help="Plugin pins folder for update-local.ps1; remembered")
    parser.add_argument("--vibe-dir", help="Installed /vibe skill folder (default: sibling 'vibe')")
    parser.add_argument("--state", help="State file (default %%LOCALAPPDATA%%/SimonK/vibe/vibe-update.json; "
                        "update-clis: vibe-cli-update.json)")
    parser.add_argument("--only", action="append", choices=AREA_IDS, help="Check only this area (repeatable)")
    parser.add_argument("--json", action="store_true", help="Print the state document instead of the summary")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if args.mode == "update-clis":
        path = Path(args.state) if args.state else state_path().with_name(CLI_STATE)
        ctx = Context(Runner(), mode=args.mode, vibe_dir=args.vibe_dir)
        try:
            previous = read_state(path)
            doc = with_history(update_clis(ctx, previous), previous)
        finally:
            ctx.close()
        write_state(path, doc)
        print(json.dumps(doc, ensure_ascii=False, indent=2, default=str) if args.json else cli_summary(doc, path))
        return cli_exit_code(doc)
    path = state_path(args.state)
    previous = read_state(path)
    config = previous.get("config") or {}
    repo = args.repo or config.get("repo")
    pins = args.plugin_pins or config.get("plugin_pins")
    if repo and not Path(repo).is_dir():
        parser.error("--repo is not a folder: %s" % repo)
    if repo and (Path(repo) / ".git").is_file():
        parser.error("--repo is a linked worktree; give the persistent ordinary clone: %s" % repo)
    if args.plugin_pins and not Path(args.plugin_pins).is_dir():
        parser.error("--plugin-pins is not a folder: %s" % args.plugin_pins)
    ctx = Context(Runner(), mode=args.mode, repo=repo, plugin_pins=pins, vibe_dir=args.vibe_dir,
                  previous=previous)
    try:
        doc = run(ctx, set(args.only) if args.only else None)
    finally:
        ctx.close()
    write_state(path, doc)
    print(json.dumps(doc, ensure_ascii=False, indent=2, default=str) if args.json else summary(doc, path))
    return exit_code(doc)


if __name__ == "__main__":
    raise SystemExit(main())
