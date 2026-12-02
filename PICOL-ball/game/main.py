"""PICOL-BALL: one-player target practice with the motion paddle.

Run from the PICOL-ball folder:
    python -m game              (paddle on auto-detected port; keyboard if none)
    python -m game --keyboard   (no paddle)
    python -m game --demo       (computer plays)
Modes: 1 = ball machine over the net (a match, first to 5 points), 2 = wall rally.
Wii-style: a swing is a swing. Timing aims, swing speed is power, and the shot
(drive, topspin, smash, dink) is chosen from the situation, not recognised.
"""
import argparse
import array
import csv
import math
import os
import random
import time
from pathlib import Path

import pygame

from desktop.model import rotate_vector
from . import physics as ph
from .paddle import DemoBot, KeyboardInput, PaddleInput, swing_animation_quaternion

W, H = 1280, 720
ASSETS = Path(__file__).resolve().parent / "assets"
CONTACT_EARLY, CONTACT_LATE = .35, .25   # accepted contact window around the strike time
HOLD_BEFORE = .08   # contacts earlier than this are held: a later forward swing may follow
MATCH_POINTS = 5

SKY_TOP, SKY_BOTTOM = (20, 32, 58), (64, 96, 140)
GROUND = (38, 64, 52)
COURT = (36, 92, 140)
KITCHEN_COLOR = (44, 110, 160)
LINE = (236, 240, 245)
WALL = (92, 98, 112)
BALL = (232, 236, 64)
TEXT = (240, 244, 250)
ACCENT = (255, 196, 64)
GOOD = (90, 230, 150)
BAD = (255, 110, 110)

# Paddle model (sensor/body frame: head +y, front face +z), metres.
PADDLE = [(-.075, -.07), (-.10, -.035), (-.10, .145), (-.065, .185), (.065, .185), (.10, .145),
          (.10, -.035), (.075, -.07)]
HANDLE = [(.016, -.07), (.016, -.20), (-.016, -.20), (-.016, -.07)]


def view_to_game(v):
    """Ready pose (shown as: head up, face toward the net) maps view +y to up and view +z to forward."""
    return (-v[0], v[2], v[1])


class Camera:
    def __init__(self):
        self.pos = [0., -4.6, 3.3]
        self.pitch = math.radians(15)
        self.focal = 1150

    def follow(self, target_x, target_y, dt):
        k = min(1., dt*3)
        self.pos[0] += (target_x*.6-self.pos[0])*k
        self.pos[1] += (target_y-4.6-self.pos[1])*k

    def to_cam(self, p):
        dx, dy, dz = p[0]-self.pos[0], p[1]-self.pos[1], p[2]-self.pos[2]
        c, s = math.cos(self.pitch), math.sin(self.pitch)
        return (dx, dy*c-dz*s, dy*s+dz*c)

    def project(self, p):
        x, depth, z = self.to_cam(p)
        if depth < .15:
            return None
        return (W/2+self.focal*x/depth, H*.36-self.focal*z/depth, depth)

    def polygon(self, points):
        """Project a 3D polygon, clipping it against the near plane."""
        cam = [self.to_cam(p) for p in points]
        near = .15
        clipped = []
        for i, a in enumerate(cam):
            b = cam[(i+1) % len(cam)]
            if a[1] >= near:
                clipped.append(a)
            if (a[1] >= near) != (b[1] >= near):
                f = (near-a[1])/(b[1]-a[1])
                clipped.append(tuple(a[k]+f*(b[k]-a[k]) for k in range(3)))
        return [(W/2+self.focal*x/d, H*.36-self.focal*z/d) for x, d, z in clipped]


def tone(freqs, ms, volume=.4, square=False):
    rate, out = 44100, array.array("h")
    n = int(rate*ms/1000)
    for f in freqs:
        for i in range(n):
            env = min(1., i/200)*(1-i/n)**2
            v = math.sin(2*math.pi*f*i/rate)
            if square:
                v = 1 if v > 0 else -1
            out.append(int(32767*volume*env*v))
    return out.tobytes()


class Sounds:
    def __init__(self):
        self.ok = False
        try:
            pygame.mixer.init(44100, -16, 1, 512)
            self.hits = [pygame.mixer.Sound(str(p)) for p in sorted((ASSETS/"sounds").glob("hit*.wav"))]
            self.ding = pygame.mixer.Sound(buffer=tone((880, 1320), 90))
            self.buzz = pygame.mixer.Sound(buffer=tone((150,), 220, .25, square=True))
            self.ok = bool(self.hits)
        except pygame.error:
            pass

    def hit(self, volume=1.):
        if self.ok:
            s = random.choice(self.hits)
            s.set_volume(max(.05, min(1., volume)))
            s.play()

    def play(self, name):
        if self.ok:
            getattr(self, name).play()


class Game:
    def __init__(self, screen, source, mode="net", seed=None, handed="right"):
        self.screen = screen
        self.source = source
        self.rng = random.Random(seed)
        self.cam = Camera()
        self.sounds = Sounds()
        self.font = pygame.font.SysFont("segoeui", 22)
        self.small = pygame.font.SysFont("segoeui", 17)
        self.big = pygame.font.SysFont("segoeui", 54, bold=True)
        self.mid = pygame.font.SysFont("segoeui", 30, bold=True)
        self.handed = handed
        self.sky = self._sky()
        self.hand = [0., 0., 1.]
        self.hit_time = None
        self.meter_flash = 0.
        self.log = self._open_log()
        self.set_mode(mode)

    def _open_log(self):
        """Every contact, for tuning the timing window (LOCALAPPDATA/PICOL-ball/games)."""
        if self.source.name != "paddle":
            return None
        try:
            folder = Path(os.environ.get("LOCALAPPDATA") or Path.home())/"PICOL-ball"/"games"
            folder.mkdir(parents=True, exist_ok=True)
            handle = open(folder/time.strftime("game-%Y%m%d-%H%M%S.csv"), "w", newline="", encoding="utf-8", buffering=1)
            writer = csv.writer(handle)
            writer.writerow(["wall_s", "mode", "phase", "dt_ms", "label", "speed_dps", "outcome"])
            return handle, writer
        except OSError:
            return None

    def log_contact(self, contact, dt, outcome):
        if self.log:
            self.log[1].writerow([round(contact.t, 3), self.mode, self.phase,
                                  "" if dt is None else round(dt*1000), contact.label,
                                  round(contact.speed_dps), outcome])

    # ----- game state -------------------------------------------------------
    def set_mode(self, mode):
        self.mode = mode
        self.score = 0
        self.streak = 0
        self.best = 0
        self.rally = 0
        self.hits = 0
        self.shots = 0
        self.ball = None
        self.plan = None
        self.phase = "wait"          # wait -> incoming -> flying -> result
        self.phase_t = 1.0
        self.player = [0., -.3]
        self.forehand = True
        self.call = None             # (suggested shot label, target name)
        self.feedback = []           # (text, color, created)
        self.trail = []
        self.last_shot = ""
        self.wall_targets = [self._wall_target() for _ in range(3)]
        self.landing = None
        self.result_pending = None
        self.candidate = None
        self.early_said = False
        self.missed_at = None
        self.match = [0, 0]          # you, machine
        self.over_at = None
        self.feed_kind = "normal"
        self.shot_label = ""
        self.shot_speed = 0.

    def _wall_target(self):
        return (self.rng.uniform(-2.6, 2.6), self.rng.uniform(1.2, 2.6), .42)

    def say(self, text, color=TEXT):
        self.feedback.append((text, color, time.monotonic()))
        self.feedback = self.feedback[-3:]

    def new_ball(self):
        self.trail = []
        self.landing = None
        self.result_pending = None
        self.candidate = None
        self.early_said = False
        if self.mode == "net":
            kind = self.rng.choices(("normal", "lob", "short"), (6, 2, 2))[0]
            self.feed_kind = kind
            self.ball = ph.feed(kind, self.rng)
            self.sounds.hit(.3)
            # The shot is automatic; the glowing zone is just somewhere nice to aim.
            if kind == "short":
                self.call = ("Dink", self.rng.choice(("Kitchen left", "Kitchen right")))
            else:
                self.call = ("Smash" if kind == "lob" else "", self.rng.choice(("Deep left", "Deep right", "Middle")))
        else:
            self.ball = ph.wall_serve(self.rng)
            self.rally = 0
            self.call = None
        self.prepare_strike()

    def prepare_strike(self):
        self.candidate = None
        self.early_said = False
        self.plan = ph.plan_strike(self.ball, net=self.mode == "net", wall=self.mode == "wall")
        if self.plan is None:
            self.phase = "flying"
            return
        self.phase = "incoming"
        x = self.plan.pos[0]
        if self.mode == "net":
            self.forehand = self.rng.random() < .6
        else:
            self.forehand = x >= self.player[0]
        side = 1 if (self.forehand == (self.handed == "right")) else -1
        self.player_target = (x-side*.55, self.plan.pos[1]-.25)
        self.strike_wall_time = time.monotonic()+(self.plan.t-self.ball.t)
        if isinstance(self.source, DemoBot):
            self.source.plan(self.strike_wall_time, "Swing")

    def auto_label(self, speed_dps):
        """Wii-style: the situation picks the shot; a hard swing turns a drive into topspin."""
        if self.plan and self.plan.overhead:
            return "Smash"
        if self.mode == "net" and self.feed_kind == "short":
            return "Dink"
        side = "Forehand" if self.forehand else "Backhand"
        return "{} {}".format(side, "topspin" if ph.power(speed_dps) > .55 else "drive")

    def on_contact(self, contact):
        """Every detected swing peak. Early peaks are held, since the backswing comes first."""
        self.meter_flash = time.monotonic()
        if self.phase == "over":
            if time.monotonic()-self.over_at > 1.5:
                self.new_match()
            return
        if self.phase != "incoming" or self.plan is None:
            missed_at = getattr(self, "missed_at", None)
            if missed_at is not None and 0 < contact.t-missed_at < 1.2:
                late = contact.t-(missed_at-CONTACT_LATE)
                self.say("LATE by {:.0f} ms".format(late*1000), ACCENT)
                self.log_contact(contact, late, "late")
            else:
                self.log_contact(contact, None, "no ball")
            return
        dt = contact.t-self.strike_wall_time
        if dt < -CONTACT_EARLY:
            if not self.early_said and dt > -1.5:
                self.say("EARLY by {:.0f} ms".format(-dt*1000), ACCENT)
                self.early_said = True
            self.log_contact(contact, dt, "too early")
            return
        if dt < -HOLD_BEFORE:
            if self.candidate is None or contact.speed_dps > self.candidate.speed_dps:
                self.candidate = contact
            self.log_contact(contact, dt, "held")
            return
        self.log_contact(contact, dt, "hit")
        self.hit(contact, dt)

    def hit(self, contact, dt):
        self.candidate = None
        self.hit_time = time.monotonic()
        self.shots += 1
        self.hits += 1
        # Advance the ball to the planned strike point and hit it from there.
        while self.ball.t < self.plan.t:
            ph.step(self.ball, self.mode == "net", self.mode == "wall")
        label = self.auto_label(contact.speed_dps)
        self.ball = ph.launch(self.plan.pos, label, contact.speed_dps, dt, self.forehand,
                              wall=self.mode == "wall", rng=self.rng)
        self.sounds.hit(.45+.55*ph.power(contact.speed_dps))
        timing = ph.timing_label(dt)
        self.last_shot = "{}  /  {:.0f} deg/s  /  {} {:+.0f} ms".format(
            label.upper(), contact.speed_dps, timing, dt*1000)
        self.say("{}  {}".format(timing, label.upper()), GOOD if timing in ("PERFECT", "GOOD") else ACCENT)
        self.shot_label = label
        self.shot_speed = contact.speed_dps
        self.phase = "flying"
        self.trail = []
        if self.mode == "net":
            self.result_pending = ph.judge_net_shot(self.ball)

    # ----- update -----------------------------------------------------------
    def update(self, dt):
        for contact in self.source.poll():
            self.on_contact(contact)
        if self.phase == "over":
            if self.ball:
                self._advance(dt)
            return
        if self.phase == "wait":
            self.phase_t -= dt
            if self.phase_t <= 0:
                if self.source.anchored:
                    self.new_ball()
                else:
                    self.phase_t = .5
            return
        if self.phase == "result":
            self.phase_t -= dt
            if self.ball:
                self._advance(dt)
            if self.phase_t <= 0:
                self.phase, self.phase_t = "wait", .4
            return
        if self.phase == "incoming":
            tx, ty = self.player_target
            for i, target in enumerate((tx, ty)):
                d = target-self.player[i]
                self.player[i] += max(-6*dt, min(6*dt, d))
            if self.candidate and time.monotonic() > self.strike_wall_time:
                # Only an early swing came: play it.
                contact = self.candidate
                self.log_contact(contact, contact.t-self.strike_wall_time, "hit (held)")
                self.hit(contact, contact.t-self.strike_wall_time)
                return
            if time.monotonic() > self.strike_wall_time+CONTACT_LATE:
                self.missed_at = time.monotonic()
                self.shots += 1
                self.streak = 0
                if self.mode == "net":
                    self.point(False, "MISSED")
                else:
                    self.rally_over("MISSED / rally {}".format(self.rally))
                return
        self._advance(dt)
        self.cam.follow(self.player[0], self.player[1], dt)

    def _advance(self, dt):
        steps = int(round(dt/ph.STEP))
        for _ in range(max(1, steps)):
            events = ph.step(self.ball, self.mode == "net", self.mode == "wall")
            if "bounce" in events:
                self.sounds.hit(.12)
            if self.phase == "flying":
                self._flying_events(events)
            if self.phase not in ("flying", "incoming", "result"):
                break
        self.trail.append(tuple(self.ball.pos))
        self.trail = self.trail[-40:]

    def _flying_events(self, events):
        b = self.ball
        if b.t > 7:
            self.rally_over("" if self.mode == "net" else "Rally {}".format(self.rally))
            return
        if self.mode == "net":
            if self.result_pending is None:
                # A feed nobody could reach.
                if b.t > 4:
                    self.rally_over("")
                return
            verdict, landing = self.result_pending
            if "net" in events or (b.bounces and verdict != "IN") or (verdict == "OUT" and landing is None and b.pos[1] > ph.COURT_L+3):
                self.landing = landing
                self.streak = 0
                self.sounds.play("buzz")
                self.point(False, {"NET": "INTO THE NET", "OUT": "OUT"}[verdict])
            elif b.bounces and verdict == "IN":
                self.landing = landing
                self.score_net_landing(landing)
        else:
            if "wall" in events:
                x, z, _ = b.wall_hit
                if z < ph.WALL_LINE or abs(x) > ph.WALL_HALF_W or z > ph.WALL_H:
                    self.sounds.play("buzz")
                    self.streak = 0
                    self.rally_over("LOW - below the net line" if z < ph.WALL_LINE else "OFF THE WALL")
                    return
                self.rally += 1
                self.streak += 1
                points = 10*self.rally
                for i, (tx, tz, r) in enumerate(self.wall_targets):
                    if math.hypot(x-tx, z-tz) <= r:
                        points += 100
                        self.wall_targets[i] = self._wall_target()
                        self.sounds.play("ding")
                        self.say("TARGET! +100", ACCENT)
                self.score += points
                self.best = max(self.best, self.rally)
                b.wall_hit = None   # allow the next wall hit in this rally
                self.prepare_strike()
                if self.plan is None:
                    self.rally_over("Short - it didn't come back")
            elif len(b.bounces) >= 2 and self.plan is None:
                self.rally_over("Rally {}".format(self.rally))
            elif b.bounces and b.pos[1] < 3 and b.vel[1] < 0 and self.plan is None:
                self.rally_over("Rally {}".format(self.rally))

    def score_net_landing(self, landing):
        """Your shot landed in: your point. Landing in the glowing zone is a WINNER."""
        target = self.call[1] if self.call else None
        hit_target = target and ph.in_zone(landing, ph.TARGETS[target])
        points = 100 if hit_target else 25
        self.streak += 1
        self.score += points*(1+min(self.streak, 10)//3)
        self.best = max(self.best, self.streak)
        if hit_target:
            self.sounds.play("ding")
        self.point(True, "WINNER!" if hit_target else "POINT!")

    def point(self, you_won, message):
        self.match[0 if you_won else 1] += 1
        self.say(message, GOOD if you_won else BAD)
        if max(self.match) >= MATCH_POINTS:
            won = self.match[0] > self.match[1]
            self.phase = "over"
            self.over_at = time.monotonic()
            self.plan = None
            if won:
                self.sounds.play("ding")
            return
        self.rally_over(None)

    def new_match(self):
        mode, handed = self.mode, self.handed
        self.set_mode(mode)
        self.handed = handed

    def rally_over(self, message):
        if message:
            self.say(message, BAD if message.startswith(("MISS", "INTO", "OUT", "LOW", "OFF", "Short")) else TEXT)
        self.phase = "result"
        self.phase_t = 1.4
        self.plan = None

    # ----- drawing ----------------------------------------------------------
    def _sky(self):
        surf = pygame.Surface((W, H))
        for y in range(H):
            f = min(1, y/(H*.45))
            surf.fill(tuple(int(a+(b-a)*f) for a, b in zip(SKY_TOP, SKY_BOTTOM)), (0, y, W, 1))
        return surf

    def poly(self, pts, color, width=0):
        p = self.cam.polygon(pts)
        if len(p) >= 3:
            pygame.draw.polygon(self.screen, color, p, width)

    def line3(self, a, b, color, width=2):
        p = self.cam.polygon([a, b, b])
        if len(p) >= 2:
            pygame.draw.line(self.screen, color, p[0], p[1], width)

    def draw(self):
        s = self.screen
        s.blit(self.sky, (0, 0))
        self.poly([(-30, -10, 0), (30, -10, 0), (30, 40, 0), (-30, 40, 0)], GROUND)
        hw = ph.COURT_HALF_W
        far = ph.COURT_L if self.mode == "net" else ph.WALL_Y
        self.poly([(-hw, 0, 0), (hw, 0, 0), (hw, far, 0), (-hw, far, 0)], COURT)
        kitchen_y = ph.NET_Y-ph.KITCHEN if self.mode == "net" else ph.WALL_Y-ph.KITCHEN
        self.poly([(-hw, kitchen_y, 0), (hw, kitchen_y, 0), (hw, ph.NET_Y if self.mode == "net" else ph.WALL_Y, 0),
                   (-hw, ph.NET_Y if self.mode == "net" else ph.WALL_Y, 0)], KITCHEN_COLOR)
        if self.mode == "net":
            self.poly([(-hw, ph.NET_Y, 0), (hw, ph.NET_Y, 0), (hw, ph.NET_Y+ph.KITCHEN, 0), (-hw, ph.NET_Y+ph.KITCHEN, 0)], KITCHEN_COLOR)
            if self.call and self.phase in ("incoming", "flying", "result", "wait"):
                x0, x1, y0, y1 = ph.TARGETS[self.call[1]]
                pulse = 140+int(80*math.sin(time.monotonic()*5))
                self.poly([(x0, y0, .005), (x1, y0, .005), (x1, y1, .005), (x0, y1, .005)], (pulse, 150, 40))
            for y in (0, ph.NET_Y-ph.KITCHEN, ph.NET_Y+ph.KITCHEN, ph.COURT_L):
                self.line3((-hw, y, 0), (hw, y, 0), LINE)
            self.line3((0, 0, 0), (0, ph.NET_Y-ph.KITCHEN, 0), LINE)
            self.line3((0, ph.NET_Y+ph.KITCHEN, 0), (0, ph.COURT_L, 0), LINE)
        else:
            for y in (0, kitchen_y):
                self.line3((-hw, y, 0), (hw, y, 0), LINE)
            self.line3((0, 0, 0), (0, kitchen_y, 0), LINE)
        for x in (-hw, hw):
            self.line3((x, 0, 0), (x, far, 0), LINE)
        if self.landing:
            p = self.cam.project((self.landing[0], self.landing[1], 0))
            if p:
                pygame.draw.circle(s, ACCENT, p[:2], max(3, int(260/p[2])), 2)
        if self.mode == "net":
            self.draw_machine()
            if self.ball and self.ball.pos[1] > ph.NET_Y:
                self.draw_ball()
            self.draw_net()
            if self.ball and self.ball.pos[1] <= ph.NET_Y:
                self.draw_ball()
        else:
            self.draw_wall()
            if self.ball:
                self.draw_ball()
        self.draw_player()
        self.draw_hud()

    def draw_machine(self):
        x, y, z = ph.MACHINE
        self.poly([(x-.4, y, 0), (x+.4, y, 0), (x+.4, y, z), (x-.4, y, z)], (70, 70, 80))
        self.poly([(x-.25, y-.01, z), (x+.25, y-.01, z), (x+.15, y-.01, z+.35), (x-.15, y-.01, z+.35)], (200, 80, 60))

    def draw_net(self):
        hw = ph.COURT_HALF_W+.3
        mesh = self.cam.polygon([(-hw, ph.NET_Y, 0), (hw, ph.NET_Y, 0), (hw, ph.NET_Y, .914), (-hw, ph.NET_Y, .914)])
        if len(mesh) >= 3:
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.polygon(overlay, (15, 18, 24, 120), mesh)
            self.screen.blit(overlay, (0, 0))
        for i in range(-30, 31, 2):
            x = i/10*hw/3
            self.line3((x, ph.NET_Y, 0), (x, ph.NET_Y, .9), (60, 66, 78), 1)
        self.line3((-hw, ph.NET_Y, .914), (0, ph.NET_Y, ph.NET_H), LINE, 3)
        self.line3((0, ph.NET_Y, ph.NET_H), (hw, ph.NET_Y, .914), LINE, 3)
        for x in (-hw, hw):
            self.line3((x, ph.NET_Y, 0), (x, ph.NET_Y, .95), (200, 200, 210), 4)

    def draw_wall(self):
        y = ph.WALL_Y
        hw = ph.WALL_HALF_W
        self.poly([(-hw, y, 0), (hw, y, 0), (hw, y, ph.WALL_H), (-hw, y, ph.WALL_H)], WALL)
        self.line3((-hw, y-.01, ph.WALL_LINE), (hw, y-.01, ph.WALL_LINE), LINE, 3)
        for tx, tz, r in self.wall_targets:
            pts = [(tx+r*math.cos(a), y-.02, tz+r*math.sin(a)) for a in [i*math.pi/12 for i in range(24)]]
            self.poly(pts, (230, 90, 60))
            inner = [(tx+r*.5*math.cos(a), y-.03, tz+r*.5*math.sin(a)) for a in [i*math.pi/12 for i in range(24)]]
            self.poly(inner, (250, 230, 220))

    def draw_ball(self):
        b = self.ball
        shadow = self.cam.project((b.pos[0], b.pos[1], 0))
        if shadow:
            r = max(2, int(self.cam.focal*.045/shadow[2]))
            pygame.draw.ellipse(self.screen, (20, 30, 25), (shadow[0]-r, shadow[1]-r/2, 2*r, r))
        prev = None
        for i, p in enumerate(self.trail):
            q = self.cam.project(p)
            if q and prev:
                c = int(120*i/len(self.trail))
                pygame.draw.line(self.screen, (c+100, c+100, 60), prev, q[:2], 2)
            prev = q[:2] if q else None
        p = self.cam.project(b.pos)
        if p:
            r = max(3, int(self.cam.focal*ph.BALL_R/p[2]*1.4))
            pygame.draw.circle(self.screen, BALL, p[:2], r)
            pygame.draw.circle(self.screen, (150, 150, 30), p[:2], r, 1)

    def draw_player(self):
        """The player is a ground marker, an arm, and the live paddle (1.3x scale for readability)."""
        px, py = self.player
        side = 1 if (self.forehand == (self.handed == "right")) else -1
        ring = [(px+.35*math.cos(a), py+.25*math.sin(a), .01) for a in [i*math.pi/12 for i in range(24)]]
        self.poly(ring, (200, 220, 240), 2)
        # The paddle reaches to where the ball will be met, then follows through.
        rest = (px+side*.5, py+.3, 1.0)
        target = self.plan.pos if self.phase == "incoming" and self.plan else rest
        k = .25
        self.hand = [h+(t-h)*k for h, t in zip(self.hand, target)]
        hand = tuple(self.hand)
        if self.hit_time is not None:
            f = (time.monotonic()-self.hit_time)/.3
            if f < 1:
                hand = (hand[0]-side*.3*math.sin(math.pi*f), hand[1]+.6*math.sin(math.pi*f), hand[2]+.15*math.sin(math.pi*f))
        shoulder = self.cam.project((px+side*.2, py, 1.4))
        grip = self.cam.project(hand)
        if shoulder and grip:
            pygame.draw.line(self.screen, (210, 215, 225), shoulder[:2], grip[:2], 5)
        q = self.source.view_quaternion()
        if q is None:
            q = swing_animation_quaternion(getattr(self.source, "swing_started", None), self.forehand) or (1., 0., 0., 0.)
        to_world = lambda b: tuple(h+v for h, v in zip(hand, view_to_game(rotate_vector(q, tuple(1.3*c for c in b)))))
        normal = view_to_game(rotate_vector(q, (0, 0, 1)))
        toward_camera = normal[1] < 0
        face = (90, 220, 190) if toward_camera else (230, 150, 70)
        self.poly([to_world((x, y, .009 if toward_camera else -.009)) for x, y in PADDLE], face)
        self.poly([to_world((x, y, 0)) for x, y in HANDLE], (110, 80, 60))

    def text(self, font, message, color, pos, anchor="topleft"):
        surf = font.render(message, True, color)
        rect = surf.get_rect(**{anchor: pos})
        self.screen.blit(surf, rect)

    def draw_hud(self):
        mode = "FIRST TO {}".format(MATCH_POINTS) if self.mode == "net" else "WALL RALLY"
        self.text(self.mid, mode, TEXT, (24, 16))
        self.text(self.font, "Score {:,}".format(self.score), ACCENT, (24, 56))
        if self.mode == "net":
            self.text(self.font, "Streak {}   best {}".format(self.streak, self.best), TEXT, (24, 84))
            board = "YOU  {}  -  {}  MACHINE".format(*self.match)
            plate = pygame.Surface((440, 58), pygame.SRCALPHA)
            plate.fill((8, 12, 20, 190))
            self.screen.blit(plate, (W/2-220, 10))
            self.text(self.mid, board, TEXT, (W/2, 18), "midtop")
            if self.phase == "incoming" and self.call:
                shot, target = self.call
                side = "FOREHAND" if self.forehand else "BACKHAND"
                cue = "{}  ->  aim {}".format(shot.upper() or side, target.upper())
                self.text(self.font, cue, ACCENT, (W/2, 76), "midtop")
        else:
            self.text(self.font, "Rally {}   best {}".format(self.rally, self.best), TEXT, (24, 84))
        if self.mode == "wall" and self.phase == "incoming":
            self.text(self.mid, "FOREHAND" if self.forehand else "BACKHAND", ACCENT, (W/2, 20), "midtop")
        now = time.monotonic()
        y = H*.30
        for message, color, created in self.feedback:
            age = now-created
            if age < 1.6 and self.phase != "over":
                surf = self.big.render(message, True, color)
                surf.set_alpha(int(255*min(1, 2*(1.6-age))))
                self.screen.blit(surf, surf.get_rect(midtop=(W/2, y)))
                y += 60
        if self.phase == "incoming" and self.plan:
            remaining = self.strike_wall_time-now
            if remaining > 0:
                width = int(min(1., remaining/1.5)*300)
                pygame.draw.rect(self.screen, (40, 50, 70), (W/2-150, H-92, 300, 10), border_radius=4)
                pygame.draw.rect(self.screen, ACCENT, (W/2-150, H-92, width, 10), border_radius=4)
        detector = getattr(self.source, "detector", None)
        if detector is not None:
            # Live swing-speed meter: the tick marks where a swing starts counting.
            x, y, w = W-330, H-100, 300
            fill = int(w*min(1., detector.speed/1000))
            flash = time.monotonic()-self.meter_flash < .25
            pygame.draw.rect(self.screen, (40, 50, 70), (x, y, w, 10), border_radius=4)
            pygame.draw.rect(self.screen, GOOD if flash else (120, 170, 220), (x, y, fill, 10), border_radius=4)
            tick = x+int(w*detector.START_DPS/1000)
            pygame.draw.line(self.screen, ACCENT, (tick, y-4), (tick, y+14), 2)
            self.text(self.small, "SWING {:.0f} deg/s".format(detector.speed), (180, 200, 220), (x, y-24))
        band = pygame.Surface((W, 72), pygame.SRCALPHA)
        band.fill((8, 12, 20, 170))
        self.screen.blit(band, (0, H-72))
        self.text(self.small, self.last_shot, TEXT, (24, H-58))
        status = self.source.status if not getattr(self.source, "connected", True) or not self.source.anchored \
            else "{} connected".format(self.source.name)
        self.text(self.small, status, (180, 200, 220), (24, H-32))
        self.text(self.small, "1 match vs machine   2 wall   R ready   H handedness ({})   Esc quit".format(self.handed),
                  (150, 170, 190), (W-24, H-32), "topright")
        if self.phase == "over":
            won = self.match[0] > self.match[1]
            box = pygame.Surface((760, 220), pygame.SRCALPHA)
            box.fill((10, 14, 24, 225))
            self.screen.blit(box, (W/2-380, H/2-120))
            self.text(self.big, "YOU WIN!" if won else "MACHINE WINS", GOOD if won else BAD, (W/2, H/2-100), "midtop")
            self.text(self.mid, "{}  -  {}".format(*self.match), TEXT, (W/2, H/2-30), "midtop")
            if time.monotonic()-self.over_at > 1.5:
                self.text(self.font, "Swing (or press Space) to play again", ACCENT, (W/2, H/2+40), "midtop")
        if not self.source.anchored:
            box = pygame.Surface((760, 120), pygame.SRCALPHA)
            box.fill((10, 14, 24, 210))
            self.screen.blit(box, (W/2-380, H/2-60))
            self.text(self.mid, "Hold your paddle in the ready position", TEXT, (W/2, H/2-44), "midtop")
            self.text(self.font, "face toward the screen, then press GP15 or R and hold still for 1 s", ACCENT,
                      (W/2, H/2+6), "midtop")


def main():
    parser = argparse.ArgumentParser(description="PICOL-BALL target practice")
    parser.add_argument("--port", help="Pico serial port (default: auto-detect)")
    parser.add_argument("--keyboard", action="store_true", help="play with the keyboard")
    parser.add_argument("--demo", action="store_true", help="computer plays")
    parser.add_argument("--mode", choices=("net", "wall"), default="net")
    parser.add_argument("--frames", type=int, default=0, help="quit after N frames (testing)")
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("PICOL-BALL / target practice")
    rng = random.Random(args.seed)
    if args.demo:
        source = DemoBot(rng)
    elif args.keyboard:
        source = KeyboardInput()
    else:
        source = PaddleInput(args.port)
        if source.reader is None:
            source = KeyboardInput()
    game = Game(screen, source, args.mode, args.seed)
    clock = pygame.time.Clock()
    frames = 0
    running = True
    while running:
        dt = min(clock.tick_busy_loop(60)/1000, 1/20)  # tick() oversleeps on Windows timers
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                name = pygame.key.name(event.key)
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif name == "1":
                    game.set_mode("net")
                elif name == "2":
                    game.set_mode("wall")
                elif name == "r":
                    source.ready()
                elif name == "h":
                    game.handed = "left" if game.handed == "right" else "right"
                elif game.phase == "over" and name in ("space", "return") and time.monotonic()-game.over_at > 1.5:
                    game.new_match()
                elif isinstance(source, KeyboardInput):
                    source.key(name, bool(event.mod & pygame.KMOD_SHIFT))
        game.update(dt)
        game.draw()
        pygame.display.flip()
        frames += 1
        if args.frames and frames >= args.frames:
            running = False
    source.close()
    pygame.quit()
    return game


if __name__ == "__main__":
    main()
