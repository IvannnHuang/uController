"""Firmware checks with a fake I2C bus, and firmware lines parsed by the desktop protocol."""
import importlib.util
import struct
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop.protocol import Sample, Stats, SwingEvent, parse_line

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware"


def load_firmware():
    machine = types.SimpleNamespace(I2C=object, Pin=object)
    fake_time = types.SimpleNamespace(sleep_ms=lambda _: None, ticks_diff=lambda a, b: a - b,
                                      ticks_ms=lambda: 0, ticks_us=lambda: 0)
    spec = importlib.util.spec_from_file_location("picol_main", FIRMWARE / "main.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(FIRMWARE))
    try:
        with patch.dict(sys.modules, machine=machine, time=fake_time):
            spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(FIRMWARE))
    return module


class Bus:
    def __init__(self, address=0x68):
        self.address = address
        self.writes = []
        self.sleeping = False

    def readfrom_mem(self, address, register, count):
        if address != self.address:
            raise OSError("no device")
        if register == 0x75:
            return b"\x68"
        if register == 0x6B:
            return b"\x40" if self.sleeping else b"\x01"
        if register == 0x3A:
            return b"\x01"
        if self.sleeping:
            return b"\x00" * 14
        return struct.pack(">hhhhhhh", 2048, -2048, 0, 340, 1640, -1640, 0)

    def writeto_mem(self, address, register, data):
        self.writes.append((register, bytes(data)))
        if register == 0x6B and data == b"\x01":
            self.sleeping = False


class FirmwareTests(unittest.TestCase):
    def setUp(self):
        self.fw = load_firmware()

    def test_registers_give_200hz_and_wide_ranges(self):
        bus = Bus(0x69)
        sensor = self.fw.MPU6050(bus)
        self.assertEqual(sensor.address, 0x69)
        for register, value in ((0x19, 4), (0x1A, 2), (0x1B, 0x18), (0x1C, 0x18), (0x38, 1)):
            self.assertIn((register, bytes([value])), bus.writes)
        ax, ay, az, gx, gy, gz, temp = sensor.read()
        self.assertEqual((ax, ay, az), (1, -1, 0))
        self.assertAlmostEqual(gx, 100)
        self.assertAlmostEqual(temp, 37.53)
        self.assertTrue(sensor.wait_ready())

    def test_sensor_reconfigures_after_sleep(self):
        bus = Bus()
        sensor = self.fw.MPU6050(bus)
        bus.sleeping = True
        bus.writes.clear()
        self.assertEqual(sensor.read()[0], 1)
        self.assertIn((0x19, b"\x04"), bus.writes)

    def test_lines_match_desktop_protocol(self):
        imu = parse_line(self.fw.IMU_LINE % (7, 1234, 0.01, -0.02, 0.98, 1.5, -2.25, 300.0, 31.2, "true"))
        self.assertIsInstance(imu, Sample)
        self.assertEqual((imu.t_ms, imu.button, imu.version), (1234, True, 2))
        swing = parse_line(self.fw.SWING_LINE % (3, 2000, 512.3, 10.0, -500.0, 20.0))
        self.assertIsInstance(swing, SwingEvent)
        self.assertAlmostEqual(swing.peak_dps, 512.3)
        stats = parse_line(self.fw.STATS_LINE % (200, 1800, 0, 3, 400))
        self.assertEqual(stats, Stats(200, 1800, 0, 3, 400))


if __name__ == "__main__":
    unittest.main()
