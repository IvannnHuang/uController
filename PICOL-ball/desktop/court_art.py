"""Cached player and ball artwork for the Pygame court renderer.
Parent: M1-P2 gameplay graphics. Status: implemented, ready for play testing.
"""
from functools import lru_cache
import math

import pygame


def tint(color, factor):
    return tuple(min(255, round(channel * factor)) for channel in color)


def rounded(surface, rect, color):
    """Build a soft oval highlight toward the upper-left court light."""
    for layer in range(32):
        t = layer / 32
        area = rect.inflate(-round(rect.w * t), -round(rect.h * t))
        area.move_ip(-round(rect.w * .22 * t), -round(rect.h * .26 * t))
        pygame.draw.ellipse(surface, tint(color, .62 + .53 * math.sin(t * math.pi / 2)), area)


@lru_cache(maxsize=32)
def head_art(hair, band, facing, mood):
    surf = pygame.Surface((128, 128), pygame.SRCALPHA)
    skin = (255, 208, 168)
    ink = (61, 42, 53)
    skull = pygame.Rect(9, 11, 110, 108)
    rounded(surf, skull, hair)
    # Swept locks follow the crown and meet the band at the temples.
    for x, y, width in ((24,22,72),(19,28,66),(17,35,56)):
        pygame.draw.arc(surf, tint(hair,1.22), (x,y,width,41), .85, 2.98, 2)
    if facing:
        rounded(surf, pygame.Rect(17, 34, 94, 82), skin)
        for x in (44, 84):
            if mood == "happy":
                pygame.draw.arc(surf, ink, (x-6, 64, 12, 10), 0, math.pi, 3)
            else:
                pygame.draw.ellipse(surf, ink, (x-4, 63, 9, 13))
                pygame.draw.circle(surf, (255, 251, 236), (x, 65), 2)
            pygame.draw.ellipse(surf, (242, 155, 145), (x-8, 79, 15, 6))
        angles = (0, math.pi) if mood == "sad" else (math.pi, 2*math.pi)
        pygame.draw.arc(surf, ink, (55, 86, 18, 12), *angles, 3)
    else:
        rounded(surf, pygame.Rect(92, 56, 23, 38), skin)
        rounded(surf, pygame.Rect(89, 64, 17, 22), (236, 164, 134))
        pygame.draw.polygon(surf, tint(band,.72), [(20,57),(7,66),(4,82),(20,70)])
        pygame.draw.polygon(surf, band, [(22,57),(15,70),(21,77),(28,61)])
    # Project a latitude strip around the skull. The endpoints meet its silhouette.
    for i in range(60):
        corners = []
        for j, latitude in ((i,.20),(i+1,.20),(i+1,.39),(i,.39)):
            angle = math.pi*j/60
            radius = math.sqrt(1-latitude**2)
            corners.append((64+55*radius*math.cos(angle),
                            65-54*latitude+8*radius*math.sin(angle)))
        pygame.draw.polygon(surf, tint(band,.72+.36*math.sin((i+.5)*math.pi/70)), corners)
    return surf


@lru_cache(maxsize=12)
def jersey_art(shirt, facing):
    surf = pygame.Surface((96,114), pygame.SRCALPHA)
    rounded(surf, pygame.Rect(15, 85, 67, 27), (52, 65, 87))
    shape = [(32,7),(64,7),(82,17),(94,42),(78,50),(72,43),
             (77,89),(63,96),(21,91),(23,43),(16,51),(2,43),(13,18)]
    pygame.draw.polygon(surf, shirt, shape)
    # Shade only pixels inside the sewn silhouette.
    strip = pygame.Surface((1,94), pygame.SRCALPHA)
    for x in range(96):
        shade = .68+.42*math.sin(math.pi*(x+18)/116)
        strip.fill((*tint((235,235,245),shade),255))
        surf.blit(strip,(x,0),special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.lines(surf, tint(shirt,.68), False, [(32,10),(45,20 if facing else 15),(60,11)],4)
    pygame.draw.lines(surf, tint(shirt,1.16), False, [(16,20),(29,13),(33,13)],3)
    pygame.draw.lines(surf, tint(shirt,.76), False, [(23,86),(48,90),(74,86)],3)
    pygame.draw.lines(surf, tint(shirt,.84), False, [(24,44),(32,63),(28,79)],2)
    return surf


@lru_cache(maxsize=256)
def resized(art, width, height):
    return pygame.transform.smoothscale(art,(width,height))


@lru_cache(maxsize=1)
def _ball_base():
    surf = pygame.Surface((64,64),pygame.SRCALPHA)
    rounded(surf,pygame.Rect(1,1,62,62),(227,246,79))
    return surf


_HOLE_RIM = tuple((math.cos(i*math.tau/10), math.sin(i*math.tau/10)) for i in range(10))


def ball_art(orientation=(1,0,0,0), right=(1,0,0), up=(0,0,1), forward=(0,1,0)):
    from .ball_spin import HOLES
    from .fusion import rotate_vector, dot

    surf = _ball_base().copy()
    w,x,y,z = orientation
    inverse = (w,-x,-y,-z)
    right, up, forward = (rotate_vector(inverse,v) for v in (right,up,forward))
    for hole in HOLES:
        depth = -dot(hole,forward)
        if depth < .14:
            continue
        x, y = dot(hole,right), -dot(hole,up)
        cx, cy = 31.5+29.8*x, 31.5+29.8*y
        length = math.hypot(x,y)
        dx,dy = (x/length,y/length) if length else (1.,0.)
        outline = [(cx+3.5*(dx*depth*u-dy*v), cy+3.5*(dy*depth*u+dx*v)) for u,v in _HOLE_RIM]
        pygame.draw.polygon(surf,(round(82+57*depth),round(104+55*depth),42),outline)
    return surf
