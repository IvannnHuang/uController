# M1-P2 Venue: audience in the stands and court-side details

> **Summary:** Turn the empty dark surround into a pickleball venue: spectators in stands behind the far baseline and along the sides, a few court-side details, and a crowd that reacts to points. Rendering (and optionally sound) only; no game or firmware change.
> **Status:** Approved 2026-12-10 (D1-D4 as recommended) and implemented. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Look at it on the demo display during play; tune `MUTE`, `HUD_CLEAR` or the crowd volume if it distracts.

## Results (2026-12-10)
- New `desktop/venue_art.py`: seeded stands (177 spectators: 73 behind the far fence, 104 along the sides), PICOL-BALL banner, umpire chair, bench and ball basket, and light towers, all baked into a cached background. A staggered cheer (two waving poses) or groan (hands on heads) plays on decided points; a two-ball tie gets none, and paddle against paddle always cheers.
- F4 toggles the venue and crowd sound. A dark fade keeps the score bar readable, and no spectator is drawn in its top 84 px. The start menu shows the venue too.
- Crowd sound is generated at startup (0.16 s): about 170 claps of applause, or a falling "aww" of nine voices, at volume 0.22. The hit sounds are WAV files, not procedural as the plan said.
- **Sky addendum (owner request, 2026-12-10):** new `desktop/sky_art.py` draws a blue sky with a sun, four clouds and a tree line above the far edge of the venue ground, with grass below, in every view (plain, venue, split, menu). The clouds and sun stay clear of the HUD corners and the score. The concourse is now paved grey, and the top shade covers the plain view too. Rebuilding the view takes 125 ms at 1280x720 and 270 ms at 1920x1080 (once per window size).
- **Stands to the edge (owner request, 2026-12-10):** the side stands have 5 rows and run from the back stands to past the bottom of the view, so they leave the frame at the screen edges in every view. A low outer wall hides the ground beyond them, and the back stands are widened to meet them. The sky stays visible above (462 spectators, was 177; the 1280x720 rebuild takes about 140 ms).
- Backdrop median 0.13 ms idle and 0.30 ms during a cheer, against 0.14 ms for the plain court, at 1280x720. 149 light tests (5 new in `tests/test_venue.py`) and the smoke test in all four demo modes pass.

## Today
`Renderer._background()` paints a navy gradient; `_static_layers()` draws the court and net once at double resolution and caches them. Behind the far baseline there is only the back fence, and the area beside the court is a plain dark green apron. Everything above the fence is empty sky.

## Design
- **Stands (static, cached):** tiered bleachers behind the back fence, and low stands along both sides beyond the sidelines (D1). The spectators are small seated figures in the existing art style, simplified: head, shoulders and shirt, with varied shirt and hair colors from a fixed seed. They are drawn once into the cached background, so there is no per-frame cost. Colors are kept muted and darker than the court, so the ball, the timing ring and the far players stay the highest-contrast objects. A high lob over the stands must still read clearly.
- **Crowd reactions (D2):** two or three cached crowd poses (seated, cheering with arms up, a slump). On a point the crowd plays a short cheer or groan for about 1 s, keyed by the point result in `match.feedback`, then settles. Reactions are staggered by seat, so it ripples rather than flips. Cost: one cached-layer blit per frame.
- **Court-side details (D3):** an umpire chair at the net post, a back-fence windscreen banner reading "PICOL-BALL", a team bench with a ball basket, and light towers at the corners. All are static and cached.
- **Sound (D4):** short procedural applause or a groan on points, quiet, generated like the existing hit sounds in `desktop/audio.py`, with no new files or dependencies.
- **Code:** new `desktop/venue_art.py` (spectator and prop art, seeded layout, visual constants). In `render.py`, only `_background()` / `_static_layers()` and one crowd blit in `draw()` change, and F4 toggles the venue for a plain view. It works in solo, the split screen (each view caches its own) and 2v2.
- **Codex overlap:** none. The ball-spin brief owns `Renderer.ball()`, `ball_art()` and `desktop/ball_spin.py`; this plan touches none of them.

## Verification
- Before/after frames at 1280x720 in solo, the split screen and 2v2: ready state, a high lob against the stands, a far-side contact and a point reaction.
- Draw time per frame against the current renderer; target under +0.3 ms.
- Light tests, the 600-frame smoke in all modes, docs_check.
- A new test: the venue layout is deterministic, and the crowd state follows the point result.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | Where are the stands? | Behind the far baseline and low along both sides |
| D2 | Animated crowd? | Yes: a short cheer or groan on each point, staggered |
| D3 | Court-side props | Umpire chair, PICOL-BALL banner, bench with ball basket, light towers |
| D4 | Crowd sound | Yes, quiet procedural applause/groan on points |
