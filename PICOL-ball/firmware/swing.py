"""Swing detector shared by the Pico firmware and the desktop fallback.

Plain Python that also runs on MicroPython: no dataclasses, no typing.
Input: elapsed time in ms and gyro rates in deg/s (bias is negligible next to
the thresholds). Output: one event per swing, emitted at the angular-rate peak.

State machine (all thresholds tunable, starting values from the M1 plan):
  IDLE   -> ACTIVE   rate above ARM_DPS for ARM_SAMPLES samples and above TRIGGER_DPS
  ACTIVE -> COOLDOWN rate fell below PEAK_DROP * peak, or MAX_MS since trigger
                     (emit event: peak time, peak rate, gyro vector at the peak)
  COOLDOWN -> IDLE   rate below REARM_DPS for REARM_MS and REFRACTORY_MS since the peak
A short re-arm lets a forward stroke follow a backswing; the desktop decides
which events are forward strokes.
"""

ARM_DPS = 150.0
ARM_SAMPLES = 3
TRIGGER_DPS = 250.0
PEAK_DROP = 0.8
MAX_MS = 150
REARM_DPS = 100.0
REARM_MS = 20
REFRACTORY_MS = 80

IDLE = 0
ACTIVE = 1
COOLDOWN = 2


class SwingDetector:
    def __init__(self):
        self.reset()

    def reset(self):
        self.state = IDLE
        self.above = 0
        self.start_ms = 0
        self.peak = 0.0
        self.peak_ms = 0
        self.peak_vec = (0.0, 0.0, 0.0)
        self.quiet_since = None
        self.count = 0

    def update(self, t_ms, gx, gy, gz):
        """Feed one sample; return (peak_ms, peak_dps, (gx, gy, gz)) or None."""
        rate = (gx * gx + gy * gy + gz * gz) ** 0.5
        if self.state == IDLE:
            self.above = self.above + 1 if rate >= ARM_DPS else 0
            if self.above >= ARM_SAMPLES and rate >= TRIGGER_DPS:
                self.state = ACTIVE
                self.start_ms = t_ms
                self.peak = rate
                self.peak_ms = t_ms
                self.peak_vec = (gx, gy, gz)
            return None
        if self.state == ACTIVE:
            if rate > self.peak:
                self.peak = rate
                self.peak_ms = t_ms
                self.peak_vec = (gx, gy, gz)
            if rate < PEAK_DROP * self.peak or t_ms - self.start_ms >= MAX_MS:
                self.state = COOLDOWN
                self.quiet_since = None
                self.count += 1
                return (self.peak_ms, self.peak, self.peak_vec)
            return None
        # COOLDOWN
        if rate < REARM_DPS:
            if self.quiet_since is None:
                self.quiet_since = t_ms
            if t_ms - self.quiet_since >= REARM_MS and t_ms - self.peak_ms >= REFRACTORY_MS:
                self.state = IDLE
                self.above = 0
        else:
            self.quiet_since = None
        return None
