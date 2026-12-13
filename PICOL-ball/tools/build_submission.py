#!/usr/bin/env python3
"""Package the report page for submission. The page itself is not changed.

report/web/index.html is the finished report: what you open there is exactly what is
submitted. This script copies it and only the files it links to into one flat folder,
zips that folder, and puts a test copy in the portfolio.

Output:
  report/submission/zk67_adl94_qh229/      index.html + its files, relative links only
  report/submission/zk67_adl94_qh229.zip   upload this to Box
  <portfolio>/picolball_submission.html    test copy (assets in assets/picolball_submission/)

Run from PICOL-ball/: python3 -I tools/build_submission.py [portfolio_dir]
"""
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "report" / "web"
NAME = "zk67_adl94_qh229"
OUT = ROOT / "report" / "submission" / NAME
SITE = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "zkarim28.github.io"
PREFIX = "assets/picolball_submission/"

src = (WEB / "index.html").read_text(encoding="utf-8")
assert "<video" not in src and ".mp4" not in src, "the submission page must not use videos"

# ---------- the folder: index.html plus every local file it links to ----------
names = sorted(set(re.findall(r'(?:src|href|poster)="([^":#?/]+\.[a-z0-9]+)"', src)))
bad = [n for n in names if not re.fullmatch(r"[A-Za-z0-9_]+\.[a-z0-9]+", n)]
assert not bad, f"file names may use only letters, digits and underscores: {bad}"
missing = [n for n in names if not (WEB / n).exists()]
assert not missing, f"linked files missing from report/web: {missing}"
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for n in names:
    shutil.copy2(WEB / n, OUT / n)
(OUT / "index.html").write_text(src, encoding="utf-8")
zp = OUT.parent / (NAME + ".zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.iterdir()):
        z.write(p, f"{NAME}/{p.name}")
size = sum(p.stat().st_size for p in OUT.iterdir())
print(f"{OUT}: {len(names) + 1} files, {size / 1e6:.1f} MB; zip {zp.stat().st_size / 1e6:.1f} MB")

# ---------- portfolio test copy ----------
if (SITE / "index.html").exists():
    out = SITE / PREFIX
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for n in names:
        shutil.copy2(OUT / n, out / n)
    stamp = time.strftime("%Y%m%d%H%M")
    known = "|".join(re.escape(n) for n in names)
    page = re.sub(r'(src|href|poster)="(' + known + ')"',
                  lambda m: f'{m.group(1)}="{PREFIX}{m.group(2)}' + (f'?v={stamp}"' if m.group(2).endswith((".css", ".js")) else '"'), src)
    page = page.replace('<a class="logo" href="#hero"><i></i>Pico(l)-ball</a>',
                        '<span style="display:flex;align-items:center;gap:12px"><a href="index.html" title="Back to the portfolio" '
                        'style="color:inherit;text-decoration:none;opacity:.75">&larr;</a><a class="logo" href="#hero"><i></i>Pico(l)-ball</a></span>', 1)
    page = page.replace("</title>", "</title>\n<meta name=\"robots\" content=\"noindex\">", 1)
    (SITE / "picolball_submission.html").write_text(page, encoding="utf-8")
    print(f"portfolio test copy: {SITE / 'picolball_submission.html'}")
