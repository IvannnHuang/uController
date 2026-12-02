"""Rotation-only swing detector checks, plus a synthetic swing generator shared with shot tests."""
import math
import unittest
from desktop.model import Motion, Sample, gravity, quaternion_multiply, rotate_vector
from desktop.tracking import SwingDetector


def pose(head, face):
    """Quaternion whose sensor +y points along head and +z along face (world, z up)."""
    y = tuple(v/math.sqrt(sum(c*c for c in head)) for v in head)
    z = tuple(v/math.sqrt(sum(c*c for c in face)) for v in face)
    x = (y[1]*z[2]-y[2]*z[1], y[2]*z[0]-y[0]*z[2], y[0]*z[1]-y[1]*z[0])
    m = ((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2]))
    trace = m[0][0]+m[1][1]+m[2][2]
    if trace > 0:
        s = math.sqrt(trace+1)*2
        return (s/4, (m[2][1]-m[1][2])/s, (m[0][2]-m[2][0])/s, (m[1][0]-m[0][1])/s)
    i = max(range(3), key=lambda k: m[k][k])
    j, k = (i+1) % 3, (i+2) % 3
    s = math.sqrt(1+m[i][i]-m[j][j]-m[k][k])*2
    q = [0., 0., 0., 0.]
    q[0] = (m[k][j]-m[j][k])/s
    q[1+i] = s/4
    q[1+j] = (m[j][i]+m[i][j])/s
    q[1+k] = (m[k][i]+m[i][k])/s
    return tuple(q)


def swing_samples(q, omega_dir, dps, seconds, start_ms=1000, settle=15):
    """Constant world-frame rotation from pose q, then rest. Yields (sample, q)."""
    n = math.sqrt(sum(c*c for c in omega_dir))
    axis = tuple(c/n for c in omega_dir)
    t = start_ms
    for _ in range(10):
        yield Sample(t, gravity(q), (0., 0., 0.), 25), q
        t += 20
    for _ in range(round(seconds/.02)):
        w, x, y, z = q
        gyro = rotate_vector((w, -x, -y, -z), tuple(dps*a for a in axis))
        yield Sample(t, gravity(q), gyro, 25), q
        half = math.radians(dps*.02)/2
        q = quaternion_multiply((math.cos(half), *(math.sin(half)*a for a in axis)), q)
        t += 20
    for _ in range(settle):
        yield Sample(t, gravity(q), (0., 0., 0.), 25), q
        t += 20


def detect(samples):
    detector = SwingDetector()
    events = [e for s, q in samples for e in [detector.update(s, q, (0., 0., 0.))] if e]
    return detector, events


HEAD_UP_FACE_NET = pose((0, 0, 1), (1, 0, 0))   # ready pose: net is +x


class SwingDetectorTests(unittest.TestCase):
    def test_pose_helper_matches_requested_axes(self):
        q = pose((0, -1, 0), (1, 0, 0))
        for got, want in zip(rotate_vector(q, (0, 1, 0)), (0, -1, 0)):
            self.assertAlmostEqual(got, want)
        for got, want in zip(rotate_vector(q, (0, 0, 1)), (1, 0, 0)):
            self.assertAlmostEqual(got, want)

    def test_swing_reports_peak_path_and_face(self):
        q = pose((0, -1, 0), (1, 0, 0))  # head to the right, face to the net
        detector, events = detect(swing_samples(q, (-1, 0, 1), 600, .1))
        self.assertEqual(len(events), 1)
        swing = events[0]
        self.assertAlmostEqual(swing.peak_dps, 600, delta=1)
        self.assertAlmostEqual(swing.rotation_deg, 60, delta=2)
        self.assertGreater(swing.path[0], .3)   # forward
        self.assertGreater(swing.path[2], .3)   # upward
        for got, want in zip(swing.face_normal, (1, 0, 0)):
            self.assertAlmostEqual(got, want, places=6)
        self.assertIn(detector.state, ("ready", "rest"))

    def test_overhead_start_is_recorded(self):
        _, events = detect(swing_samples(HEAD_UP_FACE_NET, (0, 1, 0), 900, .1))
        self.assertGreater(events[0].head_start[2], .99)
        self.assertLess(events[0].path[2], -.5)

    def test_slow_motion_and_twitches_are_not_swings(self):
        self.assertEqual(detect(swing_samples(HEAD_UP_FACE_NET, (0, 1, 0), 120, 1.0))[1], [])
        self.assertEqual(detect(swing_samples(HEAD_UP_FACE_NET, (0, 1, 0), 400, .02))[1], [])

    def test_long_motion_is_cut_at_max_duration(self):
        detector, events = detect(swing_samples(HEAD_UP_FACE_NET, (0, 1, 0), 300, 3.0))
        self.assertGreaterEqual(len(events), 2)
        self.assertLessEqual(events[0].duration_s, detector.MAX_S+.03)

    def test_rest_time_counts_only_true_stillness(self):
        detector = SwingDetector()
        for i in range(50):
            detector.update(Sample(i*20, (0, 0, 1), (0, 0, 0), 25), (1, 0, 0, 0), (0, 0, 0))
        self.assertGreater(detector.rest_time, .9)
        self.assertEqual(detector.state, "rest")
        detector.update(Sample(1000, (0, 0, 1), (20, 0, 0), 25), (1, 0, 0, 0), (0, 0, 0))
        self.assertEqual(detector.rest_time, 0)

    def test_time_gap_drops_partial_swing(self):
        detector = SwingDetector()
        detector.update(Sample(0, (0, 0, 1), (0, 0, 0), 25), (1, 0, 0, 0), (0, 0, 0))
        detector.update(Sample(20, (0, 0, 1), (500, 0, 0), 25), (1, 0, 0, 0), (0, 0, 0))
        self.assertEqual(detector.state, "swing")
        self.assertIsNone(detector.update(Sample(2000, (0, 0, 1), (0, 0, 0), 25), (1, 0, 0, 0), (0, 0, 0)))
        self.assertIsNone(detector._swing)


class ReadyTests(unittest.TestCase):
    def test_ready_recalibrates_bias_and_sets_neutral(self):
        motion = Motion()
        angle = math.radians(25)
        accel = (-math.sin(angle), 0, math.cos(angle))
        motion.calibrate(ready=True)
        for i in range(60):
            motion.update(Sample(i*20, accel, (1., -2., .5), 25))
        self.assertFalse(motion.calibrating)
        self.assertTrue(motion.calibrated)
        for got, want in zip(motion.bias, (1., -2., .5)):
            self.assertAlmostEqual(got, want)
        self.assertLess(max(map(abs, motion.angles())), 1e-6)
        self.assertIn("READY", motion.message)

    def test_refine_bias_tracks_slowly(self):
        motion = Motion()
        motion.calibrated = True
        for _ in range(100):
            motion.refine_bias((1., 0., 0.))
        self.assertAlmostEqual(motion.bias[0], 1-.99**100, places=6)


if __name__ == "__main__":
    unittest.main()
