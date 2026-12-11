"""pygame renderer: fixed third-person perspective over the player's shoulder, plus HUD.

Style: dark graphite HUD, ice-blue accent, amber = warning, red = error, green = success,
monospace digits. The court is a lit night court so the ball reads clearly.
"""
import math
from collections import Counter

import pygame

from . import config as C
from . import sky_art, venue_art
from .ball_spin import Spin
from .court_art import ball_art, head_art, jersey_art, resized, tint
from .game.physics import net_height
from .game.shots import preview
from .paddle import paddle_face_center

SURROUND = (31, 65, 69)
COURT = (39, 104, 149)
KITCHEN = (48, 124, 161)
LINE = (232, 238, 244)
NET = (20, 24, 30)
TEXT = (226, 232, 240)
MUTED = (140, 152, 168)
ICE = (120, 200, 255)
AMBER = (255, 184, 92)
RED = (255, 96, 96)
GREEN = (98, 222, 150)
BALL = (232, 245, 90)
PANEL = (18, 22, 28)
BORDER = (52, 60, 72)
FEEDBACK = {"good": GREEN, "warn": AMBER, "bad": RED}
SKIN = (255, 218, 190)
# Original chibi players: (shirt, hair, headband). Player 1 coral, Player 2 blue, CPU lavender.
FIGURE_STYLES = {1: ((255, 128, 112), (92, 58, 52), (255, 236, 120)),
                 2: ((96, 170, 255), (44, 52, 86), (255, 255, 255)),
                 "cpu": ((176, 146, 255), (70, 56, 96), (120, 230, 190))}
HIT_GRADES = ("PERFECT", "GOOD", "EARLY", "LATE", "SAVED!", "SERVE")
MISS_TEXTS = ("MISSED", "TOO EARLY")   # TOO EARLY: firmware before 2026-12-10 evening


def shot_result(message):
    """('hit', grade) after a completed hit, ('miss', 'MISS') after a missed return, else None.
    Timing is only ever reported for a hit; a miss is just a miss."""
    if message in HIT_GRADES:
        return "hit", message
    if message in MISS_TEXTS:
        return "miss", "MISS"
    return None


FIGURE_SIDE = 0.45   # body stands this far from the paddle, on the non-hitting side (right-handed)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(v):
    n = math.sqrt(_dot(v, v))
    return (v[0] / n, v[1] / n, v[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def play_mode(match):
    """(team, balls) for the desktop Match and the device state alike."""
    extra = getattr(match, "extra", None)
    if extra is not None:
        return extra.mode == "team", extra.balls
    return bool(getattr(match, "team", False)), getattr(match, "balls", 1)


def scene(match):
    """Near players, CPUs and balls to draw, for the desktop Match and the device state alike
    (plan M1-P2-doubles-two-balls). Seats: (paddle_pos, display_pose, contact_flash, index);
    balls: (ball, receiver, contact, seat, slot) for balls in play."""
    seats = [(tuple(match.paddle_pos), match.display_pose, match.contact_flash, 0)]
    cpus = [tuple(match.ai_pos)]
    extra = getattr(match, "extra", None)
    first_seat = 0
    second = None
    if extra is not None:                               # device snapshot
        first_seat = extra.seat[0]
        if extra.mode == "team":
            seats.append((tuple(extra.paddle2), extra.pose2, extra.flash2, 1))
            cpus.append(tuple(extra.cpu2))
        if extra.balls == 2:
            second = (extra.ball2, extra.receiver2, extra.contact2, extra.seat[1])
    elif hasattr(match, "seat_view"):                    # desktop Match
        first_seat = match.ball_seat
        if match.team:
            other = match.seat_view(1)
            seats.append((tuple(other["paddle_pos"]), other["display_pose"], other["contact_flash"], 1))
            cpus.append(tuple(match.cpu_pos(1)))
        if match.balls == 2:
            second = match.flight_view(1)
    balls = [(match.ball, match.receiver, match.contact, first_seat, 0)]
    if second is not None:
        balls.append((*second, 1))
    for ball, *_, slot in balls:
        if ball is not None:
            ball.slot = slot                            # spin state is keyed by slot (ball-spin brief)
    return seats, cpus, [b for b in balls if b[0] is not None]


class Camera:
    def __init__(self, width, height):
        self.pos = C.CAMERA_POS
        self.forward = _unit(_sub(C.CAMERA_TARGET, C.CAMERA_POS))
        self.right = _unit(_cross(self.forward, (0, 0, 1)))
        self.up = _cross(self.right, self.forward)
        self.cx, self.cy = width / 2, height / 2
        self.f = (height / 2) / math.tan(math.radians(C.CAMERA_FOV) / 2)

    def project(self, p):
        d = _sub(p, self.pos)
        z = _dot(d, self.forward)
        if z < 0.1:
            return None
        return (self.cx + self.f * _dot(d, self.right) / z, self.cy - self.f * _dot(d, self.up) / z, z)

    def scale(self, p, size):
        q = self.project(p)
        return None if q is None else (q[0], q[1], self.f * size / q[2])


SUPERSAMPLE = 2     # static court/net layers are drawn at 2x and smoothed down once


class Renderer:
    fit_viewport = False
    ss = 1              # line-width multiplier while drawing supersampled layers
    debug = False
    show_figures = True    # F3 toggles back to the paddle-only view (shared by all views)
    show_venue = True      # F4 toggles the stands, crowd and props (plan M1-P2-venue-audience)
    exit_hint = "Esc exit"  # the device game says "Esc menu": Esc returns to the mode menu

    def __init__(self, screen, *, fit_viewport=False):
        self.screen = screen
        self.w, self.h = screen.get_size()
        self.cam = Camera(self.w, self.h)
        self.fit_viewport = fit_viewport
        self.min_ball_radius = 4
        if fit_viewport:
            # Fit the near baseline to this pane, leaving room above and below for the HUD.
            right, bottom, _ = self.cam.project((C.COURT_W / 2, -C.HALF_L, 0))
            self.cam.f *= min(.45 * self.w / (right - self.cam.cx),
                              .32 * self.h / (bottom - self.cam.cy))
            self.min_ball_radius = max(5, round(min(self.w, self.h) / 90))
        self.font = pygame.font.SysFont("segoeui", 20)
        self.small = pygame.font.SysFont("segoeui", 16)
        self.big = pygame.font.SysFont("segoeui", 46, bold=True)
        self.mono = pygame.font.SysFont("consolas", 18)
        self.score_font = pygame.font.SysFont("consolas", 40, bold=True)
        self._static_layers()
        self._figure_motion = {}
        self._results, self._result_key, self._receiving = {}, None, []   # last hit or miss per seat

    @property
    def background(self):
        return self._venue if self.show_venue else self._plain

    def _static_layers(self):
        """Sky, court, net and venue never move: draw them once at double resolution and smooth them down."""
        target, camera, size = self.screen, self.cam, (self.w, self.h)
        self.cam = Camera(self.w * SUPERSAMPLE, self.h * SUPERSAMPLE)
        self.cam.f = camera.f * SUPERSAMPLE
        self.ss = SUPERSAMPLE
        try:
            sky = pygame.Surface((self.w * SUPERSAMPLE, self.h * SUPERSAMPLE))
            sky_art.draw(sky, self.cam)
            for venue in (False, True):
                self.screen = sky.copy()
                self.court(venue)
                layer = pygame.transform.smoothscale(self.screen, size)
                venue_art.hud_scrim(layer)
                if venue:
                    self._venue = layer
                else:
                    self._plain = layer
            self._crowd = venue_art.crowd_overlays(self, size, SUPERSAMPLE)
            self.screen = pygame.Surface((self.w * SUPERSAMPLE, self.h * SUPERSAMPLE), pygame.SRCALPHA)
            self.net()
            self.net_layer = pygame.transform.smoothscale(self.screen, size)
        finally:
            self.screen, self.cam, self.ss = target, camera, 1

    def backdrop(self, match=None, now=0.0, any_point=False):
        """Court and venue, with the crowd reacting to a decided point."""
        self.screen.blit(self.background, (0, 0))
        if self.show_venue:
            for layer, topleft in venue_art.active_overlays(self._crowd, venue_art.reaction(match, now, any_point)):
                self.screen.blit(layer, topleft)

    # ---- primitives ----
    def poly(self, points, color, surface=None):
        pts = [self.cam.project(p) for p in points]
        if all(pts):
            pygame.draw.polygon(surface or self.screen, color, [(p[0], p[1]) for p in pts])

    def line(self, a, b, color, width=2):
        pa, pb = self.cam.project(a), self.cam.project(b)
        if pa and pb:
            pygame.draw.line(self.screen, color, pa[:2], pb[:2], width * self.ss)

    def text(self, text, pos, font=None, color=TEXT, anchor="topleft"):
        surf = (font or self.font).render(text, True, color)
        rect = surf.get_rect(**{anchor: pos})
        self.screen.blit(surf, rect)
        return rect

    def panel(self, rect, alpha=210):
        surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        surf.fill((*PANEL, alpha))
        self.screen.blit(surf, rect.topleft)
        pygame.draw.rect(self.screen, BORDER, rect, 1, border_radius=6)

    # ---- scene ----
    def court(self, venue=False):
        hw, hl = C.COURT_W / 2, C.HALF_L
        if venue:
            venue_art.draw_ground(self)
        self.poly([(-hw - 3, -hl - 3, 0), (hw + 3, -hl - 3, 0), (hw + 3, hl + 3, 0), (-hw - 3, hl + 3, 0)], SURROUND)
        # Painted zones share one broad pool of light across the playing surface.
        for start, end, paint in ((-hl, -C.KITCHEN, COURT), (-C.KITCHEN, C.KITCHEN, KITCHEN),
                                  (C.KITCHEN, hl, COURT)):
            for row in range(40):
                y = start + (end-start)*row/40
                next_y = start + (end-start)*(row+1)/40
                light = 1.06 - .18*((y+hl*.18)/hl)**2
                self.poly([(-hw,y,0),(hw,y,0),(hw,next_y,0),(-hw,next_y,0)], tint(paint,light))
        fence_y = hl + 2.8
        if venue:
            venue_art.draw_back_stands(self)
        self.poly([(-hw-3,fence_y,0),(hw+3,fence_y,0),(hw+3,fence_y,1.45),
                   (-hw-3,fence_y,1.45)], (31, 54, 66))
        for i in range(9):
            x = (hw+3)*(i/4-1)
            self.line((x,fence_y,0),(x,fence_y,1.48),(64, 89, 99),2)
        for z in (.12, 1.42):
            self.line((-hw-3,fence_y,z),(hw+3,fence_y,z),(71, 96, 105),2)
        if venue:
            venue_art.draw_banner(self)
            venue_art.draw_side_stands(self)
            venue_art.draw_props(self)
        for a, b in (((-hw, -hl), (hw, -hl)), ((-hw, hl), (hw, hl)), ((-hw, -hl), (-hw, hl)),
                     ((hw, -hl), (hw, hl)), ((-hw, -C.KITCHEN), (hw, -C.KITCHEN)),
                     ((-hw, C.KITCHEN), (hw, C.KITCHEN)), ((0, -hl), (0, -C.KITCHEN)), ((0, C.KITCHEN), (0, hl))):
            self.line((a[0], a[1], 0), (b[0], b[1], 0), LINE, 2)

    def net(self):
        xs = [C.NET_POST_X * (i / 10 * 2 - 1) for i in range(11)]
        top = [(x, 0, net_height(x)) for x in xs]
        self.poly([(-C.NET_POST_X, 0, 0), (C.NET_POST_X, 0, 0), *reversed(top)], (*NET, 150))
        for i in range(1, 52):
            x = C.NET_POST_X * (i/26 - 1)
            self.line((x,0,.035),(x,0,net_height(x)),(38,57,64,175),1)
        for i in range(1, 8):
            for a, b in zip(top, top[1:]):
                self.line((a[0],0,a[2]*i/8),(b[0],0,b[2]*i/8),(43,58,68,165),1)
        for a, b in zip(top, top[1:]):
            self.line(a, b, LINE, 3)
        for x in (-C.NET_POST_X, C.NET_POST_X):
            self.line((x, 0, 0), (x, 0, C.NET_H_SIDE + 0.02), (90, 96, 108), 5)
            self.line((x-.025, 0, 0), (x-.025, 0, C.NET_H_SIDE + .02), (167,184,192), 1)

    def shadow(self, pos, radius, alpha=90):
        p = self.cam.scale((pos[0], pos[1], 0.0), radius)
        if p:
            rx, ry = max(2, p[2] * 1.4), max(1, p[2] * 0.55)
            surf = pygame.Surface((rx * 2 + 2, ry * 2 + 2), pygame.SRCALPHA)
            for i in range(6):
                area = surf.get_rect().inflate(-round(rx*i*.16), -round(ry*i*.16))
                pygame.draw.ellipse(surf, (9,19,29, round(alpha*(i+1)/6)), area)
            self.screen.blit(surf, (p[0] - rx, p[1] - ry))

    def opponent(self, x, y):
        self.shadow((x, y, 0), 0.35, 70)
        body = [(x - 0.22, y, 0.0), (x + 0.22, y, 0.0), (x + 0.2, y, 1.35), (x - 0.2, y, 1.35)]
        self.poly(body, (60, 70, 86))
        head = self.cam.scale((x, y, 1.6), 0.15)
        if head:
            pygame.draw.circle(self.screen, (86, 98, 116), head[:2], max(2, head[2]))
        self.line((x + 0.25, y, 1.0), (x + 0.45, y - 0.1, 1.25), (170, 120, 80), 4)

    @staticmethod
    def _mood(match, now):
        """Near player's reaction to its own hit or to the point: ('happy' | 'sad' | None, age s)."""
        point = match.state in ("point", "over")
        if not match.feedback or not (point or match.receiver == "ai"):
            return None, 0.0
        _, kind, until = match.feedback
        age = now - (until - (C.POINT_PAUSE if point else 1.4))
        if age < 0 or now > until:
            return None, 0.0
        return ("happy" if kind == "good" else "sad" if kind == "bad" else None), age

    def figure(self, key, foot, style, now, *, facing=False, grip=None, mood=None, mood_age=0.0, hit=False):
        """Cute player standing at `foot` (court metres). Draw it before its paddle; the arm reaches `grip`."""
        self._figure_arm = None
        if not self.show_figures:
            return
        shirt, hair, band = FIGURE_STYLES[style]
        last = self._figure_motion.get(key)
        speed, phase = 0.0, 0.0
        if last:
            dt = max(1e-3, now - last[1])
            speed = min(6.0, math.dist(foot[:2], last[0][:2]) / dt) if 0 < now - last[1] < .5 else 0.0
            phase = last[2] + speed * dt * 7.0
            vx = (foot[0] - last[0][0]) / dt if 0 < now - last[1] < .5 else 0.0
        else:
            vx = 0.0
        self._figure_motion[key] = (foot, now, phase)
        lean = max(-.08, min(.08, vx * .03))
        hop = .14 * math.sin(math.pi * min(1.0, mood_age / .45)) if mood == "happy" and mood_age < .45 else 0.0
        bob = .015 * math.sin(now * 2 * math.pi * 1.6) + hop - (.05 if mood == "sad" else 0.0)
        x, y = foot[0], foot[1]
        self.shadow((x, y, 0), 0.32, 70)
        # Legs swing while running toward the ball.
        stride = .1 * math.sin(phase) if speed > .25 else 0.0
        for side, sign in ((-.09, 1), (.09, -1)):
            hip = self.cam.project((x + side + lean * .5, y, .42 + bob))
            toe = self.cam.project((x + side, y + sign * stride, .03 + hop + max(0.0, sign * stride) * .4))
            width = self.cam.scale((x, y, .2), .085)
            if hip and toe and width:
                pygame.draw.line(self.screen, (60, 66, 86), hip[:2], toe[:2], max(3, int(width[2])))
                shoe = pygame.Rect(0, 0, max(5, width[2]*2.2), max(3, width[2]*1.25))
                shoe.center = toe[:2]
                pygame.draw.ellipse(self.screen, (41, 51, 65), shoe.move(0, 1))
                pygame.draw.ellipse(self.screen, (208, 218, 219), shoe)
        squash = (1.12, .9) if hit else (1.0, 1.0)
        body = self.cam.scale((x + lean, y, .68 + bob), .25)
        if not body:
            return
        bw, bh = body[2] * 2 * squash[0], body[2] * 2.35 * squash[1]
        rect = pygame.Rect(0, 0, max(4, bw), max(4, bh))
        rect.center = body[:2]
        hand_side = -1 if facing else 1
        # The free arm swings opposite the stepping leg, behind the jersey.
        sleeve = (rect.centerx - hand_side*bw*.37, rect.top + bh*.24)
        elbow = (sleeve[0] - hand_side*bw*.16, sleeve[1] + bh*.31)
        wrist = (elbow[0] - hand_side*bw*.06, elbow[1] + bh*(.18+stride))
        arm_width = max(2, round(bw*.19))
        pygame.draw.lines(self.screen,(224,167,136),False,(sleeve,elbow,wrist),arm_width)
        pygame.draw.aacircle(self.screen,SKIN,wrist,arm_width*.62)
        torso = resized(jersey_art(shirt, facing), rect.width, rect.height)
        self.screen.blit(torso, rect)
        head = self.cam.scale((x + lean * 1.4, y, 1.24 + bob), .3)
        if not head:
            return
        diameter = max(10, round(head[2] * 128 / 55))
        portrait = resized(head_art(hair, band, facing, mood), diameter, diameter)
        self.screen.blit(portrait, portrait.get_rect(center=head[:2]))
        if grip:
            shoulder = self.cam.project((x + lean + hand_side*.2, y, .9 + bob))
            # body[2] is pixels per 0.25 m: beyond about 1 m of reach the paddle is chasing alone.
            if shoulder and math.dist(shoulder[:2], grip) <= body[2] * 4:
                self._figure_arm = (shoulder[:2], grip, max(3, int(body[2] * .38)))

    def figure_arm(self):
        """Arm and hand over the paddle handle; call right after the paddle is drawn."""
        if self.show_figures and getattr(self, "_figure_arm", None):
            shoulder, grip, width = self._figure_arm
            elbow = ((shoulder[0]+grip[0])*.5, (shoulder[1]+grip[1])*.5 + width*.8)
            pygame.draw.line(self.screen,(215,156,128),shoulder,elbow,width)
            pygame.draw.aacircle(self.screen,(227,173,143),elbow,width*.5)
            pygame.draw.line(self.screen,SKIN,elbow,grip,max(2,round(width*.78)))
            pygame.draw.aacircle(self.screen, SKIN, grip, max(3, int(width * .8)))
            pygame.draw.aacircle(self.screen, (220, 170, 150), grip, max(3, int(width * .8)), 1)
            self._figure_arm = None

    def timing_ring(self, match, now, flight=None, label=None):
        """A ring closes onto the incoming ball at the ideal swing moment. `flight` is
        (ball, receiver, contact) for a second ball; `label` names its player in 2v2."""
        ball, receiver, contact = flight or (match.ball, match.receiver, match.contact)
        if (match.state != "rally" or receiver != "player" or not contact or ball is None
                or match.waiting_serve or match.paused):
            return
        remaining = contact[0] + C.SWING_TIMING_OFFSET_S - now
        if not -.12 < remaining < C.TIMING_RING_S:
            return
        p = self.cam.scale(ball.pos, C.BALL_R * 1.8)
        if not p:
            return
        r = max(self.min_ball_radius, p[2])
        if label:
            self.text(label, (p[0], p[1] - r - 14), self.small, TEXT, "midbottom")
        if remaining <= C.PERFECT_WINDOW:
            pygame.draw.circle(self.screen, GREEN, p[:2], r + 6, 3)
            return
        progress = remaining / C.TIMING_RING_S
        color = AMBER if remaining > C.GOOD_WINDOW else ICE
        pygame.draw.circle(self.screen, color, p[:2], r + 6 + 46 * progress, 2)

    def ball(self, ball, highlight):
        if ball is None:
            return
        pts = [self.cam.project(p) for p in ball.trail]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            if a and b:
                shade = int(60 + 140 * i / max(1, len(pts)))
                pygame.draw.line(self.screen, (shade, shade, 80), a[:2], b[:2], 2)
        self.shadow(ball.pos, C.BALL_R * 1.6)
        p = self.cam.scale(ball.pos, C.BALL_R * 1.8)      # drawn larger than life so it reads far away
        if p:
            r = max(self.min_ball_radius, p[2])
            if highlight:
                pygame.draw.aacircle(self.screen, GREEN, p[:2], r + 7, 2)
            diameter = max(2, round(2*r))
            if not hasattr(self, '_ball_spins'):
                self._ball_spins = {}
            slot = getattr(ball, 'slot', 0)
            if slot not in self._ball_spins:
                self._ball_spins[slot] = Spin()
            orientation = self._ball_spins[slot].update(ball.pos, C.BALL_R)
            art = ball_art(orientation, self.cam.right, self.cam.up, self.cam.forward)
            sprite = pygame.transform.smoothscale(art, (diameter, diameter))
            self.screen.blit(sprite, sprite.get_rect(center=p[:2]))

    def _paddle_projection(self, pos, normal, head):
        pos = paddle_face_center(pos, head)
        side = _cross(head, normal)
        hw, length = C.PADDLE_DRAW_HALF_WIDTH, C.PADDLE_DRAW_LENGTH
        outline = ((-hw, 0), (hw, 0), (hw, length * 0.8), (hw * 0.7, length),
                   (-hw * 0.7, length), (-hw, length * 0.8))
        depth = C.PADDLE_DRAW_HALF_DEPTH
        vertices = [(u, v, w) for w in (depth, -depth) for u, v in outline]
        vertices.extend(((0, 0, 0), (0, -C.PADDLE_DRAW_HANDLE, 0), (0, length * 0.5, depth),
                         (0, length * 0.5, C.PADDLE_DRAW_NORMAL_LENGTH)))

        scale = 1.0
        if self.fit_viewport:
            projected_width = self.cam.scale(pos, 2 * hw)
            if projected_width:
                ball_radius = max(self.min_ball_radius, self.cam.scale(pos, C.BALL_R * 1.8)[2])
                scale = max(1.15, 2.5 * ball_radius / projected_width[2])

        def project_at(anchor):
            return [self.cam.project(tuple(p + scale * (u * s + (v - C.PADDLE_DRAW_CONTACT_OFFSET) * h + w * n)
                                           for p, s, h, n in zip(anchor, side, head, normal)))
                    for u, v, w in vertices]

        points = project_at(pos)
        if any(point is None for point in points):
            points = project_at((0, C.PLAYER_Y, C.CONTACT_Z))
        return points, [(p[0], p[1]) for p in points]

    def paddle(self, pos, normal, head, flash, show_normal=None):
        projected, points = self._paddle_projection(pos, normal, head)
        front = (0, 1, 2, 3, 4, 5)
        back = (6, 7, 8, 9, 10, 11)
        faces = [(front, GREEN if flash > 0 else (88, 196, 168)),
                 (back, GREEN if flash > 0 else (85, 138, 197))]
        for first, second in zip(front, front[1:] + front[:1]):
            faces.append(((first, second, second + 6, first + 6), tint((89, 115, 125), .65 + .42 * (1 - first / len(front)))))
        faces.sort(key=lambda face: sum(projected[i][2] for i in face[0]) / len(face[0]), reverse=True)
        pygame.draw.line(self.screen, (120, 84, 60), points[12], points[13], 7)
        for indices, color in faces:
            polygon = [points[i] for i in indices]
            pygame.draw.polygon(self.screen, color, polygon)
            pygame.draw.aalines(self.screen, (38, 62, 69), True, polygon)
        if self.debug if show_normal is None else show_normal:   # face normal: Motion Lab and F1 only
            pygame.draw.line(self.screen, ICE, points[14], points[15], 2)
            pygame.draw.circle(self.screen, ICE, points[15], 3)
        return tuple(a + (b - a) * .7 for a, b in zip(points[12], points[13]))   # grip on the handle

    def aim_preview(self, contact, yaw, loft, show_arc, stroke=None, serve=False, gravity=None):
        arc, target, lands_in, clears = preview(contact, yaw, loft, stroke=stroke, serve=serve, gravity=gravity)
        color = GREEN if lands_in and clears else AMBER if lands_in else RED
        if show_arc:
            pts = [self.cam.project(p) for p in arc[::2]]
            for p in pts:
                if p:
                    pygame.draw.circle(self.screen, color, p[:2], 2)
        ring = [self.cam.project((target[0] + 0.3 * math.cos(a), target[1] + 0.3 * math.sin(a), 0.01))
                for a in (i * math.pi / 12 for i in range(24))]
        if all(ring):
            pygame.draw.lines(self.screen, color, True, [p[:2] for p in ring], 2)

    def control_buttons(self, paddle, match):
        labels = [("start", "Start  Enter"), ("pause", "Resume  P" if match.user_paused else "Pause  P"),
                  ("recenter", "Neutral  R" if paddle.label == "DEMO" else "Recenter  R"),
                  ("reset", "Reset  Backspace")]
        if paddle.label != "DEMO":
            labels.insert(2, ("calibrate", "Calibrate  C"))
        width, gap = 144, 10
        left = (self.w - len(labels) * (width + gap) + gap) // 2
        return [(action, label, pygame.Rect(left + i * (width + gap), self.h - 63, width, 36))
                for i, (action, label) in enumerate(labels)]

    def action_at(self, pos, paddle, match):
        return next((action for action, _, rect in self.control_buttons(paddle, match)
                     if rect.collidepoint(pos)), None)

    def result_chip(self, stroke, grade, speed, pos, anchor="bottomleft", who=""):
        """Last completed hit (stroke, timing grade, speed) or MISS. Misses carry no timing grade.
        `who` ("P1", "P2") prefixes the label in 2v2."""
        miss = grade == "MISS"
        color = RED if miss else GREEN if grade in ("PERFECT", "GOOD", "SERVE") else AMBER
        parts = [] if miss or not stroke else [stroke.title()]
        parts.append(grade)
        if speed and not miss:
            parts.append("{:.0f} km/h".format(speed))
        label = self.small.render(" ".join(filter(None, (who, "LAST" if miss else "LAST HIT"))), True, MUTED)
        value = self.font.render("  ·  ".join(parts), True, color)
        rect = pygame.Rect(0, 0, max(label.get_width(), value.get_width()) + 28, 58)
        setattr(rect, anchor, pos)
        self.panel(rect, 190)
        pygame.draw.rect(self.screen, color, (rect.x, rect.y + 10, 3, rect.h - 20), border_radius=2)
        self.screen.blit(label, (rect.x + 14, rect.y + 7))
        self.screen.blit(value, (rect.x + 14, rect.y + 25))

    def _track_result(self, match, paddle):
        """Remember the last hit or miss per seat. In 2v2 the hitter is the seat whose paddle
        flash is freshest; a miss belongs to the seat whose ball stopped coming to it."""
        seats, _, balls = scene(match)
        receiving = [seat for _, receiver, _, seat, _ in balls if receiver == "player"]
        previous, self._receiving = self._receiving, receiving
        if not match.feedback or tuple(match.feedback[::2]) == self._result_key:
            return
        self._result_key = tuple(match.feedback[::2])
        result = shot_result(match.feedback[0])
        if result is None:
            return
        kind, grade = result
        if kind == "hit":
            seat = max(seats, key=lambda s: s[2])[3]
        else:
            gone = list((Counter(previous) - Counter(receiving)).elements())
            seat = (gone or previous or [0])[0]
        stroke = getattr(match, "stroke", None) or (paddle.stroke if seat == 0 else getattr(paddle, "stroke2", None))
        speed = match.last_shot[2] * 3.6 if kind == "hit" and match.last_shot else None
        self._results[seat] = (stroke if kind == "hit" else None, grade, speed)

    def banner(self, message, color, now, until):
        """One large bold message below the court, fading out at `until`."""
        surf = self.big.render(message, True, color)
        y, room = self._grade_slot()
        if surf.get_height() > room:                    # a tight split or 2v2 view: shrink to fit
            surf = pygame.transform.smoothscale_by(surf, max(.55, room / surf.get_height()))
        if surf.get_width() > self.w - 24:              # and keep it inside a narrow half
            surf = pygame.transform.smoothscale_by(surf, (self.w - 24) / surf.get_width())
        surf.set_alpha(int(255 * max(0.0, min(1.0, (until - now) / .35))))
        self.screen.blit(surf, surf.get_rect(center=(self.w // 2, y)))

    def _grade_slot(self):
        """(center y, height) of the space below the court, between the near baseline and the
        control buttons, so the timing grade never covers the far side."""
        buttons = self.h - 63
        baseline = self.cam.project((0, -C.HALF_L, 0))
        top = buttons - 90 if baseline is None else min(buttons - 40, baseline[1] + 8)
        return round((top + buttons) / 2), buttons - top - 6

    def hud(self, match, paddle, now, debug, display_pose):
        # Top bar: title and status, score, rally.
        self.text("PICOL / BALL", (26, 18), self.font, ICE)
        status = "Keyboard practice" if paddle.label == "DEMO" else paddle.status_line
        if getattr(getattr(paddle,"training",None),"database_mode",False) and paddle.ready:
            trainer = paddle.training
            status = "Database: {} actions / {} examples / {}".format(len(trainer.profile.limits),len(trainer.profile.templates),"active" if trainer.activated else "inactive")
        self.text(status[:65], (26, 47), self.small, GREEN if paddle.ready else AMBER)
        score = self.score_font.render("{}  :  {}".format(match.score["player"], match.score["ai"]), True, TEXT)
        box = score.get_rect(midtop=(self.w // 2, 14)).inflate(44, 10)
        self.panel(box, 170)
        self.screen.blit(score, score.get_rect(center=box.center))
        team, balls = play_mode(match)
        self.text("YOU" if not team else "P1 + P2", (box.left - 14, box.centery), self.small, MUTED, "midright")
        self.text("CPU" if not team else "CPUs", (box.right + 14, box.centery), self.small, MUTED, "midleft")
        self.text("RALLY  {}     BEST  {}".format(match.rally, match.best_rally),
                  (self.w - 26, 25), self.font, TEXT, "topright")
        if team:    # teammates take turns when their team regains the serve (Game::serve_seat)
            seat = (match.score["player"] + match.score["ai"]) // 4 % 2
            serve = "P{} serves".format(seat + 1) if match.server == "player" else "CPUs serve"
        else:
            serve = "Your serve" if match.server == "player" else "CPU serves"
        if balls == 2:
            serve += "  /  2 balls"
        self.text(serve, (self.w - 26, 54), self.small, MUTED, "topright")
        # One large message: the timing grade after a hit, MISSED, or the point result.
        if match.feedback and now < match.feedback[2]:
            message, kind, until = match.feedback
            self.banner("MISSED" if message in MISS_TEXTS else message, FEEDBACK[kind], now, until)
        prompt = None
        if not paddle.ready:
            prompt = paddle.status_line
        elif hasattr(paddle, "game_ready") and not paddle.game_ready:
            prompt = "Train and activate a motion profile / press T"
        elif match.paused:
            prompt = "Paused  /  press P to resume"
        elif match.state in ("ready", "over"):
            prompt = "Ready when you are  /  press Enter"
        elif match.waiting_serve:
            prompt = "P{}: swing to serve".format(seat + 1) if team else "Swing to serve"
        if prompt:   # under the score bar, on a panel, clear of the far players in every zoom
            surf = self.font.render(prompt, True, TEXT)
            rect = surf.get_rect(midtop=(self.w // 2, 78))
            self.panel(rect.inflate(24, 8), 170)
            self.screen.blit(surf, rect)
        self._track_result(match, paddle)
        for seat, result in self._results.items():          # P1 bottom left; P2 (2v2) bottom right
            corner, anchor = ((24, self.h - 66), "bottomleft") if seat == 0 else ((self.w - 24, self.h - 66), "bottomright")
            self.result_chip(*result, corner, anchor, "P{}".format(seat + 1) if team else "")
        mouse = pygame.mouse.get_pos()
        for action, label, rect in self.control_buttons(paddle, match):
            fill = (48, 88, 108) if rect.collidepoint(mouse) else PANEL
            if action == "start":
                fill = (32, 100, 115)
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            pygame.draw.rect(self.screen, BORDER, rect, 1, border_radius=8)
            self.text(label, rect.center, self.small, TEXT, "center")
        hint = "1-5 stroke  |  Space swing" if paddle.label == "DEMO" else "T Motion Lab  |  R ready pose  |  C calibrate"
        self.text(hint + "  |  F3 figures  |  F4 venue  |  F11 full screen  |  F1 diagnostics  |  " + self.exit_hint,
                  (self.w // 2, self.h - 12),
                  self.small, MUTED, "center")
        if debug:
            face, head = paddle.display_pose
            lines = ["{}  /  {}  /  bounce {}".format(match.state, match.receiver, match.bounced),
                     "heat {:.0f}%  ball {:.2f}x  CPU miss {:.0f}%".format(
                         match.rally_intensity * 100, match.flight_speed_scale / C.BALL_SPEED_SCALE,
                         match.cpu_miss_chance * 100),
                     "style label: {}".format(getattr(paddle, "detection_status", "") or "-"),
                     "rate {:.0f} dps".format(paddle.rate_dps),
                     "IMU face {:+.2f} {:+.2f} {:+.2f}".format(*face),
                     "head {:+.2f} {:+.2f} {:+.2f}".format(*head)]
            if hasattr(paddle, "fusion"):
                accel = paddle.accel_g
                lines.append("accel {:+.2f} {:+.2f} {:+.2f}".format(*accel) if accel else "Waiting for IMU")
                lines.append("swings {} / rejected {}".format(paddle.swing_count, paddle.rejected))
            if paddle.stats:
                lines.append("Pico {} Hz / missed {}".format(paddle.stats.sample_hz, paddle.stats.missed))
            width = max(self.mono.size(line)[0] for line in lines) + 24
            rect = pygame.Rect(self.w - width - 24, 205, width, 24 * len(lines) + 16)
            self.panel(rect)
            for i, line in enumerate(lines):
                self.text(line, (rect.x + 12, rect.y + 8 + i * 24), self.mono, MUTED)

    def draw(self, match, paddle, now, debug=False):
        self.debug = debug
        self.backdrop(match, now)
        seats, cpus, balls = scene(match)
        team = len(seats) > 1
        for index, pos in enumerate(cpus):
            if self.show_figures:
                self.cpu_figure(match, now, pos, ("cpu", index))
            else:
                self.opponent(*pos)
        for ball, *_ in balls:
            if ball.pos[1] > 0:
                self.ball(ball, False)
        self.screen.blit(self.net_layer, (0, 0))
        contact = match.contact[1] if (match.receiver == "player" and match.contact) else tuple(match.paddle_pos)
        if debug and paddle.ready and match.receiver == "player" and match.contact:
            self.aim_preview(contact, 0, 0, match.receiver == "player", paddle.stroke, match.waiting_serve, match.shot_gravity)
        display_pose = match.display_pose
        mood, age = self._mood(match, now)
        for pos, pose, flash, index in seats:
            grip = self._paddle_grip(pos, *pose)
            self.figure(("near", index), self.near_foot(pos), index + 1, now, grip=grip, mood=mood,
                        mood_age=age, hit=flash > C.CONTACT_RECOVERY_S)
            self.paddle(pos, *pose, flash)
            self.figure_arm()
        if match.contact_flash > C.CONTACT_RECOVERY_S and match.impact_position:
            hit = self.cam.project(match.impact_position)
            if hit:
                pygame.draw.circle(self.screen, ICE, hit[:2], 9, 2)
        for ball, *_ in balls:
            if ball.pos[1] <= 0:
                self.ball(ball, False)
        for ball, receiver, contact, seat, _ in balls:
            self.timing_ring(match, now, (ball, receiver, contact), "P{}".format(seat + 1) if team else None)
        self.hud(match, paddle, now, debug, display_pose)

    # Feet stay near the baseline so a deep chase never hides the figure under the HUD;
    # the arm stretches to the paddle instead.
    @staticmethod
    def near_foot(paddle_pos):
        x = max(-C.COURT_W / 2 - .6, min(C.COURT_W / 2 + .6, paddle_pos[0] - FIGURE_SIDE))
        return (x, max(-C.HALF_L - .2, paddle_pos[1] - .25), 0.0)

    @staticmethod
    def far_foot(paddle_pos):
        x = max(-C.COURT_W / 2 - .6, min(C.COURT_W / 2 + .6, paddle_pos[0] + FIGURE_SIDE))
        return (x, min(C.HALF_L + .2, paddle_pos[1] + .25), 0.0)

    def _paddle_grip(self, pos, normal, head):
        _, points = self._paddle_projection(pos, normal, head)
        return tuple(a + (b - a) * .7 for a, b in zip(points[12], points[13]))

    def cpu_figure(self, match, now, pos=None, key="cpu"):
        x, y = pos or match.ai_pos
        foot = (x + FIGURE_SIDE * .8, y + .15, 0.0)
        mood, age = None, 0.0
        if match.state in ("point", "over") and match.feedback:
            mood = "happy" if match.feedback[1] == "bad" else "sad"   # the player's loss is the CPU's win
            age = now - (match.feedback[2] - C.POINT_PAUSE)
        hand = self.cam.project((x, y, 1.0))
        self.figure(key, foot, "cpu", now, facing=True, grip=hand[:2] if hand else None, mood=mood, mood_age=age)
        head = self.cam.scale((x, y, 1.32), .17)
        if hand and head:
            # A small paddle held up in the CPU's hand.
            rect = pygame.Rect(0, 0, head[2] * 1.5, head[2] * 1.9)
            rect.center = head[:2]
            pygame.draw.line(self.screen, (120, 84, 60), hand[:2], rect.center, max(2, int(head[2] / 4)))
            pygame.draw.ellipse(self.screen, (85, 138, 197), rect)
            pygame.draw.ellipse(self.screen, (20, 40, 44), rect, 1)
        self.figure_arm()

    def training_screen(self, trainer, paddle, now):
        """Guided collection with visible live orientation and explicit human labels."""
        self.screen.blit(self.background,(0,0))
        self.panel(pygame.Rect(20,18,820,self.h-36))
        self.text('MOTION LAB', (42,34), self.font, ICE)
        self.text(paddle.status_line[:88], (42,68), self.small, GREEN if paddle.ready else AMBER)
        title = '{}  /  {}  /  {}'.format(trainer.label.upper(),trainer.split.upper(),trainer.state.upper())
        self.text(title, (42,102), self.font, TEXT)
        self.text('Key   Motion                      Train     Validation', (42,142),self.mono,MUTED)
        for i,label in enumerate(C.MOTION_ACTIONS):
            color = ICE if label==trainer.label else TEXT
            counts = [trainer.counts(label,split) for split in ('train','validation')]
            targets = [trainer.target(label,split) for split in ('train','validation')]
            self.text('{}     {:12s}              {:2d}/{:<2d}      {:2d}/{:<2d}'.format(i+1,label,counts[0],targets[0],counts[1],targets[1]),
                      (42,172+25*i),self.mono,color)
        if trainer.state in ('countdown','recording'):
            if trainer.state=='countdown':
                cue = 'READY IN {:.1f}'.format(trainer.progress)
            elif trainer.progress > C.MOTION_CAPTURE_S-C.MOTION_QUIET_LEAD_S:
                cue = 'HOLD STILL'
            else:
                cue = 'GO  /  {:.1f}s'.format(trainer.progress)
            self.text(cue,(1040,180),self.font,GREEN,'center')
        self.text('LIVE PADDLE',(1040,120),self.font,ICE,'center')
        self.text('Rotate your wrist naturally',(1040,152),self.small,MUTED,'center')
        game_camera = self.cam
        self.cam = Camera(self.w,self.h)
        self.cam.pos = (3.8,-7.8,1.7)
        self.cam.forward = _unit(_sub((3.8,-5.5,1.1),self.cam.pos))
        self.cam.right = _unit(_cross(self.cam.forward,(0,0,1)))
        self.cam.up = _cross(self.cam.right,self.cam.forward)
        self.cam.cx,self.cam.cy,self.cam.f = 1040,350,650
        try:
            self.paddle((3.8,-5.5,1.2),*paddle.display_pose,0,show_normal=True)
        finally:
            self.cam = game_camera
        trial = trainer.current or trainer.review
        if trial and len(trial['rows'])>1:
            from .fusion import norm
            rows = trial['rows']
            rates = [norm(row[1:4]) for row in rows]
            peak = max(1,max(rates))
            duration = max(1,rows[-1][0]-rows[0][0])
            points = [(880+320*(row[0]-rows[0][0])/duration,590-80*rate/peak) for row,rate in zip(rows,rates)]
            pygame.draw.lines(self.screen,ICE,False,points,2)
            self.text('Motion trace / peak {:.0f} dps'.format(peak),(1040,614),self.small,MUTED,'center')
        words = trainer.message.split()
        lines, line = [], ''
        for word in words:
            trial = (line+' '+word).strip()
            if self.small.size(trial)[0] > 770:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        for i,line in enumerate(lines[:3]):
            self.text(line,(42,411+i*21),self.small,AMBER)
        if trainer.report:
            r = trainer.report
            delays = r['delays_ms']
            summary = 'Validation {}/{} correct | false triggers {} | max delay {:.0f} ms'.format(r['correct'],r['total'],r['false_triggers'],max(delays,default=0))
            self.text(summary,(42,480),self.small,GREEN if trainer.activated else TEXT)
            for i,(label,count) in enumerate(sorted(r['confusion'].items())):
                if i>=10:
                    break
                self.text('{}: {}'.format(label,count),(42+(i//5)*385,508+(i%5)*20),self.small,MUTED)
        elif trainer.last_result:
            r = trainer.last_result
            self.text('Intended {} / predicted {}'.format(trainer.label,r.label),(42,482),self.font,TEXT)
            self.text('Distance {:.3f}  margin {:.3f}  decision delay {:.0f} ms'.format(r.distance,r.margin,r.decision_ms-r.peak_ms),(42,515),self.small,MUTED)
        self.text('1-4 stroke | Tab train / validation | Space record / retry | Enter accept | X exclude',
                  (42,self.h-88),self.small,TEXT)
        self.text('B build | V validate | A activate | T court | C calibrate | R ready | H handedness',
                  (42,self.h-62),self.small,TEXT)
        self.text('Record one motion per attempt. Include preparation and recovery. Esc exits.',
                  (42,self.h-36),self.small,MUTED)
