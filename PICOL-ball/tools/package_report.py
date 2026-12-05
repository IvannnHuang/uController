#!/usr/bin/env python3
"""Check and zip the report web page for course submission (stdlib only).

Usage: python3 tools/package_report.py <netids>     e.g. abc12_def34_ghi56

Checks report/web/ against the course rules (docs/ref/final-report-requirements.md):
filenames use only letters, digits and underscores (plus one extension); every
local src/href in the HTML, CSS and JS is relative and matches a file with the
exact same case; no page resource loads from the internet. Then copies the files
to logs/report/<netids>/ and writes logs/report/<netids>.zip (logs/ is ignored).
Exit code 1 on any problem; nothing is written in that case.
"""
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "report" / "web"
NAME = re.compile(r"^[A-Za-z0-9_]+\.[A-Za-z0-9]+$")
REF = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']|url\(\s*["']?([^"')]+)["']?\s*\)""")


def problems():
    found = []
    files = sorted(p for p in WEB.rglob("*") if p.is_file() and p.name != ".DS_Store")
    names = {p.relative_to(WEB).as_posix() for p in files}
    for p in files:
        rel = p.relative_to(WEB)
        if any(not re.fullmatch(r"[A-Za-z0-9_]+", d) for d in rel.parts[:-1]) or not NAME.match(p.name):
            found.append(f"bad filename: {rel}")
    for p in files:
        if p.suffix not in (".html", ".css", ".js"):
            continue
        for m in REF.finditer(p.read_text(encoding="utf-8")):
            ref = (m.group(1) or m.group(2)).strip()
            if ref.startswith(("#", "data:", "mailto:")) or "+" in ref:
                continue
            if re.match(r"^[a-z]+://", ref) or ref.startswith("//"):
                if m.group(1) and re.search(r"href\s*=", m.group(0)) and p.suffix == ".html" and "<link" not in \
                        p.read_text(encoding="utf-8")[max(0, m.start() - 40):m.start()]:
                    continue  # ordinary outbound hyperlink
                found.append(f"{p.name}: loads from the internet: {ref}")
                continue
            path = ref.split("#")[0].split("?")[0]
            if not path:
                continue
            if path.startswith("/") or ".." in path.split("/"):
                found.append(f"{p.name}: link not relative to the main page: {ref}")
            elif path not in names:
                close = [n for n in names if n.lower() == path.lower()]
                found.append(f"{p.name}: {ref} " + (f"differs in case from {close[0]}" if close else "is missing"))
    if "index.html" not in names:
        found.append("index.html is missing")
    return found, files


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-z]+[0-9]+(_[a-z]+[0-9]+)*", sys.argv[1]):
        sys.exit(__doc__)
    netids = sys.argv[1]
    found, files = problems()
    for f in found:
        print("PROBLEM", f)
    if found:
        sys.exit(1)
    out = ROOT / "logs" / "report"
    target = out / netids
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for p in files:
        dest = target / p.relative_to(WEB)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    archive = out / f"{netids}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(target.rglob("*")):
            z.write(p, p.relative_to(out).as_posix())
    print(f"{len(files)} files checked; wrote {archive.relative_to(ROOT)} ({archive.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
