"""Game physics, contact events and a headless demo run (needs pygame)."""
import os
import random
import unittest

from desktop.shots import StrokeGrouper
from test_tracking import HEAD_UP_FACE_NET, detect, pose, swing_samples

try:
    import pygame  # noqa: F401
    from game import physics as ph
except ImportError:
    ph = None


@unittest.skipIf(ph is None, "pygame not installed")
class PhysicsTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(7)

    def test_every_feed_clears_the_net_and_is_reachable(self):
        for kind in ("normal", "lob", "short"):
            for _ in range(15):
                ball = ph.feed(kind, self.rng)
                self.assertTrue(ph.clears_net(ball))
                plan = ph.plan_strike(ball)
                self.assertIsNotNone(plan, kind)
                self.assertEqual(plan.overhead, kind == "lob")
                self.assertLess(plan.pos[1], ph.NET_Y)

    def test_well_timed_shots_mostly_land_in(self):
        for label, kind in (("Forehand drive", "normal"), ("Backhand topspin", "normal"),
                            ("Forehand slice", "normal"), ("Lob", "normal"), ("Dink", "short"), ("Smash", "lob")):
            results = []
            for _ in range(12):
                plan = ph.plan_strike(ph.feed(kind, self.rng))
                ball = ph.launch(plan.pos, label, 550, self.rng.uniform(-.04, .04), rng=self.rng)
                results.append(ph.judge_net_shot(ball)[0])
            self.assertGreaterEqual(results.count("IN"), 9, (label, results))
            self.assertNotIn("NET", results, label)

    def test_dink_lands_in_kitchen_and_lob_goes_deep(self):
        plan = ph.plan_strike(ph.feed("short", self.rng))
        verdict, landing = ph.judge_net_shot(ph.launch(plan.pos, "Dink", 400, 0, rng=self.rng))
        self.assertEqual(verdict, "IN")
        self.assertLess(landing[1], ph.NET_Y+ph.KITCHEN+.5)
        plan = ph.plan_strike(ph.feed("normal", self.rng))
        verdict, landing = ph.judge_net_shot(ph.launch(plan.pos, "Lob", 400, 0, rng=self.rng))
        self.assertGreater(landing[1], ph.COURT_L-2)

    def test_timing_aims_cross_court(self):
        start = (0., 1., .9)
        early = ph.judge_net_shot(ph.launch(start, "Forehand drive", 500, -.1, forehand=True))[1]
        late = ph.judge_net_shot(ph.launch(start, "Forehand drive", 500, .1, forehand=True))[1]
        self.assertLess(early[0], -.5)
        self.assertGreater(late[0], .5)
        backhand_early = ph.judge_net_shot(ph.launch(start, "Backhand drive", 500, -.1, forehand=False))[1]
        self.assertGreater(backhand_early[0], .5)
        self.assertEqual(ph.timing_label(.02), "PERFECT")
        self.assertEqual(ph.timing_label(-.2), "EARLY")

    def test_low_ball_hits_the_net(self):
        ball = ph.Ball([0., 1., .5], [0., 12., 0.])
        self.assertEqual(ph.judge_net_shot(ball)[0], "NET")

    def test_wall_shots_rebound_and_come_back(self):
        plan = ph.plan_strike(ph.wall_serve(self.rng), net=False, wall=True)
        self.assertIsNotNone(plan)
        ball = ph.launch(plan.pos, "Forehand drive", 500, 0, wall=True, rng=self.rng)
        while ball.wall_hit is None and ball.t < 4:
            ph.step(ball, net=False, wall=True)
        x, z, _ = ball.wall_hit
        self.assertGreater(z, ph.WALL_LINE)
        self.assertLess(ball.vel[1], 0)
        ball.wall_hit = None
        self.assertIsNotNone(ph.plan_strike(ball, net=False, wall=True))


class ContactTests(unittest.TestCase):
    def test_contact_fires_once_just_after_peak_before_swing_ends(self):
        from desktop.tracking import SwingDetector
        detector = SwingDetector()
        contacts, ends = [], []
        # Speed ramps up then down, like a real stroke.
        t = 0
        from desktop.model import Sample
        for i, dps in enumerate([0, 0, 200, 450, 700, 600, 400, 200, 60, 0, 0, 0, 0, 0, 0]):
            detector.update(Sample(t, (0, 0, 1), (0, 0, dps), 25), (1, 0, 0, 0), (0, 0, 0))
            c = detector.pop_contact()
            if c:
                contacts.append((i, c))
            if detector.last_swing and not ends:
                ends.append(i)
            t += 20
        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0][0], 6)  # 400 is the first speed below 85% of the 700 peak (595)
        self.assertAlmostEqual(contacts[0][1].peak_dps, 700)
        self.assertLess(contacts[0][0], ends[0])

    def test_stroke_grouper_keeps_fastest_of_backswing_stroke_recovery(self):
        _, events = detect(swing_samples(HEAD_UP_FACE_NET, (0, 1, 0), 300, .1))
        slow = events[0]
        _, events = detect(swing_samples(HEAD_UP_FACE_NET, (0, -1, 0), 800, .1))
        fast = events[0]
        grouper = StrokeGrouper()
        grouper.add(slow, 10.)
        grouper.add(fast, 10.4)
        grouper.add(slow, 10.9)
        self.assertIsNone(grouper.poll(11.5))
        self.assertIs(grouper.poll(12.0), fast)
        self.assertIsNone(grouper.poll(20.))


class TwoPeakContactTests(unittest.TestCase):
    def test_backswing_and_forward_swing_each_get_a_contact(self):
        from desktop.model import Sample
        from desktop.tracking import SwingDetector
        detector = SwingDetector()
        peaks = []
        # One continuous swing: backswing peak 300, dip, forward swing peak 470 (as logged Dec 2).
        for i, dps in enumerate([0, 0, 180, 300, 240, 120, 200, 380, 470, 360, 200, 60, 0, 0, 0, 0, 0, 0]):
            detector.update(Sample(i*20, (0, 0, 1), (0, 0, dps), 25), (1, 0, 0, 0), (0, 0, 0))
            contact = detector.pop_contact()
            if contact:
                peaks.append(round(contact.peak_dps))
        self.assertEqual(peaks, [300, 470])


@unittest.skipIf(ph is None, "pygame not installed")
class ContactResolutionTests(unittest.TestCase):
    def make_game(self):
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        import pygame
        from game.main import Game, W, H
        from game.paddle import KeyboardInput
        pygame.init()
        game = Game(pygame.display.set_mode((W, H)), KeyboardInput(), "net", seed=1)
        game.new_ball()
        self.assertEqual(game.phase, "incoming")
        return game

    def test_forward_swing_wins_over_held_backswing(self):
        from game.paddle import Contact
        game = self.make_game()
        t = game.strike_wall_time
        game.on_contact(Contact(t-.25, "Forehand drive", 300, "test"))
        self.assertEqual(game.phase, "incoming")       # held, not played
        game.on_contact(Contact(t-.02, "Forehand topspin", 520, "test"))
        self.assertEqual(game.phase, "flying")
        self.assertEqual(game.shot_speed, 520)

    def test_held_early_swing_is_played_if_nothing_better_comes(self):
        import time
        from game.paddle import Contact
        game = self.make_game()
        game.on_contact(Contact(game.strike_wall_time-.2, "Forehand drive", 400, "test"))
        game.strike_wall_time = time.monotonic()-.01
        game.update(1/60)
        self.assertEqual(game.phase, "flying")
        self.assertEqual(game.shot_speed, 400)

    def test_far_too_early_and_late_swings_say_so(self):
        import time
        from game.paddle import Contact
        game = self.make_game()
        game.on_contact(Contact(game.strike_wall_time-.8, "Forehand drive", 400, "test"))
        self.assertIn("EARLY by 800 ms", [f[0] for f in game.feedback])
        game.strike_wall_time = time.monotonic()-1
        game.update(1/60)
        self.assertEqual(game.phase, "result")
        game.on_contact(Contact(time.monotonic(), "Forehand drive", 400, "test"))
        self.assertTrue(any(f[0].startswith("LATE by") for f in game.feedback))

    def test_shot_is_picked_by_the_game_not_the_swing(self):
        game = self.make_game()
        game.plan.overhead = False
        game.feed_kind = "normal"
        self.assertEqual(game.auto_label(300), "Forehand drive" if game.forehand else "Backhand drive")
        self.assertIn("topspin", game.auto_label(1000))
        game.feed_kind = "short"
        self.assertEqual(game.auto_label(1000), "Dink")
        game.plan.overhead = True
        self.assertEqual(game.auto_label(300), "Smash")


@unittest.skipIf(ph is None, "pygame not installed")
class MatchTests(unittest.TestCase):
    def test_first_to_five_ends_the_match_and_a_swing_restarts(self):
        import time
        from game.paddle import Contact
        game = ContactResolutionTests.make_game(self)
        game.point(True, "POINT!")
        game.point(False, "OUT")
        self.assertEqual(game.match, [1, 1])
        self.assertEqual(game.phase, "result")
        for _ in range(4):
            game.point(True, "POINT!")
        self.assertEqual(game.match, [5, 1])
        self.assertEqual(game.phase, "over")
        game.update(1/60)
        game.draw()
        game.on_contact(Contact(time.monotonic(), "Swing", 500, "test"))
        self.assertEqual(game.phase, "over")       # too soon: no accidental restart
        game.over_at -= 2
        game.on_contact(Contact(time.monotonic(), "Swing", 500, "test"))
        self.assertEqual(game.match, [0, 0])
        self.assertNotEqual(game.phase, "over")

    def test_missing_the_ball_gives_the_machine_a_point(self):
        import time
        game = ContactResolutionTests.make_game(self)
        game.strike_wall_time = time.monotonic()-1
        game.update(1/60)
        self.assertEqual(game.match, [0, 1])


@unittest.skipIf(ph is None, "pygame not installed")
class HeadlessGameTests(unittest.TestCase):
    def test_demo_plays_both_modes_without_errors(self):
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        import pygame
        from game.main import Game, W, H
        from game.paddle import DemoBot
        pygame.init()
        screen = pygame.display.set_mode((W, H))
        import time
        for mode in ("net", "wall"):
            game = Game(screen, DemoBot(random.Random(2)), mode, seed=2)
            end = time.monotonic()+9
            while time.monotonic() < end:
                game.update(1/60)
                game.draw()
                time.sleep(1/120)
            self.assertGreater(game.shots, 0, mode)
            self.assertGreater(game.score, 0, mode)
        pygame.quit()


if __name__ == "__main__":
    unittest.main()
