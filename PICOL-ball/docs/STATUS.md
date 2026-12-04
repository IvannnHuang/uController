# Status

> **Summary:** Native Pico motion and game runtime installed on COM21. Sustained timing passes; physical play acceptance is next.
> **Updated:** 2026-12-03. **Session log:** [log/2026-12.md](log/2026-12.md).

## Current
- **Milestone:** [M1 playable demo](milestones/M1-game-demo.md).
- **Phase:** [M1-P2 hardware bring-up and tuning](phases/M1-P2-hardware-bringup.md), still in progress.
- **Checkpoint:** [2026-12-03 details](checkpoints/2026-12-03-M1-P2.md), local tag `checkpoint/m1-p2-2026-12-03`. No push.
- **Next chat:** copy [NEXT_CHAT.md](NEXT_CHAT.md).

## Ready to run
- `run_game.bat --port COM21`: native Pico game. Calibrate still, ready pose, R, Enter. Forehand or backhand serves. [Native build/run guide](ref/native-runtime.md).
- Four live actions use 33 embedded templates. T opens Motion Lab; new training requires a firmware rebuild. Keyboard demo remains available.
- Ready axes: +X down, +Y right, +Z toward viewer; hitting face -Z, head -X. Wrist rotation remains live; no position integration.
- Ball starts gently, then ramps after 5 active rally seconds to 1.57x starting pace at 45 s; CPU planned misses rise 5% to 45%. Each point resets; paused/waiting time is excluded.

## Verified
- Native 60-second synthetic recognition/autoplay stress held about 200.4 Hz with zero missed-sample, I2C-error and game-overrun counters. Live device rendering, command retries and raw recording checks pass.
- Owner reports the live game plays well with no observed drift. Test duration and individual rotation directions were not recorded.
- 87 synthetic unit tests pass; keyboard and live native 600-frame headless smoke checks pass.
- Earlier hardware capture: 200 Hz sensor, ~100 Hz USB, zero missed samples in the short bring-up check. COM20 was MicroPython USB; native USB is COM21. COM19 is Debug Probe.
- Recorded training cross-validation: 33/33 primary actions, THREE additional recovery triggers. Independent accuracy and motion-to-contact latency are unmeasured.

## Next steps / remaining
0. Native migration is implemented and installed. Check wrist directions, both serves and rally feel on COM21. See [results and decisions](plans/M1-P2-pico-processing.md). Device testing and build-tool installation are authorized.
1. Check both serves, a three-return rally, ramp behavior and unplug/replug. Confirm rotation signs and five-minute stability. Fresh gesture validation in the [P2 checklist](phases/M1-P2-hardware-bringup.md) remains deferred by the owner.
2. Measure latency and sustained sampling; two new players, ten balls each; verify handle fit and mounting security.
3. Only after P2 acceptance, start [P3 demo readiness](phases/M1-P3-demo-readiness.md): demo script, rehearsal, backup video and final packaging.

Preserve captures. Ordinary play needs no reflash. The earlier checkpoint documents the original PC-engine/MicroPython implementation.
