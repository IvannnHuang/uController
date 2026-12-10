"""Desktop paddle-contact audio for the native and reference game loops."""
from pathlib import Path

import pygame
from . import config as C


def recorded_stroke(packet):
    event = packet.get("event")
    if isinstance(event, list) and len(event) in (4, 5, 6):
        sequence, label = event[:2]
        if sequence and type(label) is int and 0 <= label < len(C.MOTION_ACTIONS):
            return C.MOTION_ACTIONS[label]
    return packet.get("motion")


class HitSound:
    def __init__(self):
        assets = Path(__file__).with_name("assets")
        self.clips = {}
        if pygame.mixer.get_init():
            for name in (*C.MOTION_ACTIONS, "pickleball-hit"):
                self.clips[name] = pygame.mixer.Sound(assets / f"{name}.wav")

    def update(self, old_state, old_rally, match, stroke=None):
        # The CPU serve starts a rally at zero. Each subsequent hit increments it.
        if self.clips and match.state == "rally" and (
            old_state != "rally" or match.rally > old_rally
        ):
            self.clips.get(stroke, self.clips["pickleball-hit"]).play()
