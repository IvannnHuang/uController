# PICOL-ball plan

> **Summary:** Pickleball game played with an IMU paddle (Pico 2 + MPU-6050). Motion gestures + swing events drive shots; position is not measured.
> **Status:** M1 (playable demo) in progress, 2026-12-02. Demo about 2026-12-09.
> **Detail:** decision record in [plans/M1-game-demo-proposal.md](plans/M1-game-demo-proposal.md).

## MVP scope (demo)
- One player vs a simple AI opponent on a pickleball court, rally scoring to 11.
- Paddle auto-aligns with the incoming ball. The player controls:
  - **gesture type** -> forehand, backhand, smash or dink (slice is optional in keyboard/demo mode),
  - **swing timing** -> early / good / perfect / late feedback and accuracy,
  - **swing speed** -> ball speed and depth.
- The preview shows the selected stroke at medium strength; timing adjusts placement.
- Button: short press recenters (ready pose = neutral), long press calibrates the gyro.
- Visible connection state; play pauses on disconnect and asks for a recenter afterwards.
- Keyboard/mouse demo source so the game runs without hardware.

## Out of scope (v1)
- Paddle position tracking (IMU double integration). Proven to drift; archived.
- Camera tracking, two-player mode, kitchen/volley rules beyond the serve, spin physics, sound.
- Paddle head CAD (handle CAD exists in `cad/`).

## Tech plan
| Layer | Where | What |
|---|---|---|
| Sampling | Pico, `firmware/main.py` | MPU-6050 at 200 Hz (SMPLRT_DIV 4, DLPF 2), I2C 400 kHz, DATA_RDY polling |
| Swing detection | Pico | Gyro-magnitude state machine; event at the rate peak with peak dps + gyro vector |
| Transport | USB CDC | JSON lines v2: `imu` at 100 Hz, `swing` immediately, `stats` 1 Hz |
| Fusion | PC, `desktop/fusion.py` | Mahony-style quaternion filter; gravity feedback paused during swings |
| Paddle model | PC, `desktop/paddle.py` | Neutral frame and live wrist orientation; `desktop/motion.py` matches recorded sequences, `desktop/training.py` manages datasets; Pico swing events are diagnostic and cannot bypass recognition |
| Game | PC, `desktop/game/` | Ball physics (gravity, bounce, net), shot solver (target + apex), match rules, AI |
| Render | PC, `desktop/render.py` | pygame, fixed third-person perspective, HUD |

## Decisions
- 2026-12-02 — No position tracking; auto-align paddle (C1). Claude + GPT agreed; owner chose.
- 2026-12-02 — pygame (A2) over three.js (A3): one process, reuse Python fusion; GPT recommended, Claude agreed after review, owner chose.
- 2026-12-02 — Hybrid compute (B): Pico samples at 200 Hz and detects swings; PC fuses orientation. Owner confirmed MicroPython is allowed in ECE5730.
- 2026-12-02 — Shots are solved from a target point + apex height instead of free physics, so angles map to predictable, learnable results.
- 2026-12-02 — Repo is English only (owner rule).

## Risks (from GPT review, accepted)
1. Preparation/recovery triggers unwanted shots -> collect fresh negative and validation examples; three recovery triggers remain in training cross-validation.
2. Stale events after USB reconnect -> flush the queue, pause the rally, require recenter.
3. Mounting / handle play changes the axes -> fixed mounting, verify signed wrist rotations and four-action recognition after recenter; gesture profiles control shot direction.

- 2026-12-03: Owner approved [gesture controls](plans/M1-P2-gesture-controls.md). Stroke choice, timing and strength replace continuous face-angle control. Physical gesture labels require validation.

- 2026-12-03: Recorded templates supersede threshold-only stroke labels. Live wrist orientation remains visual; recognized motion authorizes a hit. See [Motion Lab](ref/motion-training.md).
