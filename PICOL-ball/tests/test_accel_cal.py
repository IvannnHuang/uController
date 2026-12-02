"""Six-face accelerometer calibration checks."""
import math
import random
import tempfile
import unittest
from pathlib import Path
from desktop.accel_cal import FACES, AccelCalibration, SixFaceCollector, fit

OFFSET = (.062, -.016, .01)
SCALE = (.86, .85, .845)


def raw(direction):
    """Raw reading for a true 1 g direction through the simulated sensor error."""
    return tuple(d*s+o for d, s, o in zip(direction, SCALE, OFFSET))


def tilted_face(axis, sign, tilt_deg=8):
    direction = [0., 0., 0.]
    direction[axis] = sign*math.cos(math.radians(tilt_deg))
    direction[(axis+1) % 3] = math.sin(math.radians(tilt_deg))
    return direction


class AccelCalTests(unittest.TestCase):
    def test_fit_recovers_offset_and_scale_from_imperfect_faces(self):
        means = [raw(tilted_face(a, s)) for a, s in FACES]
        cal = fit(means)
        for got, want in zip(cal.offset, OFFSET):
            self.assertAlmostEqual(got, want, places=3)
        for got, want in zip(cal.scale, SCALE):
            self.assertAlmostEqual(got, want, places=3)
        self.assertAlmostEqual(math.sqrt(sum(v*v for v in cal.apply(raw((0, 0, 1))))), 1, places=3)

    def test_collector_captures_six_still_faces_and_ignores_motion(self):
        rng = random.Random(4)
        collector = SixFaceCollector()
        for a, s in FACES:
            for _ in range(30):  # moving between faces: never captured
                collector.update(tuple(v+rng.uniform(-.3, .3) for v in raw(tilted_face(a, s))), (50, 0, 0))
            self.assertNotIn((a, s), collector.captured)
            for _ in range(45):
                collector.update(tuple(v+rng.gauss(0, .002) for v in raw(tilted_face(a, s, 5))), (-3.3, -3, -1.2))
            self.assertIn((a, s), collector.captured)
        self.assertTrue(collector.done)
        for got, want in zip(collector.result.scale, SCALE):
            self.assertAlmostEqual(got, want, delta=.005)
        self.assertIn("done", collector.message)

    def test_save_load_roundtrip_and_rejects_bad_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"cal.json"
            AccelCalibration(OFFSET, SCALE).save(path)
            loaded = AccelCalibration.load(path)
            self.assertEqual(loaded.offset, OFFSET)
            self.assertEqual(loaded.scale, SCALE)
            path.write_text('{"v": 1, "offset_g": [0, 0, 0], "scale": [5, 1, 1]}')
            with self.assertRaises(ValueError):
                AccelCalibration.load(path)


if __name__ == "__main__":
    unittest.main()
