"""Deep smashes and swing pace (plan M1-P2-smash-depth-pace), desktop and native.

Parent: M1-P2. Synthetic contacts and swings only.
"""
import importlib.util
import unittest

from desktop import config as C
from desktop.game.match import Match
from desktop.game.physics import Ball
from desktop.game.shots import pace, smash_depth
from desktop.paddle import Swing
from test_net_play import outcome

STROKES = {0: 'forehand', 1: 'backhand', 2: 'smash', 3: 'dink'}
# contact y, contact z, stroke label, swing accel (g), swing offset from the ideal moment
ROWS = [
    (-6.2, 1.6, 2, 1.0, 0),     # 0 smash from the baseline, Perfect: net
    (-6.2, .9, 2, 1.0, .12),    # 1 low smash from the baseline, Good: net
    (-2.6, 1.6, 2, 1.0, 0),     # 2 smash at the kitchen line: in
    (-5.15, 1.6, 2, 1.0, 0),    # 3 mid-court smash: partly flattened
    (-6.2, .9, 0, 0.0, 0),      # 4 forehand without pace
    (-6.2, .9, 0, 3.0, 0),      # 5 forehand at full pace
    (-6.2, .9, 0, 3.0, .12),    # 6 Good forehand at full pace
    (-6.2, .9, 3, 0.0, 0),      # 7 dink without pace
    (-6.2, .9, 3, 3.0, 0),      # 8 dink ignores pace
]


def hit(y, z, label, accel, offset):
    """Desktop twin of probe 'shot': returns the match after one graded hit."""
    m = Match(8)
    m.state, m.receiver, m.bounced = 'rally', 'player', 1
    m.ball = Ball((0, y, z))
    graded = offset                     # the swing is timed relative to the ideal moment
    m._player_hit(Swing(1, .5, 500, stroke=STROKES[label], accel=accel), graded, 1.0)
    return m


class SmashPaceTests(unittest.TestCase):
    def test_depth_and_pace_ramps(self):
        self.assertEqual(smash_depth(-C.SMASH_SAFE_Y), 0)
        self.assertEqual(smash_depth(-C.SMASH_NET_Y), 1)
        self.assertEqual(smash_depth(-6.2), 1)
        self.assertEqual((pace(0), pace(C.PACE_MAX_G + 1)), (0, 1))

    def test_deep_smash_nets_and_net_smash_lands(self):
        results = [outcome((0, y, z), hit(y, z, label, a, o).ball.vel, C.G) for y, z, label, a, o in ROWS[:3]]
        self.assertEqual(results, ['net', 'net', 'in'])

    def test_pace_is_faster_and_deeper_but_still_in(self):
        calm, quick, good = (hit(*ROWS[i]) for i in (4, 5, 6))
        self.assertGreater(quick.last_shot[2], calm.last_shot[2] * 1.2)   # speed
        self.assertGreater(quick.last_shot[0][1], calm.last_shot[0][1])   # depth
        self.assertLess(quick.last_shot[1], calm.last_shot[1])            # flatter apex
        for m in (quick, good):
            self.assertEqual(outcome((0, -6.2, .9), m.ball.vel, C.G), 'in')
        soft, snappy = hit(*ROWS[7]), hit(*ROWS[8])
        self.assertEqual(soft.last_shot, snappy.last_shot)

    def test_cpu_misses_more_on_fast_balls(self):
        from desktop.game.shots import solve_launch
        rates = []
        for apex in (2.6, 1.3):
            misses = 0
            for seed in range(400):
                m = Match(seed)
                m.state, m.is_serve, m.shots = 'rally', False, 3
                origin = (0, -6.2, .9)
                m._launch('player', origin, solve_launch(origin, (0, 6.0), apex), 0, gravity=C.G)
                misses += m.ai_will_miss
            rates.append(misses / 400)
        self.assertGreater(rates[1], rates[0] + .08)


@unittest.skipUnless(importlib.util.find_spec('ziglang'), 'native tests require ziglang')
class NativeSmashPaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_sdk import SdkTests
        SdkTests.setUpClass()
        cls.sdk = SdkTests

    @classmethod
    def tearDownClass(cls):
        cls.sdk.tearDownClass()

    def test_native_shots_match_desktop(self):
        rows = self.sdk.probe(self.sdk, 'shot', ROWS)
        for spec, row in zip(ROWS, rows):
            with self.subTest(row=spec):
                m = hit(*spec)
                hits, tx, ty, apex, speed = row[:5]
                self.assertEqual(int(hits), 1)
                self.assertAlmostEqual(tx, m.last_shot[0][0], delta=.02)
                self.assertAlmostEqual(ty, m.last_shot[0][1], delta=.02)
                self.assertAlmostEqual(apex, m.last_shot[1], delta=.02)
                self.assertAlmostEqual(speed, m.last_shot[2], delta=.05)
                self.assertEqual(outcome(row[5:8], row[8:11], row[11]),
                                 outcome((0, spec[0], spec[1]), m.ball.vel, m.ball.gravity))
