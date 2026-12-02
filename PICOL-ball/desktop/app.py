"""Tkinter dashboard. Run from the repository root: python -m desktop.app."""
import argparse
import csv
import dataclasses
import math
import queue
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

from .model import Motion, norm, rotate_vector, simulate
from .transport import SerialReader, find_pico_port, list_ports
from .scene import PaddleScene
from .tracking import HEAD, SwingDetector
from .shots import SHOTS, PlayerFrame, ShotBook, StrokeGrouper, describe, features
from .accel_cal import AccelCalibration, SixFaceCollector
from .session_log import SessionLog

BG = "#0b1220"
PANEL = "#131f30"
BORDER = "#26364d"
TEXT = "#e5edf6"
MUTED = "#91a5bf"
TEAL = "#49dfbf"
AXES = ("#49dfbf", "#68aaff", "#ffb76c")


class Dashboard:
    def __init__(self, root, port="COM3", live=False):
        self.root = root
        root.title("PICOL ball | IMU motion lab")
        root.geometry("1360x900")
        root.minsize(1100, 800)
        root.configure(bg=BG)
        self.reader = None
        self.record_file = None
        self.writer = None
        self.record_path = ""
        self.session = None
        self.book = ShotBook()
        self.accel_cal, self.accel_cal_text = self.load_accel_cal()
        self.mode = tk.StringVar(value="USB IMU" if live else "Simulation")
        self.port = tk.StringVar(value=port)
        self.still = tk.BooleanVar(value=False)
        self.train = tk.StringVar(value="Play")
        self.swap = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="SIMULATION")
        self.notice = tk.StringVar()
        self.info = tk.StringVar()
        self.detail = tk.StringVar()
        self.metrics = {key: tk.StringVar(value="--") for key in
                        ("accel", "gyro", "temp", "rate", "peak", "angles", "axes_a", "axes_g")}
        self._build()
        self.refresh_ports()
        self.reset_session()
        root.protocol("WM_DELETE_WINDOW", self.close)
        if live:
            self.connect()
        else:
            self.start_simulation()
        self.timer = root.after(20, self.tick)

    def label(self, parent, text=None, variable=None, size=11, color=TEXT, bold=False):
        return tk.Label(parent, text=text, textvariable=variable, bg=parent["bg"], fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"), anchor="w")

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", background=BORDER, foreground=TEXT, padding=(12, 8),
                        borderwidth=0, font=("Segoe UI", 10))
        style.map("TButton", background=[("active", "#35516a")])
        style.configure("TCombobox", fieldbackground=PANEL, background=BORDER, foreground=TEXT,
                        arrowcolor=TEXT, padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", PANEL)],
                  foreground=[("readonly", TEXT)], selectbackground=[("readonly", PANEL)],
                  selectforeground=[("readonly", TEXT)])
        self.root.option_add("*TCombobox*Listbox.background", PANEL)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(20, 12))
        self.label(header, "PICOL / MOTION LAB", size=23, bold=True).pack(side="left")
        self.badge = self.label(header, variable=self.status, size=11, color=TEAL, bold=True)
        self.badge.pack(side="right")
        self.label(self.root, "Pico 2 + MPU-6050  /  orientation, motion and sensor telemetry",
                   color=MUTED).pack(anchor="w", padx=24)
        controls = tk.Frame(self.root, bg=BG)
        controls.pack(fill="x", padx=24, pady=14)
        mode = ttk.Combobox(controls, textvariable=self.mode, values=("Simulation", "USB IMU"),
                            state="readonly", width=12)
        mode.pack(side="left", padx=(0, 8))
        mode.bind("<<ComboboxSelected>>", self.change_mode)
        self.ports = ttk.Combobox(controls, textvariable=self.port, width=10)
        self.ports.pack(side="left", padx=(0, 6))
        ttk.Button(controls, text="Refresh", command=self.refresh_ports).pack(side="left", padx=4)
        self.connect_button = ttk.Button(controls, text="Connect USB", command=self.connect)
        self.connect_button.pack(side="left", padx=4)
        ttk.Button(controls, text="Calibrate gyro", command=self.calibrate).pack(side="left", padx=(16, 4))
        ttk.Button(controls, text="Zero heading", command=self.zero_heading).pack(side="left", padx=4)
        self.record_button = ttk.Button(controls, text="Record CSV", command=self.toggle_recording)
        self.record_button.pack(side="right")
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=24)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=3)
        main.rowconfigure(1, weight=2)
        visual = self.panel(main)
        visual.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 12))
        title = tk.Frame(visual, bg=PANEL)
        title.pack(fill="x", padx=16, pady=(12, 0))
        self.label(title, "3D PADDLE / CONCEPT", size=11, bold=True).pack(side="left")
        self.neutral_button = ttk.Button(title, text="Set neutral", command=self.zero_pose)
        self.neutral_button.pack(side="right", padx=(8, 0))
        self.hold = tk.Checkbutton(title, text="Hold demo still", variable=self.still,
                                  bg=PANEL, fg=MUTED, activebackground=PANEL,
                                  activeforeground=TEXT, selectcolor=BG, font=("Segoe UI", 10))
        self.hold.pack(side="right")
        scene_controls = tk.Frame(visual, bg=PANEL)
        scene_controls.pack(fill="x", padx=12, pady=(5, 0))
        self.capture_button = ttk.Button(scene_controls, text="Ready (re-anchor)", command=self.ready)
        self.capture_button.pack(side="left", padx=3)
        self.stop_capture_button = ttk.Button(scene_controls, text="Accel calibration", command=self.toggle_accel_cal)
        self.stop_capture_button.pack(side="left", padx=3)
        ttk.Button(scene_controls, text="Reset scene", command=self.reset_scene).pack(side="left", padx=3)
        ttk.Button(scene_controls, text="Home view", command=lambda:self.paddle.home()).pack(side="left", padx=3)
        shot_controls = tk.Frame(visual, bg=PANEL)
        shot_controls.pack(fill="x", padx=12, pady=(5, 0))
        self.label(shot_controls, "Mode", size=10, color=MUTED).pack(side="left", padx=(3, 6))
        ttk.Combobox(shot_controls, textvariable=self.train, values=("Play",)+tuple("Train: "+s for s in SHOTS),
                     state="readonly", width=24).pack(side="left", padx=3)
        tk.Checkbutton(shot_controls, text="Swap forehand/backhand", variable=self.swap,
                       bg=PANEL, fg=MUTED, activebackground=PANEL, activeforeground=TEXT,
                       selectcolor=BG, font=("Segoe UI", 10)).pack(side="left", padx=8)
        ttk.Button(shot_controls, text="Clear training", command=self.clear_training).pack(side="left", padx=3)
        self.paddle = PaddleScene(visual, bg=PANEL, highlightthickness=0, height=260)
        self.paddle.pack(fill="both", expand=True, padx=12)
        self.label(visual, variable=self.metrics["angles"], size=13, color=TEAL).pack(padx=16, pady=(0, 8))
        self.label(visual, "Shots are read from rotation only: path, leading face, face angle and speed. No position tracking.",
                   size=9, color=MUTED).pack(padx=16, pady=(0, 12), anchor="w")
        stats = self.panel(main)
        stats.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        self.label(stats, "SENSOR TELEMETRY", bold=True).pack(anchor="w", padx=16, pady=(12, 10))
        for title_text, key in (("ACCELERATION  /  g, includes gravity", "accel"),
                                ("ANGULAR SPEED  /  deg/s, bias corrected", "gyro")):
            self.label(stats, title_text, size=9, color=MUTED).pack(anchor="w", padx=16)
            self.label(stats, variable=self.metrics[key], size=24, bold=True).pack(anchor="w", padx=16)
            axis_key = "axes_a" if key == "accel" else "axes_g"
            self.label(stats, variable=self.metrics[axis_key], size=10, color=TEAL).pack(anchor="w", padx=16, pady=(0, 8))
        row = tk.Frame(stats, bg=PANEL)
        row.pack(fill="x", padx=16, pady=(4, 8))
        for title_text, key in (("TEMPERATURE", "temp"), ("RECEIVED RATE", "rate")):
            cell = tk.Frame(row, bg=PANEL)
            cell.pack(side="left", expand=True, fill="x")
            self.label(cell, title_text, size=9, color=MUTED).pack(anchor="w")
            self.label(cell, variable=self.metrics[key], size=17).pack(anchor="w")
        self.label(stats, variable=self.metrics["peak"], size=10, color=MUTED).pack(anchor="w", padx=16, pady=(0, 12))
        self.accel_plot = self.chart_panel(main, 0, "ACCELERATION", "g / sensor axes / last 8 seconds")
        self.gyro_plot = self.chart_panel(main, 1, "ANGULAR VELOCITY", "deg/s / corrected / last 8 seconds")
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(side="bottom", before=main, fill="x", padx=24, pady=(0, 16))
        self.label(footer, variable=self.notice, color=TEAL).pack(anchor="w")
        self.label(footer, variable=self.info, size=10, color=MUTED).pack(anchor="w", pady=(3, 0))
        self.label(footer, variable=self.detail, size=9, color=MUTED).pack(anchor="w", pady=(3, 0))

    def panel(self, parent):
        return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)

    def chart_panel(self, parent, column, title, subtitle):
        panel = self.panel(parent)
        panel.grid(row=1, column=column, sticky="nsew", padx=(0, 10) if column == 0 else 0,
                   pady=(0, 12))
        self.label(panel, title, bold=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.label(panel, subtitle + "    X teal / Y blue / Z amber", size=9,
                   color=MUTED).pack(anchor="w", padx=16, pady=(2, 0))
        canvas = tk.Canvas(panel, bg=PANEL, highlightthickness=0, height=160)
        canvas.pack(fill="both", expand=True, padx=10, pady=8)
        return canvas

    def reset_session(self):
        self.motion = Motion()
        self.tracker = SwingDetector()
        self.player = PlayerFrame()
        self.strokes = StrokeGrouper()
        self.collector = None
        self.swing_text = ""
        self.swing_count = 0
        self.head_trail = deque(maxlen=40)
        self.history = deque(maxlen=500)
        self.arrivals = deque()
        self.latest = None
        self.total = 0
        self.invalid = 0
        self.peak_g = 0.
        self.peak_speed = 0.
        self.last_button = False
        self.last_arrival = None
        self.started = time.monotonic()
        self.device_notice = ""
        self.record_error = ""
        self.running = False
        self.demo_next = self.started
        self.demo_index = 0
        for variable in self.metrics.values():
            variable.set("--")

    def load_accel_cal(self):
        try:
            cal = AccelCalibration.load()
            return cal, "Accel calibration loaded (scale {:.3f} {:.3f} {:.3f}).".format(*cal.scale)
        except FileNotFoundError:
            return None, "No accel calibration yet: click Accel calibration."
        except (OSError, ValueError) as exc:
            return None, "Accel calibration file ignored: " + str(exc)

    def refresh_ports(self):
        self.ports["values"] = list_ports()

    def stop_source(self):
        self.collector = None
        if self.session:
            self.session.close()
            self.session = None
        if self.reader:
            self.reader.close()
            self.reader = None
        self.stop_recording()
        self.running = False

    def start_simulation(self):
        self.stop_source()
        self.reset_session()
        self.running = True
        self.mode.set("Simulation")
        self.connect_button.configure(text="Restart demo")
        self.status.set("SIMULATION / synthetic data")
        self.hold.configure(state="normal")

    def change_mode(self, event=None):
        if self.mode.get() == "Simulation":
            self.start_simulation()
        else:
            self.stop_source()
            self.reset_session()
            self.connect_button.configure(text="Connect USB")
            self.status.set("USB / disconnected")
            self.hold.configure(state="disabled")

    def connect(self):
        if self.mode.get() == "Simulation":
            self.start_simulation()
            return
        if self.reader:
            self.stop_source()
            self.reset_session()
            self.connect_button.configure(text="Connect USB")
            self.status.set("USB / disconnected")
            return
        if not self.port.get().strip():
            messagebox.showinfo("Choose a port", "Select or enter the Pico serial port first.")
            return
        self.reset_session()
        self.running = True
        self.reader = SerialReader(self.port.get().strip())
        self.connect_button.configure(text="Disconnect")
        self.hold.configure(state="disabled")
        self.status.set("USB / connecting...")

    def calibrate(self):
        if self.latest is None or not self.running or time.monotonic()-self.last_arrival > 2:
            self.device_notice = "Calibration needs a fresh data stream."
            return
        if self.mode.get() == "Simulation":
            self.still.set(True)
        self.reset_position()
        self.motion.calibrate()

    def zero_pose(self):
        if self.latest is None or not self.running or time.monotonic()-self.last_arrival > 2:
            self.device_notice = "Setting a neutral pose needs fresh sensor data."
            return
        if self.motion.calibrating:
            self.device_notice = "Wait for gyro calibration, then set the neutral pose."
            return
        self.device_notice = ""
        self.motion.set_neutral_pose()
        self.reset_position()

    def zero_heading(self):
        self.motion.reset_heading()
        self.reset_position()

    def reset_position(self):
        self.head_trail.clear()

    def clear_training(self):
        if messagebox.askyesno("Clear training", "Delete all {} trained example swings?".format(len(self.book.examples))):
            self.book.clear()
            self.device_notice = "Training cleared; using built-in rules."

    def reset_scene(self):
        """Reset pose/camera and clear the head trail."""
        self.reset_position()
        self.paddle.home()
        fresh = self.latest is not None and self.last_arrival is not None and time.monotonic()-self.last_arrival < 2
        if fresh and not self.motion.calibrating:
            self.motion.set_neutral_pose()
        if self.mode.get() == "Simulation":
            self.running = False
            self.status.set("SIMULATION / reset; Restart demo to play")
        self.device_notice = ""
        self.swing_text = ""

    def ready(self):
        """Per-serve re-anchor: 1 s still refreshes gyro bias, heading, neutral and home."""
        if self.latest is None or not self.running or time.monotonic()-self.last_arrival > 2:
            self.device_notice = "Ready needs a fresh data stream."
            return
        if self.mode.get() == "Simulation":
            self.still.set(True)
        self.collector = None
        self.device_notice = ""
        self.reset_position()
        self.swing_text = ""
        self.motion.calibrate(ready=True)
        self.log_event("ready")

    def toggle_accel_cal(self):
        if self.collector is not None:
            self.collector = None
            self.device_notice = "Accel calibration cancelled."
            return
        if self.mode.get() != "USB IMU" or self.latest is None or not self.running:
            self.device_notice = "Accel calibration needs the live Pico."
            return
        self.device_notice = ""
        self.collector = SixFaceCollector()
        self.log_event("accel_cal_start")

    def finish_accel_cal(self):
        cal = self.collector.result
        try:
            path = cal.save()
            self.accel_cal_text = "Accel calibration saved to " + str(path)
        except OSError as exc:
            self.accel_cal_text = "Accel calibration in use but not saved: " + str(exc)
        self.accel_cal = cal
        message = self.collector.message
        self.log_event("accel_cal_done offset={} scale={}".format(cal.offset, cal.scale))
        self.collector = None
        # Gravity reference and bias were learned from uncalibrated data: refresh them.
        self.motion.calibrated = False
        self.motion.gravity_reference = 1.0
        self.tracker.reset()
        self.device_notice = message + " Now click Ready."

    def accept(self, sample, now):
        raw = sample
        live = self.mode.get() == "USB IMU"
        if self.collector is not None:
            self.collector.update(raw.accel, raw.gyro)
            if self.collector.done:
                self.finish_accel_cal()
        if live and self.accel_cal is not None:
            sample = dataclasses.replace(sample, accel=self.accel_cal.apply(sample.accel))
        restarted = self.latest is not None and sample.t_ms <= self.latest.t_ms
        if restarted:
            self.reset_position()
            # Device restarted or packet time moved backwards: begin a fresh estimator.
            self.motion = Motion()
            self.history.clear()
            self.arrivals.clear()
            self.last_button = False
            self.device_notice = "Device clock restarted; orientation/calibration reset."
        if sample.button and not self.last_button:
            self.latest, self.last_arrival = sample, now
            self.ready()
        self.last_button = sample.button
        # Gravity tilt correction stays on (Motion gates it near 1 g) except mid-swing,
        # where swing acceleration would be mistaken for gravity. Keeping it on while
        # merely moving stops tilt error, and hence gravity leak, building after shakes.
        anchoring = self.motion.calibrating and self.motion.cal_ready
        self.motion.update(sample, correct_tilt=self.tracker.state != "swing")
        if anchoring and not self.motion.calibrating:
            # Ready finished: the net is where the front face points now.
            self.player = PlayerFrame(self.motion.q)
            self.log_event("player_frame forward={}".format(tuple(round(v, 3) for v in self.player.forward)))
        if not self.motion.calibrating and self.collector is None:
            swing = self.tracker.update(sample, self.motion.q, self.motion.bias, self.motion.gravity_reference)
            if swing is not None:
                self.strokes.add(swing, sample.t_ms/1000)
            stroke = self.strokes.poll(sample.t_ms/1000)
            if stroke is not None:
                self.on_swing(stroke)
            if self.tracker.rest_time > .5:
                self.motion.refine_bias(sample.gyro)
        self.head_trail.append(rotate_vector(self.motion.view_quaternion(), tuple(.18*v for v in HEAD)))
        self.latest = sample
        self.last_arrival = now
        self.arrivals.append(now)
        self.total += 1
        if not restarted:
            self.device_notice = ""
        if max(map(abs, sample.accel)) >= 15.9 or max(map(abs, sample.gyro)) >= 1990:
            self.device_notice = "Sensor near full scale: motion may be clipped."
        gyro = tuple(g-b for g, b in zip(sample.gyro, self.motion.bias))
        self.peak_g = max(self.peak_g, norm(sample.accel))
        self.peak_speed = max(self.peak_speed, norm(gyro))
        self.history.append((now, sample.accel, gyro))
        if live:
            try:
                if self.session is None:
                    self.session = SessionLog()
                self.session.write(raw, sample, self.motion, self.tracker, self.accel_cal is not None)
            except (OSError, ValueError) as exc:
                self.record_error = "Session log failed: " + str(exc)
                self.session = None
        if self.writer:
            try:
                self.writer.writerow([self.mode.get(), sample.t_ms, *raw.accel, *sample.gyro,
                                      sample.temp_c, int(sample.button), *self.motion.angles(),
                                      *self.motion.bias, *self.head_trail[-1],
                                      *self.tracker.linear_world,
                                      self.tracker.state, self.tracker.rest_time, *sample.accel,
                                      *self.motion.q, *self.motion.view_frame_quaternion()])
            except (OSError, ValueError) as exc:
                self.stop_recording()
                self.record_error = "Recording failed: " + str(exc)

    def tick(self):
        now = time.monotonic()
        if self.running and self.mode.get() == "Simulation":
            if now-self.demo_next > .2:
                self.demo_next = now
            for _ in range(10):
                if now < self.demo_next:
                    break
                self.accept(simulate(self.demo_index*.02, self.still.get()), self.demo_next)
                self.demo_index += 1
                self.demo_next += .02
        if self.reader:
            for _ in range(600):
                try:
                    kind, value = self.reader.events.get_nowait()
                except queue.Empty:
                    break
                if kind == "sample":
                    self.accept(value, now)
                    self.status.set("USB / LIVE")
                elif kind == "invalid":
                    self.invalid += 1
                elif kind == "error":
                    self.device_notice = value
                    self.running = False
                    self.status.set("USB / ERROR")
                elif kind == "device_error":
                    self.device_notice = value
                    self.status.set("USB / SENSOR ERROR")
                else:
                    self.device_notice = value if kind == "status" else "Port open. Waiting for IMU packets..."
        while self.arrivals and now-self.arrivals[0] > 2:
            self.arrivals.popleft()
        if self.running and self.mode.get() == "USB IMU":
            age = now-(self.last_arrival if self.last_arrival is not None else self.started)
            if age > 2:
                self.status.set("USB / NO IMU DATA")
                if not self.device_notice or self.device_notice.startswith("Port open"):
                    self.device_notice = "Run firmware/stream_imu.py on MicroPython; close Thonny before connecting."
        self.render(now)
        self.timer = self.root.after(33, self.tick)

    def render(self, now):
        fresh = self.last_arrival is not None and now-self.last_arrival < .5
        live = self.mode.get()=="USB IMU" and self.running and fresh
        self.capture_button.configure(state="normal" if self.running and fresh else "disabled",
                                      text="Hold still..." if self.motion.calibrating and self.motion.cal_ready
                                      else "Ready (re-anchor)")
        self.stop_capture_button.configure(state="normal" if live else "disabled",
                                           text="Cancel accel cal" if self.collector else "Accel calibration")
        sample = self.latest
        count = len(self.arrivals)
        rate = (count-1)/(self.arrivals[-1]-self.arrivals[0]) if count > 1 and self.arrivals[-1] > self.arrivals[0] else 0
        self.metrics["rate"].set("{:.0f} Hz".format(rate))
        if sample:
            gyro = tuple(g-b for g, b in zip(sample.gyro, self.motion.bias))
            self.metrics["accel"].set("{:.3f}".format(norm(sample.accel)))
            self.metrics["gyro"].set("{:.1f}".format(norm(gyro)))
            self.metrics["axes_a"].set("X {:+.3f}   Y {:+.3f}   Z {:+.3f}".format(*sample.accel))
            self.metrics["axes_g"].set("X {:+.1f}   Y {:+.1f}   Z {:+.1f}".format(*gyro))
            self.metrics["temp"].set("{:.1f} C".format(sample.temp_c))
            self.metrics["angles"].set("ROLL {:+.1f}    PITCH {:+.1f}    YAW {:+.1f} deg".format(*self.motion.angles()))
            self.metrics["peak"].set("Session peaks: {:.2f} g  /  {:.1f} deg/s".format(self.peak_g, self.peak_speed))
        self.notice.set(self.record_error or (self.collector.message if self.collector else "")
                        or self.device_notice or self.motion.message)
        age_text = "no packets" if self.last_arrival is None else "last packet {:.1f}s ago".format(max(0, now-self.last_arrival))
        source = "SYNTHETIC" if self.mode.get() == "Simulation" else self.port.get()
        self.info.set("{}  |  {:,} samples  |  {} ignored lines  |  {}  |  GP8 SDA / GP9 SCL / GP15 button".format(
            source, self.total, self.invalid, age_text))
        self.detail.set("Recording: " + self.record_path if self.writer else
                        (self.accel_cal_text if self.mode.get()=="USB IMU" else "Synthetic data needs no accel calibration.")
                        + "  Ready / GP15: face the net, hold still 1 s.")
        self.draw_paddle()
        self.draw_plot(self.accel_plot, 1, 1.2, now)
        self.draw_plot(self.gyro_plot, 2, 30, now)

    def draw_paddle(self):
        message = ("Waiting for IMU data" if not self.latest else
                   self.swing_text or "{} / press Ready facing the net, then swing".format(self.tracker.state.upper()))
        counts = self.book.counts()
        mode = self.train.get()
        if mode.startswith("Train: "):
            status = "TRAINING {}: swing it 5+ times ({} so far)".format(mode[7:].upper(), counts.get(mode[7:], 0))
        elif self.book.trained:
            status = "Classifier: your {} trained swings ({} shot types)".format(len(self.book.examples), len(counts))
        else:
            status = "Classifier: built-in rules (train 2+ shot types to personalise)"
        self.paddle.draw(self.motion.view_quaternion(), (0., 0., 0.), list(self.head_trail), message,
                         self.tracker.state == "swing", status)

    def draw_plot(self, canvas, index, minimum, now):
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        left, right, top, bottom = 44, width-12, 12, height-23
        if right <= left or bottom <= top:
            return
        rows = [row for row in self.history if now-row[0] <= 8]
        maximum = max([minimum] + [abs(v) for row in rows for v in row[index]]) * 1.12
        for fraction in (-1, -.5, 0, .5, 1):
            y = top + (1-fraction)*(bottom-top)/2
            canvas.create_line(left, y, right, y, fill=BORDER)
            canvas.create_text(left-5, y, text="{:.1f}".format(fraction*maximum),
                               anchor="e", fill=MUTED, font=("Segoe UI", 8))
        for seconds in (8, 6, 4, 2, 0):
            x = right - seconds*(right-left)/8
            canvas.create_text(x, bottom+13, text="-{}s".format(seconds) if seconds else "now",
                               fill=MUTED, font=("Segoe UI", 8))
        for axis, color in enumerate(AXES):
            points = []
            for row in rows:
                x = right-(now-row[0])*(right-left)/8
                y = top+(1-row[index][axis]/maximum)*(bottom-top)/2
                points.extend((x, y))
            if len(points) >= 4:
                canvas.create_line(*points, fill=color, width=2)

    def toggle_recording(self):
        if self.writer:
            self.stop_recording()
            return
        if not self.running or self.latest is None:
            messagebox.showinfo("No data", "Start a data stream before recording.")
            return
        filename = filedialog.asksaveasfilename(title="Record IMU samples", defaultextension=".csv",
                                               filetypes=[("CSV data", "*.csv")],
                                               initialfile="picol-imu.csv")
        if not filename:
            return
        try:
            self.record_file = open(filename, "w", newline="", encoding="utf-8", buffering=1)
            self.writer = csv.writer(self.record_file)
            self.writer.writerow(["source", "t_ms", "ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps",
                                  "temp_c", "button", "roll_deg", "pitch_deg", "yaw_deg",
                                  "bias_x_dps", "bias_y_dps", "bias_z_dps",
                                  "head_x_view_m", "head_y_view_m", "head_z_view_m",
                                  "linear_ax_ms2", "linear_ay_ms2", "linear_az_ms2",
                                  "swing_state", "rest_seconds", "cal_ax_g", "cal_ay_g", "cal_az_g",
                                  "sensor_qw", "sensor_qx", "sensor_qy", "sensor_qz",
                                  "view_frame_qw", "view_frame_qx", "view_frame_qy", "view_frame_qz"])
            self.record_path = filename
            self.record_error = ""
            self.record_button.configure(text="Stop recording")
        except OSError as exc:
            self.stop_recording()
            messagebox.showerror("Recording failed", str(exc))

    def stop_recording(self):
        self.writer = None
        if self.record_file:
            try:
                self.record_file.close()
            except OSError:
                pass
        self.record_file = None
        self.record_path = ""
        self.record_button.configure(text="Record CSV")

    def log_event(self, text):
        if self.session:
            self.session.event(text)

    def on_swing(self, swing):
        self.swing_count += 1
        f = features(swing, self.player, self.swap.get())
        mode = self.train.get()
        if mode.startswith("Train: "):
            label = mode[len("Train: "):]
            self.book.add(label, f)
            self.swing_text = "#{} TRAINED as {} ({} examples)  /  {:.0f} deg/s, path {:+.0f}, face {:+.0f}".format(
                self.swing_count, label.upper(), self.book.counts()[label], f["speed"], f["path_up"], f["face_open"])
        else:
            label, source, confidence = self.book.classify(f)
            self.swing_text = "#{} {}".format(self.swing_count, describe(label, f, source, confidence))
        self.log_event("swing " + self.swing_text + " | " + ", ".join(
            "{}={}".format(k, round(v, 1) if isinstance(v, float) else v) for k, v in f.items()))

    def close(self):
        self.root.after_cancel(self.timer)
        self.stop_source()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="PICOL ball IMU dashboard")
    parser.add_argument("--port", help="USB serial port (default: auto-detect the Pico)")
    parser.add_argument("--live", action="store_true", help="Connect to USB instead of starting simulation")
    args = parser.parse_args()
    root = tk.Tk()
    Dashboard(root, args.port or find_pico_port() or "COM3", args.live)
    root.mainloop()


if __name__ == "__main__":
    main()
