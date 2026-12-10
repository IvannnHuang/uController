# Motion Lab

> **Summary:** Record your own paddle motions before enabling live shots; wrist orientation stays visible.
> **Status:** software verified; physical recognition tuning pending. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Plan:** [recorded motion recognition](../plans/M1-P2-recorded-motion-recognition.md). **Next:** independent physical validation and recovery-trigger rejection.

## Edge-on recording on Pico W

Run `run_game.bat --train --edge-on --port COM5` to collect from the first paddle. Close Motion Lab before opening it on COM6 with the same command and a different port. Both use `logs/motion-training-edge-on`, so accepted trials accumulate across sessions and across paddles.

Calibrate while still. Hold the paddle head up in front of you, thin edge toward the screen and the intended hitting face (sensor +Z) to your left. Press R. The blade preview should appear edge-on, with its normal pointing left. Start and recover in this pose for each trial. This is the same physical grip orientation used by the existing edge-on recordings.

Select 1–4 for forehand, backhand, smash, and dink. Press Space, wait for GO, perform one stroke and recover to ready, then press Enter to accept. Collect at least eight training examples of each stroke. Use Tab and record at least two separate validation trials of each stroke. Include trials from both paddles.

Press B to build, V to evaluate, and A to save a passing profile to `logs/motion-training-edge-on/action-database.json`. To compile the edge-on firmware, use that profile and add `--edge-on` to the usual SDK build command. The separate dataset preserves the original face-forward recordings and lets the current firmware keep running during collection.

## Start and record

Run `run_demo.bat --train --port COM20` or `run_game.bat --port COM20`. The --train option opens Motion Lab; ordinary live play opens the court with the four-action practice database. Hold still through gyro calibration, then hold your comfortable ready pose with the paddle face toward the screen and press R. Press H before collecting if you use the left hand. The large paddle preview follows wrist rotation.

Select a stroke with 1-4: forehand, backhand, smash, or dink. Space begins a countdown. Keep still until GO, then perform one labeled motion and return to ready. Enter accepts the completed trial; Space excludes and retries; X excludes. Excluded or interrupted attempts stay on disk. Check that the count increases and the message says Saved.

For each stroke collect 8 training examples with gentle/moderate variation. Include full recovery in stroke recordings so validation can detect extra triggers. Labels describe your intended motion; the app does not infer recording labels.

Sample gaps, sensor clipping, missing motion and a moving lead-in prevent acceptance. Fix the displayed reason and retry. C recalibrates; R changes the ready pose. Both cancel pending recordings and disarm gameplay. No accelerometer position integration is used.

## Build, validate and play

B builds a profile using accepted training trials only. Tab selects validation. Record 2 new examples of every label without reusing the training trials. V evaluates the validation set and shows intended/predicted counts, false triggers and decision delay. Template scores are distances, not calibrated probabilities.

A explicitly activates a reviewed profile when each stroke achieves at least 80% accuracy and no trial produces an extra hit. With two validation examples per label, both must be correct. These small-sample checks do not establish general accuracy. Add varied physical trials when classes overlap, tune using training data and record fresh validation examples after repeated tuning.

T returns to the court; Enter starts the match. Prepare when prompted and complete the motion early enough for recognition and the short contact blend. On the installed image, unknown motions do not hit. On the timing-and-force build, recognition only labels the style; any swing near the ball hits, and timing grades it ([plan](../plans/M1-P2-timing-force-hits.md)). Wrist orientation remains live between strokes; assistance blends toward the shared face contact and back to your current wrist pose. Shot direction comes from stroke/timing profiles, not continuous angle aiming.

T reopens the lab. Keyboard demo remains available with `run_demo.bat`: 1-5 selects a stroke and Space swings.

## Files and restart

`logs/motion-training/trial-*.json` contains labels, split, acceptance, quality, session, ready pose, bias, handedness, axes, settings, raw samples and ready-frame sequences. `profile-*.json` and `validation-*.json` preserve build/results snapshots. Existing F2 CSV captures are kept separate. No attempt is deleted automatically.

The application loads versioned `data/motion-training/trial-*.json` first, then local `logs/motion-training` trials. Matching local trial IDs override seeds, including exclusions. This preserves the 33-example practice database on a clean checkout without changing original captures. Saved labeled counts reload on restart. Press B then V to rebuild/recheck the existing matching dataset, then A to activate. Different handedness or mounting needs matching recordings. Changing recognition settings allows rebuilding from raw trial data; incompatible saved profile files cannot be loaded. Physical mounting changes must be declared by recollecting the dataset; the IMU cannot identify a remount automatically.

## Four-action practice database
The owner selected forehand, backhand, smash and dink for live play. run_game.bat now builds and uses the accepted compatible recordings for these four actions automatically; calibration and R recenter are still required. Alternatively run `run_demo.bat --recorded-database --port COM20`. T opens Motion Lab; --train opens it at startup. The HUD marks this as practice with independent validation pending. Original recordings and their train/validation labels are unchanged.

The current database uses 33 recordings (9 forehand, 8 each backhand/smash/dink). A leave-one-recording-out check matched 28/33, rejected 5 as unknown and found one recovery trigger; no cross-action confusion occurred. See `logs/motion-training/action-database.json` and `database-check.json`. Include the full return to ready in validation trials to check for extra hits.

## Serving and detection feedback
The player serves first. Enter opens a stationary ball at paddle height; make a forehand or backhand whenever ready. A recognized fresh forehand or backhand guarantees contact after a short animation blend. The ball does not fall or require bounce timing while waiting. Other motions leave it waiting. Normal rallies still use bounce/timing rules. The HUD shows database action/example counts, active/inactive status and the latest match, unknown rejection or delayed-event rejection. All live game launches attempt to use the recorded database; --train opens collection directly.

## Forgiving settings
Recognition allows broader shape, speed and strength variation. Earlier settings were 400 ms early / 320 ms late with 180 ms completion grace and a 450 ms stale-event limit; the current settings below supersede them. Early gestures queue until the bounce; dead balls and expired rallies cannot be revived. More permissive matching can accept recovery motion, so watch the last-motion HUD during live trials.

Latest playability settings: ball flight is 30% slower (about 43% more flight time), with the same target and arc. Hit window is now 650 ms early / 500 ms late plus 250 ms completion grace for accepted delayed events. Events older than 650 ms are ignored. A second bounce still ends a rally.

Serving now accepts either a recognized forehand or backhand. For keyboard practice, select 1 or 2 and press Space. A failed short motion candidate no longer blocks the next sustained swing. The HUD explains unknown matches and names the nearest action. Latest training cross-validation: 33/33 primary motions matched, but three recovery windows triggered; verify with fresh play rather than treating this as independent accuracy.

## Rally progression
The comfortable 0.70 speed is now the starting level. After five active rally seconds, new flights gradually accelerate to a 1.10 scale at 45 seconds (1.57x the starting pace). CPU planned return misses rise from 5% to 45%. Each in-flight ball retains its gravity/speed level, and the HUD shows progression. Waiting to serve, pausing and disconnecting do not advance the ramp; each point resets it. Recognition and timing tolerances stay unchanged.
