"""Paddle input sources with one interface: LivePaddle (USB) and DemoPaddle (mouse/keyboard).

Both expose: poll(now) -> [Swing], connected, ready, status, yaw, loft, display_pose,
rate_dps (for the swing meter), stats, label, recenter(), calibrate().
"""
import csv
import math
import queue
import threading
import time
from collections import deque
from pathlib import Path

from . import config
from .fusion import Fusion, cross, norm, normalize
from .paddle import PaddleModel, Swing, aim_vectors, power_from_peak
from .gestures import GestureDetector
from .protocol import Message, Sample, Stats, SwingEvent, parse_line



def find_pico_port():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    ports = [port for port in list_ports.comports()
             if port.vid == config.PICO_USB_VID and port.pid != config.PICO_DEBUG_PROBE_PID]
    micropython = next((port for port in ports if port.pid == config.PICO_MICROPYTHON_PID), None)
    return (micropython or ports[0]).device if ports else None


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

    def __init__(self, *, edge_on=False):
        self.model = PaddleModel(edge_on=edge_on)
        self.connected = False
        self.status = ""
        self.rate_dps = 0.0
        self.stats = None
        self.stroke = "forehand"
        self.left_handed = False

    ready = property(lambda self: self.connected and self.model.centered)
    yaw = property(lambda self: self.model.yaw)
    loft = property(lambda self: self.model.loft)
    normal = property(lambda self: self.model.normal)
    face_normal = property(lambda self: self.model.face_normal)
    head = property(lambda self: self.model.head)
    display_pose = property(lambda self: (self.face_normal, self.head))

    def close(self):
        pass


class LivePaddle(PaddleInput):
    label = "PADDLE"

    def __init__(self, port=None, pc_swing=False, *, edge_on=False):
        super().__init__(edge_on=edge_on)
        self.link = SerialLink(port)
        self.fusion = Fusion()
        self.gestures = GestureDetector()
        self.training = None
        self.orientation_epoch = 0
        self.detection_status = "Waiting for recorded motion"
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
        self._display_pose = None
        self._display_loft0 = 0.0
        self._offsets = deque(maxlen=200)   # host arrival - device time; the minimum ~ transport delay

    ready = property(lambda self: self.connected and self.fresh and self.model.centered)
    display_pose = property(lambda self: self._display_pose or self.model.display_pose)

    @property
    def yaw(self):
        normal = self.display_pose[0]
        angle = math.degrees(math.atan2(normal[0], normal[1]))
        if abs(angle) > 90:
            angle -= math.copysign(180, angle)
        return math.copysign(max(0, abs(angle) - config.AIM_DEADZONE_DEG), angle)

    @property
    def loft(self):
        normal = self.display_pose[0]
        height = normal[2] if normal[1] >= 0 else -normal[2]
        angle = math.degrees(math.asin(max(-1, min(1, height)))) - self._display_loft0
        return math.copysign(max(0, abs(angle) - config.AIM_DEADZONE_DEG), angle)


    @property
    def accel_g(self):
        """Latest raw acceleration in sensor coordinates, when the stream is fresh."""
        if self.connected and self.fresh and self._last_sample is not None:
            return self._last_sample.accel
        return None

    def recenter(self):
        self._interrupt_motion("Ready pose changed; retry the recording.")
        self._want_recenter = True
        self.model.centered = False
        self.gestures.reset()

    def calibrate(self):
        self._interrupt_motion("Calibration restarted; retry after recentering.")
        self.fusion.calibrate()
        self.gestures.reset()
        self.model.centered = False
        self._display_pose = None

    @property
    def game_ready(self):
        return self.ready and self.training is not None and self.training.activated

    def _interrupt_motion(self, reason):
        self.orientation_epoch += 1
        if self.training:
            self.training.abort(reason)
        self.gestures.reset()

    def poll(self, now):
        swings = []
        while True:
            try:
                kind, value, arrived = self.link.events.get_nowait()
            except queue.Empty:
                break
            if kind == "connected":
                self._interrupt_motion("Reconnected: calibrate and recenter, then review/activate the profile.")
                self.connected = True
                self.port = value
                self.status = "Connected on {}".format(value)
                self.fusion = Fusion()
                self.fusion.calibrate()            # auto-calibrate while it lies still
                self.model.centered = False
                self.gestures.reset()
                self._display_pose = None
                self._offsets.clear()
                self._last_sample = None
                self._button_down_at = None        # a press from the old link is not a new press
                self._want_recenter = False
                swings.clear()                     # drop anything older than this link
            elif kind == "disconnected":
                self._interrupt_motion("Disconnected: capture interrupted.")
                if self.connected:
                    self.model.centered = False
                self.gestures.reset()
                swings.clear()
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
        if not self.fresh:
            if self.training and self.training.state in ("countdown", "recording"):
                self._interrupt_motion("Stale IMU stream: capture interrupted.")
            self.gestures.reset()
            swings.clear()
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
        was_calibrating = self.fusion.calibrating
        self.fusion.update(sample)
        if self.fusion.reseeded:
            self.fusion.reseeded = False
            if previous is not None and not self.fusion.calibrating:
                self.gestures.reset()
                self.model.centered = False
                prefix = "Calibration complete. " if was_calibrating else "Paddle data gap. "
                message = prefix + self.model.ready_instruction
                self._interrupt_motion(message)
                self.model.message = message
        rates = self.fusion.rates_dps(sample)
        self.rate_dps = norm(rates)
        dt = 0.0 if previous is None else (sample.t_ms - previous.t_ms) / 1000
        self.model.update(self.fusion.q, rates, dt)
        self._button(sample.button, arrived)
        if self._want_recenter and not self.fusion.calibrating:
            self._want_recenter = False
            if self.model.recenter(self.fusion.q):
                self.gestures.reset()
                self.gestures.reference = self.fusion.q
                self._display_pose = None
                self._display_loft0 = 0.0
                if self.training and self.training.state == "idle":
                    self.training.message = "Recentered. Select a motion label, then press Space."
        target = self.model.display_pose
        if self._display_pose is None or dt <= 0 or dt > config.MAX_GAP_S:
            self._display_pose = target
        else:
            weight = 1 - math.exp(-dt / config.AIM_SMOOTH_S)
            face, head = [normalize(tuple(a + weight * (b - a) for a, b in zip(old, new)))
                          for old, new in zip(self._display_pose, target)]
            side = normalize(cross(head, face))
            self._display_pose = (face, normalize(cross(face, side)))
        if self.recorder:
            self.recorder.writerow(["imu", sample.t_ms, *sample.accel, *sample.gyro,
                                    *self.fusion.q, round(self.model.yaw, 2), round(self.model.loft, 2)])
        if self.model.centered and not self.fusion.calibrating:
            row = self.gestures.row(sample.t_ms, rates, sample.accel, self.fusion.q)
            if self.training:
                self.training.observe(sample, row, self.fusion.q)
                self.gestures.profile = self.training.profile
            result = self.gestures.update_row(row)
            if result:
                if self.training:
                    self.training.last_result = result
                if result.label == "unknown":
                    self.rejected += 1
                    self.detection_status = "UNKNOWN / " + result.reason + " / nearest " + result.nearest
                elif self.game_ready:
                    return self._gesture_event(result, arrived)
                else:
                    self.detection_status = result.label.upper()+" / profile inactive"
        return None

    def _gesture_event(self, result, arrived):
        offset = min(self._offsets) if self._offsets else arrived - result.decision_ms/1000
        when = result.peak_ms/1000 + offset
        decision = result.decision_ms/1000 + offset
        if not self.game_ready or arrived - when > config.SWING_EVENT_MAX_AGE:
            self.detection_status = result.label.upper()+" / delayed event ignored"
            return None
        self.detection_status = result.label.upper()+" / database match"
        self.stroke = result.label
        if self.recorder:
            self.recorder.writerow(["gesture", result.peak_ms, result.label, result.peak, result.distance, result.margin])
        self.swing_count += 1
        return Swing(when, power_from_peak(result.peak), result.peak, "template",
                     stroke=result.label, decision_time=decision, confidence=result.confidence)

    def _swing(self, gyro, peak, peak_ms, arrived, source):
        # Pico peaks are diagnostic only. One streamed sequence path prevents duplicate hits.
        if self.recorder:
            self.recorder.writerow(["swing", peak_ms, *gyro, peak, source])
        return None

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
        path = folder / (time.strftime("capture-%Y%m%d-%H%M%S-") + str(time.time_ns()) + ".csv")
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
    """Simulated paddle with aim, roll, and a forward swing pose."""
    label = "DEMO"

    def __init__(self):
        super().__init__()
        self.connected = True
        self.model.centered = True
        self.status_line = "1-5 select stroke | Space swing | Shift + Space strong | H handedness"
        self._pending = []
        self.roll = 0.0
        self._swing_at = None
        self._swing_power = 0.0

    def recenter(self):
        self._pending.clear()
        self._swing_at = None
        self.rate_dps = 0.0
        self.set_aim(0.0, 0.0, 0.0)

    def calibrate(self):
        pass

    def set_aim(self, yaw, loft, roll=0.0):
        self.model.yaw = max(-config.AIM_YAW_LIMIT, min(config.AIM_YAW_LIMIT, yaw))
        self.model.loft = max(-config.AIM_LOFT_LIMIT, min(config.AIM_LOFT_LIMIT, loft))
        self.roll = (roll + 180.0) % 360.0 - 180.0
        self._pose()

    def _pose(self, swing_angle=0.0):
        normal, head = aim_vectors(self.yaw, self.loft)
        roll = math.radians(self.roll)
        roll_cos, roll_sin = math.cos(roll), math.sin(roll)
        tangent = cross(normal, head)
        head = tuple(h * roll_cos + t * roll_sin for h, t in zip(head, tangent))
        angle = math.radians(swing_angle)
        angle_cos, angle_sin = math.cos(angle), math.sin(angle)
        self.model.normal = normal
        self.model.face_normal = tuple(n * angle_cos - h * angle_sin for n, h in zip(normal, head))
        self.model.head = tuple(h * angle_cos + n * angle_sin for h, n in zip(head, normal))

    def swing(self, now, power):
        peak = config.POWER_MIN_DPS + power * (config.POWER_MAX_DPS - config.POWER_MIN_DPS)
        self._pending.append(Swing(now, power, peak, "demo", stroke=self.stroke))
        self.rate_dps = peak
        self._swing_at = now
        self._swing_power = power

    def poll(self, now):
        self.rate_dps *= 0.85
        if self._swing_at is not None:
            progress = (now - self._swing_at) / config.DEMO_SWING_S
            if progress >= 1.0:
                self._swing_at = None
                self._pose()
            else:
                soft, hard = config.DEMO_SWING_DEG
                angle = (soft + (hard - soft) * self._swing_power) * math.sin(math.pi * max(0.0, progress))
                self._pose(angle)
        swings, self._pending = self._pending, []
        return swings
