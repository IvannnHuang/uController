"""Venue around the court: stands, crowd reactions and crowd sound (plan M1-P2-venue-audience).

Parent: M1-P2. Rendering and audio only; headless.
"""
import os
import unittest
from types import SimpleNamespace

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame

from desktop import config as C
from desktop import venue_art
from desktop.audio import crowd_clip


def point(kind, now, state='point'):
    """A decided point whose feedback started at `now`."""
    pause = 60 if state == 'over' else C.POINT_PAUSE
    return SimpleNamespace(state=state, feedback=('WINNER!' if kind == 'good' else 'MISSED', kind, now + pause))


class Venue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        from desktop.render import Renderer
        cls.Renderer = Renderer
        cls.renderer = Renderer(pygame.display.set_mode((C.WIDTH, C.HEIGHT)))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_crowd_layout_is_fixed_and_outside_the_court(self):
        crowd = venue_art.spectators()
        self.assertEqual(crowd, venue_art.spectators.__wrapped__())
        self.assertGreater(len(crowd), 120)
        for stand, x, y, z, *_ in crowd:
            self.assertTrue(abs(x) > C.COURT_W / 2 + 3 or y > C.HALF_L + 3, (stand, x, y))
            self.assertGreater(z, 0)

    def test_crowd_reacts_to_decided_points_only(self):
        self.assertEqual(venue_art.reaction(point('good', 10), 10.5)[:2], ('cheer', .5))
        self.assertEqual(venue_art.reaction(point('bad', 10), 10.5)[0], 'groan')
        self.assertEqual(venue_art.reaction(point('bad', 10), 10.5, any_point=True)[0], 'cheer')
        self.assertIsNone(venue_art.reaction(point('warn', 10), 10.5))        # a two-ball tie
        self.assertIsNone(venue_art.reaction(point('good', 10), 13))          # over after the cheer
        self.assertIsNone(venue_art.reaction(SimpleNamespace(state='rally', feedback=('GOOD', 'good', 11)), 10.5))
        self.assertEqual(venue_art.reaction(point('good', 10, 'over'), 12.5)[0], 'cheer')   # match win lasts longer

    def test_reaction_ripples_through_seat_groups(self):
        overlays = self.renderer._crowd
        self.assertEqual(len(venue_art.active_overlays(overlays, ('cheer', .05, venue_art.CHEER_S))), 1)
        self.assertEqual(len(venue_art.active_overlays(overlays, ('cheer', .5, venue_art.CHEER_S))), venue_art.GROUPS)
        self.assertEqual(venue_art.active_overlays(overlays, None), [])

    def test_f4_switches_to_the_plain_court(self):
        renderer = self.renderer
        try:
            self.Renderer.show_venue = False
            self.assertIs(renderer.background, renderer._plain)
            self.Renderer.show_venue = True
            self.assertIs(renderer.background, renderer._venue)
        finally:
            self.Renderer.show_venue = True
        # The stands add detail around the court; the score bar stays darker than the open sky.
        def brightness(layer, rect):
            return sum(pygame.transform.average_color(layer, pygame.Rect(rect))[:3]) / 3
        for layer in (renderer._venue, renderer._plain):
            self.assertLess(brightness(layer, (0, 0, C.WIDTH, 60)) + 40, brightness(layer, (0, 110, 200, 40)))
        self.assertNotEqual(pygame.image.tobytes(renderer._venue, 'RGB'), pygame.image.tobytes(renderer._plain, 'RGB'))

    def test_sky_above_the_tree_line_and_grass_below(self):
        from desktop import sky_art
        line = sky_art.skyline(self.renderer.cam, C.HEIGHT)
        r, g, b, _ = self.renderer._plain.get_at((20, line - 25))
        self.assertGreater(b, r + 40)                                # blue sky
        r, g, b, _ = self.renderer._plain.get_at((20, line + 60))
        self.assertGreater(g, max(r, b))                             # grass

    def test_crowd_clips_are_bounded_stereo_samples(self):
        for kind in ('cheer', 'groan'):
            samples = crowd_clip(kind, 22050, 2)
            self.assertEqual(len(samples) % 2, 0)
            self.assertGreater(len(samples), 22050)
            self.assertLessEqual(max(abs(v) for v in samples), 30000)
