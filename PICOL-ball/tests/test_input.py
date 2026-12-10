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
from desktop.fusion import Fusion, gravity_in_body, norm, quaternion_multiply, rotate_vector
from desktop.paddle import PaddleModel
from desktop.protocol import Message, Sample, SwingEvent, parse_line
from desktop.sources import LivePaddle, SerialLink, find_pico_port
from firmware.swing import SwingDetector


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
    # +X down, +Y screen-right, +Z toward the viewer (court -Y).
    READY = (0.5, 0.5, 0.5, -0.5)

    def centered(self):
        model = PaddleModel()
        self.assertTrue(model.recenter(self.READY))
        return model

    def test_recenter_defines_forward(self):
        model = self.centered()
        self.assertAlmostEqual(model.yaw, 0, places=5)
        self.assertAlmostEqual(model.loft, 0, places=5)
        self.assertAlmostEqual(model.head[2], 1, places=5)

    def test_edge_on_ready_and_signed_turn(self):
        model = PaddleModel(edge_on=True)
        ready = quaternion_multiply(axis_angle((0, 0, 1), -90), self.READY)
        self.assertTrue(model.recenter(ready))
        for face, expected in zip(model.face_normal, (-1, 0, 0)):
            self.assertAlmostEqual(face, expected)
        turn = quaternion_multiply(axis_angle((0, 0, 1), 30), ready)
        model.update(turn, (0, 0, 0), 0)
        self.assertAlmostEqual(model.yaw, 60)
        tilt = quaternion_multiply(axis_angle((0, 1, 0), -15), ready)
        model.update(tilt, (0, 0, 0), 0)
        self.assertAlmostEqual(model.face_normal[2], -math.sin(math.radians(15)))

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
        self.assertLess(model.face_normal[1], -0.99)

    def test_signed_display_tracks_each_physical_axis(self):
        model = self.centered()
        neutral = ((0,1,0),(0,0,1))
        for axis in ((1,0,0),(0,1,0),(0,0,1)):
            for degrees in (-30,30):
                with self.subTest(axis=axis,degrees=degrees):
                    rotation = axis_angle(axis,degrees)
                    model.update(quaternion_multiply(rotation,self.READY),(0,0,0),0)
                    for vector,drawn in zip(neutral,model.display_pose):
                        for component,expected in zip(drawn,rotate_vector(rotation,vector)):
                            self.assertAlmostEqual(component,expected)

    def test_ready_axes_match_owner_description(self):
        model = self.centered()
        for body,expected in (((1,0,0),(0,0,-1)),((0,1,0),(1,0,0)),((0,0,1),(0,-1,0))):
            for actual,want in zip(model.to_court(rotate_vector(self.READY,body)),expected):
                self.assertAlmostEqual(actual,want)

    def test_recenter_zeros_roll_tilt_and_yaw_without_slow_recentering(self):
        model = self.centered()
        tilted = quaternion_multiply(axis_angle((0,1,0),20),
                   quaternion_multiply(axis_angle((1,0,0),15),self.READY))
        self.assertTrue(model.recenter(tilted))
        for vector,expected in zip(model.display_pose,((0,1,0),(0,0,1))):
            for actual,want in zip(vector,expected):
                self.assertAlmostEqual(actual,want)
        moved = quaternion_multiply(axis_angle(model.up,20),tilted)
        model.update(moved,(0,0,0),0)
        original = model.display_pose
        for _ in range(1000):
            model.update(moved,(0,0,0),.1)
        self.assertEqual(model.display_pose,original)

    def test_flat_or_head_down_cannot_recenter(self):
        self.assertFalse(PaddleModel().recenter((1,0,0,0)))
        inverted=quaternion_multiply(axis_angle((0,1,0),180),self.READY)
        self.assertFalse(PaddleModel().recenter(inverted))


class SourceTests(unittest.TestCase):
    def test_pico_port_prefers_micropython_and_skips_debug_probe(self):
        probe = types.SimpleNamespace(vid=0x2E8A, pid=0x000C, device="COM19")
        target = types.SimpleNamespace(vid=0x2E8A, pid=0x0005, device="COM20")
        other = types.SimpleNamespace(vid=0x2E8A, pid=0x000A, device="COM21")
        with patch("serial.tools.list_ports.comports", return_value=[probe, other, target]):
            self.assertEqual(find_pico_port(), "COM20")
        with patch("serial.tools.list_ports.comports", return_value=[probe]):
            self.assertIsNone(find_pico_port())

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
        paddle.link.events.put(("packet", Sample(1000, (-1, 0, 0), (0, 0, 0)), 0.95))
        paddle.poll(1.0)
        paddle.fusion.q = PaddleModelTests.READY
        return paddle

    def test_pico_peak_never_hits_without_recorded_profile(self):
        paddle = self.live_ready()
        swing = SwingEvent(990,600,(0,-600,0))
        self.assertEqual(self.feed(paddle,[('packet',swing)]),[])
        paddle.model.recenter(paddle.fusion.q)
        self.assertEqual(self.feed(paddle,[('packet',swing)]),[])
        self.assertFalse(paddle.game_ready)

    def test_stream_without_profile_never_hits_and_reconnect_resets(self):
        paddle = self.live_ready()
        paddle.model.recenter(paddle.fusion.q)
        result = []
        for i in range(50):
            t = 1010+i*10
            sample = Sample(t,(-1,0,0),(0,-180 if 20<i<30 else 0,0))
            result += self.feed(paddle,[('packet',sample)],now=t/1000)
        self.assertEqual(result,[])
        self.feed(paddle,[('connected','TEST')],now=2)
        self.assertIsNone(paddle.gestures.reference)
        self.assertFalse(paddle.ready)

    def test_calibration_completion_is_not_reported_as_data_gap(self):
        paddle = self.make_live()
        self.feed(paddle,[('connected','TEST')],now=0)
        for t in range(0,2300,10):
            self.feed(paddle,[('packet',Sample(t,(-1,0,0),(0,0,0)))],now=t/1000)
        self.assertFalse(paddle.fusion.calibrating)
        self.assertIn('Calibration complete',paddle.status_line)
        self.assertNotIn('gap',paddle.status_line)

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
