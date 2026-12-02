# PICOL-ball

Pico 2 + MPU-6050 paddle prototype. Live rotation works. Each swing is
classified as a shot (forehand/backhand drive, topspin, slice; lob; smash; dink)
from rotation alone. Position tracking is scrapped: it always drifted.

**Current work: the one-player game (ball machine and wall modes); print and fit the handle.**

## Play the game

Double-click **run_game.bat** (or `python -m game`). The paddle is found
automatically; close the motion lab first, since only one program can use the port.

- **1 Match vs the machine, first to 5:** your ball lands in = your point; net, out
  or a miss = the machine's point. Wii-style: any swing over the threshold hits.
  Timing aims (early pulls cross-court, late pushes); swing speed is power (a hard
  swing becomes topspin). The game picks smash on lobs and dink on short feeds.
  After the match, swing or press Space to play again.
- **2 Wall rally:** keep the ball going above the net-height line; hit the targets.
- **Ready (GP15 or R):** hold the paddle as if facing the net, still, for 1 s.
- No paddle: `python -m game --keyboard` (Space swings, Shift + Space = hard swing)
  or `--demo` to watch the computer play.

The player moves to the ball automatically; you only swing. Hit sounds come from the
user's recording (`game/assets/sounds/hit1-3.wav`).

## Handle CAD

- [Print files, dimensions, and assembly](cad/README.md)
- [STEP assembly](cad/handle.step)
- [Tray STL](cad/handle_tray.stl) and [cover STL](cad/handle_cover.stl)

The 164 mm handle/tab prototype fits the 192 mm bed. USB and BOOTSEL stay
accessible. Header/wire clearance, retention, and joint strength need physical
checks. The honeycomb head is planned; it is not modeled yet.

## Start

Double-click **run_live_gui.bat**; it finds the Pico's port automatically.

```powershell
.\.venv\Scripts\python.exe -m desktop.app --live            # auto-detect
.\.venv\Scripts\python.exe -m desktop.app --live --port COM18
```

First live session: click **Accel calibration**, point each of the six sides
down for about a second (hand-held is fine), then press **Ready** facing the net.
To personalise: set Mode to **Train: <shot>**, swing it 5+ times per shot, then
switch Mode back to **Play**.

For a hardware-free demo, use **run_gui.bat** or `python -m desktop.app`.

## Documentation

- [Weekly report and diagrams](docs/weekly_report_2026-11-12.html)
- [HTML project notebook](docs/index.html)
- [Execution plan](docs/project_plan.md)
- [Project log](docs/project_log.md)
- [Class IMU reference](docs/class_imu_reference.md)

## Current status

- Sensor stream: approximately 50 Hz over USB.
- Rotation: user-verified across all axes and two poses.
- Scene: solid paddle, grid, orbit camera, and trail.
- Reset: fixed and user-verified.
- Position: scrapped; shots come from rotation only.
- Accel calibration: done; Z offset -0.176 g explained the 0.85 g reading.
- Shots: rules + trainable classifier; physical accuracy not yet measured.
- Training (Dec 2): backswing/recovery were stored as extra examples; fixed by
  stroke grouping. The first 22 examples are ignored; retrain 8+ per shot.
- Game: first-to-5 match vs the ball machine and wall mode playable; physical paddle play not yet verified.
- Handle: CAD implemented; first physical fit pending.
- Checkpoint: `d6cb847`; `checkpoint/imu-3d-prototype-2026-11-12`.

## Controls

| Control | Behavior |
| --- | --- |
| Calibrate gyro | Hold still for two seconds |
| Set neutral | Use the current holding pose as reference |
| Zero heading | Reset relative yaw |
| Ready (re-anchor) / GP15 | Face the net, hold still 1 s: sets forward, gyro bias, neutral |
| Accel calibration | Point all six sides down; saves offset/scale for this computer |
| Mode | Play, or Train: <shot> to store your example swings |
| Swap forehand/backhand | Flip sides if your grip reads them reversed |
| Clear training | Delete trained swings; back to built-in rules |
| Reset scene | Clear head trail; reset camera and pose |
| Home view | Restore the camera |
| Record CSV | Save raw data and estimated state |
| Mouse drag / wheel | Orbit / zoom |

Each swing's shot appears at the top of the scene with speed, path angle, face
angle, and whether rules or your training decided it. The paddle rotates in
place; the trail shows the head tip. Simulation Reset pauses the demo until
Restart demo.

## Wiring

With USB at the top and components facing you:

| Signal | Pico GPIO | Physical pin |
| --- | --- | --- |
| IMU SDA | GP8 | 11 |
| IMU SCL | GP9 | 12 |
| Button | GP15 | 20, bottom left |
| IMU VIN | 3V3(OUT) | 36 |
| IMU GND | GND | 38 |

![Pico 2 wiring](docs/wiring.svg)

- Disconnect power before rewiring.
- Follow the breakout's printed pin labels.
- Leave the breakout's 3Vo output and INT disconnected.
- Connect GP15 through the button and series resistor to GND.
- GP15 uses an internal pull-up; pressed reads zero.

The resistor value and physical button press remain unverified.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`tools/retrain_from_session.py SESSION.csv [--write]` rebuilds shot training from a
logged session with the current pipeline and reports leave-one-out accuracy.

The connected board already runs MicroPython v1.29.0. For another Pico 2, install the [official firmware](https://micropython.org/download/RPI_PICO2/) and copy [stream_imu.py](firmware/stream_imu.py) onto it as `main.py`. Installing firmware replaces its existing program. Close Thonny or VS Code's serial monitor before connecting the GUI.

The streamer uses GP8/GP9, verifies device identity, and configures +/-16 g and +/-2000 deg/s ranges. It recovers the tested sensor-sleep condition and reports persistent zero data. The existing firmware backup and its hash are recorded in the project log.

The port can change on reconnect; the app auto-detects it (COM18 on Dec 2).

## Limits

- Rest acceleration reads about 0.84-0.85 g; cause unresolved.
- Gyro calibration does not calibrate accelerometer scale.
- One-pose zeroing does not replace six-face calibration.
- Built-in shot thresholds are synthetic-tested only; train for your swing.
- Assumes sensor +y points to the paddle head and +z is the front face.
- Yaw still drifts slowly between Ready presses.
- Scene dimensions and IMU mounting offset are approximate.

The observed upward response followed by Y runaway is recorded at the checkpoint. A reliable position path has not been demonstrated.

## USB and CSV

Packets are one JSON object per line:

```json
{"v":1,"type":"imu","t_ms":20,"accel_g":[0,0,1],"gyro_dps":[0,0,0],"temp_c":25,"button":false}
```

CSV stores raw readings, estimated angles, gyro bias, experimental displacement, linear acceleration, capture state, and coordinate transforms. Simulated positions are labeled synthetic. Recording stops on source change or disconnect.

## Checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Include the two GUI regressions:

```powershell
$env:PICOL_TEST_GUI='1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The December 2 match update passed all 62 checks (includes a headless demo run). Documentation-only edits do not constitute a new physical test.

## Session logs and drift analysis

Every live session is logged automatically to
`%LOCALAPPDATA%\PICOL-ball\sessions\session-*.csv`. Summarize the newest one and
draw its timeline (SVG next to the CSV):

```powershell
python tools/analyze_session.py
```

## Rebuild documentation

```powershell
python tools/build_report_figures.py
python tools/build_docs.py
python tools/build_report_figures.py --export
```

Markdown remains the source of truth. Keep bullets short; retain detailed evidence in the project log.

PNG/PDF export uses an installed Edge or Chrome browser. SVG/Mermaid generation needs only Python.
