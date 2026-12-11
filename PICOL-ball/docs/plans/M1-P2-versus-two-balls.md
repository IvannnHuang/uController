# M1-P2 Two balls in player vs player

> **Summary:** Let the two-player (paddle vs paddle) mode use the two-ball option. Each player serves one ball, and a player scores only by winning both balls, as in the other two-ball modes.
> **Status:** Approved 2026-12-10 (D1-D4 as recommended) and implemented in both engines. Installed on COM5 and COM6 the same day from `logs/sdk-build-versus-two-balls` (config 048c8f48). **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md); extends [2v2 and two balls](M1-P2-doubles-two-balls.md).
> **Next:** The physical check below, with both paddles.

## Results (2026-12-10)
- **Engine:** each ball is simulated in the frame of the player it flies to (`ball_seat`), so P2's swings use the player code: timing zones, assist, auto-move, shots. A hit mirrors the ball into the other player's frame; nothing turns the court. Per-ball `waiting` lets both serves wait. `Game::to_p1_frame` converts a copy for the snapshot, which adds `extra.serve`. The Python twin covers only the two-ball form; one-ball versus stays native only.
- **Display:** both halves draw both balls; each player sees their own timing rings, and their hits and misses in their own box. A point ends with bold text below each court: WINNING POINT! (green) for the winner, POINT TO PLAYER n (red) for the other player, or TIE - NO POINT (amber) in both halves.
- **Tests:** 164 light tests pass, 6 of them new, including native/desktop parity for two-ball versus. The smoke test passes in all four demo modes, and the Pico build passes.
- **On-board benchmark (host, two-ball versus, 22 s):** worst game update 5.6 ms (10 ms budget), busy 7.5 ms, 2 missed IMU samples, 0 overruns, 0 I2C errors; about the same as the two-ball solo benchmark. The run covered serves, auto-serves, misses and a TIE. It had no rally hits: the benchmark's own P1 swing only follows ball 1, and relayed P2 swings need a recentered paddle. Hit grading for P2 is covered by the tests.

## Before
- **Two balls:** solo and 2v2 only. The menu's B toggle is ignored for "2 Two players" (`Game::set_mode` forces `balls = 1` when `versus`).
- **One frame per receiver:** the host simulates versus from the receiver's side. After every hit, `turn_court()` swaps the sides so the receiver is always the near `PLAYER`. The far side is never graded, and each view mirrors the ball for the other player.
- **Why it breaks:** with two balls, both players can be receiving at once (ball 1 to P2, ball 2 to P1). A single near side cannot hold both, so the court cannot simply be turned per hit.

## Proposal
1. **Fixed court for two-ball versus.** P1 is always near (`PLAYER`); P2 replaces the CPU on the far side (`AI`) and never turns. One-ball versus keeps `turn_court()` unchanged (D4).
2. **P2 hits like a player, not a CPU.** For a ball whose receiver is `AI`, the host plans the contact as now (`plan_contact`). It then grades P2's relayed swing (`swing2`) with the same timing zones (Perfect/Good/OK/Rescue), the same contact assist and the same paddle auto-move. The shot is P1's shot math in a mirrored frame: mirror the contact, run `resolve`, mirror the velocity back. There is no CPU miss chance and no CPU shot choice.
3. **Serves (D1, D2).** At the start of a point both balls wait: ball 1 in front of P1, ball 2 in front of P2. Each player's swing serves their own waiting ball, toward the other player. A player's waiting serve takes priority over an incoming ball, which needs about 1.3 s to arrive. If a player has not served `SERVE_AUTO_S` (3 s) after the other did, their ball is served for them, so a point cannot stall.
4. **Scoring (D3).** As in the other two-ball modes: a player who wins both balls scores ("BOTH BALLS!"), otherwise "TIE". Both players serve every point, so there is no serve rotation.
5. **Display.** P1's view draws the host frame and P2's view draws it mirrored, for both balls. Each view shows its own player's timing ring and hit box, from the per-ball `contact` and `receiver` in `extra`. The score bar stays "P1 - P2", and the S swap still works before a game.
6. **Wire format.** `extra` already carries ball 2, `receiver2`, `contact2` and `done`. `mode` adds the value `versus` with balls 1 or 2. The `mode` command `"0 2"` on a linked host selects two-ball versus. No new fields are expected; older desktops ignore the mode.

## Files
- `firmware/sdk/game.{hpp,cpp}`: versus far-seat grading and shot, serves, auto-serve.
- `firmware/sdk/main.cpp`: mode command, and swing routing for P2 in two-ball versus.
- `desktop/game/match.py`, the twin of the same rules.
- `desktop/duel.py`: menu B for mode 2, `draw_views` drawing two balls, per-player results.
- `desktop/config.py`: `SERVE_AUTO_S`.
- Tests: native/desktop parity, serves, auto-serve, both-balls scoring, mirrored views. Nothing in the Codex ball-spin files.

## Risks
- **Pico time.** The worst game update is already 6.0 ms of 10 ms with two balls, and 2-3 IMU samples are missed per 10 s. P2 grading adds work. Re-run the on-board benchmark; if it gets worse, make contact planning cheaper first (suggested follow-up).
- **Relay lag.** P2's swing timing goes through the PC relay; this is the same path one-ball versus uses today.
- **Two code paths for versus.** This is the price of keeping the tested one-ball mode untouched (D4).

## Verification
- Light tests with new parity rows, and smoke tests, including a two-ball versus demo bot.
- Pico build, then the on-board benchmark.
- Physical check with both paddles: both serves, a rally on both balls, a tie, and an auto-serve.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | When does each player serve? | Both at the start of the point, each their own ball |
| D2 | A player does not serve? | Auto-serve 3 s after the other player's serve |
| D3 | Scoring | Same as the other two-ball modes: both balls to score, else TIE |
| D4 | One-ball versus | Unchanged (keeps turning the court); two balls use the fixed court |
