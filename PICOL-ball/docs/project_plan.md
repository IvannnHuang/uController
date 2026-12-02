# PICOL-ball plan

Updated: November 12, 2026 (America/New_York).

## Current decision

**Next session: fix position tracking.** Integration drift and Y runaway remain unresolved. Start with accelerometer calibration, gravity-removal checks, and measured movement tests. Rotation, the 3D concept, and Reset scene work.

## Status

| Area | Status |
| --- | --- |
| USB sensor stream | Verified at about 50 Hz |
| X/Y/Z rotation | User-verified in two poses |
| 3D scene | Concept implemented; approximate dimensions |
| Reset scene | User-verified |
| IMU displacement | Experimental; upward response followed by Y runaway |
| Camera tracking | Deferred by user choice |
| Checkpoint | d6cb847; checkpoint/imu-3d-prototype-2026-11-12 |

## Next: reduce and measure drift

These changes are planned, not implemented.

1. Collect stationary readings on all six sensor faces.
2. Estimate accelerometer offsets and scale factors.
3. Verify sensor-to-world rotation, units, and gravity subtraction.
4. Log residual acceleration, velocity, and position together.
5. Add zero-velocity updates only at confirmed rest points.
6. Compare short captures using measured movements.

The current one-pose baseline is not full accelerometer calibration. The observed rest magnitude is about 0.84-0.85 g; its cause remains unresolved. Low acceleration alone cannot prove rest because constant velocity produces the same signal.

Acceptance: report stationary drift, endpoint error, and repeatability. A plausible-looking trail is insufficient.

## Bench test

- Rest for 10 seconds; record false displacement.
- Move 20 cm sideways; stop and measure error.
- Return to the start; measure closure error.
- Repeat upward/downward and across three trials.
- Compare 1-, 3-, and 10-second capture windows.

Use a ruler or another independent reference. Record the axis mapping and calibration for each run. Choose acceptable error before calling tracking usable.

## Position-reference fallback

If IMU-only error remains excessive, reconsider a calibrated camera and known-size marker. This remains deferred. Better filtering or Reset cannot provide a missing position measurement.

## Weekly report and diagrams

Status: the first report and diagrams are prepared in this documentation update.

- Keep progress bullets short and specific.
- Separate software tests from physical results.
- Include system, drift, and bench-test diagrams.
- Export editable sources, SVG, and PNG figures.
- Refresh Markdown and HTML after each experiment.

See [the weekly report](weekly_report_2026-11-12.md) and [project history](project_log.md). Report figures illustrate the system and method; they are not measured trajectories.

## Sources

- [Cambridge: inertial navigation and error growth](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-696.html)
- [OpenCV: marker pose estimation](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html)

## Documentation

Keep detailed evidence in the project log. Rebuild HTML after Markdown edits:

```powershell
python tools/build_docs.py
```
