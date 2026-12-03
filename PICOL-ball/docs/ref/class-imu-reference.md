# Class IMU reference and Y-direction correction

Reference checkout: `../../uController` (a sibling of the PICOL-ball repo).
Remote: https://github.com/IvannnHuang/uController
Reviewed commit: `c9e7ad6` (`final_report docs.`).

SSH cloning failed because this computer has no trusted GitHub SSH host key;
the same repository was cloned over HTTPS without changing SSH security settings.

## Code reviewed

- Generic IMU demo: GP8/GP9 and circular XYZ plots.
- MPU-6050 driver: register reads and range-dependent scaling.
- Lab 3 filter: accel X/Z with gyro Y.
- Prompt log: wrong-axis correction and matching signs.

Files are under `Demos/Sensors/MPU6050_IMU_Demo` and `Labs/Lab3 - PID Helicopter/MPU6050_IMU_Demo` in the sibling class checkout.

## Physical acceptance status

December 2 scope update: the new [handle CAD](../../cad/README.md) does not change
sensor-axis code. Final MPU mounting and movement directions must be checked
after assembly; the earlier physical acceptance applies to the tested poses.

The subsequent user report rejected the earlier Y-component reflection. It has now been removed, and a proper relative neutral-pose transform added. The user physically confirmed matching movement in the starting pose and all X/Y/Z after a roughly 90-degree pose change. The component-reflection description below is historical and superseded. See [the execution plan](../archive/2026-11-imu-prototype/project_plan.md) for explicit mounting/camera frame verification and [the project log](../archive/2026-11-imu-prototype/project_log.md) for the sequence of observations.

## Earlier Y workaround (superseded)

The class reference informed explicit tests for both positive and negative Y
rotation using physically consistent X/Z gravity and gyro-Y samples. PICOL's
sensor-space tilt and gyro convention already agree with that reference. The
reported reversed movement was handled as a paddle-view direction correction.

The view reverses rotation about Y by reversing the quaternion Y component,
then applies its heading offset. This is continuous even when the paddle rotates
past 90 degrees. The renderer, angle readouts, and recorded roll/pitch/yaw all use
that corrected quaternion. Pure X and Z rotation retain their prior directions.
For example, a sensor-frame +30 degree Y tilt is shown as -30 degree pitch; a
sensor-frame -30 degree Y tilt is shown as +30 degree pitch.

Heading zero is stored independently in the display frame, so zeroing the view
preserves tilt and does not disturb the gravity estimate. Calibration and device
clock resets clear this display offset. The estimator continues to use the raw
sensor frame; accelerometer/gyro plots and raw CSV columns retain the actual
sensor readings. Gyro bias still applies to the gyro plots/stats.

The course demo's single-axis complementary filter is a useful reference for
signs and startup alignment. PICOL retains quaternion fusion for three-axis
motion, elapsed device timestamps, and ranges suitable for paddle motion.
No class source code was copied, and the class repository was not modified.

## Validation

Regression checks cover matching accel/gyro signs for Y tilt, rendered Y
rotations through +/-90 degrees to +/-135 degrees, preserved pure X/Z direction,
and heading zero at a mixed pose without changing sensor-space orientation.
The earlier suite contained 17 tests; the current 19-test suite checks physical Y sign, neutral pose, and mixed-rotation composition. Physical acceptance is recorded in project log entry 11.
