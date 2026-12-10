# M1-P2 Ball spin animation (brief for Codex)

> **Summary:** Make the pickleball visibly spin in flight: holes rotate with topspin, backspin or sidespin, and the ball rolls naturally after a bounce. Rendering only.
> **Status:** Brief, 2026-12-10, for a Codex agent. Claude is changing gameplay files in parallel ([out shots and net play](M1-P2-out-shots-net-play.md)); follow the file ownership below exactly. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Codex implements, tests, and writes 3-5 result lines at the end of this file.

## Read first
`AGENTS.md` (repo rules: English only; never commit, push, flash or install dependencies). Also read `desktop/court_art.py` (`ball_art()`, `rounded()`, `resized()`) and `Renderer.ball()` in `desktop/render.py`.

## File ownership (no overlap with Claude)
**You may edit only:**
1. `desktop/render.py`: only the body of `Renderer.ball()`, plus one new private helper method placed directly after it. Do not touch any other method, the module constants, imports other than adding one line for your new module, `draw()`, `hud()`, the figure code or `timing_ring()`.
2. `desktop/court_art.py`: only `ball_art()` and new ball-only functions added at the end of the file.
3. New file `desktop/ball_spin.py`: spin state, sphere hole pattern, and the spin constants.
4. New file `tests/test_ball_spin.py`.
5. This file (results section), plus one entry appended at the end of `PROMPT_LOG.md` and one line appended at the end of `docs/log/2026-12.md`. Re-read each file immediately before appending; append only, never rewrite.

**Do not edit:**
- `desktop/config.py` (Claude is editing it); keep the visual spin constants in `desktop/ball_spin.py`, like the colors in `render.py`;
- anything under `desktop/game/` or `firmware/`;
- `desktop/device.py`, `desktop/device_schema.py`, `desktop/duel.py`, `desktop/app.py`;
- other tests;
- `docs/STATUS.md`, `docs/PLAN.md`, milestone and phase files, `NEXT_CHAT.md`, and other plans.

If a change seems to need a file outside your list, stop and write the need in this file's results section instead.

## Inputs you may rely on
- `Renderer.ball(ball, highlight)` is called once per frame per view with `ball.pos` in that view's court frame (X right, Y toward the far side, Z up, metres). In split screen the far view's `ball.pos` is mirrored, but `ball.vel` is not mirrored, and device snapshots send `trail: []`.
- **Therefore estimate the velocity from successive drawn positions in the same Renderer** (per-view state on `self`), using wall-clock time (`time.perf_counter()`). Do not rely on `ball.vel` or `trail`. Do not change how callers pass data.
- There is no spin in the physics or the protocol, and none will be added. Spin is a visual inference.
- **Update 2026-12-10 ([2v2 and two balls](M1-P2-doubles-two-balls.md)):** in two-ball games `ball()` is called twice per frame per view. Each ball object carries `ball.slot` (0 or 1): key the per-view spin state by `slot` (treat a missing `slot` as 0). Claude changed `draw()`, `timing_ring()`, `cpu_figure()` and the HUD, and added the module functions `scene()` and `play_mode()`. The [venue plan](M1-P2-venue-audience.md) also changed `court()`, `_static_layers()`, `background` (now a property) and added `backdrop()` and `desktop/venue_art.py`. Re-read `render.py` right before editing.

## Behavior
1. **Pattern:** a real outdoor ball has 40 round holes. Place 40 points evenly on the sphere (Fibonacci lattice). Each frame, draw only holes facing the camera, as ellipses foreshortened by their angle to the view direction, slightly darker near the rim. Keep the current shading from `rounded()` as the base; cache the base sprite and draw holes per frame on a small surface (64 px), then reuse `resized()` for the projected size.
2. **Spin axis and rate**, from the estimated velocity `v` (court frame, up `U = (0, 0, 1)`):
   - Topspin by default: axis `cross(U, v_horizontal)`, rate proportional to horizontal speed.
   - Backspin for soft, high-arc balls (horizontal speed below about 6 m/s with rising height): reversed axis, lower rate.
   - Add sidespin about `U`, proportional to the lateral component of `v`.
3. **Events:** detect hits and bounces as a large change in estimated velocity between frames (for example, a vertical velocity sign flip near the ground is a bounce, and a Y-velocity sign flip is a hit).
   - On a bounce, switch to natural roll, with angular rate equal to horizontal speed divided by the ball radius, capped as below.
   - On a hit, recompute spin from the new velocity.
   - On a long gap (no ball for more than 0.3 s, or a new point), reset.
4. **Display rate:** real spin (20-40 rev/s) would strobe at 120 FPS. Cap the drawn rate at about 4 rev/s and scale everything below it smoothly. Integrate an orientation quaternion with real elapsed time so the speed does not depend on frame rate.
5. **Keep:** shadow, trail, the `highlight` ring, the drawn-larger-than-life size (`C.BALL_R * 1.8`) and `self.min_ball_radius`. The ball must stay as readable as now, including the smallest far ball in split screen.

## Verification
- **`tests/test_ball_spin.py`:**
  - the Fibonacci pattern has 40 unit vectors;
  - the topspin axis is perpendicular to a +Y motion and spins the top forward;
  - a bounce switches to roll;
  - the drawn rate never exceeds the cap;
  - the same motion at 60 and 120 FPS reaches the same orientation within tolerance;
  - estimating velocity from mirrored positions gives a mirrored axis.
- **Checks:**
  - run `.\.venv\Scripts\python.exe -m unittest discover -s tests`;
  - run `.\.venv\Scripts\python.exe -m desktop --demo --smoke 600` with `SDL_VIDEODRIVER=dummy`;
  - run `.\.venv\Scripts\python.exe tools/docs_check.py`;
  - save before/after frames of a drive, a dink and a bounce at 1280x720 and in split screen.
- Measure `Renderer.ball()` time; target under 0.3 ms per call on this machine, and report it.

## Results
(Codex: add 3-5 lines here when done.)

- Implemented the 40-hole rotating texture with independent orientation per view and ball slot. Drawn motion controls topspin, soft rising backspin, sidespin, and roll following a bounce.
- Measured 0.084 ms median and 0.113 ms p95 per ball over 1,000 headless draws at 1280 by 720. Dynamic sprites use smoothscale directly so unique orientations do not evict reusable sprites from the shared cache.
- Saved 12 comparison frames for drives, dinks, and bounces in solo and split screen under logs/ball-spin. The 600-frame demo smoke passed.
- Five spin tests passed. The full run had three failures in the concurrently changing gameplay tests covering smash preview, stroke sectors and long shots. Physical display testing remains open.
