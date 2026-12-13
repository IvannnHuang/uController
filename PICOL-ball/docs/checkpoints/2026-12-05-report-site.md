# December 4-5 session: paddle print, report site, portfolio page

> **Summary:** Notes from one long Claude Code session. It finished the hinged-lid paddle CAD (now printing), built the draft final report site in `report/web/`, and published a quick-view page on the owner's portfolio.
> **Status:** Draft report; many `TODO` boxes are still open (netids, latency, scope traces, print photos, task split). Parent [STATUS](../STATUS.md).
> **Next:** Fill the TODO boxes, check the site in Safari, Firefox and on a Windows PC, then run `tools/package_report.py <netids>` and submit the zip.

## Paddle CAD (commit a5f72e4)

- One-piece honeycomb paddle, slim flush neck, solid lid hinged on moulded pegs. No slits and no screws: squeeze the lid's sides to fit the pegs.
- `cad/paddle.stl` and `cad/paddle_lid.stl` print on a Bambu Lab A1, rotated 45° to fit the bed. The print was running at the end of the session (video `photos/IMG_5284.MOV`).

## Final report site (`report/web/`)

- Course requirements, with both approval sentences, are in [`docs/ref/final-report-requirements.md`](../ref/final-report-requirements.md).
- Plain HTML/CSS/JS that works from `file://`: no CDN, no modules, no fetch. Filenames are lowercase letters, digits and underscores.
- **Scroll-driven stories**, following the portfolio's `docs/scroll-driven-design.md`: a tall section with a sticky stage, where scroll progress drives the 3D scene, caption, pills and bar. Reduced-motion users see the final state.
- **Own WebGL 1 engine**, `scene3d.js`, with no libraries. Scenes are built near the screen and released far away, so phones never hold many contexts.
- **Math:** native MathML, no MathJax.
- **Video hero:** wide or tall clip chosen by screen shape, a photo/video collage, a print clip ("Off the printer") and an AI disclosure in the footer.
- **Generated files**, from the uController root:
  - `uv run PICOL-ball/tools/report_assets.py` writes `paddle_model.js` and `stroke_data.js`.
  - `python3 PICOL-ball/tools/report_media.py` converts the HEIC/HEVC originals into small JPEG and H.264 files.
- **Raw `photos/` is git-ignored:** about 680 MB, with files over GitHub's 100 MB limit.
- **Packaging:** `python3 -I tools/package_report.py <netid1>_<netid2>` checks names, link case and external loads, then writes the netid folder and zip under `logs/report/`.

### Phone pass (December 5)

The camera backs off on portrait canvases, but its clip planes did not move with it, so whole scenes were clipped away on phones. Fixes:
- The near and far planes now scale with the back-off.
- The back-off now covers the full horizontal field of view.
- The swing scene centres nearer the paddle on tall screens.
- Equation cards use the full width under 820 px.
- A timer backs up `requestAnimationFrame` so a throttled frame cannot leave a scene blank.

All of this was checked at a true 390 px width (iframe harness) and at 500 px. Hidden sections no longer build WebGL scenes.

## Portfolio page

- `zkarim28.github.io/picolball.html` is now the **full draft report**, TODO boxes included, at the owner's request. It replaced the first quick-view page (commit a30d236 in that repo).
- Files are in `assets/picolball/`, with a back arrow to the portfolio home in the header.
- After any change to `report/web/`, republish with `python3 -I tools/publish_portfolio.py`. It copies the files, prefixes the links, version-stamps CSS/JS and commits nothing.
- It is not linked from the portfolio home page yet.
- Superseded 2026-12-13: `picolball.html` and `tools/publish_portfolio.py` were removed. `tools/build_submission.py` writes the one portfolio page, `picolball_submission.html`.

## Testing method and limits

- Headless Chrome with SwiftShader WebGL. A forced-progress test hook (`window.__forceP`) shows each story phase.
- Headless Chrome's minimum window is about 500 px, so true phone width needs an iframe.
- Not yet tried in Safari, Firefox, on a real phone or on Windows. No game or firmware code changed.
