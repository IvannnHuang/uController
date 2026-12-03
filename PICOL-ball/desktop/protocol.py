"""Parse PICOL USB lines (protocol v1 and v2, docs/ref/protocol.md)."""
import json
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    t_ms: float
    accel: tuple   # g, sensor axes, includes gravity
    gyro: tuple    # deg/s, sensor axes
    temp_c: float = 25.0
    button: bool = False
    version: int = 2


@dataclass(frozen=True)
class SwingEvent:
    t_ms: float
    peak_dps: float
    gyro: tuple    # deg/s at the peak, sensor axes
    source: str = "pico"


@dataclass(frozen=True)
class Stats:
    sample_hz: int
    busy_us_max: int
    missed: int
    swings: int
    i2c_khz: int


@dataclass(frozen=True)
class Message:
    kind: str      # "status" or "error"
    text: str


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("non-finite value")
    return value


def _vector(data, key, limit):
    value = data.get(key)
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError("expected three values for " + key)
    out = tuple(_number(v) for v in value)
    if max(map(abs, out)) > limit:
        raise ValueError(key + " outside the MPU-6050 range")
    return out


def parse_line(line):
    """Return Sample, SwingEvent, Stats or Message; raise ValueError on bad input."""
    data = json.loads(line)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    version = data.get("v")
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unsupported protocol version")
    kind = data.get("type")
    if kind in ("status", "error"):
        return Message(kind, str(data.get("message", ""))[:200])
    if kind == "imu":
        t_ms = _number(data.get("t_ms"))
        if t_ms < 0:
            raise ValueError("negative timestamp")
        temp = _number(data.get("temp_c", 25.0))
        if not -100 <= temp <= 200:
            raise ValueError("temperature out of range")
        button = data.get("button", False)
        if not isinstance(button, bool):
            raise ValueError("button must be a boolean")
        return Sample(t_ms, _vector(data, "accel_g", 20), _vector(data, "gyro_dps", 2200),
                      temp, button, version)
    if kind == "swing":
        return SwingEvent(_number(data.get("t_ms")), _number(data.get("peak_dps")),
                          _vector(data, "gyro_dps", 2200))
    if kind == "stats":
        return Stats(*(int(_number(data.get(k, 0))) for k in
                       ("sample_hz", "busy_us_max", "missed", "swings", "i2c_khz")))
    raise ValueError("unknown packet type")
