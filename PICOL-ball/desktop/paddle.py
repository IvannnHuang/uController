"""Paddle model: fused orientation -> aim in the court frame, swing events -> shots.

No position is measured. Recenter fixes the court axes from the blade and head.
"""
import math
from dataclasses import dataclass

from . import config
from .fusion import cross, dot, norm, normalize, rotate_vector

UP = (0.0, 0.0, 1.0)


def paddle_face_center(anchor, head):
    """Face center when the grip bottom stays below the neutral face anchor."""
    lever = config.PADDLE_DRAW_HANDLE + config.PADDLE_DRAW_LENGTH / 2
    return tuple(p + lever * (h - up) for p, h, up in zip(anchor, head, UP))


def paddle_anchor(center, head):
    """Neutral face anchor needed to place the rotated face at center."""
    offset = paddle_face_center((0, 0, 0), head)
    return tuple(p - delta for p, delta in zip(center, offset))


@dataclass(frozen=True)
class Swing:
    time: float        # host clock (s) of the swing peak
    power: float       # 0..1
    peak_dps: float
    source: str = "pico"
    yaw: float = None  # aim at the swing peak (None = use the current aim)
    loft: float = None
    pose: tuple = None  # corrected face and head vectors at the swing peak
    stroke: str = None  # gesture name; None supports diagnostic/legacy aim tests
    decision_time: float = None
    confidence: float = None
    accel: float = 0.0  # peak dynamic acceleration (g) of the swing: sets pace
    seat: int = 0       # near player in 2v2 (0 = P1, 1 = P2)


def power_from_peak(peak_dps):
    span = config.POWER_MAX_DPS - config.POWER_MIN_DPS
    return max(0.0, min(1.0, (peak_dps - config.POWER_MIN_DPS) / span)) ** config.POWER_EXPONENT


def swing_power(peak_dps, accel_g):
    """Native detector power: gyro peak blended with peak dynamic acceleration (magnitude only)."""
    def unit(value, low, high):
        return max(0.0, min(1.0, (value - low) / (high - low)))
    gyro = unit(peak_dps, config.POWER_MIN_DPS, config.POWER_MAX_DPS)
    accel = unit(accel_g, config.SWING_ACCEL_MIN_G, config.SWING_ACCEL_MAX_G)
    blend = config.SWING_GYRO_WEIGHT * gyro + (1 - config.SWING_GYRO_WEIGHT) * accel
    return blend ** config.POWER_EXPONENT


def swing_stroke(yaw, pitch):
    """Stroke from the court-frame rotation at the swing peak (yaw about up, pitch about right)."""
    yaw *= config.SWING_FOREHAND_YAW_SIGN
    angle = math.degrees(math.atan2(pitch, yaw))
    if config.SWING_SMASH_MIN_DEG < angle < config.SWING_SMASH_MAX_DEG:
        return "smash"
    if config.SWING_LIFT_MIN_DEG < angle < config.SWING_LIFT_MAX_DEG:
        return "dink"
    return "forehand" if yaw >= 0 else "backhand"


def aim_vectors(yaw_deg, loft_deg):
    """Face normal and head direction in court coordinates for a given aim (demo source)."""
    yaw, loft = math.radians(yaw_deg), math.radians(loft_deg)
    normal = (math.sin(yaw) * math.cos(loft), math.cos(yaw) * math.cos(loft), math.sin(loft))
    side = normalize(cross(normal, UP)) if abs(normal[2]) < 0.99 else (1.0, 0.0, 0.0)
    head = normalize(cross(side, normal))
    return normal, head


class PaddleModel:
    def __init__(self, *, edge_on=False):
        self.edge_on = edge_on
        self.ready_instruction = ("Hold head up, edge toward screen, hitting face to your left, then R"
                                  if edge_on else "Hold head up, face toward the screen, then R")
        self.centered = False
        self.forward = (0.0, 1.0, 0.0)   # world-frame horizontal unit vectors
        self.right = (1.0, 0.0, 0.0)
        self.loft0 = 0.0
        self.yaw = 0.0
        self.loft = 0.0
        self.normal, self.head = aim_vectors(0.0, 0.0)
        self.face_normal = self.normal
        self.up = UP
        self.message = self.ready_instruction

    def to_court(self, v):
        return (dot(v, self.right), dot(v, self.forward), dot(v, self.up))

    def recenter(self, q):
        self.centered = False
        face = normalize(rotate_vector(q, config.BODY_NORMAL))
        head = normalize(rotate_vector(q, config.BODY_HEAD))
        if dot(head, UP) < config.RECENTER_MIN_UP:
            self.message = "Recenter failed. " + self.ready_instruction
            return False
        if self.edge_on:
            self.right = face
            self.forward = normalize(cross(head, face))
        else:
            self.forward = face
            self.right = normalize(cross(face, head))
        self.up = normalize(cross(self.right, self.forward))
        self.loft0 = 0.0
        self.centered = True
        self.message = "Recentered in the edge-on pose" if self.edge_on else "Recentered: head up, hitting face toward screen"
        self.update(q, (0.0, 0.0, 0.0), 0.0)
        return True

    @property
    def display_pose(self):
        """Signed physical pose in the fixed ready frame; never invert the rotation."""
        return self.face_normal, self.head

    def update(self, q, rates_dps, dt):
        self.face_normal = self.to_court(rotate_vector(q, config.BODY_NORMAL))
        if self.edge_on:
            # Keep the recorded court axes and show the opposite blade surface.
            self.face_normal = tuple(-value for value in self.face_normal)
        normal = self.face_normal
        if normal[1] < 0:  # diagnostic aim can use either face; display stays signed
            normal = tuple(-v for v in normal)
        self.normal = normal
        self.head = self.to_court(rotate_vector(q, config.BODY_HEAD))
        self.yaw = math.degrees(math.atan2(normal[0], normal[1]))
        self.loft = math.degrees(math.asin(max(-1.0, min(1.0, normal[2]))))


def blend_pose(a, b, weight):
    """Shortest quaternion interpolation of orthonormal face/head frames, including 180 degrees."""
    def quaternion(pose):
        face, head = pose
        side = cross(face, head)
        m = list(zip(side, face, head))
        trace = sum(m[i][i] for i in range(3))
        if trace > 0:
            s = math.sqrt(trace+1)*2
            return (s/4,(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s)
        i = max(range(3),key=lambda k:m[k][k])
        j,k = (i+1)%3,(i+2)%3
        s = math.sqrt(max(0,1+m[i][i]-m[j][j]-m[k][k]))*2
        q = [(m[k][j]-m[j][k])/s,0,0,0]
        q[i+1] = s/4
        q[j+1] = (m[j][i]+m[i][j])/s
        q[k+1] = (m[k][i]+m[i][k])/s
        return tuple(q)
    weight = max(0,min(1,weight))
    qa,qb = quaternion(a),quaternion(b)
    cosine = dot(qa,qb)
    if cosine < 0:
        qb = tuple(-v for v in qb)
        cosine = -cosine
    if cosine > 0.9995:
        q = normalize(tuple(x+(y-x)*weight for x,y in zip(qa,qb)))
    else:
        angle = math.acos(max(-1,min(1,cosine)))
        q = tuple((x*math.sin((1-weight)*angle)+y*math.sin(weight*angle))/math.sin(angle) for x,y in zip(qa,qb))
    return rotate_vector(q,(0,1,0)),rotate_vector(q,(0,0,1))
