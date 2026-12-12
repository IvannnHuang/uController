#!/usr/bin/env python3
"""Copy the report site (report/web/) to the owner's portfolio as picolball.html.

The portfolio page is the full draft report, TODO boxes included. Its files go in
assets/picolball/ and every bare filename in the HTML gets that prefix; CSS and JS
get a version stamp so browsers don't mix old and new. A small back link to the
portfolio home is added to the header. Nothing is committed: review, then commit
and push in the portfolio repo.

Run from PICOL-ball/: python3 -I tools/publish_portfolio.py [portfolio_dir]
(default portfolio_dir: ~/zkarim28.github.io)
"""
import re
import shutil
import sys
import time
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "report" / "web"
SITE = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "zkarim28.github.io"
PREFIX = "assets/picolball/"
BACK = '<a class="logo" href="#hero"><i></i>Pico(l)-ball</a>'
BACK_NEW = ('<span style="display:flex;align-items:center;gap:12px">'
            '<a href="index.html" title="Back to Zarif Karim\'s portfolio" '
            'style="color:inherit;text-decoration:none;opacity:.75">&larr;</a>' + BACK + '</span>')


def main():
    if not (SITE / "index.html").exists():
        sys.exit(f"not a portfolio checkout: {SITE}")
    out = SITE / PREFIX
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(p.name for p in WEB.iterdir() if p.is_file() and p.name != "index.html")
    for n in names:
        shutil.copy2(WEB / n, out / n)
    html = (WEB / "index.html").read_text(encoding="utf-8")
    stamp = time.strftime("%Y%m%d%H%M")
    known = "|".join(re.escape(n) for n in names)

    def fix(m):
        name = m.group(2)
        ver = f"?v={stamp}" if name.endswith((".css", ".js")) else ""
        return f'{m.group(1)}="{PREFIX}{name}{ver}"'

    html, count = re.subn(r'(src|href|poster|data-src|data-wide|data-tall|data-wide-poster|data-tall-poster)="(' + known + ')"', fix, html)
    if html.count(BACK) != 1:
        sys.exit("header logo link not found; update BACK in this script")
    html = html.replace(BACK, BACK_NEW)
    html = html.replace("</title>", "</title>\n<link rel=\"icon\" href=\"assets/img/kiwi.png\">", 1)
    (SITE / "picolball.html").write_text(html, encoding="utf-8")
    left = re.findall(r'(?:src|href|poster|data-src)="(?!#|https?:|mailto:|assets/|index\.html)([^"]+)"', html)
    print(f"copied {len(names)} files to {out}, rewrote {count} links")
    if left:
        print("unrewritten relative links:", sorted(set(left)))


if __name__ == "__main__":
    main()
