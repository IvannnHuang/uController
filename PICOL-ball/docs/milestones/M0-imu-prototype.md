# M0 IMU prototype (archived)

> **Summary:** USB IMU stream, orientation fusion, 3D paddle viewer, handle CAD. Position tracking failed (drift).
> **Status:** done 2026-12-02. **Plan / history:** [archive](../archive/2026-11-imu-prototype/project_plan.md)
> **Next:** superseded by [M1](M1-game-demo.md).

## Results
- Pico 2 + MPU-6050 streamed JSON at ~50 Hz over USB (COM4 on the lab PC).
- Orientation (quaternion + gravity feedback) user-verified on all axes in two poses.
- IMU double-integration position: upward response, then Y runaway. Rest magnitude 0.84-0.85 g. Abandoned.
- Handle CAD (tray + cover, 164 mm) exported; physical fit not yet checked.
- 31 software checks passed at checkpoint `d6cb847` / tag `checkpoint/imu-3d-prototype-2026-11-12`.

## Archived material
- [Detailed project log](../archive/2026-11-imu-prototype/project_log.md)
- [Weekly report 2026-11-12](../archive/2026-11-imu-prototype/weekly_report_2026-11-12.md)
