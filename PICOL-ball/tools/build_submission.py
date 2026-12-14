#!/usr/bin/env python3
"""Package the report website for submission, in three versions. The page itself is not changed.

report/web/index.html is the finished report. This script makes three copies of it, each in one
flat folder named after our netids (course rule: all files in one directory), index.html on top:

  main/          THE SUBMISSION. The page as it is, with JavaScript.
                 report/submission/main/zk67_adl94_qh229/ and main/zk67_adl94_qh229.zip
  backup/        Backup only: same look, no JavaScript (each scroll story becomes still
                 pictures, one per step). backup/zk67_adl94_qh229_backup.zip
  backup_plain/  Last-resort backup: plain HTML page plus pictures, no CSS file, no JavaScript.
                 backup_plain/zk67_adl94_qh229_backup_plain.zip

Every zip holds a folder named zk67_adl94_qh229. report/submission/README.md says which to submit.

The still pictures are screenshots of the real page, taken with headless Google Chrome.
It also writes the portfolio pages: picolball.html (main, assets in assets/picolball/) and
picolball_submission.html (backup, assets in assets/picolball_submission/).

Run from PICOL-ball/: python3 -I tools/build_submission.py [portfolio_dir]
"""
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "report" / "web"
SUB = ROOT / "report" / "submission"
NAME = "zk67_adl94_qh229"
SITE = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "zkarim28.github.io"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
# Window size for each story's pictures: smaller windows make the drawing's text larger.
SHOT_SIZE = {"modes": (840, 430), "rally": (1200, 620), "swing": (900, 460), "pipeline": (1000, 560),
             "gate": (860, 520), "timing": (900, 480), "strokes": (900, 460)}
SHOT_SCALE = 1.5
WIDE = {"rally"}  # stories with dense text: one big picture per row
# Each picture is taken 80% of the way through its step, except where that misses the point of the step.
SHOT_AT = {("timing", 6): 0.74}  # the Late step: show LATE, not the MISSED at its end
STEPS = "step_"  # still pictures: step_<story>_<n>.png

src = (WEB / "index.html").read_text(encoding="utf-8")
assert "<video" not in src and ".mp4" not in src, "the submission page must not use videos"
ASSET = r'[A-Za-z0-9_]+\.[a-z0-9]+'


def linked(html):
    local = set(re.findall(r'(?:src|href)="([^"#:?]+)"', html))
    bad = sorted(n for n in local if not re.fullmatch(ASSET, n))
    assert not bad, f"local files must sit next to index.html and use only letters, digits and underscores: {bad}"
    names = sorted(local)
    missing = [n for n in names if not (WEB / n).exists() and not n.startswith(STEPS)]
    assert not missing, f"linked files missing from report/web: {missing}"
    return names


def package(folder, zip_name, html, extra=None):
    """Write index.html plus every file it links to, then zip it as NAME/..."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for n in linked(html):
        shutil.copy2((extra or {}).get(n, WEB / n), folder / n)
    (folder / "index.html").write_text(html, encoding="utf-8")
    zp = folder.parent / zip_name
    for old in folder.parent.glob("*.zip"):
        old.unlink()
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                z.write(p, f"{NAME}/{p.relative_to(folder).as_posix()}")
    files = [p for p in folder.rglob("*") if p.is_file()]
    print(f"{folder.relative_to(ROOT)}: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB;"
          f" {zp.name} {zp.stat().st_size / 1e6:.1f} MB")


# ---------- main version (the submission) ----------
package(SUB / "main" / NAME, NAME + ".zip", src)

# ---------- still pictures of every story step ----------
STORY = re.compile(r'<section class="story" id="(\w+)"([^>]*)>(.*?)\n</section>', re.S)
PILL = re.compile(r'<li data-at="([\d.]+)" data-caption="(.*?)">(.*?)</li>')
stories = [(m.group(1), m.group(2), m.group(3)) for m in STORY.finditer(src) if m.group(1) != "hero"]
assert stories, "no scroll stories found"

shots = []  # (story id, step number, progress p)
for sid, _, body in stories:
    ats = [float(a) for a, _, _ in PILL.findall(body)]
    for i, a in enumerate(ats):
        nxt = ats[i + 1] if i + 1 < len(ats) else 1.0
        shots.append((sid, i + 1, SHOT_AT.get((sid, i + 1), round(a + 0.8 * (nxt - a), 4))))

assert CHROME.exists(), f"Google Chrome not found at {CHROME}: it takes the still pictures"
tmp = Path(tempfile.mkdtemp(prefix="picol_stills_"))
stills = {}


def shoot(job):
    sid, n, p = job
    hide = (f"<style>#top,#progress,main>*:not(#{sid}),footer{{display:none!important}}#{sid}{{height:100vh!important}}"
            f"#{sid} .stage{{position:relative;height:100vh;padding:8px!important}}"
            f"#{sid} .stage-head,#{sid} .caption,#{sid} .pills,#{sid} .bar,#{sid} .hint{{display:none!important}}</style>"
            f"<script>window.__forceP={{{sid}:{p}}}</script>")
    page = src.replace('<link rel="stylesheet" href="report.css">',
                       f'<base href="{WEB.as_uri()}/"><link rel="stylesheet" href="report.css">{hide}', 1)
    html, png = tmp / f"{sid}_{n}.html", tmp / f"{sid}_{n}.png"
    html.write_text(page, encoding="utf-8")
    subprocess.run([str(CHROME), "--headless=new", "--hide-scrollbars", f"--user-data-dir={tmp / ('u_' + sid + str(n))}",
                    f"--force-device-scale-factor={SHOT_SCALE}", "--window-size=%d,%d" % SHOT_SIZE.get(sid, (1000, 520)),
                    f"--screenshot={png}", "--virtual-time-budget=2500", html.as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    assert png.exists() and png.stat().st_size > 5000, f"no picture for {sid} step {n}"
    return f"{STEPS}{sid}_{n}.png", png


with ThreadPoolExecutor(6) as pool:
    stills = dict(pool.map(shoot, shots))
print(f"{len(stills)} still pictures taken")

# ---------- backup: no-JavaScript version ----------
def caption(label, cap):
    if not cap.strip():
        return f"<b>{label}</b>"
    if re.search(r"\b" + re.escape(label) + r"\b", re.sub(r"<[^>]+>", "", cap), re.I):
        return cap.strip()  # the caption already names the step
    return f"<b>{label}</b>: {cap.strip()}"


def still_section(m):
    sid, attrs, body = m.group(1), m.group(2), m.group(3)
    if sid == "hero":
        caps = [c for _, c, _ in PILL.findall(body) if c.strip()]
        body = body.replace('<p class="caption"></p>', '<p class="caption">' + "<br>".join(caps) + "</p>", 1)
        return f'<section class="story" id="{sid}"{attrs}>{body}\n</section>'
    head = re.search(r'<div class="stage-head">(.*?)</div>', body).group(1)
    head = head.replace('<h2 id="swingVerb">Swing <span>a forehand</span>.</h2>', "<h2>Four <span>strokes</span>.</h2>")
    figs, (w, h) = [], SHOT_SIZE.get(sid, (1000, 520))
    for n, (_, cap, label) in enumerate(PILL.findall(body), 1):
        img = f"{STEPS}{sid}_{n}.png"
        figs.append(f'      <figure><a href="{img}"><img src="{img}" alt="{label}" loading="lazy" '
                    f'width="{w}" height="{h}"></a><figcaption>{caption(label, cap)}</figcaption></figure>')
    attrs = re.sub(r'\s*style="[^"]*"', "", attrs)
    return (f'<section class="section" id="{sid}"{attrs}>\n  <div class="wrap">\n    {head}\n    <div class="steps{' wide' if sid in WIDE else ''}">\n'
            + "\n".join(figs) + "\n    </div>\n  </div>\n</section>")


nojs = re.sub(r"<script\b.*?</script>\s*", "", src, flags=re.S)
nojs = nojs.replace('<div id="progress"></div>\n', "")
nojs = STORY.sub(still_section, nojs)
nojs = nojs.replace('<link rel="stylesheet" href="submission.css">',
                    '<link rel="stylesheet" href="submission.css">\n<link rel="stylesheet" href="nojs.css">', 1)
assert "<script" not in nojs and "__forceP" not in nojs
package(SUB / "backup" / NAME, NAME + "_backup.zip", nojs, stills)


# ---------- backup_plain: plain HTML version ----------
class Plain(HTMLParser):
    """Keeps the words, tables, pictures and drawings. Drops classes, layout boxes and scripts."""
    DROP_TAGS = {"script", "style", "link", "header"}
    DROP_CLASS = {"hint", "bar", "pills", "caption", "chap-arrow", "hero-shade", "emoji", "lanekey", "chap-k"}
    KEEP_ATTR = {"id", "href", "src", "alt", "colspan", "rowspan", "open", "width", "height", "loading",
                 "lang", "charset", "name", "content", "title", "frameborder", "allow", "referrerpolicy", "allowfullscreen"}
    VOID = {"img", "br", "hr", "meta", "link", "input", "source", "wbr"}
    RENAME = {"h2": "h3", "h3": "h4", "strong": "b"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out, self.stack, self.skip, self.svg, self.space, self.pre = [], [], 0, 0, False, 0

    def emit(self, s):
        self.out.append(s)

    def handle_decl(self, d):
        self.emit(f"<!{d}>\n")

    def handle_starttag(self, tag, attrs):
        if self.skip:
            self.skip += tag not in self.VOID
            return
        if self.svg or tag == "svg":
            self.svg += 1
            self.emit(self.get_starttag_text())
            return
        a = dict(attrs)
        cls = set((a.get("class") or "").split())
        if tag in self.DROP_TAGS or cls & self.DROP_CLASS or a.get("id") == "progress":
            self.skip = tag not in self.VOID
            return
        if "band" in a:
            out = "h2"
        elif "rubk" in cls:
            out = "h3"
        elif "kick" in cls or "steps" in cls:
            out = "p" if "kick" in cls else "div"
        elif tag == "span" or tag == "i":
            out = None
        else:
            out = self.RENAME.get(tag, tag)
        if tag in self.VOID:
            self.emit(self.tag(out, attrs))
            return
        self.stack.append(out)
        self.pre += out == "pre"
        if out is None:
            if self.out and self.out[-1][-1:] not in (" ", "\n", "(", ">"):
                self.emit(" ")
            elif self.out and self.out[-1].endswith(("</b>", "</em>", "</a>")):
                self.emit(" ")
            return
        self.emit(self.tag(out, attrs))

    def tag(self, out, attrs):
        keep = "".join(f' {k}="{v}"' if v is not None else f" {k}" for k, v in attrs if k in self.KEEP_ATTR)
        return f"<{out}{keep}>"

    def handle_startendtag(self, tag, attrs):
        if self.skip:
            return
        if self.svg:
            self.emit(self.get_starttag_text())
        else:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= tag not in self.VOID
            return
        if self.svg:
            self.svg -= 1
            self.emit(f"</{tag}>")
            return
        if tag in self.VOID or not self.stack:
            return
        out = self.stack.pop()
        self.pre -= out == "pre"
        if out is None and self.pre:
            self.emit("  ")  # a label inside a code block, like "PC → Pico"
        elif out is None:
            self.space = True
        else:
            self.emit(f"</{out}>")

    def handle_data(self, d):
        if self.skip:
            return
        if self.space and d[:1].isalnum():
            d = " " + d
        self.space = False
        self.emit(d)

    def handle_entityref(self, name):
        self.skip or self.emit(f"&{name};")

    def handle_charref(self, name):
        self.skip or self.emit(f"&#{name};")


def plain_page(html):
    # bands become headings, the top bar becomes a contents line, the hero becomes a title block
    html = re.sub(r'<div class="chap" id="(\w+)"[^>]*><div class="wrap">(?:<span class="chap-k">.*?</span>)?<strong>(.*?)</strong>.*?</div></div>',
                  r'<h2 band id="\1">\2</h2>', html)
    links = re.search(r'<nav id="nav">(.*?)</nav>', html, re.S).group(1)
    links = " · ".join(a.strip() for a in re.findall(r"<a [^>]*>.*?</a>", links))
    hero = re.search(r'<section class="story" id="hero".*?\n</section>', html, re.S).group(0)
    title = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", hero).group(1)).replace("🏓", "").strip()
    kick = re.search(r'<span class="kick">(.*?)</span>', hero).group(1)
    line = re.search(r'id="heroLine">(.*?)</p>', hero).group(1)
    meta = re.search(r'class="hero-meta">(.*?)</p>', hero).group(1)
    img = re.search(r'<img class="hv" src="(.*?)"', hero).group(1)
    caps = "<br>".join(re.sub(r"\s+$", "", c) for c in re.search(r'<p class="caption">(.*?)</p>', hero).group(1).split("<br>"))
    html = html.replace(hero, f'<section id="hero">\n<h1>{title}</h1>\n<p>{kick}</p>\n<p><b>{line}</b></p>\n<p>{meta}</p>\n'
                              f'<p>Contents: {links}</p>\n<figure><img src="{img}" alt="{title} being played in the lab"><figcaption>{caps}</figcaption></figure>\n</section>', 1)
    p = Plain()
    p.feed(html)
    p.close()
    page = "".join(p.out)
    style = "<style>\n" + re.sub(r"/\*.*?\*/\s*", "", (WEB / "basic.css").read_text(encoding="utf-8"), flags=re.S) + "</style>\n"
    page = page.replace("</head>", style + "</head>", 1)
    page = re.sub(r"\n\s*\n(\s*\n)+", "\n\n", page)
    return page


basic = plain_page(nojs)
assert "<script" not in basic and "<link" not in basic and 'class="story"' not in basic
package(SUB / "backup_plain" / NAME, NAME + "_backup_plain.zip", basic, stills)


# ---------- portfolio pages ----------
def portfolio(html, page_name, prefix, extra=None):
    out = SITE / prefix
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    names = linked(html)
    for n in names:
        shutil.copy2((extra or {}).get(n, WEB / n), out / n)
    stamp = time.strftime("%Y%m%d%H%M")
    known = "|".join(re.escape(n) for n in names)
    page = re.sub(r'(src|href)="(' + known + ')"',
                  lambda m: f'{m.group(1)}="{prefix}{m.group(2)}' + (f'?v={stamp}"' if m.group(2).endswith((".css", ".js")) else '"'), html)
    page = page.replace('<a class="logo" href="#hero"><i></i>Pico(l)-ball</a>',
                        '<span style="display:flex;align-items:center;gap:12px"><a href="index.html" title="Back to the portfolio" '
                        'style="color:inherit;text-decoration:none;opacity:.75">&larr;</a><a class="logo" href="#hero"><i></i>Pico(l)-ball</a></span>', 1)
    page = page.replace("</title>", "</title>\n<meta name=\"robots\" content=\"noindex\">", 1)
    (SITE / page_name).write_text(page, encoding="utf-8")
    print(f"portfolio: {SITE / page_name}")


if (SITE / "index.html").exists():
    portfolio(src, "picolball.html", "assets/picolball/")
    portfolio(nojs, "picolball_submission.html", "assets/picolball_submission/", stills)
shutil.rmtree(tmp, ignore_errors=True)
