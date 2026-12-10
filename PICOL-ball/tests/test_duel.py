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
from desktop.device_schema import config_id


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
            self.state['event'] = [1, 1, self.state['now']-.1, .75]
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
    def test_detected_swing_gets_timing_without_a_completed_hit(self):
        host = duel.Endpoint('host')
        host.opportunities.append((2, 10, 9, 11))
        for peak, grade in ((9.65,'EARLY'), (9.85,'GOOD'), (10.02,'PERFECT'), (10.06,'GOOD'), (10.3,'LATE')):
            self.assertEqual(host.swing_timing(2, peak), grade)
        self.assertEqual(host.swing_timing(1, 10), '-')

    def test_menu_usb_clock_translation_and_two_viewports(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        pg = duel.pygame
        pg.init()
        self.addCleanup(pg.quit)
        screen = pg.display.set_mode((960,540))
        boards = [SerialBoard('first', False), SerialBoard('second', True)]
        boards[0].state['config'] = config_id(include_stroke_gate=False, amplitude_weight=0.05,
                                             include_pair_margin=False)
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
        self.assertTrue(all(b.closed for b in boards))

    def test_reconnect_binds_same_board_at_new_port(self):
        first, second = duel.Endpoint('host'), duel.Endpoint('controller')
        first.identity, second.identity = 'one','two'
        ports = [SimpleNamespace(device='COM9',vid=0x2e8a,pid=9,serial_number='two')]
        with patch.object(duel.list_ports,'comports',return_value=ports), patch.object(duel.serial,'Serial'):
            duel.attach([first,second], ('COM3','COM4'), 100)
        self.assertIsNone(first.link)
        self.assertEqual(second.port,'COM9')
