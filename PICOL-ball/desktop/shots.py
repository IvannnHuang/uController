"""Shot classification from swing events: built-in rules, or the player's own trained examples."""
import json
import math
import os
from pathlib import Path
from .model import rotate_vector
from .tracking import FACE, HEAD, unit

SHOTS = ("Forehand drive", "Backhand drive", "Forehand topspin", "Backhand topspin",
         "Forehand slice", "Backhand slice", "Lob", "Smash", "Dink")


class PlayerFrame:
    """Right / forward / up axes fixed at Ready. Forward is where the front face points (the net)."""

    def __init__(self, q=(1., 0., 0., 0.)):
        face = rotate_vector(q, FACE)
        forward = (face[0], face[1], 0.)
        if math.hypot(*forward[:2]) < .3:
            # Face nearly horizontal: fall back to where the head points.
            head = rotate_vector(q, HEAD)
            forward = (head[0], head[1], 0.)
        if math.hypot(*forward[:2]) < 1e-6:
            forward = (1., 0., 0.)
        self.forward = unit(forward)
        self.up = (0., 0., 1.)
        f = self.forward
        self.right = (f[1], -f[0], 0.)  # forward x up

    def local(self, v):
        dot = lambda a: sum(x*y for x, y in zip(v, a))
        return (dot(self.right), dot(self.forward), dot(self.up))


def features(swing, frame, swap_sides=False):
    """Player-frame description of a swing; all angles in degrees."""
    path = frame.local(swing.path)
    face = frame.local(swing.face_normal)
    front_leads = sum(p*f for p, f in zip(path, face)) >= 0
    leading = face if front_leads else tuple(-c for c in face)
    forehand = front_leads != swap_sides
    asin = lambda v: math.degrees(math.asin(max(-1., min(1., v))))
    w, x, y, z = swing.q_peak
    to_body = (w, -x, -y, -z)
    rounded = lambda v: [round(c, 4) for c in v]
    return {"side": "Forehand" if forehand else "Backhand",
            "path_up": asin(path[2]),             # + low-to-high, - high-to-low
            "path_across": asin(path[0]),          # + toward the player's right
            "face_open": asin(leading[2]),         # + face tilted up (open), - closed
            "head_up_start": asin(frame.local(swing.head_start)[2]),
            "speed": swing.peak_dps,
            "rotation": swing.rotation_deg,
            # Mounting-independent: rotation axes in the player frame, and the paddle's
            # orientation at contact (player up/forward seen from the sensor).
            "w_peak": rounded(frame.local(swing.omega_peak)),
            "w_mean": rounded(frame.local(swing.omega_mean)),
            "up_body": rounded(rotate_vector(to_body, frame.up)),
            "fwd_body": rounded(rotate_vector(to_body, frame.forward))}


def classify_rules(f):
    side = f["side"]
    if f["path_up"] < -30 and f["head_up_start"] > 30 and f["speed"] >= 500:
        return "Smash"
    if f["speed"] < 300 and f["path_up"] > -20:
        return "Dink"
    if f["path_up"] > 35 and f["face_open"] > 20:
        return "Lob"
    if f["path_up"] > 15:
        return side + " topspin"
    if f["path_up"] < -15 and f["face_open"] > 5:
        return side + " slice"
    return side + " drive"


def vector(f):
    """Scaled numeric features for nearest-neighbour matching.

    Uses the mounting-independent features when present: they do not assume
    which sensor axis is the paddle head or face (log entry 21).
    """
    speed = math.log(max(f["speed"], 50)/300)
    if "w_peak" in f:
        return tuple(f["w_peak"])+tuple(f["w_mean"])+tuple(f["up_body"])+tuple(f["fwd_body"])+(speed,)
    return (f["path_up"]/30, f["path_across"]/45, f["face_open"]/30, f["head_up_start"]/45,
            1.5 if f["side"] == "Forehand" else -1.5, speed*2)


class StrokeGrouper:
    """Backswing, stroke and recovery are separate swings; keep only the fastest.

    Swings closer together than GAP_S belong to one stroke. The Dec 2 training log
    showed stroke and recovery 0.3-1.0 s apart.
    """
    GAP_S = 1.0

    def __init__(self):
        self.pending = []
        self.last = None

    def add(self, swing, t_s):
        self.pending.append(swing)
        self.last = t_s

    def poll(self, t_s):
        if not self.pending or t_s-self.last < self.GAP_S:
            return None
        stroke = max(self.pending, key=lambda s: s.peak_dps)
        self.pending = []
        return stroke


def shots_path():
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "PICOL-ball" / "shots.json"


class ShotBook:
    """The player's labelled example swings; k-nearest-neighbour classifier."""

    K = 3

    def __init__(self, path=None):
        self.path = Path(path or shots_path())
        self.examples = []  # (label, features)
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.examples = [(e["label"], e["features"]) for e in data.get("examples", [])
                             if e.get("label") in SHOTS and isinstance(e.get("features"), dict)]
        except (OSError, ValueError, KeyError, TypeError):
            self.examples = []

    def counts(self):
        result = {}
        for label, _ in self.examples:
            result[label] = result.get(label, 0)+1
        return result

    @property
    def trained(self):
        return len(self.counts()) >= 2

    def add(self, label, f):
        self.examples.append((label, f))
        self.save()

    def clear(self):
        self.examples = []
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"v": 1, "examples": [
            {"label": label, "features": f} for label, f in self.examples]}, indent=1), encoding="utf-8")

    def classify(self, f):
        """Returns (label, source, confidence 0-1)."""
        if not self.trained:
            return classify_rules(f), "rules", None
        target = vector(f)
        ranked = sorted((math.dist(target, vector(e)), label) for label, e in self.examples
                        if len(vector(e)) == len(target))
        if not ranked:
            return classify_rules(f), "rules", None
        nearest = ranked[:self.K]
        votes = {}
        for distance, label in nearest:
            votes[label] = votes.get(label, 0)+1/(distance+.1)
        label = max(votes, key=votes.get)
        return label, "trained", votes[label]/sum(votes.values())


def describe(label, f, source="rules", confidence=None):
    tag = source if confidence is None else "{} {:.0%}".format(source, confidence)
    path = "low-to-high" if f["path_up"] > 15 else "high-to-low" if f["path_up"] < -15 else "flat"
    face = "open" if f["face_open"] > 10 else "closed" if f["face_open"] < -10 else "square"
    return "{}  /  {:.0f} deg/s  /  {} {:+.0f} deg  /  face {} {:+.0f} deg  ({})".format(
        label.upper(), f["speed"], path, f["path_up"], face, f["face_open"], tag)
