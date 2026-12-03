"""Paddle model: fused orientation -> aim in the court frame, swing events -> shots.

No position is measured. The court frame is fixed at recenter: its forward axis is
the horizontal direction of the paddle face normal in the ready pose.
"""
import math
from dataclasses import dataclass

from . import config
from .fusion import cross, dot, norm, normalize, rotate_vector

UP = (0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Swing:
    time: float        # host clock (s) of the swing peak
    power: float       # 0..1
    peak_dps: float
    source: str = "pico"
    yaw: float = None  # aim at the swing peak (None = use the current aim)
    loft: float = None


def power_from_peak(peak_dps):
    span = config.POWER_MAX_DPS - config.POWER_MIN_DPS
    return max(0.0, min(1.0, (peak_dps - config.POWER_MIN_DPS) / span))


def aim_vectors(yaw_deg, loft_deg):
    """Face normal and head direction in court coordinates for a given aim (demo source)."""
    yaw, loft = math.radians(yaw_deg), math.radians(loft_deg)
    normal = (math.sin(yaw) * math.cos(loft), math.cos(yaw) * math.cos(loft), math.sin(loft))
    side = normalize(cross(normal, UP)) if abs(normal[2]) < 0.99 else (1.0, 0.0, 0.0)
    head = normalize(cross(side, normal))
    return normal, head


class PaddleModel:
    def __init__(self):
        self.centered = False
        self.forward = (0.0, 1.0, 0.0)   # world-frame horizontal unit vectors
        self.right = (1.0, 0.0, 0.0)
        self.loft0 = 0.0
        self.yaw = 0.0
        self.loft = 0.0
        self.normal, self.head = aim_vectors(0.0, 0.0)
        self.message = "Hold the paddle in the ready pose, face toward the screen, and press the button"

    def to_court(self, v):
        return (dot(v, self.right), dot(v, self.forward), v[2])

    def recenter(self, q):
        n = rotate_vector(q, config.BODY_NORMAL)
        horizontal = (n[0], n[1], 0.0)
        if norm(horizontal) < 0.5:
            self.message = "Recenter failed: hold the paddle face toward the screen, not flat"
            return False
        self.forward = normalize(horizontal)
        self.right = cross(self.forward, UP)
        self.loft0 = math.degrees(math.asin(max(-1.0, min(1.0, n[2]))))
        self.centered = True
        self.message = "Recentered"
        self.update(q, (0.0, 0.0, 0.0), 0.0)
        return True

    def update(self, q, rates_dps, dt):
        normal = self.to_court(rotate_vector(q, config.BODY_NORMAL))
        if normal[1] < 0:                      # either face of the paddle may face the net
            normal = tuple(-v for v in normal)
        self.normal = normal
        self.head = self.to_court(rotate_vector(q, config.BODY_HEAD))
        self.yaw = math.degrees(math.atan2(normal[0], normal[1]))
        self.loft = math.degrees(math.asin(max(-1.0, min(1.0, normal[2])))) - self.loft0
        if self.centered and dt > 0 and norm(rates_dps) < config.YAW_RECENTER_MAX_DPS:
            # Slowly rotate the court frame toward the current aim: cancels gyro yaw drift.
            a = math.radians(self.yaw) * min(1.0, dt / config.YAW_RECENTER_TAU)
            f = tuple(math.cos(a) * fv + math.sin(a) * rv for fv, rv in zip(self.forward, self.right))
            self.forward = normalize((f[0], f[1], 0.0))
            self.right = cross(self.forward, UP)

    def is_forward(self, q, gyro_body_dps):
        """False only for a confident backswing: the paddle head moving away from the net."""
        if not config.FORWARD_CHECK:
            return True
        omega = rotate_vector(q, tuple(math.radians(g) for g in gyro_body_dps))
        head = rotate_vector(q, config.BODY_HEAD)
        velocity = cross(omega, head)          # head tip velocity per metre of lever
        size = norm(omega)
        if size < 1e-9:
            return True
        return dot(velocity, self.forward) > -0.3 * size
