"""Rally rules, scoring, the auto-aligned player paddle and the opponent AI.

Simplified pickleball: every shot is hit after one bounce, player serves with a
drop serve, serves must land beyond the kitchen, rally scoring to 11 (win by 2),
serve changes every two points. `now` is one clock shared with the swing times.
"""
import math
import random

from .. import config as C
from .physics import Ball, in_court, plan_contact, side_of
from .shots import ai_shot, player_shot


def _toward(value, goal, step):
    return goal if abs(goal - value) <= step else value + math.copysign(step, goal - value)


class Match:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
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
        self._new_point("ai", now=0.0)
        self.state = "ready"

    # ---- helpers ----
    @property
    def server(self):
        total = self.score["player"] + self.score["ai"]
        return "ai" if (total // 2) % 2 == 0 else "player"

    def say(self, text, kind, now, seconds=1.4):
        self.feedback = (text, kind, now + seconds)

    def _new_point(self, server, now):
        self.state = "serve"
        self.timer = now + C.SERVE_DELAY
        self.ball = None
        self.hitter = None
        self.receiver = None
        self.bounced = 0
        self.is_serve = True
        self.drop_serve = False
        self.rally = 0
        self.contact = None             # (ideal time, position) for the receiver
        self.ai_will_miss = False
        self._serve_by = server

    def start(self, now):
        if self.state in ("ready", "over"):
            if self.state == "over":
                self.score = {"player": 0, "ai": 0}
            self._new_point(self.server, now)

    def window_open(self, now):
        if self.state != "rally" or self.receiver != "player" or self.contact is None or self.bounced < 1:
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
        self.state = "point"
        self.timer = now + C.POINT_PAUSE
        self.contact = None

    def _launch(self, hitter, pos, vel, now):
        self.ball = Ball(pos, vel)
        self.hitter = hitter
        self.receiver = "ai" if hitter == "player" else "player"
        self.bounced = 0
        self.drop_serve = False
        plan = plan_contact(self.ball, self.receiver)
        self.contact = None if plan is None else (now + plan[0], plan[1])
        if self.receiver == "ai" and self.contact is not None:
            speed = math.sqrt(sum(v * v for v in vel))
            miss = C.AI_MISS_BASE + C.AI_MISS_PER_MS * max(0.0, speed - 11.0)
            self.ai_will_miss = self.rng.random() < miss

    def _serve(self, now):
        self.rally = 0
        self.is_serve = True
        if self._serve_by == "ai":
            x = self.rng.choice((-1.5, 1.5))
            pos = (x, C.HALF_L - 0.2, 0.8)
            self.ai_pos = [x, C.HALF_L - 0.2]
            vel, _, _ = ai_shot(pos, self.rng, serve=True)
            self._launch("ai", pos, vel, now)
        else:
            self._drop(now)
        self.state = "rally"

    def _drop(self, now):
        """Player drop serve: the ball falls in front of the paddle and bounces once."""
        x = self.paddle_pos[0]
        self.ball = Ball((x, C.PLAYER_Y + 0.15, 1.1))
        self.hitter = None
        self.receiver = "player"
        self.bounced = 0
        self.drop_serve = True
        plan = plan_contact(self.ball, "player", drop_serve=True)
        self.contact = None if plan is None else (now + plan[0], plan[1])

    # ---- per frame ----
    def update(self, now, dt, swings, ready=True):
        self.paused = not ready and self.state in ("serve", "rally")
        if self.paused:
            if self.contact is not None:          # keep the hit window aligned with the frozen ball
                self.contact = (self.contact[0] + dt, self.contact[1])
            self.timer = getattr(self, "timer", now) + dt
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
        for swing in swings:
            self._player_swing(swing, now)
        self._move_players(dt)
        if self.ball is not None:
            self._physics(now, dt)
        self.contact_flash = max(0.0, self.contact_flash - dt)

    def _player_swing(self, swing, now):
        if self.state in ("ready", "over"):
            return
        if self.state != "rally" or self.receiver != "player" or self.contact is None:
            return
        t_ideal = self.contact[0]
        error = swing.time - t_ideal
        if error < -C.HIT_EARLY or self.bounced < 1:      # every shot is played after the bounce
            self.say("Too early", "warn", now, 0.7)
            return
        if error > C.HIT_LATE:
            return                                  # the miss is called when the ball bounces twice
        self._player_hit(swing, error, now)

    def _player_hit(self, swing, error, now):
        if abs(error) <= C.PERFECT_WINDOW:
            grade, kind = "PERFECT", "good"
            self.perfects += 1
            pull = 0.0
        elif abs(error) <= C.GOOD_WINDOW:
            grade, kind, pull = "GOOD", "good", 0.0
        else:
            grade, kind, pull = ("EARLY" if error < 0 else "LATE"), "warn", error
        contact = self.ball.pos
        yaw = self._aim[0] if swing.yaw is None else swing.yaw
        loft = self._aim[1] if swing.loft is None else swing.loft
        vel, target, apex = player_shot(contact, yaw, loft, swing.power, pull)
        speed = math.sqrt(sum(v * v for v in vel))
        self.say("{}  {:.0f} km/h".format(grade, speed * 3.6), kind, now)
        self.last_shot = (target, apex, speed)
        self.paddle_pos = [contact[0], contact[1], contact[2]]
        self.contact_flash = 0.25
        self.hits += 1
        self.rally += 1
        self.is_serve = self.drop_serve
        self._launch("player", contact, vel, now)

    _aim = (0.0, 0.0)

    def set_aim(self, yaw, loft):
        self._aim = (yaw, loft)

    def _move_players(self, dt):
        if self.receiver == "player" and self.contact is not None:
            goal = self.contact[1]
        else:
            goal = (self.paddle_pos[0] * 0.98, C.PLAYER_Y, C.CONTACT_Z)
        step = C.PADDLE_FOLLOW_SPEED * dt
        for i in range(3):
            self.paddle_pos[i] = _toward(self.paddle_pos[i], goal[i], step)
        if self.receiver == "ai" and self.contact is not None:
            gx, gy = self.contact[1][0], self.contact[1][1]
            if self.ai_will_miss:
                gx += math.copysign(C.AI_REACH * 1.6, gx or 1)
        else:
            gx, gy = self.ai_pos[0] * 0.98, C.AI_Y
        step = C.AI_SPEED * dt
        self.ai_pos = [_toward(self.ai_pos[0], gx, step), _toward(self.ai_pos[1], gy, step)]

    def _physics(self, now, dt):
        steps = max(1, int(round(dt / C.PHYSICS_DT)))
        for _ in range(steps):
            self.ball.trail.append(self.ball.pos)
            events = self.ball.step(dt / steps)
            if self.state == "rally":
                for event in events:
                    self._rule(event, now)
                self._ai_contact(now)
        x, y, _ = self.ball.pos
        if self.state == "rally" and self.ball.rolling:
            self._rule(("bounce", x, y), now)          # a dead ball counts as its next bounce
        if self.state == "rally" and (abs(y) > C.HALF_L + 6 or abs(x) > C.COURT_W + 6):
            if self.bounced >= 1:                       # bounced in, receiver never got it
                self._end_point(self.hitter or "ai", "MISSED" if self.receiver == "player" else "WINNER!", now)
            else:
                self._end_point(self.receiver, "OUT", now)

    def _rule(self, event, now):
        kind, a, b = event
        if kind == "net":
            if self.hitter is None:
                return
            winner = "ai" if self.hitter == "player" else "player"
            self._end_point(winner, "NET" if self.hitter == "player" else "CPU hits the net", now)
            return
        side = side_of(b)
        if self.drop_serve and side == "player" and self.bounced == 0:
            self.bounced = 1
            return
        if self.drop_serve:                            # drop serve not hit: drop again
            self._drop(now)
            self.say("Swing after the bounce", "warn", now, 1.0)
            return
        if self.bounced == 0:
            if side != self.receiver:
                self._end_point(self.receiver, "Fault", now)
            elif not in_court(a, b) or (self.is_serve and abs(b) < C.KITCHEN):
                hitter_is_player = self.hitter == "player"
                self._end_point(self.receiver, "OUT" if hitter_is_player else "CPU out - your point", now)
            else:
                self.bounced = 1
        else:
            if self.receiver == "player":
                self._end_point("ai", "MISSED", now)
            else:
                self._end_point("player", "WINNER!", now)

    def _ai_contact(self, now):
        if self.receiver != "ai" or self.contact is None or self.bounced != 1:
            return
        if now < self.contact[0]:
            return
        target_x = self.contact[1][0]
        self.contact = None
        if self.ai_will_miss or abs(self.ai_pos[0] - target_x) > C.AI_REACH:
            return                                     # the second bounce ends the point
        self.is_serve = False
        vel, _, _ = ai_shot(self.ball.pos, self.rng)
        self.rally += 1
        self._launch("ai", self.ball.pos, vel, now)
