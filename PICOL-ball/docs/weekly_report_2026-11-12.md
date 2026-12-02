# PICOL-ball weekly report

Updated: November 12, 2026. Checkpoint: `d6cb847`.

## Progress

- Connected the MPU-6050 to the Pico 2.
- Streamed sensor data over USB at about 50 Hz.
- Built live telemetry and a simple 3D paddle.
- Corrected rotation; verified all axes in two poses.
- Fixed Reset scene and added CSV recording.

## Validation

- All 31 software checks passed at the checkpoint.
- The user confirmed rotation and Reset behavior.
- Upward motion initially appeared correct.
- Estimated Y later ran away off-screen.

**Position tracking is not validated. Integration drift remains unresolved.** The tests verify software behavior, not real-world path accuracy.

## Figure 1: system and data flow

![System and data flow](figures/system_flow.svg)

The IMU supplies acceleration and angular rate. The Pico streams JSON to the desktop. Orientation drives the paddle; displacement remains experimental.

[PNG figure](figures/system_flow.png) | [SVG figure](figures/system_flow.svg) | [Editable Mermaid](figures/system_flow.mmd)

## Figure 2: why position drifts

![Integration drift mechanism](figures/integration_drift.svg)

Acceleration bias and gravity-removal errors accumulate into velocity and position. Reset clears those estimates but does not correct their cause. The numerical example is illustrative, not a measured error from this sensor.

[PNG figure](figures/integration_drift.png) | [SVG figure](figures/integration_drift.svg) | [Editable Mermaid](figures/integration_drift.mmd)

## Next work

- Calibrate accelerometer offset and scale on six faces.
- Check gravity removal and residual acceleration.
- Use confirmed rest points to correct velocity.
- Measure stationary drift and 20 cm movement errors.

These are planned changes. The current prototype only performs one-pose baseline zeroing. Camera tracking remains deferred by user choice.

## Figure 3: proposed bench test

![Proposed measured-movement test](figures/bench_test.svg)

Test sideways and upward/downward motion. Repeat three trials and compare 1-, 3-, and 10-second windows. Record measured distance, estimated distance, and return-to-start error. This protocol has not yet been run as a measured benchmark.

[PNG figure](figures/bench_test.png) | [SVG figure](figures/bench_test.svg) | [Editable Mermaid](figures/bench_test.mmd)

## References and records

- [Execution plan](index.html#doc-plan)
- [Detailed project log](index.html#doc-log)
- [Checkpoint estimator snapshot](checkpoints/2026-11-12-imu-3d-prototype.json)
- [Cambridge: inertial navigation](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-696.html)
