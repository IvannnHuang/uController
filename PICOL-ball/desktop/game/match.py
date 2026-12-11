"""Rally rules, scoring, the auto-aligned player paddle and the opponent AI.

Simplified pickleball: player serves with a brief assisted drop serve, serves must land beyond
the kitchen, rally scoring to 11 (win by 2), serve changes every two points. The serve and the
return must bounce; after that a side at the kitchen line volleys balls above the net
(plan M1-P2-out-shots-net-play). `now` is one clock shared with the swing times.

Team mode (two near players vs two CPUs) and the two-ball option mirror Game in
firmware/sdk/game.cpp (plan M1-P2-doubles-two-balls): the plain attributes hold the active ball,
near player and CPU; _use_flight/_use_seat/_use_cpu exchange them with the spare, so the one-ball
code is unchanged. Outside update() they hold ball 0, seat 0 and CPU 0.
"""
import math
import random
from dataclasses import replace

from .. import config as C
from ..paddle import Swing, aim_vectors, paddle_face_center, paddle_anchor, blend_pose
from ..fusion import cross, dot
from .physics import Ball, in_court, landing_x, landing_y, plan_contact, plan_player_tracking, side_of
from .shots import ai_shot, player_shot, rescue_shot, spray


def _toward(value, goal, step):
    return goal if abs(goal - value) <= step else value + math.copysign(step, goal - value)


# Per-ball, per-near-player and per-CPU attributes (C++ Flight, Seat, Cpu).
_FLIGHT = ("ball", "hitter", "receiver", "bounced", "is_serve", "contact", "contact_volley",
           "tracking_target", "ai_will_miss", "_pending_swing", "_swing_buffer", "_blending", "shots",
           "_launched", "flight_speed_scale", "done", "won", "ball_seat", "ball_cpu", "waiting_serve")
_SEAT = ("paddle_pos", "display_pose", "live_pose", "_blend_start_pose", "_stroke_started",
         "_stroke_contact", "_gesture_animation", "stroke", "contact_flash")


def _new_flight():
    return {"ball": None, "hitter": None, "receiver": None, "bounced": 0, "is_serve": True,
            "contact": None, "contact_volley": False, "tracking_target": None, "ai_will_miss": False,
            "_pending_swing": None, "_swing_buffer": [], "_blending": False, "shots": 0,
            "_launched": 0.0, "flight_speed_scale": C.BALL_SPEED_SCALE, "done": False, "won": None,
            "ball_seat": 0, "ball_cpu": 0, "waiting_serve": False}


def _opposite(v):
    """The same point or velocity seen from the other end of the court (Game opposite_view)."""
    return (-v[0], -v[1], v[2])


def _new_seat(x=0.0):
    pose = aim_vectors(0, 0)
    return {"paddle_pos": [x, C.PLAYER_Y, C.CONTACT_Z], "display_pose": pose, "live_pose": None,
            "_blend_start_pose": pose, "_stroke_started": None, "_stroke_contact": None,
            "_gesture_animation": False, "stroke": "forehand", "contact_flash": 0.0, "net": False}


def _new_cpu(x=0.0):
    return {"ai_pos": [x, C.AI_Y], "net": False}


class Match:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.team = False               # two near players vs two CPUs
        self.versus = False             # paddle vs paddle; only its two-ball form is simulated here
        self.balls = 1
        self.flight = self.seat = self.cpu = 0
        self._spare = _new_flight()
        self._other_seat = _new_seat()
        self._other_cpu = _new_cpu()
        self.done = False               # this ball is dead (two-ball points)
        self.won = None
        self.ball_seat = self.ball_cpu = 0
        self.second_at = None           # when the CPU puts the second ball in play
        self.served_at = None           # two-ball versus: the first serve of the point
        self.score = {"player": 0, "ai": 0}
        self.best_rally = 0
        self.hits = 0
        self.perfects = 0
        self.paddle_pos = [0.0, C.PLAYER_Y, C.CONTACT_Z]
        self.ai_pos = [0.0, C.AI_Y]
        self.feedback = None            # (text, kind, until)
        self.last_shot = None           # (target_xy, apex, speed) for the HUD
        self.contact_flash = 0.0
        self.paused = False
        self.user_paused = False
        self.impact_pose = aim_vectors(0, 0)
        self.impact_position = None
        self.last_power = 0.0
        self.stroke = "forehand"
        self._stroke_started = None
        self._stroke_contact = None
        self._gesture_animation = False
        self.display_pose = aim_vectors(0, 0)
        self.live_pose = None
        self._blend_start_pose = self.display_pose
        self._pending_swing = None
        self._swing_buffer = []
        self._blending = False
        self._new_point("ai", now=0.0)
        self.state = "ready"

    # ---- modes and the active ball / player / CPU ----
    def _use_flight(self, index):
        if index == self.flight:
            return
        self.flight = index
        for name in _FLIGHT:
            value = getattr(self, name)
            setattr(self, name, self._spare[name])
            self._spare[name] = value

    def _use_seat(self, index):
        if index == self.seat:
            return
        self.seat = index
        other = self._other_seat
        for name in _SEAT:
            value = getattr(self, name)
            setattr(self, name, other[name])
            other[name] = value
        self.at_net["player"], other["net"] = other["net"], self.at_net["player"]

    def _use_cpu(self, index):
        if index == self.cpu:
            return
        self.cpu = index
        other = self._other_cpu
        self.ai_pos, other["ai_pos"] = other["ai_pos"], self.ai_pos
        self.at_net["ai"], other["net"] = other["net"], self.at_net["ai"]

    def _activate(self, index):
        self._use_flight(index)
        self._use_seat(self.ball_seat)
        self._use_cpu(self.ball_cpu)

    def _rest(self):
        self._use_flight(0)
        self._use_seat(0)
        self._use_cpu(0)

    @property
    def flights(self):
        return 2 if self.balls == 2 else 1

    @property
    def versus2(self):
        """Two balls in player vs player (plan M1-P2-versus-two-balls): seat 1 is P2, and each ball
        is simulated in the frame of the player it flies to (ball_seat), so P2 hits like P1. The court
        never turns (the Pico snapshot converts to P1's frame). One-ball versus is native only."""
        return self.versus and self.balls == 2

    @property
    def seats(self):
        return 2 if self.team or self.versus2 else 1

    def home_x(self, index):
        return (C.TEAM_HOME_X if index else -C.TEAM_HOME_X) if self.team else 0.0

    @property
    def serve_seat(self):
        """Teams alternate every two points; teammates take turns when their team regains the serve."""
        return ((self.score["player"] + self.score["ai"]) // 4) % 2 if self.team else 0

    def set_mode(self, team, balls, versus=False):
        """Mirrors Game::set_mode (with Game::versus); call between points (the menu)."""
        self._rest()
        self.versus = bool(versus)
        self.team = bool(team) and not self.versus
        self.balls = 2 if balls == 2 else 1
        self._spare = _new_flight()
        self._other_seat = _new_seat(self.home_x(1))
        self._other_cpu = _new_cpu(self.home_x(1))
        self.paddle_pos[0] = self.home_x(0)
        self.ai_pos[0] = self.home_x(0)

    def set_live(self, index, pose):
        if index == self.seat:
            self.live_pose = pose
        else:
            self._other_seat["live_pose"] = pose

    def seat_view(self, index):
        """Read-only view of a near player for the renderer: paddle_pos, display_pose, stroke, ..."""
        if index == self.seat:
            view = {name: getattr(self, name) for name in _SEAT}
            view["net"] = self.at_net["player"]
            return view
        return dict(self._other_seat)

    def cpu_pos(self, index):
        return self.ai_pos if index == self.cpu else self._other_cpu["ai_pos"]

    def flight_view(self, index):
        """(ball, receiver, contact, seat) of a ball for the renderer; ball is None when not in play."""
        if index == self.flight:
            return self.ball, self.receiver, self.contact, self.ball_seat
        spare = self._spare
        return spare["ball"], spare["receiver"], spare["contact"], spare["ball_seat"]

    def contacts_for(self, seat):
        """Planned contacts of the balls coming to a near player, earliest first."""
        found = []
        for index in range(self.flights):
            ball, receiver, contact, ball_seat = self.flight_view(index)
            if ball is not None and receiver == "player" and contact is not None and ball_seat == seat:
                found.append(contact)
        return sorted(found, key=lambda contact: contact[0])

    # ---- helpers ----
    @property
    def server(self):
        total = self.score["player"] + self.score["ai"]
        return "player" if (total // 2) % 2 == 0 else "ai"

    @property
    def rally_intensity(self):
        return max(0.0, min(1.0, (self.rally_seconds-C.RALLY_WARMUP_S) /
                            (C.RALLY_MAX_DIFFICULTY_S-C.RALLY_WARMUP_S)))

    @property
    def speed_scale(self):
        return C.BALL_SPEED_SCALE + self.rally_intensity * (C.RALLY_SPEED_MAX-C.BALL_SPEED_SCALE)

    @property
    def shot_gravity(self):
        return C.G * (self.speed_scale/C.BALL_SPEED_SCALE)**2

    @property
    def cpu_miss_chance(self):
        progress = (self.rally_seconds - C.RALLY_WARMUP_S) / (C.AI_MISS_CAP_S - C.RALLY_WARMUP_S)
        return C.AI_MISS_BASE + max(0.0, min(1.0, progress)) * (C.AI_MISS_MAX - C.AI_MISS_BASE)

    def say(self, text, kind, now, seconds=1.4):
        self.feedback = (text, kind, now + seconds)

    def _new_point(self, server, now):
        self.state = "serve"
        self.timer = now + C.SERVE_DELAY
        self.rally = 0
        self.rally_seconds = 0.0
        self.second_at = self.served_at = None
        for f in reversed(range(self.flights)):
            self._use_flight(f)
            self.waiting_serve = False
            self.ball = None
            self.hitter = None
            self.receiver = None
            self.bounced = 0
            self.is_serve = True
            self.flight_speed_scale = C.BALL_SPEED_SCALE
            self._pending_swing = None
            self._swing_buffer = []
            self._blending = False
            self.tracking_target = None
            self.contact = None             # (ideal time, position) for the receiver
            self.contact_volley = False     # the planned contact is in the air at the kitchen line
            self.shots = 0                  # shots this point; the serve is shot 1
            self._launched = 0.0
            self.ai_will_miss = False
            self.done = False
            self.won = None
            self.ball_seat = self.ball_cpu = 0
        if not hasattr(self, "at_net"):
            self.at_net = {"player": False, "ai": False}
        for i in reversed(range(self.seats)):
            self._use_seat(i)
            self._stroke_contact = None
            self.at_net["player"] = False
        for i in reversed(range(self.seats)):
            self._use_cpu(i)
            self.at_net["ai"] = False
        self._serve_by = server

    def start(self, now):
        if self.state in ("ready", "over"):
            if self.state == "over":
                self.score = {"player": 0, "ai": 0}
            self._new_point(self.server, now)
            if self.server == "player":
                self._serve(now)

    def window_open(self, now):
        if (self.state != "rally" or self.receiver != "player" or self.contact is None
                or self.bounced < self._contact_bounces):
            return False
        t = self.contact[0]
        return t - C.HIT_EARLY <= now <= t + C.HIT_LATE

    # ---- point flow ----
    def _end_point(self, winner, text, now):
        if self.state != "rally":
            return
        self.score[winner] += 1
        self.best_rally = max(self.best_rally, self.rally)
        self.say(text, "good" if winner == "player" else "bad", now, C.POINT_PAUSE)
        self.tracking_target = None
        self.state = "point"
        self.timer = now + C.POINT_PAUSE
        self.contact = None
        self._pending_swing = None

    def _finish(self, winner, text, now):
        """A dead ball. With one ball it ends the point; with two, the point waits for both balls and
        only a team that won both scores (a split is a tie, replayed). Mirrors Game::finish."""
        if self.balls < 2:
            self._end_point(winner, text, now)
            return
        if self.state != "rally" or self.done or winner is None:
            return
        if self.versus2 and self.ball_seat == 1:    # P2's frame: report the winner as P1 or P2
            winner = "ai" if winner == "player" else "player"
        self.done = True
        self.won = winner
        self.ball = None
        self.contact = None
        self.tracking_target = None
        self._pending_swing = None
        self._swing_buffer = []
        self.say(text, "good" if winner == "player" else "bad", now)
        self._settle(now)

    def _settle(self, now):
        if not self.done or not self._spare["done"] or self.state != "rally":
            return
        if self.won == self._spare["won"]:
            if self.versus:
                text = "P1 TAKES BOTH" if self.won == "player" else "P2 TAKES BOTH"
            else:
                text = "BOTH BALLS!" if self.won == "player" else "CPU TAKES BOTH"
            self._end_point(self.won, text, now)
            return
        self.best_rally = max(self.best_rally, self.rally)
        self.say("TIE", "warn", now, C.POINT_PAUSE)
        self.state = "point"
        self.timer = now + C.POINT_PAUSE

    def _second_ball(self, now):
        """The CPU puts the second ball in play, deep and safe like a serve (shot 1 of its ball)."""
        self.second_at = None
        self._use_flight(1)
        c = 1 if self.team else 0
        self._use_cpu(c)
        for name, value in _new_flight().items():
            setattr(self, name, value)
        self.is_serve = False
        self.ball_cpu = c
        pos = (self.ai_pos[0], self.ai_pos[1], 0.8)
        gravity = self.shot_gravity
        vel, _, _ = ai_shot(pos, self.rng, serve=True, gravity=gravity)
        self._launch("ai", pos, vel, now, gravity=gravity)
        self._rest()

    @property
    def _contact_bounces(self):
        return 0 if self.contact_volley else 1

    def _launch(self, hitter, pos, vel, now, gravity=None):
        """Mirrors Game::launch: who moves to the net, then the receiver's contact plan."""
        gravity = self.shot_gravity if gravity is None else gravity
        if self.versus2 and hitter == "player":     # the ball flies on in the other player's frame
            land = landing_y(Ball(pos, vel, gravity=gravity))
            if side_of(land) == "ai" and abs(land) <= C.NET_ZONE_Y:
                self.at_net["player"] = True            # the hitter follows a short ball in
            self.ball_seat ^= 1
            self._use_seat(self.ball_seat)
            pos, vel, hitter = _opposite(pos), _opposite(vel), "ai"
        self.ball = Ball(pos, vel, gravity=gravity)
        self.flight_speed_scale = C.BALL_SPEED_SCALE * math.sqrt(gravity/C.G)
        self.hitter = hitter
        self.receiver = "ai" if hitter == "player" else "player"
        self.bounced = 0
        self.waiting_serve = False
        self._pending_swing = None
        self._swing_buffer = []
        self._blending = False
        self.shots += 1
        self._launched = now
        if self.balls == 2 and self.flight == 0 and self.shots == 1 and not self.versus:
            self.second_at = now + C.BALL2_DELAY
        if self.versus2 and self.served_at is None:
            self.served_at = now
        land = landing_y(self.ball)
        short = side_of(land) == self.receiver and abs(land) <= C.NET_ZONE_Y
        if short:                                       # a short ball draws both sides in
            self.at_net[hitter] = True
        if self.team:       # the player or CPU covering the half where the ball lands receives it
            half = 0 if landing_x(self.ball) < 0 else 1
            if self.receiver == "player":
                self._use_seat(half)
                self.ball_seat = half
            else:
                self._use_cpu(half)
                self.ball_cpu = half
        if short:
            self.at_net[self.receiver] = True
        volley = self.at_net[self.receiver] and self.shots >= C.VOLLEY_FROM_SHOT
        plan = plan_contact(self.ball, self.receiver, volley=volley)
        self.contact = None if plan is None else (now + plan[0], plan[1])
        self.contact_volley = plan is not None and plan[2] is None
        if plan is not None and not short and not self.contact_volley:
            self.at_net[self.receiver] = abs(plan[1][1]) <= C.NET_ZONE_Y   # deep contact: back
        self.tracking_target = (plan_player_tracking(self.ball)
                                if self.receiver == "player" and self.contact is None else None)
        if self.receiver == "ai" and self.contact is not None:
            speed = math.hypot(vel[0], vel[1])
            fast = self.contact_volley and speed > C.AI_VOLLEY_FAST
            relative = speed * math.sqrt(C.G / gravity)          # pace, not the rally speed-up
            pace_miss = C.AI_PACE_MISS * max(0.0, min(1.0, (relative - C.AI_PACE_FROM) / (C.AI_PACE_TO - C.AI_PACE_FROM)))
            self.ai_will_miss = self.rng.random() < (self.cpu_miss_chance + (C.AI_VOLLEY_MISS if fast else 0)
                                                     + pace_miss)

    def _serve(self, now):
        self.rally = 0
        self.is_serve = True
        self.state = "rally"
        if self.versus2:            # both players wait to serve their own ball, each in their own frame
            for f in (1, 0):
                self._use_flight(f)
                self._use_seat(f)
                self._drop_serve(now, seat=f)
            return
        if self._serve_by == "ai":
            if self.team:
                self.ball_cpu = self.serve_seat
                self._use_cpu(self.ball_cpu)
                x = self.home_x(self.ball_cpu)
            else:
                x = self.rng.choice((-1.5, 1.5))
            pos = (x, C.HALF_L - 0.2, 0.8)
            self.ai_pos = [x, C.HALF_L - 0.2]
            gravity = self.shot_gravity
            vel, _, _ = ai_shot(pos, self.rng, serve=True, gravity=gravity)
            self._launch("ai", pos, vel, now, gravity=gravity)
        else:
            self._drop_serve(now)

    def _drop_serve(self, now, seat=None):
        """Assisted player serve waits indefinitely for a recognized forehand or backhand."""
        self.state = "serve_wait"
        self.waiting_serve = True
        self.hitter = None
        self.receiver = "player"
        self.bounced = 0
        self.contact_volley = False
        self.ball_seat = self.serve_seat if seat is None else seat
        self._use_seat(self.ball_seat)
        x = self.home_x(self.ball_seat)
        self.ball = Ball((x, C.PLAYER_Y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT))
        normal, head = aim_vectors(0,0)
        center = tuple(p-(C.BALL_R+C.PADDLE_DRAW_HALF_DEPTH)*n for p,n in zip(self.ball.pos,normal))
        self.paddle_pos = list(paddle_anchor(center,head))
        self.contact = (now,(x, C.PLAYER_Y, C.CONTACT_Z))

    # ---- per frame ----
    def update(self, now, dt, swings, ready=True):
        """`swings` may hold both near players' swings; Swing.seat routes them (Game::update)."""
        self.paused = (self.user_paused or not ready) and self.state in ("serve", "serve_wait", "rally", "point")
        if self.paused:
            for f in reversed(range(self.flights)):   # keep hit windows aligned with frozen balls
                self._use_flight(f)
                if self.contact is not None:
                    self.contact = (self.contact[0] + dt, self.contact[1])
            self.timer = getattr(self, "timer", now) + dt
            if self.second_at is not None:
                self.second_at += dt
            if self.served_at is not None:
                self.served_at += dt
            self.cancel_motion()
            return
        if self.state == "serve" and now >= self.timer:
            self._serve(now)
        elif self.state == "point" and now >= self.timer:
            if max(self.score.values()) >= C.POINTS_TO_WIN and abs(self.score["player"] - self.score["ai"]) >= 2:
                self.state = "over"
                won = self.score["player"] > self.score["ai"]
                self.say("YOU WIN!" if won else "CPU WINS", "good" if won else "bad", now, 60)
            else:
                self._new_point(self.server, now)
        if self.second_at is not None and now >= self.second_at and self.state == "rally":
            self._second_ball(now)
        serving = [False, False]    # a player's waiting serve takes their swings first (two-ball versus)
        for f in range(self.flights if self.versus2 else 0):
            self._use_flight(f)
            if self.waiting_serve:
                serving[self.ball_seat] = True
        for f in range(self.flights):
            self._activate(f)
            if (f == 0 or self.ball is not None) and (self.waiting_serve or not serving[self.ball_seat]):
                for swing in swings:
                    if swing.seat == self.ball_seat:
                        self._player_swing(swing, now)
        for f in range(self.flights if self.versus2 and self.served_at is not None else 0):
            self._activate(f)       # a player who has not served is served for
            if self.waiting_serve and self._pending_swing is None and now >= self.served_at + C.SERVE_AUTO_S:
                self._player_swing(Swing(now, C.SERVE_AUTO_POWER, C.SWING_MIN_PEAK_DPS, stroke="forehand",
                                         seat=self.ball_seat), now)
        for i in range(self.seats):
            self._use_seat(i)
            self._animate_stroke(now)
        self._move_players(dt, now)
        for f in range(self.flights):
            self._activate(f)
            if self.waiting_serve and self._pending_swing is not None:
                progress = max(0.0, min(1.0, (now-self._stroke_started)/C.SERVE_DROP_S))
                x, y, _ = self.ball.pos
                self.ball.pos = (x, y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT*(1-progress*progress))
        for f in range(self.flights):
            self._activate(f)
            self._resolve_contact(now)
        clock = None
        for f in range(self.flights):
            self._activate(f)
            if self.ball is not None and not self.waiting_serve:
                if clock is None:
                    clock = f
                self._physics(now, dt, clock == f)
        for i in range(self.seats):
            self._use_seat(i)
            self.contact_flash = max(0.0, self.contact_flash - dt)
        self._rest()

    @property
    def ideal_time(self):
        return self.contact[0] + C.SWING_TIMING_OFFSET_S

    @staticmethod
    def _window():
        if C.RESCUE_ENABLED:
            return C.HIT_EARLY, C.HIT_LATE
        return C.OK_EARLY, C.OK_LATE

    def _start_blend(self, swing, now):
        self._blending = True
        if swing.stroke:
            self.stroke = swing.stroke
            self._gesture_animation = True
            self._stroke_started = now
            self._blend_start_pose = self.display_pose
            self._stroke_contact = max(now + (C.MOTION_CONTACT_BLEND_S if self.live_pose else 0), self.contact[0])

    def _player_swing(self, swing, now):
        """Every swing is a hit candidate; timing grades it later. Mirrors Game::accept."""
        if now - swing.time > C.SWING_EVENT_MAX_AGE or swing.time > now + C.PHYSICS_DT:
            return
        if self.waiting_serve:
            if self._pending_swing is None:
                if swing.stroke not in (None, "forehand", "backhand"):
                    swing = replace(swing, stroke="forehand")   # any swing serves
                self._pending_swing = (swing,0.0)
                self.stroke = swing.stroke or self.stroke
                self._gesture_animation = True
                self._stroke_started = now
                self._stroke_contact = now+C.SERVE_DROP_S
                self._blend_start_pose = self.display_pose
                self.contact = (self._stroke_contact, (self.ball.pos[0], C.PLAYER_Y, C.CONTACT_Z))
            return
        if (self.state != "rally" or self.receiver != "player" or self.contact is None
                or self._pending_swing is not None or swing.time < self._launched):
            return                                       # swings before the opponent's hit are follow-throughs
        self._swing_buffer = (self._swing_buffer + [swing])[-C.SWING_BUFFER:]
        if not self._blending and swing.time - self.ideal_time >= -self._window()[0]:
            self._start_blend(swing, now)

    def _choose_swing(self, now):
        """Latest nearly-strongest swing in the window wins (a takeaway precedes the forward swing)."""
        if (self._pending_swing is not None or self.waiting_serve or self.state != "rally"
                or self.receiver != "player" or self.contact is None or not self._swing_buffer
                or now < self.contact[0]):
            return
        early, late = self._window()
        ideal = self.ideal_time
        usable = [s for s in self._swing_buffer if -early <= s.time - ideal <= late]
        if not usable:
            return
        strongest = max(s.peak_dps for s in usable)
        swing = [s for s in usable if s.peak_dps >= strongest * C.SWING_PREFER_RATIO][-1]
        error = swing.time - ideal
        if error < -C.GOOD_WINDOW and now < ideal + C.SWING_DECISION_WAIT:
            return                                   # a better-timed forward swing may still arrive
        self._pending_swing = (swing, error)
        if not self._blending:
            self._start_blend(swing, now)
        elif swing.stroke:
            self.stroke = swing.stroke

    def _resolve_contact(self, now):
        self._choose_swing(now)
        if self._pending_swing is None or self.contact is None or self.receiver != "player":
            return
        if not self.waiting_serve and now > self.contact[0] + C.HIT_LATE + C.HIT_DECISION_GRACE:
            self._pending_swing = None
            return
        if now < max(self.contact[0], self._stroke_contact or self.contact[0]) or (
                not self.waiting_serve and self.bounced < self._contact_bounces):   # a missed volley may still be played after its bounce
            return
        swing, error = self._pending_swing
        pose = aim_vectors(0, 0) if swing.stroke else swing.pose or aim_vectors(
            self._aim[0] if swing.yaw is None else swing.yaw,
            self._aim[1] if swing.loft is None else swing.loft)
        normal = pose[0]
        if normal[1] < 0:
            normal = tuple(-v for v in normal)
        desired = tuple(p - (C.BALL_R + C.PADDLE_DRAW_HALF_DEPTH) * n
                        for p, n in zip(self.ball.pos, normal))
        center = paddle_face_center(self.paddle_pos, pose[1])
        delta = tuple(p - c for p, c in zip(desired, center))
        side = cross(pose[1], normal)
        reachable = (abs(dot(delta, normal)) <= C.CONTACT_REACH and
                     abs(dot(delta, side)) <= C.PADDLE_DRAW_HALF_WIDTH + C.BALL_R + C.CONTACT_ASSIST_MARGIN and
                     abs(dot(delta, pose[1])) <= C.PADDLE_DRAW_LENGTH / 2 + C.BALL_R + C.CONTACT_ASSIST_MARGIN)
        if not reachable and not self.waiting_serve:
            if not self.waiting_serve and now > self.contact[0] + C.HIT_LATE + C.HIT_DECISION_GRACE:
                self._pending_swing = None
                self.say("Out of reach", "warn", now)
            return
        self.paddle_pos = list(paddle_anchor(desired, pose[1]))
        self.impact_pose = pose
        self.display_pose = pose
        if swing.stroke:
            self._stroke_contact = now
        self.impact_position = self.ball.pos
        self._player_hit(swing, error, now, 0.0 if self.waiting_serve else delta[0])
        self.state = "rally"

    def _player_hit(self, swing, error, now, offset=0.0):
        """`offset` is the ball's lateral distance from the paddle center at contact."""
        power = swing.power
        if self.waiting_serve:
            grade, kind, pull = "SERVE", "good", 0.0
        elif abs(error) <= C.PERFECT_WINDOW:
            grade, kind = "PERFECT", "good"
            self.perfects += 1
            pull = 0.0
            power = min(1.0, power + C.PERFECT_POWER_BONUS)
        elif abs(error) <= C.GOOD_WINDOW:
            grade, kind, pull = "GOOD", "good", error
        elif -C.OK_EARLY <= error <= C.OK_LATE:
            grade, kind, pull = ("EARLY" if error < 0 else "LATE"), "warn", error
            power *= C.OK_POWER_SCALE
        else:
            grade, kind, pull = "SAVED!", "warn", error
        contact = self.ball.pos
        yaw = self._aim[0] if swing.yaw is None else swing.yaw
        loft = self._aim[1] if swing.loft is None else swing.loft
        gravity = self.shot_gravity
        safe = grade in ("SERVE", "PERFECT", "GOOD")
        miss = spray(error, safe, offset, swing.stroke == "backhand")
        if grade == "SAVED!":
            vel, target, apex = rescue_shot(contact, gravity=gravity, miss=miss)
        else:
            vel, target, apex = player_shot(contact, yaw, loft, power, pull, stroke=swing.stroke,
                                            serve=self.waiting_serve, gravity=gravity, miss=miss,
                                            safe=safe, volley=self.contact_volley, accel=swing.accel)
        speed = math.sqrt(sum(v * v for v in vel))
        self.say(grade, kind, now)
        self.last_shot = (target, apex, speed)
        self.last_power = power
        self.contact_flash = C.CONTACT_HOLD_S + C.CONTACT_RECOVERY_S
        self.hits += 1
        self.rally += 1
        self.is_serve = self.waiting_serve
        self._launch("player", contact, vel, now, gravity=gravity)

    _aim = (0.0, 0.0)

    def set_aim(self, yaw, loft):
        self._aim = (yaw, loft)

    def cancel_motion(self):
        for f in reversed(range(self.flights)):
            self._use_flight(f)
            if self.waiting_serve and self.ball is not None:
                self.ball.pos = (self.ball.pos[0], C.PLAYER_Y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT)
            self._pending_swing = None
            self._swing_buffer = []
            self._blending = False
        for i in reversed(range(self.seats)):
            self._use_seat(i)
            self._stroke_contact = None
            self.contact_flash = 0.0
            if self.live_pose is not None:
                self.display_pose = self.live_pose
        self._rest()

    def _animate_stroke(self, now):
        angle = 0.0
        if self._gesture_animation and self._stroke_contact is not None:
            remaining = self._stroke_contact - now
            if remaining > 0:
                duration = max(C.PHYSICS_DT, self._stroke_contact - self._stroke_started)
                angle = -C.STROKE_ANGLE_DEG * math.sin(math.pi * min(1.0, remaining / duration))
            elif self.contact_flash > C.CONTACT_RECOVERY_S:
                angle = 0.0
            else:
                progress = max(0.0, (now - self._stroke_contact - C.CONTACT_HOLD_S) / C.STROKE_RECOVER_S)
                angle = C.STROKE_ANGLE_DEG * math.sin(math.pi * min(1.0, progress))
        if self.stroke == 'dink':
            angle *= 0.35
        if self.stroke == 'backhand':
            angle = -angle
        self.display_pose = aim_vectors(angle if self.stroke in ('forehand', 'backhand', 'neutral') else 0,
                                        -angle if self.stroke in ('smash', 'slice', 'dink') else 0)
        if self.stroke == 'slice':
            self.display_pose = aim_vectors(angle * 0.6, -angle)
        if self.live_pose is not None:
            if self._stroke_contact is None:
                self.display_pose = self.live_pose
            elif now < self._stroke_contact:
                duration = max(C.PHYSICS_DT, self._stroke_contact - self._stroke_started)
                weight = max(0, min(1, (now-self._stroke_started)/duration))
                self.display_pose = blend_pose(self._blend_start_pose, aim_vectors(0,0), weight*weight*(3-2*weight))
            else:
                weight = max(0,min(1,(now-self._stroke_contact-C.CONTACT_HOLD_S)/C.MOTION_RETURN_S))
                self.display_pose = blend_pose(self.display_pose, self.live_pose, weight*weight*(3-2*weight))


    def _move_players(self, dt, now):
        """Mirrors the seat and CPU loops of Game::update."""
        for i in range(self.seats):
            self._use_seat(i)
            self._move_paddle(dt, now)
        for f in range(self.flights):
            self._use_flight(f)
            self.tracking_target = (plan_player_tracking(self.ball)
                                    if self.receiver == "player" and self.contact is None
                                    and self.ball is not None else None)
        for i in range(self.seats):
            self._use_cpu(i)
            self._move_cpu(dt)

    def _move_paddle(self, dt, now):
        """The active seat's paddle follows its earliest incoming ball (or its landing), else drifts home."""
        me, pick, kind, best = self.seat, None, 0, math.inf
        for f in range(self.flights):
            self._use_flight(f)
            if self.ball_seat != me or self.receiver != "player":
                continue
            k = 2 if self.contact is not None else 1 if self.state == "rally" and self.tracking_target is not None else 0
            time = self.contact[0] if self.contact is not None else math.inf
            if k > kind or (k and k == kind and time < best):
                kind, best, pick = k, time, f
        step = C.PADDLE_FOLLOW_SPEED * dt
        goal = (self.paddle_pos[0] * 0.98 + self.home_x(me) * 0.02,
                -C.NET_Y if self.at_net["player"] else C.PLAYER_Y, C.CONTACT_Z)
        if pick is not None:
            self._use_flight(pick)
            if kind == 2:
                normal, _ = aim_vectors(0, 0) if self._gesture_animation else aim_vectors(*self._aim)
                target = self.contact[1]
                if not self.waiting_serve and self.bounced >= self._contact_bounces and now >= self.contact[0]:
                    target = self.ball.pos
                    # Keep pace with the ball through the late window, so a late swing is graded and
                    # sprayed instead of failing the reach check.
                    step = max(step, math.sqrt(sum(v * v for v in self.ball.vel)) * dt)
                goal = tuple(p - (C.BALL_R + C.PADDLE_DRAW_HALF_DEPTH) * n
                             for p, n in zip(target, normal))
            else:
                x, y, z = self.tracking_target
                goal = (x, y-C.BALL_R-C.PADDLE_DRAW_HALF_DEPTH, z)
        if self.contact_flash > C.CONTACT_RECOVERY_S:
            step = 0.0
        for i in range(3):
            self.paddle_pos[i] = _toward(self.paddle_pos[i], goal[i], step)

    def _move_cpu(self, dt):
        me, pick, best = self.cpu, None, math.inf
        for f in range(self.flights):
            self._use_flight(f)
            if self.ball_cpu == me and self.receiver == "ai" and self.contact is not None and self.contact[0] < best:
                best, pick = self.contact[0], f
        gx, gy = self.ai_pos[0] * 0.98 + self.home_x(me) * 0.02, C.NET_Y if self.at_net["ai"] else C.AI_Y
        if pick is not None:
            self._use_flight(pick)
            gx, gy = self.contact[1][0], self.contact[1][1]
            if self.ai_will_miss:
                gx += math.copysign(C.AI_REACH * 1.6, gx or 1)
        step = C.AI_SPEED * dt
        self.ai_pos = [_toward(self.ai_pos[0], gx, step), _toward(self.ai_pos[1], gy, step)]

    def _physics(self, now, dt, clock=True):
        """Step the active ball; `clock` (the first live ball) advances the rally clock."""
        steps = max(1, int(round(dt / C.PHYSICS_DT)))
        for _ in range(steps):
            if self.state == "rally" and clock:
                self.rally_seconds += dt / steps
            self.ball.trail.append(self.ball.pos)
            events = self.ball.step(dt / steps)
            if self.state == "rally" and not self.done:
                for event in events:
                    self._rule(event, now)
                self._ai_contact(now)
            if self.ball is None:                       # a dead ball of a two-ball point
                return
        x, y, _ = self.ball.pos
        if self.state == "rally" and not self.done and self.ball.rolling:
            self._rule(("bounce", x, y), now)          # a dead ball counts as its next bounce
        if self.state == "rally" and not self.done and (abs(y) > C.HALF_L + 6 or abs(x) > C.COURT_W + 6):
            if self.bounced >= 1:                       # bounced in, receiver never got it
                self._finish(self.hitter or "ai", "MISSED" if self.receiver == "player" else "WINNER!", now)
            else:
                self._finish(self.receiver, "OUT", now)

    def _rule(self, event, now):
        kind, a, b = event
        if kind == "net":
            if self.hitter is None:
                return
            winner = "ai" if self.hitter == "player" else "player"
            self._finish(winner, "NET" if self.hitter == "player" else "CPU hits the net", now)
            return
        side = side_of(b)
        if self.bounced == 0:
            if side != self.receiver:
                self._finish(self.receiver, "Fault", now)
            elif not in_court(a, b) or (self.is_serve and abs(b) < C.KITCHEN):
                hitter_is_player = self.hitter == "player"
                self._finish(self.receiver, "OUT" if hitter_is_player else "CPU out - your point", now)
            else:
                self.bounced = 1
        else:
            if self.receiver == "player":
                self._finish("ai", "MISSED", now)
            else:
                self._finish("player", "WINNER!", now)

    def _ai_contact(self, now):
        if self.receiver != "ai" or self.contact is None or self.bounced < self._contact_bounces:
            return
        if now < self.contact[0]:
            return
        target_x = self.contact[1][0]
        self.contact = None
        if self.ai_will_miss or abs(self.ai_pos[0] - target_x) > C.AI_REACH:
            return                                     # the second bounce ends the point
        self.is_serve = False
        gravity = self.shot_gravity
        vel, _, _ = ai_shot(self.ball.pos, self.rng, gravity=gravity, at_net=self.at_net["ai"],
                            opponent_at_net=self.at_net["player"])
        self.rally += 1
        self._launch("ai", self.ball.pos, vel, now, gravity=gravity)
