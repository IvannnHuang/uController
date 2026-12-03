# M1-P1 Game and firmware rewrite

> **Summary:** Done 2026-12-02 (software). New firmware (200 Hz, on-board swing detector, protocol v2), new desktop package (fusion, paddle model, sources, game, pygame renderer), 31 tests, headless smoke test. Docs reorganized; repo English only.
> **Status:** done (software only, no hardware run)  **Parent:** [M1](../milestones/M1-game-demo.md)  **Plan:** [plans/M1-game-demo-proposal.md](../plans/M1-game-demo-proposal.md)
> **Next:** [M1-P2](M1-P2-hardware-bringup.md).

## Tasks
- [x] Docs: layered layout, M0 archived, AGENTS.md rewritten
- [x] Firmware: DATA_RDY-paced 200 Hz, I2C 400 kHz fallback 100 kHz, swing events, stats, LED heartbeat
- [x] Desktop: protocol v1+v2, fusion with swing gate, paddle aim + backswing filter + yaw drift recentering
- [x] Game: physics, target/apex shot solver, rules (drop serve, kitchen serve rule, net, out, double bounce), CPU, scoring
- [x] Renderer: perspective court, aim preview ring/arc, hit-window highlight, connection + Pico stats HUD
- [x] Tests (31) and `--smoke` autoplay run
- [x] GPT code-review findings triaged and fixed (see below)

## Progress
- 2026-12-02 — Autoplay tuning: aim mapping changed from geometric angle to "22 deg = sideline"; out balls fell from 42 to 5 per 10 min, best rally 17 -> 61.
- 2026-12-02 — Swing re-arm shortened (120 -> 80 ms) so a stroke right after a backswing is detected.

## GPT review (2026-12-02, 8 findings: 7 fixed, 1 deferred)
| Finding | Verdict |
|---|---|
| Deep serve could leave the area before its 2nd bounce and score for the wrong side | fixed: bounced ball leaving = receiver missed |
| Hit window opened before the bounce | fixed: window and swings need `bounced >= 1` |
| Swing time = arrival - 30 ms, wrong when the event is sent late | fixed: device peak time + min transport offset |
| Open COM port with no data still counted as ready | fixed: `ready` needs data within 0.5 s |
| Button held across a reconnect became a recenter | fixed: button state reset on connect |
| Forward check and aim used the pose at arrival, not at the peak | fixed: pose history looked up at peak `t_ms` |
| Backswing -> stroke gap shorter than the re-arm rule | deferred to P2: tune from recorded swings |
| Frame stall desynced the hit window from the ball | fixed: game clock advances by the clamped dt |
Tests: 34 pass after the fixes.
