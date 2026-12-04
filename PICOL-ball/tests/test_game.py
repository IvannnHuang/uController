"""Game logic: ball physics, shot solver, match rules, headless autoplay."""
import unittest

from desktop import config as C
from desktop.app import AutoPlayer, parse_args
from desktop.game.match import Match
from desktop.game.physics import Ball, plan_contact
from desktop.game.shots import player_shot, shot_will_clear, solve_launch
from desktop.paddle import Swing
from desktop.sources import DemoPaddle


def fly(ball, seconds=5.0):
    """Step until the first bounce; return (bounce_xy, max_height, events)."""
    top = ball.pos[2]
    t = 0.0
    while t < seconds:
        events = ball.step(C.PHYSICS_DT)
        top = max(top, ball.pos[2])
        t += C.PHYSICS_DT
        for kind, a, b in events:
            return (kind, a, b), top
    return None, top


class DemoControlsTests(unittest.TestCase):
    def test_live_flag_overrides_demo_launcher(self):
        self.assertTrue(parse_args(["--demo", "--debug"]).demo)
        live = parse_args(["--demo", "--debug", "--live", "--port", "COM20"])
        self.assertFalse(live.demo)
        self.assertTrue(live.debug)
        self.assertEqual(live.port, "COM20")

    def test_roll_and_animated_swing_preserve_shot_aim(self):
        paddle = DemoPaddle()
        paddle.set_aim(0, 0, 90)
        self.assertAlmostEqual(paddle.head[0], 1)
        self.assertEqual(paddle.face_normal, paddle.normal)
        paddle.swing(0.0, 1.0)
        swings = paddle.poll(C.DEMO_SWING_S / 2)
        self.assertEqual(len(swings), 1)
        self.assertGreater(paddle.head[1], 0.5)
        self.assertLess(paddle.face_normal[0], -0.5)
        self.assertEqual((paddle.yaw, paddle.loft), (0, 0))
        self.assertEqual(paddle.poll(C.DEMO_SWING_S), [])
        self.assertAlmostEqual(paddle.head[0], 1)
        paddle.set_aim(20, 15, 45)
        paddle.swing(1.0, 0.6)
        paddle.recenter()
        self.assertEqual((paddle.yaw, paddle.loft, paddle.roll), (0, 0, 0))
        self.assertEqual(paddle.poll(1.1), [])
        self.assertEqual(paddle.head, (0, 0, 1))

    def test_deep_contacts_keep_projected_paddle_in_view(self):
        import pygame

        from desktop.render import Camera, Renderer

        renderer = Renderer.__new__(Renderer)
        renderer.cam = Camera(C.WIDTH, C.HEIGHT)
        view = pygame.Rect(C.PADDLE_VIEW_MARGIN, C.PADDLE_VIEW_TOP,
                           C.WIDTH - 2 * C.PADDLE_VIEW_MARGIN,
                           C.HEIGHT - C.PADDLE_VIEW_TOP - C.PADDLE_VIEW_BOTTOM)
        renderer.paddle_view = view
        paddle = DemoPaddle()
        for sign in (-1, 1):
            for roll in (0, 90, 180):
                with self.subTest(sign=sign, roll=roll):
                    paddle.set_aim(sign * C.AIM_YAW_LIMIT, -C.AIM_LOFT_LIMIT, roll)
                    position = (sign * C.COURT_W / 2, C.CONTACT_MAX_Y, 0.15)
                    raw, fitted = renderer._paddle_projection(position, paddle.face_normal, paddle.head)
                    self.assertLess(max(y for _, y, _ in raw), C.HEIGHT - 90)
                    for x, y in fitted:
                        self.assertLessEqual(view.left - 1e-6, x)
                        self.assertLessEqual(x, view.right + 1e-6)
                        self.assertLessEqual(view.top - 1e-6, y)
                        self.assertLessEqual(y, view.bottom + 1e-6)
                    self.assertAlmostEqual(raw[0][0] - raw[1][0], fitted[0][0] - fitted[1][0])
                    self.assertAlmostEqual(raw[0][1] - raw[1][1], fitted[0][1] - fitted[1][1])


class ShotTests(unittest.TestCase):
    CONTACT = (0.5, C.PLAYER_Y, C.CONTACT_Z)

    def test_solver_hits_target_and_apex(self):
        vel = solve_launch(self.CONTACT, (1.0, 4.0), 2.2)
        event, top = fly(Ball(self.CONTACT, vel))
        self.assertEqual(event[0], "bounce")
        self.assertAlmostEqual(event[1], 1.0, delta=0.05)
        self.assertAlmostEqual(event[2], 4.0, delta=0.05)
        self.assertAlmostEqual(top, 2.2, delta=0.02)

    def test_neutral_swing_clears_net_and_lands_in(self):
        for power in (0.0, 0.5, 1.0):
            vel, target, _ = player_shot(self.CONTACT, 0, 0, power)
            self.assertTrue(shot_will_clear(self.CONTACT, vel))
            self.assertLess(abs(target[0]), C.COURT_W / 2)
            self.assertTrue(C.KITCHEN < target[1] < C.HALF_L)

    def test_angle_mapping(self):
        _, right, _ = player_shot((0, C.PLAYER_Y, C.CONTACT_Z), C.AIM_SIDELINE_DEG, 0, 0.5)
        self.assertAlmostEqual(right[0], C.COURT_W / 2)
        _, left, _ = player_shot((0, C.PLAYER_Y, C.CONTACT_Z), -10, 0, 0.5)
        self.assertLess(left[0], 0)
        _, _, lob = player_shot(self.CONTACT, 0, 25, 0.5)
        _, _, flat = player_shot(self.CONTACT, 0, 0, 0.5)
        self.assertGreater(lob, flat + 1)

    def test_face_down_hits_the_net(self):
        vel, _, _ = player_shot(self.CONTACT, 0, -25, 0.0)   # soft and face down
        self.assertFalse(shot_will_clear(self.CONTACT, vel))
        event, _ = fly(Ball(self.CONTACT, vel))
        self.assertEqual(event[0], "net")


class PhysicsTests(unittest.TestCase):
    def test_plan_contact_after_bounce_on_receiver_side(self):
        start = (0, C.HALF_L - 0.5, 0.8)
        ball = Ball(start, solve_launch(start, (0.5, -4.5), 2.0))
        t, pos, bounce = plan_contact(ball, "player")
        self.assertAlmostEqual(bounce[1], -4.5, delta=0.05)
        self.assertLessEqual(pos[2], C.CONTACT_Z + 0.01)
        self.assertLess(pos[1], bounce[1])
        self.assertGreater(t, 1.0)

    def test_no_contact_for_out_ball(self):
        start = (0, C.HALF_L - 0.5, 0.8)
        ball = Ball(start, solve_launch(start, (4.0, -4.5), 2.0))
        self.assertIsNone(plan_contact(ball, "player"))


class MatchTests(unittest.TestCase):
    def run_until(self, match, condition, seconds=10.0, swings_at=None):
        now, dt = 0.0, 1 / 120
        while now < seconds and not condition():
            now += dt
            swings = swings_at(now) if swings_at else []
            match.update(now, dt, swings)
        return now

    def test_ai_serve_then_missed_ball_scores_for_ai(self):
        match = Match(seed=2)
        match._new_point("ai",0.0)
        self.run_until(match, lambda: match.state == "point")
        self.assertEqual(match.score, {"player": 0, "ai": 1})

    def test_timed_swing_returns_the_ball(self):
        match = Match(seed=2)
        match._new_point("ai",0.0)
        fired = []

        def swing(now):
            if match.contact and match.receiver == "player" and now >= match.contact[0] and not fired:
                fired.append(now)
                return [Swing(now, 0.5, 600)]
            return []
        self.run_until(match, lambda: match.hitter == "player", swings_at=swing)
        self.assertEqual(match.hits, 1)
        self.assertEqual(match.receiver, "ai")

    def test_no_hit_before_the_bounce(self):
        match = Match(seed=2)
        match._new_point("ai",0.0)
        self.run_until(match, lambda: match.state == "rally" and match.contact is not None)
        self.assertEqual(match.bounced, 0)
        self.assertFalse(match.window_open(match.contact[0]))
        match._player_swing(Swing(match.contact[0], 0.5, 600), match.contact[0])
        self.assertEqual(match.hits, 0)

    def test_pause_freezes_the_ball(self):
        match = Match(seed=2)
        match._new_point("ai",0.0)
        self.run_until(match, lambda: match.state == "rally")
        before = match.ball.pos
        match.update(5.0, 1 / 120, [], ready=False)
        self.assertEqual(match.ball.pos, before)
        self.assertTrue(match.paused)

    def test_autoplay_holds_rallies(self):
        match, paddle, auto = Match(seed=1), DemoPaddle(), AutoPlayer(seed=1)
        now, dt = 0.0, 1 / 120
        for _ in range(120 * 120):
            now += dt
            auto.step(match, paddle, now)
            match.set_aim(paddle.yaw, paddle.loft)
            match.update(now, dt, paddle.poll(now))
        self.assertGreater(match.hits, 20)
        self.assertGreaterEqual(match.best_rally, 5)


if __name__ == "__main__":
    unittest.main()
