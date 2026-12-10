"""2v2 vs CPUs and the two-ball option (plan M1-P2-doubles-two-balls), desktop and native.

Parent: M1-P2. Synthetic balls and swings only.
"""
import importlib.util
import subprocess
import unittest

from desktop import config as C
from desktop.game.match import Match
from desktop.game.shots import solve_launch
from desktop.paddle import Swing, aim_vectors

STATES = {'ready': 0, 'serve': 1, 'serve_wait': 2, 'rally': 3, 'point': 4, 'over': 5}
WON = {None: -1, 'player': 0, 'ai': 1}


def rally(team, balls, seed=8):
    m = Match(seed)
    m.set_mode(team, balls)
    m.live_pose = aim_vectors(0, 0)
    m.set_live(1, aim_vectors(0, 0))
    m.state, m.is_serve = 'rally', False
    return m


def incoming(m, flight, x, now=0.0, land_x=None):
    """A CPU ball from the far baseline toward (land_x, -4.5) as `flight`."""
    m._use_flight(flight)
    origin = (x, 6, .9)
    m._launch('ai', origin, solve_launch(origin, (x if land_x is None else land_x, -4.5), 2.5), now)
    m.second_at = None
    m._rest()


def play(m, swings, until=4.0, dt=.005):
    """Deliver each swing shortly after its peak, as recognition does."""
    pending = list(swings)
    for tick in range(1, int(until / dt)):
        now = tick * dt
        ready = [s for s in pending if now >= s.time + .04]
        pending = [s for s in pending if s not in ready]
        m.update(now, dt, ready)


def flight(m, index):
    m._use_flight(index)
    state = {name: getattr(m, name) for name in ('ball', 'receiver', 'hitter', 'done', 'won', 'ball_seat',
                                                  'ball_cpu', 'contact')}
    m._rest()
    return state


def autoplay(team, balls, frames, seed=None):
    """Desktop twin of probe 'multi': each seat swings at its own incoming ball."""
    from native_reference import Random
    m = Match()
    m.rng = Random(1) if seed is None else Random(seed)
    m.set_mode(team, balls)
    m.live_pose = aim_vectors(0, 0)
    m.set_live(1, aim_vectors(0, 0))
    m.start(0)
    rows = []
    for i in range(frames):
        now = i * .01
        swings = {}
        for f in range(m.flights):
            m._activate(f)
            if (f == 0 and m.waiting_serve) or (m.ball is not None and m.receiver == 'player'
                                                and m.contact and now >= m.contact[0]):
                swings[m.ball_seat] = Swing(now, .5, 500, stroke='forehand', decision_time=now, seat=m.ball_seat)
        m._rest()
        m.update(now, .01, list(swings.values()))
        row = [STATES[m.state], m.score['player'], m.score['ai'], m.hits, m.rally]
        for f in range(2):
            if f < m.flights:
                m._activate(f)
            live = f < m.flights and m.ball is not None
            row += [int(live), int(m.done), WON[m.won], m.ball_seat, m.ball_cpu, *(m.ball.pos if live else (0, 0, 0))]
        m._rest()
        row += [m.paddle_pos[0], m._other_seat['paddle_pos'][0], m.ai_pos[0], m._other_cpu['ai_pos'][0]]
        rows.append(row)
    return rows


class TwoBalls(unittest.TestCase):
    def test_one_swing_returns_both_balls(self):
        m = rally(False, 2)
        incoming(m, 0, -.06)
        incoming(m, 1, .06)
        play(m, [Swing(m.ideal_time, .5, 600, stroke='forehand')], until=3.0)
        self.assertEqual(m.hits, 2)
        self.assertEqual((flight(m, 0)['hitter'], flight(m, 1)['hitter']), ('player', 'player'))

    def test_point_waits_for_both_balls_and_needs_both_won(self):
        m = rally(False, 2)
        m._finish('player', 'WINNER!', 1.0)
        self.assertEqual((m.state, m.score), ('rally', {'player': 0, 'ai': 0}))
        self.assertTrue(m.done and m.ball is None)
        m._use_flight(1)
        m._finish('player', 'WINNER!', 1.2)
        m._rest()
        self.assertEqual((m.state, m.score['player'], m.feedback[0]), ('point', 1, 'BOTH BALLS!'))

    def test_split_balls_are_a_tie(self):
        m = rally(False, 2)
        server = m.server
        m._finish('player', 'WINNER!', 1.0)
        m._use_flight(1)
        m._finish('ai', 'MISSED', 1.2)
        m._rest()
        self.assertEqual((m.state, m.score, m.feedback[0]), ('point', {'player': 0, 'ai': 0}, 'TIE'))
        m.update(1.2 + C.POINT_PAUSE + .01, .01, [])
        self.assertEqual((m.state, m.server), ('serve', server))

    def test_one_ball_mode_scores_at_once(self):
        m = rally(False, 1)
        m._finish('ai', 'MISSED', 1.0)
        self.assertEqual((m.state, m.score['ai']), ('point', 1))

    def test_cpu_puts_the_second_ball_in_play_after_the_serve(self):
        rows = autoplay(False, 2, 400)
        first = next(i for i, row in enumerate(rows) if row[0] == STATES['rally'])
        second = next(i for i, row in enumerate(rows) if row[13])
        self.assertAlmostEqual((second - first) * .01, C.BALL2_DELAY, delta=.03)
        self.assertGreater(rows[second][19], C.NET_Y)          # from the CPU's side


class Team(unittest.TestCase):
    def test_landing_half_picks_the_receiver(self):
        for land_x, seat in ((-2.5, 0), (2.5, 1)):
            m = rally(True, 1)
            incoming(m, 0, 0, land_x=land_x)
            self.assertEqual(flight(m, 0)['ball_seat'], seat)
            m.update(.3, .01, [])
            near = m.seat_view(seat)['paddle_pos'][0]
            self.assertLess(abs(near - land_x), abs(m.home_x(seat) - land_x) + .001)
            self.assertAlmostEqual(m.seat_view(1 - seat)['paddle_pos'][0], m.home_x(1 - seat), places=2)

    def test_each_player_only_hits_their_own_ball(self):
        for swing_seat, hits in ((0, 0), (1, 1)):
            m = rally(True, 1)
            incoming(m, 0, 0, land_x=1.5)
            play(m, [Swing(m.ideal_time, .5, 600, stroke='forehand', seat=swing_seat)], until=3.0)
            self.assertEqual(m.hits, hits, swing_seat)

    def test_player_shot_goes_to_the_cpu_on_that_half(self):
        m = rally(True, 1)
        origin = (0, -6, .9)
        m._launch('player', origin, solve_launch(origin, (1.8, 4.5), 2.5), 0)
        self.assertEqual(flight(m, 0)['ball_cpu'], 1)
        m.update(.3, .01, [])
        self.assertGreater(m.cpu_pos(1)[0], m.home_x(1))

    def test_serve_rotates_between_teams_and_teammates(self):
        expected = [(0, 'player', 0), (2, 'ai', 0), (4, 'player', 1), (6, 'ai', 1), (8, 'player', 0)]
        for total, side, seat in expected:
            m = Match(3)
            m.set_mode(True, 1)
            m.score = {'player': total - total // 2, 'ai': total // 2}
            m._new_point(m.server, 0)
            m._serve(0)
            ball = flight(m, 0)
            self.assertEqual(m.server, side, total)
            self.assertEqual(ball['ball_seat' if side == 'player' else 'ball_cpu'], seat, total)
            self.assertAlmostEqual(ball['ball'].pos[0], m.home_x(seat), places=6)

    def test_short_ball_draws_only_its_receiver_to_the_net(self):
        m = rally(True, 1)
        origin = (0, 6, .9)
        m._launch('ai', origin, solve_launch(origin, (1.5, -1.5), 2.0), 0)
        self.assertTrue(m.seat_view(1)['net'])
        self.assertFalse(m.seat_view(0)['net'])


@unittest.skipUnless(importlib.util.find_spec('ziglang'), 'native tests require ziglang')
class NativeMultiParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_sdk import SdkTests
        SdkTests.setUpClass()
        cls.native = SdkTests

    @classmethod
    def tearDownClass(cls):
        cls.native.tearDownClass()

    def probe(self, team, balls, frames):
        result = subprocess.run([str(self.native.executable), 'multi', str(team), str(balls), str(frames)],
                                text=True, capture_output=True, check=True)
        return [[float(value) for value in row.split()] for row in result.stdout.splitlines()]

    def test_modes_track_desktop_rules(self):
        # Each ball and the players are compared on their own: float32 deadlines can shift either
        # ball's events by a fixed step independently.
        parts = ((0, 5, 0), (5, 13, .06), (13, 21, .06), (21, 25, .06))
        for team, balls in ((0, 2), (1, 1), (1, 2)):
            native, desktop = self.probe(team, balls, 340), autoplay(team, balls, 340)
            for i, row in enumerate(native):
                nearby = desktop[max(0, i - 3):i + 4]
                for low, high, tolerance in parts:
                    self.assertTrue(any(all(abs(a - b) <= tolerance for a, b in zip(row[low:high], other[low:high]))
                                        for other in nearby), (team, balls, i, low))

    def test_two_ball_points_score_only_a_sweep(self):
        sweeps = ties = 0
        for team in (0, 1):
            rows = self.probe(team, 2, 6000)
            for before, row in zip(rows, rows[1:]):
                both = row[6] and row[14]
                if not both or (before[6] and before[14]):
                    continue
                if row[7] == row[15]:
                    sweeps += 1
                    winner = 1 + int(row[7])
                    self.assertEqual(row[winner], before[winner] + 1)
                else:
                    ties += 1
                    self.assertEqual((row[0], row[1:3]), (STATES['point'], before[1:3]))
        self.assertGreater(sweeps, 0)


def extra_state(mode='team', balls=2):
    """The snapshot `extra` object as main.cpp writes it."""
    return dict(mode=mode, balls=balls, seat=[0, 1], cpu=[0, 1], done=[False, False],
                ball2=dict(pos=[1.2, 3.0, 1.1], vel=[0, -6, 1]), contact2=[2.5, [1.3, -5.5, .9]],
                receiver2='player', bounced2=0, scale2=.6, paddle2=[1.5, -6.2, .9],
                pose2=[[0, 1, 0], [0, 0, 1]], flash2=0.0, cpu2=[1.5, 6.0])


class Display(unittest.TestCase):
    def test_extra_state_decodes_to_four_players_and_two_balls(self):
        import json
        from test_device import packet
        from desktop.device import decode, interpolate
        from desktop.render import play_mode, scene
        data = packet()
        data['extra'] = extra_state()
        _, match = decode(json.dumps(data))
        seats, cpus, balls = scene(match)
        self.assertEqual((len(seats), len(cpus), len(balls)), (2, 2, 2))
        self.assertEqual(play_mode(match), (True, 2))
        self.assertEqual([b[0].slot for b in balls], [0, 1])
        self.assertEqual(balls[1][3], 1)                       # ball 2 belongs to P2
        later = json.loads(json.dumps(data))
        later['extra']['ball2']['pos'] = [1.2, 2.0, 1.1]
        shown = interpolate(match, decode(json.dumps(later))[1], .5)
        self.assertAlmostEqual(shown.extra.ball2.pos[1], 2.5)
        _, solo = decode(json.dumps(packet()))                 # older firmware: no extra
        self.assertEqual(len(scene(solo)[2]), 1)
        for bad in (dict(mode='quad'), dict(balls=3), dict(seat=[0, 2]), dict(paddle2=[0, 0])):
            broken = json.loads(json.dumps(data))
            broken['extra'].update(bad)
            with self.assertRaises(ValueError):
                decode(json.dumps(broken))

    def test_demo_draws_team_and_two_balls(self):
        import os
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        import pygame
        from types import SimpleNamespace
        from desktop.render import Renderer
        pygame.init()
        self.addCleanup(pygame.quit)
        renderer = Renderer(pygame.display.set_mode((C.WIDTH, C.HEIGHT)))
        m = rally(True, 2)
        incoming(m, 0, -1, land_x=-2)
        incoming(m, 1, 1, land_x=2)
        paddle = SimpleNamespace(label='DEMO', ready=True, status_line='', stroke='forehand',
                                 rate_dps=0, stats=None, display_pose=((0, 1, 0), (0, 0, 1)))
        for tick in range(120):
            m.update(tick * .02, .02, [])
            renderer.draw(m, paddle, tick * .02)
        self.assertIn(('near', 1), renderer._figure_motion)
        self.assertIn(('cpu', 1), renderer._figure_motion)

    def test_team_menu_sends_mode_to_the_host(self):
        import json
        import os
        from types import SimpleNamespace
        from unittest.mock import patch
        from test_duel import SerialBoard
        from desktop import duel
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        pg = duel.pygame
        pg.init()
        self.addCleanup(pg.quit)
        pg.display.set_mode((960, 540))
        boards = [SerialBoard('first', False), SerialBoard('second', True)]
        for board in boards:
            board.state['extra'] = extra_state('solo', 1)
        written = SerialBoard.write

        def firmware_write(board, line):
            """Like config 50d986af: a mode command sets `extra`, and a 2v2 host reports "solo"."""
            count = written(board, line)
            message = json.loads(line)
            if message['action'] == 'mode':
                team, balls = map(int, message['data'].split())
                board.state['extra'] = extra_state('team' if team else 'solo', balls)
                board.state['role'] = 'solo' if team else 'host'
            return count
        drawn = []
        ports = [SimpleNamespace(device=f'COM{i+3}', vid=0x2e8a, pid=9, serial_number=s.state['session'])
                 for i, s in enumerate(boards)]
        count = 0

        def events():
            nonlocal count
            count += 1
            keys = {1: pg.K_b, 2: pg.K_3, 30: pg.K_ESCAPE, 31: pg.K_ESCAPE}
            return [pg.event.Event(pg.KEYDOWN, key=keys[count])] if count in keys else []
        args = SimpleNamespace(port=None, port2=None, fullscreen=False)
        draw = duel.Renderer.draw
        with patch.object(duel.list_ports, 'comports', return_value=ports), \
             patch.object(duel.serial, 'Serial', side_effect=boards), \
             patch.object(SerialBoard, 'write', firmware_write), \
             patch.object(duel.Renderer, 'draw', lambda *a, **k: (drawn.append(1), draw(*a, **k))), \
             patch.object(pg.event, 'get', side_effect=events):
            self.assertEqual(duel.choose_mode(args), 0)
        self.assertTrue(drawn)                                  # the full 2v2 view, not only the court
        actions = [(m['action'], m.get('data')) for m in boards[0].actions]
        self.assertIn(('mode', '1 2'), actions)
        self.assertLess(actions.index(('host', None)), actions.index(('mode', '1 2')))
        self.assertNotIn('mode', [m['action'] for m in boards[1].actions])
        self.assertEqual(args.balls, 2)
        swings = [m['data'].split() for m in boards[0].actions if m['action'] == 'peer']
        self.assertTrue(any(int(v[7]) == 1 for v in swings))   # P2's swing is still relayed
