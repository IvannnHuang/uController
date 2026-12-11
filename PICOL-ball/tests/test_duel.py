"""Two-paddle menu, USB relay and split-screen checks using synthetic boards.
Parent: M1-P2 two-player plan. Physical transport acceptance needs both boards.
"""
import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_device import packet
from desktop import duel
from desktop.device_schema import LEGACY_CONFIG_IDS, config_id


class SerialBoard:
    def __init__(self, name, remote):
        self.state = packet()
        self.state.update(session=name, config=config_id(), duel=1, role='solo', near=1,
                          event=[0, 0, 0, .5], now=20 if remote else 100)
        self.remote = remote
        self.actions = []
        self.step = 0
        self.closed = False

    @property
    def in_waiting(self):
        return 4096

    def read(self, count):
        self.step += 1
        self.state['seq'] += 1
        self.state['now'] += .016
        if self.remote and self.step == 8:
            self.state['event'] = [1, 1, self.state['now']-.1, .75, 640.0, 1.75]   # peak dps and accel are relayed
        return json.dumps(self.state).encode()+b'\n'

    def write(self, line):
        msg = json.loads(line)
        self.actions.append(msg)
        self.state['ack'] = msg['seq']
        if msg['action'] in ('controller', 'host'):
            self.state['role'] = msg['action']
        return len(line)

    def close(self):
        self.closed = True


class DuelTests(unittest.TestCase):
    def test_results_report_timing_only_for_completed_hits(self):
        host = duel.Endpoint('host')
        host.peer_stroke = 'backhand'
        def report(message, near, until, event=(0, 0, 0, 0)):
            packet = dict(role='host', near=near, now=until - 1, event=list(event))
            host.remember_result(packet, SimpleNamespace(feedback=[message, 'good', until]))
        report('GOOD', 2, 10, event=(3, 0, 9, .5))         # Player 1 hit; court turned to Player 2
        self.assertEqual(host.results, {1: ('forehand', 'GOOD')})
        report('LATE', 1, 11)                                # Player 2 hit
        self.assertEqual(host.results[2], ('backhand', 'LATE'))
        report('MISSED', 1, 12)                              # Player 1 missed: no timing grade
        self.assertEqual(host.results[1], (None, 'MISS'))
        report('WINNER!', 2, 13)                             # other point texts change nothing
        self.assertEqual(host.results[2], ('backhand', 'LATE'))

    def test_picking_a_mode_maximizes_the_window(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        pg = duel.pygame
        pg.init()
        self.addCleanup(pg.quit)
        pg.display.set_mode((960, 540), pg.RESIZABLE)
        args = SimpleNamespace(port=None, port2=None, fullscreen=False)
        window = SimpleNamespace(maximize=lambda: calls.append('max'))
        for choice, full, expected in ((1, False, ['max']), (1, True, []), (0, False, [])):
            calls = []
            with patch.object(duel, 'menu', return_value=(choice, 1)), \
                 patch.object(pg.display, 'is_fullscreen', return_value=full), \
                 patch.object(pg, 'Window', SimpleNamespace(from_display_module=lambda: window)):
                self.assertEqual(duel.choose_mode(args), choice)
            self.assertEqual(calls, expected, (choice, full))   # full screen and quitting stay as they are

    def test_menu_usb_clock_translation_and_two_viewports(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        pg = duel.pygame
        pg.init()
        self.addCleanup(pg.quit)
        screen = pg.display.set_mode((960,540))
        boards = [SerialBoard('first', False), SerialBoard('second', True)]
        boards[0].state['config'] = sorted(LEGACY_CONFIG_IDS)[0]   # older firmware still pairs
        ports = [SimpleNamespace(device=f'COM{i+3}', vid=0x2e8a, pid=9, serial_number=s.state['session'])
                 for i,s in enumerate(boards)]
        count = 0
        def events():
            nonlocal count
            count += 1
            if count in (1, 19, 20):
                key = pg.K_2 if count == 1 else pg.K_ESCAPE
                return [pg.event.Event(pg.KEYDOWN, key=key)]
            return []
        with patch.object(duel.list_ports, 'comports', return_value=ports), \
             patch.object(duel.serial, 'Serial', side_effect=boards), \
             patch.object(pg.event, 'get', side_effect=events):
            self.assertEqual(duel.choose_mode(SimpleNamespace(port=None, port2=None, fullscreen=False)), 0)
        peer = [m['data'].split() for m in boards[0].actions if m['action']=='peer']
        swings = [v for v in peer if int(v[7])==1]
        self.assertEqual(len(swings), 1)
        self.assertAlmostEqual(float(swings[0][8]), 100.028, delta=.05)
        self.assertEqual(float(swings[0][10]), 640.0)
        self.assertEqual(float(swings[0][11]), 1.75)
        self.assertTrue(all(b.closed for b in boards))

    def test_reconnect_binds_same_board_at_new_port(self):
        first, second = duel.Endpoint('host'), duel.Endpoint('controller')
        first.identity, second.identity = 'one','two'
        ports = [SimpleNamespace(device='COM9',vid=0x2e8a,pid=9,serial_number='two')]
        with patch.object(duel.list_ports,'comports',return_value=ports), patch.object(duel.serial,'Serial'):
            duel.attach([first,second], ('COM3','COM4'), 100)
        self.assertIsNone(first.link)
        self.assertEqual(second.port,'COM9')
