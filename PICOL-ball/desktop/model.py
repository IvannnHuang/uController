"""Validated wire samples, orientation estimation, and stationary gyro calibration."""
import json
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    t_ms: float
    accel: tuple  # g, sensor axes; includes gravity
    gyro: tuple   # degrees/second, sensor axes
    temp_c: float
    button: bool = False

    @classmethod
    def from_line(cls, line):
        data = json.loads(line)
        if not isinstance(data, dict) or data.get("type") != "imu" or type(data.get("v")) is not int or data.get("v") != 1:
            raise ValueError("Expected a version 1 PICOL imu packet")

        def number(value):
            if isinstance(value, bool) or not isinstance(value, (float, int)):
                raise ValueError("Expected numeric sensor values")
            value = float(value)
            if not math.isfinite(value):
                raise ValueError("Non-finite sensor value")
            return value

        def vector(key):
            value = data.get(key)
            if not isinstance(value, list) or len(value) != 3:
                raise ValueError("Expected three values for " + key)
            return tuple(number(v) for v in value)

        button = data.get("button", False)
        if not isinstance(button, bool):
            raise ValueError("button must be a boolean")
        timestamp = number(data.get("t_ms"))
        if timestamp < 0:
            raise ValueError("Negative timestamp")
        accel, gyro, temp = vector("accel_g"), vector("gyro_dps"), number(data.get("temp_c"))
        if max(map(abs, accel)) > 20 or max(map(abs, gyro)) > 2200 or not -100 <= temp <= 200:
            raise ValueError("Sensor values outside the supported MPU-6050 range")
        return cls(timestamp, accel, gyro, temp, button)


def norm(values):
    return math.sqrt(sum(v * v for v in values))


def quaternion_multiply(a, b):
    """Compose right-handed rotations: apply b, then a."""
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw*bw-ax*bx-ay*by-az*bz,
            aw*bx+ax*bw+ay*bz-az*by,
            aw*by-ax*bz+ay*bw+az*bx,
            aw*bz+ax*by-ay*bx+az*bw)


def rotate_vector(q, point):
    """Rotate a body-space point using a unit quaternion (w, x, y, z)."""
    w, x, y, z = q
    a, b, c = point
    return ((1-2*(y*y+z*z))*a + 2*(x*y-w*z)*b + 2*(x*z+w*y)*c,
            2*(x*y+w*z)*a + (1-2*(x*x+z*z))*b + 2*(y*z-w*x)*c,
            2*(x*z-w*y)*a + 2*(y*z+w*x)*b + (1-2*(x*x+y*y))*c)


def gravity(q):
    w, x, y, z = q
    return (2 * (x*z - w*y), 2 * (y*z + w*x), 1 - 2 * (x*x + y*y))


def tilt_quaternion(accel):
    ax, ay, az = accel
    roll = math.atan2(ay, az)
    pitch = math.atan2(-ax, math.hypot(ay, az))
    cr, sr = math.cos(roll/2), math.sin(roll/2)
    cp, sp = math.cos(pitch/2), math.sin(pitch/2)
    return (cr*cp, sr*cp, cr*sp, -sr*sp)


class Motion:
    def __init__(self):
        self.q = (1., 0., 0., 0.)
        self.bias = (0., 0., 0.)
        self.gravity_reference = 1.0
        self._view_heading = 0.0
        self._neutral_q = None
        self.last_ms = None
        self.calibrating = False
        self.calibrated = False
        self.cal_duration_ms = 2000
        self.cal_ready = False
        self.cal_start = None
        self.cal_samples = []
        self.message = "Gyro uncalibrated. Keep still, then click Calibrate gyro."

    def calibrate(self, ready=False):
        """Gyro calibration. ready=True: 1 s re-anchor that also sets the neutral pose."""
        self.calibrating = True
        self.cal_ready = ready
        self.cal_duration_ms = 1000 if ready else 2000
        self.cal_start = None
        self.cal_samples = []
        self.message = ("READY: hold the paddle still in your ready pose..." if ready else
                        "Keep the sensor completely still for 2 seconds...")

    def refine_bias(self, gyro, rate=.01):
        """Slowly track gyro bias while the paddle is confirmed still; limits yaw drift."""
        if self.calibrated and not self.calibrating:
            self.bias = tuple(b+rate*(g-b) for g, b in zip(gyro, self.bias))

    def update(self, sample, correct_tilt=True):
        dt = None if self.last_ms is None else (sample.t_ms - self.last_ms)/1000
        self.last_ms = sample.t_ms
        if dt is None or dt <= 0 or dt > .25:
            self.q = tilt_quaternion(sample.accel)
            self._view_heading = 0.0
            self._neutral_q = None
            if self.calibrating:
                self.cal_start = None
                self.cal_samples.clear()
        if self.calibrating:
            corrected = [g-b for g, b in zip(sample.gyro, self.bias)]
            # Gyro bias calibration tolerates modest accelerometer scale/offset errors.
            if not .75 <= norm(sample.accel) <= 1.25 or norm(corrected) > 10:
                self.cal_start = None
                self.cal_samples.clear()
                self.message = "Motion detected. Hold still for 2 seconds..."
            else:
                if self.cal_start is None:
                    self.cal_start = sample.t_ms
                self.cal_samples.append((sample.gyro, sample.accel))
                if sample.t_ms - self.cal_start >= self.cal_duration_ms:
                    self._finish_calibration()
        if dt is None or not 0 < dt <= .25:
            return
        rates = [math.radians(g-b) for g, b in zip(sample.gyro, self.bias)]
        magnitude = norm(sample.accel)
        if correct_tilt and .85 < magnitude/self.gravity_reference < 1.15:
            # Gravity feedback corrects tilt only when acceleration is near 1 g.
            measured = [v/magnitude for v in sample.accel]
            predicted = gravity(self.q)
            error = (measured[1]*predicted[2] - measured[2]*predicted[1],
                     measured[2]*predicted[0] - measured[0]*predicted[2],
                     measured[0]*predicted[1] - measured[1]*predicted[0])
            rates = [r + 2*e for r, e in zip(rates, error)]
        w, x, y, z = self.q
        gx, gy, gz = rates
        q = (w + .5*dt*(-x*gx-y*gy-z*gz),
             x + .5*dt*(w*gx+y*gz-z*gy),
             y + .5*dt*(w*gy+z*gx-x*gz),
             z + .5*dt*(w*gz+x*gy-y*gx))
        length = norm(q)
        self.q = tuple(v/length for v in q)

    def _finish_calibration(self):
        count = len(self.cal_samples)
        means = [sum(row[0][i] for row in self.cal_samples)/count for i in range(3)]
        gyro_var = [sum((row[0][i]-means[i])**2 for row in self.cal_samples)/count
                    for i in range(3)]
        accel_means = [sum(row[1][i] for row in self.cal_samples)/count for i in range(3)]
        accel_var = [sum((row[1][i]-accel_means[i])**2 for row in self.cal_samples)/count
                     for i in range(3)]
        if count < .04*self.cal_duration_ms or max(gyro_var) > .36 or max(accel_var) > .003:
            self.cal_start = None
            self.cal_samples.clear()
            self.message = "Calibration rejected: movement or low sample rate. Hold still..."
            return
        self.bias = tuple(means)
        self.calibrated = True
        self.gravity_reference = norm(accel_means)
        self.calibrating = False
        self.cal_samples.clear()
        self.q = tilt_quaternion(accel_means)
        self._view_heading = 0.0
        self._neutral_q = None
        self.message = "Gyro calibrated. Rest acceleration: {:.3f} g. Heading reset; yaw will drift.".format(self.gravity_reference)
        if self.cal_ready:
            self.set_neutral_pose()
            self.message = "READY. Re-anchored: gyro bias, heading and neutral pose refreshed. Play!"

    def view_frame_quaternion(self):
        """Rotate physical-world vectors into the selected display frame."""
        reference = (1., 0., 0., 0.)
        if self._neutral_q is not None:
            w, x, y, z = self._neutral_q
            reference = (w, -x, -y, -z)
        c, s = math.cos(-self._view_heading/2), math.sin(-self._view_heading/2)
        return quaternion_multiply((c, 0., 0., s), reference)

    def view_quaternion(self):
        """Physical orientation in the chosen neutral/heading frame; no reflection."""
        return quaternion_multiply(self.view_frame_quaternion(), self.q)

    def set_neutral_pose(self):
        self._neutral_q = self.q
        self._view_heading = 0.0
        self.message = "Neutral pose set. Rotations now follow the paddle from this position."

    def angles(self):
        """Roll, pitch, yaw in the same corrected frame used by the paddle/CSV."""
        w, x, y, z = self.view_quaternion()
        return tuple(math.degrees(v) for v in (
            math.atan2(2*(w*x+y*z), 1-2*(x*x+y*y)),
            math.asin(max(-1, min(1, 2*(w*y-z*x)))),
            math.atan2(2*(w*z+x*y), 1-2*(y*y+z*z))))

    def reset_heading(self):
        self._view_heading += math.radians(self.angles()[2])
        self.message = "Heading reset. Yaw remains relative and will drift."


def simulate(t, still=False):
    """Generate mutually consistent gravity and angular rates for gentle motion."""
    r = 0 if still else .55*math.sin(.9*t)
    p = 0 if still else .4*math.sin(.65*t)
    rd = 0 if still else .495*math.cos(.9*t)
    pd = 0 if still else .26*math.cos(.65*t)
    yd = 0 if still else .35*math.cos(.4*t)
    accel = (-math.sin(p), math.sin(r)*math.cos(p), math.cos(r)*math.cos(p))
    rates = (rd-yd*math.sin(p), pd*math.cos(r)+yd*math.sin(r)*math.cos(p),
             -pd*math.sin(r)+yd*math.cos(r)*math.cos(p))
    gyro = tuple(math.degrees(v)+b for v, b in zip(rates, (.25, -.18, .12)))
    return Sample(t*1000, accel, gyro, 24 + .2*math.sin(.1*t))
