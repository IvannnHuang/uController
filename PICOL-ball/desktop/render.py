"""pygame renderer: fixed third-person perspective over the player's shoulder, plus HUD.

Style: dark graphite HUD, ice-blue accent, amber = warning, red = error, green = success,
monospace digits. The court is a lit night court so the ball reads clearly.
"""
import math

import pygame

from . import config as C
from .game.physics import net_height
from .game.shots import preview

BG_TOP = (14, 17, 22)
BG_BOTTOM = (24, 30, 38)
SURROUND = (28, 52, 48)
COURT = (38, 88, 132)
KITCHEN = (46, 102, 150)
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


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(v):
    n = math.sqrt(_dot(v, v))
    return (v[0] / n, v[1] / n, v[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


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


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.w, self.h = screen.get_size()
        self.cam = Camera(self.w, self.h)
        self.font = pygame.font.SysFont("segoeui", 20)
        self.small = pygame.font.SysFont("segoeui", 16)
        self.big = pygame.font.SysFont("segoeui", 46, bold=True)
        self.mono = pygame.font.SysFont("consolas", 18)
        self.score_font = pygame.font.SysFont("consolas", 40, bold=True)
        self.background = self._background()
        self._static_layers()

    def _background(self):
        surf = pygame.Surface((self.w, self.h))
        for y in range(self.h):
            t = y / self.h
            surf.fill(tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)), (0, y, self.w, 1))
        return surf

    def _static_layers(self):
        """Court and net never move: draw them once."""
        target = self.screen
        self.screen = self.background
        self.court()
        self.net_layer = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.screen = self.net_layer
        self.net()
        self.screen = target

    # ---- primitives ----
    def poly(self, points, color, surface=None):
        pts = [self.cam.project(p) for p in points]
        if all(pts):
            pygame.draw.polygon(surface or self.screen, color, [(p[0], p[1]) for p in pts])

    def line(self, a, b, color, width=2):
        pa, pb = self.cam.project(a), self.cam.project(b)
        if pa and pb:
            pygame.draw.line(self.screen, color, pa[:2], pb[:2], width)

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
    def court(self):
        hw, hl = C.COURT_W / 2, C.HALF_L
        self.poly([(-hw - 3, -hl - 3, 0), (hw + 3, -hl - 3, 0), (hw + 3, hl + 3, 0), (-hw - 3, hl + 3, 0)], SURROUND)
        self.poly([(-hw, -hl, 0), (hw, -hl, 0), (hw, hl, 0), (-hw, hl, 0)], COURT)
        for s in (-1, 1):
            self.poly([(-hw, 0, 0), (hw, 0, 0), (hw, s * C.KITCHEN, 0), (-hw, s * C.KITCHEN, 0)], KITCHEN)
        for a, b in (((-hw, -hl), (hw, -hl)), ((-hw, hl), (hw, hl)), ((-hw, -hl), (-hw, hl)),
                     ((hw, -hl), (hw, hl)), ((-hw, -C.KITCHEN), (hw, -C.KITCHEN)),
                     ((-hw, C.KITCHEN), (hw, C.KITCHEN)), ((0, -hl), (0, -C.KITCHEN)), ((0, C.KITCHEN), (0, hl))):
            self.line((a[0], a[1], 0), (b[0], b[1], 0), LINE, 2)

    def net(self):
        xs = [C.NET_POST_X * (i / 10 * 2 - 1) for i in range(11)]
        top = [(x, 0, net_height(x)) for x in xs]
        self.poly([(-C.NET_POST_X, 0, 0), (C.NET_POST_X, 0, 0), *reversed(top)], (*NET, 150))
        for a, b in zip(top, top[1:]):
            self.line(a, b, LINE, 3)
        for x in (-C.NET_POST_X, C.NET_POST_X):
            self.line((x, 0, 0), (x, 0, C.NET_H_SIDE + 0.02), (90, 96, 108), 5)

    def shadow(self, pos, radius, alpha=90):
        p = self.cam.scale((pos[0], pos[1], 0.0), radius)
        if p:
            rx, ry = max(2, p[2] * 1.4), max(1, p[2] * 0.55)
            surf = pygame.Surface((rx * 2 + 2, ry * 2 + 2), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (0, 0, 0, alpha), surf.get_rect())
            self.screen.blit(surf, (p[0] - rx, p[1] - ry))

    def opponent(self, x, y):
        self.shadow((x, y, 0), 0.35, 70)
        body = [(x - 0.22, y, 0.0), (x + 0.22, y, 0.0), (x + 0.2, y, 1.35), (x - 0.2, y, 1.35)]
        self.poly(body, (60, 70, 86))
        head = self.cam.scale((x, y, 1.6), 0.15)
        if head:
            pygame.draw.circle(self.screen, (86, 98, 116), head[:2], max(2, head[2]))
        self.line((x + 0.25, y, 1.0), (x + 0.45, y - 0.1, 1.25), (170, 120, 80), 4)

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
            r = max(4, p[2])
            if highlight:
                pygame.draw.circle(self.screen, GREEN, p[:2], r + 7, 2)
            pygame.draw.circle(self.screen, BALL, p[:2], r)

    def paddle(self, pos, normal, head, flash):
        side = _cross(head, normal)
        hw, length, handle = 0.15, 0.36, 0.18   # drawn ~1.5x real size for readability
        c = (pos[0] - head[0] * 0.05, pos[1] - head[1] * 0.05, pos[2] - head[2] * 0.05)

        def at(u, v):
            return tuple(c[i] + side[i] * u + head[i] * v for i in range(3))
        face = [at(-hw, 0), at(hw, 0), at(hw, length * 0.8), at(hw * 0.7, length), at(-hw * 0.7, length), at(-hw, length * 0.8)]
        facing = _dot(normal, _sub(self.cam.pos, pos)) > 0
        color = (88, 196, 168) if facing else (60, 140, 160)
        if flash > 0:
            color = GREEN
        self.poly(face, color)
        pts = [self.cam.project(p) for p in face]
        if all(pts):
            pygame.draw.polygon(self.screen, (20, 40, 44), [(p[0], p[1]) for p in pts], 2)
        self.line(at(0, 0), at(0, -handle), (120, 84, 60), 7)
        tip = tuple(pos[i] + normal[i] * 0.35 for i in range(3))
        self.line(pos, tip, ICE, 2)

    def aim_preview(self, contact, yaw, loft, show_arc):
        arc, target, lands_in, clears = preview(contact, yaw, loft)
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

    # ---- HUD ----
    def hud(self, match, paddle, now, debug):
        # score
        rect = pygame.Rect(self.w // 2 - 150, 12, 300, 62)
        self.panel(rect)
        self.text("YOU", (rect.x + 22, rect.y + 8), self.small, MUTED)
        self.text("CPU", (rect.right - 22, rect.y + 8), self.small, MUTED, "topright")
        self.text("{:>2}".format(match.score["player"]), (rect.x + 70, rect.centery), self.score_font, ICE, "midleft")
        self.text("{:<2}".format(match.score["ai"]), (rect.right - 70, rect.centery), self.score_font, TEXT, "midright")
        self.text(":", rect.center, self.score_font, MUTED, "center")
        serve = "YOU SERVE" if match.server == "player" else "CPU SERVES"
        self.text("{}  ·  rally {}  ·  best {}".format(serve, match.rally, match.best_rally),
                  (self.w // 2, rect.bottom + 6), self.small, MUTED, "midtop")
        # connection pill
        if not paddle.connected:
            dot, label = RED, "DISCONNECTED"
        elif not paddle.ready:
            dot, label = AMBER, paddle.label + " · NOT READY"
        else:
            dot, label = (GREEN if paddle.label == "PADDLE" else ICE), paddle.label + " · LIVE"
        pill = pygame.Rect(14, 14, 420, 50)
        self.panel(pill)
        pygame.draw.circle(self.screen, dot, (pill.x + 18, pill.y + 17), 6)
        self.text(label, (pill.x + 32, pill.y + 6), self.small, TEXT)
        self.text(paddle.status_line[:52], (pill.x + 12, pill.y + 27), self.small, MUTED)
        # Pico stats
        stats = getattr(paddle, "stats", None)
        if stats:
            box = pygame.Rect(self.w - 250, 14, 236, 50)
            self.panel(box)
            self.text("PICO {} Hz  I2C {} kHz".format(stats.sample_hz, stats.i2c_khz), (box.x + 12, box.y + 5), self.mono, TEXT)
            self.text("busy {:.2f} ms  missed {}".format(stats.busy_us_max / 1000, stats.missed),
                      (box.x + 12, box.y + 26), self.mono, MUTED)
        # aim + swing meter
        meter = pygame.Rect(14, self.h - 74, 300, 60)
        self.panel(meter)
        self.text("AIM {:+5.1f}°  LOFT {:+5.1f}°".format(paddle.yaw, paddle.loft), (meter.x + 12, meter.y + 6), self.mono, TEXT)
        bar = pygame.Rect(meter.x + 12, meter.y + 36, meter.w - 24, 10)
        pygame.draw.rect(self.screen, BORDER, bar, 1)
        frac = min(1.0, paddle.rate_dps / C.POWER_MAX_DPS)
        fill = bar.copy()
        fill.w = int(bar.w * frac)
        pygame.draw.rect(self.screen, ICE if paddle.rate_dps < C.POWER_MIN_DPS else GREEN, fill)
        mark = bar.x + int(bar.w * C.POWER_MIN_DPS / C.POWER_MAX_DPS)
        pygame.draw.line(self.screen, AMBER, (mark, bar.y - 3), (mark, bar.bottom + 3), 2)
        # feedback
        if match.feedback and now < match.feedback[2]:
            text, kind, _ = match.feedback
            self.text(text, (self.w // 2, 150), self.big, FEEDBACK[kind], "center")
        # centre prompts
        prompt = None
        if not paddle.connected:
            prompt = "Plug in the paddle (USB). Reconnecting automatically..."
        elif not paddle.ready:
            prompt = paddle.status_line
        elif match.state == "ready":
            prompt = "Swing or press Enter to start"
        elif match.state == "over":
            prompt = "Swing or press Enter for a new game"
        elif match.paused:
            prompt = "Paused"
        if prompt:
            box = self.text(prompt, (self.w // 2, int(self.h * 0.46)), self.font, TEXT, "center")
            self.panel(box.inflate(32, 18), 170)
            self.text(prompt, (self.w // 2, int(self.h * 0.46)), self.font, TEXT, "center")
        self.text("Esc quit · F1 debug · F2 record · R recenter · C calibrate · F11 fullscreen",
                  (self.w - 14, self.h - 10), self.small, MUTED, "bottomright")
        if debug:
            lines = ["state {}  receiver {}  bounced {}".format(match.state, match.receiver, match.bounced),
                     "rate {:6.0f} dps".format(paddle.rate_dps),
                     "normal {:+.2f} {:+.2f} {:+.2f}".format(*paddle.normal),
                     "head   {:+.2f} {:+.2f} {:+.2f}".format(*paddle.head)]
            if hasattr(paddle, "fusion"):
                lines.append("bias {:+.2f} {:+.2f} {:+.2f}".format(*paddle.fusion.bias))
                lines.append("swings {}  rejected {}".format(paddle.swing_count, paddle.rejected))
            box = pygame.Rect(self.w - 330, 74, 316, 22 * len(lines) + 12)
            self.panel(box)
            for i, line in enumerate(lines):
                self.text(line, (box.x + 10, box.y + 6 + 22 * i), self.mono, MUTED)

    def draw(self, match, paddle, now, debug=False):
        self.screen.blit(self.background, (0, 0))
        ball = match.ball
        far = ball is not None and ball.pos[1] > 0
        self.opponent(*match.ai_pos)
        if far:
            self.ball(ball, False)
        self.screen.blit(self.net_layer, (0, 0))
        contact = match.contact[1] if (match.receiver == "player" and match.contact) else tuple(match.paddle_pos)
        if paddle.ready and match.state in ("serve", "rally"):
            self.aim_preview(contact, paddle.yaw, paddle.loft, match.receiver == "player")
        self.paddle(tuple(match.paddle_pos), paddle.normal, paddle.head, match.contact_flash)
        if not far:
            self.ball(ball, match.window_open(now))
        self.hud(match, paddle, now, debug)
