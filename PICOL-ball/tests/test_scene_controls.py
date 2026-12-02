"""Opt-in Tk controls regression checks: set PICOL_TEST_GUI=1 to run."""
import math
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from desktop import app as app_module, session_log, shots
from desktop.app import Dashboard
from desktop.model import Sample, gravity
from test_tracking import pose, swing_samples


@unittest.skipUnless(os.environ.get("PICOL_TEST_GUI")=="1","GUI check is opt-in")
class SceneControlTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk();self.root.withdraw()
        self.errors=[]
        self.root.report_callback_exception=lambda *args:self.errors.append(args)
        # Keep session logs and trained shots out of the user's real folders.
        self.folder=tempfile.TemporaryDirectory()
        for name,factory in (("SessionLog",lambda:session_log.SessionLog(self.folder.name)),
                             ("ShotBook",lambda:shots.ShotBook(Path(self.folder.name)/"shots.json"))):
            self.addCleanup(setattr,app_module,name,getattr(app_module,name))
            setattr(app_module,name,factory)
        self.app=Dashboard(self.root)

    def tearDown(self):
        self.app.close()
        self.folder.cleanup()
        self.assertFalse(self.errors,self.errors)

    def press(self,text):
        buttons=[]
        def scan(widget):
            for child in widget.winfo_children():
                if isinstance(child,ttk.Button) and child.cget("text")==text:buttons.append(child)
                scan(child)
        scan(self.root)
        self.assertEqual(len(buttons),1)
        buttons[0].invoke()

    def live(self):
        app=self.app;app.mode.set("USB IMU");app.change_mode();app.running=True
        app.accel_cal=None
        return app

    def ready_then_swing(self,app):
        q=pose((0,0,1),(1,0,0))  # head up, face toward the net
        app.accept(Sample(0,gravity(q),(1,1,1),25),time.monotonic())
        app.accept(Sample(20,gravity(q),(1,1,1),25,button=True),time.monotonic())
        self.assertTrue(app.motion.calibrating and app.motion.cal_ready)
        for i in range(2,70):
            app.accept(Sample(i*20,gravity(q),(1,1,1),25),time.monotonic())
        self.assertIn("READY",app.motion.message)
        # Forehand topspin: head to the right, face to the net, head moves forward and up.
        start=pose((0,-1,0),(1,0,0))
        for sample,_ in swing_samples(start,(-1,0,1),600,.1,start_ms=2000,settle=70):
            gyro=tuple(g+1 for g in sample.gyro)
            app.accept(Sample(sample.t_ms,sample.accel,gyro,25),time.monotonic())

    def test_reset_scene_clears_trail_homes_camera_and_sets_neutral(self):
        app=self.live()
        angle=math.radians(30)
        accel=(-math.sin(angle),0,math.cos(angle))
        for i in range(5):
            app.accept(Sample(i*20,accel,(0,0,0),25),time.monotonic())
        self.assertTrue(app.head_trail)
        app.paddle.yaw=2.;app.paddle.distance=5.
        self.press("Reset scene")
        self.assertFalse(app.head_trail)
        self.assertEqual(app.paddle.distance,1.25)
        self.assertLess(max(map(abs,app.motion.angles())),1e-6)

    def test_reset_scene_pauses_simulation(self):
        self.press("Reset scene")
        self.assertFalse(self.app.running)
        self.assertIn("Restart demo",self.app.status.get())

    def test_ready_then_swing_is_classified(self):
        app=self.live()
        self.ready_then_swing(app)
        # Forward is horizontal and is where the face pointed at Ready (heading itself is arbitrary).
        self.assertAlmostEqual(app.player.forward[2],0)
        self.assertAlmostEqual(math.hypot(*app.player.forward),1)
        self.assertIn("FOREHAND TOPSPIN",app.swing_text)
        self.assertIn("rules",app.swing_text)
        app.render(time.monotonic())

    def test_training_mode_stores_example(self):
        app=self.live()
        app.train.set("Train: Lob")
        self.ready_then_swing(app)
        self.assertIn("TRAINED as LOB",app.swing_text)
        self.assertEqual(app.book.counts(),{"Lob":1})
        self.assertTrue((Path(self.folder.name)/"shots.json").exists())
        app.render(time.monotonic())


if __name__=="__main__":unittest.main()
