"""Synthetic ball-spin checks. Parent: M1-P2 ball spin. Next: display play test."""
import math
import unittest

from desktop.ball_spin import GAP_S, HOLES, IDENTITY, MAX_RATE, Spin
from desktop.fusion import cross


class SpinTests(unittest.TestCase):
    def test_pattern(self):
        self.assertEqual(len(set(HOLES)),40)
        for hole in HOLES:
            self.assertAlmostEqual(math.hypot(*hole),1.)

    def flight(self, vx, vy, vz, hz=60):
        spin = Spin()
        for i in range(hz+1):
            t = i/hz
            spin.update((vx*t,vy*t,1+vz*t),.037,t)
        return spin

    def test_top_moves_forward_and_caps(self):
        spin = self.flight(0,36,0)
        self.assertAlmostEqual(spin.omega[1],0)
        self.assertGreater(cross(spin.omega,(0,0,1))[1],0)
        self.assertLessEqual(math.hypot(*spin.omega),MAX_RATE)

    def test_frame_rate(self):
        for a,b in zip(self.flight(2,9,1,60).orientation,self.flight(2,9,1,120).orientation):
            self.assertAlmostEqual(a,b,places=8)

    def test_mirrored_positions(self):
        x,y,z = self.flight(2,9,1).omega
        for actual,wanted in zip(self.flight(-2,-9,1).omega,(-x,-y,-z)):
            self.assertAlmostEqual(actual,wanted)

    def test_backspin_bounce_hit_and_gap(self):
        spin = self.flight(0,3,2)
        self.assertGreater(spin.omega[0],0)
        spin = Spin()
        for t,y,z in ((0,0,.10),(.01,.08,.045),(.02,.16,.09)):
            spin.update((0,y,z),.037,t)
        self.assertEqual(spin.mode,'roll')
        self.assertAlmostEqual(math.hypot(*spin.omega),MAX_RATE*math.tanh(8/.037/MAX_RATE))
        spin.update((0,.06,.11),.037,.03)
        self.assertEqual(spin.mode,'topspin')
        spin.update((0,0,1),.037,1+GAP_S)
        self.assertEqual(spin.orientation,IDENTITY)
