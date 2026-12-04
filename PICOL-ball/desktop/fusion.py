"""Orientation fusion: gyro integration + gravity feedback (Mahony-style), gyro calibration.

Kept from the M0 prototype (user-verified axes), with two M1 fixes:
gravity feedback pauses during fast rotation, and a time gap reports `reseeded`
so the paddle model can ask for a recenter instead of silently losing heading.
"""
import math

from . import config


def norm(v):
    return math.sqrt(sum(x * x for x in v))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def normalize(v):
    n = norm(v)
    return tuple(x / n for x in v) if n > 1e-12 else tuple(v)


def quaternion_multiply(a, b):
    """Compose rotations: apply b, then a."""
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw)


def rotate_vector(q, v):
    """Rotate a body-frame vector into the world frame with unit quaternion (w, x, y, z)."""
    w, x, y, z = q
    a, b, c = v
    return ((1 - 2 * (y * y + z * z)) * a + 2 * (x * y - w * z) * b + 2 * (x * z + w * y) * c,
            2 * (x * y + w * z) * a + (1 - 2 * (x * x + z * z)) * b + 2 * (y * z - w * x) * c,
            2 * (x * z - w * y) * a + 2 * (y * z + w * x) * b + (1 - 2 * (x * x + y * y)) * c)


def gravity_in_body(q):
    """World 'up' expressed in the body frame (what a resting accelerometer reads)."""
    w, x, y, z = q
    return (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))


def tilt_quaternion(accel):
    ax, ay, az = accel
    roll = math.atan2(ay, az)
    pitch = math.atan2(-ax, math.sqrt(ay * ay + az * az))
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    return (cr * cp, sr * cp, cr * sp, -sr * sp)


class Fusion:
    CAL_SECONDS = 2.0

    def __init__(self):
        self.q = (1.0, 0.0, 0.0, 0.0)
        self.bias = (0.0, 0.0, 0.0)
        self.gravity_ref = 1.0
        self.calibrated = False
        self.calibrating = False
        self.reseeded = False      # set when orientation was re-initialised from gravity
        self.message = "Gyro not calibrated"
        self._last_ms = None
        self._reset_calibration()

    # ---- calibration ----
    def calibrate(self):
        self.calibrating = True
        self._reset_calibration()
        self.message = "Calibrating: keep the paddle still for 2 s"

    def _reset_calibration(self):
        self._cal_count = 0
        self._cal_mean = [0.0] * 6
        self._cal_m2 = [0.0] * 6
        self._cal_start = None

    def _calibration_step(self, sample):
        rates = [g - b for g, b in zip(sample.gyro, self.bias)]
        if not 0.75 <= norm(sample.accel) <= 1.25 or norm(rates) > 10:
            self._reset_calibration()
            self.message = "Calibrating: motion detected, hold still"
            return
        if self._cal_start is None:
            self._cal_start = sample.t_ms
        self._cal_count += 1
        for i, value in enumerate(tuple(sample.gyro) + tuple(sample.accel)):
            delta = value - self._cal_mean[i]
            self._cal_mean[i] += delta / self._cal_count
            self._cal_m2[i] += delta * (value - self._cal_mean[i])
        if sample.t_ms - self._cal_start < self.CAL_SECONDS * 1000:
            return
        n = self._cal_count
        mean_g = self._cal_mean[:3]
        mean_a = self._cal_mean[3:]
        var_g = max(self._cal_m2[:3]) / n
        var_a = max(self._cal_m2[3:]) / n
        if n < 80 or var_g > 0.36 or var_a > 0.003:
            self._reset_calibration()
            self.message = "Calibrating: unstable, hold still"
            return
        self.bias = tuple(mean_g)
        self.gravity_ref = norm(mean_a)
        self.q = tilt_quaternion(mean_a)
        self.calibrating = False
        self.calibrated = True
        self.reseeded = True
        self._reset_calibration()
        self.message = "Gyro calibrated (rest {:.2f} g)".format(self.gravity_ref)

    # ---- update ----
    def rates_dps(self, sample):
        return tuple(g - b for g, b in zip(sample.gyro, self.bias))

    def update(self, sample):
        dt = None if self._last_ms is None else (sample.t_ms - self._last_ms) / 1000
        self._last_ms = sample.t_ms
        if self.calibrating:
            self._calibration_step(sample)
        if dt is None or not 0 < dt <= config.MAX_GAP_S:
            self.q = tilt_quaternion(sample.accel)
            self.reseeded = True
            return
        rates_dps = self.rates_dps(sample)
        rates = [math.radians(r) for r in rates_dps]
        magnitude = norm(sample.accel)
        steady = (norm(rates_dps) < config.FUSION_GATE_DPS and
                  abs(magnitude / self.gravity_ref - 1) < config.FUSION_GATE_G)
        if steady and magnitude > 1e-6:
            measured = [v / magnitude for v in sample.accel]
            error = cross(measured, gravity_in_body(self.q))
            rates = [r + config.FUSION_KP * e for r, e in zip(rates, error)]
        w, x, y, z = self.q
        gx, gy, gz = rates
        q = (w + .5 * dt * (-x * gx - y * gy - z * gz),
             x + .5 * dt * (w * gx + y * gz - z * gy),
             y + .5 * dt * (w * gy + z * gx - x * gz),
             z + .5 * dt * (w * gz + x * gy - y * gx))
        self.q = normalize(q)
