# Native Pico runtime

> **Summary:** Pico W owns motion processing and the game; the PC renders state and manages training.
> **Status:** SDK firmware installed on COM5; physical play acceptance pending. **Parent:** [Pico plan](../plans/M1-P2-pico-processing.md).
> **Next:** Check wrist directions, both serves and a three-return rally on the native build.

## Ownership and timing

`firmware/sdk/` contains the C++ implementation built with Pico SDK 2.2.0. Sensor acquisition, stationary calibration, quaternion fusion, ready-frame projection, causal segmentation, template matching, shot solving, ball/contact physics, opponent logic, scoring and difficulty progression run on the Pico. All use the device clock.

A cooperative loop prioritizes DATA_RDY polling and processes one template per inference step. Storage is fixed-size. USB writes consume available FIFO space and resume on later passes. Game updates target 100 Hz and snapshots target 20 Hz. The display interpolates geometry with a 50 ms buffer; hits and scores are authoritative device decisions. Total physical response latency remains unmeasured.

Calibration uses running means/variance. Fast rotation and non-gravity acceleration gate gravity correction. Device and PC retain the same frame conventions and thresholds. Native floats can move a boundary by one simulation step relative to Python doubles. The native opponent uses a deterministic xorshift generator, so its random sequence differs from the original desktop default.

## Run and train

Run `run_game.bat --port COM5`, or omit the port for automatic discovery. Keep still for calibration, hold head up with the hitting face toward the screen, R, Enter. Forehand or backhand serves. C recalibrates, P pauses, Backspace resets, F1 shows diagnostics, F11 toggles fullscreen. GP15 short/long presses recenter/calibrate on the Pico.

T requests raw recording mode, waits for acknowledgement and opens the existing Motion Lab. The device pauses its game and sends v2 raw IMU samples at approximately 100 Hz. Motion Lab keeps the existing recording, train/validation and evaluation controls. Esc closes that window and returns to the device display. Recenter before resuming.

The current image embeds the existing 33-template right-handed profile. New training results require rebuilding and installing the image before they affect native gameplay. Firmware and desktop compare a configuration hash. A mismatch asks for a rebuild. The protocol also identifies the installed profile by SHA-256.

## Build and deploy

The authorized session installed CMake 4.5.1, Ninja 1.13.2, ziglang 0.17.1 for host C++ tests, and clang-format 23.1.5. Arm GCC 10.3.1 was already installed. SDK and generated artifacts are under ignored logs. Standard Python tests skip native differential checks when ziglang is unavailable.

```powershell
.\.venv\Scripts\python.exe tools/build_sdk.py --sdk logs/pico-sdk --toolchain "C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10" --profile logs/motion-training/action-database.json
.\.venv\Scripts\python.exe tools/deploy_sdk.py logs/sdk-build-pico_w/picol_game.uf2 --port COM5
```

For a Pico W already in BOOTSEL, use the deployment command with `--drive D:/` in place of the serial port, substituting its actual drive letter.

The builder exports settings from `desktop/config.py`, hardware constants from `firmware/main.py`, and the saved inference profile. It validates profile settings before compiling. Deployment requires the owner's firmware-write authorization, already granted for this migration. Close the game first. The tool enters BOOTSEL, copies the UF2 to the matching bootloader volume and waits for serial re-enumeration.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe tools/monitor_sdk.py --port COM5 --seconds 60 --benchmark --output logs/sdk-final-timing.json
.\.venv\Scripts\python.exe tools/check_sdk_link.py --port COM5
.\.venv\Scripts\python.exe -m desktop --device-game --port COM5 --smoke 600
```

Benchmark mode runs synthetic recognition windows and automatic rallies alongside real IMU acquisition. It is explicitly marked in telemetry and ends on a play command or heartbeat expiry. It does not establish physical recognition accuracy. The USB check verifies duplicate commands, expiry/recovery and raw stream availability. Physical unplug/replug still needs the owner.

## Original Pico 2 recovery (RP2350 only)

The original MicroPython v1.29.0 UF2 is saved at `logs/micropython-original.uf2`; its source is the official Pico 2 download page. The original board main.py is saved at `logs/pico-original-main.py`. The native image occupies the beginning of flash and the earlier MicroPython filesystem was preserved during this session.

To restore after authorization, deploy that MicroPython UF2 with `tools/deploy_sdk.py`. It re-enumerates as COM20 on this PC. The original desktop engine can then run with `python -m desktop --live --recorded-database --port COM20`. The native launcher requires native firmware. `run_demo.bat` continues to provide keyboard practice.

## Protocol v3

State is a newline-terminated JSON object with `v`, `type`, `engine`, random boot `session`, increasing `seq`, cumulative command `ack`, device `now`, `config`, `profile`, readiness, live pose, motion feedback, and timing counters. `match` is ordered according to `desktop/device_schema.py`. Device timing counters include samples, estimated missed intervals, I2C errors, game overruns and maximum stage durations.

Commands contain `session`, increasing `seq`, and `action`. Supported actions are heartbeat, start, pause, reset, recenter, calibrate, raw, play, benchmark and bootloader. Retransmitted sequence numbers are acknowledged without reapplying the action. A random boot session invalidates old commands. Heartbeat loss pauses play, clears pending gestures and requires recentering after reconnection. The host sends ordinary commands immediately and retries unacknowledged commands.

## Local two-player game

Run `run_game.bat` and select **2 Players**. Connect two paddles with the same firmware version built for each board and mounted IMUs. Both windows share a score and each player sees their own baseline. Player numbers and COM ports appear above each view. Press S before starting to exchange player assignments. Hold both paddles still, then hold both in the ready pose, press R and press Enter. P pauses, Backspace resets, Escape returns to the menu. To assign known ports explicitly, use `run_game.bat --port COM3 --port2 COM5` with the actual port names.

The protocol-v3 state includes duel capability version 1, the current role, the near-side player number and the latest recognized swing (event number, label, device peak timestamp and power). The host uses its own device clock for game updates. The controller reports its pose and swings. The desktop estimates clock offsets from USB snapshots, forwards the latest pose and translates fresh swing times to the host clock. Peer commands use the usual sequence and acknowledgement mechanism. Disconnects expire readiness. Reconnect the same paddle, recenter and continue. Power cycling the match host restarts its simulation. Use the default build for RP2040 Pico W, or pass --board pico2 or --board pico2_w for RP2350 boards. Close the game before flashing and target one board at a time.
