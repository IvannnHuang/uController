"""Out shots and kitchen-line volleys (plan M1-P2-out-shots-net-play), desktop and native.

Parent: M1-P2. Synthetic balls and swings only.
"""
import importlib.util
import unittest
from unittest.mock import patch

from desktop import config as C
from desktop.game.match import Match
from desktop.game.physics import Ball, in_court
from desktop.game.shots import mishit, solve_launch, spray, NO_MISS
from desktop.paddle import Swing, aim_vectors, paddle_anchor


def outcome(pos, vel, gravity=C.G):
    """'net', 'out' or 'in' for a flight from the hitter (player side) toward Y > 0."""
    ball = Ball(pos, vel, gravity=gravity)
    for _ in range(4000):
        for kind, a, b in ball.step(C.PHYSICS_DT):
            if kind == 'net':
                return 'net'
            if kind == 'bounce':
                return 'in' if b > 0 and in_court(a, b) else 'out'
    return 'out'


def spray_play(offset):
    """Desktop twin of probe 'spray': one forward swing at ideal + offset."""
    m = Match(8)
    m.state, m.is_serve = 'rally', False
    origin = (0, 6, .9)
    m._launch('ai', origin, solve_launch(origin, (0, -4.5), 2.5), 0)
    swing = Swing(m.ideal_time + offset, .5, 600, stroke='forehand')
    for tick in range(1, 800):
        now = tick * .005
        sent = swing is not None and now >= swing.time + .04
        m.update(now, .005, [swing] if sent else [])
        if sent:
            swing = None
        if m.hits or m.state != 'rally':
            break
    return m


def volley_play(shots, net, target_y, apex, swing_on):
    """Desktop twin of probe 'volley'."""
    m = Match(8)
    m.state, m.is_serve = 'rally', False
    m.shots = shots
    m.at_net['player'] = bool(net)
    head = aim_vectors(0, 0)[1]
    m.paddle_pos = list(paddle_anchor((.3, -C.NET_Y if net else C.PLAYER_Y, C.CONTACT_Z), head))
    origin = (.3, 2.6, .9)
    m._launch('ai', origin, solve_launch(origin, (.3, target_y), apex), 0)
    plan = (m.contact, m.contact_volley, m.at_net['player'])
    swing = Swing(m.ideal_time, .5, 600, stroke='forehand') if m.contact and swing_on else None
    for tick in range(1, 1200):
        now = tick * .005
        sent = swing is not None and now >= swing.time + .04
        m.update(now, .005, [swing] if sent else [])
        if sent:
            swing = None
        if m.hits or m.state != 'rally':
            break
    return plan, m


VOLLEY_ROWS = [  # earlier shots, player at net, target y, apex, swing
    (2, 1, -4.5, 1.4, 1),   # third shot driven at the net player: volley
    (1, 1, -4.5, 1.4, 1),   # the return must bounce (two-bounce rule)
    (2, 1, -5.5, 4.5, 1),   # lob over the net player: back, after the bounce
    (2, 1, -4.5, 1.4, 0),   # no swing on a volley: the point is lost
    (2, 0, -4.5, 1.4, 1),   # player at the baseline: after the bounce
]


class MishitTests(unittest.TestCase):
    def test_perfect_and_good_always_land_in(self):
        for power in (0, .5, 1):
            for error in (-C.GOOD_WINDOW, -.1, 0, .1, C.GOOD_WINDOW):
                for offset in (0, .2, .3):
                    with self.subTest(power=power, error=error, offset=offset):
                        m = Match(8)
                        m.ball = Ball((1.0, C.PLAYER_Y, C.CONTACT_Z))
                        m._player_hit(Swing(1, power, 500, stroke='forehand'), error, 1.4, offset)
                        self.assertEqual(outcome(m.ball.pos, m.ball.vel, m.ball.gravity), 'in')

    def test_spray_grows_from_the_good_window_to_the_window_edge(self):
        self.assertEqual(spray(.15, True), NO_MISS)
        self.assertEqual(spray(C.HIT_LATE, False)[:3], (1, 1, 1))
        self.assertEqual(spray(-C.HIT_EARLY, False), (1, -1, 0, 1))
        self.assertEqual(spray(-C.HIT_EARLY, False, backhand=True)[1], 1)
        middle = spray(.3, False)[0]
        self.assertGreater(middle, 0)
        self.assertLess(middle, 1)
        reach = C.PADDLE_DRAW_HALF_WIDTH + C.BALL_R + C.CONTACT_ASSIST_MARGIN
        self.assertEqual(spray(0, True, -reach), (1, -1, 1, 0))     # edge contact sprays toward its side
        self.assertEqual(spray(0, True, C.SWEET_SPOT)[0], 0)

    def test_safe_targets_are_clamped_inside(self):
        target, _ = mishit((0, 5), 2.4, .9, (1, 1, 1, 0), True)
        self.assertLessEqual(target[0], C.SAFE_SIDE)
        self.assertLessEqual(target[1], C.HALF_L - C.SAFE_DEPTH_MARGIN)
        target, apex = mishit((1.5, 5), 2.4, .9, (1, 1, 1, 1), False)
        self.assertGreater(target[0], C.COURT_W / 2)
        self.assertGreater(target[1], C.HALF_L)
        self.assertAlmostEqual(apex, .9 + C.APEX_MIN_ABOVE_CONTACT)

    def test_bad_timing_goes_out_or_into_the_net(self):
        results = {}
        for offset in (0, .12, -.25, .25, -.35, .3, .55, -.78):
            m = spray_play(offset)
            self.assertEqual(m.hits, 1, offset)
            results[offset] = outcome(m.impact_position, m.ball.vel, m.ball.gravity)
        self.assertEqual([results[o] for o in (0, .12, -.25, .25)], ['in'] * 4)
        self.assertEqual([results[o] for o in (-.35, .3)], ['out'] * 2)   # EARLY/LATE past ~0.3 s go wide
        self.assertEqual(results[.55], 'out')      # late Rescue sails long
        self.assertEqual(results[-.78], 'net')     # very early Rescue is flat and finds the net


class NetPlayTests(unittest.TestCase):
    def test_volley_rules(self):
        rows = [volley_play(*row) for row in VOLLEY_ROWS]
        (plan, m) = rows[0]
        self.assertTrue(plan[1])
        self.assertAlmostEqual(plan[0][1][1], -C.NET_Y, delta=.05)
        self.assertTrue(C.VOLLEY_MIN_Z <= plan[0][1][2] <= C.VOLLEY_MAX_Z)
        self.assertEqual((m.hits, m.bounced), (1, 0))
        self.assertFalse(rows[1][0][1])
        self.assertEqual(rows[1][1].hits, 1)
        self.assertEqual((rows[2][0][1], rows[2][0][2]), (False, False))
        self.assertEqual(rows[2][1].hits, 1)
        self.assertTrue(rows[3][0][1])
        self.assertEqual((rows[3][1].hits, rows[3][1].score['ai']), (0, 1))
        self.assertFalse(rows[4][0][1])

    def test_dink_brings_both_sides_to_the_net(self):
        m = Match(8)
        m.state, m.is_serve, m.shots = 'rally', False, 1
        origin = (0, 6, .9)
        m._launch('ai', origin, solve_launch(origin, (0, -4.5), 2.5), 0)
        self.assertFalse(m.at_net['player'])
        swing = Swing(m.ideal_time, .5, 600, stroke='dink')
        for tick in range(1, 800):
            now = tick * .005
            m.update(now, .005, [swing] if now >= swing.time + .04 and not m._swing_buffer and not m.hits else [])
            if m.hits:
                break
        self.assertEqual(m.hits, 1)
        self.assertTrue(m.at_net['player'])
        self.assertTrue(m.at_net['ai'])
        for tick in range(1, 200):
            m.update(now + tick * .005, .005, [])
        self.assertLess(m.paddle_pos[1], -C.KITCHEN)                 # waits at the kitchen line,
        self.assertGreater(m.paddle_pos[1], C.PLAYER_Y + 1)          # not the baseline

    @patch.object(C, 'AI_MISS_BASE', 0.0)
    @patch.object(C, 'AI_VOLLEY_MISS', 0.0)
    def test_cpu_volleys_a_drive_at_the_net(self):
        m = Match(8)
        m.state, m.is_serve, m.shots = 'rally', False, 2
        m.at_net['ai'] = True
        m.ai_pos = [0, C.NET_Y]
        origin = (0, -2.6, .9)
        m._launch('player', origin, solve_launch(origin, (0, 4.5), 1.4), 0)
        self.assertTrue(m.contact_volley)
        for tick in range(1, 400):
            m.update(tick * .005, .005, [])
            if m.receiver == 'player':
                break
        self.assertEqual(m.receiver, 'player')                       # returned in the air
        self.assertEqual(m.rally, 1)

    def test_swing_before_the_opponent_hit_is_ignored(self):
        m = Match(8)
        m.state, m.is_serve = 'rally', False
        origin = (0, 6, .9)
        m._launch('ai', origin, solve_launch(origin, (0, -4.5), 2.5), 1.0)
        m._player_swing(Swing(.9, .5, 600, stroke='forehand'), 1.05)
        self.assertEqual(m._swing_buffer, [])
        m._player_swing(Swing(1.1, .5, 600, stroke='forehand'), 1.15)
        self.assertEqual(len(m._swing_buffer), 1)


@unittest.skipUnless(importlib.util.find_spec('ziglang'), 'native tests require ziglang')
class NativeNetPlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_sdk import SdkTests
        SdkTests.setUpClass()
        cls.sdk = SdkTests

    @classmethod
    def tearDownClass(cls):
        cls.sdk.tearDownClass()

    def probe(self, mode, rows):
        return self.sdk.probe(self.sdk, mode, rows)

    def test_native_spray_matches_desktop(self):
        offsets = (0, .12, -.25, .25, -.35, .3, .55, -.78)
        for offset, row in zip(offsets, self.probe('spray', [(o,) for o in offsets])):
            with self.subTest(offset=offset):
                m = spray_play(offset)
                hits, tx, ty, apex = row[:4]
                self.assertEqual(int(hits), m.hits)
                self.assertAlmostEqual(tx, m.last_shot[0][0], delta=.02)
                self.assertAlmostEqual(ty, m.last_shot[0][1], delta=.02)
                self.assertAlmostEqual(apex, m.last_shot[1], delta=.02)
                self.assertEqual(outcome(row[4:7], row[7:10], row[10]),
                                 outcome(m.impact_position, m.ball.vel, m.ball.gravity))

    def test_native_volley_rules_match_desktop(self):
        for spec, row in zip(VOLLEY_ROWS, self.probe('volley', VOLLEY_ROWS)):
            with self.subTest(row=spec):
                (contact, volley, planned_net), m = volley_play(*spec)
                valid, native_volley, y, z, native_net, hits, player, ai, end_net = row
                self.assertEqual((int(valid), int(native_volley), int(native_net)),
                                 (contact is not None, volley, planned_net))
                self.assertAlmostEqual(y, contact[1][1], delta=.03)
                self.assertAlmostEqual(z, contact[1][2], delta=.03)
                self.assertEqual((int(hits), int(player), int(ai), int(end_net)),
                                 (m.hits, m.score['player'], m.score['ai'], m.at_net['player']))
