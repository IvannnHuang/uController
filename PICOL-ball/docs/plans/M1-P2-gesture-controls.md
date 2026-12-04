# M1-P2 Gesture-based paddle controls

> **Summary:** Recognize forehand, backhand, smash, dink, and slice gestures and animate an assisted stroke at the ball.
> **Status:** approved and implemented; physical tuning pending. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Implement the approved gesture controller, then collect labeled physical swings for tuning.

## Control model

The player controls stroke choice, timing, and strength through short motion gestures. The game positions the paddle and animates preparation, contact, and follow-through using the recognized stroke. Each animation meets the incoming ball at the shared contact point. Calibration establishes gyro bias and a comfortable ready pose. Motion is interpreted relative to that pose and the known sensor mounting.

## Recognition

- Reuse the USB v2 stream, timing conversion, and on-board swing events. Keep a bounded recent window of gyro and accelerometer samples and relative orientation changes.
- Extract stroke duration, peak angular rate, dominant signed rotation, acceleration change, and the order of motion segments. Use relative change to make classification tolerant of different starting holds. Gravity direction may help distinguish downward and horizontal motion.
- Forehand and backhand use opposite lateral stroke patterns with a handedness setting. Begin with right-handed defaults and expose left-handed selection in the calibration controls.
- Smash uses a clear downward stroke with sufficient intensity. Dink uses a short, gentle forward/upward stroke. Slice uses a cutting pattern with a different rotation/acceleration sequence from a drive.
- The existing Pico threshold is 250 dps, which may exclude gentle dinks. Detect gentle candidates on the PC from the existing sample stream, merge them with Pico events by stroke time, and produce one action per stroke.
- Reject isolated spikes and sustained idle motion. Apply cooldown and preparation/recovery rules to reduce backswing retriggers. Label ambiguous valid strokes as a neutral return, and show the recognized type and strength for feedback.
- Start with transparent configurable rules in desktop/config.py. Labeled user swings will establish practical thresholds and distinguish patterns that overlap for this mounting. Classification accuracy remains a measured outcome.

## Shots and animation

| Gesture | Game response |
|---|---|
| Forehand | Assisted lateral drive with a forehand follow-through |
| Backhand | Assisted drive with a backhand follow-through |
| Smash | Stronger, flatter return when contact height permits |
| Dink | Gentle short return with a forgiving arc |
| Slice | Slower cutting return with a distinct arc and follow-through |
| Neutral return | Safe moderate return for a valid ambiguous gesture |

Use the existing trajectory solver with stroke-specific depth, arc, power limits, and timing effects. Handle low-contact smash attempts with a safe drive response. Slice initially uses a tuned trajectory and animation; the physics model continues to use gravity and bounce without a spin state. Keep all generated trajectories and previews consistent with the launch solver.

Use timing for bounded left/right placement and stroke strength for depth. Start with center-biased targets. Display the planned direction and the recognized stroke. For each accepted stroke, animate toward the actual intercept and begin ball flight at face contact. Blend back to a ready pose after the stroke.

## Interface and verification

- Replace continuous aim instructions with a short gesture guide, detected stroke, strength, and timing feedback. Keep Start, Pause, Reset, and Calibrate controls.
- Add keyboard shortcuts for all five stroke types in the demo so each shot and animation can be tested independently of the IMU. Keep live selection through run_demo.bat --live --port COM20.
- Remove obsolete continuous live-pose rendering and aim processing from the default gameplay path. Preserve raw recording and diagnostics for tuning.
- Check classification with synthetic motion sequences, deduplication, low-intensity dinks, ambiguous strokes, backswing suppression, stale input, and reconnect. Check every stroke through contact and first bounce.
- Run the unit suite, demo smoke, and docs check. Inspect every stroke animation at contact. Record a small labeled set of each physical gesture with the owner, measure confusion between classes, and tune before claiming reliable recognition.

## Implementation scope

The initial implementation uses the installed Pico firmware and current dependencies. Firmware threshold changes can be considered after the labeled trials. Update the active milestone goal from continuous face-angle steering to gesture selection, timing, and power when the owner approves this plan.

## Results, 2026-12-03
- Owner approved implementation. Added calibrated-frame gyro windows, signed rotation totals, peak duration and acceleration-change heuristics, cooldown/quiet rearm, PC gentle detection and Pico event deduplication.
- Five keyboard-selectable strokes and neutral fallback drive assisted animation and shared ballistic profiles. Low smashes become drives; dink serves clear the kitchen. Slice has no spin physics.
- 52 synthetic unit tests and 600-frame smoke pass; screenshot inspected. No firmware or dependency changes in this feature.
- Physical classification accuracy and latency remain unmeasured. These initial rules use net rotation and acceleration change; richer segment-order recognition is deferred until labeled data shows it is needed. Record each stroke separately with F2, including preparation and recovery, before tuning thresholds.
