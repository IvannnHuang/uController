"""Paddle input sources with one interface: LivePaddle (USB) and DemoPaddle (mouse/keyboard).

Both expose: poll(now) -> [Swing], connected, ready, status, yaw, loft, normal, head,
rate_dps (for the swing meter), stats, label, recenter(), calibrate().
"""
import csv
import math
import queue
import sys
import threading
import time
from collections import deque
from pathlib import Path

from . import config
from .fusion import Fusion, norm
from .paddle import PaddleModel, Swing, aim_vectors, power_from_peak
from .protocol import Message, Sample, Stats, SwingEvent, parse_line

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from swing import SwingDetector  # noqa: E402  shared with the Pico firmware


def find_pico_port():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    for port in list_ports.comports():
        if port.vid == config.PICO_USB_VID:
            return port.device
    return None


class SerialLink:
    """Background reader. Never sends bytes. Reconnects every second after a failure."""

    def __init__(self, port=None):
        self.port = port
        self.events = queue.Queue(maxsize=2000)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _put(self, kind, value):
        item = (kind, value, time.perf_counter())
        try:
            self.events.put_nowait(item)
        except queue.Full:
            try:
                self.events.get_nowait()
            except queue.Empty:
                pass
            self.events.put_nowait(item)

    def _run(self):
        try:
            import serial
        except ImportError:
            self._put("error", "pyserial missing: pip install -r requirements.txt")
            return
        while not self.stop_event.is_set():
            port = self.port or find_pico_port()
            if port is None:
                self._put("disconnected", "No Pico found on USB")
                self.stop_event.wait(1.0)
                continue
            try:
                with serial.Serial(port, 115200, timeout=0.05) as link:
                    self._put("connected", port)
                    self._read(link)
            except (serial.SerialException, OSError, ValueError) as exc:
                self._put("disconnected", "{}: {}".format(port, exc))
            if not self.stop_event.is_set():
                self.stop_event.wait(1.0)

    def _read(self, link):
        pending = b""
        while not self.stop_event.is_set():
            pending += link.read(max(1, min(link.in_waiting, 4096)))
            while b"\n" in pending:
                line, pending = pending.split(b"\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    self._put("packet", parse_line(line.decode("utf-8")))
                except (ValueError, UnicodeError, RecursionError):
                    self._put("invalid", line[:80])
            if len(pending) > 4096:
                pending = b""

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=0.5)


class PaddleInput:
    label = "paddle"

    def __init__(self):
        self.model = PaddleModel()
        self.connected = False
        self.status = ""
        self.rate_dps = 0.0
        self.stats = None

    ready = property(lambda self: self.connected and self.model.centered)
    yaw = property(lambda self: self.model.yaw)
    loft = property(lambda self: self.model.loft)
    normal = property(lambda self: self.model.normal)
    head = property(lambda self: self.model.head)

    def close(self):
        pass


class LivePaddle(PaddleInput):
    label = "PADDLE"

    def __init__(self, port=None, pc_swing=False):
        super().__init__()
        self.link = SerialLink(port)
        self.fusion = Fusion()
        self.detector = SwingDetector()
        self.pc_swing = pc_swing
        self.port = port or "auto"
        self.status = "Looking for the Pico on USB..."
        self.rate_hz = 0.0
        self._arrivals = []
        self._button_down_at = None
        self._long_done = False
        self._want_recenter = False
        self._last_sample = None
        self.recorder = None
        self.swing_count = 0
        self.rejected = 0
        self.fresh = False
        self._last_arrival = None
        self._history = deque(maxlen=60)    # (t_ms, q, yaw, loft) to look up the pose at a swing peak
        self._offsets = deque(maxlen=200)   # host arrival - device time; the minimum ~ transport delay

    ready = property(lambda self: self.connected and self.fresh and self.model.centered)

    def recenter(self):
        self._want_recenter = True

    def calibrate(self):
        self.fusion.calibrate()
        self.model.centered = False

    def poll(self, now):
        swings = []
        while True:
            try:
                kind, value, arrived = self.link.events.get_nowait()
            except queue.Empty:
                break
            if kind == "connected":
                self.connected = True
                self.port = value
                self.status = "Connected on {}".format(value)
                self.fusion = Fusion()
                self.fusion.calibrate()            # auto-calibrate while it lies still
                self.model.centered = False
                self.detector.reset()
                self._history.clear()
                self._offsets.clear()
                self._last_sample = None
                self._button_down_at = None        # a press from the old link is not a new press
                self._want_recenter = False
                swings.clear()                     # drop anything older than this link
            elif kind == "disconnected":
                if self.connected:
                    self.model.centered = False
                self.connected = False
                self.status = value
            elif kind == "error":
                self.status = value
            elif kind == "packet":
                swing = self._packet(value, arrived)
                if swing is not None:
                    swings.append(swing)
        self._arrivals = [t for t in self._arrivals if now - t < 1.0]
        self.rate_hz = len(self._arrivals)
        self.fresh = self._last_arrival is not None and now - self._last_arrival < 0.5
        return swings

    def _packet(self, packet, arrived):
        if isinstance(packet, Sample):
            return self._sample(packet, arrived)
        if isinstance(packet, SwingEvent) and not self.pc_swing:
            return self._swing(packet.gyro, packet.peak_dps, packet.t_ms, arrived, "pico")
        if isinstance(packet, Stats):
            self.stats = packet
        elif isinstance(packet, Message):
            self.status = ("Pico error: " if packet.kind == "error" else "") + packet.text
        return None

    def _sample(self, sample, arrived):
        self._arrivals.append(arrived)
        self._last_arrival = arrived
        self._offsets.append(arrived - sample.t_ms / 1000)
        previous = self._last_sample
        self._last_sample = sample
        self.fusion.update(sample)
        if self.fusion.reseeded:
            self.fusion.reseeded = False
            if previous is not None and not self.fusion.calibrating:
                self.model.centered = False
                self.model.message = "Paddle data gap: press the button to recenter"
        rates = self.fusion.rates_dps(sample)
        self.rate_dps = norm(rates)
        dt = 0.0 if previous is None else (sample.t_ms - previous.t_ms) / 1000
        self.model.update(self.fusion.q, rates, dt)
        self._history.append((sample.t_ms, self.fusion.q, self.model.yaw, self.model.loft))
        self._button(sample.button, arrived)
        if self._want_recenter and not self.fusion.calibrating:
            self._want_recenter = False
            self.model.recenter(self.fusion.q)
        if self.recorder:
            self.recorder.writerow(["imu", sample.t_ms, *sample.accel, *sample.gyro,
                                    *self.fusion.q, round(self.model.yaw, 2), round(self.model.loft, 2)])
        if self.pc_swing or sample.version == 1:
            event = self.detector.update(sample.t_ms, *rates)
            if event is not None:
                peak_ms, peak, vec = event
                return self._swing(vec, peak, peak_ms, arrived, "pc")
        return None

    def _swing(self, gyro, peak, peak_ms, arrived, source):
        # Device time -> host time via the smallest observed transport delay.
        when = peak_ms / 1000 + min(self._offsets) if self._offsets else arrived - config.SWING_LATENCY
        if self.recorder:
            self.recorder.writerow(["swing", peak_ms, *gyro, peak, source])
        if not self.ready:
            return None
        if self._history:
            _, q, yaw, loft = min(self._history, key=lambda item: abs(item[0] - peak_ms))
        else:
            q, yaw, loft = self.fusion.q, self.model.yaw, self.model.loft
        if not self.model.is_forward(q, gyro):
            self.rejected += 1
            return None
        self.swing_count += 1
        return Swing(when, power_from_peak(peak), peak, source, yaw, loft)

    def _button(self, pressed, now):
        if pressed and self._button_down_at is None:
            self._button_down_at = now
            self._long_done = False
        elif pressed and not self._long_done and now - self._button_down_at >= config.BUTTON_LONG_S:
            self._long_done = True
            self.calibrate()
        elif not pressed and self._button_down_at is not None:
            if not self._long_done:
                self.recenter()
            self._button_down_at = None

    @property
    def status_line(self):
        if not self.connected:
            return self.status
        if not self.fresh:
            return "Connected, but no IMU data: check the Pico firmware / sensor"
        if self.fusion.calibrating:
            return self.fusion.message
        if not self.model.centered:
            return self.model.message
        return "{} Hz from {}".format(int(self.rate_hz), self.port)

    def start_recording(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / time.strftime("capture-%Y%m%d-%H%M%S.csv")
        self._record_file = open(path, "w", newline="")
        self.recorder = csv.writer(self._record_file)
        self.recorder.writerow(["kind", "t", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps",
                                "qw", "qx", "qy", "qz", "yaw_deg", "loft_deg"])
        return path

    def stop_recording(self):
        if self.recorder:
            self._record_file.close()
            self.recorder = None

    def close(self):
        self.stop_recording()
        self.link.close()


class DemoPaddle(PaddleInput):
    """Mouse aims (x = left/right, y = loft); click or Space swings. Shift = hard, right click = soft."""
    label = "DEMO"

    def __init__(self):
        super().__init__()
        self.connected = True
        self.model.centered = True
        self.status_line = "Mouse aims · click / Space swings · Shift = hard"
        self._pending = []

    def recenter(self):
        pass

    def calibrate(self):
        pass

    def set_aim(self, yaw, loft):
        self.model.yaw = max(-config.AIM_YAW_LIMIT, min(config.AIM_YAW_LIMIT, yaw))
        self.model.loft = max(-config.AIM_LOFT_LIMIT, min(config.AIM_LOFT_LIMIT, loft))
        self.model.normal, self.model.head = aim_vectors(self.model.yaw, self.model.loft)

    def swing(self, now, power):
        peak = config.POWER_MIN_DPS + power * (config.POWER_MAX_DPS - config.POWER_MIN_DPS)
        self._pending.append(Swing(now, power, peak, "demo"))
        self.rate_dps = peak

    def poll(self, now):
        self.rate_dps *= 0.85
        swings, self._pending = self._pending, []
        return swings
