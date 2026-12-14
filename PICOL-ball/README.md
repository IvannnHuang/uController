# PICOL-ball

A pickleball game played with a real paddle. The paddle holds a Raspberry Pi Pico W (RP2040) and an MPU-6050 IMU. Swing to select forehand, backhand, smash or dink; the game positions and animates the paddle. Swing timing and speed decide how good and how fast the shot is. ECE5730 final project.

**Final report website:** [`report/web/index.html`](report/web/index.html). Open it in a browser, no build needed. How to edit and package it: [report/README.md](report/README.md). **To submit: `report/submission/main/zk67_adl94_qh229.zip`** (the others in `report/submission/` are backups).

![Game screen](docs/ref/game-screen.png)

## How it works

```
MPU-6050 --I2C 400 kHz--> Pico W (C++ / Pico SDK)       PC (Python, pygame)
  200 Hz accel + gyro        - calibration and fusion       - render/interpolate snapshots
                             - recorded gesture matching -> - forward controls
                             - physics, rules, CPU, score   - record/train in Motion Lab
```

- **No position tracking.** An IMU cannot measure position reliably: the M0 experiment drifted by metres within seconds. The game moves the paddle to the ball for you.
- **You control** the stroke type, swing timing (PERFECT / GOOD / EARLY / LATE), and swing speed (ball speed and depth).
- The **ring on the far court** shows where the selected stroke would land at medium strength: green = in, amber = net risk, red = out.

## Start

One-time setup (Windows PowerShell 5.1):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

| Launcher | What |
|---|---|
| `run_game.bat` | Choose solo vs CPU or two-player split screen. Boards are discovered by USB identity. Use `--port COM5 --port2 COM6` for the current paddles. |
| `run_demo.bat` | Keyboard and mouse practice with clickable controls. F1 opens diagnostics. Add `--live --port COM20` for the same view with the real paddle. |

The native firmware embeds the saved right-handed, four-action database with 33 templates. Player 1 hosts the shared match on COM5. Player 2 sends motion events on COM6. Hold still for calibration, press R in the ready pose, then Enter. T opens Motion Lab; Esc returns to the device display. New training requires rebuilding and installing firmware. Independent validation is still pending. See the [native runtime guide](docs/ref/native-runtime.md) for build, deployment and recovery.

Collecting or validating additional motions in [Motion Lab](docs/ref/motion-training.md):
1. Lay the paddle still for 2 s after it connects (automatic gyro calibration).
2. Hold it in the ready pose, face toward the screen, and **short-press the button** (recenter).
3. Motion Lab: 1-9 selects a label, Space records, Enter accepts. Collect training and separate validation trials, then B builds, V validates and A activates. T opens the court; Enter starts play. Unknown motions do not hit. H switches handedness and requests recentering.

Both modes: `Enter` starts play, `P` pauses or resumes, `Backspace` resets the match, `F1` toggles orientation diagnostics, `F11` toggles fullscreen, and `Esc` quits.

- Keyboard demo: `1` forehand, `2` backhand, `3` smash, `4` dink, `5` slice; `Space` or left click swings. Hold `Shift` with `Space` for a hard swing, or right-click for a soft swing. `R` resets the paddle to neutral.
- Real paddle: `C` calibrates the gyro while still and `R` recenters. T opens Motion Lab, where F2 can record raw CSV to `logs/`. The native image currently uses the right-handed profile.

## Firmware

The board runs standalone C++ firmware from `firmware/sdk/`, built with Pico SDK 2.2.0. The [native runtime guide](docs/ref/native-runtime.md) documents the toolchain, profile export, UF2 installation and original MicroPython recovery. `firmware/main.py` retains hardware constants and the legacy streamer for recovery.

## Wiring

| Signal | Pico GPIO | Physical pin |
|---|---|---|
| IMU SDA | GP0 | 1 |
| IMU SCL | GP1 | 2 |
| Button | GP15 (to GND via series resistor) | 20 |
| IMU VIN | 3V3(OUT) | 36 |
| IMU GND | GND | 38 |

Details, mounting axes and the axis check: [docs/ref/hardware.md](docs/ref/hardware.md). USB protocol: [docs/ref/protocol.md](docs/ref/protocol.md).

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m desktop --smoke 3600 --seed 8
```

The smoke run plays 30 s headless with an auto-player and saves `logs/smoke.png`.

## Project docs

Start at [docs/STATUS.md](docs/STATUS.md). Checkpoint details: [2026-12-03](docs/checkpoints/2026-12-03-M1-P2.md). Copy [NEXT_CHAT.md](docs/NEXT_CHAT.md) to resume in a new chat. Plan: [docs/PLAN.md](docs/PLAN.md). History of the IMU prototype and the drift experiment: [docs/archive/](docs/archive/2026-11-imu-prototype/project_log.md). Handle CAD: [cad/README.md](cad/README.md).

The paddle approaches the incoming ball automatically. Swing after the bounce when the contact cue appears. Soft swings produce shorter, slower returns. Live wrist rotation remains visible; recognized recorded motions drive assisted contact and shot profiles. T opens Motion Lab. Recognition accuracy needs physical validation; slice changes trajectory without spin physics. Use the bottom controls or keyboard to start, pause, calibrate, recenter, or reset.

Player serve: the ball waits stationary at paddle height. A recognized forehand or backhand launches it without timing the bounce. The HUD shows the active four-action database and latest motion result.

Long rallies get harder: the first 5 seconds stay at the comfortable starting pace, then new shots gradually speed up to 1.57x that pace at 45 seconds. The CPU planned return-miss chance rises from 5% to 45%, giving sustained play a better chance to win the point. The HUD shows rally heat and current ball speed. Pauses and stationary serve waiting do not count; each new point starts gently again.
