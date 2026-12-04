# M1-P2 Recorded motion recognition

> **Summary:** Collect labeled IMU motion examples, validate recognition, then use recognized strokes to control the game.
> **Status:** approved; software implemented, physical collection pending. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Collect and verify saved labeled trials in Motion Lab, then validate and activate a profile.

## Change requested

Replace threshold-only stroke labels and the neutral-hit fallback with recognition based on the owner's recorded examples. Existing Pico peak events may mark candidate motion, but cannot directly trigger a hit. Unknown or ambiguous motion produces no game action. No learned profile means live gameplay waits for collection and validation; keyboard practice stays available.

## Guided collection

Add a training screen using the existing pygame application and USB reader. Pause the match during recording. Show connection, calibration, selected label, countdown, recording progress, sample quality and saved-example counts. Let the owner select a label, press Space to record one repetition, review it, and accept or retry. Keep each attempt in a separate uniquely named file under logs/motion-training/; rejected attempts remain marked excluded rather than deleted.

Collect forehand, backhand, smash, dink and slice, plus negative examples: idle, preparation/backswings, return to ready and unrelated movement. Initially request eight training repetitions and two separately recorded validation repetitions per stroke, plus negative examples. Include gentle and moderate variations. Each trial includes a short quiet lead-in, one motion and recovery. Reject interrupted, stale, clipped or insufficient recordings with a visible reason. The user supplies the physical motion and its label; automatic labels are never treated as ground truth.

Store raw timestamps, accelerometer and gyro values, bias, ready-frame orientation, mounting axes, handedness, label, session ID and inclusion/split metadata. Preserve the existing F2 raw recorder. New recordings are explicitly authorized for this task; do not silently import older unlabeled captures.

## Recognition and validation

Build a small local template profile from accepted training examples using existing Python dependencies. Compare bounded, resampled gyro and acceleration sequences in a calibrated ready frame with time-alignment tolerant matching. Retain amplitude/duration features separately so different-speed examples can match without making idle or weak noise look like a stroke. Never integrate acceleration into position.

Use common segmentation and preprocessing for training and live inputs, including lead-in and recovery handling. Candidate thresholds only locate motion; the template match determines the label. Require both a maximum match distance and a margin over competing classes. Negative matches and ambiguous candidates emit no action. Configure thresholds and window sizes in desktop/config.py, choose them from training data and keep validation recordings separate.

Provide a recognition-only screen showing intended versus predicted labels, unknown results, match distances, confusion counts, false triggers and decision delay. Test held-out strokes and continuous preparation/recovery sequences before enabling the profile for play. Display actual measured results; do not claim general accuracy from training matches. Allow the owner to explicitly activate a reviewed profile. Version and validate profile metadata; require recollection or confirmation when handedness or mounting changes.

## Live orientation and natural motion

Keep the fused, recentered IMU orientation visible during ready, preparation and recovery. Preserve the confirmed mounting axes and corrected display direction. Use light time-based smoothing for jitter, with gravity correction paused during rapid motion. Rotation is measured; paddle position remains assisted and is never inferred by integrating acceleration.

A recorded-motion match authorizes a shot. Orientation alone and unknown motions cannot hit the ball. Use the recognized stroke profile for the shot trajectory initially; live wrist rotation supplies natural visual feedback without silently restoring continuous angle-based aiming.

During an accepted stroke, blend from the current live pose toward a contact pose compatible with the recognized shot. Use the same face normal, head direction and grip-pivot transform for rendering and collision placement, so the ball leaves the visible paddle face. Bound the assistance interval and blend back to the latest live orientation after contact without snapping. Preserve grip-bottom rotation and court clearance.

Keep recording and recognition feedback visible while showing live orientation. Calibration and recentering must clear pending motion windows and restart any blend safely. Freeze or mark orientation unavailable on stale/disconnected input instead of treating old samples as new movement.

Add tests for signed rotation, grip pivot, smooth transitions, visible face/contact agreement, no hits from orientation alone, and interruption during a blend. Physically check face-up/head-up poses and slow wrist rotations before recorded stroke trials; verify that rapid movements remain responsive.

## Game integration

Emit one stroke event per accepted motion, with peak time, decision time and confidence metadata. Keep one shared recognizer for streamed samples and Pico-assisted candidates to prevent duplicate hits. Remove the neutral fallback from live gameplay. Keep existing stroke shot profiles, assisted animation and contact solver.

Sequence matching adds delay: measure it explicitly and preserve peak time separately from decision time. Integrate the timing policy with the existing hit window and contact scheduling; never revive stale events, rewind a launched ball or teleport contact to compensate. Choose a bounded recognition window that can decide before contact; show the player an earlier preparation cue if needed. Validate end-to-end timing with real trials before marking this complete.

## Verification and scope

Synthetic tests cover storage, labels, accepted/excluded examples, split isolation, template matching under speed variation, negative/unknown rejection, duplicate/recovery suppression, malformed profiles, missing profile and USB interruption. Test each recognized stroke through contact and ball flight, and confirm unknown motion leaves the ball untouched. Run the light suite, 600-frame smoke and docs checker; inspect recording and recognition screens.

Then collect the actual labeled set with the owner, report held-out recognition and false-trigger results, tune with training data, and play a three-return rally. Software implementation can be finished before physical collection; data-dependent recognition validation cannot. Update active docs and PROMPT_LOG.md at each stage. No firmware changes, pin changes, new dependencies or deletion of recorded captures are planned.

## Implementation results, 2026-12-03
- Added Motion Lab (T / --train), countdown, quality checks, human accept/exclude, unique raw trial files, separate train/validation splits and restored saved counts. Each stroke requests 8 training + 2 validation trials; each negative label requests 4 + 2.
- B builds templates from training trials only. V reports held-out confusion, extra/negative triggers and decision delay. A requires at least 80% accuracy for every stroke and zero extra/negative triggers. Profiles never activate automatically; saved trials can rebuild a profile on restart.
- Matching uses ready-frame gyro/acceleration sequences, 20 resampled points, bounded time alignment and amplitude/duration penalties. A causal window ends at the peak drop or 130 ms after motion onset; all preprocessing is shared with recorded trials. Pico peaks cannot independently fire.
- Live rotation remains visible with a grip-bottom pivot and smooth contact/recovery blending. Late or unknown motions cannot revive past contacts. The court provides an earlier preparation cue.
- 62 synthetic unit tests pass; 600-frame demo smoke passed. Training UI inspected, live COM20 stream verified fresh with hits disabled. Two physical forehand attempt files were subsequently verified; the quality-valid attempt is pending acceptance. Recognition accuracy remains unmeasured. Corrected calibration completion being mislabeled as a data gap.

## Owner scope update: four-action database, 2026-12-03
The owner requested using the first four recorded actions now. Forehand/backhand/smash/dink are the supported live set; slice and negative recordings are optional additions. This supersedes the requirement to collect all labels before practice activation. run_game.bat uses --recorded-database, builds only from accepted compatible training trials and enables practice after calibration/recenter. Unknown rejection remains. Independent validation is optional for practice and is explicitly shown as pending; the strict A activation path remains available for validation. Current database: 33 trials (9/8/8/8). Leave-one-recording-out checks: 28/33 correct, 5 unknown, no cross-action errors, one additional recovery trigger. This is training-set cross-validation, not an independent accuracy estimate.

## Player serve correction, 2026-12-03
Owner requested a stationary ball and guaranteed contact after a recognized forehand. Player serves now wait at paddle height without gravity or a hit window, then blend into contact and launch exactly once. Fresh forehand detection remains required; unknown/wrong strokes cannot serve. Player serves first. All live game entry points load the four-action database when available, and the HUD shows template count, activation and latest recognition. 64 synthetic tests and smoke pass; replaying the nine saved forehands yielded nine matches and nine serves (training replay, not fresh-motion accuracy).

## Forgiving detection and timing, 2026-12-03
Owner requested broader motion matching and delay tolerance. Lowered motion onset to 65 dps, widened template alignment, reduced speed/duration penalties, increased distance tolerance and reduced the class margin while retaining unknown rejection. Recovery cooldown is 400 ms. Hit peaks may be 400 ms early / 320 ms late; accepted delayed events get a bounded additional 180 ms to finish contact, and event age is capped at 450 ms. Early candidates can queue before the first bounce, but actual contact still requires it. No rewind after a second bounce or expired point. 67 synthetic tests and smoke pass. Rebuilt the 33-example database: training cross-validation 30/33 correct, 3 unknown, no cross-action errors; 2 extra recovery-window triggers (previously 1). Physical false-trigger rate remains unmeasured.

## Slower flight and wider timing, 2026-12-03
Owner requested more reaction time. Ball speed scale is now 0.70: the shared ballistic gravity is scaled by its square so solved launch velocities are 30% lower while arcs/targets stay unchanged. Flight duration increases approximately 43%. Both sides, bounce physics, previews and contact prediction use the same model; prediction horizon increased to six seconds. Hit peaks can be 650 ms early / 500 ms late, accepted completion grace is 250 ms, stale-event cap 650 ms and spatial assistance is slightly wider. No second-bounce or expired-point revival. 69 tests pass, including unchanged arc/landing and actual contact versus prediction.

## Detection retry and backhand serve, 2026-12-03
Owner reported continued recognition difficulty and requested backhand serving. Both forehand and backhand now authorize a stationary serve using their own stroke profiles. Found two recorded dinks narrowly failing the class-margin gate and a smash lost after a short rejected candidate. Reduced the margin to 0.015, raised minimum distance tolerance to 0.24 and reduced strength penalty to 0.05. Short failed candidates can retry immediately; successful candidates retain recovery suppression. Unknown HUD reports mismatch/tie and nearest action. Rebuilt database: leave-one-recording-out 33/33 correct primary motions, three recovery-window hits. Independent validation remains pending. 71 tests and smoke pass.
