"""Ball flight: gravity, bounce, net. Court frame (X right, Y to the opponent, Z up)."""
from collections import deque

from .. import config as C


def net_height(x):
    """Net sags from 36 in at the posts to 34 in at the centre."""
    frac = min(1.0, abs(x) / (C.COURT_W / 2))
    return C.NET_H_CENTER + (C.NET_H_SIDE - C.NET_H_CENTER) * frac


def side_of(y):
    return "player" if y < 0 else "ai"


def in_court(x, y):
    return abs(x) <= C.COURT_W / 2 + C.BALL_R and abs(y) <= C.HALF_L + C.BALL_R


class Ball:
    def __init__(self, pos, vel=(0.0, 0.0, 0.0), gravity=None):
        self.gravity = C.G if gravity is None else gravity
        self.pos = tuple(pos)
        self.vel = tuple(vel)
        self.rolling = False
        self.trail = deque(maxlen=14)

    def copy(self):
        ball = Ball(self.pos, self.vel, gravity=self.gravity)
        ball.rolling = self.rolling
        return ball

    def step(self, dt):
        """Advance one step; return a list of events: ("net", x, z) or ("bounce", x, y)."""
        events = []
        x, y, z = self.pos
        vx, vy, vz = self.vel
        if not self.rolling:
            vz -= self.gravity * dt
        nx, ny, nz = x + vx * dt, y + vy * dt, z + vz * dt
        if (y < 0) != (ny < 0) and abs(x) < C.NET_POST_X:
            f = abs(y) / max(1e-9, abs(ny - y))
            cz = z + (nz - z) * f
            cx = x + (nx - x) * f
            if cz - C.BALL_R < net_height(cx):
                events.append(("net", cx, cz))
                sign = -1 if y < 0 else 1
                nx, ny, nz = cx, sign * (C.BALL_R + 0.01), cz
                vx, vy, vz = vx * 0.3, -vy * 0.15, min(vz, 0.0)
        if nz < C.BALL_R and vz < 0:
            nz = C.BALL_R
            events.append(("bounce", nx, ny))
            vz = -vz * C.RESTITUTION
            vx *= C.BOUNCE_FRICTION
            vy *= C.BOUNCE_FRICTION
            if vz < 0.4:
                vz = 0.0
                self.rolling = True
        if self.rolling:
            vx *= 0.995
            vy *= 0.995
        self.pos = (nx, ny, nz)
        self.vel = (vx, vy, vz)
        return events


def plan_contact(ball, side, drop_serve=False, horizon=None, volley=False):
    """Predict when the receiver on `side` should hit: after the first bounce on that side,
    when the ball comes down through CONTACT_Z (or at a lower apex, or at the reach limit).

    With `volley` (the side stands at the net and the two-bounce rule is met), a ball that
    passes the kitchen-line plane NET_Y between VOLLEY_MIN_Z and VOLLEY_MAX_Z and would land
    in is met in the air there instead. Mirrors plan_contact in firmware/sdk/game.cpp.

    Returns (seconds_from_now, (x, y, z), bounce_xy) with bounce_xy None for a volley, or None
    if the ball never gets there in play (net, lands on the other side, or out of bounds)."""
    horizon = C.CONTACT_PREDICTION_S if horizon is None else horizon
    sim = ball.copy()
    t = 0.0
    bounce = None
    air = None
    latest_ideal = float("inf")
    dt = C.PHYSICS_DT
    sign = -1 if side == "player" else 1
    while t < horizon:
        prev = sim.pos
        events = sim.step(dt)
        t += dt
        for kind, a, b in events:
            if kind == "net":
                return None
            if kind == "bounce":
                if bounce is not None:
                    return t, prev, bounce            # second bounce: contact must be before
                if side_of(b) != side and not drop_serve:
                    return None
                if not in_court(a, b):
                    return None
                if air is not None:
                    return air                        # the volley ball would have landed in
                bounce = (a, b)
                if side == "player":
                    airborne = 2 * sim.vel[2] / sim.gravity
                    latest_ideal = t + max(dt, airborne - C.HIT_LATE - C.HIT_DECISION_GRACE)
        x, y, z = sim.pos
        if volley and bounce is None and air is None and sign * y >= C.NET_Y:
            if C.VOLLEY_MIN_Z <= z <= C.VOLLEY_MAX_Z:
                air = (t, sim.pos, None)
            else:
                volley = False                        # lob over or too low: play it after the bounce
        if bounce is None:
            continue
        if t >= latest_ideal or (sim.vel[2] <= 0 and z <= C.CONTACT_Z):      # coming down, or a low apex
            return t, sim.pos, bounce
        if sign * y > abs(C.CONTACT_MAX_Y):
            return t, sim.pos, bounce
    return None


def landing_y(ball):
    """Y of the first landing, ignoring the net (who followed a short shot in)."""
    x, y, z = ball.pos
    vx, vy, vz = ball.vel
    time = (vz + (vz*vz + 2*ball.gravity*max(0.0, z-C.BALL_R))**0.5)/ball.gravity
    return y + vy*time


def landing_x(ball):
    """X of the first landing, ignoring the net (which half of a 2v2 side receives)."""
    x, y, z = ball.pos
    vx, vy, vz = ball.vel
    time = (vz + (vz*vz + 2*ball.gravity*max(0.0, z-C.BALL_R))**0.5)/ball.gravity
    return x + vx*time


def plan_player_tracking(ball):
    """Movement-only landing projection; never grants a legal contact."""
    x, y, z = ball.pos
    vx, vy, vz = ball.vel
    if vy >= 0 or ball.gravity <= 0:
        return None
    time = (vz + (vz*vz + 2*ball.gravity*max(0, z-C.BALL_R))**0.5)/ball.gravity
    landing_y = y + vy*time
    if time <= 0 or time > C.CONTACT_PREDICTION_S or landing_y >= 0:
        return None
    return (max(-C.COURT_W/2, min(C.COURT_W/2, x+vx*time)),
            max(-abs(C.CONTACT_MAX_Y), min(-C.KITCHEN, landing_y)), C.CONTACT_Z)
