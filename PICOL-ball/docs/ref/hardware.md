# Hardware reference

> **Summary:** Pico 2 + MPU-6050 paddle: pins, sensor settings, mounting axes, axis check.
> **Status:** wiring verified 2026-11-12 (M0); 200 Hz firmware not yet run on hardware (M1-P2).

## Parts
| Part | Detail | Source |
|---|---|---|
| MCU | Raspberry Pi Pico 2 (RP2350), MicroPython v1.29.0 | M0 log entry 04 |
| IMU | MPU-6050 breakout, WHO_AM_I 0x68 at address 0x68 | M0 log entry 05 |
| Button | GP15 to GND through a series resistor (value unknown), internal pull-up, pressed = 0 | M0 log entry 01 |

## Wiring
![Pico 2 wiring](wiring.svg)

| Signal | GPIO | Pin |
|---|---|---|
| SDA | GP8 (I2C0) | 11 |
| SCL | GP9 (I2C0) | 12 |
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

I2C runs at 400 kHz and falls back to 100 kHz if the sensor does not answer. Known quirk: at rest the accelerometer reads 0.84-0.85 g. Fusion only uses its direction, so this does not matter for the game.

## Mounting axes (desktop/config.py)
- `BODY_NORMAL = (0, 0, 1)`: sensor Z is the paddle face normal.
- `BODY_HEAD = (0, 1, 0)`: sensor Y points from the handle to the head.

These match the M0 paddle viewer. Change them if the sensor sits differently in the handle.

## Axis check (do after every mounting change)
1. Calibrate (lay still), hold the ready pose, press the button.
2. Turn the face left: the far-court ring moves left (AIM goes negative).
3. Tilt the face up: LOFT goes positive and the dotted arc rises.
4. Swing forward: `F1` debug shows `swings` going up, not `rejected`. If forward swings are rejected, `BODY_HEAD` has the wrong sign.
