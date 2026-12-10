"""Rally ramp checks; parent: M1-P2-rally-difficulty plan; next: physical play test."""
import math
import random
import unittest
from unittest.mock import patch
from desktop import config as C
from desktop.game.match import Match
from desktop.game.physics import Ball, plan_contact
from desktop.game.shots import player_shot, ai_shot, arc_points, preview, shot_will_clear


class DifficultyTests(unittest.TestCase):
    def test_endpoints_monotonic_and_caps(self):
        m=Match(8)
        previous=(0,0)
        for seconds in (-10,0,5,15,25,35,45,1000):
            m.rally_seconds=seconds
            current=(m.speed_scale,m.cpu_miss_chance)
            self.assertGreaterEqual(current[0],previous[0])
            self.assertGreaterEqual(current[1],previous[1])
            previous=current
        self.assertAlmostEqual(m.speed_scale,1.10)
        self.assertAlmostEqual(m.cpu_miss_chance,.50)
        m.rally_seconds=5
        self.assertAlmostEqual(m.speed_scale,.70)
        self.assertAlmostEqual(m.cpu_miss_chance,.05)
        m.rally_seconds=25
        self.assertAlmostEqual(m.speed_scale,.90)
        self.assertAlmostEqual(m.cpu_miss_chance,.275)

    def test_only_active_flight_counts_and_each_point_resets(self):
        m=Match(8)
        m.start(0)
        m.update(60,.05,[])
        self.assertEqual(m.rally_seconds,0)  # stationary serve
        m.rally_seconds=20
        m.update(61,.05,[],ready=False)
        self.assertEqual(m.rally_seconds,20)
        m.state='rally';m.waiting_serve=False
        m.ball=Ball((0,-4,2))
        m.contact=None
        m.user_paused=True
        m.update(62,.05,[])
        self.assertEqual(m.rally_seconds,20)
        m.user_paused=False
        m.update(63,.05,[])
        self.assertAlmostEqual(m.rally_seconds,20.05)
        m.state='point';m.timer=100
        m.update(64,.05,[])
        self.assertAlmostEqual(m.rally_seconds,20.05)
        m._new_point('player',65)
        self.assertEqual(m.rally_seconds,0)
        self.assertAlmostEqual(m.speed_scale,C.BALL_SPEED_SCALE)

    def test_each_stroke_keeps_arc_target_and_clearance_at_all_levels(self):
        for stroke in C.MOTION_ACTIONS:
            origin=(.3,-4 if stroke=='smash' else -6,.9)   # a smash from the back nets (deep_smash)
            baseline=None
            for seconds in (0,25,45):
                m=Match(8);m.rally_seconds=seconds
                g=m.shot_gravity
                velocity,target,apex=player_shot(origin,0,0,.5,stroke=stroke,gravity=g)
                arc=arc_points(origin,velocity,gravity=g)
                if baseline is None:
                    baseline=(velocity,target,arc)
                else:
                    ratio=m.speed_scale/C.BALL_SPEED_SCALE
                    for actual,original in zip(velocity,baseline[0]):
                        self.assertAlmostEqual(actual,original*ratio)
                    for a,b in zip(arc,baseline[2]):
                        for x,y in zip(a,b):self.assertAlmostEqual(x,y)
                predicted=preview(origin,0,0,.5,stroke=stroke,gravity=g)
                self.assertEqual(predicted[1],target)
                self.assertTrue(predicted[2] and predicted[3])
                self.assertTrue(shot_will_clear(origin,velocity,gravity=g))
                ball=Ball(origin,velocity,gravity=g)
                for _ in range(2000):
                    events=ball.step(C.PHYSICS_DT)
                    if any(e[0]=='bounce' for e in events):break
                else:self.fail('No landing')
                for actual,want in zip(ball.pos[:2],target):self.assertAlmostEqual(actual,want,delta=.06)

    def test_copy_and_prediction_keep_flight_gravity(self):
        for seconds in (0,25,45):
            m=Match(8);m.rally_seconds=seconds
            v,_,_=ai_shot((0,6,.9),random.Random(8),serve=True,gravity=m.shot_gravity)
            ball=Ball((0,6,.9),v,gravity=m.shot_gravity)
            self.assertEqual(ball.copy().gravity,ball.gravity)
            contact=plan_contact(ball,'player')
            self.assertIsNotNone(contact)
            for _ in range(round(contact[0]/C.PHYSICS_DT)):
                ball.step(C.PHYSICS_DT)
            for actual,want in zip(ball.pos,contact[1]):self.assertAlmostEqual(actual,want,delta=.03)

    def test_ramp_does_not_change_current_flight(self):
        m=Match(8)
        v,_,_=player_shot((0,-6,.9),0,0,.5,stroke='forehand',gravity=m.shot_gravity)
        m._launch('player',(0,-6,.9),v,0)
        ball=m.ball
        before=(ball.pos,ball.vel,ball.gravity)
        m.rally_seconds=45
        m.state='rally'
        m.update(0,0,[])
        self.assertIs(m.ball,ball)
        self.assertEqual((ball.pos,ball.vel,ball.gravity),before)
        self.assertAlmostEqual(m.flight_speed_scale,.70)
        self.assertGreater(m.shot_gravity,ball.gravity)
        g=m.shot_gravity
        v,_,_=player_shot((0,-6,.9),0,0,.5,stroke='forehand',gravity=g)
        m._launch('player',(0,-6,.9),v,1,gravity=g)
        self.assertAlmostEqual(m.flight_speed_scale,1.10)
        self.assertEqual(m.ball.gravity,g)

    def test_cpu_miss_draw_once_and_late_miss_scores_normally(self):
        m=Match(8)
        for seconds,expected in ((0,False),(45,True)):
            m.rally_seconds=seconds
            g=m.shot_gravity
            v,_,_=player_shot((0,-6,.9),0,0,.5,stroke='forehand',gravity=g)
            with patch.object(m.rng,'random',return_value=.25) as draw:
                m._launch('player',(0,-6,.9),v,0,gravity=g)
                self.assertIsNotNone(m.contact)
                self.assertEqual(m.ai_will_miss,expected)
                self.assertEqual(draw.call_count,1)
                m.state='rally'
                m.update(.01,.01,[])
                self.assertEqual(draw.call_count,1)
        for i in range(1,1500):
            m.update(i/120,1/120,[])
            if m.state=='point':break
        self.assertEqual(m.score['player'],1)
        self.assertEqual(m.score['ai'],0)

    def test_ai_return_uses_current_level_and_seeded_shot(self):
        def play():
            m=Match(8);m.rally_seconds=45
            m.state='rally';m.receiver='ai';m.bounced=1
            m.contact=(1,(0,4,.9));m.ai_pos=[0,4]
            m.ball=Ball((0,4,.9))
            m._ai_contact(1)
            return m
        a,b=play(),play()
        self.assertEqual(a.ball.vel,b.ball.vel)
        self.assertEqual(a.ball.gravity,a.shot_gravity)
        self.assertAlmostEqual(a.flight_speed_scale,1.10)
        self.assertEqual(a.receiver,'player')


if __name__=='__main__':unittest.main()
