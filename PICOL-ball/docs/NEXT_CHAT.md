# Next chat handoff

> **Summary:** Paste the prompt below to resume physical acceptance from the saved checkpoint.
> **Status:** M1-P2 remains in progress; P3 planned. **Parent:** [STATUS](STATUS.md).
> **Next:** Read the active phase, run the physical checklist, document evidence.

```text
Continue PICOL-ball in C:\Users\adl94\Documents\uController\PICOL-ball from local tag checkpoint/m1-p2-2026-12-03. Read AGENTS.md, docs/STATUS.md, docs/milestones/M1-game-demo.md and docs/phases/M1-P2-hardware-bringup.md first. Use docs/checkpoints/2026-12-03-M1-P2.md for exact settings and docs/ref/motion-training.md for controls.

The implementation is checkpointed; do not rewrite the game or repeat completed bring-up. M1-P2 is NOT complete: next work is real-paddle acceptance and targeted fixes. Goal: a new player holds at least three returns with the physical paddle. P3 (docs/phases/M1-P3-demo-readiness.md) follows only after P2 acceptance.

Hardware: Pico 2 RP2350, MicroPython v1.29.0, MPU6050 I2C0 GP0 SDA / GP1 SCL, button GP15, USB COM20. COM19 is the Debug Probe, not the game's USB stream. Ready pose: +X down, +Y right, +Z toward viewer; hitting normal -Z and head -X. R zeros the full pose; no blanket rotation inversion and no acceleration-position integration.

Run run_game.bat --port COM20. Calibrate still, hold head up/face toward screen, R, Enter. A recognized forehand OR backhand serves a stationary ball. Live detection uses four actions (forehand/backhand/smash/dink) from 33 accepted trials. data/motion-training is the committed seed dataset; logs/motion-training local trials override matching IDs. Do not delete or silently relabel captures. Slice remains keyboard-only unless separately trained and enabled. T opens Motion Lab; P pauses; Backspace resets; F1 shows diagnostics.

Current timing: 650 ms early / 500 ms late plus 250 ms bounded completion grace, 650 ms stale-event cap. Ball starts at 0.70 speed; after 5 active rally seconds it ramps to 1.10 by 45 s. CPU planned miss chance rises 5% to 45%; each point resets. Pauses/serve waiting/disconnects do not advance the ramp. Per-flight gravity keeps the solver, preview and interception aligned.

First verify actual wrist directions and stable recenter. Then collect a separate fresh validation set (at least 10 attempts per supported action plus preparation/recovery/unrelated-motion examples), report confusion/unknown/false-trigger counts and tune only from appropriate training data. Prior training cross-validation was 33/33 primary actions but THREE recovery-window triggers; it is not independent validation. Test both serves, a three-return rally, ramp reset/pause and USB unplug/replug during play and capture. Measure latency honestly: the original <50 ms goal has not been demonstrated. Have two new players try ten balls each and check final handle/mounting fit.

Baseline checks: .\.venv\Scripts\python.exe -m unittest discover -s tests (79 passing at checkpoint); .\.venv\Scripts\python.exe -m desktop --demo --smoke 600 --seed 8; .\.venv\Scripts\python.exe tools/docs_check.py. Synthetic tests must not quietly use owner recordings. Treat existing captures as preserved checkpoint data; get explicit scope before repurposing them for new analysis.

Keep English repository text, all tunables in desktop/config.py or firmware constants, and log AI help in PROMPT_LOG.md. No push, firmware copy, dependency install, pin/range change or capture deletion without authorization. Non-trivial new features require a written plan and owner approval. Update the active phase/STATUS with actual results; only mark P2 done and advance to P3 when evidence supports it. Previous commit authorization covered the checkpoint, not automatic future commits.
```
