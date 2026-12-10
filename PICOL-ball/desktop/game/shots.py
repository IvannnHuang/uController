"""Shot solver: aim + power + timing -> launch velocity through a chosen apex to a target.

Solving from a target makes paddle angles map to predictable landing points; the
physics step then decides net / out honestly (no drag, so the solve is exact).
"""
import math

from .. import config as C
from .physics import in_court, net_height


def solve_launch(p0, target_xy, apex, gravity=None):
    """Velocity from p0 that peaks at height `apex` and lands (z = ball radius) on target."""
    gravity = C.G if gravity is None else gravity
    x0, y0, z0 = p0
    apex = max(apex, z0 + 0.05)
    vz = math.sqrt(2 * gravity * (apex - z0))
    t_up = vz / gravity
    t_down = math.sqrt(2 * max(0.0, apex - C.BALL_R) / gravity)
    flight = t_up + t_down
    return ((target_xy[0] - x0) / flight, (target_xy[1] - y0) / flight, vz)


def height_at_net(p0, vel, gravity=None):
    """Ball height when it crosses Y = 0, or None if it does not cross."""
    gravity = C.G if gravity is None else gravity
    if vel[1] == 0 or (p0[1] < 0) == (vel[1] < 0):
        return None
    t = -p0[1] / vel[1]
    return p0[2] + vel[2] * t - 0.5 * gravity * t * t, p0[0] + vel[0] * t


def arc_points(p0, vel, count=24, gravity=None):
    """Points along the flight until landing, for the aim preview."""
    gravity = C.G if gravity is None else gravity
    x0, y0, z0 = p0
    vx, vy, vz = vel
    flight = (vz + math.sqrt(vz * vz + 2 * gravity * max(0.0, z0 - C.BALL_R))) / gravity
    return [(x0 + vx * t, y0 + vy * t, z0 + vz * t - 0.5 * gravity * t * t)
            for t in (flight * i / count for i in range(count + 1))]


def player_shot(contact, yaw_deg, loft_deg, power, timing_error=0.0, stroke=None, serve=False, gravity=None):
    """Return (velocity, target_xy, apex) for the player's shot toward Y > 0."""
    if stroke is not None:
        power = max(0.0, min(1.0, power))
        profile = 'forehand' if stroke == 'smash' and contact[2] < C.SMASH_MIN_HEIGHT else stroke
        near, far, apex = C.STROKE_PROFILES[profile]
        timing_pull = -timing_error if stroke == 'backhand' else timing_error
        target = (max(-C.COURT_W / 3, min(C.COURT_W / 3,
                  C.STROKE_TARGET_PULL * contact[0] + timing_pull * C.STROKE_TIMING_PULL)),
                  near + (far - near) * power)
        if serve:
            target = (target[0], max(C.KITCHEN + C.STROKE_NET_MARGIN, target[1]))
        apex = max(apex, contact[2] + C.APEX_MIN_ABOVE_CONTACT)
        vel = solve_launch(contact, target, apex, gravity=gravity)
        while not shot_will_clear(contact, vel, gravity=gravity) and apex < C.APEX_MAX:
            apex += C.STROKE_NET_MARGIN
            vel = solve_launch(contact, target, apex, gravity=gravity)
        return vel, target, apex
    yaw = max(-C.AIM_YAW_LIMIT, min(C.AIM_YAW_LIMIT, yaw_deg + timing_error * C.TIMING_PULL_DEG_PER_S))
    loft = max(-C.AIM_LOFT_LIMIT, min(C.AIM_LOFT_LIMIT, loft_deg))
    depth = C.DEPTH_MIN + power * (C.DEPTH_MAX - C.DEPTH_MIN)
    ty = depth
    tx = C.AIM_CENTER_PULL * contact[0] + yaw / C.AIM_SIDELINE_DEG * (C.COURT_W / 2)
    apex = C.APEX_BASE + C.SOFT_APEX_EXTRA * (1 - power) + C.APEX_PER_LOFT_DEG * loft
    apex = max(contact[2] + C.APEX_MIN_ABOVE_CONTACT, min(C.APEX_MAX, apex))
    return solve_launch(contact, (tx, ty), apex, gravity=gravity), (tx, ty), apex


def shot_will_clear(p0, vel, gravity=None):
    crossing = height_at_net(p0, vel, gravity=gravity)
    return crossing is not None and crossing[0] - C.BALL_R > net_height(crossing[1])


def ai_shot(contact, rng, serve=False, gravity=None):
    """Opponent shot toward the player (Y < 0): random but mostly safe."""
    if rng.random() < C.AI_OUT_CHANCE and not serve:
        target = (rng.choice((-1, 1)) * rng.uniform(2.6, 3.4), rng.uniform(-7.4, -4.0))
    else:
        y_min = -C.HALF_L + 0.6
        y_max = -C.KITCHEN - 0.6 if serve else -3.0
        target = (rng.uniform(-2.4, 2.4), rng.uniform(y_min, y_max))
    apex = rng.uniform(1.6, 2.6)
    vel = solve_launch(contact, target, apex, gravity=gravity)
    while not shot_will_clear(contact, vel, gravity=gravity) and apex < 5:
        apex += 0.25
        vel = solve_launch(contact, target, apex, gravity=gravity)
    return vel, target, apex


def preview(contact, yaw_deg, loft_deg, power=0.5, stroke=None, serve=False, gravity=None):
    """Aim preview: (arc points, target_xy, lands_in, clears_net)."""
    vel, target, _ = player_shot(contact, yaw_deg, loft_deg, power, stroke=stroke, serve=serve, gravity=gravity)
    return arc_points(contact, vel, gravity=gravity), target, in_court(*target) and target[1] > 0, shot_will_clear(contact, vel, gravity=gravity)
