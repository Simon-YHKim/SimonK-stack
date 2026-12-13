"""Run every offline unittest file in this repository, one process per file.

    python -B scripts/run_tests.py [--jobs N] [--timeout SECONDS] [FILE ...]

Files: scripts/tests/test_*.py, skills-src/*/scripts/test_*.py, tests/test_*.py,
or only the FILEs named (each must exist). Each runs unittest discovery
(`discover -s <dir> -p <file> -q`) in its own process, in parallel.
Prints per-file time and status (slowest first) and the output tail of every
failure. Exit code 0 only if every file passes; a timeout, a file that ran no
tests (counted from unittest's result, not its output), a process that ends
without reporting that count, or one that outlives cleanup counts as a failure.
"""
import argparse
import concurrent.futures
import os
import json
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ("scripts/tests/test_*.py", "skills-src/*/scripts/test_*.py", "tests/test_*.py")
TAIL_LINES = 40
CLEANUP_SECONDS = 30
# unittest discovery that also reports testsRun through a file named by the
# caller, apart from the test output (Python < 3.12 exits 0 when none ran).
CHILD = """import json, os, sys, unittest
result = unittest.main(module=None, argv=["unittest", *sys.argv[1:]], exit=False).result
with open(os.environ["RUN_TESTS_COUNT"], "w", encoding="utf-8") as count:
    json.dump({"tests_run": result.testsRun}, count)
sys.exit(0 if result.wasSuccessful() else 1)
"""


def discover():
    return sorted({p for pattern in PATTERNS for p in ROOT.glob(pattern) if p.is_file()})


def stop_tree(process):
    """Stop a timed-out test and everything it started; False if it outlives cleanup."""
    try:
        if os.name == "nt":
            # A test may leave pwsh/git grandchildren; /T stops them all, not just python.
            stopped = subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     timeout=CLEANUP_SECONDS).returncode == 0
        else:
            os.killpg(process.pid, signal.SIGKILL)
            stopped = True
    except (OSError, subprocess.SubprocessError):
        stopped = False
    if not stopped:
        try:
            process.kill()  # at least the test process itself
        except OSError:
            pass
    try:
        process.wait(timeout=CLEANUP_SECONDS)
        return True
    except subprocess.TimeoutExpired:
        return False


def tests_run(count_path):
    try:
        with open(count_path, encoding="utf-8") as count:
            return json.load(count)["tests_run"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def run_file(path, timeout):
    command = [sys.executable, "-B", "-c", CHILD, "discover", "-s", str(path.parent), "-p", path.name, "-q"]
    handle, count_path = tempfile.mkstemp(prefix="run-tests-count-", suffix=".json")
    os.close(handle)  # stays empty (no count) unless unittest finishes and writes it
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", RUN_TESTS_COUNT=count_path)
    start = time.monotonic()
    note = ""
    # A file, not a pipe: a lingering grandchild cannot block reading the output.
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        try:
            status = "pass" if process.wait(timeout=timeout) == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            status, note = "TIMEOUT", f"\n[run_tests] killed after the {timeout:g}s timeout"
            if not stop_tree(process):
                status = "STUCK"
                note += f"; pid {process.pid} still running {CLEANUP_SECONDS}s after kill"
        log.seek(0)
        output = log.read().decode("utf-8", "replace") + note
    count = tests_run(count_path)
    if status == "pass" and type(count) is not int:
        status, output = "FAIL", output + "\n[run_tests] the test process reported no test count"
    elif status == "pass" and count == 0:
        status = "EMPTY"
    try:
        os.unlink(count_path)
    except OSError:
        pass
    return path.relative_to(ROOT).as_posix(), status, time.monotonic() - start, output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="parallel files (default: CPU count)")
    parser.add_argument("--timeout", type=float, default=600, help="seconds per file (default: 600)")
    parser.add_argument("files", nargs="*", type=Path, help="run only these test files")
    args = parser.parse_args(argv)
    # Failure tails may hold text the console code page cannot encode (e.g. cp949).
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    files = [p.resolve() for p in args.files] or discover()
    missing = [str(p) for p in files if not p.is_file() or not p.is_relative_to(ROOT)]
    if missing or not files or args.jobs < 1 or args.timeout <= 0:
        print(f"No such test file in this repository: {', '.join(missing)}" if missing else
              "No test files found or invalid --jobs/--timeout", file=sys.stderr)
        return 2
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda path: run_file(path, args.timeout), files))
    wall = time.monotonic() - start
    results.sort(key=lambda row: row[2], reverse=True)
    for name, status, seconds, _ in results:
        print(f"{seconds:7.1f}s  {status:7}  {name}")
    failed = [row for row in results if row[1] != "pass"]
    for name, status, _, output in failed:
        print(f"\n===== {status}: {name} (last {TAIL_LINES} lines) =====")
        print("\n".join(output.rstrip().splitlines()[-TAIL_LINES:]))
    print(f"\n{len(results) - len(failed)}/{len(results)} files passed; wall {wall:.1f}s, "
          f"sum of file times {sum(row[2] for row in results):.1f}s, jobs {args.jobs}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
