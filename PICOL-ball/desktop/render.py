"""pygame renderer: fixed third-person perspective over the player's shoulder, plus HUD.

Style: dark graphite HUD, ice-blue accent, amber = warning, red = error, green = success,
monospace digits. The court is a lit night court so the ball reads clearly.
"""
import math

import pygame

from . import config as C
from .game.physics import net_height
from .game.shots import preview
from .paddle import paddle_face_center

BG_TOP = (12, 23, 39)
BG_BOTTOM = (25, 46, 64)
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
    fit_viewport = False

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
            r = max(self.min_ball_radius, p[2])
            if highlight:
                pygame.draw.circle(self.screen, GREEN, p[:2], r + 7, 2)
            pygame.draw.circle(self.screen, BALL, p[:2], r)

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

    def paddle(self, pos, normal, head, flash):
        projected, points = self._paddle_projection(pos, normal, head)
        front = (0, 1, 2, 3, 4, 5)
        back = (6, 7, 8, 9, 10, 11)
        faces = [(front, GREEN if flash > 0 else (88, 196, 168)),
                 (back, GREEN if flash > 0 else (85, 138, 197))]
        for first, second in zip(front, front[1:] + front[:1]):
            faces.append(((first, second, second + 6, first + 6), (46, 67, 84)))
        faces.sort(key=lambda face: sum(projected[i][2] for i in face[0]) / len(face[0]), reverse=True)
        pygame.draw.line(self.screen, (120, 84, 60), points[12], points[13], 7)
        for indices, color in faces:
            polygon = [points[i] for i in indices]
            pygame.draw.polygon(self.screen, color, polygon)
            pygame.draw.polygon(self.screen, (20, 40, 44), polygon, 1)
        pygame.draw.line(self.screen, ICE, points[14], points[15], 2)
        pygame.draw.circle(self.screen, ICE, points[15], 3)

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

    def hud(self, match, paddle, now, debug, display_pose):
        self.text("PICOL / BALL", (26, 18), self.font, ICE)
        status = "Keyboard practice" if paddle.label == "DEMO" else paddle.status_line
        if getattr(getattr(paddle,"training",None),"database_mode",False) and paddle.ready:
            trainer = paddle.training
            status = "Database: {} actions / {} examples / {}".format(len(trainer.profile.limits),len(trainer.profile.templates),"active" if trainer.activated else "inactive")
        color = GREEN if paddle.ready else AMBER
        self.text(status[:65], (26, 47), self.small, color)
        score = "{}   :   {}".format(match.score["player"], match.score["ai"])
        self.text(score, (self.w // 2, 36), self.score_font, TEXT, "center")
        self.text("YOU                       CPU", (self.w // 2, 72), self.small, MUTED, "center")
        self.text("RALLY  {}     BEST  {}".format(match.rally, match.best_rally),
                  (self.w - 26, 25), self.font, TEXT, "topright")
        self.text("Your serve" if match.server == "player" else "CPU serves",
                  (self.w - 26, 54), self.small, MUTED, "topright")
        pygame.draw.line(self.screen, BORDER, (24, 92), (self.w - 24, 92))
        self.text("{}  |  {} HANDED".format(paddle.stroke.upper(), "LEFT" if paddle.left_handed else "RIGHT"),
                  (26, self.h - 108), self.mono, ICE)
        if hasattr(paddle,"detection_status"):
            self.text("Last motion: "+paddle.detection_status,(26,self.h-132),self.small,TEXT)
        if match.last_shot:
            self.text("Last hit  {:.0f}%   {:.0f} km/h".format(match.last_power * 100, match.last_shot[2] * 3.6),
                      (self.w - 26, self.h - 108), self.small, TEXT, "topright")
        if match.feedback and now < match.feedback[2]:
            message, kind, _ = match.feedback
            self.text(message, (self.w // 2, 125), self.font, FEEDBACK[kind], "center")
        level = match.rally_intensity
        self.text("RALLY HEAT  {:.0f}%  |  BALL {:.2f}x  |  CPU MISS {:.0f}%".format(
            level*100, match.flight_speed_scale/C.BALL_SPEED_SCALE, match.cpu_miss_chance*100),
            (self.w//2, 98), self.small, AMBER if level > 0.5 else MUTED, "midtop")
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
            prompt = "Forehand or backhand to serve / ball waits for you"
        elif match.window_open(now):
            prompt = "Swing now"
        elif match.receiver == "player" and match.contact and 0 < match.contact[0]-now < C.HIT_EARLY + C.MOTION_WINDOW_MS/1000:
            prompt = "Prepare your stroke"
        elif match._pending_swing is not None:
            prompt = "Swing received"
        if prompt:
            self.text(prompt, (self.w // 2, 170), self.font, TEXT, "center")
        mouse = pygame.mouse.get_pos()
        for action, label, rect in self.control_buttons(paddle, match):
            fill = (48, 88, 108) if rect.collidepoint(mouse) else PANEL
            if action == "start":
                fill = (32, 100, 115)
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            pygame.draw.rect(self.screen, BORDER, rect, 1, border_radius=8)
            self.text(label, rect.center, self.small, TEXT, "center")
        hint = "1 Forehand  2 Backhand  3 Smash  4 Dink  5 Slice | Space swing" if paddle.label == "DEMO" else "T motion training | R ready pose | C calibrate | H handedness | F2 record"
        if paddle.label == 'PICO GAME':
            hint = 'Enter start | P pause | Backspace reset | R ready pose | C calibrate | T Motion Lab'
        self.text(hint + "    F1 diagnostics    Esc exit", (self.w // 2, self.h - 12),
                  self.small, MUTED, "center")
        if debug:
            face, head = paddle.display_pose
            lines = ["{}  /  {}  /  bounce {}".format(match.state, match.receiver, match.bounced),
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
        self.screen.blit(self.background, (0, 0))
        ball = match.ball
        far = ball is not None and ball.pos[1] > 0
        self.opponent(*match.ai_pos)
        if far:
            self.ball(ball, False)
        self.screen.blit(self.net_layer, (0, 0))
        contact = match.contact[1] if (match.receiver == "player" and match.contact) else tuple(match.paddle_pos)
        if paddle.ready and match.receiver == "player" and match.contact:
            self.aim_preview(contact, 0, 0, match.receiver == "player", paddle.stroke, match.waiting_serve, match.shot_gravity)
        display_pose = match.display_pose
        self.paddle(tuple(match.paddle_pos), *display_pose, match.contact_flash)
        if match.contact_flash > C.CONTACT_RECOVERY_S and match.impact_position:
            hit = self.cam.project(match.impact_position)
            if hit:
                pygame.draw.circle(self.screen, ICE, hit[:2], 9, 2)
        if not far:
            self.ball(ball, match.window_open(now))
        self.hud(match, paddle, now, debug, display_pose)

    def training_screen(self, trainer, paddle, now):
        """Guided collection with visible live orientation and explicit human labels."""
        from .motion import LABELS, STROKES
        self.screen.blit(self.background,(0,0))
        self.panel(pygame.Rect(20,18,820,self.h-36))
        self.text('MOTION LAB', (42,34), self.font, ICE)
        self.text(paddle.status_line[:88], (42,68), self.small, GREEN if paddle.ready else AMBER)
        title = '{}  /  {}  /  {}'.format(trainer.label.upper(),trainer.split.upper(),trainer.state.upper())
        self.text(title, (42,102), self.font, TEXT)
        self.text('Key   Motion                      Train     Validation', (42,142),self.mono,MUTED)
        for i,label in enumerate(LABELS):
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
            self.paddle((3.8,-5.5,1.2),*paddle.display_pose,0)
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
        self.text('1-9 label | Tab train / validation | Space record / retry | Enter accept | X exclude',
                  (42,self.h-88),self.small,TEXT)
        self.text('B build | V validate | A activate | T court | C calibrate | R ready | H handedness',
                  (42,self.h-62),self.small,TEXT)
        self.text('Record one motion per attempt. Include preparation and recovery. Esc exits.',
                  (42,self.h-36),self.small,MUTED)
