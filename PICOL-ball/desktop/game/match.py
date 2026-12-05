"""Rally rules, scoring, the auto-aligned player paddle and the opponent AI.

Simplified pickleball: every shot is hit after one bounce, player serves with a
brief assisted drop serve, serves must land beyond the kitchen, rally scoring to 11 (win by 2),
serve changes every two points. `now` is one clock shared with the swing times.
"""
import math
import random

from .. import config as C
from ..paddle import aim_vectors, paddle_face_center, paddle_anchor, blend_pose
from ..fusion import cross, dot
from .physics import Ball, in_court, plan_contact, plan_player_tracking, side_of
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
        self._new_point("ai", now=0.0)
        self.state = "ready"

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
        self.ball = None
        self.hitter = None
        self.receiver = None
        self.bounced = 0
        self.is_serve = True
        self.waiting_serve = False
        self.rally = 0
        self.rally_seconds = 0.0
        self.flight_speed_scale = C.BALL_SPEED_SCALE
        self._pending_swing = None
        self._stroke_contact = None
        self.tracking_target = None
        self.contact = None             # (ideal time, position) for the receiver
        self.ai_will_miss = False
        self._serve_by = server

    def start(self, now):
        if self.state in ("ready", "over"):
            if self.state == "over":
                self.score = {"player": 0, "ai": 0}
            self._new_point(self.server, now)
            if self.server == "player":
                self._serve(now)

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
        self.tracking_target = None
        self.state = "point"
        self.timer = now + C.POINT_PAUSE
        self.contact = None
        self._pending_swing = None

    def _launch(self, hitter, pos, vel, now, gravity=None):
        gravity = self.shot_gravity if gravity is None else gravity
        self.ball = Ball(pos, vel, gravity=gravity)
        self.flight_speed_scale = C.BALL_SPEED_SCALE * math.sqrt(gravity/C.G)
        self.hitter = hitter
        self.receiver = "ai" if hitter == "player" else "player"
        self.bounced = 0
        self.waiting_serve = False
        self._pending_swing = None
        plan = plan_contact(self.ball, self.receiver)
        self.contact = None if plan is None else (now + plan[0], plan[1])
        self.tracking_target = (plan_player_tracking(self.ball)
                                if self.receiver == "player" and self.contact is None else None)
        if self.receiver == "ai" and self.contact is not None:
            self.ai_will_miss = self.rng.random() < self.cpu_miss_chance

    def _serve(self, now):
        self.rally = 0
        self.is_serve = True
        self.state = "rally"
        if self._serve_by == "ai":
            x = self.rng.choice((-1.5, 1.5))
            pos = (x, C.HALF_L - 0.2, 0.8)
            self.ai_pos = [x, C.HALF_L - 0.2]
            gravity = self.shot_gravity
            vel, _, _ = ai_shot(pos, self.rng, serve=True, gravity=gravity)
            self._launch("ai", pos, vel, now, gravity=gravity)
        else:
            self._drop_serve(now)

    def _drop_serve(self, now):
        """Assisted player serve waits indefinitely for a recognized forehand or backhand."""
        self.state = "serve_wait"
        self.waiting_serve = True
        self.hitter = None
        self.receiver = "player"
        self.bounced = 0
        self.ball = Ball((0, C.PLAYER_Y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT))
        normal, head = aim_vectors(0,0)
        center = tuple(p-(C.BALL_R+C.PADDLE_DRAW_HALF_DEPTH)*n for p,n in zip(self.ball.pos,normal))
        self.paddle_pos = list(paddle_anchor(center,head))
        self.contact = (now,(0, C.PLAYER_Y, C.CONTACT_Z))

    # ---- per frame ----
    def update(self, now, dt, swings, ready=True):
        self.paused = (self.user_paused or not ready) and self.state in ("serve", "serve_wait", "rally", "point")
        if self.paused:
            if self.contact is not None:          # keep the hit window aligned with the frozen ball
                self.contact = (self.contact[0] + dt, self.contact[1])
            self.timer = getattr(self, "timer", now) + dt
            self._pending_swing = None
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
        for swing in swings:
            self._player_swing(swing, now)
        self._animate_stroke(now)
        self._move_players(dt, now)
        if self.waiting_serve and self._pending_swing is not None:
            progress = max(0.0, min(1.0, (now-self._stroke_started)/C.SERVE_DROP_S))
            self.ball.pos = (0, C.PLAYER_Y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT*(1-progress*progress))
        self._resolve_contact(now)
        if self.ball is not None and not self.waiting_serve:
            self._physics(now, dt)
        self.contact_flash = max(0.0, self.contact_flash - dt)

    def _player_swing(self, swing, now):
        if self.waiting_serve:
            if swing.stroke not in ("forehand", "backhand"):
                self.say("Serve with a forehand or backhand", "warn", now)
                return
            if now-swing.time > C.SWING_EVENT_MAX_AGE or swing.time > now+C.PHYSICS_DT:
                return
            if self._pending_swing is None:
                self._pending_swing = (swing,0.0)
                self.stroke = swing.stroke
                self._gesture_animation = True
                self._stroke_started = now
                self._stroke_contact = now+C.SERVE_DROP_S
                self._blend_start_pose = self.display_pose
                self.contact = (self._stroke_contact,(0, C.PLAYER_Y, C.CONTACT_Z))
            return
        if self.state in ("ready", "over"):
            return
        if self.state != "rally" or self.receiver != "player" or self.contact is None:
            return
        t_ideal = self.contact[0]
        error = swing.time - t_ideal
        if error < -C.HIT_EARLY:  # queue early gestures; actual contact still requires a bounce
            self.say("Too early", "warn", now, 0.7)
            return
        if error > C.HIT_LATE:
            return                                  # the miss is called when the ball bounces twice
        if now - swing.time > C.SWING_EVENT_MAX_AGE or swing.time > now + C.PHYSICS_DT:
            return
        if self._pending_swing is None:
            self._pending_swing = (swing, error)
            if swing.stroke:
                self.stroke = swing.stroke
                self._gesture_animation = True
                self._stroke_started = now
                self._blend_start_pose = self.display_pose
                self._stroke_contact = max(now + (C.MOTION_CONTACT_BLEND_S if self.live_pose else 0), self.contact[0])

    def _resolve_contact(self, now):
        if self._pending_swing is None or self.contact is None or self.receiver != "player":
            return
        if not self.waiting_serve and now > self.contact[0] + C.HIT_LATE + C.HIT_DECISION_GRACE:
            self._pending_swing = None
            return
        if now < max(self.contact[0], self._stroke_contact or self.contact[0]) or (not self.waiting_serve and self.bounced != 1):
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
        self._player_hit(swing, error, now)
        self.state = "rally"

    def _player_hit(self, swing, error, now):
        if self.waiting_serve:
            grade, kind, pull = "SERVE", "good", 0.0
        elif abs(error) <= C.PERFECT_WINDOW:
            grade, kind = "PERFECT", "good"
            self.perfects += 1
            pull = 0.0
        elif abs(error) <= C.GOOD_WINDOW:
            grade, kind, pull = "GOOD", "good", error
        else:
            grade, kind, pull = ("EARLY" if error < 0 else "LATE"), "warn", error
        contact = self.ball.pos
        yaw = self._aim[0] if swing.yaw is None else swing.yaw
        loft = self._aim[1] if swing.loft is None else swing.loft
        gravity = self.shot_gravity
        vel, target, apex = player_shot(contact, yaw, loft, swing.power, pull, stroke=swing.stroke, serve=self.waiting_serve, gravity=gravity)
        speed = math.sqrt(sum(v * v for v in vel))
        self.say("{}  {}  {:.0f} km/h".format((swing.stroke or "return").upper(), grade, speed * 3.6), kind, now)
        self.last_shot = (target, apex, speed)
        self.last_power = swing.power
        self.contact_flash = C.CONTACT_HOLD_S + C.CONTACT_RECOVERY_S
        self.hits += 1
        self.rally += 1
        self.is_serve = self.waiting_serve
        self._launch("player", contact, vel, now, gravity=gravity)

    _aim = (0.0, 0.0)

    def set_aim(self, yaw, loft):
        self._aim = (yaw, loft)

    def cancel_motion(self):
        if self.waiting_serve and self.ball is not None:
            self.ball.pos = (0, C.PLAYER_Y, C.CONTACT_Z+C.SERVE_DROP_HEIGHT)
        self._pending_swing = None
        self._stroke_contact = None
        self.contact_flash = 0.0
        if self.live_pose is not None:
            self.display_pose = self.live_pose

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
        if self.receiver == "player" and self.contact is not None:
            normal, _ = aim_vectors(0, 0) if self._gesture_animation else aim_vectors(*self._aim)
            target = self.contact[1]
            if not self.waiting_serve and self.bounced == 1 and now >= self.contact[0]:
                target = self.ball.pos
            goal = tuple(p - (C.BALL_R + C.PADDLE_DRAW_HALF_DEPTH) * n
                         for p, n in zip(target, normal))
        elif self.state == "rally" and self.receiver == "player" and self.tracking_target is not None:
            x, y, z = self.tracking_target
            goal = (x, y-C.BALL_R-C.PADDLE_DRAW_HALF_DEPTH, z)
        else:
            goal = (self.paddle_pos[0] * 0.98, C.PLAYER_Y, C.CONTACT_Z)
        step = C.PADDLE_FOLLOW_SPEED * dt
        if self.contact_flash > C.CONTACT_RECOVERY_S:
            step = 0.0
        for i in range(3):
            self.paddle_pos[i] = _toward(self.paddle_pos[i], goal[i], step)
        self.tracking_target = (plan_player_tracking(self.ball)
                                if self.receiver == "player" and self.contact is None else None)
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
            if self.state == "rally":
                self.rally_seconds += dt / steps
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
        gravity = self.shot_gravity
        vel, _, _ = ai_shot(self.ball.pos, self.rng, gravity=gravity)
        self.rally += 1
        self._launch("ai", self.ball.pos, vel, now, gravity=gravity)
