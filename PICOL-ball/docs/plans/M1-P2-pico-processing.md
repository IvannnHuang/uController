# Pico motion processing proposal

> **Summary:** Make Pico 2 authoritative for motion processing and game simulation, with a PC display and training tool.
> **Status:** native SDK implementation installed; software and sustained timing checks pass. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Physical play check on COM21. [Build/run guide](../ref/native-runtime.md).

## Native SDK results after owner resumed work

The owner released the two-failed-fixes pause and existing native implementation, dependency and deployment authorizations remained applicable. C++ firmware now owns acquisition, calibration, fusion, ready pose, segmentation, inference, shot mapping, ball/contact physics, opponent, score and difficulty. A cooperative scheduler processes one template per pass and uses bounded USB writes. The PC renders/interpolates state, forwards commands and opens the existing recording/training UI in raw mode.

The initial native stress run exposed a roughly 6.9 ms full-match stall and 19 estimated missed intervals. Incremental matching resolved it. Subsequent 60-second synthetic recognition/autoplay runs held approximately 200.4 Hz with zero missed-sample, I2C-error and game-overrun counters. The final build measured a maximum scheduler pass of 1.731 ms. Its 60-second monitor accepted 1,200 snapshots and discarded one undecodable line; this counter is separate from sensor misses. These are observed bounds, not a universal worst-case proof. Actual physical swing recognition, new-player rallies, cable unplug/replug and end-to-end latency remain pending.

Native numerical tests compare calibration/fusion, synthetic gesture labels, ball collisions and short game sequences against the desktop reference. Float32 deadline comparisons allow two 10 ms steps of tolerance. Native opponent randomness uses xorshift. PC display interpolation buffers 50 ms. Current profile remains the existing right-handed 33-template database; adding recordings requires rebuilding the image.

The device enumerates as COM21 with SDK USB PID 0x0009. `run_game.bat` now launches the device display. T opens Motion Lab after raw-mode acknowledgement. USB checks passed duplicate command handling, heartbeat loss/recovery and about 99 raw packets in one second. The 600-frame live device rendering smoke passed. Source for the superseded MicroPython prototype was preserved under ignored logs/micropython-prototype-source and removed from active code.

Arm GCC 10.3.1 was reused. Authorized additions were Pico SDK 2.2.0, CMake 4.5.1, Ninja 1.13.2, ziglang 0.17.1 and clang-format 23.1.5. Original MicroPython UF2 and main.py are retained for recovery. Firmware installation was authorized and completed; no commit or push was performed.

## Earlier MicroPython prototype results, 2026-12-03

Owner approved the full target, firmware installation/testing, dependency installation and native implementation. The portable package now runs fusion, calibration, recognition and game rules on Pico, with a separate protocol-v3 desktop display. The original firmware has been restored after timing experiments. The migration remains incomplete.

The generated package reuses desktop algorithms through `tools/build_pico.py`. Simple record classes and sequence unpacking are adapted for MicroPython. `firmware/runtime.py` owns processing and simulation. `desktop/device.py` consumes snapshots through `--device-game`. The original desktop mode remains the usable default. The candidate uses an instance-local xorshift generator, so seeded opponent sequences differ from the original Python generator. A synthetic test compares engines with a common generator.

Measured on the actual Pico 2, initial per-template matching took about 54,013 us. A compiled C module reduced this to about 428 us. Fusion and pose measurements with native helpers were approximately 469 us and 322 us. These are averages over 20 calls, not worst-case guarantees. Native module compilation uses the existing Arm GCC 10 installation, MicroPython v1.29.0 headers under ignored logs, and newly authorized pyelftools 0.33.

Three approximately 12-second serial observations yielded about 142 Hz initially, 171 Hz after native kernels and incremental encoding, and 136 Hz after compact 20 Hz snapshots. They reported 592, 307 and 737 additional missed samples respectively. The final run was still rejecting calibration due to motion. The measurements are different operating conditions, not controlled performance comparisons. All fail the 200 Hz requirement. Snapshot/GC/transport work and simulation need further isolation. Inference and full rally timing have not been accepted.

Two timing fixes failed, triggering the repository stop rule. Restored the backed-up original `main.py` and observed v2 IMU streaming. Candidate modules remain on the board but are inactive. Backups, generated builds, probes and measurements are under ignored `logs/`.

85 synthetic tests pass, including portable recognition/fusion parity, command idempotence, heartbeat loss, game comparison and snapshot rendering. The existing 600-frame smoke passed earlier in this implementation session. Remaining work includes a bounded native scheduler, full timing acceptance, native numerical parity coverage, device-mode recording/training integration, interpolation, stricter packet validation and durable deployment tooling. Current protocol v3 is experimental. No completion of the full approved plan is claimed.

## Original checkpoint split

Firmware samples at 200 Hz, detects rate peaks, debounces the button, recovers sensor errors and reports timing. It streams raw samples at 100 Hz. Desktop code performs gyro calibration, Mahony-style orientation fusion, ready-frame projection, causal segmentation and template recognition. Live recorded recognition authorizes gameplay hits. The firmware peak detector currently supplies diagnostics.

## Revised objective, 2026-12-03

The owner authorized challenging the previous plan to better serve a microcontroller project. Recommend extending the target through game simulation. The original hybrid split prioritized a playable demo; the new objective prioritizes demonstrable embedded ownership and measured scheduling. Actual course grading requirements have not been supplied.

Pico owns sensor processing, recognized strokes, shot timing and strength mapping, ball physics, collision decisions, CPU opponent, scoring, serve state, pause and difficulty progression. The PC renders authoritative snapshots, forwards UI commands, and provides recording/training tools. Visual interpolation uses snapshots without deciding hits or scores.

The game modules already use Python math and game state with no direct pygame import. Porting still requires replacing desktop package/config dependencies and desktop-only data structures/APIs, auditing allocation, and separating display animation from collision/contact state. Contact pose and collision geometry must remain consistent across device simulation and desktop rendering.

Recommend MicroPython for the first measured implementation because it is allowed and existing Python algorithms can be reused. Evaluate a C/C++ SDK port if measured scheduling or memory limits prevent the full target. C offers explicit memory management and SDK multicore facilities, but adds a toolchain and algorithm port. Language choice alone does not demonstrate embedded ownership.

## Full-system scheduling proposal

- Acquire and fuse sensor data at 200 Hz, using measured elapsed sensor time and bounded work.
- Process recognition incrementally with bounded work between acquisition deadlines. Keep event peak and decision timestamps distinct.
- Target a fixed 100 Hz game step initially, subject to device benchmarking. Queue recognized events on the device clock, preserving early/late and stale-event rules.
- Send state snapshots at an initial target of 50 Hz. PC interpolation must account for its display delay when assessing apparent contact and end-to-end latency.
- Bound USB queues and command processing. A slow renderer must not block acquisition. Session/sequence identifiers and acknowledgements prevent duplicate commands and stale state.
- A host heartbeat loss pauses the game on the Pico. Reconnection supplies a complete state snapshot and requires explicit readiness before play resumes.

These rates are proposed targets, not measured results. Implement a single cooperative scheduler first and use measurements to justify any multicore change. Record worst processing times, sampling gaps, simulation overruns, queue high-water marks and free heap during combined motion, recognition, simulation and transport.

## Proposed split and sequence

1. Move gyro calibration and orientation fusion to firmware. Reuse the existing equations, calibration rejection rules, gravity gating during swings and gap handling. Use bounded calibration accumulators and preallocated working storage. Fuse at 200 Hz and transmit orientation at 100 Hz with sensor timestamps and calibration validity.
2. Move ready-pose reference, ready-frame projection and segmentation to firmware. Add an explicit command/acknowledgement protocol for desktop C/R controls and handedness. Button actions use the same state transitions. Reconnects and calibration changes invalidate pending gestures and require a consistent ready state on both sides.
3. Export the desktop-built profile into a compact versioned format, then move feature extraction, time-aligned matching, unknown rejection and peak-strength measurement to firmware. Match the existing four-action behavior and thresholds. Benchmark before choosing synchronous or incrementally scheduled matching. A 200 Hz acquisition loop has a 5 ms interval.
4. Move shot mapping, contact timing, physics, opponent, rules and scoring to Pico. Add authoritative state snapshots and acknowledged start/pause/reset commands. Desktop renders snapshots and forwards input. Retain the desktop engine as a selectable reference/demo path during migration, with exactly one simulation authority per session.
5. Compare synthetic seeded game scenarios across implementations, including both serves, collision/bounce boundaries, difficulty progression, late events, pause and restart. Then run combined device timing and physical play acceptance. Raw diagnostic capture remains available for Motion Lab.

## Interface and compatibility

Version the new protocol. Orientation packets need quaternion convention, timestamp, sequence, calibration/ready validity and session identity. Gesture packets need action, peak and decision timestamps, peak rate, distance/margin and profile identity. Reject stale or duplicate events and mismatched profiles. Define command acknowledgement and reset semantics before implementation because v2 currently sends only Pico-to-PC traffic.

Keep template fitting and validation on the desktop. Export inference data and settings together, including handedness and mounting metadata. Device installation requires separate owner authorization. Existing captures remain preserved. Use synthetic inputs for parity tests until the owner authorizes a recorded-data comparison.

## Feasibility and measurement

Pico 2 has up to 150 MHz cores, 520 KB SRAM and 4 MB board flash. Available MicroPython heap and actual processing time must be measured. The 33 templates with 20 points and six channels contain 3,960 numeric coordinates, or 15,840 bytes as packed float32 values before metadata. Python objects and temporary arrays require additional memory.

Prioritize bounded buffers and reuse of distance-work arrays. Measure acquisition gaps, maximum busy time, fusion time, recognition time, free heap and USB backpressure over sustained play. Schedule recognition around acquisition if a complete match exceeds the sampling budget. On-board processing alone cannot remove the causal recognition window or contact animation delay.

## Acceptance

- Synthetic parity checks cover orientation, calibration, frame conventions, segmentation, classifications and unknown rejection.
- Protocol checks cover legacy input, restart, duplicate/stale events, command acknowledgement and profile mismatch.
- Light tests, seeded smoke and docs checks pass before hardware installation.
- Authorized hardware tests demonstrate sustained 200 Hz sampling and bounded inference delay, followed by physical recognition and play acceptance.
- Demonstrate Pico ownership by observing device-generated classifications and game state through a minimal serial monitor, with the pygame game engine inactive. Heartbeat behavior must be exercised by the test client.
- Report measured worst-case execution and memory results with the project, along with the scheduler and protocol design.

## Sources

- [Raspberry Pi Pico documentation](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html)
- [MicroPython performance guidance](https://docs.micropython.org/en/latest/reference/speed_python.html)
- [Pico SDK multicore facilities](https://www.raspberrypi.com/documentation/pico-sdk/high_level.html)
