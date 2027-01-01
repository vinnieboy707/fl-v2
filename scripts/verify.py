#!/usr/bin/env python3
# PURPOSE: Run every Base Liquidator check in strict mode and fail on any failure or warning.
"""PURPOSE: Run file purposes, AGENTS rules, the title guard and the full test suite; zero failures and zero warnings."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import sys as _sys
from pathlib import Path

sys.dont_write_bytecode = True
WARNING_RE = re.compile(r"^\s*(?:WARN(?:ING)?\b|warning:)", re.I)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def run_gate(root: Path, args: list[str]) -> tuple[str, int, str, int]:
    name = " ".join(args[:2])
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": __import__("os").environ.get("PATH", "")}
    proc = subprocess.run(
        [sys.executable, *args],
        cwd=root,
        capture_output=True,
        text=True,
        env=env,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    warnings = sum(1 for line in output.splitlines() if WARNING_RE.match(line))
    return name, proc.returncode, output, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Base Liquidator strict verify gate.")
    ap.add_argument("mode", nargs="?", default="strict", help="strict (default) or normal")
    ap.add_argument("--strict", action="store_true", help="treat any warning as a failure (default)")
    ap.add_argument("--normal", action="store_true", help="report warnings without failing on them")
    ap.add_argument("--root", default="")
    args = ap.parse_args()
    strict = not args.normal
    root = Path(args.root).resolve() if args.root else repo_root()
    gates = [
        ["scripts/file_purposes.py", "--check", "--root", str(root)],
        ["scripts/agents_rules.py", "--check", "--root", str(root)],
        ["scripts/title_check.py", "--check", "--root", str(root)],
        ["-m", "unittest", "discover", "-s", "tests"],
    ]
    failures = 0
    warnings = 0
    for gate in gates:
        name, code, output, warns = run_gate(root, gate)
        print(f"== {name} ==")
        if output.strip():
            print(output.rstrip())
        warnings += warns
        if warns:
            print(f"WARN {name} reported {warns} warning(s)")
        if code != 0:
            failures += 1
            print(f"FAIL {name} exited {code}")
        else:
            print(f"PASS {name}")
    mode = "strict" if strict else "normal"
    if failures or (strict and warnings):
        print(f"verify: FAILED ({mode}; failures: {failures}, warnings: {warnings})")
        return 1
    print(f"verify: PASS ({mode}; failures: 0, warnings: 0)")
    return 0


if __name__ == "__main__":
    _sys.exit(main())
