# Prompt Log â€” PICOL-ball (ECE5730 final project)

## Rally difficulty implementation, 2026-12-03

**Prompt:** Owner approved the active-rally speed increase and rising CPU miss probability plan.

**Summary:** Added a five-second warmup and a 45-second capped ramp from 0.70 to 1.10 speed and 5% to 45% planned CPU misses. Active flight time only; resets each point. Each ball keeps launch gravity, and solvers/previews/prediction share it. CPU miss draw occurs once per player return, using existing missed-reach animation and normal scoring. Removed the superseded speed-based miss term and added rally heat/speed/CPU chance HUD.

**Files:** desktop/config.py, game/physics.py, game/shots.py, game/match.py, render.py, tests/test_difficulty.py, README, status/phase/plan/reference/session docs.

**Tests:** 78 unit tests and 600-frame smoke passed, including existing 120-second autoplay and new ramp, pause/reset, per-flight immutability, all four stroke arcs/landings, prediction, seeded CPU chance and missed-return scoring checks. Starting and maximum HUD screenshots inspected. No physical rally test claimed; no firmware, dependencies or recorded captures changed.


## Rally difficulty proposal, 2026-12-03

**Prompt:** Increase ball speed over time and make the CPU more likely to miss later so surviving rallies can win.

**Summary:** Reviewed the current fixed shared gravity and speed-based CPU miss term. Proposed a per-rally active-time ramp from 0.70 to 1.10 speed and 5% to 45% planned CPU miss probability, with a five-second warmup and 45-second cap. New flight speeds need per-ball gravity to keep solver, preview and prediction consistent. Waiting/paused time is excluded; each point resets the ramp.

**Files:** docs/plans/M1-P2-rally-difficulty.md, PROMPT_LOG.md.

**Tests:** Proposal only; all 71 existing tests passed and docs_check reported zero problems. Implementation awaits owner approval under AGENTS.md.


## Backhand serve and detection retries, 2026-12-03

**Prompt:** Swing detection remains difficult; add backhand as a serving option.

**Summary:** Enabled both recognized forehand and backhand serves with their own stroke profiles. Recording analysis found two dinks rejected by narrow class margins and a smash with no usable window. Short rejected candidates now release the detector for the next motion instead of consuming its recovery period. Reduced close-match/strength penalties and increased minimum shape tolerance. Unknown HUD includes rejection reason and nearest label; database rebuilt from unchanged accepted recordings.

**Files:** desktop/config.py, motion.py, sources.py, game/match.py, render.py; contact/motion tests; README and active docs. Generated backhand-serve-check.json.

**Tests:** 71 synthetic tests and 600-frame smoke pass. Regression checks cover failed-spike retry, single backhand serve, preserved negative/identical-tie rejection. Recorded-data analysis initially hit an empty segment list, revealing the missed smash window; analysis then handled absent windows explicitly. Updated leave-one-recording-out result: 33/33 primary actions recognized, three additional recovery-window hits. Not independent validation.


## Slower ball and wider hit timing, 2026-12-03

**Prompt:** Make hit timing even more forgiving and reduce ball travel speed for more reaction time.

**Summary:** Added a 0.70 ball-speed scale via shared arcade gravity, preserving solved arcs and targets with approximately 43% longer flight time. Physics, previews and intercept prediction stay consistent; extended prediction horizon. Expanded timing to 650 ms early / 500 ms late, 250 ms bounded completion grace and 650 ms event age; slightly increased contact assistance. Stationary forehand serve and no revival of expired rallies remain.

**Files:** desktop/config.py, desktop/game/physics.py, tests/test_contact.py, active status/plan/reference/session docs.

**Tests:** 69 tests pass, including wider-window contact and comparing slower launch velocities/arcs, reaction time and simulated contact against prediction. 600-frame smoke and docs validation also passed. No recorded IMU data changed.


## Forgiving motion and hit timing, 2026-12-03

**Prompt:** Detect swings with more variation from recordings and make hit timing more forgiving of delays.

**Summary:** Relaxed motion onset, template time alignment/distance and amplitude/duration penalties, retained unknown rejection and lengthened recovery cooldown. Expanded peak-time window to -400/+320 ms, allowed 180 ms bounded completion grace and 450 ms event age. Early gestures queue until the bounce; actual contacts remain after one bounce and before the point expires. Added a small assisted contact margin and rebuilt the four-action database without changing raw recordings.

**Files:** desktop/config.py, desktop/game/match.py, tests/test_contact.py, tests/test_motion.py, status/reference/plan/session docs; generated database and forgiving-database-check.json.

**Tests:** 67 synthetic tests and 600-frame smoke pass, including slower/rotated/55%-strength patterns, unknown rejection, early queueing, delayed late completion, expiry and single-hit behavior. Training-set leave-one-recording-out results: 30/33 correct versus 28 previously; 3 unknown, no cross-action mistakes, 2 recovery-window hits versus 1 previously. This is not independent accuracy or false-trigger validation.


## Stationary forehand serve and database visibility, 2026-12-03

**Prompt:** Make serving a guaranteed hit from a stationary ball after a forehand detection; check whether the four-action database actually drives play.

**Summary:** Player now serves first from a stationary ball at paddle height. Fresh recognized forehands queue a short contact blend and guaranteed launch, without bounce/timing/reach failure; wrong or stale strokes leave the ball waiting. Removed the obsolete player drop/re-drop flow. Live launches now load the available four-action database consistently, including launches outside run_game.bat. Added template/action counts, activation status and last detection feedback.

**Files:** desktop/game/match.py, app.py, sources.py, render.py; tests/test_contact.py and test_game.py; README and active status/plan/reference/log.

**Tests:** 64 synthetic tests and 600-frame smoke pass. Explicitly requested database-path check: saved profile has 33 templates for four actions; replay of all 9 saved forehands matched and served 9/9. This is training replay, not independent recognition accuracy. Physical serve check remains pending.


## Four-action database, 2026-12-03

**Prompt:** Use recordings of the first four actions as the action detection database.

**Summary:** Built from 33 accepted current-axis trials: 9 forehands and 8 each backhand/smash/dink. Configurable subset profiles and owner-requested practice activation no longer require slice or negative recordings. run_game.bat builds the database and enables it after calibration/recenter. Unknown rejection remains; independent validation is marked pending. Original captures were read with explicit owner authorization and were not modified.

**Files:** desktop motion/training/config/app/render, run_game.bat, tests/test_motion.py, README and active docs; generated action-database.json and database-check.json under logs/motion-training.

**Tests:** 62 synthetic tests and 600-frame smoke pass. Leave-one-recording-out analysis matched 28/33, rejected 5, confused zero action pairs, and produced one recovery-window trigger. This is training cross-validation, not independent validation.


## Ready-pose axis correction, 2026-12-03

**Prompt:** Head up and hitting face toward screen: sensor X down, Y right, Z out of screen; fix recenter accordingly.

**Summary:** Corrected the hitting normal to -Z and retained -X head. Recenter now establishes a full orthonormal ready frame with +Y sensor pointing screen-right, zeroing tilt and roll as well as yaw. Removed the obsolete global inverse display, unused forward-swing filter and automatic yaw pull. Invalid recenter disarms input. Old-map trial files remain unchanged and excluded from corrected-map training counts.

**Files:** desktop/config.py, paddle.py, sources.py, training.py, tests/test_input.py, tests/test_contact.py, hardware reference, status/phase/session log.

**Tests:** 61 unit tests and 600-frame demo smoke pass. An editing script initially stopped before updating obsolete inverse/forward-filter tests; corrected the test edit, added signed-axis/full-pose regressions, and reran successfully. Physical wrist direction check remains for the owner. No firmware, pins or ranges changed.


## Recorded motion implementation, 2026-12-03

**Prompt:** Approved labeled IMU collection, example-based recognition and retained live orientation for natural paddle motion.

**Summary:** Implemented guided recordings and quality checks; accepted/excluded trials persist uniquely with raw samples and metadata. Added training-only template fitting, held-out evaluation, explicit profile activation and unknown-motion rejection. Live wrist pose blends into shared face contact and back. Removed live threshold labels and Pico-event hit bypass. Corrected calibration completion being mislabeled as a USB data gap.

**Files:** `desktop/motion.py`, `desktop/training.py`, `desktop/gestures.py`, sources/app/render/paddle/config/match, tests/test_motion.py and updated input/gesture tests, run_demo.bat, README, active docs and Motion Lab reference.

**Tests:** 62 synthetic unit tests pass. The initial storage tests exposed that finish() needed to explicitly clear acceptance on pending trials; fixed and verified. 600-frame headless demo passed. Training UI visually inspected; COM20 delivered fresh data with live hits disabled before profile activation. No firmware/dependency changes. Two physical forehand attempts subsequently appeared: one rejected for moving during the quiet lead-in; one quality-valid with 249 samples and two motion windows, pending explicit acceptance. No trained recognition accuracy is claimed. The updated calibration-completion message takes effect on the next launch; the current review screen was left open to preserve the recording workflow.


## Orientation retained in recorded-motion plan, 2026-12-03

**Prompt:** Keep paddle orientation tracking to make the user's motion look natural.

**Summary:** Extended the pending recorded-motion plan with live fused orientation, grip-bottom rotation, short contact assistance and smooth return to the latest live pose. Recorded-motion recognition still authorizes hits; orientation alone cannot trigger a shot. Added transition, collision and stale-input checks to the plan.

**Files:** `docs/plans/M1-P2-recorded-motion-recognition.md`, `PROMPT_LOG.md`.

**Tests:** Documentation-only revision; no application code changed. All 52 unit tests passed; docs_check reported 0 problems.


## Recorded motion recognition proposal, 2026-12-03

**Prompt:** Collect a set of real IMU motions first, then recognize those motions to control the simulation.

**Summary:** Inspected the existing threshold classifier and unlabeled CSV recorder. Prepared a guided labeled recording, template recognition, held-out validation and confidence-gated gameplay plan. Unknown motions will not hit the ball. Physical collection requires owner-performed motions after the recording interface is implemented.

**Files:** `docs/plans/M1-P2-recorded-motion-recognition.md`, `PROMPT_LOG.md`.

**Tests:** Documentation-only proposal: all 52 unit tests passed; docs_check reported 0 problems. Code implementation awaits approval under AGENTS.md.


## Gesture controls implementation, 2026-12-03

**Prompt:** Owner approved replacing absolute paddle motion with Wii Sports-style forehand/backhand/smash/dink/slice gestures.

**Summary:** Implemented bounded calibrated-frame motion classification, gentle candidates, deduplication and recovery gates. Gameplay uses assisted strokes with shared contact/trajectory solving; keyboard 1-5 selects strokes and H switches handedness. Physical classification accuracy remains unmeasured; richer sequence features await labeled data.

**Files:** desktop gestures, sources, paddle, config, app, render and game modules; run_demo.bat; tests/test_gestures.py and test_input.py; README, active plan/status/phase/milestone and session log.

**Tests:** 52 unit tests and 600-frame headless smoke passed. Initial runs exposed an old peak-only test requiring motion history and a test import relying on a removed source side effect; both updated. Screenshot inspected. No firmware copied and no dependencies installed.


## Gesture controls proposal, 2026-12-03

**Prompt:** Replace continuous paddle pose control with recognition of forehand, backhand, smash, dink, and slice gestures.

**Summary:** Reviewed the on-board peak detector and live sample path. Proposed relative-motion classification, an additional gentle-stroke candidate detector for dinks, event deduplication, stroke profiles, assisted animations, and labeled physical tuning. The existing 250 dps trigger could omit gentle dinks.

**Files:** `docs/plans/M1-P2-gesture-controls.md`, `PROMPT_LOG.md`.

**Tests:** Existing 46 tests and documentation validation passed. Gesture recognition is awaiting plan approval and implementation.

## Grip pivot and input response, 2026-12-03

**Prompt:** Rotate from the bottom of the grip, increase the useful hit arc, and fix the apparent one-third-second IMU animation delay.

**Summary:** Added a shared grip-pivot transform for face rendering and contact placement. Hit reach now uses the face dimensions in its local plane. Removed the 350 ms frozen post-hit display pose and reduced orientation filtering from 45 ms to 12 ms. Adjusted camera framing for the larger arc.

**Files:** `desktop/config.py`, `desktop/paddle.py`, `desktop/render.py`, `desktop/game/match.py`, `tests/test_contact.py`, hardware reference, playability plan, status, and this log.

**Tests:** 46 unit tests passed. The first geometry run found low-pose clipping with the larger arc, corrected by reframing the camera. COM20 delivered 396 observed samples in four seconds with 10 ms median and 16 ms maximum arrival spacing, and zero missed Pico samples. Physical motion-to-screen latency remains unmeasured.

## Playability redesign proposal, 2026-12-03

**Prompt:** Move the court upward to leave bottom space, soften IMU-driven hits, and redesign graphics and interaction. Resume the interrupted task.

**Summary:** Recorded measured camera clipping and minimum-power flight behavior in a concrete redesign plan. Proposed camera framing, gentler shot power, aim smoothing, a clearer HUD, and clickable controls for owner approval under AGENTS.md.

**Files:** `docs/plans/M1-P2-playability-redesign.md`, `PROMPT_LOG.md`.

**Test status:** All 39 unit tests and the docs check passed. Implementation awaits plan approval.

## Reconstruct contact and hitting animation, 2026-12-03

**Prompt:** The ball path and hitting animation do not match the paddle location. Reconstruct the simulation for more natural motion.

**Summary:** Confirmed independent paddle projection fitting, immediate hit-position snapping, and a display/shot orientation mismatch. Expanded the pending redesign plan with shared world-space contact, synchronized approach and recovery, consistent orientation, and contact-frame checks.

**Files:** `docs/plans/M1-P2-playability-redesign.md`, `PROMPT_LOG.md`.

**Test status:** All 39 unit tests and the docs check passed. Reconstruction awaits approval of the expanded plan.

Each entry records the date, the prompt, a summary of the answer, files changed and test status.
AI assistants: Claude Code (Claude Opus 5.5) as main assistant; OpenAI GPT via Codex CLI for read-only design consult and code review.
Earlier AI-assisted work (2026-11-12 to 2026-12-02, M0 prototype and handle CAD) is recorded in `docs/archive/2026-11-imu-prototype/project_log.md`.

---

## 1. Reorganize the project, fix the simulation and paddle recognition
**Date:** 2026-12-02

**Prompt (summary):**
> Analyze the code and files and organize the project like my personal projects (no Chinese in the repo). Update the code to be better organized, rewrite if needed. The simulation isn't working as expected and paddle movement isn't recognized properly. Consult Claude and GPT on the setup, implementation and plan; major changes are allowed, but not a full rewrite. One week until the final demo.

**Answer:**
- Diagnosis: there was no game yet (the "simulation" only fed synthetic IMU data to a 3D paddle viewer), and paddle position came from double-integrating accelerometer data, which drifts by metres within seconds (rest reads 0.84-0.85 g). 50 Hz sampling also gave only 4-7 samples per swing.
- Design consult: Claude proposed options; GPT reviewed them independently. The owner chose pygame (GPT's suggestion over Claude's three.js), Pico-side 200 Hz sampling + swing detection in MicroPython with PC-side fusion, and a paddle that auto-aligns with the ball (no position tracking).
- Implementation:
  - Firmware rewritten (`firmware/main.py`, `firmware/swing.py`): DATA_RDY-paced 200 Hz, I2C 400 kHz, on-board swing detector, protocol v2 with stats.
  - Desktop rewritten as a game (`desktop/`): fusion with a swing gate, paddle aim model with a backswing filter, USB auto-reconnect, shot solver, rules, CPU opponent and a pygame renderer.
  - Docs reorganized into STATUS / PLAN / milestones / phases / ref / log; the M0 material moved to `docs/archive/`.

**Files:** ADDED `firmware/main.py`, `firmware/swing.py`, `desktop/{config,protocol,fusion,paddle,sources,render,__main__}.py`, `desktop/game/{physics,shots,match}.py`, `tests/test_{firmware,input,game}.py`, `docs/{STATUS,PLAN}.md`, `docs/{milestones,phases,ref,log,templates,plans}/*`, `tools/docs_check.py`, `run_game.bat`, `run_demo.bat`, `CLAUDE.md`, `PROMPT_LOG.md`. CHANGED `desktop/app.py` (full rewrite), `AGENTS.md`, `README.md`, `requirements.txt`, `.gitignore`. REMOVED `desktop/{model,scene,tracking,transport}.py`, `firmware/stream_imu.py`, old tests, HTML doc builders, `run_gui.bat`, `run_live_gui.bat`.

**Review:** GPT read-only code review found 8 issues; 7 fixed, 1 deferred to hardware tuning (see docs/phases/M1-P1-game-rewrite.md).

**Test status:** 34 unit tests pass; headless 30 s autoplay smoke test passes. Not yet run on the real paddle (next phase M1-P2).

## 2. Resume hardware bring-up on COM19

**Date:** 2026-12-03

**Prompt (summary):** Read project status and continue the build with the Pico connected on COM19.

**Result:** Windows enumerated COM19. The port opened at 115200 baud, but a seven-second passive read yielded no protocol packets. Requested owner approval to copy the two firmware files and reset the Pico.

**Files:** This log only.

**Test status:** 34 unit tests passed using system Python. The project virtual environment was unavailable and system Python lacks pygame. Real-paddle sampling rate, swing detection, and gameplay remain unverified.

## 3. Try the live game after the UART swap

**Date:** 2026-12-03

**Prompt (summary):** Resume from project status and run with the RP2350 on COM19. Hardware now uses UART0 for the IMU and UART1 for the debugger.

**Result:** The desktop launch stopped at `import pygame`. Windows enumerated the RP2350 on COM19, but an eight-second passive read and a separate newline probe each returned only a NUL byte. The checked-in firmware reads the MPU-6050 over I2C0 on GP8/GP9 and does not configure either UART. No firmware or pin settings were changed.

**Files:** This log only.

**Test status:** System Python passed all 34 unit tests and the docs check. Live play and hardware timing remain unverified.

## 4. Prepare firmware for the swapped headers

**Date:** 2026-12-03

**Prompt (summary):** Switch the IMU connection in software after moving the MPU-6050 to the UART0 header and the debugger to UART1, then try the game.

**Result:** Updated local firmware and the IMU scanner to use I2C0 with SDA on GP0 and SCL on GP1, as confirmed by the owner. The owner requested that the firmware changes stay local and approved the desktop setup. Created `.venv`, installed the pinned dependencies, and launched the game on COM19. The game window reported a serial connection without IMU data.

**Files:** `firmware/main.py`, `firmware/scan_imu.py`, `README.md`, `docs/ref/hardware.md`, `docs/STATUS.md`, and this log.

**Test status:** Mock I2C0 initialization checked the new GPIOs. All 34 unit tests, the 600-frame demo smoke test, and the docs check passed. Real-paddle gameplay remains unverified.

## 5. Flash firmware and read the IMU

**Date:** 2026-12-03

**Prompt (summary):** Flash the updated firmware and read the IMU.

**Result:** Identified COM19 as the Debug Probe UART and found the target RP2350 in BOOTSEL mode. Flashed the official Pico 2 MicroPython v1.29.0 UF2, then uploaded and verified both project files using the target's COM20 USB REPL. Soft reset started the IMU stream. Reopened the game on COM20 after observing 774 valid samples.

**Files:** Pico flash and `main.py` / `swing.py`; repository `AGENTS.md`, the hardware reference, M1 milestone and phase, status, session log, and this log.

**Test status:** 200 Hz median sensor rate, 99.8 Hz USB stream, 1343 us maximum busy time, zero missed samples across seven stats intervals. All 34 unit tests and the docs check passed. Axis, swing, and rally checks are pending.

## 6. Find the axes after remounting the IMU

**Date:** 2026-12-03

**Prompt (summary):** Use the demo or extend its GUI to identify the game axes after remounting the IMU.

**Result:** Added raw signed accelerometer values in sensor coordinates to the game debug panel and added a `--debug` launch option. Ran the live game on COM20 and confirmed the readings were visible. Documented the two physical poses used to determine the face normal and handle-to-head direction. Requested readings for both poses before changing the mounting vectors.

**Files:** `desktop/app.py`, `desktop/sources.py`, `desktop/render.py`, `docs/ref/hardware.md`, and this log.

**Test status:** All 34 unit tests, the 600-frame debug demo smoke test, and the docs check passed. Signed mounting vectors are pending physical measurements.

## 7. Apply the measured paddle axes

**Date:** 2026-12-03

**Prompt (summary):** Use the attached face-up and head-up readings to resolve the new IMU mounting.

**Result:** Interpreted face-up (+0.06, -0.02, +0.87) g as +Z and head-up (-0.94, -0.07, -0.05) g as -X. Retained the face normal and updated the handle-to-head vector. Updated the existing synthetic pose and swing checks for the new mapping and restarted the live game on COM20 with diagnostics enabled.

**Files:** `desktop/config.py`, `tests/test_input.py`, `docs/ref/hardware.md`, `docs/phases/M1-P2-hardware-bringup.md`, `docs/STATUS.md`, and this log.

**Test status:** All 34 unit tests and the docs check passed. Physical left-turn, tilt-up, and forward swing checks are pending.

## 8. Update paddle animation, keyboard controls, and demo launcher

**Date:** 2026-12-03

**Prompt (summary):** Keep the simulated paddle on screen, make its animation match the physical orientation, add keyboard controls for play, calibration, and reset, and update `run_demo.bat` for orientation checks.

**Result:** Confirmed that a near-side contact can project the paddle below the viewport and that the renderer used the face normal after it had been flipped for gameplay aim. After plan approval, implemented screen-space paddle fitting, drawing from the signed face and head vectors, keyboard aim and roll, a simulated swing, and keyboard match reset. Updated `run_demo.bat` to open diagnostics in keyboard mode with an explicit live option. Automatic port selection skips the Debug Probe and prefers MicroPython.

**Files:** `desktop/app.py`, `desktop/config.py`, `desktop/paddle.py`, `desktop/render.py`, `desktop/sources.py`, `run_demo.bat`, `tests/test_game.py`, `tests/test_input.py`, `README.md`, `docs/STATUS.md`, `docs/phases/M1-P2-hardware-bringup.md`, `docs/plans/M1-P2-paddle-animation-controls.md`, `docs/ref/hardware.md`, and this log.

**Test status:** All 38 unit tests, the 600-frame demo batch-launch smoke test, and the docs check passed. A scripted game loop exercised keyboard and mouse controls, and the live batch launch showed a ready paddle on COM20. Deliberate physical orientation and deep-rally checks are pending.

## 9. Investigate inverted paddle motion

**Date:** 2026-12-03

**Prompt (summary):** The paddle axes appear inverted.

**Result:** Checked the full simulated path from signed body-frame gyro and gravity through the live fusion, recentered aim, and camera projection. Left yaw produced negative AIM and leftward face motion, upward pitch produced positive LOFT and upward face motion, and right roll moved the head right. Equivalent keyboard-demo poses projected in the same directions. Requested the affected mode and the signs observed during physical left and up movements to locate the mismatch.

**Files:** This log only.

**Test status:** All 38 unit tests and the docs check passed. The reported inversion remains unresolved on hardware.

## 10. Correct live paddle animation direction

**Date:** 2026-12-03

**Prompt (summary):** The live animation shows the opposite direction on all three IMU axes.

**Result:** Changed only the live display to use the inverse of the measured rotation about the recentered pose. The recentered orientation, keyboard demo, raw IMU readings, game aim, and swing filtering retain their mappings. The F1 panel labels the displayed face and head separately from the raw sensor readings. Reopened the live demo on COM20.

**Files:** `desktop/paddle.py`, `desktop/sources.py`, `desktop/render.py`, `tests/test_input.py`, `docs/ref/hardware.md`, `docs/STATUS.md`, and this log.

**Test status:** All 39 unit tests, the 600-frame demo smoke test, and the docs check passed. The animation directions were checked for both signs across all three axes with synthetic poses. Physical confirmation remains pending.

## 11. Check live IMU alignment with ball physics

**Date:** 2026-12-03

**Prompt (summary):** Verify that the updated live IMU path aligns with the simulation physics.

**Result:** Ran synthetic protocol v2 IMU samples and swing events through live calibration, recentering, swing-peak aim selection, match contact, and first bounce. Shot direction and loft followed measured aim and the preview at matching power. The live animation reverses those rotations, so its visible face points opposite the shot direction for left/right aim and loft. At neutral aim, soft and hard shots landed 2.97 m and 6.36 m past the net. No game logic changed.

**Files:** This log only.

**Test status:** Six synthetic IMU-to-bounce cases, 39 unit tests, and the docs check passed. First bounces were within 0.04 m of the matching-power preview. Physical paddle-to-shot alignment remains to be confirmed on court.

## 9. Assess a second paddle IMU

**Date:** 2026-12-03

**Prompt (summary):** What would a second IMU add to PICOL-ball?

**Result:** Compared redundant gyro measurements with a handle-to-head accelerometer baseline that could provide an additional swing-classification signal. A second IMU leaves absolute position unobserved. Recommended evaluating the existing paddle's swing captures and rally performance before adding hardware.

**Files:** `PROMPT_LOG.md`.

**Test status:** All 38 unit tests and the docs check passed. Dual-IMU performance has not been measured.


## Implement the approved simulation reconstruction, 2026-12-03

**Prompt:** Approve the plan to reconstruct natural ball-paddle contact, reframe the court, soften shots, and improve the game interface.

**Summary:** Replaced independent paddle projection fitting with shared world coordinates and centered face contact. Accepted swings are resolved at a reachable intercept and held through impact before recovery. Added gentler power response, filtered live orientation, consistent corrected aim and backswing classification, a higher court, clickable controls, pause/resume, and simplified graphics. The demo launcher opens the redesigned interface with diagnostics available on F1.

**Files:** Desktop config, paddle, sources, app, renderer, game match and shots; demo launcher; contact/input/game tests; README; hardware reference; status; phase; playability plan; session log; this log.

**Tests:** 45 unit tests passed. The 3600-frame demo smoke run completed. The real game event loop passed Start, pause/resume, reset, recenter, and clickable Start checks. The first test run exposed an old linear-power assertion, updated for the approved response curve. Physical direction and soft-hit feel require the owner play test.


## Save reproducible M1-P2 checkpoint, 2026-12-03

**Prompt:** Commit and checkpoint, document changes/steps/phase, save a prompt for the next chat, and explain remaining work.

**Summary:** Owner explicitly authorized this checkpoint commit. Consolidated the active P2 phase while preserving earlier notes in the session log, documented current behavior and outstanding physical acceptance, added a planned P3 phase and saved NEXT_CHAT.md. Preserved 33 accepted training recordings as versioned seeds with hashes; the application merges local overrides by trial ID so a clean checkout can reproduce the four-action database. Existing captures remain unchanged. Commit and local checkpoint tag only; no push, flash or dependency installation.

**Files:** Current approved PICOL-ball implementation, launchers, firmware wiring changes, plans and tests; data/motion-training; desktop/training.py and app.py; synthetic seed-loading test; README, PLAN, STATUS, milestone/phase/checkpoint/handoff/reference and session documentation.

**Tests:** 79 synthetic unit tests passed; 600-frame demo smoke passed (headless renderer warning only); docs_check reported zero problems; whitespace check passed. Clean-checkout bootstrap produced 33 templates across four actions, and all seed hashes matched untouched original captures. Physical acceptance, independent recognition accuracy and latency remain pending.

## Resume M1-P2 physical acceptance, 2026-12-03

**Prompt:** Continue from the previous chat using `docs/NEXT_CHAT.md`.

**Summary:** Confirmed the working tree started clean at `checkpoint/m1-p2-2026-12-03`. Windows listed COM20, and an existing live PICOL-ball window was already launched with that port. Physical rotation and pose stability are the next checks and require someone holding the paddle.

**Files:** `PROMPT_LOG.md`.

**Tests:** All 79 unit tests passed, the seeded 600-frame headless smoke run passed, and the docs and whitespace checks passed. Physical acceptance remains pending.

## Implement and benchmark Pico-owned simulation, 2026-12-03

**Prompt:** Approve the full migration, then authorize firmware installation/testing and native implementation/build dependencies.

**Summary:** Built a portable device runtime reusing desktop fusion, recognition and game rules, a v3 display client and C native math/matching kernels. Replaced sample-retaining calibration with running statistics. Installed and tested on COM20 with authorization, preserving original main.py. C matching averaged about 0.43 ms per template versus 54 ms in Python, but combined timing still failed. After two failed timing fixes, restored original v2 firmware and stopped per AGENTS.md. Installed pyelftools 0.33 and downloaded MicroPython v1.29.0 build headers. Full native scheduler and remaining integration are pending.

**Files:** firmware/runtime.py, device_main.py, compat.py, picol_native.c; tools/build_pico.py, build_native.py; desktop/device.py, device_schema.py, app.py, config.py, fusion.py, motion.py, render.py; tests/test_device.py; active plan/status/phase/handoff/session log and this log. Generated packages, backup and hardware probes are in ignored logs.

**Tests:** 85 synthetic tests passed. Existing 600-frame smoke passed earlier in the session. Hardware observations were approximately 142, 171 and 136 Hz in different conditions, with missed samples. No physical rally or independent recognition acceptance claimed. Initial on-device import failures exposed sequence-unpacking and math.hypot incompatibilities, which were corrected. Native numerical parity needs further device tests.

## Reconsider architecture for microcontroller coursework, 2026-12-03

**Prompt:** Challenge the project plan and maximize useful Pico workload for a microcontroller project.

**Summary:** Expanded the proposed device responsibilities through game simulation, scoring and opponent logic. Proposed PC rendering/training, bounded scheduling, measured execution budgets and a staged MicroPython implementation with C SDK as a measured alternative. Course rubric and hardware performance remain unverified.

**Files:** `docs/plans/M1-P2-pico-processing.md`, `docs/PLAN.md`, `PROMPT_LOG.md`.

**Test status:** Documentation proposal only; light tests, docs and whitespace checks run after editing.

## Explore Pico processing, 2026-12-03

**Prompt:** Defer validation and figure out how Pico 2 can carry more workload.

**Summary:** Inspected firmware and desktop processing, verified hardware capacity and MicroPython performance guidance, and proposed staged migration of calibration, fusion, segmentation and inference. Training remains on the PC. Hardware execution timing is unmeasured. Proposal awaits approval.

**Files:** `docs/plans/M1-P2-pico-processing.md`, `docs/STATUS.md`, `docs/NEXT_CHAT.md`, `PROMPT_LOG.md`.

**Test status:** Documentation-only proposal; light tests and docs checks run after editing.

## Advance to independent gesture validation, 2026-12-03

**Prompt:** The game is good to play with no drift. Continue to the next phase or step.

**Summary:** Recorded the owner's playability and stability observations. Moved the fresh Motion Lab validation trials to the top of the active P2 checklist and retained the timed stability and other physical acceptance checks.

**Files:** `docs/STATUS.md`, `docs/phases/M1-P2-hardware-bringup.md`, `docs/NEXT_CHAT.md`, `docs/log/2026-12.md`, `PROMPT_LOG.md`.

**Tests:** 79 unit tests, documentation and whitespace checks passed. Fresh validation trials await physical capture.

## Native Pico runtime after resumed work, 2026-12-03

**Prompt:** Continue the approved migration to maximize useful Pico workload. Existing owner approvals cover native implementation, build dependencies and device installation/testing.

**Summary:** Implemented and installed standalone Pico SDK C++ acquisition, calibration, fusion, segmentation, incremental template inference and authoritative game simulation. PC renders/interpolates snapshots, forwards acknowledged commands and opens Motion Lab through raw mode. Preserved the original firmware and superseded prototype under ignored logs. Added build, UF2 deployment, timing and USB checks. Reused Arm GCC; installed authorized SDK/CMake/Ninja/ziglang/clang-format tools. Updated launcher and current documentation. No commit or push.

**Files:** `firmware/sdk/`, `desktop/device.py`, `desktop/device_schema.py`, desktop app/config/fusion/render, `run_game.bat`, `tools/build_sdk.py`, `tools/deploy_sdk.py`, `tools/monitor_sdk.py`, `tools/check_sdk_link.py`, native/device tests, AGENTS/README and active project/runtime docs. Superseded untracked prototype firmware/build/test files were preserved in logs and removed from active code.

**Test status:** 87 synthetic unit tests pass, including native/reference fusion, recognition, physics and game comparisons. Keyboard and live-device 600-frame smoke checks pass. USB duplicate command handling, heartbeat expiry/recovery and raw mode pass (100 raw samples in the final one-second check). Final 60-second synthetic recognition/autoplay stress measured 200.4166 Hz with zero missed-sample, I2C-error and game-overrun counters; maximum observed scheduler pass 1.731 ms. That monitor discarded one undecodable line; a subsequent ten-second stream check accepted 202 packets with zero invalid lines. Documentation and whitespace checks pass. No owner captures used in synthetic tests; the existing saved inference profile was exported for the installed image. Physical recognition, both serves, rally acceptance, unplug/replug and end-to-end latency still require the owner.

**Implementation choices:** Cooperative single-core scheduling, one template per inference pass, fixed storage, bounded USB, 100 Hz game target, 20 Hz snapshots and 50 ms interpolation buffer. Firmware embeds the right-handed profile and requires rebuilding after training/config changes. Native float32 comparisons allow two 10 ms reference steps around deadline boundaries; opponent randomness uses xorshift. Original MicroPython recovery remains documented.

## Bring compact handle CAD and head plan into this repo, 2026-12-04

**Prompt:** The `cad/handle_tray.stl` here is the original long handle; where did the shortened files go? Bring them in, whichever way is best.

**Summary:** The compact handle (commit `0cafc08`) and the honeycomb head plan existed only in a second local clone and were never pushed. Copied the `cad/` files from `0cafc08` and the uncommitted `head_plan.md` and `cad/README.md` from that clone. Linked the head plan from `docs/PLAN.md`. The head remains out of v1 scope and unmodelled. No commit or push.

**Files:** `cad/handle.py`, `cad/handle.step`, `cad/handle_tray.stl`, `cad/handle_cover.stl`, `cad/handle_preview.png`, `cad/README.md`, `cad/head_plan.md`, `docs/PLAN.md`, `PROMPT_LOG.md`.

**Test status:** Copied files are byte-identical to the source clone; tray STL measures 43.2 × 117.3 × 28.6 mm. Docs check passes. No code changed, so unit tests were not run.

## Model the open honeycomb paddle head, 2026-12-04

**Prompt:** Proceed to generating the paddle head as requested in `cad/head_plan.md`.

**Summary:** Added parametric `cad/head.py` (reuses handle CAD constants and geometry). Roofed socket over the existing tab with lead-in and two M4 holes; head plane centred on the tab, 9.2 mm below grip centre. 150 × 180 × 18.6 mm rounded head with 5 mm border and 454 explicit through-open hexagons (6 mm across flats, 1.2 mm ribs). Also exports a socket-only fit coupon. Step 1 measurements were not supplied; nominal CAD, 0.4 mm nozzle and PLA assumed. No commit or push.

**Files:** `cad/head.py`, `cad/head.stl`, `cad/head_fit_coupon.stl`, `cad/head.step`, `cad/head_preview.png`, `cad/head_plan.md`, `cad/README.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass: valid single solids, bed fit with brim, no tray/cover collision, M4 bolt paths clear, watertight STL meshes, mesh genus equals openings plus bolt crossings (all cells through-open). Not sliced or printed; fit, strength and weight need physical checks. No code under `desktop/` or `firmware/` changed, so unit tests were not run.

## One-piece honeycomb paddle, 2026-12-04

**Prompt:** The bolt-on head is far too big for the handle and I have no bolts; make a one-piece paddle instead and start modelling it now.

**Summary:** Added `cad/paddle.py`, reusing the handle CAD: removes the bolt tab and adds a flush neck, sloped gusset and a 100 × 105 × 12 mm honeycomb head (179 through-open 6 mm hexagons, 1.2 mm ribs, 4 mm border). Prints flat in one piece, rotated 45° to fit the 192 mm bed; the existing cover still fits. Marked the bolt-on head as superseded; its files are kept pending the owner's decision. No commit or push.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `cad/README.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass: valid single solid, handle region unchanged, no cover collision, 179.9 mm rotated footprint fits the bed with 5 mm brim, watertight STL with genus = 6 handle slots + 179 openings. Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Lid redesigns for the one-piece paddle, 2026-12-04

**Prompt:** The current cover doesn't make sense and doesn't close; come up with another mechanism. Owner first chose a slide-on lid, then asked for a lid with two pegs in side-wall holes toward the head end and a slit to squeeze the sides in; clarified that the lid rotates open on the pegs (a hinge), not a click snap.

**Summary:** Refactored `cad/handle.py` to expose the outer body and cavity (printed tray volume unchanged). A slide-on dovetail lid and a snap-on peg lid were modelled and replaced by the requested hinged lid: Ø4 pegs on skirts rotate in Ø4.4 side-wall holes near the head end; the lid's head end is rounded about the axis and the raised nose stops it at 90°. Two 2.5 mm slits free one 40 mm arm per side for squeezing the pegs in (a single central slit would be too stiff). USB opening is enclosed; no latch. No commit or push.

**Files:** `cad/handle.py`, `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `cad/README.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass: lid closes without collision, pegs hold, swings 0–90° without collision, squeezed arms lift out; component clearances; cavity unchanged below the holes; bed fit; watertight STLs with expected genus. Refactored handle tray volume equals the printed STL (46.048 cm³). Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Runtime ownership review, 2026-12-04

**Prompt:** Read status and logs; explain RP2350 versus Python ownership and programming without the Pico extension.

**Summary:** Reviewed current milestone, phase, session log, native runtime guide, CMake project and build/deploy scripts. Explained native C++ ownership and USB UF2 deployment; no hardware actions.

**Files:** PROMPT_LOG.md only.

**Test status:** Project .venv Python unavailable; no application changes. Attempted documentation check and light tests with available Python; see session output.


## Launcher and C port review, 2026-12-04

**Prompt:** Explain run_demo.bat versus run_game.bat and the effort to switch C++ firmware to C.

**Summary:** Inspected launch arguments and native types/operations. Explained keyboard desktop simulation versus device-owned game and scoped a C port without implementation.

**Files:** PROMPT_LOG.md only.

**Test status:** Documentation check and light tests run with system Python because project .venv is absent.


## Restore environment and launch native game, 2026-12-04

**Prompt:** Install pygame in a venv and try running the game on the Pico.

**Summary:** Created .venv and installed pinned pygame-ce/pyserial requirements with owner authorization. Confirmed native v3 SDK telemetry on COM3. Created missing logs directory after smoke screenshot save failed; repeat 600-frame device smoke passed. Launched interactive device display on COM3. No firmware changes or flashing.

**Files:** PROMPT_LOG.md; local .venv and logs artifacts.

**Test status:** 87 tests OK (5 skipped); live device smoke 600 frames passed. Physical play awaits owner.


## Brief serve drop proposal, 2026-12-04

**Prompt:** Add a brief dropping-ball animation so forehand/backhand serve contact happens partway through the swing.

**Summary:** Inspected native and desktop serve timing; proposed a 200 ms drop replacing the stationary 80 ms contact wait. Awaiting plan approval as required by AGENTS.md; no gameplay changes.

**Files:** docs/plans/M1-P2-serve-drop.md, PROMPT_LOG.md.

**Test status:** Light tests and documentation checks run for this documentation change.


## Approved serve drop implementation, 2026-12-04

**Prompt:** Approve the brief serve-drop plan and firmware installation.

**Summary:** Added shared 200 ms / 0.20 m serve-drop settings, native and desktop animation, and cancellation recovery. Restored CMake/Ninja/ziglang and SDK 2.2.0; rebuilt the existing 33-template profile and installed firmware on COM3. Reopened the game. No commits or pushes.

**Files:** desktop/config.py, desktop/game/match.py, firmware/sdk/game.cpp, tests/test_contact.py, tests/test_sdk.py, tests/native_probe.cpp, docs/plans/M1-P2-serve-drop.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md; ignored build artifacts.

**Test status:** All 89 synthetic tests pass, including native parity and cancellation; desktop and live-device 600-frame smoke pass; docs check passes. Physical timing awaits owner testing of both serves and pause mid-drop.


## CPU opening misses fix, 2026-12-04

**Prompt:** Investigate the CPU moving aside on the first two serves and verify its 5% increasing miss rate.

**Summary:** Reproduced fixed seed 1 producing two opening draws below 5%. Native startup/reset/benchmark now seed from SDK get_rand_32 with zero rejected. Retained the approved per-rally ramp: 5% through 5 active seconds, linear to 45% at 45 seconds, reset each point. Added native probability checks (100000 draws at each of seven levels). Built and installed on COM3; reopened the display.

**Files:** firmware/sdk/main.cpp, tests/native_probe.cpp, tests/test_sdk.py, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 90 tests pass; native build and live 600-frame smoke pass. Owner should try repeated opening serves and a long rally; random early misses remain possible. Separate out-shot and reach errors are not included in the planned miss probability.


## Incoming out-ball movement review, 2026-12-04

**Prompt:** Keep the player's paddle moving for out-balls and explain contact prediction and early/good/late timing. Owner clarified their on-screen paddle.

**Summary:** Identified invalid legal contact prediction as the cause of early return-to-rest movement. Proposed separate movement-only tracking for incoming out-balls, preserving scoring and legal hit rules. Explained native prediction, timing grades and shot solving. Awaiting plan approval under AGENTS.md.

**Files:** docs/plans/M1-P2-out-ball-tracking.md, PROMPT_LOG.md.

**Test status:** Light tests and docs checks run; no gameplay changes.

## Approved incoming out-ball tracking, 2026-12-04

**Prompt:** Approve movement-only tracking for the human player's paddle on incoming out-balls.

**Summary:** Added bounded first-landing tracking separate from legal contact prediction in native and desktop games. Preserved hit eligibility/scoring and cleared tracking after points. Native build ready, but COM3 access denied on two deployment attempts, including after stopping game processes. Stopped retries per repository rule; owner reconnect needed. No firmware installed.

**Files:** desktop/game/physics.py, desktop/game/match.py, firmware/sdk/game.hpp, firmware/sdk/game.cpp, tests/test_contact.py, tests/native_probe.cpp, tests/test_sdk.py, docs/plans/M1-P2-out-ball-tracking.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 92 tests pass, including synthetic wide/long movement, no illegal return, out scoring, recovery and native checks. Native build and desktop smoke pass. Live smoke failed without device state because COM3 was unavailable. Physical checks pending deployment: track an incoming out-ball and confirm unchanged scoring.

## Debug probe dependency review, 2026-12-04

**Prompt:** Does the Pico need the UART1 debugger attached to run or flash?

**Summary:** Verified USB stdio enabled, UART stdio disabled, USB UF2 deployment independent of probe; explained UART versus SWD. Probe can be removed with power off while retaining Pico USB and sensor/button wiring. Pending out-ball firmware deployment remains blocked awaiting reconnect.

**Files:** PROMPT_LOG.md only.

**Test status:** Light tests and docs checks run; no firmware/hardware changes. Manual check: reconnect Pico USB without probe and verify game connection.

## Retry out-ball tracking deployment, 2026-12-04

**Prompt:** COM port should now be available; retry installation.

**Summary:** Confirmed Pico on COM3 with no game process holding the port. Installed the previously tested out-ball tracking UF2 successfully; device reconnected and live display smoke passed. Reopened interactive game. No debug probe connected.

**Files:** docs/plans/M1-P2-out-ball-tracking.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md; Pico firmware updated.

**Test status:** Live device 600-frame smoke passed; light tests and docs checks run. Owner should check both serves and paddle tracking of out-balls with normal scoring.

## Demo improvement review, 2026-12-04

**Prompt:** What else could improve the project?

**Summary:** Reviewed P2 acceptance and gameplay cues. Suggested beginner playtesting, practice-only predictive cues, bounce/contact audio, and separate measurement of serve and rally response.

**Files:** PROMPT_LOG.md only.

**Test status:** Light suite and documentation checks run.


## Two-player mode proposal, 2026-12-04

**Prompt:** Add a startup solo/2-player menu, split screen and firmware support for a second Pico.

**Summary:** Reviewed device protocol, game ownership and camera. Proposed two USB paddles running one firmware image, with Player 1 hosting the match. Only COM3 presently enumerates as a Pico. Plan awaits owner approval.

**Files:** docs/plans/M1-P2-two-player.md, PROMPT_LOG.md.

**Test status:** Existing light suite and docs checks run. Implementation and two-board playtesting pending.


## Two-player implementation, 2026-12-04

**Prompt:** Approve startup mode selection, a split-screen two-player match and firmware for the second Pico.

**Summary:** Added role negotiation, sequenced motion relay with clock translation, per-receiver court rotation, identity binding and side-by-side perspectives. Single UF2 supports both paddles. Only one board enumerated. Windows denied COM3 access after closing the game, so live installation and physical acceptance remain pending.

**Files:** desktop/app.py, desktop/device.py, desktop/duel.py, firmware/sdk/game.cpp, firmware/sdk/game.hpp, firmware/sdk/main.cpp, tests/test_duel.py, tests/test_sdk.py, tests/native_probe.cpp, docs/ref/native-runtime.md, docs/plans/M1-P2-two-player.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** Native build and synthetic checks including a two-human rally and two simulated serial devices. Live two-board latency, sampling and play acceptance require both boards.

## Main menu court background, 2026-12-04

**Prompt:** Add a pickleball-related background to the main menu.

**Summary:** Reused the night court and net and drew a foreground perforated pickleball. The menu caches the scene at each window size.

**Files:** desktop/duel.py, PROMPT_LOG.md.

**Test status:** Light suite and docs check run. Manual check: open run_game.bat and resize the menu.

## Menu artwork revision, 2026-12-04

**Prompt:** Draw circular ball holes, add a paddle in the top left and raise the menu title above the court.

**Summary:** Updated cached pygame artwork and title placement. Rendered the menu at 1280x720 and 800x450.

**Files:** desktop/duel.py, PROMPT_LOG.md.

**Test status:** Menu rendering and keyboard selection checked at both sizes. Light suite and documentation checks run.

## Replacement paddle USB identification, 2026-12-04

**Prompt:** Check wired COM compatibility after switching to a Pico 2 W.

**Summary:** Windows listed only COM1 and a D: RPI-RP2 boot volume with USB ID 2E8A:0003, identifying an RP2040 in BOOTSEL. The current native image targets RP2350. Requested physical board marking before any installation.

**Files:** PROMPT_LOG.md only.

**Test status:** USB enumeration and bootloader metadata inspected. No game serial endpoint available. No flash performed.

## Pico 2 W programming request, 2026-12-04

**Prompt:** Program the replacement Pico 2 W RP2350.

**Summary:** Added a Pico 2 W SDK board option and built the game in logs/sdk-build-pico2-w. Windows enumerated only the RP2040 bootloader 2E8A:0003 and system COM1. Target unavailable for flashing or live verification.

**Files:** tools/build_sdk.py, PROMPT_LOG.md, ignored firmware build.

**Test status:** Pico 2 W build passed. Light suite and docs check run.

## RP2040 Pico W migration, 2026-12-04

**Prompt:** Switch the project to the Pico W RP2040 after requesting board programming.

**Summary:** Defaulted the SDK build to pico_w, packaged its RP2040 UF2 family ID, and added family-matched BOOTSEL drive deployment. Preserved explicit Pico 2 targets. Installed the multiplayer firmware on the connected board and verified COM5.

**Files:** tools/build_sdk.py, tools/deploy_sdk.py, README.md, AGENTS.md, docs/ref/hardware.md, docs/ref/native-runtime.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 95 unit tests passed. Verified all 479 UF2 blocks. Live link, raw recording and 600-frame smoke passed. The 60-second synthetic benchmark reported 199.74 Hz, one missed interval, zero I2C errors and zero game overruns. Real swings and two-board play remain physical checks.

## Faster CPU miss progression and gesture review, 2026-12-04

**Prompt:** Increase CPU misses a bit faster and explain intermittent backhands classified as forehands.

**Summary:** Set a separate 37-second CPU miss cap in native and desktop simulations. Reviewed nearest-template scoring, acceptance margin, and Motion Lab training versus validation. Installed updated image on COM5.

**Files:** desktop/config.py, desktop/game/match.py, firmware/sdk/game.hpp, tests/test_sdk.py, tests/test_difficulty.py, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 95 synthetic tests passed. Physical classification needs fresh labeled swings.

## CPU miss cap, 2026-12-04

**Prompt:** Cap CPU misses at 50% after 45 seconds.

**Summary:** Adjusted the shared miss cap and duration and installed the Pico W image on COM5.

**Files:** desktop/config.py, tests/test_difficulty.py, tests/test_sdk.py, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 95 tests and 600-frame live smoke passed.

## Stroke shape tolerance, 2026-12-04

**Prompt:** Explain IMU swing detection and widen correct-swing detection tolerance.

**Summary:** Increased distance padding to 1.98. Regenerated the profile and verified identical templates and exactly 10% wider limits for all four actions. Preserved the 0.015 runner-up gap. Flashed COM5.

**Files:** desktop/config.py, docs/log/2026-12.md, PROMPT_LOG.md, ignored generated profile and UF2.

**Test status:** 95 tests and 600-frame live device smoke passed. Physical accuracy and recovery triggers need fresh trials.

## Split-screen court overlap, 2026-12-04

**Prompt:** Fix the overlapping courts visible in the two-player screenshot.

**Summary:** Fit each camera before building its cached court and net. Removed the second draw over the original court.

**Files:** desktop/render.py, desktop/duel.py, PROMPT_LOG.md.

**Test status:** Checked both viewports at 1280x720 and 961x540 against the projected far baseline. Ran light suite and docs check.

## Flash second paddle, 2026-12-04

**Prompt:** Flash the other connected Pico W and check its COM port.

**Summary:** Flashed the RP2040 BOOTSEL volume while the first paddle remained on COM5. Closed the game to release COM6, verified 61 state frames in three seconds and confirmed both multiplayer roles simultaneously. One partial line was discarded on opening the stream.

**Files:** docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md, ignored serial report. Second board firmware updated.

**Test status:** About 200.5 Hz, zero missed samples or I2C errors during the check. Physical rally pending.

## Two-player court and HUD sizing, 2026-12-04

**Prompt:** Enlarge court, paddles and ball, center the score, indicate the server on their view, and show timing and stroke in the bottom corners.

**Summary:** Fit each camera to court bounds, increased ball visibility, and drew one shared scoreboard. Mapped serve, detected stroke, and host timing feedback to physical players across court turns.

**Files:** desktop/duel.py, desktop/render.py, PROMPT_LOG.md.

**Test status:** Synthetic HUD renders at 1280x720 and 961x540. Verified grade attribution after court reversal. Light suite and docs checks run.

## Two-player swing feedback and controls, 2026-12-04

**Prompt:** Enlarge the paddle relative to the ball, put timing below stroke analysis, and keep commands centered at the bottom.

**Summary:** Increased split-screen paddle rendering around the face center, added timing for detected swings using the host contact window when no hit grade exists, and placed shared commands in a persistent footer.

**Files:** desktop/duel.py, desktop/render.py, tests/test_duel.py, PROMPT_LOG.md.

**Test status:** Added synthetic coverage for all four grades and out-of-turn swings. Ran light suite and documentation check.

## Late rally contact tuning, 2026-12-04

**Prompt:** Shift the return window to make late swings playable.

**Summary:** Drafted an earlier human contact cue, post-contact ball tracking, and a 600 ms late limit. Added a moving-ball regression with a peak 530 ms late and 130 ms recognition delay. Stopped after two failed verification runs per AGENTS.md. Compiler diagnostics show a leading 2 on line 1 and a missing closing parenthesis in the contact predictor. Neither board flashed.

**Files:** desktop/config.py, desktop/game/match.py, desktop/game/physics.py, firmware/sdk/game.cpp, tests/test_contact.py, PROMPT_LOG.md.

**Test status:** Python moving-ball regression passed. Native test setup failed to compile. Physical checks pending.

## Complete late-return deployment, 2026-12-04

**Prompt:** Go ahead with the native fixes, verification and flashing both paddles.

**Summary:** Corrected the two C++ syntax errors. Added a native moving-ball test for 530 ms late with 130 ms recognition delay, and rejection at 650 ms late. Installed on COM5 and COM6.

**Files:** firmware/sdk/game.cpp, tests/native_probe.cpp, tests/test_sdk.py, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 98 tests passed, both boards acknowledged multiplayer roles and the 600-frame COM5 live smoke passed. Physical timing needs a play check.

## Narrow rally timing and simplify idle timing feedback, 2026-12-04

**Prompt:** Slightly narrow the hit window, reduce Perfect grades, and use a dash when receiving without a contact window.

**Summary:** Set acceptance to 610 ms early and 560 ms late and Perfect to +/-45 ms. Untimed assisted serves no longer count as Perfect. Missing timing displays a dash. Installed both paddles.

**Files:** desktop/config.py, desktop/duel.py, desktop/game/match.py, firmware/sdk/game.cpp, tests/test_contact.py, tests/test_duel.py, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 98 tests passed, including late moving-ball returns, HUD grading and serve accounting. Physical play check pending.

## Restore timing-based shot angles, 2026-12-04

**Prompt:** Restore early and late shot angles for non-perfect returns that mostly go down the center.

**Summary:** Narrowed the directional dead zone to the Perfect window in both engines. Good shots now inherit the signed timing offset, using the existing four metres per second landing-target coefficient. Installed both paddles.

**Files:** firmware/sdk/game.cpp, desktop/game/match.py, tests/native_probe.cpp, tests/test_sdk.py, tests/test_gestures.py, docs/log/2026-12.md, PROMPT_LOG.md.

**Test status:** 99 tests passed including mirrored launch direction and target placement at five timings from both ends. Physical rally feel remains to check.

## Two-player rally speed and IMU controls, 2026-12-04

**Prompt:** Does two-player ball speed rise and could IMU data add angle or speed?

**Summary:** Traced both players through the shared native shot solver and explained current gyro-power and timing controls. Proposed bounded peak-face aim and independent per-shot pace.

**Files:** docs/plans/M1-P2-face-aim-pace.md, PROMPT_LOG.md.

**Test status:** Documentation-only proposal. Light suite and docs checks run.

## Two-player benchmark and Git checkpoint, 2026-12-04

**Prompt:** Benchmark the project, update today's Markdown handoff and push the changes with the commit message "added two player mode".

**Summary:** Benchmarked both Pico W boards concurrently, checked the live relay, and refreshed current documentation. Preserved prior checkpoints and raw captures. Owner explicitly authorized this commit and push.

**Files:** README.md, docs/STATUS.md, docs/NEXT_CHAT.md, docs/milestones/M1-game-demo.md, docs/phases/M1-P2-hardware-bringup.md, docs/plans/M1-P2-two-player.md, docs/checkpoints/2026-12-04-two-player.md, docs/log/2026-12.md, PROMPT_LOG.md and ignored local benchmark reports.

**Test status:** 99 unit tests, keyboard and live 600-frame smoke checks, and two-board pose relay passed. See the checkpoint for workload differences and physical checks still pending.

## 2026-12-04 - Paddle hit sound
**Prompt:** Use the pickleball recording to play one sound each time the ball is hit.

**Summary:** Trimmed one 130 ms impact from the supplied recording. Desktop playback follows serve and return contacts in native solo, split-screen and demo play.

**Files:** desktop/audio.py, desktop/assets/pickleball-hit.wav, desktop/app.py, desktop/device.py, desktop/duel.py, PROMPT_LOG.md, docs/log/2026-12.md.

**Tests:** 99 unit tests and 600-frame demo smoke passed. A synthetic sequence produced four sounds for four contacts. Speaker playback during physical play remains unchecked.

## 2026-12-04 - Stroke-specific contact sounds
**Prompt:** Use the new recordings in the audio folder for each swing.

**Summary:** Extracted one impact each for forehand, backhand, smash (Slam) and dink. The desktop selects the recorded swing on successful contact in solo, split-screen and demo play. CPU shots use the generic impact.

**Files:** audio/*.m4a (sources), desktop/assets/*.wav, desktop/audio.py, desktop/app.py, desktop/device.py, desktop/duel.py and the session log.

**Checks:** Four stroke clips and the generic fallback loaded and each played once in a synthetic sequence. Demo smoke passed. Physical speaker and paddle check pending.

## Slim grip around the electronics, 2026-12-04

**Prompt:** Pico board is 51 × 21 mm, 25 mm wide with the IMU attached, 8–9 mm tall stacked; it will be hot-glued to the floor. Significantly reduce the handle to the components' size while keeping the total handle length; shorter lid slits, longer pegs that go all the way through the holes; round off all edges for comfort.

**Summary:** Rewrote the grip in `cad/paddle.py` as a self-contained rounded body sized to the stack (31 × 14.4 mm section, inner box 27 × 11 × 61.9 mm, same 93.3 mm length). Pegs now pass flush through the walls; slits shortened to 26 mm; hinge zone placed beyond the stack. Head perimeter rounded; gusset dropped. Not committed.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid closes/holds/swings clear of the stack/lifts out when squeezed, stack and USB clearances, bed fit, watertight STLs with expected genus). Estimated assembly bending strain ≈1.9%, near PLA's limit. Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Push-in hinge pins, 2026-12-04

**Prompt:** Make the cover slits even shorter and the pegs longer outwards. (After a warning that this would crack PLA, owner said to do whatever is best.)

**Summary:** Replaced the moulded pegs and squeeze arms with two separate push-in hinge pins (Ø4 shaft, Ø7 × 1.5 mm head proud of the grip) through the wall holes into holes in the lid skirts. The lid has no slits. Added `paddle_pins.stl`. Not committed.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle_pins.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid and pins close without collision, pins fit and hold, lid swings 0–90° clear of the stack, lifts out with pins pulled, stack and USB clearances, bed fit, watertight STLs). Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Flush neck, 2026-12-04

**Prompt:** Make the neck flush with the handle.

**Summary:** `cad/paddle.py` now builds grip, neck and head as one outline extruded to 14.4 mm and rounded once; the neck keeps the 31 mm grip width and the head matches the grip thickness. Not committed.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle_pins.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid/pins/hinge, stack and USB clearances, bed fit, watertight STLs with expected genus). Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Moulded lid pegs with short slits, 2026-12-04

**Prompt:** No separate pins; use pegs on the cover lid.

**Summary:** Restored moulded Ø4 pegs on the lid skirts, 1.0 mm proud of the grip. Arms narrowed to the 1.4 mm skirt strip with 20 mm slits; side walls raised to full height beside the arms. Removed the pin part and `paddle_pins.stl`. Not committed.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid closes, pegs hold, swings 0–90° clear, lifts out when squeezed, stack and USB clearances, bed fit, watertight STLs). Estimated assembly strain ≈1.7%. Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Shorter slits, longer pegs, 2026-12-04

**Prompt:** Make the slits shorter and the pegs longer; follow the instruction.

**Summary:** Slits 20 → 16 mm; pegs 1.0 → 2.0 mm proud. Added a 1.4 mm inner-wall groove from the top down to each hinge hole and thinned the arms to 1.0 mm so the 2.9 mm squeeze stays near 1.7% estimated strain. Not committed.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid closes, pegs hold, swings 0–90° clear, lifts out when squeezed, stack and USB clearances, bed fit, watertight STLs). Not sliced or printed. No desktop/firmware code changed, so unit tests were not run.

## Remove lid slits, 2026-12-04

**Prompt:** Fill the slits; we don't need them since the material bends easily.

**Summary:** Removed the slits from the lid; pegs, grooves and raised walls unchanged. Fitting now relies on the lid sides flexing 2.9 mm per skirt (unverified). Owner asked to pull, commit and push all paddle changes since `8c039c1`.

**Files:** `cad/paddle.py`, `cad/paddle.stl`, `cad/paddle_lid.stl`, `cad/paddle.step`, `cad/paddle_preview.png`, `cad/head_plan.md`, `PROMPT_LOG.md`.

**Test status:** Script checks pass (lid closes, pegs hold, swings 0–90° clear, lifts out with skirts moved in, stack and USB clearances, bed fit, watertight STLs). Flex needed to fit the lid is not verified. No desktop/firmware code changed, so unit tests were not run.

## Final report draft site and 3D paddle viewer, 2026-12-04

**Prompt:** Start the HTML report page; add an interactive 3D rendering of the paddle; store the final report requirements in the repo; group approves both website and YouTube inclusion; the page must render on most computers and follow the course submission rules; use the scroll-driven philosophy from the zkarim28.github.io portfolio.

**Summary:** Added `docs/ref/final-report-requirements.md`, with the requirements, the permission decisions and the submission procedure. Added `report/web/`: a self-contained draft report covering every required section, with seven scroll-driven stories and Appendix A (both approvals). It has a dependency-free WebGL paddle viewer with a working lid hinge and a static-image fallback. `tools/report_assets.py` exports the CAD meshes and real recorded stroke traces. `tools/package_report.py` checks filenames, link case, relative links and external loads, then builds the netid-named ZIP. TODO markers flag content that is not yet known (netids, latency, scope traces, new-player results, photos, member AI notes, task split). Not committed.

**Files:** `docs/ref/final-report-requirements.md`, `report/README.md`, `report/web/*`, `tools/report_assets.py`, `tools/package_report.py`, `PROMPT_LOG.md`, `docs/log/2026-12.md`.

**Test status:** Headless Chrome (SwiftShader WebGL) screenshots of each story phase at 1280×800 and 500 px wide; first-frame viewer bug found and fixed. Packaging check passed on the real site and caught bad names, case mismatches, absolute links and CDN loads in a negative test. Not yet checked in Safari, Firefox or Windows browsers. No game or firmware code changed, so unit tests were not run.

## Report site: 3D scenes, MathML, video hero, AI disclosure, 2026-12-04

**Prompt:**
- Make the page less verbose, with 3D animations even for simple graphs.
- Typeset the math properly.
- State at the bottom that AI helped design the site.
- Add a large tennis or pickleball emoji next to the title.
- Use the provided photos and videos for a hero like the zkarim28.github.io index page.

**Summary:**
- Trimmed the text throughout.
- Added `report/web/scene3d.js`, a dependency-free WebGL engine with tubes, ribbons, spheres, grids, labels and lazy context management. It replaces `viewer.js`.
- Rebuilt every story as a scroll-driven 3D scene: a swinging paddle, a pipeline packet, drift away from the real paddle, a recorded-stroke waterfall with DTW links, a timing track, benchmark bars, plus the paddle story and the free viewer.
- Wrote the equations in native MathML.
- Added a full-screen lab video hero with a large 🏓 and a photo/video opener collage.
- Added `tools/report_media.py`, which converts the HEIC/HEVC originals to JPEG and H.264 MP4 with underscore names (the originals are untouched).
- Added the AI disclosure to the footer.
- Not committed.

**Files:** `report/web/*` (`viewer.js` and `game_screen.png` removed), `report/README.md`, `tools/report_media.py`, `PROMPT_LOG.md`.

**Test status:**
- Headless Chrome (SwiftShader) screenshots of every scene at 1280×800 and 500 px wide, with no script errors.
- Fixed a test-harness lazy-build issue, the swing camera and DTW equation overlap.
- `tools/package_report.py` passes.
- Not yet checked in Safari, Firefox or on Windows.
- Unit tests were not run (no game code changed).


## Report site: print clip, phone pass, portfolio page, 2026-12-05

**Prompt:**
- Show a short bit of the newest 3D-print video.
- Make the site phone friendly.
- Make a separate quick-view page, `picolball.html`, for the zkarim28.github.io repo.
- Write a session note.
- Commit and push.

**Summary:**
- Added `IMG_5284.MOV` as `clip_print.mp4` (4.7 s, 0.37 MB) in a new "Off the printer" section.
- Phone fixes:
  - Camera clip planes now scale with the portrait back-off; whole scenes were clipped on phones.
  - The back-off covers the full horizontal field of view.
  - The swing scene recentres on tall screens.
  - Equation cards are full width and tag labels smaller on phones.
  - A timer backs up `requestAnimationFrame`.
  - Hidden sections no longer build scenes.
- Built the portfolio page from the same engine and model.
- Git-ignored the raw `photos/` folder, which has files over 100 MB.
- Wrote `docs/checkpoints/2026-12-05-report-site.md`.

**Files:** `report/web/{index.html,report.css,report.js,scene3d.js,clip_print*}`, `tools/report_media.py`, `.gitignore`, `docs/checkpoints/2026-12-05-report-site.md`, `docs/log/2026-12.md`, `PROMPT_LOG.md`. Portfolio repo: `picolball.html`, `assets/picolball/`.

**Test status:**
- Headless Chrome screenshots of every scene at a true 390 px (iframe) and at 500 px, plus the portfolio page at 390 and 1280 px.
- No script errors.
- Not yet checked on a real phone, in Safari or Firefox, or on Windows.
- Unit tests were not run (no game code changed).

## Full report on the portfolio page, 2026-12-05

**Prompt:** Push the entire PICOL-ball site, unconfirmed parts included, to the picolball.html page.

**Summary:**
- Added `tools/publish_portfolio.py`. It copies `report/web/` into the portfolio's `assets/picolball/` and writes `picolball.html` with prefixed links, version-stamped CSS/JS and a back arrow to the portfolio.
- `picolball.html` is now the full draft report, which replaces the quick-view page; its CSS/JS were removed.

**Files:** `tools/publish_portfolio.py`, `docs/checkpoints/2026-12-05-report-site.md`, `docs/log/2026-12.md`, `PROMPT_LOG.md`. Portfolio repo: `picolball.html`, `assets/picolball/`.

**Test status:**
- Headless Chrome screenshots of the portfolio copy (hero, collage, print clip, 3D viewer) at 390 px and 1280 px.
- No script errors, and every link rewritten.

## 2026-12-10 - Backhand timing direction

**Prompt:** Invert the backhand timing adjustment so an early backhand veers right.

**Summary:** Reversed the backhand timing offset in the Pico and desktop shot solvers. Extended the existing direction regression to cover both strokes from both ends of the court.

**Files:** firmware/sdk/game.cpp, desktop/game/shots.py, tests/native_probe.cpp, tests/test_sdk.py, PROMPT_LOG.md.

**Checks:** 99 unit tests passed and the Pico W UF2 built. Physical paddle verification is pending deployment.

## 2026-12-10 - Full-swing training dataset

**Prompt:** Back up current motion training data and prepare a fresh collection to distinguish full forehands and backhands from single-axis rotations.

**Summary:** Copied the bundled trials and local profile files into a dated backup and verified all 37 files by SHA-256. Added a Motion Lab directory option that starts a separate dataset without bundled trials. Collect full strokes and wrist-only negative examples, then validate on fresh trials before considering recognition changes.

**Files:** desktop/app.py, PROMPT_LOG.md, ignored logs/motion-training-backups and logs/motion-training-full-swing.

**Checks:** 99 unit tests passed. Fresh physical trials and accuracy measurements are pending.

## 2026-12-10 - Trial of the fresh motion profile

**Prompt:** Try using the newly recorded motions in the game.

**Summary:** Built a practice profile and a separate Pico W image using 32 accepted trials, eight each for forehand, backhand, smash and dink. The saved label for the fourth reported stroke was smash in Motion Lab. Launched the desktop practice game with the fresh profile.

**Files:** PROMPT_LOG.md, ignored logs/motion-training-full-swing/action-database.json and logs/sdk-build-full-swing.

**Checks:** Pico W build passed. Leave-one-recording-out matched 22 of 32 strokes with zero extra triggers in those recordings. No independent validation set was present. Physical play pending.

The native launch handoff now honors the recorded-database flag when switching to the desktop game (desktop/device.py). All 99 unit tests passed.

## 2026-12-10 - COM5 startup hang

**Prompt:** Investigate the game freezing and Windows closing the unresponsive window.

**Summary:** Windows logged AppHangB1. Reproduced the freeze and captured the display thread blocked in Windows GetCommState during COM5 initialization, before the motion profile loaded. Moved serial opening off the display thread.

**Files:** desktop/device.py, PROMPT_LOG.md.

**Checks:** 99 unit tests passed. The display exited in 0.47 seconds with a simulated five-second port stall. Successful live COM5 initialization remains unverified.

## 2026-12-10 - Two-paddle trial of the fresh profile

**Prompt:** Flash the new motion set on both paddles and test with Two Players. The owner explicitly waived the missing global CLAUDE.md requirement for this flash.

**Summary:** Installed the same experimental RP2040 UF2 on COM5 and COM6 in sequence. Both re-enumerated and reported the fresh profile in the live split-screen game. The original data and build remain available locally.

**Files:** PROMPT_LOG.md, logs/sdk-build-full-swing/picol_game.uf2 (existing deployment artifact).

**Checks:** Live COM5 host and COM6 controller acknowledged their roles and reported matching fresh profile IDs. Physical rally and wrist-only rejection checks are pending.

## Forehand and backhand recognition proposal, 2026-12-10

**Prompt:** Improve intermittent forehand/backhand misclassification during small wrist rotations and clarify the recovered ready pose.

**Summary:** Reviewed the native segmentation, template scoring and recentering paths. Proposed a stroke-motion check and targeted ambiguity tuning. Recommended retaining the current face-toward-screen ready reference for the embedded templates.

**Files:** docs/plans/M1-P2-forehand-backhand.md, PROMPT_LOG.md.

**Tests:** 99 light tests passed; docs_check reported zero problems. Physical behavior was not tested. Firmware implementation awaits owner approval.

## Forehand and backhand recognition implementation, 2026-12-10

**Prompt:** Approved the forehand and backhand recognition proposal.

**Summary:** Added a native stroke-motion check for both labels. The check uses rotation perpendicular to the handle or sustained acceleration change during the existing recognition window. Existing templates and confidence settings are compatible.

**Files:** desktop/config.py, firmware/sdk/core.hpp, firmware/sdk/motion.cpp, tests/test_sdk.py, docs/plans/M1-P2-forehand-backhand.md, PROMPT_LOG.md.

**Tests:** 100 light tests, the 600-frame desktop smoke test and the Pico W firmware build passed. Physical validation is pending and the firmware has not been installed.

## Restore native paddle detection, 2026-12-10

**Prompt:** Desktop stopped detecting the paddles on COM5 and COM6.

**Summary:** The native stroke thresholds changed the settings fingerprint even though the wire format stayed compatible. Solo and two-player connections now accept the previous fingerprint and the current one.

**Files:** desktop/device_schema.py, desktop/device.py, desktop/duel.py, tests/test_duel.py, PROMPT_LOG.md.

**Tests:** 100 light tests passed, including a two-player relay with mixed fingerprints. Both physical boards streamed valid state on their original ports and the two-player receiver accepted both. Firmware was not changed on either paddle.

## Deploy swing recognition update, 2026-12-10

**Prompt:** Apply the swing changes to the two paddles.

**Summary:** Installed the authorized native firmware on COM5 and COM6 in sequence. Both reconnected on their original ports and reported the expected configuration and training profile to the desktop receiver.

**Files:** docs/plans/M1-P2-forehand-backhand.md, PROMPT_LOG.md. Installed artifact: logs/sdk-build-stroke-evidence/picol_game.uf2.

**Tests:** 100 light tests passed. Both live USB state streams passed the two-player receiver check. Physical swing classification remains to be tested.

## Edge-on ready pose proposal, 2026-12-10

**Prompt:** Change recentering and orientation to an edge-on racket stance and rerecord the motion dataset.

**Summary:** Traced the Pico and Motion Lab reference frames. Proposed an explicit right-handed ready pose, matching court axes, an isolated training dataset, and separate physical validation.

**Files:** docs/plans/M1-P2-edge-on-ready.md, PROMPT_LOG.md.

**Tests:** 100 light tests passed and docs_check reported zero problems. Documentation proposal only. Implementation awaits owner approval.

## Edge-on ready pose implementation, 2026-12-10

**Prompt:** Approved the edge-on recentering and new Motion Lab dataset plan.

**Summary:** Added an edge-on right-handed recenter frame to the desktop and native SDK. Added isolated edge-on capture and validated profile export in Motion Lab. The firmware build checks the profile's ready convention and the desktop recognizes the edge-on configuration fingerprint.

**Files:** desktop/app.py, desktop/paddle.py, desktop/sources.py, desktop/motion.py, desktop/training.py, desktop/device_schema.py, firmware/sdk/core.hpp, firmware/sdk/motion.cpp, firmware/sdk/main.cpp, tools/build_sdk.py, tests/native_probe.cpp, tests/test_input.py, tests/test_motion.py, tests/test_sdk.py, docs/ref/motion-training.md, docs/plans/M1-P2-edge-on-ready.md, PROMPT_LOG.md.

**Tests:** 104 light tests, 600-frame desktop smoke, and a Pico W build with a synthetic edge-on profile passed. Both COM5 and COM6 delivered raw IMU samples on the current firmware. Fresh physical recordings and deployment remain pending.

## Four-stroke Motion Lab and fresh edge-on data, 2026-12-10

**Prompt:** Show and use only forehand, backhand, smash, and dink in Motion Lab, and try the new recordings.

**Summary:** Limited Motion Lab keys, displayed labels, profile fitting, and validation to the four live strokes. Built a candidate edge-on image using 33 accepted training recordings. Desktop validation and native classifier replay agreed on seven of eight held-out trials. One forehand was rejected as unknown. The other three strokes each scored two of two, with no extra hits or side swaps.

**Files:** desktop/app.py, desktop/render.py, desktop/training.py, docs/ref/motion-training.md, docs/phases/M1-P2-hardware-bringup.md, PROMPT_LOG.md. Candidate artifacts are under logs/sdk-build-edge-on-candidate and logs/motion-training-edge-on.

**Tests:** All 104 light tests and the Pico W candidate build passed. Forehand scored one of two, below the existing 80% per-stroke activation threshold. The candidate was not installed.

## Edge-on hitting-face normal, 2026-12-10

**Prompt:** Flip the Motion Lab normal to the intended hitting side of the paddle.

**Summary:** The edge-on preview and native edge-on firmware use sensor +Z for the signed hitting-face normal. Recenter still uses the same court axes and feature quaternion. Updated prompts describe the +Z face pointing left in the existing physical ready pose.

**Files:** desktop/paddle.py, desktop/training.py, firmware/sdk/core.hpp, firmware/sdk/motion.cpp, firmware/sdk/main.cpp, tests/test_input.py, tests/native_probe.cpp, tests/test_sdk.py, docs/ref/motion-training.md, PROMPT_LOG.md.

**Tests:** 104 light tests passed and the Pico W candidate rebuilt with the existing edge-on profile. The updated image was not installed. The user can verify the normal in Motion Lab after a restart and recenter.

## Deploy edge-on two-player candidate, 2026-12-10

**Prompt:** Flash the current edge-on changes for two-player testing.

**Summary:** Installed the authorized edge-on firmware on COM5 and COM6 in sequence. Both returned on the same ports, reported the candidate profile and edge-on config, and acknowledged their host and controller roles. The candidate uses the flipped face normal and the 33 fresh examples.

**Files:** docs/plans/M1-P2-edge-on-ready.md, PROMPT_LOG.md. Installed artifact: logs/sdk-build-edge-on-candidate/picol_game.uf2.

**Tests:** 104 light tests passed. Live two-player role handshake passed. Physical swing play is pending. The earlier held-out replay recognized seven of eight strokes, with one missed forehand.

## Reset edge-on forehand recordings, 2026-12-10

**Prompt:** Clear forehand data so the next recording session starts fresh.

**Summary:** Archived the 12 edge-on forehand trial files, including two validation trials and one excluded attempt. Verified zero active forehand trials and unchanged counts for the other strokes. Opened Motion Lab on COM5.

**Files:** logs/motion-training-edge-on/archive-forehand-06314302, PROMPT_LOG.md.

**Tests:** 104 light tests passed. No firmware was installed.

## Diagnose rerecorded forehand validation, 2026-12-10

**Prompt:** Explain why only one rerecorded forehand passes validation.

**Summary:** Rebuilt a local profile from eight accepted forehands. All three holdout forehands produced a motion window. Smash scored slightly closer on both misses, with margins of 0.0149 and 0.0066 against a 0.015 minimum, so both were rejected as unknown. Both missed windows exceeded the native stroke-motion thresholds when checked using recorded data. The other strokes passed six of six.

**Files:** PROMPT_LOG.md. Local analysis used the requested edge-on recordings and saved a profile snapshot.

**Tests:** All 104 light tests passed and docs_check reported zero problems. No classifier settings or paddle firmware changed.

## Investigate compact forehand and smash overlap, 2026-12-10

**Prompt:** Explain why compact forehands still fail and whether to rerecord the forehand set.

**Summary:** Compared the current 11 forehand training examples with four holdout forehands. One passed. Forehand was the closest label for all three misses, but the smash score was within the 0.015 confidence margin. Compared ready-frame gyro, early-window acceleration, and separate shape, peak, and duration contributions. The new examples moved all misses toward the correct label, while the short-window features still overlap with smash.

**Files:** PROMPT_LOG.md. Analysis read the requested edge-on trials and did not rewrite them.

**Tests:** 104 light tests passed and docs_check reported zero problems. No classifier settings or firmware changed.

## Reduce peak-speed weight in swing recognition, 2026-12-10

**Prompt:** Weight swing speed less so forehand recognition relies more on swing orientation and direction.

**Summary:** Tested the previous 0.05 peak-speed penalty, four smaller nonzero weights, and zero against the requested edge-on trials. Removed the peak-speed penalty from recognition scoring after zero recovered one additional forehand. Kept speed-based shot power and the existing confidence threshold. The desktop still accepts paddles reporting the previous settings fingerprints.

**Files:** desktop/config.py, desktop/device_schema.py, tests/test_duel.py, PROMPT_LOG.md. The candidate image is under logs/sdk-build-edge-on-no-speed-penalty.

**Tests:** All 104 light tests and the Pico W build passed. Desktop and native replay each recognized 8 of 10 recorded checks: two of four forehands and both trials of each other stroke, with no extra hits. These recordings informed the tuning and independent validation remains pending. The candidate was not installed.

## Compare forehand and smash orientations, 2026-12-10

**Prompt:** Determine whether forehand and smash orientations overlap and whether to rerecord smash.

**Summary:** Compared ready-relative face loft, head elevation, and face direction at the start, peak, and end of recognized motion windows, and 60 ms later. At peak, face loft ranged from -8 to +24 degrees for forehand and +2 to +23 degrees for smash. Both classes also overlapped in head elevation and face direction. The two held-out smashes had greater late face loft than the four held-out forehands, but training examples overlapped at that point. Absolute orientation is not part of the template distance.

**Files:** PROMPT_LOG.md. Analysis read the requested edge-on trials.

**Tests:** 104 light tests passed and docs_check reported zero problems. No classifier or firmware changes.

## Tune edge-on forehand versus smash, 2026-12-10

**Prompt:** Use the new paired examples to better distinguish smash from forehand.

**Summary:** The active edge-on dataset has 13 accepted training forehands and 13 smashes. Both missed forehands already ranked first. Reduced the required score gap from 0.015 to 0.006 only when forehand and smash are the two closest labels in the edge-on profile. An exploratory follow-through pose penalty did not consistently improve replay, so no pose cue was added.

**Files:** desktop/config.py, desktop/motion.py, desktop/device_schema.py, firmware/sdk/motion.cpp, tests/test_duel.py, PROMPT_LOG.md. Exported the profile under logs/motion-training-edge-on and built the candidate under logs/sdk-build-edge-on-paired.

**Tests:** 104 light tests and Pico W build passed. Desktop and native replay both improved from nine to eleven correct on eleven recorded checks with no extra hits. The recordings informed the margin choice, so fresh physical checks are pending. No firmware was installed.

## Install paired forehand and smash profile, 2026-12-10

**Prompt:** Apply the new dataset to run_game for single-player and two-player testing.

**Summary:** Flashed both Pico W paddles sequentially with the edge-on profile and pair-specific margin. COM5 and COM6 reconnected on the same ports and reported the updated profile and configuration fingerprints. The desktop assigned host and controller roles.

**Files:** PROMPT_LOG.md. Installed artifact: logs/sdk-build-edge-on-paired/picol_game.uf2.

**Tests:** 104 light tests, a 240-frame native single-player smoke test on COM5, and a live two-player role handshake passed. Fresh physical swing checks are pending.

## Combine compatible edge-on recordings, 2026-12-10

**Prompt:** Combine previous and current training to cover a wider range of strokes.

**Summary:** Restored nine accepted archived forehand training trials and two separate validation trials into the active edge-on dataset. Checked trial IDs to prevent duplicates. The combined profile contains 51 templates. Earlier face-forward datasets use a different reference convention.

**Files:** logs/motion-training-edge-on, logs/sdk-build-edge-on-combined, PROMPT_LOG.md.

**Tests:** The previous and combined profiles each matched all 13 validation recordings with zero extra hits. Pico W build passed. Fresh physical play remains pending.

## Install combined edge-on profile, 2026-12-10

**Prompt:** Flash the version built from the combined edge-on dataset.

**Summary:** Closed the game to release COM5 and installed the 51-template firmware on COM5 and COM6. Both reconnected and reported the expected profile, configuration and two-player roles.

**Files:** PROMPT_LOG.md and the installed logs/sdk-build-edge-on-combined/picol_game.uf2.

**Tests:** Verified the live host/controller handshake and profile fingerprints. Physical stroke testing remains pending.

## Publish motion detection benchmark, 2026-12-10

**Prompt:** Push the pending changes with the commit message "motion detection benchmark".

**Summary:** Prepared the project changes for origin/master using the repository's existing Git ignore rules.

**Files:** Pending PICOL-ball source, tests, documentation and plans.

**Tests:** Ran the light suite and documentation checker before committing.

## Timing-and-force hit redesign proposal, 2026-12-10

**Prompt:** Analyze the repo and update plan/status. Make hits rely only on swing timing and force (acceleration), forgive early/late swings, add a cute figure holding the paddle, and challenge the design.

**Summary:** Reviewed the native segmenter, DTW recognition, contact timing and renderer. The findings were:
- classifier rejections, not timing, cause most lost hits;
- the 400 ms cooldown after any segment, including rejected ones, may hide the real swing;
- the estimated 50-100 ms display lag exceeds the +/-45 ms Perfect window.

The proposal covers:
- a classifier-free hit path (gyro + dynamic acceleration magnitude power, stroke from swing direction and ball context);
- a swing buffer with graded Perfect/Good/OK/Rescue zones and a latency offset;
- an original chibi player figure;
- owner decisions D1-D7, including confirming the passed demo date.

**Files:** docs/plans/M1-P2-timing-force-hits.md (new), docs/STATUS.md, docs/PLAN.md, docs/milestones/M1-game-demo.md, docs/phases/M1-P2-hardware-bringup.md, docs/NEXT_CHAT.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Documentation only; see the session report for the light suite and docs_check results. No code or firmware changed.

## Timing-and-force hits implementation, 2026-12-10

**Prompt:** "approve" (the timing-and-force hit plan, with the recommended decisions D1-D5 and D7).

**Summary:** Replayed the 64 accepted edge-on recordings, read-only, to set the detector thresholds.
- Every stroke is a takeaway followed by an opposite forward swing, with a median 300 ms between peaks. The old templates captured the takeaway.
- Added `Motion::detect` (gyro-triggered, peak time, dynamic-acceleration magnitude, gyro/acceleration power blend, stroke from court-frame direction sectors).
- Hits no longer need the classifier, which now only sets the HUD label.
- The game buffers swings and picks the latest swing at least 75% as strong as the strongest. It grades Perfect/Good/OK/Rescue from contact + 50 ms and reports TOO EARLY misses. Any swing serves.
- Mirrored all of this in the desktop Match.
- Added original chibi figures (player, CPU, both split-screen players), a closing timing ring and an F3 toggle.
- Frozen legacy config fingerprints keep the installed firmware compatible.

**Files:** desktop/config.py, desktop/device_schema.py, desktop/paddle.py, desktop/game/match.py, desktop/game/shots.py, desktop/render.py, desktop/duel.py, desktop/app.py, desktop/device.py, firmware/sdk/core.hpp, firmware/sdk/motion.cpp, firmware/sdk/main.cpp, firmware/sdk/game.hpp, firmware/sdk/game.cpp, tests/native_probe.cpp, tests/test_sdk.py, tests/test_contact.py, tests/test_gestures.py, tests/test_duel.py, docs (plan, STATUS, M1, P2, NEXT_CHAT, native-runtime, motion-training, log), PROMPT_LOG.md. Build: logs/sdk-build-timing-force.

**Tests:** 113 light tests (9 new), the 600-frame smoke and the Pico W build passed. Screenshots were inspected. The direction rule labels 60/64 recordings, but those recordings informed the thresholds, so this is not independent accuracy. Not flashed; no physical play.

## Install timing-and-force image, 2026-12-10

**Prompt:** "yes" (owner approved flashing logs/sdk-build-timing-force/picol_game.uf2 on both paddles).

**Summary:** Installed with tools/deploy_sdk.py on COM5, then COM6. Both reconnected on their original ports. Both state streams report the new edge-on config fingerprint and the 355e10dc profile, with zero missed samples and zero I2C errors.

**Files:** docs (STATUS, plan, native-runtime, M1, P2, NEXT_CHAT, log), PROMPT_LOG.md. Installed artifact: logs/sdk-build-timing-force/picol_game.uf2.

**Tests:** Live state-stream check on both ports. No code changed. Physical play is pending.

## Fix missed Player 2 hits, 2026-12-10

**Prompt:** The COM6 paddle misses hits even when the timing shows GOOD. Check and fix hit recognition.

**Summary:** The host built relayed Player 2 swings with peak 0 (main.cpp). The new choice rule ignores swings without strength, so every relayed swing was buffered and animated but never hit. The PC-side GOOD grade came from the desktop's own timing check. Changes:
- The controller event now carries the peak.
- duel.py relays it as the 11th peer value.
- The host parses 10 or 11 values; `relayed_swing()` uses the minimum swing peak when the value is missing.
- audio.py accepts 4- or 5-field events.

**Files:** firmware/sdk/game.hpp, firmware/sdk/game.cpp, firmware/sdk/main.cpp, desktop/duel.py, desktop/audio.py, tests/native_probe.cpp, tests/test_sdk.py, tests/test_duel.py, docs plan/log, PROMPT_LOG.md.

**Tests:** 114 light tests passed, including a new relay regression test. The Pico W build passed (logs/sdk-build-timing-force). Not flashed yet.

## Install Player 2 relay fix, 2026-12-10

**Prompt:** "yes flash", then "game was closed now flash".

**Summary:** The first attempt failed because two running game windows held COM5/COM6; the owner closed them. Installed logs/sdk-build-timing-force/picol_game.uf2 on COM5, then COM6. Both reconnected and report the new config, the 355e10dc profile and 5-field swing events (peak included), with zero missed samples and zero I2C errors.

**Files:** docs plan/log, PROMPT_LOG.md.

**Tests:** Live state-stream check on both ports. A physical Player 2 rally check is pending.

## Cleaner graphics and miss-only feedback, 2026-12-10

**Prompt:** Make the graphics cleaner, and give hit feedback only after a hit, so a miss records as a miss instead of a timing grade. (A Bluetooth question was withdrawn.)

**Summary:**
- **Misses:** both engines report misses as plain MISSED; the TOO EARLY text was removed.
- **Split screen:** replaced the raw-swing timing grader with per-player results from host hit/miss reports (stroke and grade, or MISS).
- **Solo:** device mode takes the stroke name from the swing-direction event; the classifier label is F1-only.
- **Graphics:** court and net are supersampled 2x; ball, heads and hands anti-aliased. The HUD has a score panel, one fading grade message and a last-hit chip. Rally heat, aim preview and paddle normal are F1-only; Motion Lab keeps the normal.

**Files:** desktop/render.py, desktop/duel.py, desktop/device.py, desktop/game/match.py, firmware/sdk/game.cpp, firmware/sdk/game.hpp, tests/test_contact.py, tests/test_duel.py, tests/test_sdk.py, docs plan/native-runtime/log, PROMPT_LOG.md.

**Tests:** 114 light tests, the 600-frame smoke and the Pico W build passed. Screenshots of hit and miss states were inspected. The firmware text revert is not installed; the desktop shows MISSED either way.

## Install MISSED text revert, 2026-12-10

**Prompt:** "flash".

**Summary:** Confirmed no game held the ports. Installed logs/sdk-build-timing-force/picol_game.uf2 on COM5, then COM6. Both reconnected and report the new config, the 355e10dc profile and 5-field events, with zero missed samples and zero I2C errors.

**Files:** docs plan/log, PROMPT_LOG.md.

**Tests:** Live state-stream check on both ports.

## Gameplay graphics review, 2026-12-10

**Prompt:** Analyze the current renderer and improve pixelation, headband placement and three-dimensional appearance.

**Summary:** Inspected the solo and split-screen drawing paths and a fresh 1280 by 720 demo frame. Documented the flat band geometry, offset rear hair and direct-resolution moving details. Proposed localized supersampling, fitted headbands, shared lighting and contact shadows.

**Files:** docs/plans/M1-P2-gameplay-graphics.md, PROMPT_LOG.md. Local baseline image under logs/visual-polish-before.png.

**Tests:** The 600-frame smoke test passed. Renderer implementation awaits plan approval.

## Implement gameplay graphics polish, 2026-12-10

**Prompt:** Approved the shared solo and split-screen graphics plan.

**Summary:** Rendered curved headbands around shaded heads, smoothed player artwork at its projected size, adjusted arms and shoes, and added court lighting, mesh, net post highlights, contact shadows and shaded pickleballs.

**Files:** desktop/court_art.py, desktop/render.py, docs/plans/M1-P2-gameplay-graphics.md, PROMPT_LOG.md. Comparison frames are under logs/graphics-*.

**Tests:** All 114 light tests and 600-frame demo smoke passed. Inspected solo and split-screen renders. Warm headless median draw times for the ready scene were 0.89 ms and 1.32 ms respectively. Live play on the physical display remains pending.

## Plan out shots, net play and a ball-spin brief, 2026-12-10

**Prompt:** Let bad timing or position send the ball out, add net play so short balls lead to volley rallies at the kitchen, and write a Codex brief for a ball-spin animation without overlapping files.

**Summary:** Wrote the gameplay proposal (spray from the timing-zone error and the contact offset, kitchen-line volleys with the two-bounce rule, CPU net play) with owner decisions D1-D5. Wrote a Codex brief for a visual-only spin that owns `Renderer.ball()`, `ball_art()`, a new `desktop/ball_spin.py` and its test. The gameplay work stays out of the rendering files.

**Files:** docs/plans/M1-P2-out-shots-net-play.md, docs/plans/M1-P2-ball-spin-codex.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Docs only; docs_check reported 0 problems. No code changed.

## Implement out shots and net play, 2026-12-10

**Prompt:** "approve" (the out-shots and net-play plan, D1-D5 as recommended).

**Summary:**
- Mis-hit spray from the timing error past the Good window and from off-center contact, in both engines. It pushes OK/Rescue shots wide or long and flattens early hits; the net assist stops at spray 0.5. Perfect/Good are clamped in.
- Short landings bring both sides to the kitchen line. From shot 3, a side at the line volleys balls crossing its plane at 0.35-2 m. Lobs send it back. The CPU dinks or drives flat when anyone is at the net.
- Fixed two problems found in simulation:
  - the paddle fell behind fast balls after contact, so well-timed late swings were MISSED (it now keeps pace in the late window);
  - flat shots clipped the net despite the clearance check (3 cm margin added).
- Kept the installed firmware's fingerprint accepted.

**Files:** desktop/config.py, desktop/game/physics.py, desktop/game/shots.py, desktop/game/match.py, desktop/device_schema.py, firmware/sdk/game.hpp, firmware/sdk/game.cpp, tools/build_sdk.py, tests/native_probe.cpp, tests/test_net_play.py (new), tests/test_sdk.py, tests/test_gestures.py, docs (plan results, STATUS, phase, native-runtime, NEXT_CHAT, log), PROMPT_LOG.md.

**Tests:**
- 124 light tests and the 600-frame smoke test pass. The Pico W build `logs/sdk-build-net-play` passes with a matching config fingerprint.
- Simulated-player and rendered-frame checks were done in the scratchpad.
- Not flashed; physical play pending.

## Install the net-play image, 2026-12-10

**Prompt:** "flash"

**Summary:** Installed `logs/sdk-build-net-play/picol_game.uf2` on COM5, then COM6, with `tools/deploy_sdk.py`. Both report config 152c86e4, profile 355e10dc and 5-field events, with zero missed samples, I2C errors and game overruns.

**Files:** docs/STATUS.md, docs/NEXT_CHAT.md, docs/phases/M1-P2-hardware-bringup.md, docs/plans/M1-P2-out-shots-net-play.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Device state streams verified. Physical play pending.

## Wider shot angles, 2026-12-10

**Prompt:** "add some more angle to the ball and game logic so its possible to hit the ball out"

**Summary:**
- Timing pull is 7 m/s (was 4). Perfect/Good may angle to 0.3 m inside the sideline (`SAFE_SIDE`), was a third of the width.
- Sideways spray is 3.5 m (was 2.5), so EARLY/LATE hits beyond about 0.3 s go out wide. Perfect/Good still stay in.
- CPU shots aim within +/-2.8 m.
- The previous net-play fingerprint stays accepted.

**Files:** desktop/config.py, desktop/game/shots.py, firmware/sdk/game.cpp, desktop/device_schema.py, tests/test_net_play.py, docs (plan revision, STATUS, native-runtime, NEXT_CHAT, log), PROMPT_LOG.md.

**Tests:**
- 124 light tests, 600-frame smoke and the Pico W build pass.
- Simulated own-OUT points per 400: 0 / 60 / 206 at timing s.d. 0.08 / 0.15 / 0.25 s.
- Not flashed.

## Install the wider-angle image, 2026-12-10

**Prompt:** "flash"

**Summary:** Installed `logs/sdk-build-wide-angles/picol_game.uf2` on COM5, then COM6. Both report config 9b4e81d1, profile 355e10dc and 5-field events, at about 199 Hz, with zero missed samples, I2C errors and game overruns.

**Files:** docs/STATUS.md, docs/NEXT_CHAT.md, docs/plans/M1-P2-out-shots-net-play.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Device state streams verified. Physical play pending.

## Plan deep smashes and swing pace, 2026-12-10

**Prompt:** "add some game logic so smash at the backline goes into the net. add some more speed tracking based on how fast the paddle accelerates, so you can hit balls faster or maybe deeper in the court"

**Summary:** Wrote a plan with owner decisions D1-D4:
- a smash label nets by contact depth (always from 5.8 m, partly from 4.5 m);
- pace from peak swing acceleration adds depth and flattens the arc, while Perfect/Good still clear the net and land in;
- the CPU misses more on fast balls;
- Player 2 acceleration is relayed.

**Files:** docs/plans/M1-P2-smash-depth-pace.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Docs only; docs_check run. No code changed.

## Implement deep smashes and swing pace, 2026-12-10

**Prompt:** "approve" (plan M1-P2-smash-depth-pace, D1-D4 as recommended).

**Summary:**
- A smash label nets by contact depth, whatever the timing: always from 5.8 m, partly from 4.5 m.
- Pace from peak swing acceleration adds up to 1.2 m of depth and flattens the arc; Perfect/Good still clear the net and stay in.
- The CPU misses up to 15% more on fast balls.
- The snapshot event and the peer relay carry acceleration, so Player 2 gets pace too.
- The installed fingerprint stays accepted.

**Files:** desktop/config.py, desktop/paddle.py, desktop/game/shots.py, desktop/game/match.py, desktop/duel.py, desktop/audio.py, desktop/device_schema.py, firmware/sdk/game.hpp, firmware/sdk/game.cpp, firmware/sdk/main.cpp, tests/native_probe.cpp, tests/test_smash_pace.py (new), tests/test_duel.py, tests/test_difficulty.py, tests/test_gestures.py, docs (plan results, STATUS, phase, native-runtime, NEXT_CHAT, log), PROMPT_LOG.md.

**Tests:**
- 129 light tests, the 600-frame smoke test and the Pico W build `logs/sdk-build-smash-pace` pass, with a matching fingerprint.
- Simulation: median 29 km/h for soft swings and 36 km/h for snappy ones.
- Not flashed.

## Install the smash-and-pace image, 2026-12-10

**Prompt:** "flash"

**Summary:** Installed `logs/sdk-build-smash-pace/picol_game.uf2` on COM5, then COM6. Both report config 4f4d0079, profile 355e10dc and 6-field events, at about 198 Hz, with zero missed samples, I2C errors and game overruns.

**Files:** docs/STATUS.md, docs/NEXT_CHAT.md, docs/phases/M1-P2-hardware-bringup.md, docs/plans/M1-P2-smash-depth-pace.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Device state streams verified. Physical play pending.

## Plan 2v2 and a two-ball option, 2026-12-10

**Prompt:** "now add a 2v2 mode where both players vs 2 cpus. also add a difficulty option to choose to play with 1 ball or 2 balls"

**Summary:** Wrote a plan with owner decisions D1-D6:
- per-ball `Flight` state and player slots in both engines, keeping solo parity;
- 2v2 on one shared screen with a half-court split and serving rotation;
- a second ball put in by the CPU, where the first dead ball ends the point;
- a backward-compatible `extra` snapshot object and a `mode` command;
- coordination with the Codex ball-spin brief (`ball.slot`).

**Files:** docs/plans/M1-P2-doubles-two-balls.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Docs only; docs_check run. No code changed.

## Implement 2v2 and the two-ball option, 2026-12-10

**Prompt:** "dont need a swap s option. 2 ball point ends when both balls go out, point goes to team that won both balls, otherwise tie. approve the changes"

**Summary:** Implemented plan M1-P2-doubles-two-balls with the owner's changes:
- both engines keep the active ball, near player and CPU in their fields and swap spares in, so solo play is unchanged;
- two balls: the CPU puts the second ball in 1.2 s after the serve; every swing is offered to each incoming ball; a point ends when both balls are dead, and only a sweep scores (a split is a TIE);
- 2v2: the landing half picks the receiving player or CPU, serves rotate between teams and teammates, and each player has its own net position;
- firmware `mode` command, link flag and team swing routing, and an optional `extra` snapshot object;
- desktop decoder, `scene()`-based drawing of up to four figures and two balls with a ring per ball, menu option 3 and a B ball toggle, demo `--team --balls 2`;
- a note in the Codex brief to key spin state by `ball.slot`.

**Files:** firmware/sdk/game.hpp, firmware/sdk/game.cpp, firmware/sdk/main.cpp, desktop/game/match.py, desktop/game/physics.py, desktop/paddle.py, desktop/config.py, desktop/device.py, desktop/device_schema.py, desktop/render.py, desktop/duel.py, desktop/app.py, tests/native_probe.cpp, tests/test_doubles.py, docs (plan, Codex brief, ref, STATUS, NEXT_CHAT, log), PROMPT_LOG.md.

**Tests:**
- 144 light tests pass, including solo parity and per-ball native parity in the new modes.
- The 600-frame smoke test passes in all four demo modes.
- `logs/sdk-build-doubles` builds (config 50d986af).
- A 20-minute simulation was run per mode.
- Not flashed.

## Install the 2v2 and two-ball image, 2026-12-10

**Prompt:** "flash"

**Summary:**
- Installed `logs/sdk-build-doubles/picol_game.uf2` on COM5, then COM6. Both report config 50d986af and profile 355e10dc, at about 199 Hz, with zero missed samples, I2C errors and overruns at idle.
- On-board benchmark: the worst game update took 6.0 ms with two balls and 5.7 ms with one, against a 10 ms budget with no overruns. 2-3 IMU samples were missed per 10 s of benchmark.
- The mode was restored to solo with one ball afterwards.

**Files:** docs/STATUS.md, docs/NEXT_CHAT.md, docs/phases/M1-P2-hardware-bringup.md, docs/plans/M1-P2-doubles-two-balls.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Device state and the benchmark were read over USB. Physical play is pending.

## Fix the 2v2 view showing only the court, 2026-12-10

**Prompt:** "when i try to 2v2 option, only the court hsows up. eveyrthing else it missing. can you fix it"

**Summary:**
- **Cause:** firmware reports role "host" only in paddle-against-paddle mode (`game.versus`), so a 2v2 host said "solo". The desktop never saw the boards as paired: the view stopped after the court, P2's swings weren't relayed, and Enter couldn't start.
- **Desktop fix:** `Endpoint.receive` treats a 2v2 "solo" report as "host". It works with the installed image.
- **Firmware fix:** report "host" whenever linked, built as `logs/sdk-build-doubles-host`.
- **Regression test:** a test board now mimics the firmware's role report. It fails without the fix.

**Files:** firmware/sdk/main.cpp, desktop/duel.py, tests/test_doubles.py, docs/plans/M1-P2-doubles-two-balls.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:**
- 144 light tests pass.
- The Pico build passes.
- Not flashed. I couldn't probe the real boards, because the game held COM5/COM6.

## Install the 2v2 host-role fix, 2026-12-10

**Prompt:** "yes make sure everyhting is up to date and ready for testing"

**Summary:**
- Installed `logs/sdk-build-doubles-host/picol_game.uf2` on COM5, then COM6. Both report config 50d986af and profile 355e10dc, at about 199 Hz, with zero missed samples, I2C errors and overruns.
- With the desktop relay code, the real boards paired in 2v2: COM5 reports host and mode team, COM6 reports controller.
- The 2v2 view rendered from the real state shows all four players, the score and the serve prompt.
- The boards were left in solo with one ball.

**Files:** docs/STATUS.md, docs/NEXT_CHAT.md, docs/phases/M1-P2-hardware-bringup.md, docs/plans/M1-P2-doubles-two-balls.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:**
- 144 light tests pass.
- The device check and the real-board 2v2 pairing check were run.
- Physical play is pending.

## Push, then plan a venue with an audience, 2026-12-10

**Prompt:** "push the current state of the project with comment \"added 2v2 and 2 balls, updated graphics\"", then "can you add some pikcleball details to the backgorund during play like an audience in hte stands? what else can we do to improve the project"

**Summary:**
- Committed all PICOL-ball changes as 6142d8b on a new branch `picol-2v2-two-balls` (not master) and pushed it.
- Wrote plan M1-P2-venue-audience: cached stands with seated spectators, a crowd that reacts to points, court-side props, optional procedural applause, and an F4 toggle. It does not overlap the Codex ball-spin brief.
- Suggested next improvements in chat.

**Files:** docs/plans/M1-P2-venue-audience.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:** Docs only; docs_check was run.

## Implement the venue with an audience, 2026-12-10

**Prompt:** "approve the graphics changes"

**Summary:** Implemented plan M1-P2-venue-audience with D1-D4 as recommended:
- new `desktop/venue_art.py` with seeded stands and spectators, banner, umpire chair, bench and ball basket, and light towers;
- cached crowd-arm overlays for a staggered cheer or groan, and a dark fade so the score bar stays clear;
- `Renderer` builds plain and venue backgrounds; `background` is now a property, and `backdrop()` adds the crowd reaction;
- split screen uses `backdrop()` too; F4 toggles the venue and the crowd sound;
- crowd sound is generated in code at startup (`audio.crowd_clip`);
- the Codex brief notes the changed `render.py` methods.

**Files:** desktop/venue_art.py, desktop/render.py, desktop/audio.py, desktop/app.py, desktop/device.py, desktop/duel.py, tests/test_venue.py, docs/plans/M1-P2-venue-audience.md, docs/plans/M1-P2-ball-spin-codex.md, docs/STATUS.md, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:**
- 149 light tests pass.
- The 600-frame smoke test passes in all four demo modes.
- Frames inspected: solo ready, cheer, split screen, 2v2 and the menu.
- Backdrop timing: 0.13 ms idle and 0.30 ms while cheering.
- Not checked on the physical display or with audio hardware.

## Move the timing grade below the court, 2026-12-10

**Prompt:** "can you move the big green PERFECT (or other swing grade) to be in the space below the court so it isnt covering the other side players"

**Summary:**
- `Renderer.hud()` now draws the big grade and point-result text in the space between the near baseline and the control buttons; the new `_grade_slot()` finds that space from the camera.
- In the tighter fitted 2v2 view the text shrinks to fit, down to at least 55%.

**Files:** desktop/render.py, docs/log/2026-12.md, PROMPT_LOG.md.

**Tests:**
- 149 light tests pass.
- The 2v2 two-ball smoke test passes.
- Frames checked: solo and 2v2.

## Render ball spin, 2026-12-10

**Prompt:** Pick up the project handoff. Implemented the Codex-owned ball-spin brief.

**Summary:** Inferred visual rotation from consecutive projected-view court positions per ball slot. Drew 40 rotating spherical holes on a cached shaded base and preserved the ball size, trail, shadow and timing highlight.

**Files:** desktop/ball_spin.py, desktop/court_art.py, desktop/render.py (ball only), tests/test_ball_spin.py, ball-spin plan and session log.

**Tests:** Five new tests and 600-frame smoke passed. Three other assertions failed in the full 154-test run (smash preview, stroke sectors and smash long-shot outcome). Saved solo and split comparison frames. Median ball draw time was 0.084 ms.

## Smash overhit instead of net, 2026-12-10

**Prompt:** "it made a perfect smash when up at the net lose by hitting into the net. can you find why and fix it? also make the smashes only go out if you hit it too hard rather than any smash at the back or somehow make the smash vs forehand detection more distinct because often hitting forehand at the back gets detected as smash"

**Summary:** Cause: the deep-smash rule drove every smash contacted from 4.5 m back into the net, whatever the timing; a lob had pushed the contact deep. Replaced it in both engines with an overhit rule: a deep smash flies long only when the swing pace is above SMASH_OVERHIT_PACE (about 2.2 g). Narrowed the smash direction sector to -125..-65 deg. Built and, on owner approval, installed the new Pico image on COM5 and COM6; added the installed config id to LEGACY_CONFIG_IDS.

**Files:** desktop/config.py, desktop/game/shots.py, desktop/game/match.py, firmware/sdk/game.cpp, desktop/device_schema.py, tests/test_smash_pace.py, tests/test_difficulty.py, tests/test_sdk.py, smash-depth-pace plan, native-runtime ref, STATUS, session log.

**Tests:** 154 light tests pass (native parity included); 600-frame smoke passes in solo, two balls, 2v2 and 2v2 two balls. Simulated 560 Perfect/Good smashes: 0 net. Pico W build passes.

## Sky and solo window parity, 2026-12-10

**Prompt:** "add sky color to the rest of the background and maybe some clouds or sun. update the 1 v cpu to also be like the other modes where you can full screen, make sure all the other features match"

**Summary:** New desktop/sky_art.py draws a blue sky, sun, clouds, a tree line and grass into the cached background, kept clear of the HUD; the venue concourse is now paved grey and the top shade also covers the plain view. Solo now reuses the menu's resizable window (duel.window) instead of opening a fixed 1280x720 SCALED window, rebuilds the renderer when the window size changes (maximize, resize, F11), and Esc returns to the menu as in the relayed modes. F11 works on the menu; the hint line lists F11 and "Esc menu".

**Files:** desktop/sky_art.py (new), desktop/render.py, desktop/venue_art.py, desktop/duel.py, desktop/device.py, tests/test_device.py, tests/test_venue.py, venue plan, native-runtime ref, session log.

**Tests:** 157 light tests pass (2 new solo-window tests, 1 new sky test, 1 updated score-bar contrast test); 600-frame smoke passes in all four demo modes. Checked frames: solo, plain (F4), split screen, menu, 1920x1080.

## 2v2 hit boxes, solo zoom, versus two-ball plan, 2026-12-10

**Prompt:** "in 2 v 2 cpu, can you add the hit analysis box for player 2 on the bottom right as well? can you also make the player v player mode support 2 balls so each player serves one ball", then "in 1 player v cpu mode, make the field of view zoom in as close as in the other modes"

**Summary:** The renderer now keeps the last hit or miss per seat. A hit goes to the seat whose paddle flash is freshest; a miss goes to the seat whose ball stopped coming to it. In 2v2, P1's box is bottom left and P2's bottom right, using P2's relayed stroke label. Solo uses the fitted court zoom (fit_viewport) like the split and 2v2 views. The serve prompt moved under the score bar on a panel, so it no longer covers the far players. Two balls in player vs player needs a fixed court instead of turning it per hit, so a plan (M1-P2-versus-two-balls) was written for approval; no engine code yet.

**Files:** desktop/render.py, desktop/duel.py, desktop/device.py, tests/test_doubles.py, docs/plans/M1-P2-versus-two-balls.md (new), STATUS, native-runtime ref, session log.

**Tests:** 158 light tests pass (1 new hit-box attribution test); smoke passes in solo and 2v2 two balls. Checked solo (old vs new zoom) and 2v2 frames with both hit boxes.

## Two balls in player vs player, 2026-12-10

**Prompt:** "approve" (plan M1-P2-versus-two-balls, D1-D4 as recommended).

**Summary:** Two-ball versus simulates each ball in the frame of the player it flies to. Seat 1 is P2, so P2's relayed swings use the existing player hit code; a hit mirrors the ball into the other player's frame instead of turning the court. Per-ball serve waiting lets both players serve their own ball. A waiting serve takes that player's swing before an incoming ball, and a player who has not served is served for SERVE_AUTO_S (3 s) after the other's serve. Winners are reported as P1/P2, and only a sweep scores. The Pico snapshot reads a copy converted to P1's frame and adds `extra.serve`. The desktop split view draws both balls, per-player rings and per-player hit/miss boxes, and the menu's ball count now applies to 2 Players. The Python twin mirrors the two-ball form; one-ball versus is still native only.

**Files:** firmware/sdk/game.hpp, firmware/sdk/game.cpp, firmware/sdk/main.cpp, desktop/game/match.py, desktop/duel.py, desktop/config.py, desktop/device_schema.py, tests/native_probe.cpp, tests/test_doubles.py, versus plan, native-runtime ref, STATUS, session log.

**Tests:** 164 light tests pass (6 new: serves, auto-serve, serve priority, player scoring, results per player, menu to split view; native parity extended to two-ball versus). The 600-frame smoke passes in all four demo modes, and the Pico W build passes (`logs/sdk-build-versus-two-balls`, config 048c8f48). Installed on COM5 and COM6 on owner approval ("flash"). Two-ball versus on-board benchmark: game max 5.6 ms, busy 7.5 ms, 2 missed IMU samples in 22 s, 0 overruns.

## Two-ball versus point banner, 2026-12-10

**Prompt:** "in player v player 2 ball mode can you add the bold text saying whether the result of a point was a winning point or a tie"

**Summary:** Factored the HUD's large grade text into Renderer.banner (below the court, shrink to fit, fade out). In two-ball paddle vs paddle each half shows the point result from that player's side: WINNING POINT! (green), POINT TO PLAYER n (red) or TIE - NO POINT (amber), for as long as the firmware's point message lasts.

**Files:** desktop/render.py, desktop/duel.py, tests/test_doubles.py, versus plan, session log.

**Tests:** 165 light tests pass (1 new); smoke passes in solo and 2v2 two balls. Checked rendered frames for a P1 point and a tie.

## Auto full screen after picking a mode, 2026-12-10

**Prompt:** "can you auto full screen after a mode is selected?"

**Summary:** choose_mode calls go_fullscreen() when the menu returns solo, two players or 2v2. It toggles full screen only if the window is not already full screen, ignores drivers that cannot (headless tests), and can be turned off with AUTO_FULLSCREEN in desktop/config.py. F11 still switches back to a window, and Esc keeps the window state when returning to the menu.

**Files:** desktop/duel.py, desktop/config.py, tests/test_duel.py, native-runtime ref, session log.

**Tests:** 166 light tests pass (1 new).

## Maximize instead of full screen, 2026-12-10

**Prompt:** "instead of entire full screen, can you do instead the windowed version where it covers the full screen but the windowed bar is still at the top?"

**Summary:** Replaced go_fullscreen with maximize(). When a mode is picked, it maximizes the shared window through pygame-ce's Window API, with that call's deprecation warning silenced, or through the Windows ShowWindow call as a fallback. A full-screen window (F11 or --fullscreen) is left as it is. The config flag is now AUTO_MAXIMIZE.

**Files:** desktop/duel.py, desktop/config.py, tests/test_duel.py, native-runtime ref, session log.

**Tests:** 166 light tests pass (test updated). A real window went from 1280x720 to 2560x1369 on the 2560x1440 display, not full screen.

## Paddles not registering, 2026-12-10

**Prompt:** "none of the paddles are registering on the COM ports."

**Summary:** Windows listed both boards (COM5, COM6). The desktop expected config fingerprint de00b6dd, because AUTO_MAXIMIZE was added to desktop/config.py after the build, but the paddles report 048c8f48, so every packet was rejected. Added the installed fingerprint to LEGACY_CONFIG_IDS; no firmware change.

**Files:** desktop/device_schema.py, session log.

**Tests:** 166 light tests pass. The real boards paired through the relay code: COM5 host and COM6 controller, both 048c8f48.

## Stroke sounds per hitter, 2026-12-10

**Prompt:** "check the sounds so each stroke plays the right sound. i played a 2v2 and some smash and dink were playing forhand and backhand sounds"

**Summary:** Cause: in 2v2 the relay played recorded_stroke(host packet), P1's latest swing label, for every hit, including P2's and the CPUs'. In two-ball solo, a player hit on ball 2 played the generic sound, because the label was chosen from ball 1's receiver. New audio.hitter/hit_stroke find the seat whose contact flash is fresh, which the game sets at contact, and play that player's own label: the host's event for P1, the relayed label for P2. A CPU hit gets the generic sound, and a serve sounds as the forehand/backhand the game plays (as_played). Used by solo (device.py), the relay (team and two-ball versus; one-ball versus keeps its court-turn rule) and the keyboard demo.

**Files:** desktop/audio.py, desktop/duel.py, desktop/device.py, desktop/app.py, tests/test_doubles.py, session log.

**Tests:** 168 light tests pass (2 new: snapshot hits per seat, CPU and serve; a desktop 2v2 rally where P2's smash sounds as a smash). The 600-frame smoke passes in all four demo modes.

## Report site: Dec 10 benchmark story, 2026-12-10
**Prompt:** Pull the latest code and update the project web page for the demo showcase. Keep the scroll-driven design and apply the same changes to the portfolio page.
**Summary:** Added a scroll story to `report/web` (#gate, "Not every twist is a swing"). It shows the edge-on ready pose, the forehand/backhand stroke check (12 degree sweep or 45 ms of acceleration change of 0.12 g or more), the forehand/smash margin, the removed peak-speed term, and the 8 of 10 recorded checks with no extra hits. Updated the intro, matching equation, what-runs-where table (audio), tricky parts, what-did-not-work, accuracy card, test counts (104) and conclusions. Published with `tools/publish_portfolio.py`.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio picolball.html and assets/picolball/report.{css,js} (not committed).
**Tests:** `node --check report.js` passed. Headless Chrome at 1280 and 500 px: every phase of the new story renders, no script errors, no sideways scrolling. Python light tests not run (web-only change; Windows venv).

## Report site: owner review fixes and Dec 10 gameplay, 2026-12-10
**Prompt:** Fix the reversed stroke animations; replace the 3D high-level design view with 2D diagrams; fill team names and netids; better section titles; question whether the background math is implemented; use the latest data; drop patents and trademarks; remove the button and schematic TODOs; PLA filament; describe Lab 3's influence; make the results understandable. Then pull the merged master and include its changes.
**Summary:** Verified that all four background equations are implemented in `firmware/sdk/motion.cpp` and `game.cpp`, and replaced the MathML cards with plain explanations plus the real code lines. Swapped each stroke's start and end angles. Replaced the 3D pipeline with a scroll-driven 2D block diagram (wide and phone layouts). Rewrote the Dec 10 story around the change to timing-and-force hits, updated the timing zones (Perfect/Good/OK/Rescue), and added a 2D game-modes court story (solo, versus, 2v2, two balls, net play, venue). Replaced the 3D results bars with plain stat tiles and question-style result cards. Added numbered chapter titles, names and netids, task table from commit history, PLA, Lab 3 influence, and a wiring diagram without the button. Removed patents and trademarks. The committed training data is still the 33 face-forward trials; the edge-on recordings are on the lab PC and not in git.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio picolball.html and assets/picolball/report.{css,js} (not committed).
**Tests:** `node --check report.js` passed. Headless Chrome at 500 and 1280 px: every new story phase checked by screenshot, no script errors, no sideways scrolling. Python light tests not run (web-only change).

## Report site: live rally walkthrough, 2026-12-10
**Prompt:** Add a presentation section that steps through an actual game: what runs on the Picos vs. in Python on the desktop, how physics is computed on the Pico, how swings are detected, and how players automatically move to the ball.
**Summary:** Added a scroll story (#rally, "One rally, step by step") after the game story, with a nav link. A JS port of `ball_step`, `solve_launch` and the contact rule (firmware constants) simulates one point on side and top court views. Ten steps: clocks, CPU shot, contact prediction, paddle auto-move, flight and net check, bounce, swing detection (gyro inset), timing grade and return, snapshot to the PC (50 ms late copy), CPU reply. A Pico (C++) vs PC (Python) panel lights the active tasks and shows the real code for each step. Also fixed double-spaced code blocks in the math cards.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio picolball.html and assets/picolball/report.{css,js} (not committed).
**Tests:** `node --check report.js` passed. Headless Chrome at 500 and 1280 px: every step screenshotted, no script errors, no sideways scrolling.

## Bleachers to the screen edge, 2026-12-10
**Prompt:** extend the bleachers background so it continues to the edge of the screen
**Summary:** The side stands ended halfway down the court and only reached part of the way out, so the bare concourse and the tree line showed beside and below them. In desktop/venue_art.py:
- The side stands now have 5 rows (was 3).
- They run from the back stands (`SIDE_FAR_Y`) to 6 m past the near baseline (`NEAR_Y`), which is below the bottom of every view.
- A low outer wall (`WALL_Z`, just above the top row) hides the ground beyond them, and the sky, sun and clouds still show above.
- The back stands are widened to the stands' outer edge (`OUTER_X`) to close the far corners.
- The light towers moved just outside the walls and are drawn before them, so the walls hide their bases.

There are 462 spectators (was 177). The view rebuilds once per window size: about 140 ms at 1280x720 and 570 ms at 2560x1369.
**Files:** desktop/venue_art.py, docs/plans/M1-P2-venue-audience.md, docs/log/2026-12.md, PROMPT_LOG.md.
**Tests:** 168 light tests pass. The 600-frame smoke passes in all four demo modes. Checked rendered frames: solo and 2v2 at 1280x720 and 2560x1369, and split panes at 640x720.

## Report site: light mode and presentation cleanup, 2026-12-10
**Prompt:** Remove all orange TODO boxes and the draft label; make the dink swing go from low to high; explain the highlighted tasks in the rally panel; drop the drift animation, the time-warping animation, the 3D-print scroll animation and printer video, the results and "what the numbers mean" sections, and the registers; switch to light mode with single-hue gradient text; no "Dec 10" wording; redo the swing story with a paddle next to the data; verify the SAVED! timing zone; two players at most; shorter tradeoffs and lessons; a "what runs where" diagram; C instead of C++; spell out Dynamic Time Warping; Pico W chosen because it was the pinless board.
**Summary:** Rewrote `report.css` for a light theme (hero video stays dark) with one blue gradient for accent text, chapter numbers and progress bars. New "From swing to shot" story: a top-view paddle turns with a sketched turn-speed trace (takeaway, then forward swing; the game ignores the takeaway and hits at the forward-swing peak), then pace, then a direction wheel (smash -125..-65 degrees, dink 55..113, else forehand or backhand). Timing zones now read PERFECT, GOOD, EARLY/LATE, SAVED!, MISSED, matching `firmware/sdk/game.cpp`. The dink swing now rotates the opposite way to the smash. Removed the drift, DTW-links, 3D-print scroll and results stories. Added a highlight key to the rally panel and a two-box Pico/PC architecture diagram. Flow node renamed to "Match / Dynamic Time Warping".
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio picolball.html and assets/picolball (not committed).
**Tests:** `node --check report.js` passed. Headless Chrome at 1280 and 500 px: changed stories screenshotted, no script errors, no sideways scrolling. Python light tests not run (web-only change).

## Report site: C emphasis and plain-language borrowed code, 2026-12-11
**Prompt:** Change every ".cpp" to ".c" on the site; emphasise the parts written in C over the Python GUI; explain the Mahony filter and Dynamic Time Warping simply; label the Python libraries clearly in borrowed code; remove the MicroPython note from "What did not work"; remove the "Why a paddle" section; add drift and gyroscope lessons.
**Summary:** File names shown on the site now read main.c, motion.c and game.c, and the rally code snippets drop C++-only prefixes. The intro, tradeoffs card and "what runs where" diagram now say the core of the project is C on the Pico W and the PC (Python) is display only. Borrowed code separates the C library (Pico SDK) from the Python libraries (PC only) and gives one-line explanations of the Mahony filter and Dynamic Time Warping. Removed the MicroPython entry and the "Why a paddle" section (the Design nav link now goes to the block diagram). Added the "Drift is crazy" and "Gyroscopes are hard (again)" lessons.
**Files:** report/web/index.html, report/web/report.js, PROMPT_LOG.md; portfolio picolball.html and assets/picolball/report.js.
**Tests:** `node --check report.js` passed. Headless Chrome at 1280 and 500 px: no script errors, no sideways scrolling; build section screenshotted.

## Report site: SDK reference title, 2026-12-11
**Prompt:** Shorten the "Pico-series C/C++ SDK" reference to "Pico C SDK".
**Summary:** Renamed the reference; the site no longer mentions C++.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio picolball.html.
**Tests:** Text-only change; checked the new title appears once in both pages.

## Report site: course-submission copy, 2026-12-12
**Prompt:** Make the report compliant with the ECE 5730 final-report rubric and submission rules, mark each required section in big text, keep the current site unchanged, publish a separate picolball_submission.html to the portfolio for testing, and avoid embedded videos.
**Summary:** New `tools/build_submission.py` (+ `tools/submission.css`) builds `report/submission/zk67_adl94_qh229/` and its zip from `report/web/index.html`. It replaces videos with poster images, adds a report map and big "required report section" boxes with rubric labels, and adds rationale and sources, background math (orientation, swing detection, timing, pace, stroke direction, ball physics, aiming, player motion, Dynamic Time Warping), patents/copyrights/trademarks, a results section (Dec 4 two-board benchmark, Dec 10 worst game update, tests, accuracy, safety, usability), IP questions, a fuller AI-use discussion, embedded firmware and PC program listings, a schematic appendix and vendor links. It also writes the portfolio test copy. `report.js` now tolerates a missing hero video.
**Files:** tools/build_submission.py, tools/submission.css, report/web/report.js, .gitignore, PROMPT_LOG.md; portfolio picolball_submission.html, assets/picolball_submission/, assets/picolball/report.js.
**Tests:** `node --check report.js` passed. Headless Chrome at 1280 and 500 px on the submission folder and the portfolio copy: no script errors, no broken images, no sideways scrolling; every in-page link resolves; all filenames alphanumeric/underscore; zip 3.1 MB, 15 files.

## Report site: hero wording and scroll indicator, 2026-12-12
**Prompt:** Make the scroll indicator much larger on both pages; use the owner's exact wording for the hero sound bite ("Pickleball!... but on the Pico, so…Pico-ball") and the Meet / Inside / Play captions; drop the "Rubric item:" prefix on the submission's blue labels.
**Summary:** The scroll hint is now a large blue pill with a bouncing arrow (white on the dark hero), shown on phones too, below the pills. Hero sound bite and captions replaced verbatim. Submission labels show only the rubric item names. Rebuilt the submission folder/zip and both portfolio pages.
**Files:** report/web/index.html, report/web/report.css, tools/build_submission.py, PROMPT_LOG.md; portfolio picolball.html, picolball_submission.html and their assets.
**Tests:** Headless Chrome screenshots of the hero (1280 px) and two stories (1280 and 500 px).

## Report site: Pico(l)-ball name, intro summary, Raspberry Pico, 2026-12-12
**Prompt:** Rename the project to Pico(l)-ball; new Meet caption; say "Raspberry Pico" instead of "Pi Pico W" except in the hardware section (Pico W used, wireless not used); replace the intro summary with the owner's text; drop the big stat boxes and make the section more fun to read.
**Summary:** Site name, title, logo and footer now read Pico(l)-ball (build and publish scripts updated to match). Pico W became Pico everywhere except the hardware table (now notes the wireless features were not used) and the datasheet reference. The intro uses the owner's summary verbatim, with Timing / Force / Direction as three coloured cards in place of the stat boxes, and keeps the C-on-the-Pico line. Rebuilt the submission folder/zip and both portfolio pages.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, tools/build_submission.py, tools/publish_portfolio.py, PROMPT_LOG.md; portfolio picolball.html, picolball_submission.html and assets.
**Tests:** `node --check report.js` passed. Headless Chrome: hero and intro screenshots at 1280 and 500 px; no script errors or sideways scrolling on the site or the submission copy.

## Report site: no 3D, phone-friendly, pictograms, rationale, 2026-12-12
**Prompt:** New sound bite ("Pickleball... but on the Pico, so…Pico-ball!"); remove all 3D animations (too heavy on phones) and make the site phone-friendly; pictograms for the Timing / Force / Direction boxes; owner's rationale-and-sources text with the Wii Sports tennis screenshot.
**Summary:** Replaced the three WebGL stories with 2D SVG scroll stories: a cartoon player swings each stroke (top view for forehand/backhand, side view for smash/dink) and the ball flies over the net; the recorded strokes are a 2D line chart; the timing window is a 2D step chart with the ball riding it. The interactive 3D paddle became a dimensioned 2D drawing (nav: Paddle). Removed scene3d.js, paddle_model.js and paddle_preview.png, and the unused mesh export in tools/report_assets.py. Larger chart text on phones. Added stopwatch, paddle-and-ball and four-arrow pictograms to the intro cards. The submission's rationale uses the owner's text verbatim with the screenshot credited to Nintendo; patents/IP text names Wii Sports only as inspiration.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, report/web/wii_sports_tennis.jpg (new), report/web/scene3d.js, paddle_model.js, paddle_preview.png (deleted), tools/report_assets.py, tools/build_submission.py, PROMPT_LOG.md; portfolio pages and assets.
**Tests:** `node --check report.js` passed. Headless Chrome on the site and the submission copy at 1280 and 500 px: no script errors, no broken images, no sideways scrolling. Every story screenshotted at desktop and in a 390 px phone frame. Submission zip 2.7 MB.

## Submission page: rubric-item labels instead of numbered chapters, 2026-12-12
**Prompt:** Stop the redundant section naming; no numbered sections that aren't rubric item names; use rubric item names as the section labels, written in the plain label style rather than the blue bubbles.
**Summary:** In the submission copy, chapter numbers are hidden and every small label is now a rubric item name in the plain kick style (e.g. "Program details", "What parts were tricky to write", "Logical structure · the four strokes", "Background math · timing windows"). Removed the old chapter kicks and h3 headings that duplicated a rubric label. The big "Required report section N" boxes and the report map are unchanged. The main site is unchanged.
**Files:** tools/build_submission.py, tools/submission.css, PROMPT_LOG.md; portfolio picolball_submission.html and assets (rebuilt).
**Tests:** Rebuilt (13 files, zip 2.7 MB). 22 rubric labels, no bubbles, no duplicate labels, no missing anchors. Headless Chrome screenshots of intro, build, gate story, results and conclusions at 1280 px and in a 390 px phone frame; no script errors.

## Report site: top-bar gradient, block diagram fit, swing shapes moved to Results, 2026-12-12
**Prompt:** Light teal-to-blue gradient on the top bar; keep the block diagram's words inside their boxes; move the "Every stroke has a shape" recorded-swing story into Results of the design; no "Covers:" subtext in the required-section boxes.
**Summary:** The top bar (site and submission) is now a light teal-to-light-blue gradient. Block-diagram node labels shrink to fit when wider than their box (re-checked once web fonts load), fixing "Dynamic Time Warping" and "court · crowd · sound". In the submission, the recorded-swing-shapes story now sits in Results after Accuracy, labelled "Accuracy · recorded swing shapes"; Safety and Usability follow it. The "Covers:" line was removed from the five section boxes and Appendix A.
**Files:** report/web/report.css, report/web/report.js, tools/build_submission.py, tools/submission.css, PROMPT_LOG.md; portfolio picolball.html, picolball_submission.html and assets (rebuilt).
**Tests:** `node --check report.js` passed. Headless Chrome screenshots of the block diagram at 1280 px and in a 390 px phone frame, the top bar, and the moved story; no missing anchors; no script errors on either page at 1280 and 390 px.

## Report site: even summary text, plain section boxes, 2026-12-12
**Prompt:** Same font size for the two summary paragraphs ("We created..." and "We 3D printed..."); no "Required report section #" in the section boxes; remove the instruction line from the report-map box and call the map's first column "Section".
**Summary:** The first summary paragraph is no longer a larger lead paragraph, so both match (site and submission). Section boxes and Appendix A now show only their title; the unused banner arguments and the `.req em` style were removed. The map box keeps its "ECE 5730 final report" label and title only; its column header reads "Section".
**Files:** report/web/index.html, tools/build_submission.py, tools/submission.css, PROMPT_LOG.md; portfolio picolball.html, picolball_submission.html and assets (rebuilt).
**Tests:** Rebuilt submission (13 files, zip 2.7 MB). Screenshots of the report map and intro at 1280 px; no remaining "Required report section", "Required appendix" or map instruction text.

## Report site: live rally first; background math as moving pictures, 2026-12-12
**Prompt:** Logical structure order: one live rally first, then the four strokes, then the block diagram. Make the math section engaging with pictures or animations for each equation instead of only writing out equations.
**Summary:** The rally story now comes before the four-strokes story on the site and the submission (the submission's high-level-design text and logic note were updated to match). The submission's Background math section is now nine cards, each with a small looping SVG picture (drifting vs. gravity-corrected paddle, swing window on a turn-speed curve, timing bar with a sliding swing marker, pace curve, stroke-direction dial, ball arc and bounces, low vs. raised aim over the net, paddle sliding to the predicted spot, Dynamic Time Warping match lines), a plain-words explanation, and the exact equation and firmware values in a "Show the equation" toggle. Animations are SVG-only (no JS, light on phones) and freeze on a finished frame for reduced-motion users. The section lives in the new tools/submission_math.html, which the build reads.
**Files:** report/web/index.html, tools/build_submission.py, tools/submission_math.html (new), tools/submission.css, PROMPT_LOG.md; portfolio picolball.html, picolball_submission.html and assets (rebuilt).
**Tests:** Rebuilt submission (13 files, zip 2.7 MB). Story order checked in both pages; no missing anchors; no script errors at 1280 and 390 px. Screenshots of all nine math cards at 1280 px and in a 390 px phone frame; overlapping labels fixed.

## Report site: game modes first, serial link, tradeoff pictograms, dink arc, shorter math text, 2026-12-12
**Prompt:** Game modes first in the logical structure; explain why the game is on the Pico but the court is drawn on the PC (VGA available since Lab 2, but we focused on the physics engine; Python was faster for the UI); remove the "scroll stories below" and "live rally shows" notes; add the Pico-to-PC communication (owner asked for UART); make the dink clear the net; much shorter math card text; pictograms for the hardware/software tradeoffs.
**Summary:** Story order is now game modes, live rally, four strokes, block diagram (site and submission); the report map's logical-structure link points at game modes. Tradeoffs: six cards with pictograms (new "Court drawn on the PC" card) and a "Why is the game on the Pico but the court on the PC?" note in the owner's reasoning. New "How the Picos talk to the PC" section in Program details with an animated link diagram, bullets and example messages. Checked against firmware/sdk: the link is USB CDC serial (a COM port), and the hardware UART is disabled (`pico_enable_stdio_uart 0`), so the site describes it as the USB version of a UART link and says the UART pins are unused. Dink arc now crosses the net about 35 px above the tape. Math cards now carry one short sentence each.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, tools/build_submission.py, tools/submission_math.html, tools/submission.css, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** `node --check report.js` passed. Story order and anchors checked on both pages; no script errors at 1280 and 390 px. Screenshots: dink at the end of its flight, tradeoffs, serial link at 1280 px and in a 390 px phone frame, math cards.

## Report site: new lab photo as hero, video stills in the opener, 2026-12-12
**Prompt:** Put the newly added videos (.MOV) and photo in the right folder; use frames from each video as the pictures in the Paddle / Swing / Duel / Lab opener slideshow; make one of them the large picture at the top of the page.
**Summary:** Moved IMG_5332/5375/5376/5377.MOV and IMG_5374.HEIC into the git-ignored `photos/`. tools/report_media.py now also takes stills from videos (FRAMES), maps the new photo to photo_hero, and skips sources that are missing instead of failing (the older raw files are no longer on this machine). The four opener photo tiles are now stills from the four videos, cropped to show the screen and paddles; the hero is now the new lab photo (screen plus orange paddle) on both pages instead of the hero video. Removed the now-unused hero videos/posters and old photos from report/web and the portfolio assets.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, report/web/photo_hero.jpg and frame_*.jpg (new), report/web/hero_*.mp4/jpg and photo_board/duel/screen/lab.jpg (deleted), tools/report_media.py, tools/build_submission.py, report/README.md, PROMPT_LOG.md; portfolio pages and assets.
**Tests:** `node --check report.js` passed. Every referenced media file exists on both pages; no script errors at 1280 and 390 px. Screenshots of the hero and the opener at 1280 px and in a 390 px phone frame. Submission zip now 1.4 MB.

## 2026-12-12 | Saved website preview
- Prompt: "update the website file in repo, then open for me to preview, push after approve"
- Updated PICOLBALL_website.htm and PICOLBALL_website_files/ in a local Git copy. Integrated team copy and results, offline assets and the original interactive CAD viewer with a fallback.
- Checked local links and desktop lid controls. Mobile WebGL context loss displayed the CAD fallback. Light suite ran 168 tests (26 skipped), no failures. Owner approved the preview for commit and push.

## Submission page: big transition bands between rubric groups, 2026-12-12
**Prompt:** Make a very clear, obvious transition between the different sections, e.g. big ones between logical structure and background math.
**Summary:** The submission's High level design now has four full-width blue-to-teal bands with a big white title, a small "High level design" label, a bouncing arrow and a pickleball graphic: Logical structure, Background math, Hardware/software tradeoffs, and Patents, copyrights and trademarks. The report map's links for those items jump to the bands. The small labels that only repeated a band title (tradeoffs, patents) were removed. The main site is unchanged.
**Files:** tools/build_submission.py, tools/submission.css, PROMPT_LOG.md; portfolio picolball_submission.html and assets (rebuilt).
**Tests:** Rebuilt submission; band order checked; no missing anchors; no script errors at 1280 and 390 px. Screenshots of the bands at 1280 px and in a 390 px phone frame.

## Report site: block-diagram pictograms, Pico/PC "why" in the summary, trimmed game-mode text, 2026-12-12
**Prompt:** Pictograms for each block of the block diagram; put the exact Pico-vs-PC explanation from the tradeoffs into the summary as well; in the game modes, remove "the ball speeds up as a rally goes on" and every simulated or extra stat line (200 readings a second, simulated points, best simulated rallies, a sound for every stroke), keeping the remaining text.
**Summary:** Each block-diagram node now has a small pictogram in its Pico (green) or PC (purple) colour: sensor chip, axes with a turn arrow, swing spike over a threshold, paddle and ball, ball arc over the net, monitor with a court, two paddles, two matched waves, record button. Wide layout puts the icon above the text; phone layout puts it to the left. The Match box is now the same height as the others. The tradeoffs' "Why is the game on the Pico but the court on the PC?" paragraph is copied verbatim into the summary after the C line. Game modes: the stat line is removed from every mode, and "You vs CPU" now reads "One paddle against one CPU player. Serves wait until you swing."
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** `node --check report.js` passed. No script errors on either page at 1280 and 390 px. Screenshots of the block diagram at 1280 px and in a 390 px phone frame, and of the game modes.

## Report site: rally and story text trims, swing label spacing, bands for Program/hardware design and Results, 2026-12-12
**Prompt:** Live rally auto-move caption in the owner's words; remove the "A simulated point using the firmware's constants..." note and the "The curve is a sketch of one forehand..." note; move the "seen from above" label away from the court; give Program/hardware design and Results of the design their own large blue band like the others; centre the Picos-to-PC animation.
**Summary:** Auto-move caption now reads "Your character moves there by themselves, doesn't matter what the speed of the character is lowkey." (owner's wording, typos fixed). Both small notes removed. The swing sketch gained a strip on top so its view label no longer touches the court. The serial-link diagram is centred. In the submission, Program/hardware design and Results of the design now open with full-width bands (no parent label) in place of their boxed titles; the map's #req3/#req4 links land on the bands.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, tools/build_submission.py, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** `node --check report.js` passed. No missing anchors; no script errors on either page at 1280 and 390 px. Screenshots: swing story at 1280 px and in a 390 px phone frame, the Program/hardware band with the centred serial diagram.

## Report site: source synced to the committed portfolio pages, 2026-12-13
**Prompt:** Make index.html (and the build scripts) produce exactly the picolball_submission.html the owner wants, which a 12-12 session had edited directly in the portfolio repo.
**Summary:** Copied the committed portfolio edits back into the source. report.css: the keep-scrolling pill sits at the top. report.js: the nav highlighter also reads tagged headings inside sections. submission.css: the schematic is centred. index.html: removed the C summary line, the strokes note, the arch note and the wiring caption; shortened the footer. build_submission.py: the top bar lists the required sections and the report map is gone. Every required section (Introduction, High level design, Conclusions, Appendices included) opens with a blue band instead of a boxed title. Bands and sections carry their required section's data-nav, Appendix A is an h3 and the listings heading is tagged. The earlier merge attempt was reverted first.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, tools/build_submission.py, tools/submission.css, PROMPT_LOG.md. The portfolio repo is unchanged (its committed pages are the target).
**Tests:** Built into a scratch site: picolball_submission.html and picolball.html have 0 differing lines from the committed portfolio pages (ignoring cache stamps); both asset folders have identical files. `node --check report.js` passed; docs_check 0 problems.

## Report site: index.html is now the finished report (one page everywhere), 2026-12-13
**Prompt:** report/web/index.html still looked different from picolball_submission.html (no blue bands); make the pages match.
**Summary:** index.html used to be a base page that build_submission.py rewrote into the report, so opening it never showed the bands, section menu, math, results or appendices. index.html is now the finished report, byte for byte the page that was being submitted. build_submission.py only copies index.html and the files it links to into the submission folder, zip and portfolio test page. submission.css moved next to index.html; tools/submission_math.html is removed (its content is in the page). The portfolio's picolball.html is now the same report (no opener videos, posters instead).
**Files:** report/web/index.html, report/web/submission.css (moved from tools/), tools/build_submission.py, tools/publish_portfolio.py (docstring), tools/submission_math.html (removed), PROMPT_LOG.md; portfolio picolball.html and picolball_submission.html (rebuilt, not committed).
**Tests:** index.html is identical to the submission folder's index.html. picolball_submission.html has 0 differing lines from the committed portfolio page. picolball.html matches picolball_submission.html apart from asset paths and the back link. `node --check report.js` passed; docs_check 0 problems.

## Report site: lab photo as hero, opener removed, game mode captions removed, 2026-12-13
**Prompt:** Make frame_paddle.jpg the hero banner; cut the whole Paddle/Swing/Duel/Lab scroll-through section and go straight to Project Introduction; remove the captions (e.g. "Solo: you against one CPU player.") above the game mode pills.
**Summary:** The hero now shows frame_paddle.jpg (photo focus moved left so a phone still shows the court). The opener story is gone, with its JS and CSS; the page goes from the hero to the Project Introduction band. The six game mode pills have empty captions; the mode card beside the court is unchanged.
**Files:** report/web/index.html, report/web/report.css, report/web/report.js, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** `node --check report.js` passed. Screenshots of the hero at 1440 px and in a 390 px phone frame, and of the game modes at both sizes.

## Report site: no gap under the hero, calmer rally panel, block diagram labels stay in their boxes, 2026-12-13
**Prompt:** Remove the white space between the hero photo and the Project Introduction band; make the one live rally section easier on the eyes; make sure no text spills out of the blocks on the block diagram.
**Summary:** The first band after the hero has no top margin. Rally panel: the code file line under the snippet was unstyled (body-size text); it is now a small grey mono line. The panel has more room between its parts, idle steps are fainter, and the key sits closer to the lists. Block diagram: labels were shrunk to fit using getComputedStyle, which Chrome reports zoomed for SVG text when the page is zoomed, so shrunk labels came out about 1.33x too wide (the owner's screenshot). The fit now starts from fixed base sizes and measures the drawn text.
**Files:** report/web/report.css, report/web/report.js, report/web/submission.css, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** `node --check report.js` passed. Hero-to-band gap measured 0 px in headless Chrome. Screenshots: rally at 1440 px, block diagram at 1440 px with 133% CSS zoom and in a 390 px phone frame; all labels inside their boxes. The page-zoom case itself was not reproduced headless.

## Report site: swing-to-shot captions removed, 2026-12-13
**Prompt:** In "From swing to shot", remove the scroll captions above the Ready/Takeaway/Forward pills (e.g. "Hold the paddle ready, thin edge toward the screen."); they repeat the panel text.
**Summary:** The six pills in the swing-to-shot story have empty captions. The READY/step readout and its line beside the dial are unchanged.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Screenshot of the section at 1440 px: no caption above the pills.

## Report site: new one-liner, 2026-12-13
**Prompt:** New one-liner for the website: "Pickleball… but on the Pico. PICOL-ball!"
**Summary:** The hero line and the Sound bite in Project Introduction now read "Pickleball… but on the Pico. PICOL-ball!" (owner's wording, verbatim).
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new line in both places and no copy of the old one.

## Report site: intro wording (open court sentence, timing/force/direction texts), 2026-12-13
**Prompt:** Add "We wanted to play pickleball without having to find an open court." to the summary of what we built and why; the three boxes get new grey texts under the lead "Three things matter when we swing."
**Summary:** The sentence closes the first summary paragraph. The lead above the boxes now reads "Three things matter when we swing." Timing: "When we swing decides how cleanly we hit the ball." Force: "How hard we swing affects how fast and how far the ball goes." Direction: "Which way we swing helps aim the shot." Owner's wording; typos fixed ("swing.:" to "swing.", "forec", "direciton" were the box labels, which stay Timing/Force/Direction).
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Screenshot of the introduction at 1440 px.

## Report site: open court sentence leads the summary, 2026-12-13
**Prompt:** Make it "We wanted to play pickleball without having to find an open court. so we created a live motion..."
**Summary:** The first summary paragraph now opens "We wanted to play pickleball without having to find an open court, so we created a live motion tracking digital pickleball game." The sentence was removed from the end of the paragraph. Owner's wording; ". so" written as ", so".
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the sentence once, at the start of the paragraph.

## Report site: components and game modes in the summary, 2026-12-13
**Prompt:** "our components, a pico and motion sensor..." and add "We created multiple game modes where we can play against the computer, against each other, or on the same team."
**Summary:** The paddle sentence now reads "...to sleekly fit our components, a Pico and motion sensor, to allow for an easy to handle paddle." The game modes sentence closes that paragraph. Owner's wording; "mutliple" fixed, "pico" capitalised.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows both changes once.

## Report site: Pico-vs-PC note removed from the introduction, 2026-12-13
**Prompt:** Remove the "Why is the game on the Pico but the court on the PC? ..." text from the summary section.
**Summary:** The note under the Timing/Force/Direction boxes is gone. The identical note at the end of Hardware/software tradeoffs is kept.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the note once, in the tradeoffs section.

## Report site: hero "Meet" caption, 2026-12-13
**Prompt:** "Meet Pico(l)-ball: pickleball game played with 3d custom paddle controllers"
**Summary:** The hero's first scroll caption now reads "Meet Pico(l)-ball: pickleball game played with 3d custom paddle controllers" (owner's wording, verbatim).
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new caption once.

## Report site: "Hits gated on recognition" text in things we tried, 2026-12-13
**Prompt:** Somewhere in the things we tried that did not work: "Sometimes we'd swing a forehand right on time and the game would call it a smash. It felt wrong to lose the point over that. Now a wrong label can't cost us a hit. We use the stroke name only for feedback."
**Summary:** This replaces the text of the existing "Hits gated on recognition" card, which told the same story ("A forehand that looked like a smash was rejected and lost the point. Hits now come from timing and force."). Owner's wording, verbatim.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new text once.

## Report site: "Design and code used from someone else" as a short list, 2026-12-13
**Prompt:** Code and designs we used: "We started with what we learned in Lab 3 and used Mahony's filter to track tilt. We used dynamic time warping to compare swings at different speeds. We used the Pico SDK on the paddle, pySerial and pygame-ce on the computer, and CadQuery and trimesh for the paddle model." Or just a quick bullet list without much explanation.
**Summary:** The five long bullets (C library, Python libraries, Lab 3, Mahony filter, DTW explanations) are replaced by six short ones in the owner's words: Lab 3, Mahony's filter [7], dynamic time warping [8], Pico SDK, pySerial and pygame-ce, CadQuery and trimesh. Licences stay in brackets because the copyright note links here.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** The #borrowed anchor still exists; references [7] and [8] still listed.

## Report site: "How we built each paddle" in hardware details, 2026-12-13
**Prompt:** Add near the hardware details: "How we built each paddle. We wired the MPU-6050 to GP0 (SDA), GP1 (SCL), 3V3 OUT and GND. USB powers the paddle and carries the data. We didn't use Wi-Fi. To start, we keep the paddle still, point the thin edge at the screen and press R to set the forward direction."
**Summary:** New h3 and paragraph at the top of "Hardware details: could someone else build this?", above the parts table and wiring diagram. Owner's wording, verbatim. Checked: the pins match the wiring diagram, and R is the recenter key in desktop/app.py.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Screenshot of the hardware block at 1440 px.

## Report site: "Rebuild it" line removed, 2026-12-13
**Prompt:** Remove "Rebuild it: wire as shown; print cad/paddle.stl + cad/paddle_lid.stl; build with tools/build_sdk.py (Pico SDK 2.2.0); flash with tools/deploy_sdk.py; run run_game.bat."
**Summary:** The line under the hardware table and wiring diagram is gone.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds no "Rebuild it" left.

## Report site: wiring diagram footnote removed, 2026-12-13
**Prompt:** Remove "I²C0 at 400 kHz · USB powers both boards" from the schematic diagram.
**Summary:** The footnote is gone from both copies of the wiring diagram (Hardware details and Appendix C); each drawing was trimmed so no empty strip is left.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds no copy of the footnote; screenshot of the diagram at 1440 px.

## Report site: timing-the-hit item in what was tricky to write, 2026-12-13
**Prompt:** What was tricky to program: "We only know when a swing was fastest after the paddle starts slowing down. If we used that later time, we'd penalize players who took longer to slow down. We save the time of peak speed and use it to judge the hit."
**Summary:** Added as the first bullet, "Timing the hit:", in "What parts were tricky to write". Owner's wording, verbatim. Checked against firmware/sdk/motion.cpp: a swing carries peak_time separately from the later decision time.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the bullet once.

## Report site: "How we used AI" paragraph, 2026-12-13
**Prompt:** How we used AI: "We used Claude Code and OpenAI tools to help move the game to the Pico, write the computer interface, debug code, run tests and make the CAD scripts. ChatGPT also helped us write and edit the website, draw diagrams and plot our data. We checked the plots against our logs and found that the graphs and the final paddles used different sets of recordings."
**Summary:** New h3 and paragraph open "Discussion of AI use", in the owner's words, verbatim. The "Tools" and "Did" bullets, which said the same thing, were removed; Checked by, How we worked with it, What stayed ours and Went wrong stay.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** The AI section shows the paragraph and four bullets.

## Report site: "Went wrong" AI bullet removed, 2026-12-13
**Prompt:** Remove "Went wrong: pins and registers quoted from memory (now checked against the datasheet); an assistant substituted its own lid design. In both cases we caught it by checking against the datasheet or the CAD files and corrected it."
**Summary:** The bullet is gone from Discussion of AI use; Checked by, How we worked with it and What stayed ours remain.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds no "Went wrong" left.

## Report site: Results of the design rewritten in the owner's words, 2026-12-13
**Prompt:** Pasted text for Results of the design: Test setup and data; Speed and missed readings; How well did we recognize swings?; Safety; Who tried it?
**Summary:** Each rubric label (Test data; Speed of execution; Accuracy; How we enforced safety; Usability by us and other people) now has the owner's heading as an h3 and the owner's paragraph, verbatim, in place of the old bullets. The results table and the recorded swing shapes story stay. Removed with the old bullets: worst-update/benchmark note, software tests (168 tests, 600-frame run, C vs Python match), how we measured (monitor script, no oscilloscope), PC draws 50 ms behind, one-loop concurrency, swing-to-screen delay not measured, DTW 28/5/0 detail, 5 ms timing resolution, low-voltage safety, USB reconnect, and the usability bullets (auto-move, EARLY/LATE/SAVED, two-key setup, modes menu).
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Anchors #testdata, #speed, #accuracy, #safety, #usability still exist; screenshot of the results section at 1440 px.

## Report site: table row relabelled; patents text in the owner's words, 2026-12-13
**Prompt:** Relabel the table row to match "the table only counts gaps over 20 ms"; Patents, copyrights and trademarks: "We wrote our own pickleball rules and scoring code. We didn't use Nintendo's game code or artwork in the game. We didn't do a patent search."
**Summary:** The results table row now reads "Late game updates (gaps over 20 ms)"; numbers unchanged. The Patents, copyrights and trademarks section is now the owner's paragraph, verbatim, in place of the Patents/Copyrights/Trademarks bullets (motion-game patents note, own-code and licences note with the Wii screenshot credit, trademark notes for Raspberry Pi, MPU-6050, Wii Sports and USA Pickleball). The Wii screenshot keeps its own © Nintendo caption.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new row label once and the new paragraph in #patents.

## Report site: patents section back to bold Patents/Copyrights/Trademarks bullets, 2026-12-13
**Prompt:** Bring back the bold Patents, Copyrights and Trademarks labels, but use our words.
**Summary:** The owner's three sentences are split under the bold labels: Patents: "We didn't do a patent search." Copyrights: "We wrote our own pickleball rules and scoring code." Trademarks: "We didn't use Nintendo's game code or artwork in the game."
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** The #patents section shows the three bullets.

## Report site: own 3D model under Copyrights, 2026-12-13
**Prompt:** "we created our own 3D model, for this section" (Patents, copyrights and trademarks).
**Summary:** The Copyrights bullet now reads "We wrote our own pickleball rules and scoring code. We created our own 3D model." Owner's wording, capitalised.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the bullet once.

## Report site: shorter "How the Picos talk to the PC" bullets, 2026-12-13
**Prompt:** Make the "How the Picos talk to the PC" bullet points much less verbose.
**Summary:** The six bullets keep their topics (USB cable, JSON lines, numbered commands, heartbeat, never blocks, two paddles) at one short line each. Dropped details: UART pins unused, Motion Lab raw samples at about 100/s, session id + sequence number, 0.2 s resend interval, USB buffer behaviour. The diagram and the example messages stay.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows six bullets in the section.

## Report site: listings intro line removed, 2026-12-13
**Prompt:** Remove "The commented source of the Pico firmware and the two PC files that talk to it. Click a file to open it. The full project (desktop game, tests, CAD) is in our repository."
**Summary:** The line above the code listings in the appendix is gone.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds no copy left.

## Report site: schematic intro line removed, 2026-12-13
**Prompt:** Remove "The only hardware outside the Pico board is the MPU-6050 breakout, joined by four wires. Each paddle is wired the same way."
**Summary:** The line under "Appendix C: schematic" is gone; the schematic follows the heading directly.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds no copy left.

## Report site: plainer IP answer on reused code, 2026-12-13
**Prompt:** Use fewer acronyms and no parenthesis text in "We used open-source libraries under their licences: the Pico C SDK (BSD-3) ... Lab 3 shaped how we set up and read the sensor."
**Summary:** The answer now reads "We used open-source libraries under their licences: the Pico SDK on the paddle, and pygame-ce, pySerial, CadQuery and trimesh on the computer. The Mahony filter and dynamic time warping come from published papers; we wrote our own code for both. Lab 3 shaped how we set up and read the sensor." Licence names, "C", "PC" and the [7, 8] citation were dropped; the licences and citations stay in "Design and code used from someone else".
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new answer once.

## Report site: paddle drawing note and hexagon count removed, 2026-12-13
**Prompt:** Remove "PLA, printed flat in one piece, 208 × 100 × 14.4 mm. The lid swings on Ø4 mm pegs; the Pico and sensor stack sits in the grip. From cad/paddle.py." and the text "179 open hexagons".
**Summary:** The note under the paddle drawing is gone. The drawing's top label now reads "14.4 mm thick" instead of "179 open hexagons · 14.4 mm thick".
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds neither text; screenshot of the paddle drawing at 1440 px.

## Report site: AI use bullets reordered and in plain words, 2026-12-13
**Prompt:** The structure of the "Discussion of AI use" section seems a little off (pasted the section).
**Summary:** The bullets now follow the paragraph in order of process: How we worked with it, How we checked it (was "Checked by"), What stayed ours. Same facts in plainer words: "non-trivial feature" to "bigger features", docs/plans/ path dropped, "smoke runs" to "simulated games", "on-board measurements" to "measurements on the boards", "dependencies" to "libraries", "sensor ranges" to "sensor settings", "timing zones" to "timing windows". The owner's heading and paragraph are unchanged.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Screenshot of the AI section at 1440 px.

## Report site: example messages captioned and centred, 2026-12-13
**Prompt:** Indicate that the PC → Pico / Pico → PC block is an example of communication between the Picos and the PC, and centre it.
**Summary:** The message block is now a centred figure with the caption "Example of the messages between a Pico and the PC: the PC sends a recenter command, and the Pico's state snapshot confirms it with "ack":57."
**Files:** report/web/index.html, report/web/report.css, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Screenshot of the serial section at 1440 px.

## Report site: shorter example-messages caption, 2026-12-13
**Prompt:** Remove ": the PC sends a recenter command, and the Pico's state snapshot confirms it with "ack":57." from the caption.
**Summary:** The caption now reads "Example of the messages between a Pico and the PC".
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new caption once.

## Report site: no semicolons in the page text, 2026-12-13
**Prompt:** Try not to use semicolons on this webpage.
**Summary:** All 33 semicolons in visible prose were rewritten: 30 in index.html (body text, scroll captions, diagram labels read by screen readers, table cells, the IP answers and the team table) and 3 in report.js (block diagram step cards and the venue mode card). Mostly split into two sentences, or joined with "and", "but", "so" or a comma. Code listings and code samples keep their semicolons.
**Files:** report/web/index.html, report/web/report.js, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** A scan of text nodes and caption/label attributes (outside pre, code and script) finds 0 semicolons; no script strings with prose semicolons; `node --check report.js` passed.

## Report site: explanations under the math equations removed, 2026-12-13
**Prompt:** Remove the subtitle text found under the equations in the Background math section.
**Summary:** In all nine math cards, the grey paragraph under the equation lines inside "Show the equation" is gone. Each card keeps its title, picture, one-line plain summary and the equation lines. Two of the removed paragraphs held rules that are not in the equations: card 3's timing zones (±70 ms PERFECT, ±180 ms GOOD, EARLY/LATE, SAVED!) and card 5's stroke angle ranges.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** Nine details blocks, none with a paragraph after the equations; screenshot of the math cards with the equations open.

## Report site: one "Appendix" link in the top bar, 2026-12-13
**Prompt:** Make sure the top bar just says "Appendix".
**Summary:** "Appendix A" and "Appendices B–E" are now one link, "Appendix", to the Appendices band. The program listings heading is tagged as part of the appendix so the link stays highlighted through the listings.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** No other links point to the old nav target; screenshot of the top bar.

## Report site: DTW sentence removed from the Dink caption, 2026-12-13
**Prompt:** Remove "To compare shapes, Dynamic Time Warping lines swings up while diminishing temporal shifting." from the Dink caption.
**Summary:** The Dink scroll caption in "Every stroke has a shape" now reads "Dink: soft and short."
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep shows the new caption once.

## Report site: parts table trimmed, 2026-12-13
**Prompt:** Remove ", ±16 g, ±2000 °/s" and "no battery".
**Summary:** In the hardware parts table, IMU now reads "MPU-6050 breakout" and Power reads "USB bus power".
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** grep finds neither text left.

## Report site: stroke test table; unused videos, picolball.html and Ivan's html removed, 2026-12-13
**Prompt:** Remove the mp4 files the page no longer needs; drop picolball.html (picolball_submission.html is the site now); remove PICOLBALL_website.htm and PICOLBALL_website_files; add writing and a table like the owner's screenshot to the results.
**Summary:** Accuracy now reads "Our direction check got 60 of 64 swings right. We used those same swings to choose the cutoffs." and "For stroke names, we left out one recording at a time and compared it with the rest. Tuning helped us label the swings, but we also counted more extra swings as we brought the paddle back.", then a Stroke test table (First version 28/33, 5 unknown, 1 extra; After tuning 33/33, 0, 3), then "The graphs show those 33 recordings. The final paddles used 51." Removed: report/web/clip_print.mp4, clip_room.mp4, clip_screen.mp4 (not used by the page); PICOLBALL_website.htm and PICOLBALL_website_files/ (owner's decision, only PROMPT_LOG mentioned them); tools/publish_portfolio.py, which only produced picolball.html. The portfolio's picolball.html and assets/picolball/ are removed (nothing on the portfolio linked to them). A line in docs/checkpoints/2026-12-05-report-site.md notes the change.
**Files:** report/web/index.html, report/web/clip_*.mp4 (removed), PICOLBALL_website.htm and PICOLBALL_website_files/ (removed), tools/publish_portfolio.py (removed), docs/checkpoints/2026-12-05-report-site.md, PROMPT_LOG.md; portfolio picolball_submission.html (rebuilt), picolball.html and assets/picolball/ (removed).
**Tests:** index.html links only to files that exist; grep finds no portfolio page linking to picolball.html; screenshot of the accuracy table.

## Docs: make the report website easy to find, 2026-12-13
**Prompt:** Make it more obvious to other agents and people looking at the repo that the website is in the report folder, or reorganise files so it is easier to find.
**Summary:** No files moved (the build script and old links depend on the paths). report/README.md is rewritten for the current page: it says report/web/index.html is the report and opens directly, lists every file in report/web/ (including the unused older photos), gives the edit, check and build steps, the page rules (no videos, no internet files, name rules, file://, phones), and marks tools/package_report.py as replaced by tools/build_submission.py. The old text described 3D WebGL scenes, videos and the opener, which are gone. The project README now names the report page near the top, AGENTS.md's layout table has a row for it, and docs/ref/final-report-requirements.md points to build_submission.py.
**Files:** report/README.md, README.md, AGENTS.md, docs/ref/final-report-requirements.md, PROMPT_LOG.md.
**Tests:** docs_check 0 problems.

## Docs: report editing notes and page structure, 2026-12-13
**Prompt:** Write down in markdown exactly what I've been prompting, what's been working, what I like, what didn't work, what I didn't like, and what you've been doing; also the overall structure of the webpage.
**Summary:** New report/EDITING_NOTES.md: how the owner works, likes, dislikes, what worked, what did not work, what Claude did by day with commit ids, open choices, and all 89 owner prompts of the 2026-12-11 to 12-13 session copied verbatim from the transcript (screenshots marked, long pastes cut at 1,200 characters). New report/STRUCTURE.md: the page's building blocks (top bar, bands, labels, owner headings, stories, sections) and a 30-row table of the page in order with ids and contents, plus where the moving parts live in report.js. report/README.md links both; docs/log/2026-12.md has a line for the session.
**Files:** report/EDITING_NOTES.md (new), report/STRUCTURE.md (new), report/README.md, docs/log/2026-12.md, PROMPT_LOG.md.
**Tests:** docs_check 0 problems (links checked). Outline generated from index.html.

## Report site: no-JavaScript and plain HTML backups, 2026-12-13
**Prompt:** As a safety measure for a finicky school deployment, make a copy of the submission with no JavaScript at all; make picolball.html on the portfolio the JavaScript version and picolball_submission.html the no-JavaScript version; if possible also a very bare-bones HTML-only version. Then: organise the assets into img, css and js folders for the submission.
**Summary:** report/web files moved into css/ (report.css, submission.css), js/ (report.js, stroke_data.js) and img/ (all photos); index.html links updated; tools/report_assets.py and tools/report_media.py write to the new folders (report_assets.py also lost a call to a model() function that no longer existed). tools/build_submission.py now builds three versions, each zipped with a zk67_adl94_qh229/ folder inside: full (unchanged page), nojs (same styles, no scripts; each of the 7 scroll stories becomes a grid of still pictures, one per step, captioned with the step's own caption; 45 pictures taken with headless Chrome from the real page) and basic (one HTML page with a few embedded style lines, no CSS or JS files, plain headings, the same pictures and inline drawings). New css/nojs.css and css/basic.css hold the styles only those versions use. The portfolio gets picolball.html (full, assets/picolball/) and picolball_submission.html (nojs, assets/picolball_submission/). The swing story's heading, which the script changes per stroke, reads "Four strokes." in the still versions. Docs updated: report/README.md (folders, three versions), report/STRUCTURE.md, report/EDITING_NOTES.md (day log, open choices, prompts 90-91), AGENTS.md, docs/ref/final-report-requirements.md, docs/log/2026-12.md.
**Files:** report/web/index.html, report/web/css/*, report/web/js/*, report/web/img/* (moved), report/web/css/nojs.css and basic.css (new), tools/build_submission.py, tools/report_assets.py, tools/report_media.py, report/README.md, report/STRUCTURE.md, report/EDITING_NOTES.md, AGENTS.md, docs/ref/final-report-requirements.md, docs/log/2026-12.md, PROMPT_LOG.md; portfolio picolball.html (new), picolball_submission.html, assets/picolball/ (new), assets/picolball_submission/ (rebuilt).
**Tests:** Build: full 7 files 0.4 MB zip, nojs 51 files 4.1 MB zip, basic 48 files 4.0 MB zip. The nojs and basic pages contain no script tags, and the basic page links no CSS file. All portfolio asset links resolve. The full page and picolball.html still draw the block diagram and stroke chart in headless Chrome. Screenshots checked: no-JS hero, modes, rally, block diagram, swing-to-shot, timing, strokes; plain page top, math drawings, serial diagram, tables. Plain-page text checked for words running together.

## Report site: back to one flat folder; rally code card removed, 2026-12-14
**Prompt:** The course rules say to keep all web page files in one directory, not separate folders. Then: don't show the code in the live rally panel (the "One loop, three clocks" card); change both the JavaScript and no-JavaScript versions.
**Summary:** report/web files moved back next to index.html (no css/js/img folders); nojs.css and basic.css sit there too. tools/build_submission.py now requires every local file to sit next to index.html, and the still pictures are named step_<story>_<n>.png, so all three submission folders, the zips and the portfolio asset folders are flat. Checked against the course procedure: one folder named zk67_adl94_qh229, exact-case links, only letters, digits and underscores in names, relative links only. The rally panel's code card (title, code and file line) is removed from index.html, its title/code/file data from RSTEPS and the update line in report.js, and its styles from report.css; the stills are retaken by the build. tools/report_media.py is back to writing into report/web/. Docs updated: report/README.md, STRUCTURE.md, EDITING_NOTES.md (prompts 92-93), AGENTS.md, docs/log/2026-12.md.
**Files:** report/web/* (moved back), report/web/index.html, report/web/report.js, report/web/report.css, tools/build_submission.py, tools/report_assets.py, tools/report_media.py, report/README.md, report/STRUCTURE.md, report/EDITING_NOTES.md, AGENTS.md, docs/log/2026-12.md, PROMPT_LOG.md; portfolio pages and assets (rebuilt).
**Tests:** node --check report.js ok. Build: full 7 files 0.4 MB zip, nojs 51 files 3.7 MB, basic 48 files 3.6 MB; no subfolders anywhere; every zip entry is zk67_adl94_qh229/<file>. Link check on all three pages: no missing or wrong-case files, no absolute links, no bad names, no unused files. The JavaScript page and picolball.html still draw the block diagram and stroke chart. Screenshots: rally on desktop and 390 px phone, and a no-JS rally picture, all without the code card.

## Report site: Video band with the YouTube gameplay video, 2026-12-14
**Prompt:** Create a new section with its own blue banner called Video, right after the Introduction, that embeds the YouTube gameplay video (embed code for fywcz-s1m6Y given).
**Summary:** New band "Video" (#reqV) and section (#video) between the Introduction and High level design, with the YouTube iframe (the share-tracking "si" parameter dropped from the link) at full content width (16:9, up to 900 px) and a "Watch it on YouTube" link under it, which also covers the case where YouTube refuses to play a page opened from disk. The top bar has a Video link. The no-JavaScript and plain HTML versions keep the iframe (the plain version's parser now keeps iframe attributes). Docs: report/README.md rule on internet content, STRUCTURE.md rows 4-5 and the nav, EDITING_NOTES.md.
**Files:** report/web/index.html, report/web/report.css, report/web/basic.css, tools/build_submission.py, report/README.md, report/STRUCTURE.md, report/EDITING_NOTES.md, PROMPT_LOG.md; portfolio pages (rebuilt).
**Tests:** Build ok; the iframe is in all three versions. Screenshot over a local web server: the band, the embedded player with the video's poster, and the link.


## Report site: AI disclosure reworded, 2026-12-14
**Prompt:** Reword the AI disclosure line (it still mentioned WebGL code and video conversion).
**Summary:** The footer note now says Claude helped with "the layout, the scroll-driven animations and diagrams, preparing the photos, the backup versions of this page, and the text." The rest of the note is unchanged.
**Files:** report/web/index.html, PROMPT_LOG.md; portfolio pages (rebuilt).
**Tests:** grep finds no "WebGL" left in the page; build ok.

## Repo cleanup: unused report files, dead code and .DS_Store, 2026-12-14
**Prompt:** Clean up this repo and push. (A request to rename the submission to LabDay_GroupNumber was withdrawn: the name stays zk67_adl94_qh229.)
**Summary:** Deleted the 7 report photos the page no longer used (clip_*_poster.jpg x3, frame_court, frame_duel, frame_swing, photo_hero) and tools/package_report.py (replaced by build_submission.py). Removed dead code left from the 3D and video versions of the page: the video player block in report.js; the 3D viewer, label, readout and fallback styles, the old .note/.lede/.facts styles in report.css, and the unused .req and table.map styles in submission.css (34 lines found unused by checking every CSS class against index.html and report.js). tools/report_media.py now only remakes the hero photo frame_paddle.jpg (its MP4 clip, poster and other still jobs were for removed sections). Labs/.DS_Store is no longer tracked and a root .gitignore ignores .DS_Store. Docs: report/README.md (file table, tools), report/EDITING_NOTES.md (day log, open choices, prompts 95-98).
**Files:** report/web/*.jpg (7 removed), tools/package_report.py (removed), report/web/report.js, report/web/report.css, report/web/submission.css, tools/report_media.py, ../.gitignore (new), ../Labs/.DS_Store (untracked), report/README.md, report/EDITING_NOTES.md, PROMPT_LOG.md; portfolio pages (rebuilt).
**Tests:** node --check report.js ok; py_compile on the tools ok; build ok; page screenshots compared before and after (hero, rally, block diagram, math cards, results); docs_check 0 problems.

## Repo: submission folder committed; report notes in markdown/, 2026-12-14
**Prompt:** Show the submission folder in the repo so my partners can see it, and put the markdown files in their own markdown folder (except the README, which stays where it is).
**Summary:** report/submission/ is no longer git-ignored, so the three upload folders and their zips (full, nojs, basic) are committed. report/STRUCTURE.md and report/EDITING_NOTES.md moved to markdown/ at the top of the project (the owner's general place for this repo's markdown notes) with their links fixed; report/README.md, the project README, AGENTS.md, CLAUDE.md and PROMPT_LOG.md stay where they are (agents and GitHub look for them at the top), and docs/ is already a markdown folder. Links updated in report/README.md and docs/log/2026-12.md.
**Files:** .gitignore, report/submission/ (now tracked), markdown/STRUCTURE.md and EDITING_NOTES.md (moved), report/README.md, docs/log/2026-12.md, PROMPT_LOG.md.
**Tests:** Build ok; docs_check 0 problems (links checked).

## Repo: submission split into main/ and backup folders, 2026-12-14
**Prompt:** Name the no-JavaScript zip the backup, and make it clear the JavaScript one is the main one we submit for the real website; maybe separate by folders and put it in a markdown any agent will read. The markdown folder belongs at the top of the repo, as the general place for the repo's markdown.
**Summary:** tools/build_submission.py now writes report/submission/main/ (zk67_adl94_qh229/ and zk67_adl94_qh229.zip, the submission), backup/ (no JavaScript, zk67_adl94_qh229_backup.zip) and backup_plain/ (plain HTML, zk67_adl94_qh229_backup_plain.zip); every zip still holds a zk67_adl94_qh229 folder. New report/submission/README.md (kept by the build) says in bold to submit main/zk67_adl94_qh229.zip and that the others are emergency copies. The same is stated in AGENTS.md (layout rows for report/submission/ and markdown/), the project README, report/README.md and docs/ref/final-report-requirements.md. markdown/ (STRUCTURE.md, EDITING_NOTES.md) now sits at the top of PICOL-ball.
**Files:** tools/build_submission.py, report/submission/ (new layout, README.md new), markdown/ (moved from report/markdown/), AGENTS.md, README.md, report/README.md, docs/ref/final-report-requirements.md, docs/log/2026-12.md, PROMPT_LOG.md; portfolio pages (rebuilt).
**Tests:** Build ok (main 7 files 0.4 MB zip, backup 51 files 3.7 MB, backup_plain 48 files 3.6 MB); docs_check 0 problems.


## Report submission: plain HTML backup removed, 2026-12-14
**Prompt:** Remove the plain version of the backup. Also, why is the submission folder greyed out in the editor, is it still ignored?
**Summary:** tools/build_submission.py no longer builds the plain HTML copy (the HTML simplifier and its basic.css are deleted), so report/submission/ holds only main/ (the submission) and backup/ (no JavaScript). report/submission/backup_plain/ is removed from the repo. Docs updated: report/submission/README.md, report/README.md, AGENTS.md, docs/ref/final-report-requirements.md, markdown/STRUCTURE.md, markdown/EDITING_NOTES.md. Git check: the submission folder is not ignored (git check-ignore finds no rule and all its files are tracked and pushed); the grey in the editor was a stale view of the old .gitignore rule.
**Files:** tools/build_submission.py, report/web/basic.css (removed), report/submission/backup_plain/ (removed), report/submission/README.md, report/README.md, AGENTS.md, docs/ref/final-report-requirements.md, markdown/STRUCTURE.md, markdown/EDITING_NOTES.md, PROMPT_LOG.md.
**Tests:** py_compile ok; build ok (main 0.4 MB zip, backup 3.7 MB zip); docs_check 0 problems.

## Report gameplay video, 2026-12-15 (Codex)

**Prompt:** Update the report to use https://youtu.be/kEfBdUXh43g, zip the website in submission/main, commit and push. The owner confirmed both archives and a one-time commit and push exception.

**Changes:** Updated the iframe and fallback link in report/web/index.html. Rebuilt the main course folder and zk67_adl94_qh229.zip using the project packaging function and archived the full web folder as web.zip. Left the emergency backup unchanged.

**Checks:** Both ZIPs passed CRC and extracted file comparisons (7 course files, 8 source files). docs_check passed. System Python ran 160 tests with 16 errors including missing pygame and 26 skips. No hardware or live playback test.
