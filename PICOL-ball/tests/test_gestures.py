"""Gesture and assisted stroke regression tests; parent: gesture controls plan."""
import math
import unittest
from desktop.paddle import Swing, paddle_face_center
from desktop.game.match import Match
from desktop.game.physics import Ball
from desktop.game.shots import player_shot, preview, shot_will_clear
from desktop import config as C


class GestureTests(unittest.TestCase):
    def test_every_stroke_contacts_visible_face_and_lands_on_preview(self):
        for stroke in C.STROKE_PROFILES:
            with self.subTest(stroke=stroke):
                match = Match(8)
                match.state, match.receiver, match.bounced = 'rally', 'player', 1
                match.contact = (1.0, (0,-6,0.9))
                match.ball = Ball((0,-6,0.9), (0,-2,-0.1))
                match.paddle_pos = [0,-6.05,0.9]
                match._player_swing(Swing(0.97,0.3,500,stroke=stroke),0.97)
                match._animate_stroke(0.98)
                self.assertNotEqual(match.display_pose, ((0,1,0),(0,0,1)))
                match._animate_stroke(1.0)
                match._resolve_contact(1.0)
                self.assertEqual(match.hits,1)
                face = paddle_face_center(match.paddle_pos, match.display_pose[1])
                surface = tuple(p+(C.BALL_R+C.PADDLE_DRAW_HALF_DEPTH)*n for p,n in zip(face,match.display_pose[0]))
                for p,b in zip(surface,match.ball.pos):
                    self.assertAlmostEqual(p,b)
                arc,target,inside,clear = preview(match.ball.pos,0,0,0.3,stroke=stroke)
                self.assertTrue(inside and clear)
                for p,t in zip(arc[-1][:2],target):
                    self.assertAlmostEqual(p,t)
                ball = match.ball
                for _ in range(1200):
                    events = ball.step(C.PHYSICS_DT)
                    if any(e[0]=='bounce' for e in events):
                        break
                else:
                    self.fail('No landing')
                self.assertAlmostEqual(ball.pos[0],target[0],delta=0.05)
                self.assertAlmostEqual(ball.pos[1],target[1],delta=0.05)

    def test_dink_serve_clears_kitchen_and_preview_agrees(self):
        p = (0,-6,0.9)
        vel,target,_ = player_shot(p,0,0,0,stroke='dink',serve=True)
        self.assertGreater(target[1], C.KITCHEN)
        self.assertTrue(shot_will_clear(p,vel))
        self.assertEqual(preview(p,0,0,0,stroke='dink',serve=True)[1],target)

    def test_low_smash_safe_and_dink_gentle(self):
        p = (0,-6,0.9)
        self.assertEqual(player_shot(p,0,0,0.5,stroke='smash'),player_shot(p,0,0,0.5,stroke='forehand'))
        v,_,_ = player_shot(p,0,0,0.05,stroke='dink')
        self.assertLess(math.hypot(*v[:2]),6)
        self.assertTrue(shot_will_clear(p,v))


if __name__ == '__main__':
    unittest.main()
