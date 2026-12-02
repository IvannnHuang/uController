"""Hardware-independent checks: python -m unittest discover -s tests -v."""
import importlib.util
import json
import math
import queue
import struct
import sys
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop.model import Motion, Sample, gravity, norm, quaternion_multiply, rotate_vector, simulate
from desktop.transport import SerialReader


def packet(**overrides):
    data = dict(v=1, type="imu", t_ms=20, accel_g=[0, 0, 1],
                gyro_dps=[0, 0, 0], temp_c=25, button=False)
    data.update(overrides)
    return json.dumps(data)


class DataTests(unittest.TestCase):
    def test_protocol_and_rejection(self):
        self.assertEqual(Sample.from_line(packet()).accel, (0, 0, 1))
        for line in ("input a command:", "[]", "{}", packet(v=True), packet(t_ms=-1),
                     packet(accel_g=[0, 1]), packet(gyro_dps=[True, 0, 0]),
                     packet(temp_c=float("nan")), packet(button="0"),
                     packet(gyro_dps=[1e300, 0, 0])):
            with self.subTest(line=line), self.assertRaises((ValueError, TypeError)):
                Sample.from_line(line)

    def test_rest_preserves_gravity_and_calibrates_bias(self):
        motion = Motion()
        motion.calibrate()
        for i in range(110):
            motion.update(simulate(i*.02, still=True))
        self.assertFalse(motion.calibrating)
        for expected, actual in zip((.25, -.18, .12), motion.bias):
            self.assertAlmostEqual(expected, actual)
        self.assertAlmostEqual(norm(simulate(0, True).accel), 1)
        self.assertLess(max(map(abs, motion.angles())), .02)

    def test_gyro_calibration_tolerates_accelerometer_scale_error(self):
        motion = Motion()
        motion.calibrate()
        for i in range(110):
            motion.update(Sample(i*20, (0, 0, .84), (-3.1, -2.9, -1.2), 25))
        self.assertFalse(motion.calibrating)
        self.assertAlmostEqual(motion.gravity_reference, .84)
        self.assertAlmostEqual(motion.bias[0], -3.1)
        # Raw acceleration stays in sensor units; the reference only gates fusion.
        self.assertEqual(Sample(0, (0, 0, .84), (0, 0, 0), 25).accel[2], .84)
        angle = math.radians(20)
        accel = (0, .84*math.sin(angle), .84*math.cos(angle))
        for i in range(110, 500):
            motion.update(Sample(i*20, accel, motion.bias, 25))
        self.assertAlmostEqual(motion.angles()[0], 20, delta=.1)

    def test_calibration_rejects_motion(self):
        motion = Motion()
        motion.calibrate()
        for i in range(160):
            motion.update(Sample(i*20, (0, 0, 1), (30, 0, 0), 25))
        self.assertTrue(motion.calibrating)
        self.assertEqual(motion.bias, (0, 0, 0))

    def test_calibration_rejects_changing_gravity(self):
        motion = Motion()
        motion.calibrate()
        for i in range(110):
            a = .4 if i % 2 else -.4
            motion.update(Sample(i*20, (a, 0, math.sqrt(1-a*a)), (0, 0, 0), 25))
        self.assertTrue(motion.calibrating)

    def test_yaw_and_heading_reset(self):
        motion = Motion()
        for i in range(101):
            motion.update(Sample(i*20, (0, 0, 1), (0, 0, 45), 25))
        self.assertAlmostEqual(motion.angles()[2], 90, delta=.02)
        motion.reset_heading()
        self.assertAlmostEqual(motion.angles()[2], 0, places=6)

    def test_tilt_and_long_gap_reset(self):
        motion = Motion()
        angle = math.radians(30)
        accel = (0, math.sin(angle), math.cos(angle))
        for i in range(80):
            motion.update(Sample(i*20, accel, (0, 0, 0), 25))
        self.assertAlmostEqual(motion.angles()[0], 30, places=5)
        motion.update(Sample(5000, (0, 0, 1), (0, 0, 500), 25))
        self.assertAlmostEqual(motion.angles()[2], 0, places=5)

    def test_demo_tracks_gravity_and_normalizes_quaternion(self):
        motion = Motion()
        for i in range(1500):
            sample = simulate(i*.02)
            motion.update(sample)
        self.assertAlmostEqual(norm(motion.q), 1, places=6)
        self.assertLess(norm([a-b for a, b in zip(gravity(motion.q), sample.accel)]), .03)


class AxisMappingTests(unittest.TestCase):
    def test_y_accel_and_gyro_tilt_agree_in_corrected_view(self):
        # Class demo: rotation about Y uses accel X/Z and positive gyro Y.
        for sign in (-1, 1):
            with self.subTest(sign=sign):
                motion = Motion()
                for i in range(51):
                    angle = math.radians(sign*30*i*.02)
                    accel = (-math.sin(angle), 0, math.cos(angle))
                    motion.update(Sample(i*20, accel, (0, sign*30, 0), 25))
                # Allow one 20 ms sample of the existing filter response at 30 deg/s.
                self.assertAlmostEqual(motion.angles()[1], sign*30, delta=30*.02)
                # Accelerometer initialization has the same sign as moving gyro.
                rest = Motion()
                rest.update(Sample(0, accel, (0, 0, 0), 25))
                self.assertAlmostEqual(rest.angles()[1], sign*30, places=5)

    def test_y_rendering_continues_beyond_ninety_degrees(self):
        for degrees in (-135, -91, -89, 30, 89, 91, 135):
            with self.subTest(degrees=degrees):
                motion = Motion()
                angle = math.radians(degrees)
                motion.q = (math.cos(angle/2), 0, math.sin(angle/2), 0)
                point = rotate_vector(motion.view_quaternion(), (1, 0, 0))
                self.assertAlmostEqual(point[0], math.cos(angle), places=6)
                self.assertAlmostEqual(point[1], 0, places=6)
                self.assertAlmostEqual(point[2], -math.sin(angle), places=6)

    def test_x_and_z_rotation_directions_are_preserved(self):
        angle = math.radians(30)
        for axis in (0, 2):
            with self.subTest(axis=axis):
                motion = Motion()
                components = [0, 0, 0]
                components[axis] = math.sin(angle/2)
                motion.q = (math.cos(angle/2), *components)
                original = rotate_vector(motion.q, (1, 1, 1))
                corrected = rotate_vector(motion.view_quaternion(), (1, 1, 1))
                for a, b in zip(original, corrected):
                    self.assertAlmostEqual(a, b, places=6)

    def test_neutral_pose_keeps_y_direction_after_ninety_degree_mount_change(self):
        # A 90-degree starting roll must not reverse a subsequent body-Y rotation.
        motion = Motion()
        half_roll = math.pi/4
        initial = (math.cos(half_roll), math.sin(half_roll), 0, 0)
        motion.q = initial
        motion.set_neutral_pose()
        self.assertLess(max(map(abs, motion.angles())), 1e-6)
        for degrees in (-30, 30):
            angle = math.radians(degrees)
            turn = (math.cos(angle/2), 0, math.sin(angle/2), 0)
            motion.q = quaternion_multiply(initial, turn)
            self.assertAlmostEqual(motion.angles()[1], degrees, places=5)
            point = rotate_vector(motion.view_quaternion(), (1, 0, 0))
            self.assertAlmostEqual(point[2], -math.sin(angle), places=5)

    def test_neutral_reference_preserves_mixed_rotation_composition(self):
        motion = Motion()
        baseline = (.8, .2, -.3, .4)
        motion.q = tuple(v/norm(baseline) for v in baseline)
        initial = motion.q
        motion.set_neutral_pose()
        half = math.radians(15)
        turn_x = (math.cos(half), math.sin(half), 0, 0)
        turn_y = (math.cos(half), 0, math.sin(half), 0)
        movement = quaternion_multiply(turn_x, turn_y)
        motion.q = quaternion_multiply(initial, movement)
        expected = rotate_vector(movement, (1, 2, 3))
        observed = rotate_vector(motion.view_quaternion(), (1, 2, 3))
        for a, b in zip(expected, observed):
            self.assertAlmostEqual(a, b, places=6)
        self.assertEqual(motion.q, quaternion_multiply(initial, movement))

    def test_heading_reset_preserves_tilt_and_sensor_estimate(self):
        motion = Motion()
        q = (.8, .2, -.3, .4)
        motion.q = tuple(v/norm(q) for v in q)
        original_q = motion.q
        angles = motion.angles()
        motion.reset_heading()
        reset = motion.angles()
        self.assertAlmostEqual(reset[2], 0, places=6)
        self.assertAlmostEqual(reset[0], angles[0], places=6)
        self.assertAlmostEqual(reset[1], angles[1], places=6)
        self.assertEqual(motion.q, original_q)
        motion.reset_heading()
        self.assertAlmostEqual(motion.angles()[2], 0, places=6)


class FirmwareTests(unittest.TestCase):
    @staticmethod
    def load_firmware():
        machine = types.SimpleNamespace(I2C=object, Pin=object)
        fake_time = types.SimpleNamespace(sleep_ms=lambda _: None, ticks_add=lambda a,b:a+b,
                                         ticks_diff=lambda a,b:a-b, ticks_ms=lambda:0)
        path = Path(__file__).resolve().parents[1]/"firmware/stream_imu.py"
        spec = importlib.util.spec_from_file_location("picol_firmware", path)
        firmware = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, machine=machine, time=fake_time):
            spec.loader.exec_module(firmware)
        return firmware

    def test_register_configuration_identity_and_scaling(self):
        firmware = self.load_firmware()

        class Bus:
            def __init__(self):
                self.writes = []
            def readfrom_mem(self, address, register, count):
                if address == 0x68:
                    raise OSError("No device")
                if register == 0x75:
                    return b"\x68"
                return struct.pack(">hhhhhhh", 2048, -2048, 0, 340, 1640, -1640, 0)
            def writeto_mem(self, address, register, data):
                self.writes.append((address, register, data))

        bus = Bus()
        sensor = firmware.MPU6050(bus)
        self.assertEqual(sensor.address, 0x69)
        self.assertIn((0x69, 0x1C, b"\x18"), bus.writes)
        self.assertIn((0x69, 0x1B, b"\x18"), bus.writes)
        accel, gyro, temp = sensor.read()
        self.assertEqual(accel, [1, -1, 0])
        self.assertAlmostEqual(gyro[0], 100)
        self.assertAlmostEqual(gyro[1], -100)
        self.assertAlmostEqual(temp, 37.53)
        parsed = Sample.from_line(packet(accel_g=accel, gyro_dps=gyro, temp_c=temp))
        self.assertEqual(parsed.accel, (1, -1, 0))


    def test_sensor_reinitializes_after_returning_to_sleep(self):
        firmware = self.load_firmware()
        class Bus:
            sleeping = False
            def __init__(self):
                self.writes = []
            def readfrom_mem(self, address, register, count):
                if register == 0x75:
                    return b"\x68"
                if register == 0x6B:
                    return b"\x40" if self.sleeping else b"\x01"
                if self.sleeping:
                    return b"\x00"*14
                return struct.pack(">hhhhhhh",0,0,2048,-340,0,0,0)
            def writeto_mem(self,address,register,data):
                self.writes.append((register,data))
                if register == 0x6B and data == b"\x01":
                    self.sleeping = False
        bus = Bus()
        sensor = firmware.MPU6050(bus)
        bus.sleeping = True
        bus.writes.clear()
        accel, gyro, temp = sensor.read()
        self.assertFalse(bus.sleeping)
        self.assertEqual(accel,[0,0,1])
        self.assertIn((0x1C,b"\x18"),bus.writes)
        self.assertIn((0x1B,b"\x18"),bus.writes)

    def test_awake_sensor_zero_registers_report_error(self):
        firmware = self.load_firmware()
        class Bus:
            def readfrom_mem(self,address,register,count):
                return b"\x68" if register == 0x75 else b"\x00"*count
            def writeto_mem(self,*args):
                pass
        sensor = firmware.MPU6050(Bus())
        with self.assertRaisesRegex(OSError,'all-zero'):
            sensor.read()


class TransportTests(unittest.TestCase):
    def test_fragmented_data_invalid_lines_and_no_commands(self):
        reader = SerialReader.__new__(SerialReader)
        reader.port = "TEST"
        reader.events = queue.Queue(maxsize=1000)
        reader.stop_event = threading.Event()
        chunks = [b"input a command:\n", packet().encode()[:17], packet().encode()[17:] + b"\n",
                  b'{"type":"error","message":"IMU disconnected"}\n']

        class Port:
            in_waiting = 1024
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self, count):
                if chunks:
                    return chunks.pop(0)
                reader.stop_event.set()
                return b""
            def write(self, value):
                raise AssertionError("The USB reader must never send commands")

        serial = types.SimpleNamespace(Serial=lambda *a, **k: Port(), SerialException=OSError)
        with patch.dict(sys.modules, serial=serial):
            reader._run()
        events = list(reader.events.queue)
        self.assertEqual([kind for kind, value in events], ["opened", "invalid", "sample", "device_error"])
        self.assertEqual(events[2][1].t_ms, 20)

    def test_connection_failure_is_reported(self):
        reader = SerialReader.__new__(SerialReader)
        reader.port = "MISSING"
        reader.events = queue.Queue(maxsize=1000)
        reader.stop_event = threading.Event()
        def failed(*args, **kwargs):
            raise OSError("Port unavailable")
        with patch.dict(sys.modules, serial=types.SimpleNamespace(Serial=failed, SerialException=OSError)):
            reader._run()
        self.assertEqual(reader.events.get()[0], "error")


if __name__ == "__main__":
    unittest.main()
