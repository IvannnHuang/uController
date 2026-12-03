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
