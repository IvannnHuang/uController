# Next chat handoff

> **Summary:** Physically test the installed image: net play, pace, 2v2 vs CPUs and the two-ball option.
> **Status:** M1-P2 in progress. Parent [status](STATUS.md).
> **Next:** Read the results of the [2v2 and two balls](plans/M1-P2-doubles-two-balls.md), [out shots and net play](plans/M1-P2-out-shots-net-play.md) and [timing-and-force](plans/M1-P2-timing-force-hits.md) plans.

**Images:**
- Installed on COM5 and COM6: `logs/sdk-build-doubles-host/picol_game.uf2` (2026-12-10, config 50d986af; 2v2 vs CPUs, one or two balls). It replaces `logs/sdk-build-doubles`, whose 2v2 host reported role "solo".
- Previous: `logs/sdk-build-smash-pace/picol_game.uf2` (net play, wider angles, deep smashes, pace).
- Previous: `logs/sdk-build-wide-angles/picol_game.uf2`.
- Earlier net-play image: `logs/sdk-build-net-play/picol_game.uf2`.
- Previous: `logs/sdk-build-timing-force/picol_game.uf2`.
- Fallback: `logs/sdk-build-edge-on-combined/picol_game.uf2`.

Reflashing needs the owner's explicit approval. Use `tools/deploy_sdk.py <uf2> --port COM5`, then COM6, with the game closed.

A Codex agent may be adding a ball-spin animation. It owns `Renderer.ball()`, `ball_art()` and `desktop/ball_spin.py` ([brief](plans/M1-P2-ball-spin-codex.md)), so don't edit those.

Physical checks:
- both serves (any swing serves);
- a three-return rally;
- deliberately early and late swings: expect EARLY/LATE and SAVED!, with occasional OUT or NET at the window edges;
- a soft shot or dink: both figures move to the kitchen line, then volleys;
- a lob over the net player: they drop back;
- figure reactions and the timing ring;
- a five-minute session;
- menu 3 (2v2, P1 left, P2 right), B for two balls; a tied two-ball point replays;
- open issue: a launch's contact planning takes up to ~6 ms on the Pico and the benchmark missed 2-3 IMU samples per 10 s; make `plan_contact` cheaper;
- slow-motion video for swing-to-screen lag, to tune `SWING_TIMING_OFFSET_S`.

Tunables live in `desktop/config.py` (SWING_*, zones, SPRAY_*, NET_*, VOLLEY_*, AI_DINK_CHANCE). Rebuild after changes, using the edge-on build command in the timing-and-force plan. The real demo date is still unconfirmed.
