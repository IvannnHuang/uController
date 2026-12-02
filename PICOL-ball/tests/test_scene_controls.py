"""Opt-in Tk controls regression checks: set PICOL_TEST_GUI=1 to run."""
import math
import os
import time
import tkinter as tk
import unittest
from tkinter import ttk
from desktop.app import Dashboard
from desktop.model import Sample,tilt_quaternion


@unittest.skipUnless(os.environ.get("PICOL_TEST_GUI")=="1","GUI check is opt-in")
class SceneControlTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk();self.root.withdraw()
        self.errors=[]
        self.root.report_callback_exception=lambda *args:self.errors.append(args)
        self.app=Dashboard(self.root)

    def tearDown(self):
        self.app.close()
        self.assertFalse(self.errors,self.errors)

    def press_reset(self):
        buttons=[]
        def scan(widget):
            for child in widget.winfo_children():
                if isinstance(child,ttk.Button) and child.cget("text")=="Reset scene":buttons.append(child)
                scan(child)
        scan(self.root)
        self.assertEqual(len(buttons),1)
        buttons[0].invoke()

    def test_reset_scene_clears_capture_and_does_not_resume_on_new_packets(self):
        app=self.app;app.mode.set("USB IMU");app.change_mode();app.running=True
        app.motion.calibrated=True;app.motion.gravity_reference=.84
        angle=math.radians(30)
        accel=(-.84*math.sin(angle),0,.84*math.cos(angle))
        app.accept(Sample(0,accel,(0,0,0),25),time.monotonic())
        original_q=app.motion.q
        app.tracker.phase="capturing";app.tracker.position=(1.,2.,3.)
        app.tracker.velocity=(.3,.4,.5);app.tracker.elapsed=2.
        app.tracker.trail.append((1.,2.,3.))
        app.paddle.yaw=2.;app.paddle.distance=5.
        self.press_reset()
        self.assertEqual(app.tracker.phase,"idle")
        self.assertEqual(app.tracker.position,(0,0,0))
        self.assertEqual(app.tracker.velocity,(0,0,0))
        self.assertEqual(app.tracker.elapsed,0)
        self.assertFalse(app.tracker.trail)
        self.assertEqual(app.paddle.distance,1.25)
        self.assertEqual(app.motion.q,original_q)
        self.assertLess(max(map(abs,app.motion.angles())),1e-6)
        for i in range(1,101):
            app.accept(Sample(i*20,accel,(0,0,0),25),time.monotonic())
        self.assertEqual(app.tracker.phase,"idle")
        self.assertEqual(app.tracker.position,(0,0,0))
        self.assertFalse(app.tracker.trail)
        self.assertIn("SCENE RESET",app.tracker.message)

    def test_reset_scene_pauses_synthetic_movement(self):
        app=self.app
        app._demo_position=(.2,.1,.05);app.demo_trail.append(app._demo_position)
        self.press_reset()
        self.assertFalse(app.running)
        self.assertEqual(app.position_world(),(0,0,0))
        self.assertFalse(app.demo_trail)
        self.assertLess(max(map(abs,app.motion.angles())),1e-6)
        self.assertIn("Restart demo",app.status.get())


if __name__=="__main__":unittest.main()
