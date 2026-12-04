# Next chat handoff

> **Summary:** Native Pico motion and game runtime is installed; resume physical acceptance.
> **Status:** M1-P2 in progress. **Parent:** [STATUS](STATUS.md).
> **Next:** Read the [native runtime guide](ref/native-runtime.md) and [migration results](plans/M1-P2-pico-processing.md).

Continue PICOL-ball in `C:\Users\adl94\Documents\uController\PICOL-ball`. Read AGENTS.md, STATUS, the linked M1 milestone and P2 phase first. Do not reset to the earlier checkpoint tag; it predates the native migration. No commit or push was made for this migration.

The owner asked for maximum useful MCU workload and approved the complete migration, device installation/testing and native build dependencies. MicroPython timing failed twice, causing a required pause. The owner then said continue. Standalone Pico SDK C++ now runs sampling, calibration, fusion, ready-frame projection, segmentation, 33-template recognition, shot mapping, physics, opponent, score and difficulty. The PC displays snapshots, forwards controls and trains profiles. No acceleration-position integration.

Pico USB is now COM21, previously COM20 under MicroPython. COM19 is the Debug Probe. Pins/ranges are unchanged. Run `run_game.bat --port COM21`. Keep still, hold head up/face toward screen, R, Enter. Forehand/backhand serves. C calibrates; P pauses; Backspace resets. T opens Motion Lab after acknowledged raw mode; Esc returns to native display. Recenter before resuming. New training needs a firmware rebuild. The installed profile is right-handed.

Native acquisition targets 200 Hz, simulation 100 Hz and snapshots 20 Hz with a 50 ms PC interpolation buffer. The final 60-second synthetic recognition/autoplay stress measured 200.4166 Hz, zero missed intervals/I2C errors/game overruns and a maximum scheduler pass of 1.731 ms. The monitor accepted 1,200 snapshots and discarded one undecodable line. These results do not prove physical recognition accuracy or end-to-end latency.

87 synthetic tests pass, including native/reference comparisons. Both keyboard and actual-device 600-frame headless smoke checks pass. USB duplicate commands, heartbeat expiry/recovery and raw recording pass. Build, deployment, timing tools and recovery instructions are in the runtime guide. SDK/build/profile artifacts and original MicroPython backups are under ignored logs. Tests use synthetic data, not owner recordings.

Next check native wrist directions, both serves and a three-return rally. The previous no-drift report applies to the original game. Fresh independent gesture validation remains deferred at the owner's request. P2 still needs five-minute stability, physical unplug/replug, measured latency, new-player trials and secure handle/mounting. Do not mark P2 complete or start P3 without that evidence. Preserve recordings. Keep repository text English, log AI help, run tests and docs_check after changes. Existing deployment/dependency approval covers this migration; no new commit/push permission exists.
