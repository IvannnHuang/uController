"""Build an offline HTML notebook from repository Markdown; no dependencies.

Supports the Markdown used here: headings, paragraphs, links/images, inline code,
bold text, flat lists, tables, blockquotes, and fenced code. Raw HTML is escaped.
Run from any working directory: python /path/to/repo/tools/build_docs.py
"""
import html
import os
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/index.html"
DOCUMENTS = (
    ("weekly-report", "Weekly report", ROOT / "docs/weekly_report_2026-11-12.md"),
    ("plan", "Execution plan", ROOT / "docs/project_plan.md"),
    ("log", "Project log", ROOT / "docs/project_log.md"),
    ("overview", "Setup & hardware", ROOT / "README.md"),
    ("handle", "Handle CAD & printing", ROOT / "cad/README.md"),
    ("class-reference", "Class IMU reference", ROOT / "docs/class_imu_reference.md"),
)
ROUTES = {path.resolve(): "doc-" + key for key, _, path in DOCUMENTS}
TOKEN = re.compile(r"(`[^`]+`|!\[([^\]]*)\]\(([^)]+)\)|\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*)")
HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
LIST = re.compile(r"^\s*([-*]|\d+\.)\s+(.+)$")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def local_url(path):
    return quote(os.path.relpath(path, OUTPUT.parent).replace(os.sep, "/"), safe="/._-")


def target_url(target, source):
    parts = urlsplit(target)
    if parts.scheme:
        return target if parts.scheme.lower() in ("https", "http", "mailto") else "#"
    if parts.netloc:
        return "https:" + target
    path = (source.parent / unquote(parts.path)).resolve() if parts.path else source.resolve()
    if path in ROUTES:
        anchor = ROUTES[path]
        return "#" + anchor + ("-" + parts.fragment if parts.fragment else "")
    return local_url(path) + ("#" + parts.fragment if parts.fragment else "")


def inline(text, source):
    output, cursor = [], 0
    for match in TOKEN.finditer(text):
        output.append(html.escape(text[cursor:match.start()]))
        token = match.group(0)
        if token.startswith("`"):
            output.append("<code>" + html.escape(token[1:-1]) + "</code>")
        elif token.startswith("!["):
            href = html.escape(target_url(match.group(3), source), quote=True)
            output.append('<img loading="lazy" src="' + href + '" alt="' + html.escape(match.group(2), quote=True) + '">')
        elif token.startswith("["):
            href = html.escape(target_url(match.group(5), source), quote=True)
            output.append('<a href="' + href + '">' + inline(match.group(4), source) + "</a>")
        else:
            output.append("<strong>" + inline(match.group(6), source) + "</strong>")
        cursor = match.end()
    output.append(html.escape(text[cursor:]))
    return "".join(output)


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_separator(line):
    return "|" in line and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells(line))


def starts_block(line):
    stripped = line.strip()
    return (HEADING.match(line) or LIST.match(line) or stripped.startswith("```")
            or stripped.startswith(">") or stripped in ("---", "***"))


def render(markdown, source, prefix):
    lines, output, index = markdown.splitlines(), [], 0
    headings = {}
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if stripped.startswith("```"):
            block = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                block.append(lines[index])
                index += 1
            if index == len(lines):
                raise ValueError("Unclosed code fence: " + str(source))
            output.append("<pre><code>" + html.escape("\n".join(block)) + "</code></pre>")
            index += 1
            continue
        heading = HEADING.match(line)
        if heading:
            depth = min(len(heading.group(1)) + 1, 6)
            base = prefix + "-" + slug(heading.group(2))
            count = headings.get(base, 0)
            headings[base] = count + 1
            anchor = base + ("-" + str(count) if count else "")
            output.append('<h{0} id="{1}">{2}<a class="permalink" href="#{1}" aria-label="Link to this section">#</a></h{0}>'.format(
                depth, anchor, inline(heading.group(2), source)))
            index += 1
            continue
        if index + 1 < len(lines) and "|" in line and table_separator(lines[index+1]):
            header = cells(line)
            output.append('<div class="table-wrap"><table><thead><tr>' + "".join(
                "<th>" + inline(cell, source) + "</th>" for cell in header) + "</tr></thead><tbody>")
            index += 2
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                row = cells(lines[index])
                if len(row) != len(header):
                    raise ValueError("Table column mismatch: " + str(source))
                output.append("<tr>" + "".join("<td>" + inline(cell, source) + "</td>" for cell in row) + "</tr>")
                index += 1
            output.append("</tbody></table></div>")
            continue
        item = LIST.match(line)
        if item:
            ordered = item.group(1)[0].isdigit()
            tag = "ol" if ordered else "ul"
            start = ' start="' + item.group(1)[:-1] + '"' if ordered else ""
            output.append("<" + tag + start + ">")
            while index < len(lines):
                item = LIST.match(lines[index])
                if not item or item.group(1)[0].isdigit() != ordered:
                    break
                output.append("<li>" + inline(item.group(2), source) + "</li>")
                index += 1
            output.append("</" + tag + ">")
            continue
        if stripped in ("---", "***"):
            output.append("<hr>")
            index += 1
            continue
        if stripped.startswith(">"):
            block = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                block.append(lines[index].strip()[1:].strip())
                index += 1
            output.append("<blockquote>" + inline(" ".join(block), source) + "</blockquote>")
            continue
        paragraph = [stripped]
        index += 1
        while index < len(lines) and lines[index].strip() and not starts_block(lines[index]):
            if index + 1 < len(lines) and "|" in lines[index] and table_separator(lines[index+1]):
                break
            paragraph.append(lines[index].strip())
            index += 1
        output.append("<p>" + inline(" ".join(paragraph), source) + "</p>")
    return "\n".join(output)


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="PICOL-ball execution plan, project log, setup guide, and class IMU reference.">
<title>PICOL-ball | Project notebook</title>
<style>
:root{color-scheme:light;--ink:#172e3c;--muted:#526777;--line:#dbe4e5;--paper:#fff;--accent:#096e61;--nav:#102b32}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}body{margin:0;background:#f2f5f3;color:var(--ink);font:16px/1.75 "Segoe UI",Arial,sans-serif}a{color:var(--accent);text-underline-offset:3px}a:hover{color:#07473f}a:focus-visible,button:focus-visible{outline:3px solid #e9b04a;outline-offset:4px}.skip{position:absolute;left:16px;top:-100px;background:white;padding:12px;z-index:9}.skip:focus{top:12px}
.sidebar{position:fixed;inset:0 auto 0 0;width:258px;padding:34px 25px;background:var(--nav);color:#e6f4ed;overflow-y:auto}.wordmark{font-size:25px;font-weight:800;letter-spacing:.02em;line-height:1.2}.sidebar p{font-size:13px;color:#b4cdd0;line-height:1.6}.eyebrow{font-size:11px;letter-spacing:.14em;font-weight:700;text-transform:uppercase}.sidebar .eyebrow{color:#8ed7bf;margin:28px 0 12px}.sidebar nav a{display:block;border:1px solid #315057;border-radius:8px;margin:9px 0;padding:10px 12px;text-decoration:none;color:#edf8f4;font-weight:600}.sidebar nav a:hover{background:#21414a}.sidebar .foot{border-top:1px solid #315057;margin-top:28px;padding-top:14px}.sidebar code{background:#21414a;color:#dcf5eb;font-size:11px;overflow-wrap:anywhere}.sidebar button{border:1px solid #89b6ac;border-radius:6px;color:#e5f7ee;background:transparent;font:inherit;padding:7px 12px;cursor:pointer}
main{max-width:1260px;margin-left:258px;padding:46px 50px 70px}.hero{margin-bottom:30px}.hero h1{font-size:clamp(30px,4vw,49px);line-height:1.12;letter-spacing:-.035em;margin:12px 0 15px}.hero .eyebrow{color:var(--accent)}.hero p{color:var(--muted);max-width:680px}.status{padding:19px 22px;border:1px solid #dfbf69;border-left:5px solid #bd8b19;background:#fff8df;border-radius:9px;margin-top:24px}.status>strong{display:block;color:#6a4b08}.status p{margin:5px 0 0;color:#634e22;font-size:15px}.quicklinks{display:flex;gap:10px;flex-wrap:wrap;margin-top:20px}.quicklinks a{background:#e3eee9;padding:8px 13px;border-radius:7px;font-size:14px;font-weight:600;text-decoration:none}
article{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:32px 38px;margin:28px 0;box-shadow:0 3px 14px #173c3210;scroll-margin-top:20px}.source{font-size:12px;color:var(--muted);border-bottom:1px solid var(--line);padding-bottom:12px;margin:0 0 19px}.source a{float:right}.article-number{font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--accent)}h2{font-size:30px;line-height:1.25;margin:18px 0 24px;letter-spacing:-.02em}h3{font-size:21px;line-height:1.4;margin:32px 0 12px;padding-top:12px;border-top:1px solid var(--line)}h4{font-size:17px;line-height:1.5;margin:25px 0 10px}p{margin:12px 0 16px}li{margin:7px 0;padding-left:3px}ul,ol{padding-left:25px}strong{font-weight:700}.permalink{font-size:.7em;margin-left:9px;text-decoration:none;color:#537b70;opacity:0}h2:hover .permalink,h3:hover .permalink,h4:hover .permalink,.permalink:focus-visible{opacity:1}code{font:13px/1.6 Consolas,"Courier New",monospace;background:#edf3f1;border-radius:4px;padding:2px 5px;overflow-wrap:anywhere}pre{background:#102b32;color:#e4f4ed;border-radius:9px;padding:18px 20px;overflow:auto;line-height:1.65}pre code{background:transparent;padding:0;color:inherit;white-space:pre;overflow-wrap:normal}img{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px}.table-wrap{overflow-x:auto;margin:18px 0}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:12px 14px;border:1px solid var(--line);text-align:left;vertical-align:top}th{background:#eaf1ed}blockquote{margin:20px 0;border-left:4px solid var(--accent);background:#edf5f0;padding:15px 20px}hr{border:0;border-top:1px solid var(--line);margin:25px 0}.endnote{font-size:13px;color:var(--muted);margin:32px 0}
@media(max-width:1000px){main{padding:30px 26px}article{padding:25px}.sidebar{width:225px}main{margin-left:225px}}@media(max-width:720px){.sidebar{position:relative;width:auto;padding:24px}.sidebar nav{display:flex;flex-wrap:wrap;gap:8px}.sidebar nav a{margin:0;font-size:13px}.sidebar .foot{display:none}.sidebar .eyebrow{margin:15px 0 8px}main{margin-left:0;padding:25px 15px}.hero h1{font-size:35px}article{padding:23px 20px}h2{font-size:25px}h3{font-size:20px}.source a{float:none;display:block;margin-top:5px}}
@media print{.sidebar,.quicklinks,.permalink,.skip{display:none}body{background:white;font-size:11pt}main{margin:0;max-width:none;padding:0}.hero h1{font-size:28pt}article{padding:0;border:0;box-shadow:none;margin:25px 0;break-before:page}article:first-of-type{break-before:auto}h2,h3,h4{break-after:avoid}pre{white-space:pre-wrap;color:black;background:#eee}pre code{white-space:pre-wrap}a{color:inherit}.status{background:white}img{max-height:22cm;width:auto}}
</style>
</head>
<body>
<a class="skip" href="#content">Skip to documentation</a>
<aside class="sidebar" aria-label="Project notebook navigation">
<div class="wordmark">PICOL / ball</div>
<p>Project notebook<br>Markdown sources + offline HTML</p>
<div class="eyebrow">Read the record</div>
<nav aria-label="Documents">@@NAV@@</nav>
<div class="foot"><p>Find a topic with <strong>Ctrl+F</strong>.<br>All project records are local snapshots, not live telemetry.</p><button type="button" onclick="window.print()">Print / save PDF</button><p>Rebuild after edits:<br><code>python tools/build_docs.py</code></p></div>
</aside>
<main id="content">
<header class="hero"><div class="eyebrow">Pico 2 + MPU-6050 / engineering record</div><h1>From orientation<br>to paddle motion.</h1><p>The execution plan, the work completed, and the evidence still needed. Markdown is the source of truth; this page is its generated reading view.</p><div class="status" role="note"><strong>Current execution status</strong><p>@@STATUS@@</p></div><div class="quicklinks"><a href="weekly_report_2026-11-12.html">Weekly report and diagrams</a><a href="#doc-plan">Read the execution plan</a><a href="#doc-log">Review the project log</a><a href="#doc-overview">Wiring and live GUI setup</a></div></header>
@@ARTICLES@@
<p class="endnote">Generated from Markdown sources by <a href="../tools/build_docs.py">tools/build_docs.py</a>. Read <a href="../AGENTS.md">repository documentation guidance</a> before making project changes. Opens locally; no server or internet connection required for the notebook itself.</p>
</main>
</body>
</html>
"""


def main():
    nav, articles = [], []
    for position, (key, title, path) in enumerate(DOCUMENTS, 1):
        text = path.read_text(encoding="utf-8")
        prefix = "doc-" + key
        nav.append('<a href="#' + prefix + '">' + html.escape(title) + "</a>")
        articles.append('<article id="' + prefix + '"><div class="source"><span class="article-number">' +
                        str(position).zfill(2) + " / " + html.escape(title) + '</span><a href="' +
                        local_url(path) + '">View Markdown source</a></div>' + render(text, path, prefix) + "</article>")
    plan_source = next(path for key, _, path in DOCUMENTS if key == "plan")
    plan = plan_source.read_text(encoding="utf-8")
    decision = re.search(r"^## Current decision\s*\n(.*?)(?=^## |\Z)", plan, re.MULTILINE | re.DOTALL)
    if not decision:
        raise ValueError("Execution plan needs a Current decision section for the notebook status.")
    status = decision.group(1).strip().split("\n\n", 1)[0]
    document = (TEMPLATE.replace("@@NAV@@", "\n".join(nav))
                .replace("@@ARTICLES@@", "\n".join(articles))
                .replace("@@STATUS@@", inline(status, plan_source)))
    OUTPUT.write_text(document, encoding="utf-8")
    report_source = ROOT / "docs/weekly_report_2026-11-12.md"
    report = render(report_source.read_text(encoding="utf-8"), report_source, "weekly")
    report_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PICOL-ball weekly report | November 12, 2026</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f7f5;color:#19353d;font:16px/1.65 Arial,sans-serif}main{max-width:1120px;margin:32px auto;padding:36px 46px;background:white;border:1px solid #d9e4dd;border-radius:10px}nav{font-size:13px;display:flex;gap:18px;flex-wrap:wrap;border-bottom:1px solid #d9e4dd;padding-bottom:18px;margin-bottom:25px}a{color:#087365}button{margin-left:auto;border:1px solid #7cae9d;border-radius:5px;padding:5px 10px;background:#eef7f2;color:#19353d;cursor:pointer}h2{font-size:30px;line-height:1.25;margin:20px 0 16px}h3{font-size:20px;margin:28px 0 10px}p{margin:10px 0 15px}li{margin:5px 0}ul,ol{padding-left:22px}img{display:block;width:100%;height:auto;border:1px solid #d9e4dd;border-radius:6px;margin:16px 0}code{background:#edf3f0;padding:2px 5px;border-radius:4px;font-size:13px;overflow-wrap:anywhere}.permalink{display:none}pre{white-space:pre-wrap}table{border-collapse:collapse;width:100%}th,td{border:1px solid #d9e4dd;padding:8px;text-align:left}
@media(max-width:650px){main{margin:0;padding:22px;border:0}h2{font-size:26px}button{margin-left:0}}
@media print{@page{size:A4;margin:15mm}body{background:white;font-size:10pt;line-height:1.45}main{max-width:none;margin:0;padding:0;border:0}nav{display:none}h2{font-size:22pt}h3{font-size:13pt;break-after:avoid}img{break-inside:avoid;border:0;max-height:72mm;width:100%;object-fit:contain}p,li{orphans:3;widows:3}a{color:inherit;text-decoration:none}}
</style></head><body><main><nav><a href="index.html">Project notebook</a><a href="weekly_report_2026-11-12.md">Markdown source</a><button onclick="window.print()">Print / save PDF</button></nav>""" + report + "</main></body></html>"
    (ROOT / "docs/weekly_report_2026-11-12.html").write_text(report_html, encoding="utf-8")
    print("Built docs/index.html from " + str(len(DOCUMENTS)) + " Markdown documents.")
    print("Built standalone weekly report HTML.")


if __name__ == "__main__":
    main()
