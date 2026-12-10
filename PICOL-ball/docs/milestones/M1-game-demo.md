# M1 Playable demo

> **Summary:** Turn the IMU prototype into a playable pickleball game for the ECE5730 final demo (~2026-12-09).
> **Status:** in progress  **Plan:** [plans/M1-game-demo-proposal.md](../plans/M1-game-demo-proposal.md)
> **Next:** Play-test and A/B the installed [timing-and-force](../plans/M1-P2-timing-force-hits.md) image, then P2 physical acceptance. The ~2026-12-09 date has passed; confirm the real one.

## Goal and done criteria
- A new player holds a rally of at least 3 returns with the real paddle.
- Swing timing, force and direction produce distinct returns (forehand, backhand, smash, dink); timing grades the return instead of voiding it. Revised 2026-12-10 (owner approved D7); previously "recognized ... strokes".
- 5 minutes of play without recentering; play pauses and recovers on USB unplug.
- Swing-to-screen latency feels immediate (target < 50 ms, measure with slow-motion video).

## Phases
| Phase | Status | File |
|---|---|---|
| P1 game + firmware rewrite | done (software only) | [phases/M1-P1-game-rewrite.md](../phases/M1-P1-game-rewrite.md) |
| P2 hardware bring-up and tuning | two Pico W paddles installed and benchmarked; physical acceptance pending | [phases/M1-P2-hardware-bringup.md](../phases/M1-P2-hardware-bringup.md) |
| P3 polish, demo script, backup video | planned | [P3](../phases/M1-P3-demo-readiness.md) |

## Milestone decisions
- 2026-12-02 — No position tracking; auto-aligned paddle (drift makes IMU position useless).
- 2026-12-02 — pygame, single process (lowest demo risk).
- 2026-12-02 — Pico: 200 Hz sampling + swing detection in MicroPython; PC: fusion.
- 2026-12-02 — Old Tk dashboard and drift experiment removed from code (kept in git history and `docs/archive/`).

- 2026-12-03: Owner approved moving motion and game simulation onto Pico. Native SDK firmware is installed; PC renders and trains. See [runtime guide](../ref/native-runtime.md).

- 2026-12-10: Owner approved [timing-and-force hits](../plans/M1-P2-timing-force-hits.md). The classifier no longer gates hits and only labels the style. Installed on both paddles on 2026-12-10; physical play pending.

## Open questions
- Native synthetic stress verified approximately 200.4 Hz for 60 seconds with zero missed intervals; sustained physical play and end-to-end latency remain unmeasured. The original <50 ms target is not established.
- Do fresh physical trials reject recovery motions while accepting all four actions? Training cross-validation still found three recovery triggers.

- 2026-12-03: Owner approved gesture selection, timing and power in place of continuous face-angle steering; see [gesture controls](../plans/M1-P2-gesture-controls.md).

- 2026-12-03: Owner approved recorded-example recognition with live wrist orientation; unknown motions produce no hit. The owner subsequently approved practice activation from 33 recordings before independent validation. Slice remains optional keyboard/demo behavior.
