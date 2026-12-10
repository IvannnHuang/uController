# M1-P2 2v2 against two CPUs, and a two-ball option

> **Summary:** A doubles mode: both paddles on one team against two CPU players, on one shared screen. Plus a difficulty option with one or two balls in play, for solo and 2v2.
> **Status:** Approved 2026-12-10 with owner changes (D2: no swap key; D3: both balls decide the point). Implemented and installed on COM5 and COM6 (`logs/sdk-build-doubles-host`, config 50d986af). **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Physical 2v2 and two-ball play; make contact planning cheaper (see the last result).

## Results (2026-12-10)
- Both engines hold the active ball, near player and CPU in their plain fields and swap the spares in (`use_flight/use_seat/use_cpu`), so one-ball solo code is unchanged. The solo parity test still passes, and new probe mode `multi` matches the desktop per ball in all modes (`tests/test_doubles.py`, 15 tests; 144 light tests pass).
- 20 simulated minutes per mode (timing s.d. 0.08 s): solo 63 points, solo two balls 46 (6 ties), 2v2 60, 2v2 two balls 44 (2 ties). Best rallies were 25-38 shots.
- Desktop: menu 1 solo / 2 two players / 3 2v2, B toggles balls; demo `--team --balls 2` with an auto-swinging teammate. Firmware without `extra` is never sent `mode` (it would not acknowledge it).
- Fix (owner report: 2v2 showed only the court): the installed image reports a linked 2v2 host as role "solo", so the desktop never paired the boards. The desktop now treats such a host as "host"; `logs/sdk-build-doubles-host` (same config) reports "host" itself; installed, and the 2v2 view was rendered from the real boards.
- On-board benchmark: worst game update 6.0 ms with two balls and 5.7 ms with one (budget 10 ms, no overruns). The earlier "112 us" had no recorded source. Each launch costs the same, but the update blocks the 5 ms IMU sampling: 2-3 samples were missed per 10 s of benchmark. Not measured: physical 2v2.

## Owner decisions (2026-12-10)
- D1, D4, D5, D6 as recommended.
- D2: P1 (COM5) left, P2 right, with no swap key.
- D3: a two-ball point ends only when both balls are dead. The team that won both balls scores; a split is a tie, with no score and a replay.

## Today
- **Modes:** solo (one paddle against one CPU) and two players (paddle against paddle, split screen). In two-player mode the host Pico (COM5) simulates; COM6 is a controller whose swings the PC relays.
- **Engines:** the Pico game (`firmware/sdk/game.*`) and its Python twin (`desktop/game/match.py`) each hold exactly one ball, one player paddle and one CPU. Contact plan, swing buffer, bounce count and net position are single fields.
- **Wire format:** protocol v3 sends one ball, one paddle and one CPU in a fixed-length `match` list.

## Design
**Engine.** Per-ball state (flight, hitter, receiver, bounces, contact plan, swing buffer, chosen swing, CPU miss) moves into a `Flight` record; the game holds 1 or 2. Players become slots:
- near side: P1, and P2 in 2v2;
- far side: CPU A, and CPU B in 2v2.

Each slot has its own position and its own net flag. Score, serve and point flow stay shared. Solo with one ball must behave exactly as today; the existing parity and autoplay tests guard this.

**2v2:**
- Each side splits the court at x = 0. A ball heading for the left half belongs to that side's left player, a ball heading for the right half to the right player. P1 is on the left.
- The host Pico simulates the whole match, as in two-player mode. COM6 sends swings through the existing relay; its swings go to P2's balls.
- Serving: teams alternate every two points, as today, and the two players within a team take turns.
- Net play: each player tracks its own net position. The two-bounce rule counts per ball.
- Both CPUs use today's CPU logic, each covering its half.

**Two balls:**
- The second ball is put in play by the CPU side 1.2 s after the serve.
- Every swing is offered to every incoming ball for that player. Each ball grades the swing in its own window, so one well-timed swing can return both balls if they arrive together.
- A dead ball (out, net, double bounce) leaves play, and the other ball continues. When both are dead, the team that won both scores; otherwise it is a tie.
- In solo, the paddle moves to whichever contact comes first.
- Not offered in paddle-against-paddle mode.

**Desktop:**
- Start menu: Solo, Two players, and 2v2 vs CPUs, plus a Balls 1/2 toggle (also key B on the ready screen). The keyboard demo supports the same modes, with an auto-swinging teammate.
- One shared full-screen view, with up to four figures, two balls and a timing ring per ball. Each human's ring and last-hit chip use their own color.

**Wire format:** the existing v3 `match` list stays as is, holding ball 1, P1 and CPU A, so older desktops still show solo. A new optional `extra` object carries:
- the mode and the ball count;
- the second ball and its contact;
- P2's paddle;
- CPU B's position;
- per-player last results.

Mode is set with a new `mode` command (`solo|team`, `1|2`).

## Codex overlap
The ball-spin brief owns `Renderer.ball()`, and Codex has not started. This plan changes:
- `Renderer.draw()`;
- the figure placement helpers;
- `timing_ring()` and the HUD.

It never changes `ball()`. Each ball object gets a `slot` (0 or 1), and `ball()` may now be called twice per frame. I will add a note to the brief: key spin state by `ball.slot`, and re-read `render.py` right before editing.

## Steps
1. Engine refactor to `Flight` and slots, in both languages. All existing tests stay green, including exact solo parity.
2. Two balls in both engines. New parity tests: second launch, one swing returning two balls, first dead ball ends the point.
3. 2v2 in both engines. Tests: half ownership, P2 swings only hit P2's balls, serve rotation, CPU halves, per-player net play.
4. Protocol `extra` and the `mode` command, the desktop decoder, renderer, menu and demo. Light tests, smoke test in all four modes, inspected frames.
5. Pico build, simulated-player runs for each mode, then flash (approval) and physical 2v2.

## Risks
- **Size and timing:** a large refactor of both engines near the demo. Mitigation: step 1 changes no behavior, each step is tested, and today's image stays as the fallback.
- **Pico load:** two contact plans per launch cost about 1.4k physics steps each. Measure `game_us_max`; today's is 112 us against a 10 ms budget.
- **Two humans at one screen:** they must stand side by side, with left and right matching the screen.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | 2v2 view: one shared screen or split? | One shared screen; both humans on the near side |
| D2 | Court split for the humans | x = 0, P1 (COM5) left, P2 right; key S swaps |
| D3 | When does a two-ball point end? | First dead ball ends it |
| D4 | Can one swing return two balls? | Yes, if it is inside each ball's own window |
| D5 | Where is the two-ball option offered? | Solo and 2v2, not paddle against paddle |
| D6 | 2v2 serving | Teams alternate every 2 points; teammates take turns |
