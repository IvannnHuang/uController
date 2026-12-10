# M1-P2 Timing-and-force hits, forgiving timing, character

> **Summary:** Hit the ball from swing timing and swing force alone; stop gating hits on the stroke classifier. Grade timing errors instead of failing on them, and draw a cute player figure that holds the paddle.
> **Status:** Approved 2026-12-10 with the recommended answers. Steps 1-3 and 5 are implemented. Installed on COM5 and COM6 on 2026-12-10. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Physically test it and A/B against the fallback (`logs/sdk-build-edge-on-combined`). The demo date (D6) is still open.

## Results (2026-12-10)
- **Replay of 64 accepted edge-on recordings:** every stroke is a takeaway followed by a forward swing in the opposite direction, with a median 300 ms between their peaks. The 130 ms templates capture the takeaway, so old hit timing keyed on the backswing.
- **Detector:** 150 dps open, close at half the peak, 250 dps minimum peak.
  - On the forward-swing event, the direction sectors gave 60/64 correct labels. These recordings chose the thresholds, so this is not independent accuracy.
  - Peak dynamic acceleration was 0.6-2.2 g, so the force scale is 0.3-2.5 g.
- **Implemented:** native detector, swing buffer, Perfect/Good/OK/Rescue zones, 50 ms lag offset, "TOO EARLY" misses, desktop engine parity, chibi figures for player, CPU and both split-screen players, timing ring, F3 toggle.
- **Tests:** 113 light tests (9 new detector, zone and direction tests), 600-frame smoke and Pico W build passed. Screenshots of serve, ring, contact, happy and miss states were inspected. No physical play yet.
- **Player 2 relay fix (2026-12-10):** The first install dropped every COM6 hit. Relayed swings carried a peak of 0, and the strength rule discards those. The controller event now includes its peak, and the PC relays it as the 11th peer field. The host falls back to the minimum peak when the field is missing. Rebuilt and installed on COM5 and COM6 (2026-12-10).
- **Feedback and graphics cleanup (2026-12-10, owner request):**
  - Timing is shown only after a completed hit. Misses read MISSED in solo and MISS in split screen; the split-screen grader for raw swings was removed.
  - Court and net are drawn supersampled; ball, heads and hands anti-aliased.
  - The HUD keeps the score, one large grade and a last-hit chip. Rally heat, the classifier label, the aim preview and the paddle normal moved to F1.
  - The firmware's "TOO EARLY" miss text was reverted to "MISSED". Installed on COM5 and COM6 on 2026-12-10.
- **Deviations from the proposal:**
  - Smash and dink come from direction sectors, not only context; the data separated them at the forward-swing peak.
  - "Strongest wins" became "latest swing at least 75% of the strongest", because takeaways are about as strong as forward swings.
  - The Rescue late limit stays at 560 ms, because contact planning reserves that flight time.
  - Easy/Normal is the config value `RESCUE_ENABLED` (rebuild to change).
  - The ball is drawn on top of the figure instead of a semi-transparent body.
  - The bounce tick is deferred, because it needs a new sound asset.
  - The legacy MicroPython desktop path is still classifier-gated.

Rebuild after tuning `desktop/config.py`:
`.\.venv\Scripts\python.exe tools/build_sdk.py --sdk logs/pico-sdk --toolchain "C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10" --profile logs/motion-training-edge-on/action-database.json --edge-on --output logs/sdk-build-timing-force`

## Decisions (owner approved 2026-12-10)
D1 label only; D2 blend; D3 direction + context; D4 Rescue on (Easy); D5 three-quarter view; D7 revise wording. D6 (real demo date) still open, so the optional step 4 (latency calibration, 50 Hz snapshots) was not done.

## Why change (evidence from the current build)

The hit path today is: gyro segment -> 51 DTW templates -> label must pass limit, margin and stroke-motion checks -> only then does timing count (`firmware/sdk/motion.cpp`, `game.cpp`).

1. **Recognition is the main error cost, not timing.** Any swing rejected as unknown gives no hit and loses the point. On 2026-12-10 most of the session went to forehand-vs-smash confusion: held-out forehands lost by score margins of 0.0149 and 0.0066 against a 0.015 minimum. The timing window is already wide (-610/+560 ms, `HIT_EARLY`/`HIT_LATE`).
2. **The segmenter can swallow the real swing.** Each segment closes after at most 130 ms (`MOTION_WINDOW_MS`) or when the rate drops to 72% of peak. It then blocks new segments for 400 ms (`GESTURE_COOLDOWN_MS`), even if the classifier later rejects it, and re-arms only after 80 ms below 45 dps. A backswing or a waggle can therefore start the cooldown and hide the forward swing that follows. Hypothesis: check it with one recording of backswing + forehand before tuning.
3. **The screen shows the ball late.** Snapshots arrive at 20 Hz into a 50 ms interpolation buffer (`DEVICE_STATE_HZ`, `DEVICE_INTERPOLATION_S`). The drawn ball is therefore an estimated 50-100 ms behind the simulation, plus USB and frame time. A player who swings "with the screen" is graded late. The +/-45 ms Perfect window is smaller than this lag. Measure with slow-motion video.
4. **"Too early" discards the swing.** `Game::accept` returns on early swings, and a later rescue swing may fall in the cooldown.

## Proposal

### A. Hit = swing timing + swing force (classifier out of the hit path)
- **Swing detector on the Pico.** Use the sweep rate (gyro perpendicular to the handle, already computed per row) as the trigger. Find the forward-swing peak and emit one event per swing, with no template wait. Event: `peak_time`, `gyro_peak_dps`, `accel_peak_g`, `power`, `direction`.
- **Force.** Dynamic acceleration = `|q.rotate(accel) - (0, 0, gravity)|` per sample, peak over the swing. This is the magnitude only. No integration, so the position rule holds. `power = clamp(w_g * norm(gyro_peak) + w_a * norm(accel_peak))`.
  - Challenge: the IMU sits in the handle, close to the wrist. There, acceleration mostly reflects arm push, while gyro rate x paddle length approximates head speed. A wrist-snap swing is fast but reads low on the accelerometer. Recommend a blend (start w_g = w_a = 0.5), with ranges tuned from 10 recorded swings. Starting ranges: gyro 250-900 dps (current), dynamic acceleration 1.5-8 g (to be measured).
- **Stroke type from direction + context, not templates.**
  - Forehand/backhand: sign of the strongest swing's rotation about court-up in the ready frame, using the handedness setting. If that is ambiguous, use the side of the ball relative to the figure.
  - Smash: ball above `SMASH_MIN_HEIGHT` and a downward swing.
  - Dink: low power on a ball inside or near the kitchen.
  - A forehand backswing rotates like a backhand. The strongest swing in the window wins, because forward swings are faster than backswings.
- **Classifier role (D1).** Keep DTW running beside the hit path as a "style" label for the HUD, Motion Lab and the report. It never blocks a hit. This keeps the ML work as a showcased, measured feature without letting it cost points.

### B. Forgiving timing: grade the error, don't punish it
- **Swing buffer.** Keep the last 4 swing events. At contact, pick the strongest swing within the window, breaking ties by closeness to the ideal moment. Early swings are remembered, not discarded. The cooldown applies only after a hit, plus a 120 ms refractory period so one swing cannot count twice.
- **Zones** (starting values, all in `desktop/config.py`; signed ms, negative = early):

| Zone | Window | Result |
|---|---|---|
| Perfect | +/-70 | Fast, deep, placed shot; sparkle + sound |
| Good | +/-180 | Normal return; timing pulls placement as today |
| OK | -500 / +400 | Slower, shorter, more drift; always lands in |
| Rescue | -800 / +600 (ball still reachable) | High soft lob to the middle; CPU may attack it |
| Miss | no swing, or outside Rescue | Point lost |

- **Latency offset.** `SWING_TIMING_OFFSET_S` shifts the ideal moment by the measured display lag. Optional step 4 adds a 30-second calibration: swing on 8 bounces, store the median.
- **Visual cue.** A ring closes onto the ball at the ideal moment and the bounce makes a tick sound, so a new player learns the rhythm without reading text.
- **Difficulty.** Easy (default for new players) enables Rescue. Normal disables it. The existing rally ramp still applies on top.

### C. Cute player figure (PC render only, no firmware change)
- An original chibi figure built from pygame primitives through the existing camera: round head with a hair tuft and headband, bean-shaped body, stubby legs, one arm whose round hand holds the paddle handle. Not based on any existing game character.
- The body stands beside the paddle on the non-hitting side (about 0.45 m, mirrored for left-handers) and follows the auto-aligned paddle. The arm connects shoulder to handle, so live IMU wrist motion still reads as the figure swinging.
- Animation states:
  - idle bob;
  - run cycle and lean while moving to the ball;
  - squash-stretch on contact;
  - hop and smile on PERFECT and on winning a point;
  - slump on a miss.
  The state is driven from `feedback_kind` and paddle velocity in the snapshot.
- The CPU and Player 2 use the same figure in other colors, facing the camera with visible eyes, blush and mouth. The near player is seen from behind or in three-quarter view (D5).
- The ball must stay readable: draw order is body, then paddle, then ball. The body turns semi-transparent when it overlaps the ball. F3 toggles back to the paddle-only view. Motion Lab keeps the plain paddle.

### D. Further challenges to the current design (owner decides)
1. **Deadline.** The docs still say demo about 2026-12-09, which has passed. If the real date is within a week, do A + B minimal (buffer, zones, no calibration screen) and C. Defer the rest.
2. **Demo mode.** Playing to 11 is long for a demo. Add a "Rally challenge" mode that counts consecutive returns and shows the best streak. It matches the done criterion directly.
3. **Friendlier first balls.** On Easy, the CPU's first two returns of each point go to the center at the slowest pace.
4. **Lower display lag.** Raise `DEVICE_STATE_HZ` from 20 to 50 Hz and shrink the interpolation buffer to match. Benchmark USB load first; earlier raw IMU streamed at about 100 Hz.
5. **Milestone wording.** "Recognized forehand, backhand, smash and dink produce distinct assisted strokes" would become "swing timing, force and direction produce distinct returns; stroke style is shown". Owner approval needed.

## Implementation steps (after approval)
1. Pico swing detector + force + direction; desktop reference parity (`desktop/motion.py`, `desktop/game/`). Protocol and settings fingerprint: keep the desktop accepting old and new fingerprints, which already broke once on 2026-12-10.
2. Game: swing buffer, zones, rescue lob, timing offset, stroke from direction/context, in both `firmware/sdk/game.cpp` and the desktop engine.
3. Renderer: figure, animation states, timing ring, F3 toggle, both split-screen views.
4. Optional: latency calibration screen; 50 Hz snapshots.
5. Docs: milestone criterion (if approved), `docs/ref/native-runtime.md`, protocol fields.

## Verification
- Synthetic tests:
  - one forward swing gives one event at the right peak time and power;
  - backswing + forward picks the forward swing;
  - waggles below the threshold give nothing;
  - an accel-only push still has power;
  - the early/late/rescue/no-swing table gives exactly one hit or a miss;
  - serves and two-player relay still work.
- Light tests, 600-frame smoke, Pico W build, docs check, and screenshots of idle, run, contact and miss states.
- Physical A/B (needs flash approval). Keep the current UF2 (`logs/sdk-build-edge-on-combined/picol_game.uf2`) as the fallback. Two new players get ten balls each on each build. Count returns, misses by cause and longest rally, and measure swing-to-screen lag with slow-motion video.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | Classifier: gate hits, label only, or remove? | Label only |
| D2 | Power: gyro, acceleration, or blend? | Blend, tuned from 10 swings |
| D3 | Stroke type: direction + context, or one auto stroke? | Direction + context |
| D4 | Rescue zone on by default? | Easy mode on, Normal off |
| D5 | Near figure: back view or three-quarter view? | Three-quarter, so the face shows |
| D6 | Real demo / report date? | Needed to set scope |
| D7 | Revise the M1 done-criterion wording? | Yes, as in D.5 |
