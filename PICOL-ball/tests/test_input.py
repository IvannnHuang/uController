"""Protocol, fusion, swing detector, paddle model and USB source (no hardware)."""
import json
import math
import queue
import sys
import threading
import types
import unittest
from unittest.mock import patch

from desktop import config
from desktop.fusion import Fusion, gravity_in_body, norm, quaternion_multiply
from desktop.paddle import PaddleModel
from desktop.protocol import Message, Sample, SwingEvent, parse_line
from desktop.sources import LivePaddle, SerialLink
from swing import SwingDetector  # firmware/swing.py, put on sys.path by desktop.sources


def imu(**overrides):
    data = dict(v=2, type="imu", seq=1, t_ms=10, accel_g=[0, 0, 1], gyro_dps=[0, 0, 0],
                temp_c=25, button=False)
    data.update(overrides)
    return json.dumps(data)


def axis_angle(axis, degrees):
    half = math.radians(degrees) / 2
    return (math.cos(half), *(math.sin(half) * a for a in axis))


class ProtocolTests(unittest.TestCase):
    def test_accepts_v1_and_v2(self):
        self.assertEqual(parse_line(imu()).accel, (0, 0, 1))
        self.assertEqual(parse_line(imu(v=1)).version, 1)
        self.assertIsInstance(parse_line('{"v":2,"type":"status","message":"ok"}'), Message)

    def test_rejects_bad_lines(self):
        for line in ("input a command:", "[]", imu(v=True), imu(t_ms=-1), imu(accel_g=[0, 1]),
                     imu(gyro_dps=[True, 0, 0]), imu(temp_c=float("nan")), imu(button="0"),
                     imu(gyro_dps=[1e300, 0, 0]), '{"v":2,"type":"teleport"}'):
            with self.subTest(line=line), self.assertRaises((ValueError, TypeError)):
                parse_line(line)


class FusionTests(unittest.TestCase):
    def test_calibration_tolerates_scale_error_and_sets_bias(self):
        fusion = Fusion()
        fusion.calibrate()
        for i in range(250):
            fusion.update(Sample(i * 10, (0, 0, .84), (-3.1, -2.9, -1.2)))
        self.assertTrue(fusion.calibrated)
        self.assertAlmostEqual(fusion.bias[0], -3.1)
        self.assertAlmostEqual(fusion.gravity_ref, .84)

    def test_calibration_rejects_motion(self):
        fusion = Fusion()
        fusion.calibrate()
        for i in range(300):
            fusion.update(Sample(i * 10, (0, 0, 1), (30, 0, 0)))
        self.assertTrue(fusion.calibrating)

    def test_tilt_follows_gravity_and_gap_reseeds(self):
        fusion = Fusion()
        angle = math.radians(30)
        for i in range(200):
            fusion.update(Sample(i * 10, (0, math.sin(angle), math.cos(angle)), (0, 0, 0)))
        g = gravity_in_body(fusion.q)
        self.assertAlmostEqual(g[1], math.sin(angle), places=3)
        fusion.reseeded = False
        fusion.update(Sample(5000, (0, 0, 1), (0, 0, 0)))
        self.assertTrue(fusion.reseeded)

    def test_swing_acceleration_does_not_tilt_estimate(self):
        fusion = Fusion()
        fusion.update(Sample(0, (0, 0, 1), (0, 0, 0)))
        for i in range(1, 31):        # 0.3 s yaw swing at 200 dps with 0.5 g centripetal accel
            fusion.update(Sample(i * 10, (0.5, 0, 0.9), (0, 0, 200)))
        self.assertLess(math.degrees(math.acos(min(1, gravity_in_body(fusion.q)[2]))), 1.0)


class SwingDetectorTests(unittest.TestCase):
    def run_profile(self, rates, step_ms=5):
        detector = SwingDetector()
        return [e for i, r in enumerate(rates) for e in [detector.update(i * step_ms, 0, r, 0)] if e]

    def bump(self, peak, samples=24):
        return [peak * math.sin(math.pi * i / samples) for i in range(samples + 1)]

    def test_one_event_at_the_peak(self):
        events = self.run_profile([0] * 10 + self.bump(600) + [0] * 40)
        self.assertEqual(len(events), 1)
        self.assertAlmostEqual(events[0][1], 600, delta=10)
        self.assertEqual(events[0][0], (10 + 12) * 5)

    def test_ignores_slow_motion_and_spikes(self):
        self.assertEqual(self.run_profile([0] * 10 + self.bump(200) + [0, 900, 0] + [0] * 20), [])

    def test_backswing_then_forward_both_detected(self):
        profile = [0] * 5 + self.bump(-400) + [0] * 8 + self.bump(700) + [0] * 30
        events = self.run_profile(profile)
        self.assertEqual(len(events), 2)
        self.assertLess(events[0][2][1], 0)
        self.assertGreater(events[1][2][1], 0)


class PaddleModelTests(unittest.TestCase):
    # Ready pose: face normal (body Z) toward the screen (world +Y), head (body Y) up.
    # Body X -> world -X, body Y (head) -> world +Z, body Z (normal) -> world +Y.
    READY = (0.0, 0.0, math.sqrt(.5), math.sqrt(.5))

    def centered(self):
        model = PaddleModel()
        self.assertTrue(model.recenter(self.READY))
        return model

    def test_recenter_defines_forward(self):
        model = self.centered()
        self.assertAlmostEqual(model.yaw, 0, places=5)
        self.assertAlmostEqual(model.loft, 0, places=5)
        self.assertAlmostEqual(model.head[2], 1, places=5)

    def test_turn_left_and_tilt_up(self):
        model = self.centered()
        left = quaternion_multiply(axis_angle((0, 0, 1), 20), self.READY)   # world yaw left
        model.update(left, (0, 0, 0), 0.0)
        self.assertAlmostEqual(model.yaw, -20, places=4)
        up = quaternion_multiply(axis_angle((1, 0, 0), 15), self.READY)     # face tilted up
        model.update(up, (0, 0, 0), 0.0)
        self.assertAlmostEqual(model.loft, 15, places=4)

    def test_other_face_still_aims_forward(self):
        model = self.centered()
        flipped = quaternion_multiply(axis_angle((0, 0, 1), 180), self.READY)
        model.update(flipped, (0, 0, 0), 0.0)
        self.assertGreater(model.normal[1], 0.99)

    def test_flat_paddle_cannot_recenter(self):
        self.assertFalse(PaddleModel().recenter((1, 0, 0, 0)))

    def test_backswing_rejected_forward_accepted(self):
        model = self.centered()
        # Head up; +body X = -world X, which tips the head toward the screen.
        forward_gyro, back_gyro = (300, 0, 0), (-300, 0, 0)
        self.assertTrue(model.is_forward(self.READY, forward_gyro))
        self.assertFalse(model.is_forward(self.READY, back_gyro))

    def test_yaw_drift_recenters_slowly(self):
        model = self.centered()
        turned = quaternion_multiply(axis_angle((0, 0, 1), 10), self.READY)
        for _ in range(int(config.YAW_RECENTER_TAU * 3 / 0.01)):
            model.update(turned, (0, 0, 0), 0.01)
        self.assertLess(abs(model.yaw), 1.0)


class SourceTests(unittest.TestCase):
    def test_link_parses_fragments_and_never_writes(self):
        link = SerialLink.__new__(SerialLink)
        link.events = queue.Queue()
        link.stop_event = threading.Event()
        chunks = [b"garbage\n", imu().encode()[:15], imu().encode()[15:] + b"\n"]

        class Port:
            in_waiting = 100

            def read(self, n):
                if chunks:
                    return chunks.pop(0)
                link.stop_event.set()
                return b""

            def write(self, data):
                raise AssertionError("the reader must never send bytes")

        link._read(Port())
        kinds = [item[0] for item in link.events.queue]
        self.assertEqual(kinds, ["invalid", "packet"])

    def make_live(self):
        with patch.object(SerialLink, "__init__", lambda self, port=None: None):
            paddle = LivePaddle("TEST")
        paddle.link = types.SimpleNamespace(events=queue.Queue(), close=lambda: None)
        return paddle

    def feed(self, paddle, items, now=1.0):
        for kind, value in items:
            paddle.link.events.put((kind, value, now))
        return paddle.poll(now)

    def live_ready(self):
        paddle = self.make_live()
        self.feed(paddle, [("connected", "TEST")])
        paddle.fusion.calibrating = False
        paddle.link.events.put(("packet", Sample(1000, (0, 1, 0), (0, 0, 0)), 0.95))
        paddle.poll(1.0)
        paddle._history.clear()
        paddle.fusion.q = PaddleModelTests.READY
        return paddle

    def test_swings_ignored_until_recentered_then_accepted(self):
        paddle = self.live_ready()
        swing = SwingEvent(990, 600, (600, 0, 0))
        self.assertEqual(self.feed(paddle, [("packet", swing)]), [])
        paddle.model.recenter(paddle.fusion.q)
        result = self.feed(paddle, [("packet", swing)])
        self.assertEqual(len(result), 1)
        self.assertGreater(result[0].power, 0.4)
        # Peak time comes from the device clock (offset 0.95 - 1.0 s), not the arrival time.
        self.assertAlmostEqual(result[0].time, 0.94, places=6)

    def test_stale_link_is_not_ready(self):
        paddle = self.live_ready()
        paddle.model.recenter(paddle.fusion.q)
        self.assertTrue(paddle.ready)
        paddle.poll(2.0)                      # port open, but no data for a second
        self.assertFalse(paddle.ready)

    def test_reconnect_forgets_a_held_button(self):
        paddle = self.make_live()
        paddle._button(True, 0.0)
        self.feed(paddle, [("connected", "TEST")])
        paddle._button(False, 0.2)
        self.assertFalse(paddle._want_recenter)

    def test_button_short_recenters_long_calibrates(self):
        paddle = self.make_live()
        paddle._button(True, 0.0)
        paddle._button(False, 0.3)
        self.assertTrue(paddle._want_recenter)
        paddle._button(True, 1.0)
        paddle._button(True, 1.0 + config.BUTTON_LONG_S)
        self.assertTrue(paddle.fusion.calibrating)


if __name__ == "__main__":
    unittest.main()
