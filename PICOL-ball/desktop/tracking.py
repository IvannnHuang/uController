"""Swing detection from rotation only; no IMU position integration.

Continuous IMU position drifts (project log entries 12-19), so the paddle is
treated as rotating about the player's grip. The paddle head's velocity is
approximately omega x head_vector, which needs only the gyro and orientation,
both of which are accurate. Each swing yields a path direction, the face
orientation at peak speed, and the head direction at the start.
"""
import math
from collections import deque
from dataclasses import dataclass
from .model import norm, rotate_vector

G = 9.80665
HEAD = (0., 1., 0.)    # sensor +y points from grip toward the paddle head (3D model convention)
FACE = (0., 0., 1.)    # sensor +z is the front face normal


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(v):
    n = norm(v)
    return tuple(c/n for c in v) if n > 1e-9 else (0., 0., 0.)


@dataclass(frozen=True)
class Swing:
    """All vectors are unit vectors in the physical world frame (z up)."""
    t_ms: float
    duration_s: float
    peak_dps: float
    peak_g: float          # peak linear acceleration, informational only
    rotation_deg: float    # total angle turned during the swing
    path: tuple            # speed-weighted direction the head travelled
    face_normal: tuple     # front-face normal at peak angular speed
    head_start: tuple      # head direction when the swing began
    head_peak: tuple       # head direction at peak angular speed
    # Mounting-independent extras (used by trained classification):
    omega_peak: tuple = (0., 0., 0.)   # unit rotation axis at peak speed, world frame
    omega_mean: tuple = (0., 0., 0.)   # speed-weighted mean rotation axis, world frame
    q_peak: tuple = (1., 0., 0., 0.)   # sensor orientation at peak speed


class SwingDetector:
    REST_GYRO_DPS = 6.       # strict rest for gyro-bias learning
    REST_ACCEL_G = .03
    START_DPS = 150.
    END_DPS = 80.
    END_QUIET_MS = 100
    MAX_S = 1.2
    MIN_ROTATION_DEG = 15.   # ignore twitches
    CONTACT_DROP = .85       # contact = first sample after a speed peak below this fraction of it
    REARM_DROP = .5          # after a contact, speed must dip below this fraction before the next

    def __init__(self):
        self.swings = deque(maxlen=50)
        self.reset()

    def reset(self):
        self.state = "waiting"
        self.rest_time = 0.
        self.speed = 0.
        self.linear_world = (0., 0., 0.)
        self.last_swing = None
        self._last_ms = None
        self._swing = None
        self._quiet_since = None
        self._contact = None
        self._segment = None

    def pop_contact(self):
        """The latest 'ball contact' event: fired as soon as speed passes each speed peak.

        A backswing and the forward swing are often one continuous swing with two
        speed peaks (17 of 28 logged swings on Dec 2). Each peak gets its own contact,
        so the forward swing is never hidden behind the backswing. Games need this:
        the full Swing is only known after the follow-through ends.
        """
        event, self._contact = self._contact, None
        return event

    def update(self, sample, q, gyro_bias, gravity_g=1.0):
        """sample.accel in g (calibrated if available); q: physical orientation."""
        dt = None if self._last_ms is None else (sample.t_ms-self._last_ms)/1000
        self._last_ms = sample.t_ms
        if dt is None or not 0 < dt <= .25:
            self._swing = None
            self.rest_time = 0.
            return None
        gyro = tuple(g-b for g, b in zip(sample.gyro, gyro_bias))
        self.speed = speed = norm(gyro)
        world = rotate_vector(q, sample.accel)
        self.linear_world = (world[0]*G, world[1]*G, (world[2]-gravity_g)*G)
        rest = speed < self.REST_GYRO_DPS and abs(norm(sample.accel)-gravity_g) < self.REST_ACCEL_G
        self.rest_time = self.rest_time+dt if rest else 0.
        if self._swing is None:
            self.state = "rest" if self.rest_time > .25 else "ready"
            if speed < self.START_DPS:
                return None
            self._swing = self._new_segment(sample.t_ms, q)
            self._segment = self._new_segment(sample.t_ms, q)
            self._quiet_since = None
        swing = self._swing
        self.state = "swing"
        omega = tuple(math.radians(v) for v in rotate_vector(q, gyro))
        head = rotate_vector(q, HEAD)
        velocity = cross(omega, head)
        segment = self._segment
        for part in (swing, segment):
            part["path"] = tuple(p+v*dt for p, v in zip(part["path"], velocity))
            part["omega_sum"] = tuple(a+w*dt for a, w in zip(part["omega_sum"], omega))
            part["angle"] += speed*dt
            part["peak_g"] = max(part["peak_g"], norm(self.linear_world)/G)
            if speed > part["peak"]:
                part["peak"] = speed
                part["face"] = rotate_vector(q, FACE)
                part["head_peak"] = head
                part["omega_peak"] = unit(omega)
                part["q_peak"] = q
        if (not segment["contact"] and segment["peak"] >= self.START_DPS
                and speed < self.CONTACT_DROP*segment["peak"]
                and segment["angle"] >= self.MIN_ROTATION_DEG):
            segment["contact"] = True
            self._contact = self._event(segment, sample.t_ms)
        if segment["contact"] and speed < self.REARM_DROP*segment["peak"]:
            # Dipped after a contact: the next speed peak is a new stroke (e.g. the forward swing).
            self._segment = self._new_segment(sample.t_ms, q)
        if speed < self.END_DPS:
            if self._quiet_since is None:
                self._quiet_since = sample.t_ms
        else:
            self._quiet_since = None
        duration = (sample.t_ms-swing["start"])/1000
        ended = self._quiet_since is not None and sample.t_ms-self._quiet_since >= self.END_QUIET_MS
        if not ended and duration < self.MAX_S:
            return None
        self._swing = None
        self.state = "ready"
        segment = self._segment
        if not segment["contact"] and segment["peak"] >= self.START_DPS and segment["angle"] >= self.MIN_ROTATION_DEG/2:
            # A short flick can end before its speed visibly drops: still a contact.
            segment["contact"] = True
            self._contact = self._event(segment, sample.t_ms)
        if swing["angle"] < self.MIN_ROTATION_DEG:
            return None
        event = self._event(swing, sample.t_ms)
        self.swings.append(event)
        self.last_swing = event
        return event

    @staticmethod
    def _new_segment(t_ms, q):
        return {"start": t_ms, "peak": 0., "peak_g": 0., "angle": 0., "path": (0., 0., 0.),
                "head_start": rotate_vector(q, HEAD), "contact": False, "omega_sum": (0., 0., 0.),
                "face": rotate_vector(q, FACE), "head_peak": rotate_vector(q, HEAD),
                "omega_peak": (0., 0., 0.), "q_peak": q}

    @staticmethod
    def _event(swing, t_ms):
        return Swing(swing["start"], (t_ms-swing["start"])/1000, swing["peak"], swing["peak_g"],
                     swing["angle"], unit(swing["path"]), swing["face"], swing["head_start"],
                     swing["head_peak"], swing["omega_peak"], unit(swing["omega_sum"]), swing["q_peak"])
