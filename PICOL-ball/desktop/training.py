"""Guided motion collection and validation; parent: recorded-motion plan; next: owner trials."""
import json
import time
import uuid
from pathlib import Path
from . import config as C
from .fusion import norm
from .motion import LABELS, STROKES, Profile, metadata, segments, processing_settings


class MotionTraining:
    def __init__(self, folder, seed_folder=None, *, edge_on=False):
        self.folder = Path(folder)
        self.edge_on = edge_on
        self.session = uuid.uuid4().hex
        self.label = C.MOTION_ACTIONS[0]
        self.split = 'train'
        self.state = 'idle'
        self.message = 'Calibrate while still, hold ready pose and press R. Select a label, then Space.'
        if edge_on:
            self.message = 'Hold head up, edge toward screen and hitting face to your left. Press R.'
        self.records = []
        self.current = None
        self.review = None
        self.profile = None
        self.report = None
        self.activated = False
        self.database_mode = False
        self.meta = metadata(edge_on=edge_on)
        self.deadline = 0
        self.progress = 0
        self.last_result = None
        self.load_error = ''
        # Versioned seeds make fresh checkouts playable; local IDs override seeds.
        # Legacy F2 captures and unrelated logs are never imported.
        by_id = {}
        folders = ([Path(seed_folder)] if seed_folder is not None else []) + [self.folder]
        for folder in folders:
            for path in sorted(folder.glob('trial-*.json')):
                try:
                    r = json.loads(path.read_text(encoding='utf-8'))
                    self._validate_record(r)
                    by_id[r['id']] = r
                except (OSError, ValueError, KeyError, TypeError):
                    self.load_error = 'Some invalid trial files were skipped; originals retained.'
        self.records = list(by_id.values())
        if self.records and not any(r["meta"] == self.meta for r in self.records):
            self.message = "Saved trials use a different ready pose, axis mapping or handedness. Collect matching trials."
        self.message = self.load_error or self.message

    @staticmethod
    def _validate_record(r):
        import math
        if r['label'] not in LABELS or r['split'] not in ('train','validation') or not isinstance(r['accepted'],bool):
            raise ValueError('Invalid trial labels')
        if not isinstance(r['id'], str) or not r['id'].isalnum() or len(r['id'])>64:
            raise ValueError('Invalid trial identifier')
        rows = r['rows']
        if not isinstance(rows,list) or len(rows)>5000:
            raise ValueError('Invalid trial length')
        if not all(len(row)==7 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in row) for row in rows):
            raise ValueError('Invalid samples')
        if any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):
            raise ValueError('Nonmonotonic samples')
        if not isinstance(r['meta'],dict):
            raise ValueError('Missing metadata')

    def counts(self, label, split):
        return sum(r['accepted'] and r['label']==label and r['split']==split and r['meta']==self.meta for r in self.records)

    def target(self, label, split):
        return C.MOTION_VALID_COUNT if split=='validation' else (C.MOTION_TRAIN_COUNT if label in STROKES else C.MOTION_NEGATIVE_COUNT)

    def start(self, now, paddle):
        if self.state not in ('idle','review'):
            return
        if self.state=='review':
            self.accept(False)
        if not paddle.ready:
            self.message = 'Wait for calibration and press R in the ready pose before recording.'
            return
        self.meta = metadata(paddle.left_handed, edge_on=self.edge_on)
        self.database_mode = False
        self.activated = False
        self.report = None
        if self.split == "train":
            self.profile = None
        self.current = dict(id=uuid.uuid4().hex, session=self.session, label=self.label, split=self.split,
                            accepted=False, meta=self.meta, settings=processing_settings(), bias=list(paddle.fusion.bias),
                            reference=list(paddle.gestures.reference or paddle.fusion.q),
                            rows=[], raw=[], quality='', created=time.time())
        self.state = 'countdown'
        self.deadline = now + C.MOTION_COUNTDOWN_S
        self.message = 'Hold ready and still. Move once when GO appears.'

    def tick(self, now, paddle):
        meta = metadata(paddle.left_handed, edge_on=self.edge_on)
        if self.database_mode and self.profile and self.profile.meta == meta and paddle.ready and self.state == "idle":
            self.activated = True
        if meta != self.meta:
            self.abort('Handedness changed; record or rebuild a matching profile.')
            self.meta = meta
            self.profile = None
            self.report = None
            self.activated = False
        if self.state in ('countdown','recording') and not paddle.ready:
            self.abort('Capture interrupted: reconnect, calibrate and recenter.')
        if self.state=='countdown':
            self.progress = max(0,self.deadline-now)
            if now>=self.deadline:
                self.state = 'recording'
                self.deadline = now+C.MOTION_CAPTURE_S
                self.message = 'Hold still briefly, then perform ONE motion and return to ready.'
        elif self.state=='recording':
            self.progress = max(0,self.deadline-now)
            if now>=self.deadline:
                self.finish()

    def observe(self, sample, row, q):
        if self.state=='recording':
            self.current['rows'].append(list(row))
            self.current['raw'].append(dict(t_ms=sample.t_ms, accel=list(sample.accel), gyro=list(sample.gyro), q=list(q)))

    def quality(self, r):
        rows = r['rows']
        if len(rows)<C.MOTION_MIN_SAMPLES:
            return 'Too few samples; retry with a stable USB stream.'
        if any(b[0]-a[0]>C.MOTION_GAP_MS or b[0]<=a[0] for a,b in zip(rows,rows[1:])):
            return 'Sample gap; retry.'
        if any(max(map(abs,s['gyro']))>=C.MOTION_GYRO_CLIP or max(map(abs,s['accel']))>=C.MOTION_ACCEL_CLIP for s in r['raw']):
            return 'Sensor clipped; retry with a gentler motion.'
        lead = [s for s in rows if s[0]-rows[0][0] < C.MOTION_QUIET_LEAD_S*1000]
        if any(norm(s[1:4])>=C.GESTURE_IDLE_DPS for s in lead):
            return 'Start with a short quiet lead-in before moving.'
        candidates = segments(rows)
        if r['label'] in STROKES and not candidates:
            return 'No sustained motion found; retry.'
        if r['label']=='idle' and candidates:
            return 'Movement found in idle example; retry while still.'
        if r['label'] in ('backswing','recovery','other') and not candidates:
            return 'Record the selected non-hit movement, not just stillness.'
        return ''

    def _save(self, record):
        self.folder.mkdir(parents=True,exist_ok=True)
        path = self.folder / ('trial-'+record['id']+'.json')
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(record,allow_nan=False),encoding='utf-8')
        temporary.replace(path)

    def finish(self, reason=None):
        self.current["accepted"] = False
        self.current['quality'] = reason or self.quality(self.current)
        self.review = self.current
        self.current = None
        self._save(self.review)  # pending/excluded by default, including interrupted attempts
        self.records.append(self.review)
        self.state = 'review'
        candidates = segments(self.review['rows'])
        self.message = self.review['quality'] or '{} samples / {} motion windows. Enter accepts; Space retries.'.format(len(self.review['rows']),len(candidates))
        if self.profile and candidates:
            result = self.profile.recognize(candidates[0])
            self.last_result = result

    def accept(self, included=True):
        if self.state!='review':
            return
        if included and self.review['quality']:
            self.message = self.review['quality']+' Press Space to retry.'
            return
        self.review['accepted'] = included
        self._save(self.review)
        self.review = None
        self.state = 'idle'
        self.message = 'Saved. Space records another; choose 1-4 for a different stroke.' if included else 'Attempt excluded and kept on disk. Space retries.'

    def abort(self, reason):
        if self.current is not None:
            self.finish(reason)
        self.activated = False
        self.message = reason

    def build(self):
        missing = [label for label in C.MOTION_ACTIONS if self.counts(label,'train')<self.target(label,'train')]
        if missing:
            self.profile = None
            self.activated = False
            self.message = 'More training examples needed: '+', '.join(missing)
            return
        self.profile = Profile.fit(self.stroke_records(),self.meta,actions=C.MOTION_ACTIONS)
        self.folder.mkdir(parents=True,exist_ok=True)
        self.profile.save(self.folder / ('profile-'+uuid.uuid4().hex+'.json'))
        self.report = None
        self.activated = False
        self.message = 'Profile built. Tab selects validation recordings; V evaluates them.'

    def use_database(self):
        """Owner-requested practice mode from the available four-action recordings."""
        self.build()
        if self.profile is None:
            return False
        self.profile.save(self.folder / 'action-database.json')
        self.database_mode = True
        self.activated = True
        self.message = 'Four-action database ready for practice. Independent validation is still pending.'
        return True

    def validate(self):
        if self.profile is None:
            self.message = 'Collect training examples and press B to build first.'
            return
        missing = [label for label in self.profile.limits if self.counts(label,'validation')<self.target(label,'validation')]
        if missing:
            self.message = 'More separate validation examples needed: '+', '.join(missing)
            return
        self.report = self.profile.validate(self.stroke_records())
        path = self.folder / ('validation-'+uuid.uuid4().hex+'.json')
        path.write_text(json.dumps(dict(report=self.report,meta=self.meta),allow_nan=False),encoding='utf-8')
        self.message = 'Review results below. A activates a passing profile; T returns to the court.'

    def stroke_records(self):
        return [record for record in self.records if record['label'] in C.MOTION_ACTIONS]

    def activate(self):
        r = self.report
        if not r or not r['total'] or r['correct']/r['total'] < C.MOTION_VALID_ACCURACY or r['false_triggers'] or any(r["per_label"].get(label, [0, 1])[0] / max(1,r["per_label"].get(label, [0, 1])[1]) < C.MOTION_VALID_ACCURACY for label in self.profile.limits):
            self.message = 'Activation needs validation accuracy >= 80% and zero false triggers. Review recordings.'
            return False
        if self.edge_on:
            self.profile.save(self.folder / 'action-database.json')
            self.message = 'Validated profile saved as action-database.json. T opens the practice court.'
        else:
            self.message = 'Profile active. T opens the court. Enter starts play.'
        self.activated = True
        return True
