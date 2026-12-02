"""Short-window experimental inertial displacement, not absolute tracking."""
import math
from collections import deque
from .model import gravity, norm, rotate_vector

G = 9.80665


class PositionTracker:
    def __init__(self,duration=3.):
        self.duration=duration
        self.reset()

    def reset(self):
        self.phase = "idle"
        self.position = (0., 0., 0.)
        self.velocity = (0., 0., 0.)
        self.linear_world = (0., 0., 0.)
        self.zero_bias_body = (0., 0., 0.)
        self.trail = deque(maxlen=300)
        self.elapsed = 0.
        self.message = "Rotation only / position is not measured"
        self._last_ms = None
        self._start_ms = None
        self._rest_start = None
        self._rest = []
        self._previous_accel = (0., 0., 0.)

    def begin(self):
        self.reset()
        self.phase = "arming"
        self.message = "Hold completely still for 1 second..."

    def stop(self, message="Capture stopped / experimental path retained"):
        if self.phase in ("arming", "capturing"):
            self.phase = "complete"
            self.velocity = (0., 0., 0.)
            self.message = message

    def interrupt(self, message):
        if self.phase in ("arming", "capturing"):
            self.stop(message)
            self.phase = "paused"

    def update(self, sample, physical_q, gyro_bias):
        if self.phase not in ("arming", "capturing"):
            return
        dt = None if self._last_ms is None else (sample.t_ms-self._last_ms)/1000
        self._last_ms = sample.t_ms
        if dt is not None and not 0 < dt <= .25:
            self.interrupt("Capture paused: sensor time gap. Start again from rest.")
            return
        if max(map(abs,sample.accel)) >= 15.9 or max(map(abs,sample.gyro)) >= 1990:
            self.interrupt("Capture paused: sensor range exceeded.")
            return
        if self.phase == "arming":
            speed = norm([g-b for g,b in zip(sample.gyro,gyro_bias)])
            if speed > 8 or not .65 < norm(sample.accel) < 1.35:
                self._rest.clear()
                self._rest_start = None
                self.message = "Movement detected. Hold completely still..."
                return
            if self._rest_start is None:
                self._rest_start = sample.t_ms
            expected = gravity(physical_q)
            self._rest.append((sample.accel,tuple(a-g for a,g in zip(sample.accel,expected))))
            if sample.t_ms-self._rest_start < 1000:
                return
            count=len(self._rest)
            mean = [sum(row[0][i] for row in self._rest)/count for i in range(3)]
            variance = [sum((row[0][i]-mean[i])**2 for row in self._rest)/count for i in range(3)]
            if count < 40 or max(variance) > .0025:
                self._rest.clear()
                self._rest_start=None
                self.message="Unstable baseline. Hold still..."
                return
            # One-pose offset estimate only; this is not a six-face scale calibration.
            self.zero_bias_body=tuple(sum(row[1][i] for row in self._rest)/count for i in range(3))
            self._rest.clear()
            self.phase="capturing"
            self._start_ms=sample.t_ms
            self.trail.append(self.position)
            self.message="MOVE NOW / IMU estimate for {:.0f}s (will drift)".format(self.duration)
            return
        if dt is None:
            return
        self.elapsed=(sample.t_ms-self._start_ms)/1000
        body=tuple(a-b for a,b in zip(sample.accel,self.zero_bias_body))
        world=rotate_vector(physical_q,body)
        linear=tuple((v-(1 if i==2 else 0))*G for i,v in enumerate(world))
        # Reject very small acceleration noise, without pretending velocity is zero.
        self.linear_world=tuple(0. if abs(a)<.08 else a for a in linear)
        velocity=tuple(v+.5*(a+old)*dt for v,a,old in
                       zip(self.velocity,self.linear_world,self._previous_accel))
        self.position=tuple(p+.5*(old+new)*dt for p,old,new in zip(self.position,self.velocity,velocity))
        self.velocity=velocity
        self._previous_accel=self.linear_world
        self.trail.append(self.position)
        self.message="IMU ESTIMATE (DRIFTS) / {:.1f} of {:.0f} seconds".format(self.elapsed,self.duration)
        if self.elapsed >= self.duration:
            self.stop("Estimate stopped / drift retained until Reset scene")


def demo_position(t):
    """Known synthetic trajectory; never used for live USB position."""
    return (.18*math.sin(.9*t), .14*math.sin(.7*t), .10*math.sin(1.2*t))
