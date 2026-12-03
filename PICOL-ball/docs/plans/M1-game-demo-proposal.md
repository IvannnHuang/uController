# M1 proposal: playable pickleball demo (draft for owner decision)

Status: decided 2026-12-02 (see section 7). Demo deadline: about 2026-12-09.

## 1. Diagnosis of the current code (evidence)

| # | Finding | Evidence | Impact |
|---|---|---|---|
| D1 | There is no pickleball simulation yet: no ball, court, net, hit, physics, scoring or opponent. "Simulation" mode only feeds a synthetic IMU signal into the paddle viewer. | `desktop/app.py`, `desktop/model.py:simulate`, `desktop/tracking.py:demo_position` | The core of the demo does not exist. |
| D2 | Paddle position comes from double-integrating accelerometer data. This cannot work with an MPU-6050 for more than a fraction of a second. | `desktop/tracking.py:update`; rest magnitude 0.84-0.85 g (log entry 05) | A 0.15 g residual = 1.5 m/s^2, i.e. ~0.75 m error after 1 s, ~7 m after 3 s. This is the "Y runaway". Not fixable by filtering. |
| D3 | 50 Hz sampling with a ~44 Hz DLPF. A paddle swing lasts ~80-150 ms, so it gets only 4-7 samples; gyro peaks are smeared. | `firmware/stream_imu.py:configure` (0x1A=0x03, 0x19=0x13), I2C at 100 kHz | Swing timing and speed are poorly resolved. |
| D4 | The Pico only streams raw data; all processing is on the PC. | `firmware/stream_imu.py` | For an ECE5730 microcontroller project this is a grading risk (guess: graders expect real work on the MCU). |
| D5 | Orientation fusion (quaternion + gravity feedback, neutral pose, heading zero) works and is user-verified in two poses. | log entries 10-11, 19 tests | Keep it. |
| D6 | Documentation is large and mostly about the drift experiment and CAD (project_log 25 KB, generated HTML notebook, weekly report). | `docs/` | Slows every session; reorganize into STATUS / milestones / phases. |

## 2. Core idea (common to all options)

Stop measuring paddle position. Use what an IMU measures well:

1. **Orientation** (gyro + gravity fusion) -> paddle face angle -> ball return direction and loft.
2. **Swing event** (gyro-rate peak, accel spike) -> hit timing and power.
3. **Paddle position** is not measured. The game places the paddle: it auto-follows the ball laterally (aim assist), optionally offset by paddle tilt (pointer-style mapping, like a motion-controller game).

This is the standard approach for IMU motion-controller games and avoids integration drift entirely.

Gameplay loop (MVP): opponent serves -> ball flies with gravity + drag -> bounces -> reaches the player's hit zone -> player swings within a timing window -> ball returns with velocity from swing speed and face normal -> simple AI opponent returns or misses -> rally score. Button GP15 = recenter (set neutral pose + gyro calibration).

## 3. Decisions needed

### Decision A: rendering / app stack

| Option | What | Pros | Cons | Effort (guess) |
|---|---|---|---|---|
| A1 | Keep Tkinter Canvas, add court + ball | No new deps, reuses scene.py | Software polygon drawing, dated look, no depth sorting beyond painter's algorithm | 2 days |
| A2 | Python + pygame window, pseudo-3D third-person court | Single process, 60 fps, simple; existing Python fusion and tests reused | Hand-rolled projection; visuals "okay" | 2-3 days |
| A3 | Python bridge (serial + fusion + swing) -> WebSocket -> browser three.js game | Best visuals (lighting, shadows, real 3D); fusion and tests stay in Python | Two processes, two languages, frame-convention mapping risk | 3 days |
| A4 | Browser only: Web Serial reads the Pico directly, JS fusion + three.js | One page, no Python at demo time | Rewrite fusion and tests in JS; Chrome/Edge only | 3 days |

**Claude's recommendation: A3**, or A3 with the fusion moved to the Pico (Decision B) so the bridge becomes very thin. It gives a clearly better demo for about one extra day versus A2.

### Decision B: where fusion and swing detection run

| Option | What | Pros | Cons |
|---|---|---|---|
| B1 | PC (as now) | Already works and is tested | Pico does almost nothing (D4) |
| B2 | Pico, MicroPython: 200 Hz sampling, Mahony fusion, swing detector; sends quaternion + swing events | Real MCU work, fixes D3/D4, keeps the current toolchain | Float math speed in MicroPython at 200 Hz is unverified (RP2350 has a single-precision FPU) |
| B3 | Pico, C SDK (course style, class MPU6050 driver) | Fastest, matches course labs | Toolchain switch, most effort, flashing risk |

**Claude's recommendation: B2**, keeping raw-data streaming in the packet so the PC can fall back to B1 if timing fails. Measure the loop time first.

### Decision C: paddle placement

| Option | What |
|---|---|
| C1 | Full auto-follow: paddle always lines up with the ball; player only controls face angle and timing |
| C2 | Pointer mapping: paddle lateral/height position from yaw/pitch relative to neutral; auto-assist within a radius |

**Recommendation: C1 first (guaranteed playable), C2 as a stretch.**

## 4. Proposed code layout (after decision)

```
firmware/main.py          IMU driver, 200 Hz loop, fusion, swing detector, packet v2
desktop/io/               serial source, synthetic source (replay of recorded CSV)
desktop/imu/              fusion (kept from model.py), swing detector (PC fallback)
desktop/game/             ball physics, court/net, rules + scoring, opponent AI
desktop/bridge.py         (A3) WebSocket server
web/                      (A3) three.js page
tests/                    physics, swing, fusion, packet tests
```

Remove: `desktop/tracking.py` (double integration), HTML notebook builder, displacement-test UI.

## 5. Week plan (guess)

| Day | Work |
|---|---|
| 1 | Docs reorg; firmware 200 Hz + timing measurement; packet v2 |
| 2 | Swing detector + recorded swing CSVs; ball physics + tests |
| 3-4 | Game scene, hit logic, opponent, scoring |
| 5 | Hardware play-test, tuning thresholds |
| 6 | Polish, demo script, video backup |
| 7 | Buffer |

## 6. Acceptance for the demo

- A rally of at least 3 returns is possible with the real paddle.
- Face angle visibly changes return direction (left / right / lob).
- Swing harder -> faster ball (at least 2 distinct levels).
- No position drift: game runs 5 minutes without recentering.
- Hit-to-response latency feels immediate (target < 50 ms end to end, to be measured).

## 7. Decision record

| Decision | Claude | GPT (Codex, read-only consult) | Owner chose |
|---|---|---|---|
| A stack | A3 three.js | A2 pygame: one process, less demo risk; "one extra day" for A3 was a guess | **A2 pygame** (Claude agreed after review) |
| B compute | B2 all on Pico | Hybrid: Pico samples + swing detection, PC keeps fusion | **Hybrid**, MicroPython (owner confirmed it is allowed) |
| C placement | C1 auto-follow | C1 | **C1** |

GPT findings accepted into the design (checked against the code):
- Gravity feedback must pause during swings (0.4 g lateral at 0 rotation tilts the estimate ~4 deg in 100 ms).
- GP15 calibration cleared the neutral pose; now short press = recenter, long press = calibrate.
- Stale events after reconnect; flush and require recenter.
- Gyro DLPF at CONFIG 0x03 is 42 Hz (not 44 Hz); new firmware uses 0x02 at 200 Hz.
- Backswing can trigger first; PC filters by head velocity and the detector re-arms quickly.
- The GUI processed batched samples with one timestamp; the game now drains the queue every frame at 120 fps.
