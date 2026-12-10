"""Synthetic recorded-motion tests; parent: recorded-motion plan; no owner captures used."""
import copy
import json
import math
import tempfile
import types
import unittest
from pathlib import Path
from desktop import config as C
from desktop.motion import LABELS, STROKES, Segmenter, Profile, metadata, segments, features, distance
from desktop.gestures import GestureDetector
from desktop.training import MotionTraining
from desktop.paddle import aim_vectors, blend_pose, Swing, paddle_face_center
from desktop.fusion import dot, norm
from desktop.game.match import Match
from desktop.game.physics import Ball

DIRECTIONS = ((-1,0,0),(1,0,0),(0,-1,0),(0,1,0),(0,0,1),(0,0,0),(.7,.7,0),(.7,0,.7),(0,.7,.7))


def trial(label, split='train', variant=0):
    axis = DIRECTIONS[LABELS.index(label)]
    rows = []
    for i in range(250):
        phase = (i-45)/(23+variant)
        rate = (400+variant*8)*math.sin(math.pi*phase) if 0<phase<1 else 0
        rows.append([i*10,*(rate*v for v in axis),0,0,1])
    return dict(id=label+str(variant)+split,session='synthetic',accepted=True,label=label,split=split,
                meta=metadata(),rows=rows,raw=[dict(t_ms=r[0],gyro=r[1:4],accel=r[4:7],q=[1,0,0,0]) for r in rows],quality='')


def profile():
    return Profile.fit([trial(label,variant=i) for label in LABELS for i in range(3)],metadata())


class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = profile()

    def test_edge_on_training_excludes_face_forward_trials(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            old = trial('forehand')
            (folder / 'trial-old.json').write_text(json.dumps(old))
            fresh = trial('forehand', variant=1)
            fresh['meta'] = metadata(edge_on=True)
            (folder / 'trial-fresh.json').write_text(json.dumps(fresh))
            trainer = MotionTraining(folder, edge_on=True)
            self.assertEqual(trainer.counts('forehand', 'train'), 1)
            self.assertEqual(len(trainer.records), 2)

    def test_templates_recognize_strokes_and_reject_negatives(self):
        for label in LABELS:
            with self.subTest(label=label):
                results = [self.profile.recognize(r) for r in segments(trial(label,variant=4)['rows'])]
                if label in STROKES:
                    self.assertEqual([r.label for r in results],[label])
                    self.assertLessEqual(results[0].decision_ms-results[0].peak_ms,C.MOTION_WINDOW_MS)
                else:
                    self.assertTrue(all(r.label=='unknown' for r in results))

    def test_gentler_slower_and_rotated_examples_still_match(self):
        from desktop.fusion import rotate_vector
        for label in STROKES:
            rows=copy.deepcopy(trial(label)['rows'])
            angle=math.radians(18)
            q=(math.cos(angle/2),0,0,math.sin(angle/2))
            for row in rows:
                row[0]*=1.2
                row[1:4]=[v*.55 for v in rotate_vector(q,row[1:4])]
            results=[self.profile.recognize(segment).label for segment in segments(rows)]
            self.assertEqual(results,[label])

    def test_short_failed_candidate_does_not_block_the_next_swing(self):
        detector=Segmenter()
        outputs=[]
        for t in range(0,400,10):
            rate=400 if t==100 else (350 if 150<=t<=220 else 0)
            result=detector.update([t,-rate,0,0,0,0,1])
            if result:
                outputs.append(result)
        self.assertEqual(len(outputs),1)
        self.assertGreaterEqual(outputs[0][0][0],130)
        self.assertEqual(self.profile.recognize(outputs[0]).nearest,'forehand')

    def test_unknown_and_ambiguous_do_not_hit(self):
        rows = trial('slice')['rows']
        for row in rows:
            row[3] *= -1
        self.assertEqual(self.profile.recognize(segments(rows)[0]).label,'unknown')
        altered = copy.deepcopy(self.profile)
        t = copy.deepcopy(next(t for t in altered.templates if t['label']=='forehand'))
        t['label']='backhand'
        altered.templates.append(t)
        self.assertEqual(altered.recognize(segments(trial('forehand')['rows'])[0]).label,'unknown')

    def test_profile_roundtrip_malformed_and_metadata_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'profile.json'
            self.profile.save(path)
            loaded = Profile.load(path,metadata())
            self.assertEqual(loaded.recognize(segments(trial('dink')['rows'])[0]).label,'dink')
            with self.assertRaises(ValueError):
                Profile.load(path,metadata(True))
            data=json.loads(path.read_text())
            data['templates'][0]['feature']['points'][0][0]=float('nan')
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                Profile.load(path,metadata())

    def test_validation_is_separate_and_counts_extra_or_negative_triggers(self):
        records=[trial(l,variant=i) for l in LABELS for i in range(3)]
        before=Profile.fit(records,metadata())
        validation=[trial(l,'validation',4) for l in LABELS]
        after=Profile.fit(records+validation,metadata())
        self.assertEqual(before.templates,after.templates)
        report=after.validate(validation)
        self.assertEqual(report['correct'],len(LABELS))
        self.assertEqual(report['false_triggers'],0)
        negative=trial('forehand','validation')
        negative['label']='other'
        self.assertEqual(after.validate([negative])['false_triggers'],1)

    def test_segment_spike_gap_recovery_and_no_profile(self):
        rows=trial('forehand')['rows']
        detector=GestureDetector()
        self.assertTrue(all(detector.update_row(row) is None for row in rows))
        self.assertEqual(len(segments(rows)),1)
        spike=copy.deepcopy(rows)
        for row in spike:
            row[1:4]=[900 if row[0]==500 else 0,0,0]
        self.assertEqual(segments(spike),[])
        segmenter=Segmenter()
        for row in rows[:50]:
            segmenter.update(row)
        self.assertIsNone(segmenter.update([10000,500,0,0,0,0,1]))
        self.assertEqual(segmenter.active,[])

    def test_seed_trials_restore_clean_checkout_and_local_overrides_win(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed=Path(tmp)/'seed';seed.mkdir()
            local=Path(tmp)/'local'
            record=trial('forehand')
            seed_file=seed/('trial-'+record['id']+'.json')
            seed_file.write_text(json.dumps(record))
            original=seed_file.read_bytes()
            trainer=MotionTraining(local,seed_folder=seed)
            self.assertEqual(trainer.counts('forehand','train'),1)
            local.mkdir()
            record['accepted']=False
            (local/seed_file.name).write_text(json.dumps(record))
            trainer=MotionTraining(local,seed_folder=seed)
            self.assertEqual(len(trainer.records),1)
            self.assertEqual(trainer.counts('forehand','train'),0)
            self.assertEqual(seed_file.read_bytes(),original)

    def test_collection_accept_exclude_quality_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            trainer=MotionTraining(tmp)
            r=trial('forehand')
            trainer.current=r
            trainer.state='recording'
            trainer.finish()
            self.assertEqual(trainer.state,'review')
            self.assertFalse(trainer.records[0]['accepted'])
            trainer.accept(True)
            self.assertEqual(trainer.counts('forehand','train'),1)
            restored=MotionTraining(tmp)
            self.assertEqual(restored.counts('forehand','train'),1)
            bad=trial('backhand')
            bad['raw'][70]['gyro']=[2000,0,0]
            trainer.current=bad
            trainer.finish()
            trainer.accept(True)
            self.assertEqual(trainer.state,'review')
            self.assertFalse(trainer.review['accepted'])
            trainer.accept(False)
            self.assertEqual(len(list(Path(tmp).glob('trial-*.json'))),2)
            self.assertFalse(trainer.activate())

    def test_interruption_saves_excluded_and_blocks_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            trainer=MotionTraining(tmp)
            trainer.current=trial('forehand')
            trainer.state='recording'
            trainer.activated=True
            trainer.abort('USB disconnected')
            self.assertFalse(trainer.activated)
            self.assertFalse(trainer.review['accepted'])
            self.assertIn('USB',trainer.review['quality'])

    def test_trained_stream_emits_once_and_pico_does_not_duplicate(self):
        import queue
        from unittest.mock import patch
        from desktop.sources import LivePaddle, SerialLink
        from desktop.protocol import Sample, SwingEvent
        with patch.object(SerialLink,'__init__',lambda *args:None):
            paddle=LivePaddle('synthetic')
        paddle.link=types.SimpleNamespace(events=queue.Queue())
        paddle.connected=True
        paddle.model.centered=True
        paddle.fusion.update=lambda sample:None
        paddle.fusion.rates_dps=lambda sample:sample.gyro
        paddle.training=types.SimpleNamespace(profile=self.profile,activated=True,last_result=None,
                                              observe=lambda *args:None,state='idle')
        emitted=[]
        for row in trial('forehand')['rows']:
            host=10+row[0]/1000
            sample=Sample(row[0],tuple(row[4:7]),tuple(row[1:4]))
            paddle.link.events.put(('packet',sample,host))
            emitted.extend(paddle.poll(host))
        self.assertEqual(len(emitted),1)
        self.assertEqual(emitted[0].stroke,'forehand')
        self.assertIsNotNone(emitted[0].confidence)
        self.assertGreaterEqual(emitted[0].decision_time,emitted[0].time)
        paddle.link.events.put(('packet',SwingEvent(600,400,(-400,0,0)),12.5))
        self.assertEqual(paddle.poll(12.5),[])
        paddle.training.activated=False
        self.assertFalse(paddle.game_ready)

    def test_four_action_database_requires_no_slice_or_negative_recordings(self):
        with tempfile.TemporaryDirectory() as tmp:
            trainer=MotionTraining(tmp)
            trainer.records=[trial(label,variant=i) for label in C.MOTION_ACTIONS for i in range(C.MOTION_TRAIN_COUNT)]
            self.assertTrue(trainer.use_database())
            self.assertEqual(set(trainer.profile.limits),set(C.MOTION_ACTIONS))
            self.assertTrue(trainer.activated)
            self.assertIsNone(trainer.report)
            loaded=Profile.load(Path(tmp)/'action-database.json',metadata())
            self.assertEqual(set(loaded.limits),set(C.MOTION_ACTIONS))
            self.assertNotEqual(loaded.recognize(segments(trial('slice')['rows'])[0]).label,'slice')
            trainer.abort('recenter')
            paddle=types.SimpleNamespace(ready=True,left_handed=False)
            trainer.tick(0,paddle)
            self.assertTrue(trainer.activated)
            paddle.left_handed=True
            trainer.tick(1,paddle)
            self.assertFalse(trainer.activated)

    def test_guided_countdown_and_full_profile_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            trainer=MotionTraining(tmp)
            paddle=types.SimpleNamespace(ready=True,left_handed=False,
                    fusion=types.SimpleNamespace(bias=(0,0,0),q=(1,0,0,0)),
                    gestures=types.SimpleNamespace(reference=(1,0,0,0)))
            trainer.start(0,paddle)
            self.assertEqual(trainer.state,'countdown')
            trainer.tick(C.MOTION_COUNTDOWN_S,paddle)
            self.assertEqual(trainer.state,'recording')
            trainer.abort('cancel test capture')
            trainer.accept(False)
            trainer.records=[trial(label,variant=i) for label in LABELS
                             for i in range(trainer.target(label,'train'))]
            trainer.build()
            self.assertIsNotNone(trainer.profile)
            self.assertFalse(trainer.activate())
            trainer.records += [trial(label,'validation',i+3) for label in LABELS
                                for i in range(C.MOTION_VALID_COUNT)]
            trainer.validate()
            self.assertTrue(trainer.activate())
            paddle.left_handed=True
            trainer.tick(10,paddle)
            self.assertFalse(trainer.activated)
            self.assertIsNone(trainer.profile)

    def test_pose_blending_remains_orthonormal_at_half_turn(self):
        for weight in (0,.1,.5,.9,1):
            face,head=blend_pose(aim_vectors(0,0),aim_vectors(180,0),weight)
            self.assertAlmostEqual(norm(face),1)
            self.assertAlmostEqual(norm(head),1)
            self.assertAlmostEqual(dot(face,head),0)

    def test_live_orientation_and_contact_blend_share_visible_face(self):
        m=Match(8)
        m.live_pose=aim_vectors(35,25)
        m.update(0,0,[])
        self.assertEqual(m.display_pose,m.live_pose)
        self.assertEqual(m.hits,0)
        m.state,m.receiver,m.bounced='rally','player',1
        m.contact=(1,(0,-6,.9))
        m.ball=Ball((0,-6,.9),(0,-2,-.1))
        m.paddle_pos=[0,-6.05,.9]
        m._player_swing(Swing(.9,.3,500,stroke='forehand'),.9)
        m._animate_stroke(.9)
        for a,b in zip(m.display_pose[0],m.live_pose[0]):
            self.assertAlmostEqual(a,b)
        m._animate_stroke(1)
        m._resolve_contact(1)
        self.assertEqual(m.hits,1)
        center=paddle_face_center(m.paddle_pos,m.display_pose[1])
        surface=tuple(p+(C.BALL_R+C.PADDLE_DRAW_HALF_DEPTH)*n for p,n in zip(center,m.display_pose[0]))
        for a,b in zip(surface,m.ball.pos):
            self.assertAlmostEqual(a,b)
        m._animate_stroke(2)
        for a,b in zip(m.display_pose[0],m.live_pose[0]):
            self.assertAlmostEqual(a,b)
        m.cancel_motion()
        self.assertIsNone(m._pending_swing)
        self.assertEqual(m.display_pose,m.live_pose)


if __name__=='__main__':
    unittest.main()
