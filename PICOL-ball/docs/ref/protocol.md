# USB protocol v2

Current native gameplay uses [protocol v3](native-runtime.md#protocol-v3). This page documents the legacy streamer and the v2 raw samples emitted by native recording mode.

> **Summary:** One JSON object per line over USB CDC, Pico -> PC only. The PC never sends bytes.
> **Status:** implemented in `firmware/main.py` and `desktop/protocol.py`; the two are checked against each other in `tests/test_firmware.py`.

| type | Rate | Fields |
|---|---|---|
| `imu` | 100 Hz (every 2nd sample) | `seq`, `t_ms` (since boot), `accel_g[3]`, `gyro_dps[3]`, `temp_c`, `button` |
| `swing` | when detected | `seq` (swing count), `t_ms` of the rate peak, `peak_dps`, `gyro_dps[3]` at the peak |
| `stats` | 1 Hz | `sample_hz`, `busy_us_max` (worst loop time), `missed` samples, `swings`, `i2c_khz` |
| `status` / `error` | on events | `message` |

Every line carries `"v":2`. The desktop still accepts v1 `imu` lines from the M0 streamer. With v1 lines, or with `--pc-swing`, swings are detected on the PC by the same `firmware/swing.py` code.

Example:
```json
{"v":2,"type":"swing","seq":3,"t_ms":20512,"peak_dps":612.4,"gyro_dps":[40.1,-598.0,120.3]}
```

## Swing detector (`firmware/swing.py`)
| Step | Rule (starting values; tune with real swings) |
|---|---|
| Arm | gyro magnitude >= 150 dps for 3 samples (15 ms) and >= 250 dps |
| Peak | track the maximum; emit when the rate drops below 80 % of the peak, or 150 ms after the trigger |
| Re-arm | below 100 dps for 20 ms and 80 ms after the peak (so a backswing does not block the stroke) |

The PC drops a swing if the paddle head was moving away from the net (backswing), maps the peak rate 250-900 dps to power 0-1, and compares the swing time with the ideal contact time.
