"""Live recognition adapter; parent: motion.py; no template means no shot."""
from .motion import Segmenter, ready_row


class GestureDetector:
    def __init__(self):
        self.profile = None
        self.last_result = None
        self.reset()

    def reset(self):
        self.segmenter = Segmenter()
        self.reference = None
        self.last_result = None

    def row(self, t, gyro, accel, q):
        if self.reference is None:
            self.reference = q
        return ready_row(t,gyro,accel,q,self.reference)

    def update_row(self, row):
        rows = self.segmenter.update(row)
        if rows and self.profile:
            self.last_result = self.profile.recognize(rows)
            return self.last_result
        return None

    def update(self, t, gyro, accel, q):
        return self.update_row(self.row(t,gyro,accel,q))
