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


def _clamp(value, low, high):
    return max(low, min(high, value))


def spray(error, safe, offset=0.0, backhand=False):
    """Mis-hit amounts (amount, side, longer, low), each 0..1 except side = +/-1.

    Timing share: 0 inside the Good window (and for serves), 1 at the outer window edge.
    Position share: lateral contact offset past the sweet spot, 1 at the reach limit.
    Mirrors Game::resolve in firmware/sdk/game.cpp."""
    early, late = (C.HIT_EARLY, C.HIT_LATE) if C.RESCUE_ENABLED else (C.OK_EARLY, C.OK_LATE)
    edge = late if error > 0 else early
    timing = 0.0 if safe else _clamp((abs(error) - C.GOOD_WINDOW) / (edge - C.GOOD_WINDOW), 0, 1)
    reach = C.PADDLE_DRAW_HALF_WIDTH + C.BALL_R + C.CONTACT_ASSIST_MARGIN
    position = _clamp((abs(offset) - C.SWEET_SPOT) / (reach - C.SWEET_SPOT), 0, 1)
    pull = -error if backhand else error
    if timing >= position and pull != 0:
        side = 1.0 if pull > 0 else -1.0
    else:
        side = 1.0 if offset >= 0 else -1.0
    return (max(timing, position), side, max(timing if error > 0 else 0.0, position),
            timing if error < 0 else 0.0)


def mishit(target, apex, contact_z, miss, safe):
    """Push the target wide/long and flatten early hits; safe (Perfect/Good) stays in court."""
    amount, side, longer, low = miss
    x = target[0] + side * amount * C.SPRAY_SIDE
    y = target[1] + longer * C.SPRAY_LONG
    lowest = contact_z + C.APEX_MIN_ABOVE_CONTACT
    apex = lowest + (apex - lowest) * (1 - low)
    if safe:
        x = _clamp(x, -C.SAFE_SIDE, C.SAFE_SIDE)
        y = min(y, C.HALF_L - C.SAFE_DEPTH_MARGIN)
    else:
        wide = C.COURT_W / 2 + C.SPRAY_SIDE_LIMIT
        x = _clamp(x, -wide, wide)
        y = min(y, C.HALF_L + C.SPRAY_LONG_LIMIT)
    return (x, y), apex


def pace(accel_g):
    """Swing pace 0..1 from peak dynamic acceleration (g)."""
    return _clamp((accel_g - C.PACE_MIN_G) / (C.PACE_MAX_G - C.PACE_MIN_G), 0, 1)


def add_pace(target, apex, contact_z, amount):
    """A snappier swing lands deeper and flies flatter (faster). Mirrors Game::resolve."""
    lowest = contact_z + C.APEX_MIN_ABOVE_CONTACT
    return (target[0], target[1] + amount * C.PACE_DEPTH), lowest + (apex - lowest) * (1 - amount * C.PACE_FLATTEN)


def smash_depth(contact_y):
    """0 for a smash near the net, 1 from SMASH_NET_Y back: a smash from there goes into the net."""
    return _clamp((abs(contact_y) - C.SMASH_SAFE_Y) / (C.SMASH_NET_Y - C.SMASH_SAFE_Y), 0, 1)


def deep_smash(target, apex, contact, deep):
    """Aim a deep smash steeply down: apex toward the contact height, target just past the net."""
    return ((target[0], target[1] + (C.SMASH_NET_TARGET_Y - target[1]) * deep),
            apex + (contact[2] - apex) * deep)


def _solve(contact, target, apex, gravity, assist):
    """Solve the launch; while `assist`, raise the apex until the ball clears the net."""
    vel = solve_launch(contact, target, apex, gravity=gravity)
    while assist and not shot_will_clear(contact, vel, gravity=gravity) and apex < C.APEX_MAX:
        apex += C.STROKE_NET_MARGIN
        vel = solve_launch(contact, target, apex, gravity=gravity)
    return vel, target, apex


NO_MISS = (0.0, 1.0, 0.0, 0.0)


def player_shot(contact, yaw_deg, loft_deg, power, timing_error=0.0, stroke=None, serve=False, gravity=None,
                miss=NO_MISS, safe=True, volley=False, accel=0.0):
    """Return (velocity, target_xy, apex) for the player's shot toward Y > 0."""
    if stroke is not None:
        power = max(0.0, min(1.0, power))
        profile = 'forehand' if stroke == 'smash' and contact[2] < C.SMASH_MIN_HEIGHT else stroke
        if volley and stroke != 'dink':
            high = contact[2] >= C.SMASH_MIN_HEIGHT and (stroke == 'smash' or power >= C.VOLLEY_PUTAWAY_POWER)
            profile = 'smash' if high else 'volley'
        near, far, apex = C.STROKE_PROFILES[profile]
        timing_pull = -timing_error if stroke == 'backhand' else timing_error
        target = (C.STROKE_TARGET_PULL * contact[0] + timing_pull * C.STROKE_TIMING_PULL,
                  near + (far - near) * power)
        if serve:
            target = (target[0], max(C.KITCHEN + C.STROKE_NET_MARGIN, target[1]))
        apex = max(apex, contact[2] + C.APEX_MIN_ABOVE_CONTACT)
        if stroke != 'dink':
            target, apex = add_pace(target, apex, contact[2], pace(accel))
        target, apex = mishit(target, apex, contact[2], miss, safe)
        deep = smash_depth(contact[1]) if stroke == 'smash' else 0.0
        target, apex = deep_smash(target, apex, contact, deep)
        return _solve(contact, target, apex, gravity, (safe or miss[0] < C.SPRAY_NET_FROM) and deep == 0)
    yaw = max(-C.AIM_YAW_LIMIT, min(C.AIM_YAW_LIMIT, yaw_deg + timing_error * C.TIMING_PULL_DEG_PER_S))
    loft = max(-C.AIM_LOFT_LIMIT, min(C.AIM_LOFT_LIMIT, loft_deg))
    depth = C.DEPTH_MIN + power * (C.DEPTH_MAX - C.DEPTH_MIN)
    ty = depth
    tx = C.AIM_CENTER_PULL * contact[0] + yaw / C.AIM_SIDELINE_DEG * (C.COURT_W / 2)
    apex = C.APEX_BASE + C.SOFT_APEX_EXTRA * (1 - power) + C.APEX_PER_LOFT_DEG * loft
    apex = max(contact[2] + C.APEX_MIN_ABOVE_CONTACT, min(C.APEX_MAX, apex))
    if not safe:
        (tx, ty), apex = mishit((tx, ty), apex, contact[2], miss, False)
    return solve_launch(contact, (tx, ty), apex, gravity=gravity), (tx, ty), apex


def rescue_shot(contact, gravity=None, miss=NO_MISS, stroke=None):
    """Rescue return for a badly timed swing: a high, soft lob to the middle. Near the window
    edge the mis-hit can still send it long, wide or into the net, as can a deep smash."""
    apex = max(C.RESCUE_APEX, contact[2] + C.APEX_MIN_ABOVE_CONTACT)
    target, apex = mishit((0.0, C.RESCUE_TARGET_Y), apex, contact[2], miss, False)
    deep = smash_depth(contact[1]) if stroke == 'smash' else 0.0
    target, apex = deep_smash(target, apex, contact, deep)
    return _solve(contact, target, apex, gravity, miss[0] < C.SPRAY_NET_FROM and deep == 0)


def shot_will_clear(p0, vel, gravity=None):
    crossing = height_at_net(p0, vel, gravity=gravity)
    return crossing is not None and crossing[0] - C.BALL_R - C.NET_CLEAR_MARGIN > net_height(crossing[1])


def ai_shot(contact, rng, serve=False, gravity=None, at_net=False, opponent_at_net=False):
    """Opponent shot toward the player (Y < 0): random but mostly safe. With anyone at the
    net it dinks into the player's kitchen or drives flat at the feet. Mirrors Game::ai_shot."""
    if rng.random() < C.AI_OUT_CHANCE and not serve:
        target = (rng.choice((-1, 1)) * rng.uniform(2.6, 3.4), rng.uniform(-7.4, -4.0))
        apex = rng.uniform(1.6, 2.6)
    elif not serve and opponent_at_net and rng.random() < C.AI_DINK_CHANCE:
        target = (rng.uniform(-2.2, 2.2), rng.uniform(-C.KITCHEN + .3, -.6))
        apex = max(contact[2] + C.APEX_MIN_ABOVE_CONTACT, rng.uniform(1.1, 1.4))
    elif not serve and (at_net or opponent_at_net):
        target = (rng.uniform(-C.AI_TARGET_X, C.AI_TARGET_X), rng.uniform(-5.0, -2.5))
        apex = max(contact[2] + C.APEX_MIN_ABOVE_CONTACT, rng.uniform(1.2, 1.6))
    else:
        y_min = -C.HALF_L + 0.6
        y_max = -C.KITCHEN - 0.6 if serve else -3.0
        target = (rng.uniform(-C.AI_TARGET_X, C.AI_TARGET_X), rng.uniform(y_min, y_max))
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
