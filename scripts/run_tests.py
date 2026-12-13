"""Run every offline unittest file in this repository, one process per file.

    python -B scripts/run_tests.py [--jobs N] [--timeout SECONDS] [FILE ...]

Files: scripts/tests/test_*.py, skills-src/*/scripts/test_*.py, tests/test_*.py,
or only the FILEs named (each must exist). Each runs as
`python -B -m unittest discover -s <dir> -p <file> -q`, in parallel.
Prints per-file time and status (slowest first) and the output tail of every
failure. Exit code 0 only if every file passes; a timeout, a file that ran no
tests, or a test process that outlives cleanup counts as a failure.
"""
import argparse
import concurrent.futures
import os
import re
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
NO_TESTS = re.compile(r"^Ran 0 tests\b", re.M)  # Python < 3.12 still exits 0 here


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


def run_file(path, timeout):
    command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(path.parent), "-p", path.name, "-q"]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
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
    if status == "pass" and NO_TESTS.search(output):
        status = "EMPTY"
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
