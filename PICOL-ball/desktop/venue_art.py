"""Venue around the court: stands with spectators, court-side props and crowd reactions.

Parent: plan M1-P2-venue-audience. Everything static is drawn once into the renderer's cached
background (at its supersampled resolution); reactions are a few cached arm overlays.
Visual constants live here, like the colors in render.py.
"""
from functools import lru_cache
import random

import pygame

from . import config as C
from .court_art import tint

SEED = 7
GROUND = (60, 72, 78)        # paved concourse
RISER = (36, 47, 60)
WALL = (30, 39, 51)
PLANK = (58, 71, 86)
STEEL = (78, 92, 104)
BANNER = (28, 92, 105)
BANNER_TEXT = (240, 246, 140)
LAMP = (255, 246, 214)
SKINS = ((255, 214, 182), (234, 182, 140), (196, 140, 102), (142, 96, 70))
HAIRS = ((52, 40, 38), (92, 60, 42), (176, 136, 80), (40, 40, 48), (150, 150, 156))
SHIRTS = ((228, 96, 92), (92, 156, 232), (246, 200, 84), (110, 200, 150), (200, 130, 220),
          (240, 240, 240), (64, 72, 96), (255, 150, 70))
MUTE = .72                  # spectators stay darker than the court, players and ball
BACK_ROWS, SIDE_ROWS = 4, 5
SEAT_GAP = .55
GROUPS = 3                  # reactions ripple through three seat groups
RIPPLE_S = .1
CHEER_S, GROAN_S, WIN_S = 1.6, 1.1, 3.0
HUD_CLEAR = 84              # display px at the top kept free of spectators for the score bar

HW, HL = C.COURT_W / 2, C.HALF_L
FENCE_Y = HL + 2.8          # matches Renderer.court()
NEAR_Y = -HL - 6.0          # side stands run on past the bottom of the view, toward the camera


def back_row(k):
    """(y, seat z) of back-stand row k (0 = front, lowest)."""
    return FENCE_Y + 1.0 + .9 * k, 1.0 + .55 * k


def side_row(k, sign):
    """(x, seat z) of side-stand row k on the left (-1) or right (+1)."""
    return sign * (HW + 3.4 + .8 * k), .45 + .5 * k


OUTER_X = side_row(SIDE_ROWS - 1, 1)[0] + .4    # outer edge of the side stands; back stands span it too
BACK_Y = back_row(BACK_ROWS - 1)[0] + .55       # rear edge of the back stands
SIDE_FAR_Y = back_row(0)[0] - .4                # side stands reach back to meet the back stands
WALL_Z = side_row(SIDE_ROWS - 1, 1)[1] + .35    # low outer wall: hides the ground beyond, keeps the sky


@lru_cache(maxsize=1)
def spectators():
    """Seeded crowd: (stand, x, y, seat_z, shirt, hair, skin, group), farthest first per stand."""
    rng = random.Random(SEED)
    crowd = []

    def person(stand, x, y, z):
        if rng.random() < .82:
            crowd.append((stand, x, y, z, rng.choice(SHIRTS), rng.choice(HAIRS), rng.choice(SKINS),
                          rng.randrange(GROUPS)))
    for k in reversed(range(BACK_ROWS)):
        y, z = back_row(k)
        count = int((2 * OUTER_X - .4) / SEAT_GAP)
        for i in range(count):
            person("back", -OUTER_X + .2 + SEAT_GAP * (i + .5) + rng.uniform(-.06, .06), y, z)
    for sign in (-1, 1):
        for k in reversed(range(SIDE_ROWS)):
            x, z = side_row(k, sign)
            y = SIDE_FAR_Y - .3
            while y > NEAR_Y:
                person("left" if sign < 0 else "right", x, y + rng.uniform(-.06, .06), z)
                y -= SEAT_GAP
    return tuple(crowd)


def draw_ground(r):
    """Concourse under the stands, so they stand on something."""
    r.poly([(-OUTER_X, NEAR_Y, 0), (OUTER_X, NEAR_Y, 0), (OUTER_X, BACK_Y, 0), (-OUTER_X, BACK_Y, 0)], GROUND)


def _spectator(r, person):
    stand, x, y, z, shirt, hair, skin, _ = person
    body = r.cam.scale((x, y, z + .28), .2)
    head = r.cam.scale((x, y, z + .64), .12)
    if not body or not head or head[1] < HUD_CLEAR * r.ss:
        return
    rect = pygame.Rect(0, 0, max(2, body[2] * 2), max(2, body[2] * 2.2))
    rect.center = body[:2]
    pygame.draw.ellipse(r.screen, tint(shirt, MUTE), rect)
    pygame.draw.ellipse(r.screen, tint(shirt, MUTE * .7), rect, max(1, round(body[2] * .18)))
    radius = max(1.5, head[2])
    if stand == "back":         # facing the camera: hair cap over the face
        pygame.draw.circle(r.screen, tint(hair, MUTE), head[:2], radius)
        pygame.draw.circle(r.screen, tint(skin, MUTE), (head[0], head[1] + radius * .22), radius * .82)
    else:                       # profile, looking at the court
        toward = 1 if stand == "left" else -1
        pygame.draw.circle(r.screen, tint(skin, MUTE), head[:2], radius)
        pygame.draw.circle(r.screen, tint(hair, MUTE), (head[0] - toward * radius * .35, head[1] - radius * .2),
                           radius * .8)


def draw_back_stands(r):
    """Bleachers behind the back fence; call before the fence so it hides their base."""
    crowd = [p for p in spectators() if p[0] == "back"]
    x = OUTER_X
    for k in reversed(range(BACK_ROWS)):
        y, z = back_row(k)
        low = back_row(k - 1)[1] if k else 0.0
        r.poly([(-x, y - .35, low), (x, y - .35, low), (x, y - .35, z), (-x, y - .35, z)], RISER)
        r.poly([(-x, y - .35, z), (x, y - .35, z), (x, y + .55, z), (-x, y + .55, z)], PLANK)
        for person in crowd:
            if abs(person[2] - y) < .2:
                _spectator(r, person)


def _light_towers(r):
    """Light towers just outside the far corners of the stands; the outer walls hide their base."""
    for sign in (-1, 1):
        x, y = sign * (OUTER_X + .3), FENCE_Y - 1
        r.line((x, y, 0), (x, y, 4.4), STEEL, 3)
        for i in range(4):
            lamp = r.cam.scale((x + (i - 1.5) * .3, y, 4.5), .13)
            if lamp:
                glow = pygame.Surface((lamp[2] * 8, lamp[2] * 8), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*LAMP, 40), (lamp[2] * 4, lamp[2] * 4), lamp[2] * 4)
                r.screen.blit(glow, (lamp[0] - lamp[2] * 4, lamp[1] - lamp[2] * 4))
                pygame.draw.circle(r.screen, LAMP, lamp[:2], lamp[2])


def draw_side_stands(r):
    """Bleachers along both sidelines, from the back stands to past the bottom of the view."""
    far, near = SIDE_FAR_Y, NEAR_Y
    _light_towers(r)
    for sign, stand in ((-1, "left"), (1, "right")):
        crowd = [p for p in spectators() if p[0] == stand]
        wall = sign * OUTER_X
        r.poly([(wall, BACK_Y, 0), (wall, near, 0), (wall, near, WALL_Z), (wall, BACK_Y, WALL_Z)], WALL)
        for k in reversed(range(SIDE_ROWS)):
            x, z = side_row(k, sign)
            low = side_row(k - 1, sign)[1] if k else 0.0
            inner, outer = x - sign * .4, x + sign * .4
            r.poly([(inner, far, low), (inner, near, low), (inner, near, z), (inner, far, z)], RISER)
            r.poly([(inner, far, z), (inner, near, z), (outer, near, z), (outer, far, z)], PLANK)
            for person in sorted((p for p in crowd if abs(p[1] - x) < .2), key=lambda p: -p[2]):
                _spectator(r, person)


def draw_banner(r):
    """PICOL-BALL windscreen on the back fence; call after the fence."""
    y = FENCE_Y - .02
    corners = [(-2.6, y, .28), (2.6, y, .28), (2.6, y, 1.12), (-2.6, y, 1.12)]
    r.poly(corners, BANNER)
    points = [r.cam.project(p) for p in corners]
    if not all(points):
        return
    left, right = min(p[0] for p in points), max(p[0] for p in points)
    top, bottom = min(p[1] for p in points), max(p[1] for p in points)
    font = pygame.font.SysFont("segoeui", 64, bold=True)
    text = font.render("PICOL-BALL", True, BANNER_TEXT)
    height = max(1, round((bottom - top) * .72))
    width = max(1, min(round((right - left) * .78), round(text.get_width() * height / text.get_height())))
    text = pygame.transform.smoothscale(text, (width, height))
    r.screen.blit(text, text.get_rect(center=((left + right) / 2, (top + bottom) / 2)))
    for x in (-2.25, 2.25):         # a pickleball on each end
        ball = r.cam.scale((x, y, .7), .16)
        if ball:
            pygame.draw.circle(r.screen, BANNER_TEXT, ball[:2], ball[2])
            for dx, dy in ((-.35, -.3), (.3, -.1), (-.1, .35)):
                pygame.draw.circle(r.screen, (150, 160, 70),
                                   (ball[0] + dx * ball[2], ball[1] + dy * ball[2]), ball[2] * .16)


def draw_props(r):
    """Umpire chair at the net post, and a bench with a ball basket."""
    # Umpire chair beside the left net post, with the umpire looking across the net.
    x = -C.NET_POST_X - .6
    for dx in (-.25, .25):
        for dy in (-.25, .25):
            r.line((x + dx, dy, 0), (x + dx * .6, dy * .6, 1.25), STEEL, 2)
    r.poly([(x - .3, -.3, 1.25), (x + .3, -.3, 1.25), (x + .3, .3, 1.25), (x - .3, .3, 1.25)], PLANK)
    r.line((x - .3, .3, 1.25), (x - .3, .3, 1.75), STEEL, 2)
    _spectator(r, ("left", x, 0, 1.25, (240, 240, 240), (40, 40, 48), SKINS[1], 0))
    # Team bench and a ball basket beside the right sideline, far half.
    x = HW + 1.6
    for y in (1.2, 3.0):
        r.line((x, y, 0), (x, y, .45), STEEL, 2)
    r.poly([(x - .2, 1.0, .45), (x + .2, 1.0, .45), (x + .2, 3.2, .45), (x - .2, 3.2, .45)], PLANK)
    basket = (x, 3.7)
    r.line((basket[0], basket[1], 0), (basket[0], basket[1], .55), STEEL, 2)
    top = r.cam.scale((basket[0], basket[1], .62), .24)
    if top:
        rect = pygame.Rect(0, 0, top[2] * 2, top[2] * 1.1)
        rect.center = top[:2]
        pygame.draw.ellipse(r.screen, (40, 46, 52), rect)
        rng = random.Random(SEED)
        for _ in range(9):
            ball = r.cam.scale((basket[0] + rng.uniform(-.15, .15), basket[1] + rng.uniform(-.1, .1), .66), .045)
            if ball:
                pygame.draw.circle(r.screen, (214, 232, 82), ball[:2], max(1, ball[2]))
        pygame.draw.ellipse(r.screen, STEEL, rect, max(1, round(top[2] * .12)))


def _arms(r, person, kind, frame):
    stand, x, y, z, _, _, skin, _ = person
    width = r.cam.scale((x, y, z + .4), .07)
    head = r.cam.project((x, y, z + .64))
    if not width or not head or head[1] < HUD_CLEAR * r.ss:
        return
    color = tint(skin, MUTE)
    thickness = max(1, round(width[2]))
    for side in (-1, 1):
        dx, dy = (side, 0) if stand == "back" else (0, side)
        shoulder = (x + dx * .15, y + dy * .15, z + .42)
        if kind == "cheer":         # two poses alternate, like waving arms
            spread = .34 if frame else .27
            hand = (x + dx * spread, y + dy * spread, z + (.8 if frame else .86))
        else:                       # groan: hands to the head
            hand = (x + dx * .13, y + dy * .13, z + .7)
        a, b = r.cam.project(shoulder), r.cam.project(hand)
        if a and b:
            pygame.draw.line(r.screen, color, a[:2], b[:2], thickness)
            pygame.draw.circle(r.screen, color, b[:2], thickness * 1.2)


def hud_scrim(surface, height=108):
    """Darken the top of the view so the score bar stays readable over the sky and stands."""
    shade = pygame.Surface((surface.get_width(), height), pygame.SRCALPHA)
    for y in range(height):
        alpha = round(205 * (1 - y / height) ** 1.1)
        shade.fill((10, 18, 30, alpha), (0, y, surface.get_width(), 1))
    surface.blit(shade, (0, 0))


def crowd_overlays(r, size, scale):
    """Cached arm overlays {(kind, group, frame): (surface, topleft)} at display size."""
    overlays = {}
    target = r.screen
    try:
        for kind, frames in (("cheer", 2), ("groan", 1)):
            for group in range(GROUPS):
                for frame in range(frames):
                    r.screen = pygame.Surface((size[0] * scale, size[1] * scale), pygame.SRCALPHA)
                    for person in spectators():
                        if person[7] == group:
                            _arms(r, person, kind, frame)
                    layer = pygame.transform.smoothscale(r.screen, size)
                    box = layer.get_bounding_rect()
                    if box.w and box.h:
                        overlays[kind, group, frame] = (layer.subsurface(box).copy(), box.topleft)
    finally:
        r.screen = target
    return overlays


def reaction(match, now, any_point=False):
    """(mood, age s, length s) for a decided point, else None; mood is 'cheer' or 'groan'.
    `any_point` cheers every point (paddle against paddle: someone in the hall always won)."""
    if match is None or match.state not in ("point", "over") or not match.feedback:
        return None
    _, kind, until = match.feedback
    over = match.state == "over"
    age = now - (until - (60 if over else C.POINT_PAUSE))
    if kind == "warn" or age < 0:
        return None
    mood = "cheer" if kind == "good" or any_point else "groan"
    length = WIN_S if over and mood == "cheer" else CHEER_S if mood == "cheer" else GROAN_S
    return (mood, age, length) if age <= length + RIPPLE_S * GROUPS else None


def active_overlays(overlays, react):
    """The overlays to blit: each seat group starts RIPPLE_S after the previous one."""
    if react is None:
        return []
    mood, age, length = react
    shown = []
    for group in range(GROUPS):
        local = age - group * RIPPLE_S
        if 0 <= local <= length:
            item = overlays.get((mood, group, int(local * 6) % 2 if mood == "cheer" else 0))
            if item:
                shown.append(item)
    return shown
