"""Native C++ differential tests using synthetic input only.

Parent: Pico processing plan. Requires the authorized ziglang host compiler.
"""
import importlib.util
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from desktop import config as C
from desktop.fusion import Fusion
from desktop.protocol import Sample
from desktop.game.physics import Ball
from desktop.motion import Profile, metadata
from tools.build_sdk import headers, ROOT
from test_motion import trial


@unittest.skipUnless(importlib.util.find_spec('ziglang'), 'native tests require ziglang')
class SdkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        profile = Profile.fit([trial(label, variant=i) for label in C.MOTION_ACTIONS for i in range(3)],
                              metadata(), actions=C.MOTION_ACTIONS)
        path = folder / 'profile.json'
        profile.save(path)
        headers(folder, path)
        cls.executable = folder / 'probe.exe'
        subprocess.run([sys.executable, '-m', 'ziglang', 'c++', '-std=c++17', '-O2',
                        '-I' + str(ROOT / 'firmware' / 'sdk'), '-I' + str(folder),
                        str(ROOT / 'tests' / 'native_probe.cpp'),
                        str(ROOT / 'firmware' / 'sdk' / 'game.cpp'),
                        str(ROOT / 'firmware' / 'sdk' / 'motion.cpp'), '-o', str(cls.executable)],
                       check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def probe(self, mode, rows=()):
        text = '\n'.join(' '.join(str(value) for value in row) for row in rows)
        result = subprocess.run([str(self.executable), mode], input=text, text=True, capture_output=True, check=True)
        return [[float(value) for value in row.split()] for row in result.stdout.splitlines()]

    def test_native_fusion_matches_desktop(self):
        rows = []
        reference = Fusion()
        reference.calibrate()
        expected = []
        for i in range(1000):
            t = i * .005
            gyro = (0.1, 0.2, 0.3) if i < 500 else (20, -30, 180)
            sample = Sample(t * 1000, (-1, 0, 0), gyro)
            reference.update(sample)
            rows.append([t, *sample.accel, *gyro])
            expected.append(reference.q)
        for actual, target in zip(self.probe('fusion', rows), expected):
            for value, wanted in zip(actual[:4], target):
                self.assertAlmostEqual(value, wanted, delta=2e-5)

    def test_native_segmentation_recognizes_synthetic_actions(self):
        for label in C.MOTION_ACTIONS:
            with self.subTest(label=label):
                rows = trial(label, variant=4)['rows']
                if label in ('forehand', 'backhand'):
                    for row in rows:
                        row[4] = row[1] / 1600
                results = self.probe('motion', rows)
                self.assertEqual([int(row[0]) for row in results], [C.MOTION_ACTIONS.index(label)])

    def test_native_edge_on_ready_pose_and_gap_reset(self):
        self.assertEqual(self.probe('edge-ready'), [[-1, 0, 0, 0, 0, 1], [-1, 0, 0], [0]])

    def test_edge_on_build_requires_matching_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = Path(self.folder.name) / 'profile.json'
            with self.assertRaisesRegex(ValueError, 'Profile settings or handedness changed'):
                headers(folder, path, edge_on=True)
            profile = Profile.load(path, metadata())
            profile.meta = metadata(edge_on=True)
            path = folder / 'synthetic-edge-on.json'
            profile.save(path)
            headers(folder, path, edge_on=True)
            self.assertIn('EDGE_ON_READY = true', (folder / 'profile.hpp').read_text())

    def test_native_groundstrokes_require_more_than_a_handle_twist(self):
        for label in ('forehand', 'backhand'):
            with self.subTest(label=label):
                rows = trial(label, variant=4)['rows']
                self.assertEqual(self.probe('motion', rows), [])
                for row in rows:
                    row[2] = row[1] * .4
                results = self.probe('motion', rows)
                self.assertEqual([int(row[0]) for row in results], [C.MOTION_ACTIONS.index(label)])

    def test_native_ball_matches_desktop(self):
        ball = Ball((.2, -6, .9), (.1, 4, 3))
        for actual in self.probe('ball'):
            events = ball.step(.01)
            self.assertEqual(bool(actual[3]), any(event[0] == 'net' for event in events))
            self.assertEqual(bool(actual[4]), any(event[0] == 'bounce' for event in events))
            for value, wanted in zip(actual[:3], ball.pos):
                self.assertAlmostEqual(value, wanted, delta=.0002)

    def test_native_game_completes_autoplay(self):
        rows = self.probe('game')
        self.assertGreater(max(row[3] for row in rows), 3)
        self.assertGreater(max(row[1] + row[2] for row in rows), 0)
        self.assertTrue(all(math.isfinite(value) for row in rows for value in row))

    def test_native_game_tracks_desktop_rules(self):
        from desktop.game.match import Match
        from desktop.paddle import Swing, aim_vectors
        from native_reference import Random
        game = Match()
        game.rng = Random(1)
        game.live_pose = aim_vectors(0, 0)
        game.start(0)
        rows = self.probe('game')
        expected = []
        for i in range(1002):
            now = i * .01
            swings = []
            if game.waiting_serve or (game.receiver == 'player' and game.contact and now >= game.contact[0]):
                swings = [Swing(now, .5, 500, stroke='forehand', decision_time=now)]
            game.update(now, .01, swings, ready=True)
            expected.append((game.score['player'], game.score['ai'], game.hits,
                             None if game.ball is None else tuple(game.ball.pos)))
        for i, actual in enumerate(rows[:1000]):
            # float32 deadlines can cross one fixed step later than Python doubles.
            nearby = expected[max(0, i - 2):i + 3]
            matches = [item for item in nearby if list(item[:3]) == actual[1:4]]
            self.assertTrue(matches, i)
            positions = [item[3] for item in matches if item[3] is not None]
            if positions and int(actual[0]) not in (0, 1):
                self.assertTrue(any(max(abs(a - b) for a, b in zip(actual[5:], position)) < .05
                                    for position in positions), i)

    def test_native_serve_drop_and_pause_cancellation(self):
        for row in self.probe('serve'):
            height, half_hits, early_hits, reset_height, reset_hits, end_height, hits = row
            self.assertGreater(height, C.CONTACT_Z)
            self.assertLess(height, C.CONTACT_Z+C.SERVE_DROP_HEIGHT)
            self.assertEqual((half_hits, early_hits, reset_hits), (0, 0, 0))
            self.assertAlmostEqual(reset_height, C.CONTACT_Z+C.SERVE_DROP_HEIGHT, places=5)
            self.assertAlmostEqual(end_height, C.CONTACT_Z, places=5)
            self.assertEqual(hits, 1)

    def test_native_miss_rate_starts_at_five_percent_and_ramps(self):
        expected = (.05, .05, .1625, .275, .3875, .50, .50)
        for row, chance in zip(self.probe('miss_rates'), expected):
            seconds, actual, misses = row
            self.assertAlmostEqual(actual, chance, places=6)
            self.assertAlmostEqual(misses/100000, chance, delta=.005)

    def test_native_out_ball_tracking_preserves_out_scoring(self):
        rows = self.probe('tracking')
        self.assertEqual(rows[0][0], 1)
        self.assertGreater(rows[0][1], 0)
        for row, sign in zip(rows[1:], (1,-1,1)):
            legal, paddle_x, target_x, target_y, player, ai, hits, tracking = row
            self.assertEqual(legal, 0)
            self.assertGreater(paddle_x*sign, 0)
            self.assertLessEqual(abs(target_x), C.COURT_W/2+.00001)
            self.assertGreaterEqual(target_y, -abs(C.CONTACT_MAX_Y)-.00001)
            self.assertEqual((player,ai,hits,tracking), (1,0,0,0))

    def test_two_humans_exchange_returns_and_alternate_service(self):
        best, servers, hitters, points = self.probe('duel')[0]
        self.assertGreaterEqual(best, 5)
        self.assertEqual((servers, hitters, points), (3, 3, 2))

    def test_native_late_return_with_recognition_delay(self):
        self.assertEqual(self.probe('late_return'), [[1, 1], [0, 0]])

    def test_timing_steers_good_and_mistimed_returns_from_both_ends(self):
        from desktop.game.match import Match
        from desktop.paddle import Swing
        errors = [-.3, -.15, .02, .15, .3] * 2
        for mode, stroke, sign in [('direction', 'forehand', 1), ('backhand_direction', 'backhand', -1)]:
            rows = self.probe(mode)
            self.assertEqual(len(rows), len(errors))
            for (hits, x, vx), error in zip(rows, errors):
                with self.subTest(stroke=stroke, error=error):
                    m = Match()
                    m.ball = Ball((0, C.PLAYER_Y, C.CONTACT_Z))
                    m._player_hit(Swing(1 + error, .5, 500, stroke=stroke), error, 1.4)
                    expected = 0 if abs(error) <= C.PERFECT_WINDOW else sign * error * C.STROKE_TIMING_PULL
                    self.assertEqual(hits, 1)
                    self.assertAlmostEqual(x, expected, places=5)
                    self.assertAlmostEqual(m.last_shot[0][0], x, places=5)
                    self.assertAlmostEqual(m.ball.vel[0], vx, places=5)
