"""Visual rotation inferred from successive ball positions in one court view.
Parent: M1-P2 ball-spin brief. Status: renderer only. Next: physical display check.
"""
import math
import time

from .fusion import quaternion_multiply

MAX_RATE = 4 * math.tau
GAP_S = .3
SOFT_SPEED = 6.0
IDENTITY = (1., 0., 0., 0.)


def _fibonacci_holes(count):
    holes = []
    for i in range(count):
        z = 1 - 2 * (i + .5) / count
        radius = math.sqrt(1 - z*z)
        angle = i * math.pi * (3 - math.sqrt(5))
        holes.append((radius * math.cos(angle), radius * math.sin(angle), z))
    return tuple(holes)


HOLES = _fibonacci_holes(40)


class Spin:
    def __init__(self):
        self.orientation = IDENTITY
        self.pos = None
        self.last_draw = self.last_move = 0.
        self.velocity = (0., 0., 0.)
        self.omega = (0., 0., 0.)
        self.mode = 'topspin'

    def update(self, position, radius, now=None):
        now = time.perf_counter() if now is None else now
        pos = tuple(position)
        dt = now - self.last_draw
        if self.pos is None or dt <= 0 or dt > GAP_S or math.dist(self.pos, pos) > 1 + 45*dt:
            self.__init__()
            self.pos = pos
            self.last_draw = self.last_move = now
            return self.orientation

        age = now - self.last_move
        if pos != self.pos:
            vx, vy, vz = ((a-b)/age for a,b in zip(pos,self.pos))
            speed = math.hypot(vx,vy)
            old_x, old_y, old_z = self.velocity
            if old_y*vy < 0 and abs(vy-old_y) > 2:
                self.mode = 'topspin'
            elif old_z < -.25 and vz > .25 and min(pos[2],self.pos[2]) < .25:
                self.mode = 'roll'
            if self.mode != 'roll':
                if speed >= SOFT_SPEED:
                    self.mode = 'topspin'
                elif vz > .2:
                    self.mode = 'backspin'
            factor = 1/radius if self.mode == 'roll' else (-.8 if self.mode == 'backspin' else 2.)
            raw = (-vy*factor, vx*factor, vx*.65)
            magnitude = math.hypot(*raw)
            scale = MAX_RATE*math.tanh(magnitude/MAX_RATE)/magnitude if magnitude else 0.
            self.omega = tuple(component*scale for component in raw)
            self.velocity = (vx,vy,vz)
            self.pos, self.last_move = pos, now
        elif age > .1:
            self.omega = self.velocity = (0., 0., 0.)
            self.mode = 'topspin'

        rate = math.hypot(*self.omega)
        if rate:
            half = .5*rate*dt
            factor = math.sin(half)/rate
            delta = (math.cos(half), *(component*factor for component in self.omega))
            self.orientation = quaternion_multiply(delta,self.orientation)
        self.last_draw = now
        return self.orientation
