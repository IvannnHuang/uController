"""Recorded sequence matching; parent: recorded-motion plan; next: physical validation."""
import json
import math
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from . import config as C
from .fusion import norm, rotate_vector

STROKES = ('forehand', 'backhand', 'smash', 'dink', 'slice')
NEGATIVES = ('idle', 'backswing', 'recovery', 'other')
LABELS = STROKES + NEGATIVES
VERSION = 1


def metadata(left=False, *, edge_on=False):
    meta = dict(version=VERSION, left_handed=left, face=list(C.BODY_NORMAL), head=list(C.BODY_HEAD))
    if edge_on:
        meta['ready_pose'] = 'edge-on-face-right'
    return meta


def processing_settings():
    return {k: list(getattr(C,k)) if isinstance(getattr(C,k),tuple) else getattr(C,k)
            for k in dir(C) if k.startswith(('MOTION_', 'GESTURE_'))}


def ready_row(t, gyro, accel, q, reference):
    inverse = (reference[0], *(-v for v in reference[1:]))
    def project(v):
        return rotate_vector(inverse, rotate_vector(q, v))
    return [t, *project(gyro), *project(accel)]


class Segmenter:
    """Identical causal segmentation for recordings and live input; one candidate per quiet cycle."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.lead = deque()
        self.active = []
        self.started = None
        self.last = None
        self.quiet = None
        self.armed = False
        self.block_until = -1

    def update(self, row):
        t, rate = row[0], norm(row[1:4])
        if self.last is not None and (t <= self.last or t - self.last > C.MOTION_GAP_MS):
            self.reset()
        self.last = t
        self.lead.append(row)
        while self.lead and t - self.lead[0][0] > C.MOTION_LEAD_MS:
            self.lead.popleft()
        if rate < C.GESTURE_IDLE_DPS:
            if self.quiet is None:
                self.quiet = t
            if t - self.quiet >= C.GESTURE_QUIET_MS and t >= self.block_until:
                self.armed = True
        else:
            self.quiet = None
        if not self.active:
            if self.armed and rate >= C.GESTURE_START_DPS:
                self.active = list(self.lead)
                self.started = t
                self.armed = False
            return None
        self.active.append(row)
        duration = t - self.started
        peak = max(norm(s[1:4]) for s in self.active)
        if duration < C.GESTURE_MIN_S * 1000:
            return None
        if duration < C.MOTION_WINDOW_MS and rate > peak * C.GESTURE_DROP:
            return None
        rows, self.active = self.active, []
        self.block_until = t + C.GESTURE_COOLDOWN_MS
        self.armed = False
        # Isolated single-sample spikes never become templates or hits.
        if sum(norm(s[1:4]) >= C.GESTURE_START_DPS for s in rows) < 3:
            # A failed short candidate must not consume the following real swing.
            self.block_until = t
            self.armed = True
            self.lead.clear()
            self.lead.append(row)
            return None
        return rows


def segments(rows):
    segmenter = Segmenter()
    return [out for row in rows if (out := segmenter.update(row)) is not None]


def features(rows):
    peak = max(norm(r[1:4]) for r in rows)
    duration = rows[-1][0] - rows[0][0]
    baseline = rows[0][4:7]
    normalized = [[*(v / max(peak, C.GESTURE_START_DPS) for v in r[1:4]),
                   *((v-b) * C.MOTION_ACCEL_WEIGHT for v,b in zip(r[4:7], baseline))] for r in rows]
    points = []
    j = 0
    for i in range(C.MOTION_POINTS):
        t = rows[0][0] + duration * i / (C.MOTION_POINTS - 1)
        while j < len(rows)-2 and rows[j+1][0] < t:
            j += 1
        f = (t - rows[j][0]) / max(1e-6, rows[j+1][0] - rows[j][0])
        points.append([a+(b-a)*f for a,b in zip(normalized[j],normalized[j+1])])
    return dict(points=points, peak=peak, duration=duration)


def distance(a, b):
    """Banded time alignment plus amplitude/duration penalties, not position integration."""
    x, y = a['points'], b['points']
    previous = [0.0] + [math.inf] * len(y)
    for i, v in enumerate(x, 1):
        current = [math.inf] * (len(y)+1)
        for j in range(max(1, i-C.MOTION_WARP_BAND), min(len(y), i+C.MOTION_WARP_BAND)+1):
            cost = math.sqrt(sum((p-q)**2 for p,q in zip(v,y[j-1])) / 6)
            current[j] = cost + min(previous[j], current[j-1], previous[j-1])
        previous = current
    return (previous[-1] / max(len(x),len(y))
            + C.MOTION_AMPLITUDE_WEIGHT * abs(math.log(a['peak']/b['peak']))
            + C.MOTION_DURATION_WEIGHT * abs(math.log(a['duration']/b['duration'])))


@dataclass
class Recognition:
    label: str
    distance: float
    margin: float
    confidence: float
    peak_ms: float
    decision_ms: float
    peak: float
    reason: str = ""
    nearest: str = ""


class Profile:
    def __init__(self, templates, limits, meta):
        self.templates, self.limits, self.meta = templates, limits, meta

    @classmethod
    def fit(cls, records, meta, actions=None):
        actions = tuple(actions) if actions is not None else tuple(label for label in STROKES if any(r["accepted"] and r["split"]=="train" and r["meta"]==meta and r["label"]==label for r in records))
        if not actions or any(label not in STROKES for label in actions):
            raise ValueError("No supported actions to build")
        templates = []
        for record in records:
            if not record['accepted'] or record['split'] != 'train' or record['meta'] != meta:
                continue
            if record['label'] in STROKES and record['label'] not in actions:
                continue
            candidates = segments(record['rows'])
            if record['label'] in STROKES:
                candidates = candidates[:1]  # remaining recovery candidates are checked during validation
            for rows in candidates:
                templates.append(dict(label=record['label'], feature=features(rows), trial=record['id']))
        limits = {}
        for label in actions:
            own = [t for t in templates if t['label'] == label]
            if len(own) < 2:
                raise ValueError('Need at least two training motions for ' + label)
            within = [min(distance(a['feature'], b['feature']) for b in own if a is not b) for a in own]
            limits[label] = min(C.MOTION_DISTANCE_MAX, max(C.MOTION_DISTANCE_MIN, max(within)*C.MOTION_DISTANCE_PADDING))
        return cls(templates, limits, meta)

    def recognize(self, rows):
        f = features(rows)
        scores = {}
        for template in self.templates:
            d = distance(f, template['feature'])
            label = template['label']
            scores[label] = min(scores.get(label, math.inf), d)
        ranked = sorted(scores.items(), key=lambda x:x[1])
        label, best = ranked[0] if ranked else ('unknown', math.inf)
        runner_label, runner = ranked[1] if len(ranked)>1 else ('unknown', math.inf)
        margin = runner-best
        limit = self.limits.get(label, 0)
        required_margin = C.MOTION_MARGIN
        if self.meta.get('ready_pose') == 'edge-on-face-right' and {label, runner_label} == {'forehand', 'smash'}:
            required_margin = C.MOTION_EDGE_FOREHAND_SMASH_MARGIN
        accepted = label in self.limits and best <= limit and margin >= required_margin
        peak_row = max(rows, key=lambda r:norm(r[1:4]))
        confidence = max(0.0, 1-best/max(limit,1e-6)) if accepted else 0.0
        return Recognition(label if accepted else 'unknown', best, margin, confidence,
                           peak_row[0], rows[-1][0], f['peak'],
                           "match" if accepted else ("non-hit motion" if label not in self.limits else "shape mismatch" if best > limit else "close action tie"),label)

    def save(self, path):
        Path(path).write_text(json.dumps(dict(meta=self.meta, settings=processing_settings(), templates=self.templates, limits=self.limits), allow_nan=False), encoding='utf-8')

    @classmethod
    def load(cls, path, meta):
        try:
            data = json.loads(Path(path).read_text(encoding='utf-8'))
            if data['meta'] != meta or data.get('settings') != processing_settings():
                raise ValueError('Profile settings or handedness changed; rebuild the profile')
            templates, limits = data['templates'], data['limits']
            if not isinstance(templates,list) or not templates or len(templates)>2000:
                raise ValueError('Invalid template count')
            for t in templates:
                f = t['feature']
                if t['label'] not in LABELS or len(f['points']) != C.MOTION_POINTS:
                    raise ValueError('Invalid template')
                if not all(len(row)==6 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in row) for row in f['points']):
                    raise ValueError('Invalid sequence')
                if not 0 < f['peak'] < 4000 or not 0 < f['duration'] < 1000:
                    raise ValueError('Invalid amplitude or duration')
            if not limits or any(label not in STROKES for label in limits):
                raise ValueError("Invalid action set")
            for label in limits:
                if not 0 < limits[label] <= C.MOTION_DISTANCE_MAX or not any(t['label']==label for t in templates):
                    raise ValueError('Incomplete profile')
            return cls(templates, limits, meta)
        except (KeyError, TypeError, json.JSONDecodeError, OverflowError) as exc:
            raise ValueError('Malformed motion profile') from exc

    def validate(self, records):
        report = dict(total=0, correct=0, false_triggers=0, confusion={}, delays_ms=[], per_label={})
        for record in records:
            if not record['accepted'] or record['split'] != 'validation' or record['meta'] != self.meta:
                continue
            expected = record['label'] if record['label'] in STROKES else 'unknown'
            results = [self.recognize(s) for s in segments(record['rows'])]
            hits = [r for r in results if r.label != 'unknown']
            predicted = hits[0].label if hits else 'unknown'
            correct = (len(hits)==1 and predicted==expected) if expected != 'unknown' else not hits
            tally = report['per_label'].setdefault(record['label'],[0,0])
            tally[0] += int(correct)
            tally[1] += 1
            report['total'] += 1
            report['correct'] += int(correct)
            report['false_triggers'] += len(hits) if expected=='unknown' else max(0,len(hits)-1)
            key = expected + ' -> ' + predicted
            report['confusion'][key] = report['confusion'].get(key,0)+1
            report['delays_ms'].extend(r.decision_ms-r.peak_ms for r in results)
        return report
