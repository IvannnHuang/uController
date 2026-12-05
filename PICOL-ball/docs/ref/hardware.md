# Hardware reference

> **Summary:** Pico W + MPU-6050 paddle: pins, sensor settings, mounting axes, axis check.
> **Status:** Native SDK runtime verified at approximately 200 Hz on GP0/GP1, 2026-12-03. This measurement used the earlier Pico 2. Current Pico W native USB is COM5; legacy MicroPython was COM20. [Runtime guide](native-runtime.md).

## Parts
| Part | Detail | Source |
|---|---|---|
| MCU | Raspberry Pi Pico W (RP2040), native C++ with Pico SDK 2.2.0; original Pico 2 recovery image applies only to RP2350 | Approved Pico migration |
| IMU | MPU-6050 breakout, WHO_AM_I 0x68 at address 0x68 | M0 log entry 05 |
| Button | GP15 to GND through a series resistor (value unknown), internal pull-up, pressed = 0 | M0 log entry 01 |

## Wiring

The debugger uses UART1. The diagram shows the original GP8/GP9 wiring from M0. The table lists the current connections.

![Pico 2 wiring](wiring.svg)

| Signal | GPIO | Pin |
|---|---|---|
| SDA | GP0 (I2C0) | 1 |
| SCL | GP1 (I2C0) | 2 |
| Button | GP15 | 20 |
| VIN | 3V3(OUT) | 36 |
| GND | GND | 38 |

Leave the breakout's 3Vo and INT pins unconnected.

## Sensor configuration (firmware/main.py)
Register map: MPU-6000/6050 Register Map and Descriptions rev 4.2.

| Register | Value | Meaning |
|---|---|---|
| PWR_MGMT_1 0x6B | 0x01 | wake, PLL with X gyro clock |
| CONFIG 0x1A | 0x02 | DLPF accel 94 Hz / gyro 98 Hz, ~3 ms delay |
| SMPLRT_DIV 0x19 | 4 | 1 kHz / (1 + 4) = 200 Hz |
| ACCEL_CONFIG 0x1C | 0x18 | +/-16 g, 2048 LSB/g |
| GYRO_CONFIG 0x1B | 0x18 | +/-2000 deg/s, 16.4 LSB/(deg/s) |
| INT_ENABLE 0x38 | 0x01 | DATA_RDY flag, polled in INT_STATUS 0x3A |

Native I2C runs at the verified 400 kHz with bounded transaction timeouts and retries. The legacy MicroPython streamer also offered a 100 kHz fallback. Historical rest acceleration was 0.84-0.85 g; recent readings differ with pose. Calibration measures the current rest magnitude for gravity feedback gating.

## Mounting axes (desktop/config.py)
- `BODY_NORMAL = (0, 0, -1)`: sensor -Z is the hitting-face normal toward the screen.
- `BODY_HEAD = (-1, 0, 0)`: sensor -X points from the handle to the head.

The owner clarified the full ready pose on 2026-12-03: head up, hitting face toward screen, sensor +X down, +Y right, +Z out of the screen. This corrects the earlier +Z hitting-face interpretation. To measure a new mounting, run `run_demo.bat --live --port COM20` and read the signed `accel g (XYZ)` values while holding each pose still:

1. Hold the paddle flat with the face that points toward the screen at recenter facing the ceiling. The dominant signed accelerometer axis gives `BODY_NORMAL`.
2. Hold the handle straight down with the head pointing at the ceiling. The dominant signed accelerometer axis gives `BODY_HEAD`.

The two poses should give distinct axes for an axis-aligned mounting. If several components are substantial, keep all three readings to resolve the mounting angle. `C` calibrates the gyro bias while the paddle is still. Update the mounting vectors in `desktop/config.py` and restart before recentering.

Recenter builds the full ready frame from -Z forward, -X up and +Y right. R zeros yaw, tilt and roll; subsequent orientation follows physical rotation directly, without a blanket inverse or automatic yaw pull toward neutral. The head must point upward to recenter. A 12 ms filter softens jitter; raw acceleration stays in sensor coordinates. Rotation pivots at the grip bottom. Recorded-motion recognition authorizes hits, while orientation supplies natural visual feedback.

## Axis check (do after every mounting change)
1. Calibrate while still. Hold head up, hitting face toward screen; press R.
2. The preview should be upright and neutral, including roll.
3. Lean the head left/right and tilt the hitting face up/down; the visible paddle must follow each direction.
4. Hold a rotated pose; it should remain rotated instead of slowly returning to neutral.
5. Record and validate labeled motions in Motion Lab before activating live hits. Old-map trials remain saved but are excluded from the corrected profile counts.
