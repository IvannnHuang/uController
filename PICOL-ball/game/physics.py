"""Pickleball flight, bounce, net and wall physics, plus feeds and shot launches.

World frame: x right, y forward (toward the net/wall), z up, metres and seconds.
The player's baseline is y = 0. Fixed-step integration (STEP) makes planning
and live play identical, so a planned strike point is exactly where the ball goes.
"""
import math
import random
from dataclasses import dataclass, field

G = 9.81
STEP = 1/240
BALL_R = .037
DRAG = .035            # quadratic drag per metre (perforated ball, high drag)
RESTITUTION = .72
FRICTION = .82
COURT_HALF_W = 3.05
COURT_L = 13.41
NET_Y = COURT_L/2
NET_H = .86
KITCHEN = 2.13
WALL_Y = 6.0
WALL_LINE = .91
WALL_H = 3.5
WALL_HALF_W = 3.6
MACHINE = (0., 13.0, 1.0)

# kind: (landing depth y on the far court, flight seconds, spin accel m/s^2 downward,
#        target height on the practice wall)
SHOT_PARAMS = {
    "drive":   (11.6, .80, 0., 1.30),
    "topspin": (11.9, .85, 7., 1.20),
    "slice":   (10.8, 1.05, -3., 1.45),
    "lob":     (12.7, 2.10, 0., 2.80),
    "smash":   (9.8, .45, 4., 1.00),
    "dink":    (7.7, 1.10, 0., 1.05),
}


def shot_kind(label):
    label = label.lower()
    for kind in SHOT_PARAMS:
        if kind in label:
            return kind
    return "drive"


@dataclass
class Ball:
    pos: list
    vel: list
    spin: float = 0.          # extra downward acceleration (topspin +, slice -)
    t: float = 0.
    bounces: list = field(default_factory=list)   # (x, y, t)
    in_net: bool = False
    wall_hit: tuple = None    # (x, z, t)

    def copy(self):
        return Ball(list(self.pos), list(self.vel), self.spin, self.t, list(self.bounces),
                    self.in_net, self.wall_hit)


def step(ball, net=True, wall=False):
    """Advance one fixed STEP. Returns a list of event names ('bounce', 'net', 'wall')."""
    events = []
    vx, vy, vz = ball.vel
    speed = math.sqrt(vx*vx+vy*vy+vz*vz)
    ax, ay, az = -DRAG*speed*vx, -DRAG*speed*vy, -G-ball.spin-DRAG*speed*vz
    if ball.pos[2] < .3:
        az += ball.spin  # spin acts in flight, not while rolling
    ball.vel = [vx+ax*STEP, vy+ay*STEP, vz+az*STEP]
    prev = list(ball.pos)
    ball.pos = [p+v*STEP for p, v in zip(ball.pos, ball.vel)]
    ball.t += STEP
    if net and not ball.in_net and (prev[1]-NET_Y)*(ball.pos[1]-NET_Y) < 0:
        f = (NET_Y-prev[1])/(ball.pos[1]-prev[1])
        z = prev[2]+f*(ball.pos[2]-prev[2])
        x = prev[0]+f*(ball.pos[0]-prev[0])
        if z < NET_H+BALL_R and abs(x) < COURT_HALF_W+.3:
            ball.in_net = True
            ball.pos[1] = NET_Y+math.copysign(.06, prev[1]-NET_Y)
            ball.vel = [.1*ball.vel[0], -.15*ball.vel[1], min(ball.vel[2], 0.)]
            events.append("net")
    if wall and ball.wall_hit is None and prev[1] < WALL_Y <= ball.pos[1]:
        f = (WALL_Y-prev[1])/(ball.pos[1]-prev[1])
        ball.wall_hit = (prev[0]+f*(ball.pos[0]-prev[0]), prev[2]+f*(ball.pos[2]-prev[2]), ball.t)
        ball.pos[1] = WALL_Y-.01
        ball.vel = [.9*ball.vel[0], -.78*ball.vel[1], .9*ball.vel[2]]
        ball.spin *= .3
        events.append("wall")
    if ball.pos[2] < BALL_R and ball.vel[2] < 0:
        ball.pos[2] = BALL_R
        ball.vel = [FRICTION*ball.vel[0], FRICTION*ball.vel[1], -RESTITUTION*ball.vel[2]]
        ball.spin *= .4
        if ball.vel[2] > .3:
            ball.bounces.append((ball.pos[0], ball.pos[1], ball.t))
            events.append("bounce")
        else:
            ball.vel[2] = 0.
    return events


def first_bounce(ball, net=True, wall=False, max_t=6.):
    """Simulate a copy until it bounces; returns (x, y) or None."""
    b = ball.copy()
    start = len(b.bounces)
    while b.t-ball.t < max_t:
        step(b, net, wall)
        if len(b.bounces) > start:
            return b.bounces[start][:2]
    return None


def aim(start, target_xy, flight_s, spin=0., net=True):
    """Launch from start so the first bounce lands at target_xy (shooting method with drag)."""
    dx, dy = target_xy[0]-start[0], target_xy[1]-start[1]
    vz = (BALL_R-start[2]+.5*(G+spin)*flight_s**2)/flight_s
    vel = [dx/flight_s, dy/flight_s, vz]
    for _ in range(8):
        landed = first_bounce(Ball(list(start), list(vel), spin), net=False)
        if landed is None:
            break
        ex, ey = target_xy[0]-landed[0], target_xy[1]-landed[1]
        if math.hypot(ex, ey) < .02:
            break
        vel[0] += ex/flight_s
        vel[1] += ey/flight_s
    return Ball(list(start), vel, spin)


@dataclass
class StrikePlan:
    t: float          # ball time at the strike
    pos: tuple
    overhead: bool


def plan_strike(ball, net=True, wall=False, max_t=5.):
    """Where and when the auto-moving player meets an incoming ball, or None if unreachable."""
    b = ball.copy()
    start_bounces = len(b.bounces)
    apex_before = b.pos[2]
    post_apex = None
    while b.t-ball.t < max_t:
        prev_vz = b.vel[2]
        step(b, net, wall)
        if b.in_net and not ball.in_net:
            return None
        bounced = len(b.bounces) > start_bounces
        if not bounced:
            apex_before = max(apex_before, b.pos[2])
            # High balls are taken overhead before the bounce (smash chance).
            if apex_before > 3.2 and b.vel[2] < 0 and b.pos[2] <= 2.4 and b.vel[1] < 0:
                return StrikePlan(b.t, tuple(b.pos), True)
            continue
        if len(b.bounces) > start_bounces+1:
            return None  # second bounce: not playable
        if post_apex is None and prev_vz > 0 >= b.vel[2]:
            post_apex = b.t
        if post_apex is not None and b.t >= post_apex+.10:
            break
        if b.pos[1] < -1.5:
            break
    else:
        return None
    if b.vel[1] > 0 or abs(b.pos[0]) > COURT_HALF_W+1.5 or b.pos[1] > (NET_Y if net else WALL_Y)-.3:
        return None
    return StrikePlan(b.t, tuple(b.pos), False)


def feed(kind, rng=random):
    """Ball-machine feed toward the player: 'normal', 'lob' (smash chance) or 'short' (dink)."""
    if kind == "lob":
        target, flight = (rng.uniform(-1.8, 1.8), rng.uniform(.8, 1.6)), rng.uniform(2.1, 2.4)
    elif kind == "short":
        target, flight = (rng.uniform(-1.8, 1.8), rng.uniform(5.0, 5.9)), rng.uniform(1.3, 1.5)
    else:
        target, flight = (rng.uniform(-2.2, 2.2), rng.uniform(1.6, 3.2)), rng.uniform(1.15, 1.4)
    while True:
        ball = aim(MACHINE, target, flight)
        if clears_net(ball):
            return ball
        flight += .08


def clears_net(ball):
    b = ball.copy()
    while b.t-ball.t < 6:
        step(b, net=True)
        if b.in_net:
            return False
        if b.bounces or abs(b.pos[1]-NET_Y) > .5 and (b.pos[1]-NET_Y)*b.vel[1] > 0:
            return True
    return True


def wall_serve(rng=random):
    start = (rng.uniform(-1.5, 1.5), WALL_Y-.05, rng.uniform(1.2, 1.7))
    return aim(start, (rng.uniform(-1.8, 1.8), rng.uniform(1.8, 3.0)), rng.uniform(.8, 1.0), net=False)


def power(speed_dps):
    return max(0., min(1., (speed_dps-200)/800))


def aim_wall(start, target, flight_s, spin=0.):
    """Launch so the ball reaches the wall plane at target (x, WALL_Y, z)."""
    dx, dy, dz = (t-s0 for t, s0 in zip(target, start))
    vel = [dx/flight_s, dy/flight_s, (dz+.5*(G+spin)*flight_s**2)/flight_s]
    for _ in range(8):
        b = Ball(list(start), list(vel), spin)
        while b.wall_hit is None and b.t < 4 and b.pos[2] > BALL_R+.001:
            step(b, net=False, wall=True)
        if b.wall_hit is None:
            vel[2] += 1.
            continue
        ex, ez = target[0]-b.wall_hit[0], target[2]-b.wall_hit[1]
        if math.hypot(ex, ez) < .02:
            break
        vel[0] += ex/flight_s
        vel[2] += ez/flight_s
    return Ball(list(start), vel, spin)


def launch(strike_pos, label, speed_dps, timing_dt, forehand=True, wall=False, rng=random):
    """Ball leaving the paddle.

    Each shot aims at its intended depth (or wall height). The swing changes it:
    timing aims left/right (early pulls cross-court), power adds depth, and a
    mistimed swing (EARLY/LATE) mishits by a random amount.
    """
    kind = shot_kind(label)
    depth, flight, spin, wall_z = SHOT_PARAMS[kind]
    p = power(speed_dps)
    azimuth = max(-35., min(35., timing_dt/.15*20*(1 if forehand else -1)))
    mishit = abs(timing_dt) >= .15
    if wall:
        reach = WALL_Y-strike_pos[1]
        x = strike_pos[0]+math.tan(math.radians(azimuth))*reach
        z = wall_z+(p-.5)*.5+(rng.uniform(-.7, .4) if mishit else 0.)
        return aim_wall(strike_pos, (x, WALL_Y, z), max(.25, flight*reach/(COURT_L-strike_pos[1])*1.3), spin)
    if kind != "dink":
        depth += (p-.5)*1.6
    if mishit:
        depth += rng.uniform(-4.5, 1.5)
    reach = depth-strike_pos[1]
    x = strike_pos[0]+math.tan(math.radians(azimuth))*reach
    flight *= max(.6, reach/10.)
    ball = aim(strike_pos, (x, depth), flight, spin)
    if not mishit:
        # A well-timed swing always clears the net: loft it a little more if needed.
        while not clears_net(ball) and flight < 3:
            flight += .06
            ball = aim(strike_pos, (x, depth), flight, spin)
    return ball


def timing_label(dt):
    a = abs(dt)
    if a < .06:
        return "PERFECT"
    if a < .15:
        return "GOOD"
    return "EARLY" if dt < 0 else "LATE"


# Net-mode target zones on the far court: name -> (x0, x1, y0, y1)
TARGETS = {
    "Deep left": (-COURT_HALF_W, 0., COURT_L-2.5, COURT_L),
    "Deep right": (0., COURT_HALF_W, COURT_L-2.5, COURT_L),
    "Kitchen left": (-COURT_HALF_W, 0., NET_Y, NET_Y+KITCHEN),
    "Kitchen right": (0., COURT_HALF_W, NET_Y, NET_Y+KITCHEN),
    "Middle": (-1.5, 1.5, NET_Y+KITCHEN+1., COURT_L-3.),
}


def in_zone(xy, zone):
    x0, x1, y0, y1 = zone
    return x0 <= xy[0] <= x1 and y0 <= xy[1] <= y1


def judge_net_shot(ball):
    """Final result of a hit in net mode: ('NET'|'OUT'|'IN', landing xy or None)."""
    b = ball.copy()
    while b.t-ball.t < 8:
        step(b, net=True)
        if b.in_net:
            return "NET", None
        if b.bounces:
            x, y, _ = b.bounces[0]
            if y < NET_Y:
                return "NET", (x, y)
            inside = abs(x) <= COURT_HALF_W and y <= COURT_L
            return ("IN" if inside else "OUT"), (x, y)
        if b.pos[1] > COURT_L+6:
            return "OUT", None
    return "OUT", None
