# Status

> **Summary:** Timing-and-force hits, out shots, net play and pace are installed on both paddles. 2v2 vs CPUs and a two-ball option are installed too. Next: physical play.
> **Updated:** 2026-12-10. **Session log:** [log/2026-12.md](log/2026-12.md).

## Current
- **Milestone:** [M1 playable demo](milestones/M1-game-demo.md).
- **Phase:** [M1-P2 hardware bring-up and tuning](phases/M1-P2-hardware-bringup.md), in progress.
- **Active plans:**
  - [out shots and net play](plans/M1-P2-out-shots-net-play.md) and [smash depth and pace](plans/M1-P2-smash-depth-pace.md): installed.
  - [2v2 and two balls](plans/M1-P2-doubles-two-balls.md): installed.
  - [two balls in player vs player](plans/M1-P2-versus-two-balls.md): installed.
  - [venue with an audience](plans/M1-P2-venue-audience.md): implemented (desktop only).
  - Codex brief for [ball spin](plans/M1-P2-ball-spin-codex.md): rendering only.
- **Next chat:** copy [NEXT_CHAT.md](NEXT_CHAT.md).

## Ready to run
- `run_game.bat --port COM5 --port2 COM6`. Menu: 1 solo, 2 two players, 3 2v2 vs CPUs; B toggles 1/2 balls. Calibrate still, recenter edge-on with R, Enter. F3 toggles the figures, F4 the stands and crowd.
- **Previous image:** `logs/sdk-build-doubles-host` (50d986af; 2v2 pairing verified on the boards). Any swing near the ball hits; Perfect +/-70 ms, Good +/-180 ms, OK, then a Rescue lob; OK/Rescue and edge hits can go wide, long or into the net; short balls bring both sides to the net; snappier swings fly faster and deeper.
- **Installed 2026-12-10 on COM5 and COM6 (latest):** `logs/sdk-build-versus-two-balls` (048c8f48): two balls also in 2 Players (each serves one); a deep smash goes long only when swung too hard; narrower smash sector.
- **Fallback:** `logs/sdk-build-edge-on-combined/picol_game.uf2`, where a hit needs a recognized stroke.

## Verified
- 164 light tests, the 600-frame smoke in all four demo modes, and the Pico W build pass (2026-12-10). Native and desktop engines match per ball in every mode.
- Simulated players: 9-11 shot rallies with about one volley per point; two-ball points tie about 1 in 8.
- On-board benchmark: worst game update 5.7 ms with one ball and 6.0 ms with two (10 ms budget, no overruns), but 2-3 IMU samples were missed per 10 s of benchmark, so the contact planning should be made cheaper.
- Not yet measured: physical rally on the installed image, swing-to-screen lag, new-player acceptance.

## Next steps
1. Owner: confirm the real demo/report date.
2. Physical play: both serves, a three-return rally, early/late swings (OUT/NET), dinks and volleys, then 2v2 and two balls.
3. Measure lag with slow-motion video; tune `SWING_TIMING_OFFSET_S` and the thresholds in `desktop/config.py`.
4. Then close P2 and start [P3 demo readiness](phases/M1-P3-demo-readiness.md).

Preserve captures in `logs/`.
