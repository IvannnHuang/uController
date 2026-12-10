# PICOL-ball plan

> **Summary:** Pickleball game played with an IMU paddle (Pico W RP2040 + MPU-6050). Swing events drive shots; position is not measured.
> **Status:** M1 (playable demo) in progress, updated 2026-12-10. The demo date in the docs (about 2026-12-09) has passed; the owner must confirm the real date.
> **Active plan:** [timing-and-force hits](plans/M1-P2-timing-force-hits.md) (approved 2026-12-10) replaces gesture-gated hits. Swing timing, force and direction now drive the controls below, and recognition only labels the style.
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
- Camera tracking, kitchen/volley rules beyond the serve, spin physics.
- (Two-player split screen and contact audio were added on 2026-12-04, beyond the original scope.)
- Paddle head CAD (compact handle CAD exists in `cad/`; head is planned in [cad/head_plan.md](../cad/head_plan.md), not modelled).

## Tech plan

2026-12-03: Owner approved [Pico processing and authoritative simulation](plans/M1-P2-pico-processing.md), device testing and native build tools. Standalone SDK firmware is installed and sustained timing passes. Physical acceptance remains pending.

| Layer | Where | What |
|---|---|---|
| Sampling | Pico, `firmware/sdk/main.cpp` | MPU-6050 DATA_RDY at 200 Hz, unchanged pins/ranges, bounded I2C |
| Motion | Pico, `firmware/sdk/motion.cpp` | Calibration, fusion, ready pose, segmentation, incremental template matching |
| Game | Pico, `firmware/sdk/game.cpp` | Shot solver, contact/ball physics, opponent, rules, score and difficulty at 100 Hz |
| Transport | USB CDC | v3 snapshots at 20 Hz; acknowledged commands and heartbeat; v2 raw training mode |
| Display | PC, `desktop/device.py` | Render authoritative state with 50 ms interpolation buffer; forward controls |
| Training | PC, Motion Lab | Record/train/evaluate; rebuild firmware to install an updated profile |
| Reference/demo | PC, original engine | Synthetic differential tests and keyboard practice |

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
4. (2026-12-10, Claude) Classifier rejections and side swaps cost points: unknown motion = no hit. Swing cooldown after rejected segments may hide the real swing. Mitigation proposed in [timing-and-force hits](plans/M1-P2-timing-force-hits.md).

- 2026-12-03: Owner approved [gesture controls](plans/M1-P2-gesture-controls.md). Stroke choice, timing and strength replace continuous face-angle control. Physical gesture labels require validation.

- 2026-12-03: Recorded templates supersede threshold-only stroke labels. Live wrist orientation remains visual; recognized motion authorizes a hit. See [Motion Lab](ref/motion-training.md).

- 2026-12-03: Native SDK C++ replaces the hybrid runtime after MicroPython timing failed. One-template scheduling meets the measured sensor budget; physical response latency remains unmeasured.

- 2026-12-10 (owner approved, implemented, not yet installed): Take the stroke classifier out of the hit path. Hits come from swing timing plus force (gyro + dynamic acceleration magnitude, no integration). Timing errors are graded (Perfect/Good/OK/Rescue) instead of failed, and a cute player figure holds the paddle. Reason: classifier confusion, not timing, was the main cause of lost hits. See [plan](plans/M1-P2-timing-force-hits.md).
