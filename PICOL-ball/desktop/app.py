"""Tkinter dashboard. Run from the repository root: python -m desktop.app."""
import argparse
import csv
import math
import queue
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, ttk

from .model import Motion, norm, rotate_vector, simulate
from .transport import SerialReader, list_ports
from .scene import PaddleScene
from .tracking import PositionTracker, demo_position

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
        self.mode = tk.StringVar(value="USB IMU" if live else "Simulation")
        self.port = tk.StringVar(value=port)
        self.still = tk.BooleanVar(value=False)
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
        self.capture_button = ttk.Button(scene_controls, text="IMU test (10s)", command=self.start_capture)
        self.capture_button.pack(side="left", padx=3)
        self.stop_capture_button = ttk.Button(scene_controls, text="Stop", command=self.stop_capture)
        self.stop_capture_button.pack(side="left", padx=3)
        ttk.Button(scene_controls, text="Reset scene", command=self.reset_scene).pack(side="left", padx=3)
        ttk.Button(scene_controls, text="Home view", command=lambda:self.paddle.home()).pack(side="left", padx=3)
        self.paddle = PaddleScene(visual, bg=PANEL, highlightthickness=0, height=260)
        self.paddle.pack(fill="both", expand=True, padx=12)
        self.label(visual, variable=self.metrics["angles"], size=13, color=TEAL).pack(padx=16, pady=(0, 8))
        self.label(visual, "Rotation is live. IMU displacement is unvalidated and drifts, even while stationary.",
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
        self.tracker = PositionTracker(duration=10)
        self.demo_trail = deque(maxlen=300)
        self._demo_position = (0., 0., 0.)
        self._demo_origin = (0., 0., 0.)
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

    def refresh_ports(self):
        self.ports["values"] = list_ports()

    def stop_source(self):
        if hasattr(self, "tracker"):
            self.tracker.interrupt("Source disconnected / capture stopped")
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
        self.tracker.message = "Gyro calibration / start tracking afterward"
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
        self.tracker.reset()
        self.demo_trail.clear()
        self._demo_origin = self._demo_position

    def reset_scene(self):
        """Stop integration and reset pose/camera without restarting any capture."""
        self.reset_position()
        self.paddle.home()
        fresh = self.latest is not None and self.last_arrival is not None and time.monotonic()-self.last_arrival < 2
        if fresh and not self.motion.calibrating:
            self.motion.set_neutral_pose()
        if self.mode.get() == "Simulation":
            self.running = False
            self.status.set("SIMULATION / reset; Restart demo to play")
        self.device_notice = ""
        self.tracker.message = "SCENE RESET / IMU test stopped; position is not measured"

    def start_capture(self):
        if (self.mode.get() != "USB IMU" or not self.running or self.latest is None
                or time.monotonic()-self.last_arrival > .5):
            return
        if not self.motion.calibrated or self.motion.calibrating:
            return
        self.tracker.begin()

    def stop_capture(self):
        self.tracker.stop()

    def accept(self, sample, now):
        restarted = self.latest is not None and sample.t_ms <= self.latest.t_ms
        gap = self.latest is not None and sample.t_ms-self.latest.t_ms > 250
        if gap:
            self.tracker.interrupt("Tracking interrupted: sensor time gap. Start again from rest.")
        if restarted:
            self.reset_position()
            self.tracker.message = "Device restarted. Start a new IMU test if desired."
            # Device restarted or packet time moved backwards: begin a fresh estimator.
            self.motion = Motion()
            self.history.clear()
            self.arrivals.clear()
            self.last_button = False
            self.device_notice = "Device clock restarted; orientation/calibration reset."
        if sample.button and not self.last_button:
            self.reset_position()
            self.motion.calibrate()
        self.last_button = sample.button
        # During short displacement captures, gyro propagation avoids treating
        # translational acceleration as a new gravity/tilt measurement.
        self.motion.update(sample, correct_tilt=self.tracker.phase != "capturing")
        if not self.motion.calibrating:
            self.tracker.update(sample, self.motion.q, self.motion.bias)
        if self.mode.get() == "Simulation":
            if not self.still.get():
                self._demo_position = demo_position(sample.t_ms/1000)
            if not self.demo_trail or self.demo_trail[-1] != self._demo_position:
                self.demo_trail.append(self._demo_position)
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
        if self.writer:
            try:
                self.writer.writerow([self.mode.get(), sample.t_ms, *sample.accel, *sample.gyro,
                                      sample.temp_c, int(sample.button), *self.motion.angles(),
                                      *self.motion.bias, *self.position_world(),
                                      *self.tracker.linear_world,
                                      "synthetic" if self.mode.get()=="Simulation" else self.tracker.phase,
                                      self.tracker.elapsed, *self.tracker.zero_bias_body,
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
                    self.tracker.interrupt("USB error / capture paused")
                    self.device_notice = value
                    self.running = False
                    self.status.set("USB / ERROR")
                elif kind == "device_error":
                    self.tracker.interrupt("Sensor error: " + str(value))
                    self.device_notice = value
                    self.status.set("USB / SENSOR ERROR")
                else:
                    self.device_notice = value if kind == "status" else "Port open. Waiting for IMU packets..."
        while self.arrivals and now-self.arrivals[0] > 2:
            self.arrivals.popleft()
        if self.running and self.mode.get() == "USB IMU":
            age = now-(self.last_arrival if self.last_arrival is not None else self.started)
            if age > 2:
                self.tracker.interrupt("No fresh data / capture paused")
                self.status.set("USB / NO IMU DATA")
                if not self.device_notice or self.device_notice.startswith("Port open"):
                    self.device_notice = "Run firmware/stream_imu.py on MicroPython; close Thonny before connecting."
        self.render(now)
        self.timer = self.root.after(33, self.tick)

    def render(self, now):
        fresh = self.last_arrival is not None and now-self.last_arrival < .5
        active = self.tracker.phase in ("arming", "capturing")
        can_capture = (self.mode.get()=="USB IMU" and self.running and fresh
                       and self.motion.calibrated and not self.motion.calibrating and not active)
        self.capture_button.configure(state="normal" if can_capture else "disabled")
        self.stop_capture_button.configure(state="normal" if active else "disabled")
        self.neutral_button.configure(state="disabled" if active else "normal")
        self.capture_button.configure(text="IMU test running" if self.tracker.phase=="capturing" else
                                      "Hold still..." if self.tracker.phase=="arming" else "IMU test (10s)")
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
        self.notice.set(self.record_error or self.device_notice or self.motion.message)
        age_text = "no packets" if self.last_arrival is None else "last packet {:.1f}s ago".format(max(0, now-self.last_arrival))
        source = "SYNTHETIC" if self.mode.get() == "Simulation" else self.port.get()
        self.info.set("{}  |  {:,} samples  |  {} ignored lines  |  {}  |  GP8 SDA / GP9 SCL / GP15 button".format(
            source, self.total, self.invalid, age_text))
        self.detail.set("Recording: " + self.record_path if self.writer else
                        "Sensor axes assume a fixed mount. Temperature is chip temperature. Press GP15 to calibrate while still.")
        self.draw_paddle()
        self.draw_plot(self.accel_plot, 1, 1.2, now)
        self.draw_plot(self.gyro_plot, 2, 30, now)

    def position_world(self):
        if self.mode.get() == "Simulation":
            return tuple(a-b for a,b in zip(self._demo_position,self._demo_origin))
        return self.tracker.position

    def draw_paddle(self):
        frame = self.motion.view_frame_quaternion()
        position = rotate_vector(frame, self.position_world())
        if self.mode.get() == "Simulation":
            trail = [rotate_vector(frame,tuple(a-b for a,b in zip(p,self._demo_origin))) for p in self.demo_trail]
            message = "SYNTHETIC POSITION / demonstration"
            experimental = False
        else:
            trail = [rotate_vector(frame,p) for p in self.tracker.trail]
            message = self.tracker.message if self.latest else "Waiting for IMU data"
            experimental = self.tracker.phase != "idle"
        if self.mode.get()=="Simulation":
            position_label="Synthetic position: X {:+.1f} Y {:+.1f} Z {:+.1f} cm".format(*(v*100 for v in position))
        elif self.tracker.phase=="idle":
            position_label="Position is not measured / live rotation only"
        else:
            position_label="IMU displacement estimate: X {:+.1f} Y {:+.1f} Z {:+.1f} cm".format(*(v*100 for v in position))
        self.paddle.draw(self.motion.view_quaternion(),position,trail,message,experimental,position_label)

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
                                  "px_world_m", "py_world_m", "pz_world_m",
                                  "linear_ax_ms2", "linear_ay_ms2", "linear_az_ms2",
                                  "position_phase", "capture_seconds", "zero_ax_g", "zero_ay_g", "zero_az_g",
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

    def close(self):
        self.root.after_cancel(self.timer)
        self.stop_source()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="PICOL ball IMU dashboard")
    parser.add_argument("--port", default="COM3", help="USB serial port (default: COM3)")
    parser.add_argument("--live", action="store_true", help="Connect to USB instead of starting simulation")
    args = parser.parse_args()
    root = tk.Tk()
    Dashboard(root, args.port, args.live)
    root.mainloop()


if __name__ == "__main__":
    main()
