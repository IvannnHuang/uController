"""Desktop paddle-contact audio and crowd reactions for the native and reference game loops."""
from array import array
import math
from pathlib import Path
import random

import pygame
from . import config as C

CROWD_VOLUME = .22


def crowd_clip(kind, rate, channels, seed=5):
    """Procedural crowd sound as signed 16-bit samples: 'cheer' is applause from many short
    claps; 'groan' is a soft falling 'aww' of detuned voices (plan M1-P2-venue-audience)."""
    rng = random.Random(seed)
    length = 1.5 if kind == "cheer" else 1.0
    count = int(rate * length)
    mix = [0.0] * count
    if kind == "cheer":
        for _ in range(170):
            start = int(rng.betavariate(1.6, 3.0) * (count - rate * .05))
            loud = rng.uniform(.25, 1.0)
            previous = 0.0
            for i in range(int(rate * .03)):
                noise = rng.uniform(-1, 1)
                mix[start + i] += loud * (noise - previous) * math.exp(-i / (rate * .006))
                previous = noise
    else:
        voices = [(rng.uniform(170, 260), rng.uniform(0, 6.28)) for _ in range(9)]
        for i in range(count):
            t = i / rate
            envelope = math.sin(math.pi * min(1.0, t / length)) ** 1.5
            for pitch, phase in voices:
                frequency = pitch * (1 - .25 * t / length)
                angle = 2 * math.pi * frequency * t + phase
                mix[i] += envelope * (math.sin(angle) + .4 * math.sin(2 * angle) + .2 * math.sin(3 * angle)) / 9
    peak = max(1e-9, max(abs(v) for v in mix))
    samples = array("h")
    for value in mix:
        samples.extend([int(30000 * value / peak)] * channels)
    return samples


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
        self.crowd_clips = {}
        self.crowd = True               # F4 turns the venue and its crowd off together
        mixer = pygame.mixer.get_init()
        if mixer:
            for name in (*C.MOTION_ACTIONS, "pickleball-hit"):
                self.clips[name] = pygame.mixer.Sound(assets / f"{name}.wav")
            rate, size, channels = mixer
            if abs(size) == 16:
                for kind in ("cheer", "groan"):
                    clip = pygame.mixer.Sound(buffer=crowd_clip(kind, rate, channels).tobytes())
                    clip.set_volume(CROWD_VOLUME)
                    self.crowd_clips[kind] = clip

    def update(self, old_state, old_rally, match, stroke=None):
        # The CPU serve starts a rally at zero. Each subsequent hit increments it.
        if self.clips and match.state == "rally" and (
            old_state != "rally" or match.rally > old_rally
        ):
            self.clips.get(stroke, self.clips["pickleball-hit"]).play()
        # The crowd reacts when a point is decided: applause for the near side, an 'aww' otherwise.
        if (self.crowd and self.crowd_clips and old_state == "rally" and match.state in ("point", "over")
                and match.feedback and match.feedback[1] in ("good", "bad")):
            self.crowd_clips["cheer" if match.feedback[1] == "good" else "groan"].play()
