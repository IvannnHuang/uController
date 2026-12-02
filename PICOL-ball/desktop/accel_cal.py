"""Six-face accelerometer calibration: per-axis offset and scale, saved per device."""
import json
import math
import os
from collections import deque
from pathlib import Path

FACES = ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))
FACE_NAMES = {face: ("+" if face[1] > 0 else "-") + "XYZ"[face[0]] for face in FACES}


def default_path():
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "PICOL-ball" / "accel_calibration.json"


class AccelCalibration:
    """corrected = (raw - offset) / scale, per sensor axis, in g."""

    def __init__(self, offset=(0., 0., 0.), scale=(1., 1., 1.), residual=None):
        self.offset = tuple(float(v) for v in offset)
        self.scale = tuple(float(v) for v in scale)
        self.residual = residual

    def apply(self, accel):
        return tuple((a-o)/s for a, o, s in zip(accel, self.offset, self.scale))

    def to_dict(self):
        return {"v": 1, "offset_g": list(self.offset), "scale": list(self.scale),
                "max_residual_g": self.residual}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or data.get("v") != 1:
            raise ValueError("Unsupported calibration file")
        offset, scale = data.get("offset_g"), data.get("scale")
        if (not isinstance(offset, list) or not isinstance(scale, list)
                or len(offset) != 3 or len(scale) != 3):
            raise ValueError("Calibration needs three offsets and three scales")
        values = [float(v) for v in offset + scale]
        if not all(math.isfinite(v) for v in values) or not all(.5 < s < 1.5 for s in values[3:]):
            raise ValueError("Calibration values out of range")
        return cls(values[:3], values[3:], data.get("max_residual_g"))

    def save(self, path=None):
        path = Path(path or default_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path=None):
        path = Path(path or default_path())
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _solve(matrix, vector):
    """Gaussian elimination with partial pivoting for a small square system."""
    n = len(vector)
    rows = [list(matrix[i]) + [vector[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < 1e-12:
            raise ValueError("Calibration poses do not constrain every axis")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(n):
            if r != col:
                factor = rows[r][col]/rows[col][col]
                rows[r] = [a-factor*b for a, b in zip(rows[r], rows[col])]
    return [rows[i][n]/rows[i][i] for i in range(n)]


def fit(means):
    """Least-squares offset/scale so every still mean has magnitude 1 g."""
    if len(means) < 6:
        raise ValueError("Need at least six still poses")
    offset, scale = [0.]*3, [1.]*3
    for axis in range(3):
        high = max(m[axis] for m in means)
        low = min(m[axis] for m in means)
        offset[axis], scale[axis] = (high+low)/2, (high-low)/2
    params = offset + scale

    def residuals(p):
        return [math.sqrt(sum(((m[i]-p[i])/p[3+i])**2 for i in range(3)))-1 for m in means]

    for _ in range(30):
        r = residuals(params)
        jac = []
        for k in range(6):
            step = 1e-6
            shifted = list(params)
            shifted[k] += step
            jac.append([(a-b)/step for a, b in zip(residuals(shifted), r)])
        normal = [[sum(jac[a][i]*jac[b][i] for i in range(len(r))) for b in range(6)] for a in range(6)]
        gradient = [-sum(jac[a][i]*r[i] for i in range(len(r))) for a in range(6)]
        delta = _solve(normal, gradient)
        params = [p+d for p, d in zip(params, delta)]
        if max(map(abs, delta)) < 1e-9:
            break
    calibration = AccelCalibration(params[:3], params[3:])
    calibration.residual = max(abs(v) for v in residuals(params))
    if not all(.5 < s < 1.5 for s in calibration.scale):
        raise ValueError("Fitted scale is implausible; repeat calibration")
    return calibration


class SixFaceCollector:
    """Collects one still reading with each sensor axis pointing up and down."""

    WINDOW = 25  # 0.5 s at 50 Hz; hand-held is fine

    def __init__(self):
        self.window = deque(maxlen=self.WINDOW)
        self.captured = {}
        self.result = None
        self.message = ("Accel calibration: point each of 6 directions straight down (face up, face down, "
                        "handle up, handle down, each edge down), hold 1 s each.")

    @property
    def done(self):
        return self.result is not None

    def progress(self):
        return "  ".join(FACE_NAMES[f] + (" ok" if f in self.captured else " --") for f in FACES)

    def update(self, raw_accel, gyro):
        if self.done:
            return
        self.window.append((raw_accel, gyro))
        if len(self.window) < self.WINDOW:
            return
        means, spread = [], []
        for part in (0, 1):
            for i in range(3):
                values = [row[part][i] for row in self.window]
                mean = sum(values)/len(values)
                means.append(mean)
                spread.append(math.sqrt(sum((v-mean)**2 for v in values)/len(values)))
        accel_mean = tuple(means[:3])
        # Steady enough: magnitude is what the fit uses, so slow hand rotation is harmless,
        # but linear acceleration is not. Gyro bias need not be known.
        if max(spread[:3]) > .02 or max(spread[3:]) > 5:
            self.message = "Accel calibration: hold still...  " + self.progress()
            return
        magnitude = math.sqrt(sum(v*v for v in accel_mean))
        axis = max(range(3), key=lambda i: abs(accel_mean[i]))
        if abs(accel_mean[axis]) < .85*magnitude:
            self.message = "Accel calibration: tilt closer to a flat side.  " + self.progress()
            return
        face = (axis, 1 if accel_mean[axis] > 0 else -1)
        if face not in self.captured:
            self.captured[face] = accel_mean
            self.window.clear()
        remaining = [FACE_NAMES[f] for f in FACES if f not in self.captured]
        if remaining:
            self.message = "Accel calibration: got {}. Next: {}.  {}".format(
                FACE_NAMES[face], ", ".join(remaining), self.progress())
            return
        try:
            self.result = fit(list(self.captured.values()))
        except ValueError as exc:
            self.captured.clear()
            self.message = "Accel calibration failed: {}. Starting over.".format(exc)
            return
        self.message = "Accel calibration done. Scale X {:.3f} Y {:.3f} Z {:.3f} / offset X {:+.3f} Y {:+.3f} Z {:+.3f} g.".format(
            *self.result.scale, *self.result.offset)
