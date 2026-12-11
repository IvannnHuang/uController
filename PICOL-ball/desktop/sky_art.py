"""Sky, sun, clouds, a distant tree line and grass behind the court and venue.

Parent: plan M1-P2-venue-audience (sky addendum). Drawn once per renderer into its cached
background; nothing here moves. Visual constants live here, like the colors in render.py.
"""
import random

import pygame

from . import config as C

SKY_TOP = (66, 128, 204)
SKY_HAZE = (196, 226, 244)      # just above the tree line
SUN = (255, 238, 176)
SUN_GLOW = (255, 230, 150)
CLOUD = (252, 253, 255)
CLOUD_SHADE = (214, 226, 240)
TREES_FAR = (86, 132, 118)      # hazy back row
TREES_NEAR = (44, 92, 70)
GRASS_FAR = (58, 104, 72)
GRASS_NEAR = (30, 62, 52)
SEED = 11
# The tree line sits on the far edge of the venue ground (venue_art.FENCE_Y + 6).
SKYLINE_Y = C.HALF_L + 2.8 + 6.0
SUN_AT = (.87, .72)             # fraction of the width / of the sky height, below the HUD text
# x, y (fraction of the sky height), size; kept clear of the HUD corners and the score
CLOUDS = ((.07, .8, .7), (.21, .62, .9), (.36, .42, .6), (.66, .56, .75))


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def skyline(cam, height):
    """Screen y of the tree line for this camera (clamped inside the surface)."""
    p = cam.project((0, SKYLINE_Y, 0))
    return max(8, min(height - 8, round(p[1]))) if p else height // 4


def _gradient(surface, top, bottom, start, end, curve=1.0):
    w = surface.get_width()
    span = max(1, end - start)
    for y in range(start, end):
        surface.fill(_mix(top, bottom, ((y - start) / span) ** curve), (0, y, w, 1))


def _sun(surface, center, radius):
    glow = pygame.Surface((radius * 6, radius * 6), pygame.SRCALPHA)
    for k in range(8, 0, -1):
        pygame.draw.circle(glow, (*SUN_GLOW, 12), (radius * 3, radius * 3), radius * (1 + k * .22))
    surface.blit(glow, (center[0] - radius * 3, center[1] - radius * 3))
    pygame.draw.circle(surface, SUN, center, radius)


def _cloud(surface, center, width, rng):
    """A soft puff: overlapping ellipses with a flat, lightly shaded base."""
    h = round(width * .42)
    puff = pygame.Surface((width, h), pygame.SRCALPHA)
    base = round(h * .78)
    pygame.draw.ellipse(puff, (*CLOUD_SHADE, 235), (0, base - h * .3, width, h * .36))
    for k in range(5):
        r = round(h * rng.uniform(.26, .4) * (1.25 if k == 2 else 1))
        x = round(width * (.2 + .15 * k) + rng.uniform(-.03, .03) * width)
        pygame.draw.circle(puff, (*CLOUD, 235), (x, base - r * .75), r)
    pygame.draw.ellipse(puff, (*CLOUD, 235), (width * .08, base - h * .34, width * .84, h * .34))
    surface.blit(puff, puff.get_rect(center=center))


def _treeline(surface, y, scale, rng):
    w = surface.get_width()
    for color, size, lift in ((TREES_FAR, 1.0, .55), (TREES_NEAR, .72, .1)):
        x = -rng.uniform(0, 20) * scale
        while x < w + 30 * scale:
            r = rng.uniform(9, 17) * scale * size
            pygame.draw.circle(surface, color, (round(x), round(y - r * lift)), round(r))
            x += r * rng.uniform(1.0, 1.5)
        surface.fill(color, (0, round(y - 2 * scale * lift), w, round(3 * scale) + 1))


def draw(surface, cam):
    """Fill `surface` with sky above the tree line and grass below it."""
    w, h = surface.get_size()
    rng = random.Random(SEED)
    line = skyline(cam, h)
    scale = h / C.HEIGHT
    _gradient(surface, SKY_TOP, SKY_HAZE, 0, line, 1.6)
    _gradient(surface, GRASS_FAR, GRASS_NEAR, line, h, .7)
    _sun(surface, (round(w * SUN_AT[0]), round(line * SUN_AT[1])), max(6, round(22 * scale)))
    for x, y, size in CLOUDS:
        _cloud(surface, (round(w * x), round(line * y)), max(30, round(150 * size * scale)), rng)
    _treeline(surface, line, scale, rng)
