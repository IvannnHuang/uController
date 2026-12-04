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
                results = self.probe('motion', trial(label, variant=4)['rows'])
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
