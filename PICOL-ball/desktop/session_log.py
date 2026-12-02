"""Automatic per-session CSV of every live sample, for offline drift analysis."""
import csv
import os
import time
from pathlib import Path

COLUMNS = ["t_ms", "ax_raw", "ay_raw", "az_raw", "ax", "ay", "az", "gx", "gy", "gz",
           "temp_c", "button", "bias_x", "bias_y", "bias_z", "gravity_ref",
           "qw", "qx", "qy", "qz", "vqw", "vqx", "vqy", "vqz",
           "state", "rest_s", "speed_dps", "lin_x", "lin_y", "lin_z",
           "calibrating", "accel_cal", "event"]


def session_folder():
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "PICOL-ball" / "sessions"


class SessionLog:
    def __init__(self, folder=None):
        folder = Path(folder or session_folder())
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / time.strftime("session-%Y%m%d-%H%M%S.csv")
        self.file = open(self.path, "w", newline="", encoding="utf-8", buffering=1)
        self.writer = csv.writer(self.file)
        self.writer.writerow(COLUMNS)
        self.pending = []

    def event(self, text):
        self.pending.append(text)

    def write(self, raw, sample, motion, tracker, accel_cal):
        self.writer.writerow([sample.t_ms, *raw.accel, *sample.accel, *sample.gyro,
                              sample.temp_c, int(sample.button), *motion.bias,
                              motion.gravity_reference, *motion.q, *motion.view_frame_quaternion(),
                              tracker.state, round(tracker.rest_time, 3), round(tracker.speed, 2),
                              *tracker.linear_world,
                              int(motion.calibrating), int(accel_cal), " | ".join(self.pending)])
        self.pending.clear()

    def close(self):
        try:
            self.file.close()
        except OSError:
            pass
