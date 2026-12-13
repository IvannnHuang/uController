# Final report website

> **Summary:** The ECE 5730 final report is one web page: `report/web/index.html`. Open it in a browser. There is no build step: what you see is what gets submitted.
> **Status:** Final report, being polished section by section (2026-12-13). **Parent:** [report requirements](../docs/ref/final-report-requirements.md).
> **Next:** Finish the owner's wording edits, then upload `report/submission/zk67_adl94_qh229.zip` to the course Box link.

Also read: [STRUCTURE.md](STRUCTURE.md) (the page outline, section by section) and [EDITING_NOTES.md](EDITING_NOTES.md) (what the owner likes and dislikes, what worked, and every prompt so far).

## Where things are

| Path | What |
|---|---|
| `web/index.html` | **The report.** Edit this file. Double-click it (or `open report/web/index.html`) to view it. |
| `web/report.css`, `web/submission.css` | Styles. |
| `web/report.js` | The scroll stories and animated diagrams. |
| `web/stroke_data.js` | Recorded swing data for the "Every stroke has a shape" chart. Made by `tools/report_assets.py`. Do not edit by hand. |
| `web/frame_paddle.jpg`, `web/wii_sports_tennis.jpg` | The hero photo and the Wii Sports reference image. |
| `web/clip_*_poster.jpg`, `web/frame_court.jpg`, `web/frame_duel.jpg`, `web/frame_swing.jpg`, `web/photo_hero.jpg` | Older photos the page no longer uses. They are not copied into the submission. |
| `submission/` | Made by `tools/build_submission.py`: the upload folder and its zip. Git-ignored. Do not edit. |

## Edit, check, publish

1. Edit `web/index.html` (and the CSS or JS next to it). Open it in a browser to check, on a phone width too.
2. From `PICOL-ball/`, run `python3 -I tools/build_submission.py`. It copies `index.html` and only the files it links to into `submission/zk67_adl94_qh229/`, zips that folder, and writes the portfolio page `picolball_submission.html` in `~/zkarim28.github.io` (its files go in `assets/picolball_submission/`). Pass another folder as the argument to write the portfolio page somewhere else.
3. Never edit `submission/` or the portfolio page by hand. Each build overwrites them.

## Rules the page must keep

- No videos and nothing loaded from the internet (the build checks for videos).
- File names use only letters, digits and underscores, plus one extension (the build checks this).
- It must work opened straight from disk: classic scripts only, no `fetch()` and no modules.
- It must work on phones.

## Older tools

- `tools/package_report.py` is the earlier packager (it writes to `logs/report/`). `tools/build_submission.py` replaced it.
- `tools/report_media.py` converts phone media in `photos/` into web copies. Its MP4 output must not be linked from the page.
