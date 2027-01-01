#!/usr/bin/env python3
# PURPOSE: Fail when the old project title comes back in any user-facing text, and confirm the new title Base Liquidator is in place.
"""PURPOSE: Guard the Base Liquidator title rename: no old spelling in user-facing text, and the new title present."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

OLD_PATTERNS = [
    (re.compile(r"flash[\s_-]*liquidator[\s_-]*v\s*2", re.I), "old product title"),
    (re.compile(r"flash[\s_-]*liquidator[\s_-]*bundle", re.I), "old bundle title"),
]
NEW_TITLE = "Base Liquidator"
ROOT_FILES = ["README.md", "package.json"]
USER_FACING_DIRS = ["site"]
DOC_DIRS = ["docs"]
SKIP_PARTS = ("__pycache__", ".git")


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def candidate_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ROOT_FILES:
        p = root / name
        if p.is_file():
            files.append(p)
    for folder in USER_FACING_DIRS:
        base = root / folder
        if base.is_dir():
            for p in sorted(base.rglob("*")):
                if p.is_file() and p.suffix.lower() in {".html", ".htm", ".js", ".css", ".md", ".json", ".txt"}:
                    files.append(p)
    for folder in DOC_DIRS:
        base = root / folder
        if base.is_dir():
            for p in sorted(base.rglob("*.md")):
                if p.is_file():
                    files.append(p)
    out = []
    for p in files:
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        out.append(p)
    return sorted(set(out))


def read_text(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:4096]:
        return None
    return raw.decode("utf-8", "replace")


def check(root: Path) -> list[str]:
    errors: list[str] = []
    for path in candidate_files(root):
        text = read_text(path)
        if text is None:
            continue
        rel = path.relative_to(root).as_posix()
        for rx, label in OLD_PATTERNS:
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                errors.append(f"TITLE_OLD {rel}:{line} {label} found in user-facing text; use {NEW_TITLE}")
    readme = root / "README.md"
    readme_text = read_text(readme) if readme.exists() else None
    if readme_text is None:
        errors.append("TITLE_NEW README.md missing; cannot confirm the heading")
    else:
        first_heading = ""
        for line in readme_text.splitlines():
            if line.startswith("# "):
                first_heading = line.strip()
                break
        if first_heading != f"# {NEW_TITLE}":
            errors.append(f"TITLE_NEW README.md heading is '{first_heading or '(missing)'}', must be '# {NEW_TITLE}'")
    site_dir = root / "site"
    html_files = sorted(site_dir.glob("*.html")) if site_dir.is_dir() else []
    if not html_files:
        errors.append("TITLE_NEW site/ has no HTML pages to confirm the new title")
    for path in html_files:
        text = read_text(path) or ""
        m = re.search(r"<title>(.*?)</title>", text, re.S | re.I)
        rel = path.relative_to(root).as_posix()
        if not m or NEW_TITLE not in m.group(1):
            errors.append(f"TITLE_NEW {rel} page title does not contain {NEW_TITLE}")
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            data = json.loads((read_text(pkg) or "{}"))
        except json.JSONDecodeError:
            data = {}
        if NEW_TITLE not in str(data.get("description", "")):
            errors.append(f"TITLE_NEW package.json description does not contain {NEW_TITLE}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Guard the Base Liquidator title rename.")
    ap.add_argument("--check", action="store_true", help="fail when the old title is present or the new title is missing")
    ap.add_argument("--root", default="")
    args = ap.parse_args()
    root = Path(args.root).resolve() if args.root else repo_root()
    errors = check(root)
    if errors:
        for err in errors:
            print(err)
        print(f"title-check: FAILED with {len(errors)} error(s)")
        return 1
    print(f"title-check: OK ({NEW_TITLE} in place; no old spelling in user-facing text)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
