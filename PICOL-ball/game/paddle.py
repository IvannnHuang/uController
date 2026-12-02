"""Game inputs. Each produces Contact events: the moment the paddle meets the ball.

PaddleInput reads the Pico over USB using the same pipeline as the desktop lab
(accel calibration, orientation, swing detector, shot classifier, Ready).
KeyboardInput and DemoBot let the game run without hardware.
"""
import math
import time
from dataclasses import dataclass

from desktop.accel_cal import AccelCalibration
from desktop.model import Motion, norm
from desktop.shots import PlayerFrame, ShotBook, features
from desktop.tracking import SwingDetector
from desktop.transport import SerialReader, find_pico_port

LATENCY_S = .05   # contact detection lags real contact by about one or two samples


@dataclass
class Contact:
    t: float            # time.monotonic() of the estimated contact
    label: str          # shot name, e.g. "Forehand topspin"
    speed_dps: float
    source: str         # "paddle", "keyboard" or "demo"
    detail: str = ""


class PaddleInput:
    name = "paddle"

    def __init__(self, port=None):
        self.port = port or find_pico_port()
        self.reader = SerialReader(self.port) if self.port else None
        self.motion = Motion()
        self.detector = SwingDetector()
        self.book = ShotBook()
        self.player = PlayerFrame()
        self.swap = False
        self.anchored = False
        self.status = "Looking for the paddle..." if self.port else "No Pico found: plug it in or use --keyboard"
        self.last_arrival = None
        self.last_button = False
        try:
            self.cal = AccelCalibration.load()
        except (OSError, ValueError):
            self.cal = None

    def ready(self):
        if self.last_arrival is not None:
            self.motion.calibrate(ready=True)
            self.status = "READY: hold still, face the paddle toward the screen..."

    def view_quaternion(self):
        return self.motion.view_quaternion()

    @property
    def connected(self):
        return self.last_arrival is not None and time.monotonic()-self.last_arrival < 1

    def poll(self):
        contacts = []
        if not self.reader:
            return contacts
        for _ in range(400):
            try:
                kind, value = self.reader.events.get_nowait()
            except Exception:
                break
            if kind == "sample":
                contact = self._sample(value)
                if contact:
                    contacts.append(contact)
            elif kind in ("error", "device_error"):
                self.status = str(value)
        return contacts

    def _sample(self, sample):
        now = time.monotonic()
        self.last_arrival = now
        if self.cal:
            from dataclasses import replace
            sample = replace(sample, accel=self.cal.apply(sample.accel))
        if sample.button and not self.last_button:
            self.ready()
        self.last_button = sample.button
        anchoring = self.motion.calibrating and self.motion.cal_ready
        self.motion.update(sample, correct_tilt=self.detector.state != "swing")
        if anchoring and not self.motion.calibrating:
            self.player = PlayerFrame(self.motion.q)
            self.anchored = True
            self.status = "Paddle ready. Swing when the ball arrives."
        if self.motion.calibrating:
            return None
        self.detector.update(sample, self.motion.q, self.motion.bias, self.motion.gravity_reference)
        if self.detector.rest_time > .5:
            self.motion.refine_bias(sample.gyro)
        swing = self.detector.pop_contact()
        if swing is None:
            return None
        f = features(swing, self.player, self.swap)
        label, source, confidence = self.book.classify(f)
        detail = source if confidence is None else "{} {:.0%}".format(source, confidence)
        return Contact(now-LATENCY_S, label, swing.peak_dps, "paddle", detail)

    def close(self):
        if self.reader:
            self.reader.close()


KEY_SHOTS = {"space": "drive", "w": "topspin", "s": "slice", "q": "lob", "e": "smash", "a": "dink"}


class KeyboardInput:
    """Space drive, W topspin, S slice, Q lob, E smash, A dink. Hold Shift for power."""
    name = "keyboard"
    anchored = True
    connected = True
    status = "Keyboard: Space drive / W topspin / S slice / Q lob / E smash / A dink (Shift = power)"

    def __init__(self):
        self.pending = []
        self.swing_started = None

    def key(self, name, shift, expected_side="Forehand"):
        kind = KEY_SHOTS.get(name)
        if kind is None:
            return
        label = kind.capitalize() if kind in ("lob", "smash", "dink") else "{} {}".format(expected_side, kind)
        self.pending.append(Contact(time.monotonic(), label, 900 if shift else 550, "keyboard"))
        self.swing_started = time.monotonic()

    def poll(self):
        out, self.pending = self.pending, []
        return out

    def ready(self):
        pass

    def view_quaternion(self):
        return None

    def close(self):
        pass


class DemoBot:
    """Plays by itself: swings near the strike time with the suggested shot."""
    name = "demo"
    anchored = True
    connected = True
    status = "Demo: the computer is playing"

    def __init__(self, rng):
        self.rng = rng
        self.scheduled = None
        self.swing_started = None

    def plan(self, strike_wall_time, label):
        error = self.rng.gauss(0, .05)
        self.scheduled = (strike_wall_time+error, label, self.rng.uniform(400, 900))

    def poll(self):
        if self.scheduled and time.monotonic() >= self.scheduled[0]:
            t, label, speed = self.scheduled
            self.scheduled = None
            self.swing_started = time.monotonic()
            return [Contact(t, label, speed, "demo")]
        return []

    def ready(self):
        pass

    def view_quaternion(self):
        return None

    def close(self):
        pass


def swing_animation_quaternion(started, forehand=True):
    """A canned paddle swing for keyboard/demo play: 0.35 s sweep about the vertical."""
    if started is None:
        return None
    t = time.monotonic()-started
    if t > .35:
        return None
    angle = math.radians(-70+200*t/.35)*(1 if forehand else -1)
    return (math.cos(angle/2), 0., math.sin(angle/2), 0.)


__all__ = ["Contact", "PaddleInput", "KeyboardInput", "DemoBot", "swing_animation_quaternion", "norm"]
