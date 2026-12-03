# M1 Playable demo

> **Summary:** Turn the IMU prototype into a playable pickleball game for the ECE5730 final demo (~2026-12-09).
> **Status:** in progress  **Plan:** [plans/M1-game-demo-proposal.md](../plans/M1-game-demo-proposal.md)
> **Next:** P2 hardware bring-up.

## Goal and done criteria
- A new player holds a rally of at least 3 returns with the real paddle.
- Face angle visibly changes direction (left / right / lob); hard vs soft swings differ.
- 5 minutes of play without recentering; play pauses and recovers on USB unplug.
- Swing-to-screen latency feels immediate (target < 50 ms, measure with slow-motion video).

## Phases
| Phase | Status | File |
|---|---|---|
| P1 game + firmware rewrite | done (software only) | [phases/M1-P1-game-rewrite.md](../phases/M1-P1-game-rewrite.md) |
| P2 hardware bring-up and tuning | next | [phases/M1-P2-hardware-bringup.md](../phases/M1-P2-hardware-bringup.md) |
| P3 polish, demo script, backup video | planned | - |

## Milestone decisions
- 2026-12-02 — No position tracking; auto-aligned paddle (drift makes IMU position useless).
- 2026-12-02 — pygame, single process (lowest demo risk).
- 2026-12-02 — Pico: 200 Hz sampling + swing detection in MicroPython; PC: fusion.
- 2026-12-02 — Old Tk dashboard and drift experiment removed from code (kept in git history and `docs/archive/`).

## Open questions
- Is 200 Hz sustainable in MicroPython? Fallback: `SAMPLE_HZ = 100`.
- Do real backswings get rejected and real strokes accepted with the default axes?
