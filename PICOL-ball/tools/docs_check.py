#!/usr/bin/env python3
"""Check docs size caps and broken relative markdown links (stdlib only).

Caps: docs/STATUS.md 3 KB, docs/milestones/*.md 6 KB, docs/phases/*.md 5 KB.
plans/, ref/, log/, templates/ and other files are exempt from caps.
docs/archive/ holds frozen history and is skipped entirely.
Links are checked in docs/**/*.md, README*.md and AGENTS.md; code spans and fenced
blocks are skipped. Exit code 1 if anything is wrong.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = 1024
CAPS = [("docs/STATUS.md", 3 * KB), ("docs/milestones/*.md", 6 * KB), ("docs/phases/*.md", 5 * KB)]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def md_files():
    files = set((ROOT / "docs").rglob("*.md"))
    files |= set(ROOT.glob("README*.md"))
    files |= {ROOT / "AGENTS.md"}
    skip = (ROOT / "docs" / "templates", ROOT / "docs" / "archive")  # placeholders / frozen history
    return sorted(f for f in files if f.is_file() and not any(d in f.parents for d in skip))


def strip_code(text):
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    problems = []
    for pattern, cap in CAPS:
        for f in sorted(ROOT.glob(pattern)):
            size = f.stat().st_size
            if size > cap:
                problems.append(f"SIZE  {f.relative_to(ROOT)}: {size} B > cap {cap} B")
    for f in md_files():
        text = strip_code(f.read_text(encoding="utf-8", errors="replace"))
        for target in LINK.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            if not (f.parent / path).resolve().exists():
                problems.append(f"LINK  {f.relative_to(ROOT)}: broken link -> {target}")
    for p in problems:
        print(p)
    print(f"docs_check: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
