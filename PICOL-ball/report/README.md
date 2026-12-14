# Final report website

> **Summary:** The ECE 5730 final report is one web page: `report/web/index.html`, with all its files next to it in the same folder (course rule: one directory). Open it in a browser. The build packages it in three versions: full, no-JavaScript and plain HTML.
> **Status:** Final report, being polished section by section (2026-12-13). **Parent:** [report requirements](../docs/ref/final-report-requirements.md).
> **Next:** Finish the owner's wording edits, then upload `report/submission/zk67_adl94_qh229.zip` to the course Box link. Keep the `_nojs` and `_basic` zips as backups.

Also read: [STRUCTURE.md](STRUCTURE.md) (the page outline, section by section) and [EDITING_NOTES.md](EDITING_NOTES.md) (what the owner likes and dislikes, what worked, and every prompt so far).

## Where things are

| Path | What |
|---|---|
| `web/index.html` | **The report.** Edit this file. Double-click it (or `open report/web/index.html`) to view it. |
| `web/report.css`, `web/submission.css` | Styles. |
| `web/nojs.css` | Extra styles for the no-JavaScript version only (the still pictures in a grid). |
| `web/basic.css` | Styles for the plain HTML version only. The build puts them inside that page. |
| `web/report.js` | The scroll stories and animated diagrams. |
| `web/stroke_data.js` | Recorded swing data for the "Every stroke has a shape" chart. Made by `tools/report_assets.py`. Do not edit by hand. |
| `web/frame_paddle.jpg`, `web/wii_sports_tennis.jpg` | The hero photo and the Wii Sports reference image. |
| `web/clip_*_poster.jpg`, `web/frame_court.jpg`, `web/frame_duel.jpg`, `web/frame_swing.jpg`, `web/photo_hero.jpg` | Older photos the page no longer uses. They are not copied into the submission. |
| `submission/` | Made by `tools/build_submission.py`: the three upload folders and their zips. Git-ignored. Do not edit. |

## The three versions

| Version | Folder and zip | What it is |
|---|---|---|
| Full | `submission/zk67_adl94_qh229/`, `zk67_adl94_qh229.zip` | The page as it is, with JavaScript. Submit this one. |
| No JavaScript | `submission/nojs/zk67_adl94_qh229/`, `zk67_adl94_qh229_nojs.zip` | Same look. Each scroll story becomes still pictures, one per step, with the step's caption. Backup if the course site blocks scripts. |
| Plain HTML | `submission/basic/zk67_adl94_qh229/`, `zk67_adl94_qh229_basic.zip` | One HTML page and its pictures. No CSS file, no JavaScript, a few style lines inside the page. Last-resort backup. |

Every zip holds one flat folder named `zk67_adl94_qh229` (no subfolders) with `index.html` on top, so any of them can be uploaded as is. The still pictures are named `step_<story>_<n>.png`. The still pictures are screenshots of the real page taken with headless Google Chrome, so the build needs Chrome installed.

## Edit, check, publish

1. Edit `web/index.html` (and the CSS or JS next to it). Open it in a browser to check, on a phone width too.
2. From `PICOL-ball/`, run `python3 -I tools/build_submission.py` (about 20 seconds). It builds the three versions above and their zips. It also writes two portfolio pages in `~/zkarim28.github.io`: `picolball.html` is the full version (files in `assets/picolball/`), and `picolball_submission.html` is the no-JavaScript version (files in `assets/picolball_submission/`). Pass another folder as the argument to write the portfolio pages somewhere else.
3. Never edit `submission/` or the portfolio pages by hand. Each build overwrites them.

## Rules the page must keep

- No video files (the build checks this). The only thing loaded from the internet is the YouTube gameplay video in the Video section. YouTube often refuses to play it when the page is opened straight from disk, so check it on the portfolio page or a local web server. The "Watch it on YouTube" link under it always works.
- All files sit in one folder next to `index.html`, with no subfolders, and every name uses only letters, digits and underscores, plus one extension (course rules; the build checks this).
- It must work opened straight from disk: classic scripts only, no `fetch()` and no modules.
- It must work on phones.

## Older tools

- `tools/package_report.py` is the earlier packager (it writes to `logs/report/`). `tools/build_submission.py` replaced it.
- `tools/report_media.py` converts phone media in `photos/` into web copies. Its MP4 output must not be linked from the page.
