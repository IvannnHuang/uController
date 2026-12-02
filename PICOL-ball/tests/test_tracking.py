"""Analytical motion checks for the explicitly experimental position estimator."""
import math
import unittest
from desktop.model import Motion,Sample,gravity,rotate_vector
from desktop.tracking import G,PositionTracker

IDENTITY=(1.,0.,0.,0.)


def reading(ms,acceleration=(0,0,0),q=IDENTITY,bias=(0,0,-.16)):
    w,x,y,z=q
    body=rotate_vector((w,-x,-y,-z),tuple(v/G for v in acceleration))
    accel=tuple(a+g+b for a,g,b in zip(body,gravity(q),bias))
    return Sample(ms,accel,(0,0,0),25)


def arm(q=IDENTITY):
    tracker=PositionTracker();tracker.begin()
    for i in range(51):tracker.update(reading(i*20,q=q),q,(0,0,0))
    assert tracker.phase=='capturing'
    return tracker


class PositionTests(unittest.TestCase):
    def test_zeroing_tolerates_measured_rest_magnitude(self):
        tracker=arm()
        self.assertAlmostEqual(tracker.zero_bias_body[2],-.16)
        for i in range(1,151):tracker.update(reading(1000+i*20),IDENTITY,(0,0,0))
        self.assertEqual(tracker.phase,'complete')
        self.assertLess(max(map(abs,tracker.position)),1e-9)
        self.assertLessEqual(len(tracker.trail),300)

    def test_translation_sign_and_distance_all_axes(self):
        for axis in range(3):
            for sign in (-1,1):
                with self.subTest(axis=axis,sign=sign):
                    tracker=arm()
                    for i in range(1,151):
                        acceleration=[0,0,0]
                        acceleration[axis]=sign*(1 if i<=50 else -1 if i<=100 else 0)
                        tracker.update(reading(1000+i*20,acceleration),IDENTITY,(0,0,0))
                    self.assertAlmostEqual(tracker.position[axis],sign*1.,delta=.03)
                    for other in range(3):
                        if other!=axis:self.assertAlmostEqual(tracker.position[other],0,places=6)
                    self.assertEqual(tracker.phase,'complete')

    def test_gravity_rotation_does_not_create_a_path(self):
        tracker=arm()
        for i in range(1,151):
            angle=math.radians(50*math.sin(i*.04))
            q=(math.cos(angle/2),0,math.sin(angle/2),0)
            tracker.update(reading(1000+i*20,q=q),q,(0,0,0))
        self.assertLess(max(map(abs,tracker.position)),1e-9)

    def test_world_translation_with_tilted_sensor(self):
        angle=math.radians(45)
        q=(math.cos(angle/2),0,math.sin(angle/2),0)
        tracker=arm(q)
        for i in range(1,51):tracker.update(reading(1000+i*20,(1,0,0),q),q,(0,0,0))
        self.assertAlmostEqual(tracker.linear_world[0],1,places=6)
        self.assertAlmostEqual(tracker.position[0],.5,delta=.02)
        self.assertAlmostEqual(tracker.position[2],0,places=6)

    def test_translation_does_not_get_fused_into_tilt_during_capture(self):
        tracker=PositionTracker();tracker.begin()
        motion=Motion();motion.gravity_reference=.84
        for i in range(51):
            sample=reading(i*20)
            motion.update(sample,correct_tilt=tracker.phase!="capturing")
            tracker.update(sample,motion.q,motion.bias)
        for i in range(1,51):
            sample=reading(1000+i*20,(1,0,0))
            motion.update(sample,correct_tilt=tracker.phase!="capturing")
            tracker.update(sample,motion.q,motion.bias)
        self.assertAlmostEqual(motion.angles()[1],0,places=6)
        self.assertAlmostEqual(tracker.position[0],.5,delta=.02)

    def test_zero_acceleration_does_not_force_zero_velocity(self):
        tracker=arm()
        for i in range(1,26):tracker.update(reading(1000+i*20,(1,0,0)),IDENTITY,(0,0,0))
        position=tracker.position[0]
        for i in range(26,51):tracker.update(reading(1000+i*20),IDENTITY,(0,0,0))
        self.assertGreater(tracker.velocity[0],.45)
        self.assertGreater(tracker.position[0]-position,.20)

    def test_moving_baseline_does_not_start_capture(self):
        tracker=PositionTracker();tracker.begin()
        for i in range(100):
            sample=Sample(i*20,(.3 if i%2 else -.3,0,.84),(0,0,0),25)
            tracker.update(sample,IDENTITY,(0,0,0))
        self.assertEqual(tracker.phase,'arming')
        self.assertEqual(tracker.position,(0,0,0))

    def test_time_gap_and_saturation_pause_capture(self):
        for sample in (reading(1500),Sample(1020,(16,0,1),(0,0,0),25)):
            tracker=arm();tracker.update(sample,IDENTITY,(0,0,0))
            self.assertEqual(tracker.phase,'paused')
            self.assertEqual(tracker.position,(0,0,0))

    def test_configured_live_window_does_not_end_at_three_seconds(self):
        tracker=PositionTracker(duration=10);tracker.begin()
        for i in range(51):tracker.update(reading(i*20),IDENTITY,(0,0,0))
        for i in range(1,151):tracker.update(reading(1000+i*20),IDENTITY,(0,0,0))
        self.assertEqual(tracker.phase,"capturing")
        for i in range(151,501):tracker.update(reading(1000+i*20),IDENTITY,(0,0,0))
        self.assertEqual(tracker.phase,"complete")

    def test_capture_stops_and_reset_clears_path(self):
        tracker=arm()
        for i in range(1,151):tracker.update(reading(1000+i*20,(.5,0,0)),IDENTITY,(0,0,0))
        position=tracker.position
        tracker.update(reading(4020,(2,0,0)),IDENTITY,(0,0,0))
        self.assertEqual(tracker.position,position)
        tracker.reset()
        self.assertEqual(tracker.phase,'idle')
        self.assertEqual(tracker.position,(0,0,0))
        self.assertEqual(len(tracker.trail),0)


if __name__=='__main__':unittest.main()
