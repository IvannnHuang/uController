# PICOL-ball plan

Updated: December 2, 2026 (America/New_York).

## Current decision

**Current scope: print and fit the handle chassis.** Build a header-friendly Pico 2 / MPU tray with USB and BOOTSEL access on the 192 mm bed. Defer the honeycomb head until the handle fits. Integration drift remains unresolved; rotation and Reset retain their previous acceptance.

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
| Handle chassis | CAD implemented; computational checks only |
| Head / joint | Tab modeled; head and physical strength pending |

## Current: handle fit prototype

Source and instructions: [handle CAD](../cad/README.md).

- Print 164 mm tray and separate cover.
- Fit Pico, MPU, headers, and wires.
- Check actual USB plug and BOOTSEL access.
- Secure boards without pin/component pressure.
- Confirm sensor mounting preserves expected movement.
- Measure head joint before designing its fork.

Implemented: parametric CAD, STEP assembly, two oriented STL files, preview,
and assembly guide. The cavity allows alternate board heights using removable
insulating spacers; tape/ties retain boards and tape/bands retain the lid.
No dedicated GP15 button mount is included without its dimensions.

Dependencies: actual header direction, connector housings, wire bends, insulating
spacers, printer tolerances, and intended head dimensions. Use existing filenames
and Git history for revisions, not duplicate version folders.

Acceptance: both prints fit the 192 × 192 × 192 mm build volume; boards and
attached wires fit without pressure; USB plugs in fully; BOOTSEL remains
reachable; retained MPU does not move independently; cover is removable.
Only geometric/mesh checks are complete. Physical fit and strength are unverified.

Future: lightweight open honeycomb head with a fork and two-bolt joint. Validate
joint fit and loads before use. A one-piece fallback also needs a bed-size check.

## Deferred software work: reduce and measure drift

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
