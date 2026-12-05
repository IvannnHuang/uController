# Status

> **Summary:** Pico W (RP2040) game installed on COM5. Sustained timing passes; physical play acceptance is next.
> **Updated:** 2026-12-04. **Session log:** [log/2026-12.md](log/2026-12.md).

## Current
- **Milestone:** [M1 playable demo](milestones/M1-game-demo.md).
- **Phase:** [M1-P2 hardware bring-up and tuning](phases/M1-P2-hardware-bringup.md), still in progress.
- **Checkpoint:** [December 4 two-player benchmark](checkpoints/2026-12-04-two-player.md).
- **Next chat:** copy [NEXT_CHAT.md](NEXT_CHAT.md).

## Ready to run
- `run_game.bat --port COM5`: native Pico game. Calibrate still, ready pose, R, Enter. Forehand or backhand serves. [Native build/run guide](ref/native-runtime.md).
- Both paddles linked: COM5 host, COM6 controller. Physical rally pending. See [plan](plans/M1-P2-two-player.md).
- Serve drop and out-ball paddle tracking installed; feel check pending.
- Four live actions use 33 embedded templates. T opens Motion Lab; new training requires a firmware rebuild. Keyboard demo remains available.
- Ready axes: +X down, +Y right, +Z toward viewer; hitting face -Z, head -X. Wrist rotation remains live; no position integration.
- Ball starts gently, then ramps after 5 active rally seconds to 1.57x starting pace at 45 s; CPU planned misses rise 5% to 50% by 45 s. Each point resets; paused/waiting time is excluded.

## Verified
- 60 s stress: COM5 199.66 Hz (1 missed), COM6 200.38 Hz (0 missed). Zero I2C errors/game overruns.
- Owner reports the live game plays well with no observed drift. Test duration and individual rotation directions were not recorded.
- 99 tests, live relay, keyboard and COM5 600-frame smoke checks pass.
- Earlier hardware capture: 200 Hz sensor, ~100 Hz USB, zero missed samples in the short bring-up check. COM20 was MicroPython USB; native USB is COM3. COM19 is Debug Probe.
- Recorded training cross-validation: 33/33 primary actions, THREE additional recovery triggers. Independent accuracy and motion-to-contact latency are unmeasured.

## Next steps / remaining
0. Native migration is implemented and installed. Check wrist directions, both serves and rally feel on COM5. See [results and decisions](plans/M1-P2-pico-processing.md). Device testing and build-tool installation are authorized.
1. Check both serves, a three-return rally, ramp behavior and unplug/replug. Confirm rotation signs and five-minute stability. Fresh gesture validation in the [P2 checklist](phases/M1-P2-hardware-bringup.md) remains deferred by the owner.
2. Measure latency and sustained sampling; two new players, ten balls each; verify handle fit and mounting security.
3. Only after P2 acceptance, start [P3 demo readiness](phases/M1-P3-demo-readiness.md): demo script, rehearsal, backup video and final packaging.

Preserve captures. Ordinary play needs no reflash. The earlier checkpoint documents the original PC-engine/MicroPython implementation.
