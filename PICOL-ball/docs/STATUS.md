# Status

> **Summary:** Software and four-action dataset checkpointed; physical paddle acceptance is next.
> **Updated:** 2026-12-03. **Session log:** [log/2026-12.md](log/2026-12.md).

## Current
- **Milestone:** [M1 playable demo](milestones/M1-game-demo.md).
- **Phase:** [M1-P2 hardware bring-up and tuning](phases/M1-P2-hardware-bringup.md), still in progress.
- **Checkpoint:** [2026-12-03 details](checkpoints/2026-12-03-M1-P2.md), local tag `checkpoint/m1-p2-2026-12-03`. No push.
- **Next chat:** copy [NEXT_CHAT.md](NEXT_CHAT.md).

## Ready to run
- `run_game.bat --port COM20`: calibrate still, ready pose, R, Enter. Stationary serve accepts forehand or backhand.
- Four live actions: forehand/backhand/smash/dink. Versioned seed data: 33 accepted trials under data/motion-training; local logs override matching IDs.
- Ready axes: +X down, +Y right, +Z toward viewer; hitting face -Z, head -X. Wrist rotation remains live; no position integration.
- Ball starts gently, then ramps after 5 active rally seconds to 1.57x starting pace at 45 s; CPU planned misses rise 5% to 45%. Each point resets; paused/waiting time is excluded.

## Verified
- 79 synthetic unit tests, 600-frame headless smoke, docs and whitespace checks at checkpoint.
- Earlier hardware capture: 200 Hz sensor, ~100 Hz USB, zero missed samples in the short bring-up check. COM20 is Pico USB; COM19 is Debug Probe.
- Recorded training cross-validation: 33/33 primary actions, THREE additional recovery triggers. Independent accuracy and motion-to-contact latency are unmeasured.

## Next steps / remaining
1. Follow the [P2 physical checklist](phases/M1-P2-hardware-bringup.md): rotation/stability, fresh validation and recovery rejection, both serves/three-return rally, ramp behavior and unplug/replug.
2. Measure latency and sustained sampling; two new players, ten balls each; verify handle fit and mounting security.
3. Only after P2 acceptance, start [P3 demo readiness](phases/M1-P3-demo-readiness.md): demo script, rehearsal, backup video and final packaging.

Avoid adding features before these checks. Preserve existing captures; no reflash needed for ordinary play. Detailed settings and commands are in the checkpoint and next-chat prompt.
