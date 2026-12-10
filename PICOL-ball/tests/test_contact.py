"""Regression checks for assisted contact, gentle shots, and consistent live aim."""
import math
import unittest
from unittest.mock import patch

from desktop import config as C
from desktop.game.match import Match
from desktop.game.physics import Ball
from desktop.game.shots import player_shot, preview
from desktop.paddle import PaddleModel, Swing, aim_vectors, power_from_peak, paddle_face_center, paddle_anchor
from desktop.sources import LivePaddle, SerialLink


class ContactTests(unittest.TestCase):
    def test_grip_pivot_is_fixed_and_face_sweeps_a_wider_arc(self):
        anchor = (0, -6, 0.9)
        lever = C.PADDLE_DRAW_HANDLE + C.PADDLE_DRAW_LENGTH / 2
        for yaw, loft in ((0, 0), (25, 35), (-20, -30)):
            _, head = aim_vectors(yaw, loft)
            face = paddle_face_center(anchor, head)
            grip = tuple(p - lever * h for p, h in zip(face, head))
            for actual, expected in zip(grip, (0, -6, 0.9 - lever)):
                self.assertAlmostEqual(actual, expected)
            for actual, expected in zip(paddle_anchor(face, head), anchor):
                self.assertAlmostEqual(actual, expected)
        self.assertGreater(math.dist(paddle_face_center(anchor, aim_vectors(0, 45)[1]), anchor), 0.25)

    def incoming(self):
        match = Match(seed=8)
        match.state = "rally"
        match.receiver = "player"
        match.hitter = "ai"
        match.bounced = 1
        match.contact = (1.0, (0, -6, 0.9))
        match.ball = Ball((0, -6, 0.9), (0, -2, -0.1))
        match.paddle_pos = [0, -6.05, 0.9]
        return match

    def test_early_swing_waits_for_contact_and_duplicate_hits_once(self):
        match = self.incoming()
        swing = Swing(0.9, 0.25, 500, yaw=0, loft=0)
        match._player_swing(swing, 0.9)
        match._resolve_contact(0.9)
        self.assertEqual(match.hits, 0)
        match._player_swing(swing, 0.95)
        match._resolve_contact(1.0)
        self.assertEqual(match.hits, 1)
        self.assertEqual(match.ball.pos, match.impact_position)
        normal = match.impact_pose[0]
        surface_ball = tuple(p + (C.BALL_R + C.PADDLE_DRAW_HALF_DEPTH) * n
                             for p, n in zip(match.paddle_pos, normal))
        self.assertEqual(surface_ball, match.ball.pos)
        before = match.paddle_pos.copy()
        match._move_players(C.PHYSICS_DT, 1.0)
        self.assertEqual(before, match.paddle_pos)
        match._player_swing(swing, 1.01)
        self.assertEqual(match.hits, 1)

    def test_unreachable_and_stale_swing_cannot_teleport_paddle(self):
        match = self.incoming()
        match.paddle_pos[0] = 3.0
        match._player_swing(Swing(1.0, 0.5, 600), 1.0)
        match._resolve_contact(1.0)
        self.assertEqual(match.hits, 0)
        self.assertEqual(match.paddle_pos[0], 3.0)
        match = self.incoming()
        match._player_swing(Swing(0.9, 0.5, 600), 1.6)
        self.assertIsNone(match._pending_swing)

    def test_stationary_serve_waits_and_any_fresh_swing_launches(self):
        match=Match(8)
        match.start(0)
        self.assertTrue(match.waiting_serve)
        original=match.ball.pos
        for i in range(1,601):
            match.update(i/60,1/60,[])
        self.assertEqual(match.ball.pos,original)
        self.assertEqual(match.hits,0)
        match.update(10,0,[Swing(9,.5,600,stroke='forehand')])   # stale event
        self.assertIsNone(match._pending_swing)
        match.live_pose=aim_vectors(80,45)
        match.update(10,0,[Swing(10,.5,600,'template',stroke='smash')])   # any swing serves
        self.assertEqual(match.stroke,'forehand')
        self.assertEqual(match.hits,0)
        match.update(10+C.SERVE_DROP_S+.01,0,[])
        self.assertEqual(match.hits,1)
        self.assertEqual(match.perfects, 0)
        self.assertFalse(match.waiting_serve)
        self.assertEqual(match.receiver,'ai')
        self.assertTrue(match.is_serve)
        self.assertEqual(match.ball.pos,(0, C.PLAYER_Y, C.CONTACT_Z))
        self.assertGreater(match.last_shot[0][1],C.KITCHEN)
        face=paddle_face_center(match.paddle_pos,match.display_pose[1])
        for actual,want in zip((p+(C.BALL_R+C.PADDLE_DRAW_HALF_DEPTH)*n for p,n in zip(face,match.display_pose[0])),match.ball.pos):
            self.assertAlmostEqual(actual,want)

    def test_backhand_serve_launches_once_with_backhand_profile(self):
        match=Match(8)
        match.start(0)
        swing=Swing(5,.4,500,'template',stroke='backhand')
        match.update(5,0,[swing,swing])
        self.assertEqual(match.stroke,'backhand')
        self.assertEqual(match.hits,0)
        match.update(5+C.SERVE_DROP_S+.01,0,[])
        self.assertEqual(match.hits,1)
        self.assertTrue(match.is_serve)
        self.assertGreater(match.last_shot[0][1],C.KITCHEN)
        match.update(5.2,0,[swing])
        self.assertEqual(match.hits,1)

    def test_serve_pause_drops_pending_hit_and_preserves_stationary_ball(self):
        match=Match(8)
        match.start(0)
        match.update(1,0,[Swing(1,.5,600,stroke='forehand')])
        original=match.ball.pos
        match.update(2,.02,[],ready=False)
        self.assertTrue(match.paused)
        self.assertIsNone(match._pending_swing)
        match.update(3,.02,[],ready=True)
        self.assertEqual(match.hits,0)
        self.assertEqual(match.ball.pos,original)
        self.assertTrue(match.waiting_serve)

    def test_early_gesture_queues_before_bounce_but_cannot_volley(self):
        match=self.incoming()
        match.bounced=0
        match._player_swing(Swing(.65,.4,500,stroke='forehand'),.75)
        self.assertEqual(len(match._swing_buffer),1)
        match._resolve_contact(1)        # OK-early: wait briefly for a better-timed swing
        self.assertIsNone(match._pending_swing)
        decided = match.ideal_time + C.SWING_DECISION_WAIT
        match._resolve_contact(decided)
        self.assertIsNotNone(match._pending_swing)
        self.assertEqual(match.hits,0)   # chosen, but no volley before the bounce
        match.bounced=1
        match._resolve_contact(decided + .01)
        self.assertEqual(match.hits,1)

    def test_delayed_late_gesture_has_time_to_finish_contact_blend(self):
        match=self.incoming()
        match.live_pose=aim_vectors(20,10)
        swing=Swing(1.25,.4,500,'template',stroke='backhand',decision_time=1.4)
        match._player_swing(swing,1.4)
        match._resolve_contact(1.4)
        self.assertIsNotNone(match._pending_swing)
        self.assertEqual(match.hits,0)
        match._animate_stroke(1.49)
        match._resolve_contact(1.49)
        self.assertEqual(match.hits,1)
        match._player_swing(swing,1.49)
        self.assertEqual(match.hits,1)
        expired=self.incoming()
        expired._player_swing(swing,1.4)
        expired._resolve_contact(1 + C.HIT_LATE + C.HIT_DECISION_GRACE + .01)
        self.assertEqual(expired.hits,0)

    def test_extra_early_and_late_gestures_are_accepted(self):
        for peak,arrival,contact in ((.4,.5,1.0),(1.45,1.58,1.7)):
            match=self.incoming()
            match.live_pose=aim_vectors(20,10)
            match._player_swing(Swing(peak,.4,500,stroke='forehand'),arrival)
            self.assertEqual(len(match._swing_buffer),1)
            contact=max(contact, match.ideal_time + C.SWING_DECISION_WAIT)
            match._animate_stroke(contact)
            match._resolve_contact(contact)
            self.assertEqual(match.hits,1)

    def test_slow_flight_keeps_target_and_adds_reaction_time(self):
        from desktop.game.shots import solve_launch, arc_points
        from desktop.game.physics import plan_contact
        start=(0,6,.9)
        target=(0,-4.5)
        with patch.object(C,'G',9.81):
            fast=solve_launch(start,target,2.4)
            fast_arc=arc_points(start,fast)
            fast_contact=plan_contact(Ball(start,fast),'player')
        slow=solve_launch(start,target,2.4)
        slow_arc=arc_points(start,slow)
        slow_contact=plan_contact(Ball(start,slow),'player')
        for a,b in zip(slow,fast):
            self.assertAlmostEqual(a,b*C.BALL_SPEED_SCALE)
        for p,q in zip(slow_arc,fast_arc):
            for a,b in zip(p,q):
                self.assertAlmostEqual(a,b)
        self.assertGreater(slow_contact[0],fast_contact[0]*1.35)
        # Prediction and actual slowed physics must agree at contact.
        ball=Ball(start,slow)
        for _ in range(round(slow_contact[0]/C.PHYSICS_DT)):
            ball.step(C.PHYSICS_DT)
        for a,b in zip(ball.pos,slow_contact[1]):
            self.assertAlmostEqual(a,b,delta=.03)

    def test_pause_preserves_ball_and_shifts_contact(self):
        match = self.incoming()
        match.user_paused = True
        match.update(1.1, 0.1, [Swing(1, 0.5, 600)])
        self.assertEqual(match.ball.pos, (0, -6, 0.9))
        self.assertAlmostEqual(match.contact[0], 1.1)
        self.assertEqual(match.hits, 0)

    def test_soft_returns_are_slow_and_power_increases_depth(self):
        contact = (0, C.PLAYER_Y, C.CONTACT_Z)
        soft, target, _ = player_shot(contact, 0, 0, power_from_peak(300))
        self.assertLess(math.hypot(*soft[:2]), 7.3)
        self.assertGreater((target[1] - contact[1]) / soft[1], 1.2)
        _, hard_target, _ = player_shot(contact, 0, 0, power_from_peak(900))
        self.assertGreater(hard_target[1], target[1])
        self.assertEqual(preview(contact, 0, 0, power_from_peak(300))[1], target)

    def test_live_aim_agrees_with_visible_face(self):
        with patch.object(SerialLink, "__init__", lambda *args: None):
            paddle = LivePaddle("synthetic")
        for yaw, loft in ((-15, 10), (15, -10)):
            paddle._display_pose = aim_vectors(yaw, loft)
            self.assertAlmostEqual(paddle.yaw, yaw - math.copysign(C.AIM_DEADZONE_DEG, yaw))
            self.assertAlmostEqual(paddle.loft, loft - math.copysign(C.AIM_DEADZONE_DEG, loft))


if __name__ == "__main__":
    unittest.main()


class ServeDropTests(unittest.TestCase):
    def test_drop_and_cancel_for_both_strokes(self):
        for label in ('forehand', 'backhand'):
            with self.subTest(label=label):
                match = Match(8)
                match.start(0)
                top = match.ball.pos[2]
                match.update(1, 0, [Swing(1,.5,600,stroke=label)])
                match.update(1+C.SERVE_DROP_S/2, 0, [])
                self.assertLess(match.ball.pos[2], top)
                self.assertGreater(match.ball.pos[2], C.CONTACT_Z)
                self.assertEqual(match.hits, 0)
                match.update(1+C.SERVE_DROP_S*.9, 0, [])
                self.assertEqual(match.hits, 0)
                match.cancel_motion()
                self.assertEqual(match.ball.pos[2], top)
                match.update(2, 0, [])
                self.assertEqual(match.hits, 0)
                match.update(3, 0, [Swing(3,.5,600,stroke=label)])
                match.update(3+C.SERVE_DROP_S+.001, 0, [])
                self.assertEqual(match.hits, 1)
                self.assertEqual(match.ball.pos[2], C.CONTACT_Z)


class OutBallTrackingTests(unittest.TestCase):
    def test_in_and_out_balls_move_paddle_but_out_balls_cannot_be_hit(self):
        from desktop.game.shots import solve_launch
        for x, y, outside in ((1.5,-5,False),(3.2,-5,True),(-3.2,-5,True),(1.5,-8,True)):
            with self.subTest(target=(x,y)):
                m = Match(8)
                m.state = 'rally'
                m.is_serve = False
                origin = (0,6,.9)
                m._launch('ai', origin, solve_launch(origin,(x,y),2.5), 0)
                self.assertEqual(m.contact is None, outside)
                m.update(.05,.05,[])
                self.assertGreater(m.paddle_pos[0]*x, 0)
                if not outside:
                    continue
                self.assertLessEqual(abs(m.tracking_target[0]), C.COURT_W/2)
                self.assertGreaterEqual(m.tracking_target[1], -abs(C.CONTACT_MAX_Y))
                for i in range(2,1000):
                    now = i*.01
                    m.update(now,.01,[Swing(now,.5,500,stroke='forehand')])
                    if m.state == 'point':
                        break
                self.assertEqual(m.score, {'player':1,'ai':0})
                self.assertEqual(m.hits, 0)
                self.assertIsNone(m.tracking_target)
                before = abs(m.paddle_pos[0])
                m.update(now+.01,.01,[])
                self.assertLess(abs(m.paddle_pos[0]), before)

class LateMovingBallTests(unittest.TestCase):
    def test_late_peak_and_recognition_delay_can_return_a_moving_ball(self):
        from desktop.game.shots import solve_launch
        m = Match(8)
        m.state = 'rally'
        m.is_serve = False
        origin = (0,6,.9)
        m._launch('ai', origin, solve_launch(origin,(1,-4.5),2.5), 0)
        ideal = m.contact[0]
        peak = ideal + .53
        sent = False
        for tick in range(1, 600):
            now = tick * .01
            swings = []
            if not sent and now >= peak + .13:
                swings = [Swing(peak,.5,500,stroke='backhand',decision_time=now)]
                sent = True
            m.update(now,.01,swings)
            if m.hits or m.state == 'point':
                break
        self.assertEqual(m.hits, 1)
        self.assertIn('SAVED!', m.feedback[0])   # beyond OK-late: a Rescue lob, not a miss


class TimingZoneTests(unittest.TestCase):
    """Desktop twin of the native zone table: timing grades the return instead of voiding it."""
    def play(self, offsets):
        from desktop.game.shots import solve_launch
        m = Match(8)
        m.state, m.is_serve = 'rally', False
        origin = (0, 6, .9)
        m._launch('ai', origin, solve_launch(origin, (0, -4.5), 2.5), 0)
        ideal = m.ideal_time
        pending = [Swing(ideal + offset, .3 + .2 * i, 400 + 200 * i, stroke=('backhand', 'forehand')[i])
                   for i, offset in enumerate(offsets) if offset is not None]
        for tick in range(1, 800):
            now = tick * .005
            ready = [s for s in pending if now >= s.time + .04]
            pending = [s for s in pending if s not in ready]
            m.update(now, .005, ready[:1])
            pending = ready[1:] + pending
            if m.hits or m.state == 'point':
                break
        return m

    def test_forward_swing_after_takeaway_is_chosen(self):
        m = self.play((-.3, 0))
        self.assertEqual(m.hits, 1)
        self.assertEqual(m.stroke, 'forehand')
        self.assertIn('PERFECT', m.feedback[0])

    def test_zones(self):
        for offset, text in ((.12, 'GOOD'), (-.3, 'EARLY'), (.3, 'LATE'), (-.7, 'SAVED!')):
            with self.subTest(offset=offset):
                m = self.play((None, offset))
                self.assertEqual(m.hits, 1)
                self.assertIn(text, m.feedback[0])

    def test_far_too_early_is_simply_a_miss(self):
        m = self.play((None, -1.2))
        self.assertEqual(m.hits, 0)
        self.assertEqual(m.feedback[0], 'MISSED')   # misses are not timing-graded
