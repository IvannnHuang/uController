# Status

> **Summary:** Playable pygame pickleball game built (demo mode and tests pass). Next is the first real-paddle test of the 200 Hz firmware and swing detection.
> **Updated:** 2026-12-02  **Session log:** [log/2026-12.md](log/2026-12.md)

## Current
- **Milestone:** [M1 playable demo](milestones/M1-game-demo.md)  **Phase:** [M1-P2 hardware bring-up](phases/M1-P2-hardware-bringup.md)

## Next steps
1. Owner: copy `firmware/main.py` + `firmware/swing.py` to the Pico (README "Firmware").
2. Check `stats`: 200 Hz, `busy` < 5 ms, `missed` ~0. If not, drop to 100 Hz (`SAMPLE_HZ`).
3. Axis check in [ref/hardware.md](ref/hardware.md); record 10 forehands, 10 backhands, 5 backswings with `F2`.
4. Tune swing thresholds and timing windows from the capture; play test with two new players.

## Blockers / open
- 200 Hz MicroPython loop time is unverified on hardware.
- Handle print and IMU mounting not physically checked (M0 CAD).
- Backswing -> stroke re-arm timing needs real swing data (GPT review, deferred).

## Verified
- 34 unit tests pass (after GPT review fixes); 30 s headless autoplay smoke test; draw time 1.4 ms median / 3.1 ms p99.
- Not verified: anything on real hardware since M0.

## Next session prompt
Paste this into a new chat (any account or agent) to continue:

```text
Continue PICOL-ball M1-P2 (hardware bring-up and tuning). Read PICOL-ball/AGENTS.md, then docs/STATUS.md, docs/milestones/M1-game-demo.md and docs/phases/M1-P2-hardware-bringup.md; stop there. Goal: the real paddle plays a 3-return rally before the demo (~2026-12-09). Steps: (1) confirm the owner copied firmware/main.py + firmware/swing.py to the Pico; (2) read the Pico stats line (target 200 Hz, busy < 5 ms, missed ~0; else set SAMPLE_HZ = 100); (3) run the axis check in docs/ref/hardware.md; (4) record swings with F2 into logs/ and tune swing thresholds and hit windows from the capture; (5) unplug/replug test mid-rally; (6) update the phase file, STATUS and PROMPT_LOG.md. Repo text stays English only. Do not copy firmware to the Pico or commit without the owner's OK.
Exact values: SDA GP8, SCL GP9, button GP15 (short = recenter, long 1.5 s = calibrate); SMPLRT_DIV 4, CONFIG 0x02, ACCEL/GYRO_CONFIG 0x18/0x18, I2C 400 kHz (fallback 100 kHz); BODY_NORMAL (0,0,1), BODY_HEAD (0,1,0); swing ARM 150 dps x3, TRIGGER 250 dps, PEAK_DROP 0.8, REARM 100 dps / 20 ms, REFRACTORY 80 ms; HIT_EARLY 0.22 s, HIT_LATE 0.16 s; POWER 250-900 dps; tests: .\.venv\Scripts\python.exe -m unittest discover -s tests (34 pass); smoke: .\.venv\Scripts\python.exe -m desktop --smoke 3600 --seed 8.
```
