#!/usr/bin/env python3
"""Offline entrypoint for the Background UI Workflow skill."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "core"
SUPPORTED = {
    "skill": "background-ui-workflow",
    "mode": "offline-only",
    "supports": ["synthetic-browser", "synthetic-desktop"],
    "live_adapters": [],
    "live_actions_allowed": False,
}


def emit(result):
    print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))


def compatible_runtime():
    if sys.version_info >= (3, 10):
        return sys.executable
    for version in ("3.12", "3.11", "3.10"):
        path = Path.home() / ".local" / "bin" / ("python" + version)
        if not path.is_file():
            continue
        try:
            probe = subprocess.run(
                [str(path), "-E", "-S", "-B", "-c",
                 "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=2, check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if probe.returncode == 0:
            return str(path)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "demo", "compare", "self-test", "live"))
    args = parser.parse_args(argv)
    if args.command == "status":
        emit(SUPPORTED)
        return 0
    if args.command == "live":
        emit({"status": "blocked", "reason": "no-verified-live-background-adapter"})
        return 3
    helper = {
        "demo": ["locator.py"],
        "compare": ["reply_demo.py"],
        "self-test": ["-m", "unittest", "-v", "test_locator"],
    }[args.command]
    runtime = compatible_runtime()
    if runtime is None:
        emit({"status": "blocked", "reason": "offline-demo-requires-python-3.10-or-later"})
        return 4
    return subprocess.run([runtime, "-E", "-S", "-B", *helper], cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
