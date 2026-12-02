"""Shot classification checks on synthetic swings from a head-up, face-the-net ready pose."""
import math
import tempfile
import unittest
from pathlib import Path
from desktop.shots import PlayerFrame, ShotBook, classify_rules, describe, features
from test_tracking import HEAD_UP_FACE_NET, detect, pose, swing_samples

FRAME = PlayerFrame(HEAD_UP_FACE_NET)  # forward +x, right -y, up +z
RIGHT, LEFT = (0, -1, 0), (0, 1, 0)


def omega_for(head, velocity):
    """World rotation axis that moves the head along velocity."""
    return (head[1]*velocity[2]-head[2]*velocity[1],
            head[2]*velocity[0]-head[0]*velocity[2],
            head[0]*velocity[1]-head[1]*velocity[0])


def shot(head, face, velocity, dps=600, seconds=.1, swap=False):
    _, events = detect(swing_samples(pose(head, face), omega_for(head, velocity), dps, seconds))
    assert len(events) == 1, events
    return features(events[0], FRAME, swap)


class PlayerFrameTests(unittest.TestCase):
    def test_forward_is_where_the_face_points_at_ready(self):
        self.assertAlmostEqual(FRAME.forward[0], 1)
        self.assertAlmostEqual(FRAME.right[1], -1)
        for got, want in zip(FRAME.local((0, -1, 0)), (1, 0, 0)):
            self.assertAlmostEqual(got, want)

    def test_face_up_ready_pose_falls_back_to_head_direction(self):
        frame = PlayerFrame(pose((1, 0, 0), (0, 0, 1)))
        self.assertAlmostEqual(frame.forward[0], 1)


class RuleTests(unittest.TestCase):
    def check(self, f, label):
        self.assertEqual(classify_rules(f), label, f)

    def test_forehand_and_backhand_topspin(self):
        self.check(shot(RIGHT, (1, 0, 0), (1, 0, 1)), "Forehand topspin")
        self.check(shot(LEFT, (-1, 0, 0), (1, 0, 1)), "Backhand topspin")

    def test_drive(self):
        self.check(shot(RIGHT, (1, 0, 0), (1, 0, 0), 700), "Forehand drive")
        self.check(shot(LEFT, (-1, 0, 0), (1, 0, 0), 700), "Backhand drive")

    def test_slice_has_open_face_and_falling_path(self):
        f = shot(RIGHT, (1, 0, .6), (1, 0, -1))
        self.assertGreater(f["face_open"], 5)
        self.assertLess(f["path_up"], -15)
        self.check(f, "Forehand slice")

    def test_lob(self):
        self.check(shot(RIGHT, (1, 0, 1), (.5, 0, 1)), "Lob")

    def test_smash_starts_overhead_and_comes_down_fast(self):
        f = shot((0, 0, 1), (1, 0, 0), (1, 0, 0), 900)
        self.assertGreater(f["head_up_start"], 60)
        self.check(f, "Smash")

    def test_dink_is_soft(self):
        self.check(shot(RIGHT, (1, 0, 0), (1, 0, .2), 200, .2), "Dink")

    def test_swap_flips_forehand_and_backhand(self):
        self.check(shot(RIGHT, (1, 0, 0), (1, 0, 1), swap=True), "Backhand topspin")


class TrainingTests(unittest.TestCase):
    def test_trained_examples_override_rules_and_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"shots.json"
            book = ShotBook(path)
            self.assertFalse(book.trained)
            topspin = shot(RIGHT, (1, 0, 0), (1, 0, 1))
            drive = shot(RIGHT, (1, 0, 0), (1, 0, 0), 700)
            # Teach a personal mapping that differs from the rules.
            for _ in range(3):
                book.add("Lob", topspin)
                book.add("Dink", drive)
            reloaded = ShotBook(path)
            self.assertTrue(reloaded.trained)
            self.assertEqual(reloaded.counts(), {"Lob": 3, "Dink": 3})
            label, source, confidence = reloaded.classify(shot(RIGHT, (1, 0, 0), (1, 0, .9), 620))
            self.assertEqual((label, source), ("Lob", "trained"))
            self.assertGreater(confidence, .5)
            self.assertIn("LOB", describe(label, topspin, source, confidence))
            reloaded.clear()
            self.assertFalse(ShotBook(path).trained)

    def test_corrupt_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"shots.json"
            path.write_text("not json")
            self.assertEqual(ShotBook(path).examples, [])


if __name__ == "__main__":
    unittest.main()
