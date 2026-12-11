# Native Pico runtime

> **Summary:** Pico W owns motion processing and the game; the PC renders state and manages training.
> **Status:** Installed on COM5/COM6 (2026-12-10): timing-and-force hits (`logs/sdk-build-timing-force`). Fallback: classifier-gated `logs/sdk-build-edge-on-combined`. **Parent:** [Pico plan](../plans/M1-P2-pico-processing.md).
> **Next:** Physically A/B the two images on a three-return rally; see [timing-and-force hits](../plans/M1-P2-timing-force-hits.md).

## Ownership and timing

`firmware/sdk/` contains the C++ implementation built with Pico SDK 2.2.0. Sensor acquisition, stationary calibration, quaternion fusion, ready-frame projection, causal segmentation, template matching, shot solving, ball/contact physics, opponent logic, scoring and difficulty progression run on the Pico. All use the device clock.

### Hits (timing-and-force build)

Each sample also feeds a swing detector (`Motion::detect`). A swing opens at 150 dps and its peak is tracked. It closes when the rate falls to half the peak, or after 350 ms, followed by a 120 ms refractory period. Peaks below 250 dps are ignored. The event carries the peak time, peak rate and peak dynamic acceleration `|R*a - g|`; acceleration is a magnitude only, never integrated. Power blends gyro and acceleration. The stroke comes from the court-frame rotation at the peak:
- downward: smash (a forehand below the smash height);
- upward lift: dink;
- otherwise forehand or backhand by the sign of the yaw.

The game buffers up to 4 swings per incoming ball. The latest swing at least 75% as strong as the strongest wins, because a takeaway precedes the forward swing. Timing is graded from the ideal moment, which is the contact time plus a 50 ms display-lag estimate:
- Perfect: +/-70 ms;
- Good: +/-180 ms;
- OK: -500/+400 ms;
- Rescue lob: -800/+560 ms;
- otherwise a miss, reported as MISSED with no timing grade.

**Mis-hits:**
- Spray (0-1) is the larger of two parts:
  - the timing error past the Good window, reaching 1 at the outer window edge;
  - the lateral contact offset past `SWEET_SPOT`, reaching 1 at the reach limit.
- Spray pushes the target sideways (up to `SPRAY_SIDE`) and makes late or edge hits longer (`SPRAY_LONG`).
- Early hits get a lower apex. The net-clearance assist stops at spray 0.5.
- Timing pulls the shot sideways 7 m per second of error. Perfect/Good are clamped to `SAFE_SIDE`, 0.3 m inside the sideline.
- During the late window the paddle keeps pace with the ball.

**Net play:**
- A landing within `NET_ZONE_Y` of the net brings both sides to the kitchen line (`NET_Y`).
- From shot 3, a side at the line volleys a ball that crosses its plane between 0.35 and 2 m and would land in. Lobs and low balls are played after the bounce, and a deep contact sends the side back.
- High volleys hit hard become smashes; other volleys use the flat volley profile.
- When anyone is at the net, the CPU dinks or drives flat. There is no wire-format change.

**Pace and deep smashes:**
- Pace (0-1) comes from the swing's peak dynamic acceleration (`PACE_MIN_G` to `PACE_MAX_G`). It adds up to `PACE_DEPTH` of depth and removes up to `PACE_FLATTEN` of the arc, so the ball flies faster. Dinks and Rescue lobs ignore it.
- The CPU miss chance rises by up to `AI_PACE_MISS` for fast balls.
- A smash (profile, contact above `SMASH_MIN_HEIGHT`) from `SMASH_DEEP_Y` back, partly from `SMASH_SAFE_Y`, flies up to `SMASH_OVERHIT_LONG` long when pace exceeds `SMASH_OVERHIT_PACE`; it is never forced into the net.
- The event carries acceleration as a sixth value, and the peer command as an optional twelfth.

Template matching still runs, but only sets the HUD style label (`motion` field). The `event` field is `[id, label, time, power, peak, accel]`, with the label from direction. Older firmware fingerprints stay accepted (`LEGACY_CONFIG_IDS`).

A cooperative loop prioritizes DATA_RDY polling and processes one template per inference step. Storage is fixed-size. USB writes consume available FIFO space and resume on later passes. Game updates target 100 Hz and snapshots target 20 Hz. The display interpolates geometry with a 50 ms buffer; hits and scores are authoritative device decisions. Total physical response latency remains unmeasured.

Calibration uses running means/variance. Fast rotation and non-gravity acceleration gate gravity correction. Device and PC retain the same frame conventions and thresholds. Native floats can move a boundary by one simulation step relative to Python doubles. The native opponent uses a deterministic xorshift generator, so its random sequence differs from the original desktop default.

## Run and train

Run `run_game.bat --port COM5`, or omit the port for automatic discovery. Keep still for calibration, hold head up with the hitting face toward the screen, R, Enter. Any swing serves (the fallback image accepts only forehand or backhand). C recalibrates, P pauses, Backspace resets, F1 shows diagnostics, F3 toggles the player figures, F4 the venue, F11 fullscreen; Esc returns to the menu. Picking a mode on the menu maximizes the window, keeping its title bar (`AUTO_MAXIMIZE`); F11 is real full screen. Solo uses the menu's resizable window and the same fitted court zoom as the relayed modes, and redraws at the new size after a resize or F11. In 2v2, P1's last-hit box is bottom left and P2's bottom right. GP15 short/long presses recenter/calibrate on the Pico.

T requests raw recording mode, waits for acknowledgement and opens the existing Motion Lab. The device pauses its game and sends v2 raw IMU samples at approximately 100 Hz. Motion Lab keeps the existing recording, train/validation and evaluation controls. Esc closes that window and returns to the device display. Recenter before resuming.

Both images embed the 51-template edge-on profile (`355e10dc...`). New training results require rebuilding and installing the image before they affect native gameplay. Firmware and desktop compare a configuration hash. A mismatch asks for a rebuild. The protocol also identifies the installed profile by SHA-256.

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

Commands contain `session`, increasing `seq`, and `action`. Supported actions are heartbeat, start, pause, reset, recenter, calibrate, raw, play, benchmark, bootloader, host, controller, hold, peer and mode. `mode` takes `data` `"<team 0|1> <balls 1|2>"`, resets the game and persists until the next mode command; 2v2 needs the host role ([plan](../plans/M1-P2-doubles-two-balls.md)); on a linked host, team 0 with balls 2 is two-ball paddle vs paddle ([plan](../plans/M1-P2-versus-two-balls.md)), reported in P1's frame with `near` 1. The state's optional `extra` object holds the mode, ball count, per-ball seat/CPU/dead flags, ball 2 with its contact and receiver, P2's paddle, pose and flash, CPU B, and `serve` (balls waiting for their serve); `match` keeps ball 1, P1 and CPU A, so older desktops show solo. Retransmitted sequence numbers are acknowledged without reapplying the action. A random boot session invalidates old commands. Heartbeat loss pauses play, clears pending gestures and requires recentering after reconnection. The host sends ordinary commands immediately and retries unacknowledged commands.

## Local two-player game

Run `run_game.bat` and select **2 Players**, or **3** for 2v2 against two CPUs on one shared screen (P1 on COM5 covers the left half, P2 the right; no swap). B on the menu toggles one or two balls for every mode; with two balls in 2 Players, each player serves their own ball (auto-served 3 s after the other's serve) and only winning both balls scores. Connect two paddles with the same firmware version built for each board and mounted IMUs. Both windows share a score and each player sees their own baseline. Player numbers and COM ports appear above each view. Press S before starting to exchange player assignments. Hold both paddles still, then hold both in the ready pose, press R and press Enter. P pauses, Backspace resets, Escape returns to the menu. To assign known ports explicitly, use `run_game.bat --port COM3 --port2 COM5` with the actual port names.

The protocol-v3 state includes duel capability version 1, the current role, the near-side player number and the latest recognized swing (event number, label, device peak timestamp and power). The host uses its own device clock for game updates. The controller reports its pose and swings. The desktop estimates clock offsets from USB snapshots, forwards the latest pose and translates fresh swing times to the host clock. Peer commands use the usual sequence and acknowledgement mechanism. Disconnects expire readiness. Reconnect the same paddle, recenter and continue. Power cycling the match host restarts its simulation. Use the default build for RP2040 Pico W, or pass --board pico2 or --board pico2_w for RP2350 boards. Close the game before flashing and target one board at a time.
