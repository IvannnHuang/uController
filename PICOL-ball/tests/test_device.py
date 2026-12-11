"""Synthetic display-protocol and interpolation checks; parent: Pico processing plan."""
import copy
import json
import os
import unittest
from types import SimpleNamespace

from desktop.device import decode, interpolate
from desktop.device_schema import MATCH_FIELDS
from desktop.game.match import Match


def packet():
    game = Match(seed=1)
    game.start(0)
    values = [getattr(game, name) for name in MATCH_FIELDS[:-2]]
    values.append(dict(pos=game.ball.pos, vel=game.ball.vel, trail=[]))
    values.append(None)
    return dict(v=3, type='state', session='synthetic', seq=1, ack=-1, now=0,
                ready=True, pose=((0, 1, 0), (0, 0, 1)), rate=0, status='Ready',
                motion='forehand', match=values)


class DeviceTests(unittest.TestCase):
    def test_snapshot_renders_without_desktop_simulation(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        import pygame
        from desktop import config as C
        from desktop.render import Renderer
        pygame.init()
        try:
            renderer = Renderer(pygame.display.set_mode((C.WIDTH, C.HEIGHT)))
            data, match = decode(json.dumps(packet()))
            paddle = SimpleNamespace(label='PICO GAME', ready=True, game_ready=True,
                                     status_line='', detection_status='', left_handed=False,
                                     rate_dps=0, stats=None, stroke='forehand', display_pose=data['pose'])
            renderer.draw(match, paddle, 0, True)
        finally:
            pygame.quit()

    def test_solo_shares_the_menu_window_and_esc_returns_to_the_menu(self):
        """Like the relayed modes: the menu's resizable window is reused, a resize (or F11)
        rebuilds the view at the new size, and Esc goes back to the menu."""
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        from unittest.mock import patch
        import pygame
        from desktop import device, render
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((960, 540), pygame.RESIZABLE)       # the menu's window
        built = []
        init = render.Renderer.__init__

        def record(renderer, screen, **kw):
            built.append(screen.get_size())
            init(renderer, screen, **kw)
        count = 0

        def events():
            nonlocal count
            count += 1
            if count == 3:
                pygame.display.set_mode((800, 600), pygame.RESIZABLE)   # user resizes the window
            return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)] if count == 6 else []
        args = SimpleNamespace(smoke=0, train=False, port=None, debug=False, fullscreen=False, balls=1)
        with patch('desktop.sources.find_pico_port', return_value=None), \
             patch.object(render.Renderer, '__init__', record), \
             patch.object(pygame.event, 'get', side_effect=events):
            self.assertEqual(device._run_display(args), 'menu')
        self.assertEqual(built, [(960, 540), (800, 600)])
        self.assertTrue(pygame.display.get_init())                  # the window stays open for the menu

    def test_esc_from_solo_shows_the_menu_again(self):
        from unittest.mock import patch
        from desktop import device, duel
        args = SimpleNamespace(smoke=0, train=False)
        with patch.object(duel, 'choose_mode', side_effect=[1, 0]) as menu, \
             patch.object(device, '_run_display', return_value='menu'):
            self.assertEqual(device.run(args), 0)
        self.assertEqual(menu.call_count, 2)

    def test_rejects_malformed_state(self):
        for mutation in (lambda p: p.update(ready=1), lambda p: p.update(pose=[]),
                         lambda p: p.update(now=float('nan')),
                         lambda p: p['match'].__setitem__(0, [1]),
                         lambda p: p.update(match=[])):
            data = packet()
            mutation(data)
            with self.assertRaises(ValueError):
                decode(json.dumps(data))

    def test_interpolation_preserves_authoritative_state(self):
        _, previous = decode(json.dumps(packet()))
        current = copy.deepcopy(previous)
        current.ball.pos = [2, -6.2, .9]
        shown = interpolate(previous, current, .5)
        self.assertEqual(shown.ball.pos[0], 1)
        self.assertEqual(current.ball.pos[0], 2)
        self.assertEqual(previous.ball.pos[0], 0)
        current.bounced = 1
        self.assertIs(interpolate(previous, current, .5), current)
