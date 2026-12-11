# M1-P2 Hardware bring-up and tuning

> **Summary:** Hardware and gameplay implementation checkpointed; physical acceptance remains open.
> **Status:** in progress (software checkpoint ready). **Parent:** [M1](../milestones/M1-game-demo.md).
> **Next:** Play-test the installed image (`logs/sdk-build-doubles-host`): [timing-and-force hits](../plans/M1-P2-timing-force-hits.md), [out shots and net play](../plans/M1-P2-out-shots-net-play.md), [deep smashes and pace](../plans/M1-P2-smash-depth-pace.md). Also [2v2 and two balls](../plans/M1-P2-doubles-two-balls.md).

## December 4 two-player checkpoint

Both RP2040 paddles run the shared firmware. Solo and split-screen play, serve drop, shot direction and timing grades are implemented. See the [benchmark and current tuning](../checkpoints/2026-12-04-two-player.md). Physical rally, latency and stability checks remain open.

## Results at 2026-12-03 checkpoint
- Pico USB COM20 streams fresh IMU data; GP0/GP1 firmware previously verified at 200 Hz with zero missed samples in the short bring-up capture.
- Four-action database uses 33 accepted owner recordings, now versioned under data/motion-training. Latest training cross-validation: 33/33 primary motions, three recovery triggers. Independent accuracy is unmeasured.
- Full-pose recenter, natural wrist orientation, assisted face contact, stationary forehand/backhand serves, forgiving timing and active-rally difficulty ramp are implemented.
- 79 synthetic tests plus headless smoke are the checkpoint checks; physical latency, sustained play and new-player acceptance still need measurement.

## Physical play feedback
- Native SDK runtime now owns fusion, inference and game state. A 60-second synthetic stress run held about 200.4 Hz with zero missed-sample, I2C-error and game-overrun counters. Native physical play and latency remain unverified.
- 2026-12-03: Owner reports the game plays well with no observed drift. Record individual rotation signs and duration during a timed five-minute session without recentering.

## Completed implementation
- [x] T1 Firmware bring-up on I2C0 GP0/GP1 and USB COM20.
- [x] T2 Owner-provided axes mapped: +X down, +Y right, +Z toward viewer; hitting face -Z, head -X. Signed rotations and recenter tested in software.
- [x] T3 Collect/use forehand (9), backhand (8), smash (8), dink (8) training examples; snapshot dataset for clean checkout.
- [x] T4 Implement recorded motion matching, unknown rejection, recording GUI and practice activation; tune timing/ball speed and CPU progression.

## Remaining physical acceptance
1. Fresh test set: in Motion Lab (T), select the validation split (Tab). Record at least 10 accepted trials each of forehand, backhand, smash and dink (keys 1–4). Start each attempt with Space and accept with Enter. Include the full return to ready in stroke trials. Press V to save the evaluation and record confusion, unknowns and false hits.
2. Verify both stationary serve gestures, then hold at least three returns. Play for five minutes without recentering and record rotation signs and any drift. Try a long rally: heat starts after 5 s, caps at 45 s, resets each point. Check ball/face alignment and pause behavior.
3. Unplug/replug during a rally and during recording. Confirm pause, safe recenter/recovery and no stale shot or incomplete accepted trial.
4. Measure recognition-to-contact latency and gyro/stream timing during sustained motion. The original <50 ms target is unproven; current causal windows and contact blend add delay. Record measured limits honestly rather than declaring this target met.
5. Two new players, ten balls each: record returns, recognition failures and whether each reaches a three-return rally. Check printed handle fit and secure mounting.

P2 is complete only after the physical results satisfy the milestone or the owner explicitly revises the criteria. Then add 3-5 result lines here, mark its milestone row done and switch STATUS to P3. No need to reflash firmware for these checks.

## References
- [Checkpoint and exact settings](../checkpoints/2026-12-03-M1-P2.md)
- [Motion Lab](../ref/motion-training.md), [hardware](../ref/hardware.md), [rally ramp](../plans/M1-P2-rally-difficulty.md)
- [Preserved earlier phase notes](../log/2026-12-03-M1-P2-progress.md)
