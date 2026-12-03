# PICOL-ball

A pickleball game played with a real paddle. The paddle holds a Raspberry Pi Pico 2 and an MPU-6050 IMU. Turn the paddle face to aim, tilt it up for a lob, and swing to hit. Swing timing and speed decide how good and how fast the shot is. ECE5730 final project.

![Game screen](docs/ref/game-screen.png)

## How it works

```
MPU-6050 --I2C 400 kHz--> Pico 2 (MicroPython)            PC (Python, pygame)
  200 Hz accel + gyro        - DATA_RDY-paced sampling      - orientation fusion (gyro + gravity)
                             - on-board swing detector  ->  - paddle aim (yaw / loft of the face)
                             - JSON lines over USB          - shot solver, ball physics, rules, CPU
```

- **No position tracking.** An IMU cannot measure position reliably: the M0 experiment drifted by metres within seconds. The game moves the paddle to the ball for you.
- **You control** the face direction (left/right), face tilt (arc height), swing timing (PERFECT / GOOD / EARLY / LATE), and swing speed (ball speed and depth).
- The **ring on the far court** shows where the current paddle angle would land a medium swing: green = in, amber = net risk, red = out.

## Start

One-time setup (Windows PowerShell 5.1):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

| Launcher | What |
|---|---|
| `run_game.bat` | Real paddle; the Pico is found by its USB id. Add `--port COM4` to force a port. |
| `run_demo.bat` | Mouse aims, click / Space swings (Shift = hard, right click = soft). No hardware. |

Playing with the paddle:
1. Lay the paddle still for 2 s after it connects (automatic gyro calibration).
2. Hold it in the ready pose, face toward the screen, and **short-press the button** (recenter).
3. Swing, or press Enter, to start. Recenter any time aim feels off.

Keys: `Esc` quit · `F1` debug panel · `F2` record a CSV to `logs/` · `R` recenter · `C` calibrate · `F11` fullscreen.

## Firmware

The board runs MicroPython v1.29.0. Copy both files, then reset (close Thonny / serial monitors first):

```powershell
.\.venv\Scripts\python.exe -m pip install mpremote
.\.venv\Scripts\mpremote.exe cp firmware/main.py :main.py + cp firmware/swing.py :swing.py + reset
```

The onboard LED blinks every second while streaming. Bring-up helpers: `firmware/scan_imu.py`, `firmware/check_button.py`.

## Wiring

| Signal | Pico GPIO | Physical pin |
|---|---|---|
| IMU SDA | GP8 | 11 |
| IMU SCL | GP9 | 12 |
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

Start at [docs/STATUS.md](docs/STATUS.md). Plan: [docs/PLAN.md](docs/PLAN.md). History of the IMU prototype and the drift experiment: [docs/archive/](docs/archive/2026-11-imu-prototype/project_log.md). Handle CAD: [cad/README.md](cad/README.md).
