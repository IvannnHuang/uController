# Project log

Updated: December 2, 2026 (America/New_York).

This log reconstructs the work in this conversation and records subsequent meaningful changes. Entries are chronological within the date; exact times are omitted where no reliable timestamp was captured. Hardware and GUI values below are historical observations, not a live feed.

## Current status

| Area | Latest status |
| --- | --- |
| Hardware | Pico 2; MPU-6050 at 0x68 |
| Pins / USB | GP8 SDA; GP9 SCL; GP15 button; port auto-detected (COM18 on Dec 2) |
| Firmware | MicroPython v1.29.0; streamer saved as main.py |
| Rotation | User-verified in two poses |
| Reset | User-verified; displacement stays stopped |
| Software | 46 checks passed (Dec 2, GUI checks included) |
| Position | Scrapped by user decision; shots classified from rotation only |
| Calibration | Six-face run Dec 2: scale ~1.0; Z offset -0.176 g caused the 0.85 g |
| Shots | Rule + trainable classifier implemented; physical labelled test pending |
| Preference | Keep IMU experiments; defer camera tracking |
| Handle | CAD implemented; first print and physical fit pending |
| Session logs | Every live sample auto-logged; `tools/analyze_session.py` |
| Game | pygame ball-machine and wall modes; paddle play pending |
| Next | Play with the paddle; tune latency/window; retrain shots (8+ each) |

## 2026-11-12 / 01 / repository and wiring inspection

Request: inspect the connected PICOL-ball prototype and use the actual IMU wiring.

Findings: the repository initially contained a wiring guide and a MicroPython I2C scanner using GP0/GP1. The user supplied SDA=GP8 and SCL=GP9. They later confirmed the button as GP15, physical pin 20, with a series resistor to GND. USB at the top and components facing the viewer defines the board orientation. Resistor value remains unknown.

Changes: updated the scanner, README, and SVG to GP8/GP9; added a debounced GP15 check using the internal pull-up. A standalone button check does not perform gyro calibration.

Validation: Python syntax and SVG XML/pin-label checks passed. A physical button press has not been verified.

## 2026-11-12 / 02 / initial serial investigation

Windows detected COM3 as a Pico USB serial device. A .NET serial probe needed DTR/RTS enabled to get a response. The board returned an application prompt, `input a command:`, and `Ki:` rather than a MicroPython REPL.

The probe sent Ctrl-C and a Python identification command before this interface mismatch was known. Its effect on the original command interpreter is unknown; Python commands were not sent to that interpreter again. The later firmware backup captures the board at backup time, not a guaranteed pre-probe state.

Decision: prepare matching MicroPython streaming firmware rather than guess the unknown application's commands. No firmware was changed in this initial investigation.

## 2026-11-12 / 03 / desktop GUI and matching data stream

Request: create a Python GUI that reads IMU data and displays statistics, including a simulation mode.

Changes: added a Tkinter dashboard, validated packet model, bounded background serial reader, simulation, orientation estimate, charts, gyro calibration, heading reset, and CSV recording. Added project-local pySerial 3.5 and a Windows launcher. The serial reader does not send application commands.

Added firmware/stream_imu.py for approximately 50 Hz JSON lines containing elapsed device time, raw XYZ acceleration in g, raw XYZ gyro in deg/s, temperature, and debounced GP15 state. It verifies WHO_AM_I, configures +/-16 g and +/-2000 deg/s ranges, and uses wrap-safe tick differences.

The GUI subtracts calibrated gyro bias for its gyro plots/stats. CSV retains raw gyro plus applied bias and estimated angles. The initial paddle view is a flat outline projected with estimated orientation, not a translation-tracking 3D scene.

Validation: the initial 10 automated tests passed. Actual Tkinter smoke checks exercised simulation, rendering, calibration, heading zero, CSV output, mocked USB events, stale data, disconnect, and close. Visual inspection led to selector-contrast and footer-layout fixes. No real sensor data was claimed during those simulation checks.

## 2026-11-12 / 04 / original firmware backup and MicroPython installation

Request: perform the actual upload and connect live data to the GUI. The user also installed the Raspberry Pi Pico VS Code extension. The upload was performed directly with command-line tools; the extension was not required for it.

Raspberry Pi picotool 2.3.1 identified a Pico 2 / RP2350 with 4 MB flash and an existing program named MPU6050_IMU built with SDK 2.3.0. Supported USB reboot avoided needing a physical BOOTSEL press.

Before replacement, the full flash was saved and verified as an 8 MB UF2 container outside Git:

```text
C:/Users/zk67/AppData/Local/PICOL-ball/device-setup/pico2-original-20261112.uf2
SHA256 ed06adf2d6e95714f7368c6d706a53e378d0d96180f1bd4fa80b65a29c7fcc60
```

Official Pico 2 MicroPython v1.29.0, release image dated 2026-08-24, was inspected and programmed with verification. Firmware image SHA256:

```text
6bfc5d110f293870f60150468dfeec8aec5323b57415a0b9a86e6c334e876e93
```

mpremote 1.29.0 was installed in the project environment for deployment. The streamer was copied as main.py, verified by SHA256, and the board rebooted. The MicroPython USB connection appeared as COM4. The original firmware was replaced; its backup remains available locally and is not included in Git.

## 2026-11-12 / 05 / real data and calibration checks

Hardware checks: GP8/GP9 scan found 0x68; WHO_AM_I matched 0x68; GP15 read released (1). The first five-second desktop read parsed 250 samples at approximately 49.96 Hz with zero invalid lines or sensor errors. A live GUI displayed real readings on COM4.

Observation: measured stationary acceleration magnitude was approximately 0.84-0.85 g. Sensor reset did not remove the discrepancy. Its cause remains unresolved; do not assume it is a single scale error or claim calibrated acceleration.

Adjustment: stationary gyro-bias calibration accepts moderate acceleration-magnitude error and records the observed rest magnitude for gravity-feedback gating. It does not rescale raw acceleration or replace a multi-orientation accelerometer calibration. A regression check increased the suite to 11 tests.

A GUI launch immediately after Pico reset initially failed because the USB port had not finished reappearing. Reconnecting after enumeration restored the live stream. This is relevant when changing firmware or resetting the board.

A later live GUI report showed completed calibration with approximate gyro bias (-3.187, -2.944, -1.208) deg/s and rest magnitude 0.841 g. Calibration is held in desktop memory and resets on a new session; it is not a permanent sensor correction. Physical GP15 press/release remains unverified.

## 2026-11-12 / 06 / class repository review

Request: clone git@github.com:IvannnHuang/uController.git and learn from its class IMU demo.

SSH failed because GitHub's host key was not trusted on this machine. The same repository was cloned over HTTPS to the sibling directory ../uController. SSH security settings were not weakened. Reviewed commit: c9e7ad67cd91681b714bf86e03903696c4061fbe. The class checkout was left unmodified.

Reviewed the generic MPU6050 demo and the Lab 3 PID helicopter IMU code. The Y-rotation example uses accelerometer X/Z, atan2(-ax, az), and gyro Y; the prompt log records an earlier wrong-axis problem and the need for matching gyro/accel signs. The examples also demonstrate circular sample buffers and low-pass/complementary filtering.

PICOL already used the same sensor-space gravity/gyro convention. The review informed axis regression cases. No class source code was copied. See [class reference notes](class_imu_reference.md).

## 2026-11-12 / 07 / first Y-direction adjustment

Request: correct the Y rotation that appeared reversed.

Changes: reversed the Y component in the view quaternion; shared that corrected view between the paddle, angle readouts, and CSV angles; separated display heading zero from sensor fusion. Raw sensor data remained unchanged. Added tests for both Y directions, movement through 90 degrees, preserved pure X/Z rotation, and heading reset at a mixed pose.

Validation: 15 tests and synthetic GUI/CSV checks passed. A moving-tilt test's initial 0.3-degree tolerance was too tight for the existing 20 ms filter response; it was set to one sample's rotation (0.6 degrees at 30 deg/s). This did not establish physical direction agreement.

Subsequent user observation: Y rotation is still opposite to the real paddle in its current pose. Therefore this adjustment is **not accepted as the final physical fix**. Do not close the issue on the basis of those synthetic tests. Step 1 will establish mounting and camera frames explicitly.

## 2026-11-12 / 08 / sensor sleep and all-zero data

During live GUI verification, packets arrived but contained zero acceleration, zero gyro, and a fixed 36.53 C value. Direct inspection found WHO_AM_I=0x68, power register 0x40 (sleep), default configuration, and all-zero data registers. Waking and configuring the sensor restored nonzero readings. The event that reset the sensor was not established.

Changes: factored sensor configuration into a reusable method. On an all-zero 14-byte data block, the driver checks sleep, restores configuration if appropriate, and reports persistent all-zero data as an error instead of sending a normal-looking packet. Two regression checks brought the suite to 17 tests.

Deployment: the updated streamer was copied to main.py and its SHA256 matched:

```text
ce7aed1fa5633523386dfd4c60f81293f7880143298dc26c95898c67ff29e727
```

Hardware checks: an intentional sleep test recovered nonzero readings. One immediate post-recovery power-register read still reported 0x40; a subsequent three-second stream check received 150 packets, 147 distinct sensor readings, and no errors. A later GUI check reported 250 packets, zero invalid lines, and completed stationary calibration.

Limit: this is observed recovery for the tested condition, not proof of every power/I2C fault scenario. The zero-data guard does not detect every possible frozen nonzero sample. The cause of the sensor reset and the inconsistent immediate power read remain follow-up observations if the issue recurs.

## 2026-11-12 / 09 / renewed Y report and movement-tracking plan

User report: in the current pose, Y rotation still appears opposite to real movement. The user also requested a 3D paddle recreation and asked whether side-to-side and up/down path tracking are possible, with a plan before execution.

Decision: physically verify orientation first; build a volumetric scene second; measure IMU-only translation feasibility third; choose an external position reference if necessary. Keep reliable orientation and validated position tracking as separate acceptance criteria.

The plan calls for explicit sensor/paddle/world/camera frames, physical tests from the current pose and after a 90-degree pose change, accelerometer characterization before integration, and measured drift/endpoint tests. Camera-plus-marker tracking is a proposed fallback. No new orientation fix, 3D scene, or translation experiment was executed as part of the planning turn.

## 2026-11-12 / 10 / durable Markdown and HTML documentation

Request: write the plan into repository Markdown, document the work consistently, and provide HTML for easy viewing.

Changes: added the canonical execution plan, this project log, repository documentation guidance, and a generated offline HTML notebook. Linked them from the README and corrected earlier text that implied physical Y-direction acceptance. Added a repeatable standard-library build command so HTML can be regenerated from Markdown.

Validation: generated the offline notebook from four Markdown sources; checked balanced HTML, 44 unique anchors, and 69 local links/assets; syntax-checked the builder; and rendered the page in a separate headless browser profile. These are documentation checks, not new physical IMU or orientation acceptance tests.

Scope: documentation and its local viewing/build tools. The physical Step 1 investigation and later tracking phases remain pending. No sensor settings or application behavior were changed in this documentation task.

## 2026-11-12 / 11 / implemented Y fix and physical acceptance

Request: focus on implementing the still-reversed Y movement rather than additional planning/documentation.

Changes: removed the quaternion Y-component reflection from desktop/model.py. The view now uses physical orientation. Added a proper quaternion relative-reference transform and a working Set neutral button in desktop/app.py. Heading zero remains independent; calibration/estimator resets clear the neutral reference. The model, readouts, and CSV angles share the same view orientation. Firmware was not changed.

Validation: all 19 tests passed, including neutral-reference Y motion from a 90-degree initial pose and mixed-rotation composition. A real Tkinter check verified the Set neutral button, positive Y pitch, model rendering, relative rotation, and matching CSV output. Closed the old dashboard and restarted the changed code on COM4; its report showed USB / LIVE, 249 samples, zero invalid lines, and completed calibration.

Physical acceptance: the user clicked Set neutral and reported that Y now matches real movement in the starting pose. The user then repeated from a roughly 90-degree different holding position, set neutral again, and confirmed that Y, X, and Z all follow correctly. Step 1 is accepted for these checks. No 3D translation or path tracking was implemented or claimed.

## 2026-11-12 / 12 / simple 3D scene and IMU displacement concept

Request: build a very simple 3D paddle scene and investigate movement through space. Implemented a perspective renderer with approximate 40 x 20 x 1.7 cm paddle geometry, contrasting front/back, visible thickness, reference grid, shadow, orbit/zoom controls, and a path trail. The mesh origin is assumed to coincide with the IMU point; true mounting offset and exact paddle dimensions are not measured. The user-confirmed Y-direction fix remains intact.

Added desktop/tracking.py: an explicitly experimental rest-baseline and inertial-integration test. It collects a stable one-second baseline, estimates a one-pose accelerometer offset, removes gravity in physical coordinates, and integrates timestamped acceleration/velocity. It uses a small acceleration noise gate without forcing constant velocity to zero. Gyro-only orientation propagation during capture avoids absorbing translation into tilt. Live position is pinned unless a test is explicitly started. Simulation uses a separately labeled synthetic path. CSV now includes physical-world position estimates, linear acceleration, test phase, zeroing offset, physical quaternion, and view-frame quaternion, for 35 columns total.

Validation: analytical tests check all displacement signs, ideal known-distance motion, rotation/gravity separation, tilted-sensor translation, continuous velocity under zero acceleration, unstable baselines, timestamp gaps, saturation, stopping, and resetting. GUI checks exercised mesh rendering, orbit, synthetic path, controls, neutral reset, CSV agreement, and stale-data pause. The live scene received approximately 50 Hz on COM4. These establish implementation behavior, not physical position accuracy.

User feedback: the first 3-second trial appeared to rotate only. The live state was orientation-only at inspection; the cause of the earlier attempt was not established. Extended the live experiment to 10 seconds, exposed its state, prevented neutral changes during an active test, and preserved interruption reasons. Diagnostics later showed real arming/capturing/stop/reset transitions and a sensor-error pause. The user then observed apparent self-motion and unreliable position. This is negative physical feedback; the prototype is not accepted as proper position tracking. Multi-orientation accelerometer calibration and measured endpoint/drift benchmarks remain pending.

## 2026-11-12 / 13 / fixed Reset scene and clarified drift

The user asked why the paddle moved by itself and why Reset seemed ineffective. Explained that inertial integration accumulates sensor/orientation errors; the self-moving path is an unvalidated estimate, not measured position. The user explicitly chose to keep the experimental IMU test instead of adding camera/marker tracking.

Replaced the limited position reset with Reset scene: it stops integration; clears displacement, velocity, elapsed time, baseline, and trail; recentres the camera; and makes the current fresh pose neutral when calibration is not running. New sensor packets cannot restart integration. In simulation, Reset also pauses synthetic movement until Restart demo. Live rotation continues. The button is labeled IMU test (10s), idle mode says position is not measured, and active estimates explicitly say they drift. Sensor pauses now preserve the actual error text.

All 31 tests passed with PICOL_TEST_GUI=1, including direct invocation of the actual Reset scene button from a displaced, moving state and verification that 100 subsequent packets do not resume displacement. The reopened live GUI reported 276 packets, zero invalid lines, completed calibration, and zero displacement/velocity in idle state. The user confirmed Reset scene now clears the trail, recentres the paddle, and keeps position fixed until another test. This confirms Reset behavior; it does not validate the IMU path.

## 2026-11-12 / 14 / requested Git checkpoint

User observation: lifting the paddle initially moved it upward correctly in the scene, followed by apparent acceleration/runaway along scene Y until it went off-screen. This is useful qualitative progress, not a measured accuracy result. Residual integrated velocity and acceleration/gravity-estimation error are plausible contributors; the exact error source has not been isolated.

The pre-checkpoint GUI snapshot showed a completed 10-second IMU test with estimated position approximately (-1.01, -2.10, -0.51) m and no paddle polygons in view. These are estimator outputs, not ground truth. Preserved a [GUI estimator snapshot](checkpoints/2026-11-12-imu-3d-prototype.json) with the user observation for later comparison.

The user requested committing/checkpointing this exact prototype. Checkpoint scope: Pico streaming and calibration, physically accepted rotation directions, simple 3D scene, explicitly experimental IMU displacement, fixed Reset scene, tests, and local Markdown/HTML documentation. Known drift and intermittent sensor-error pauses remain open. Firmware backups, the Python environment, screenshots, and the separate class checkout remain outside the checkpoint. No new tracking-algorithm changes were made for this checkpoint.

Validation: rerun the full 31-check suite with GUI controls enabled, rebuild HTML, verify local documentation links and whitespace, then commit on the current branch and create the annotated tag checkpoint/imu-3d-prototype-2026-11-12. The final Git identifiers are reported after the commit; no remote push was requested.

## 2026-11-12 / 15 / concise report and diagrams

Request: shorten Markdown bullets, prepare diagrams for a weekly report, and add reporting work to the plan. Added a concise weekly report, system/drift/bench-test figures, editable diagram sources, and report-ready exports. Shortened the README, plan, current-status summary, and class-reference bullets. Detailed history remains in this log.

Clarified status: Reset is fixed; integration drift is not. The report separates 31 software checks and user-confirmed rotation/Reset from the unvalidated displacement experiment. Six-face accelerometer calibration, gravity-residual inspection, confirmed-rest velocity updates, and measured tests are planned; no drift-fix algorithm was implemented in this documentation task. Camera tracking remains deferred by user choice.

Validation: checked two HTML documents and 121 local links; validated all three SVG/PNG/Mermaid exports and the PDF. Visually inspected each diagram. README bullets are at most 10 words; plan bullets at most eight; weekly-report bullets at most nine. Application code and the saved checkpoint were unchanged; the 31-check result is the checkpoint's prior result.

## 2026-11-12 / 16 / save for the next session

The user requested a quick commit and push before returning later. Position tracking remains the next fix: investigate drift and Y runaway, calibrate acceleration, verify gravity removal, and run measured movement tests. Current rotation and Reset behavior remain user-verified. This update changes documentation/report artifacts only; the 31-check result is from the tested checkpoint.

## 2026-12-02 / 17 / printable handle fit prototype

Request: model the handle first for a 192 mm cubic print volume, retain pin
headers for now, expose USB and BOOTSEL, and defer a lightweight honeycomb head.
The user chose extra room for either plug-on or soldered wiring. Keep one current
design in Git rather than duplicate version folders.

Evidence: user measured Pico approximately 50 × 21 × 9 mm including headers,
USB overhang approximately 1 mm, and MPU breakout 25 × 18 × 5 mm. The official
Pico 2 datasheet specifies the PCB as 51 × 21 × 1 mm; the model uses 51 mm length.
Six millimetres for a future soldered assembly is unconfirmed. Jumper housing,
wire bend, header direction, external GP15 button size, and mounting pads are
not measured. Source: the official datasheet linked in [CAD instructions](../cad/README.md).

Implemented: `cad/handle.py`, `handle.step`, `handle_tray.stl`, `handle_cover.stl`,
`handle_preview.png`, and `cad/README.md`. Six files in one CAD folder; the source
overwrites the four generated artifacts. Dependencies are pinned in the script
and cached outside the repo by uv. Tray is 36 × 164 × 28 mm; printed cover is
34.8 × 140 × 3.6 mm; assembled grip is 36 × 140 × 30.4 mm, plus a 24 mm head tab.
Cavity is 30 × 113 × 24.8 mm. USB exits the butt; a 20 × 22 mm open-ended cover
window exposes the approximate BOOTSEL location. Cover uses an alignment lip
with 0.3 mm side gap and tape/bands, not a snap fit.

Decision: no fixed board posts, allowing removable insulating spacers for
upward or downward connectors. Paired tie slots and tape provide prototype
retention. The model checks alternative upper/lower wiring envelopes; these
do not establish actual hardware fit. A 22 × 24 × 12 mm tab with two Ø4.4 mm
holes reserves a two-M4-bolt fork interface. No fork/head, printed thread,
external GP15 button mount, or impact rating is included.

Validation completed: `uv run PICOL-ball/cad/handle.py` passed valid BREP and
single-solid checks; each part sits at Z=0 within the 192 mm bounds. Exported
STLs are watertight, consistently wound, positive-volume, single-component
meshes (tray 1228 triangles; cover 76). Assembled cover has no solid collision
with the tray. Declared board/header/wiring envelopes and USB/BOOTSEL corridors
clear the geometry. STEP round-trip restores two solids and their volumes.
Visually inspected the rendered geometry/layout preview. A STEP export API
mismatch and preview shading incompatibility were corrected before the final
successful build. No printer, slicer toolpath, physical fit, or load test was run.

Documentation: updated current scope, acceptance/dependencies, README and
class-reference mounting note; added CAD guide to the offline notebook builder.
The November 12 report remains a historical report, with no new experiment to
append to it. Rebuilt notebook and weekly-report HTML from canonical Markdown.
Checked 145 local HTML links/assets and unique page anchors. Firmware, tracking code, and user-confirmed axis conventions remain unchanged.
The earlier 31 software tests are historical, not rerun for this CAD-only work.

Artifact SHA256 values (relative to PICOL-ball):

```text
cad/handle.py          5fd29de56c7ac5744bf3d72a53eb20440f6a9a19db309be299da8879759a440f
cad/handle.step        736f658da4d5e18b5c66d685f22518001725ee2eedc0651bbbe33cf030180193
cad/handle_tray.stl    af440d034e3c52e9a65f4d051a8c54c69b15aaa252c1c120c8aa0cdd527d2360
cad/handle_cover.stl   ca992b9f595d58f873d8043a17de0f237554c4fd2f9cb8095653ddc07a0fe2c8
cad/handle_preview.png e92903c9cb1d7588620233a75f1764294080d1c7b3abe2177f109581f4141eaa
```

Next: slice the two oriented STLs at 100% scale; print and dry-fit actual boards,
jumper wires and USB cable; adjust spacers and secure MPU without independent
movement; check BOOTSEL and cover access. Confirm mounting directions physically
before tracking experiments. Design the head fork only after handle fit and
joint dimensions are accepted. Head strength and IMU integration drift remain open.

## 2026-12-02 / 18 / drift-bounded tracking for gameplay

Request: replace the runaway position experiment with an approach that resists
drift; the planned game may make players recalibrate at intervals.

Diagnosis: a 0.15 g rest-magnitude error is about 1.5 m/s^2 of false
acceleration once the paddle tilts away from the one-pose baseline. Double
integration grows it with t^2 (about 6.6 m in 3 s); velocity was never reset.
Even 0.01 g leaves about 5 m after 10 s, so calibration alone cannot fix it.

Decision: stop pursuing continuous IMU position. Use rotation for aim,
detect swings as events, allow only short-burst motion, and re-anchor
each serve.

Implemented:

- `desktop/accel_cal.py`: six-face collector and least-squares offset/scale fit;
  saved per computer to `%LOCALAPPDATA%/PICOL-ball/accel_calibration.json`.
- `desktop/tracking.py`: `PaddleTracker` replaces `PositionTracker`; zero-velocity
  update after 0.25 s still, rest-bias learning, velocity leak (1 s), spring to
  home (2.5 s moving, 0.6 s still), and +/-50/50/40 cm clamp.
- Swing events: start at 250 deg/s or 1.5 g; report peak speed, peak linear g,
  strength, sweep direction, and face angle from neutral.
- Ready (button or GP15): 1 s still refreshes gyro bias, heading, neutral and home.
- Gyro bias slowly refines while still (limits yaw drift).
- Live port auto-detects the Pico (VID 0x2E8A, PID 0x0005); `run_live_gui.bat`
  no longer forces COM4.
- CSV keeps 35 columns; position-phase columns now hold tracker state,
  still time, and calibrated acceleration.

Evidence: 8 s stationary capture on COM18: rest 0.845 g; clean noise about
0.003 g and 0.05 deg/s; one desk knock (80 deg/s). Replayed uncalibrated through
the new tracker: maximum offset 3.9 cm during the knock, back near home and
still afterwards, no false swing. 38 checks passed with `PICOL_TEST_GUI=1`.

Limits: swing thresholds, direction labels, and face angle are synthetic-tested
only. Six-face calibration has not been run on the sensor. Short-burst offset is
a visual cue, not measured position.

Next: run Accel calibration, then Ready; record soft/medium/hard swings and
tune thresholds from the CSV.

## 2026-12-02 / 19 / session logging and drift-path analysis

Request: log all live data while the user tests, analyze the drift path, and fix it.

Added `desktop/session_log.py`: every live sample goes to
`%LOCALAPPDATA%/PICOL-ball/sessions/session-*.csv` (41 columns: raw and
calibrated accel, gyro, bias, orientation, tracker state/position/velocity,
linear accel, rest bias, events for Ready, swings, accel calibration). Added
`tools/analyze_session.py` (text summary plus SVG of position, velocity, linear
accel, angular speed, yaw, with events). GUI tests log to a temp folder.

Evidence, hand-held session (about 250 s, 49 Hz, zero saturated samples):

- 31+ swings detected, mostly 280-430 deg/s ("soft"); one 755 deg/s.
- Accel calibration did not finish: faces were shown for under 0.8 s by hand.
- Rest stayed 0.848 g; steady poses covered only +Z, so in-play auto-fit failed.
- First tracker version sat at the 50 cm clamp 14.6% of the time: a hand-held
  paddle is never below 6 deg/s, so velocity never reset.
- Slow-motion residual acceleration was zero-mean (+/-0.6 m/s^2): mostly real hand
  motion. Above 30 deg tilt, rest magnitude rose about 0.04 g (axis scale mismatch).
- Remaining runaway (166-168 s): after a hard shake, tilt estimate was about 20 deg
  wrong; gravity correction was disabled while "moving" and the steady gate
  failed, so about 3 m/s^2 of gravity leaked sideways into position.

Changes, each checked by replaying the log through the tracker:

| Change | Clamp time | Between-swing p90 |
| --- | --- | --- |
| First version | 14.6% | 60 cm |
| Hand-steady ZUPT (25 deg/s, 0.12 s) + leak 0.4 s / home 1.0 s | 3.4% | 35 cm |
| Velocity reset at swing end | 2.0% | 32 cm |
| Tilt correction on except mid-swing | 0.0% | 19 cm |

Gyro-bias learning now uses a separate strict rest gate (6 deg/s, 0.03 g) so hand
tremor is not absorbed. Six-face collector accepts hand-held faces (0.5 s window,
0.02 g / 5 deg/s spread, 0.85 dominant-axis ratio). 38 checks passed.

Limits: replay metrics measure drift symptoms, not true position; there is no
ground-truth reference. Short-burst offset remains a visual cue.

Next: complete hand-held six-face calibration, record another session, and
compare tilt-dependent magnitude error and clamp time.

## 2026-12-02 / 20 / shot classification replaces motion tracking

User feedback: after accel calibration, spring-to-home kept recentring the paddle
while it was held away from the anchor. Decision (user): scrap position tracking;
classify swings into shots (forehand/backhand, topspin, slice, lob, smash, dink).

Calibration result (hand-held, six faces): scale X 0.995, Y 1.008, Z 1.022;
offset X +0.061, Y -0.012, Z -0.176 g. The long-standing 0.85 g rest reading was
a Z offset, not a range/scale-coefficient error. Sampling rate is not a drift
cause; 50 Hz is adequate for swing events.

Implemented:

- `desktop/tracking.py`: `SwingDetector` (no integration). Swing from 150 deg/s
  to below 80 deg/s for 100 ms (max 1.2 s, min 15 deg turned). Head path is
  integrated omega x head direction: rotation only, no accelerometer.
- `desktop/shots.py`: player frame fixed at Ready (forward = front-face direction,
  up = gravity). Features: side (leading face), path elevation, face openness,
  overhead start, speed. Built-in rules; `ShotBook` k-NN (k=3) on the user's
  labelled swings in `%LOCALAPPDATA%/PICOL-ball/shots.json`.
- GUI: Mode (Play / Train: <shot>), Swap forehand/backhand, Clear training;
  head-tip trail; shot banner. Synthetic demo position removed.
- Session log columns: state, rest time, angular speed, linear accel.

Validation: 46 checks pass, including synthetic forehand/backhand topspin,
drive, slice, lob, smash, dink, swap, training persistence, and a GUI
Ready-then-swing classification. Assumes sensor +y points toward the paddle
head and +z is the front face; training absorbs mounting differences.

Replay of the 400 s Dec 2 session (unlabelled waving, not deliberate shots):
66 swings; median peak 261 deg/s, so the 300 deg/s dink rule is too high for
this user. Built-in thresholds are unvalidated; training is the intended path.

Next: train 5+ examples per shot; then record labelled test swings and measure
accuracy per shot (target: 9 of 10).

## 2026-12-02 / 21 / training check and the first game

Training review (user's 22 examples): leave-one-out accuracy 0/22. Cause: each
stroke produced two swing events 0.3-1.0 s apart (stroke and recovery, opposite
directions), both stored with the label; every shot was about half "forehand",
half "backhand". At Ready the board lay flat (gravity on sensor +Z), so the
head/face assumptions did not match the hand-held breadboard.

Fixes: `StrokeGrouper` (swings within 1.0 s form one stroke; keep the fastest);
mounting-independent k-NN features (rotation axes in the player frame; player
up/forward in the sensor frame at peak); legacy examples are ignored.
`tools/retrain_from_session.py` replays a log with the current pipeline. On the
Dec 2 log: 13 strokes, still about chance; within-shot variation is large and
there are 1-5 examples per shot. Not written over the user's file.

Game (`game/`): pygame, 1280x720 at 60 fps (`tick_busy_loop`; `tick` oversleeps
on Windows timers). Fixed-step physics at 240 Hz with drag, spin, bounce, net and
wall; planning uses the same stepper, so strike points are exact. Ball machine
(net) and wall rally modes, called shots, targets, streaks, rallies. Contact uses
the new `SwingDetector.pop_contact()` event (first sample below 85% of the peak),
minus 50 ms latency; window -300/+150 ms.

Sounds: hits cut from `New Recording 126.m4a` (AAC 48 kHz stereo, 8.9 s;
sha256 ebbb7a4f...c769c758) at 1.824, 4.300 and 6.293 s; 300 ms mono 44.1 kHz,
normalized, 150 ms fade. Decoded with PyAV in the local .venv (tool only).

| File | SHA256 |
| --- | --- |
| game/assets/sounds/hit1.wav | fbefd874...9e2f |
| game/assets/sounds/hit2.wav | 51b06aa7...49d |
| game/assets/sounds/hit3.wav | e446485f...b11b |

Validation: 55 checks pass, including feed reachability, well-timed shots landing
in (9+/12 per shot), dink/lob depth, timing aim direction, net and wall physics,
contact timing, stroke grouping, and a headless demo run of both modes. Paddle
play with real swings has not been verified.

## 2026-12-02 / 22 / hits register on the forward swing

User report: in the game it did not feel possible to hit the ball. Cause: 16 of
28 logged swings were one continuous motion with two speed peaks (backswing, then
forward swing); the detector gave one contact per swing, at the backswing peak,
which was too early and ignored.

Fix: a contact at every speed peak (re-arm after speed dips below 50% of the
peak). The game holds contacts more than 80 ms early and plays the strongest;
window widened to -350/+250 ms; EARLY/LATE by N ms feedback; live swing meter;
paddle reaches to the strike point and follows through. Paddle contacts are logged
to `%LOCALAPPDATA%/PICOL-ball/games/game-*.csv` for tuning.

Evidence: on the Dec 2 log, 27 of 28 swings now give a contact and the forward
swing gets its own. 59 checks pass, including backswing-then-forward resolution.
Not yet verified by the user in play.

Next (user): replace motion-based shot recognition with a simple Wii-style swing
threshold.

## 2026-12-02 / 23 / first-to-5 match, Wii-style swings

User request: step back from shot recognition to a simple Wii-remote-style swing
threshold, and make the ball machine a game to 5 points.

Changes (`game/main.py`, `game/paddle.py`): any detected swing peak is a hit;
`PaddleInput` no longer classifies. The game picks the shot (`auto_label`): smash
when the strike is overhead, dink on short feeds, otherwise drive, or topspin when
swing power > 0.55. Net mode is a match: in = your point (WINNER if in the aim
zone), net/out/miss = machine's point; at 5 an overlay shows the result and a
swing or Space (after 1.5 s) restarts. Scoreboard at top centre. Keyboard is now
Space to swing, Shift + Space for a hard swing. Wall mode unchanged apart from the
automatic shot.

Validation: 62 checks pass (new: automatic shot choice, points, match end at 5,
restart guard, a miss scores for the machine). Headless screenshots of play and
the game-over overlay checked. Not yet played with the paddle by the user.

## How to add an entry

For each meaningful session or change, record date and purpose, observed evidence, changed files/behavior, validation and its limits, decisions, unresolved issues, and the next action. Include commands or artifact locations needed to reproduce the result. Never substitute a planned test for a completed test or a synthetic result for physical confirmation.

Update the plan's status when evidence justifies it. Rebuild the HTML with python tools/build_docs.py. Keep backups, credentials, personal captures, and large experiment data out of Git unless explicitly intended for the repository.
