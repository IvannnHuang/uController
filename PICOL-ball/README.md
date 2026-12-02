# PICOL-ball

Pico 2 + MPU-6050 paddle prototype. Live rotation works; IMU-only position remains experimental and drifts.

**Current work: print and fit the paddle handle.** Position-tracking drift remains unresolved.

## Handle CAD

- [Print files, dimensions, and assembly](cad/README.md)
- [STEP assembly](cad/handle.step)
- [Tray STL](cad/handle_tray.stl) and [cover STL](cad/handle_cover.stl)

The 164 mm handle/tab prototype fits the 192 mm bed. USB and BOOTSEL stay
accessible. Header/wire clearance, retention, and joint strength need physical
checks. The honeycomb head is planned; it is not modeled yet.

## Start

Double-click **run_live_gui.bat** for the connected Pico on COM4.

```powershell
.\.venv\Scripts\python.exe -m desktop.app --live --port COM4
```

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
- Position: integration drift remains unresolved.
- Handle: CAD implemented; first physical fit pending.
- Checkpoint: `d6cb847`; `checkpoint/imu-3d-prototype-2026-11-12`.

## Controls

| Control | Behavior |
| --- | --- |
| Calibrate gyro | Hold still for two seconds |
| Set neutral | Use the current holding pose as reference |
| Zero heading | Reset relative yaw |
| IMU test (10s) | Run an unvalidated displacement experiment |
| Reset scene | Stop integration; clear trail/velocity; reset camera and pose |
| Home view | Restore the camera |
| Record CSV | Save raw data and estimated state |
| Mouse drag / wheel | Orbit / zoom |

Position stays at the origin until an IMU test starts. It is not measured in idle mode. Reset stops displacement; live rotation continues. Simulation Reset pauses the demo until Restart demo.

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

The connected board already runs MicroPython v1.29.0. For another Pico 2, install the [official firmware](https://micropython.org/download/RPI_PICO2/) and copy [stream_imu.py](firmware/stream_imu.py) onto it as `main.py`. Installing firmware replaces its existing program. Close Thonny or VS Code's serial monitor before connecting the GUI.

The streamer uses GP8/GP9, verifies device identity, and configures +/-16 g and +/-2000 deg/s ranges. It recovers the tested sensor-sleep condition and reports persistent zero data. The existing firmware backup and its hash are recorded in the project log.

COM4 is this computer's last verified port; reconnecting can change it.

## Limits

- Rest acceleration reads about 0.84-0.85 g; cause unresolved.
- Gyro calibration does not calibrate accelerometer scale.
- One-pose zeroing does not replace six-face calibration.
- Reset clears drift; it does not fix drift.
- Sensor faults and gaps pause the IMU experiment.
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

The checkpoint passed all 31 checks. Documentation-only edits do not constitute a new physical test.

## Rebuild documentation

```powershell
python tools/build_report_figures.py
python tools/build_docs.py
python tools/build_report_figures.py --export
```

Markdown remains the source of truth. Keep bullets short; retain detailed evidence in the project log.

PNG/PDF export uses an installed Edge or Chrome browser. SVG/Mermaid generation needs only Python.
