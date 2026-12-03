"""PICOL-ball main loop.

  python -m desktop                 live paddle, Pico port found automatically
  python -m desktop --port COM4     live paddle on a fixed port
  python -m desktop --demo          mouse/keyboard instead of the paddle
  python -m desktop --demo --smoke 600 --autoplay   headless self-test (no window)
"""
import argparse
import os
import random
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="python -m desktop", description="PICOL-ball pickleball game")
    parser.add_argument("--demo", action="store_true", help="use mouse/keyboard instead of the paddle")
    parser.add_argument("--port", help="serial port (default: find the Pico by USB id)")
    parser.add_argument("--pc-swing", action="store_true", help="detect swings on the PC instead of the Pico")
    parser.add_argument("--autoplay", action="store_true", help="demo source swings by itself (for tests and attract mode)")
    parser.add_argument("--smoke", type=int, metavar="FRAMES", help="run headless for FRAMES frames, save a screenshot, exit")
    parser.add_argument("--fullscreen", action="store_true")
    parser.add_argument("--seed", type=int)
    return parser.parse_args(argv)


class AutoPlayer:
    """Swings at the ideal moment with random aim: proves the loop end to end without hardware."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.planned_for = None

    def step(self, match, paddle, now):
        if match.state in ("ready", "over"):
            match.start(now)
            return
        if match.receiver != "player" or match.contact is None or match.state != "rally":
            return
        if self.planned_for != match.contact:
            self.planned_for = match.contact
            paddle.set_aim(self.rng.uniform(-14, 14), self.rng.uniform(-4, 14))
            self.power = self.rng.uniform(0.2, 0.9)
            self.offset = self.rng.uniform(-0.06, 0.06)
        if now >= match.contact[0] + self.offset:
            paddle.swing(now, self.power)
            self.planned_for = None


def run(args):
    if args.smoke:
        args.demo = True
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    from . import config as C
    from .game.match import Match
    from .render import Renderer
    from .sources import DemoPaddle, LivePaddle

    pygame.init()
    flags = pygame.SCALED | (pygame.FULLSCREEN if args.fullscreen else 0)
    screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
    pygame.display.set_caption("PICOL-ball")
    renderer = Renderer(screen)
    paddle = DemoPaddle() if args.demo else LivePaddle(args.port, pc_swing=args.pc_swing)
    match = Match(seed=args.seed)
    auto = AutoPlayer(args.seed) if (args.autoplay or args.smoke) and args.demo else None
    clock = pygame.time.Clock()
    debug = False
    frame = 0
    sim_now = 0.0
    game_now = 0.0                  # advances by the clamped dt, so stalls never desync the hit window
    last = time.perf_counter()
    running = True
    try:
        while running:
            if args.smoke:
                dt = 1 / C.FPS
                sim_now += dt
                now = sim_now
            else:
                host = time.perf_counter()
                dt = min(0.05, host - last)
                last = host
                game_now += dt
                now = game_now
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_F1:
                        debug = not debug
                    elif event.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    elif event.key == pygame.K_r:
                        paddle.recenter()
                    elif event.key == pygame.K_c:
                        paddle.calibrate()
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        match.start(now)
                    elif event.key == pygame.K_F2 and hasattr(paddle, "start_recording"):
                        if paddle.recorder:
                            paddle.stop_recording()
                        else:
                            print("Recording to", paddle.start_recording(ROOT / "logs"))
                    elif event.key == pygame.K_SPACE and args.demo:
                        hard = pygame.key.get_mods() & pygame.KMOD_SHIFT
                        paddle.swing(now, 1.0 if hard else 0.55)
                elif event.type == pygame.MOUSEBUTTONDOWN and args.demo and event.button in (1, 3):
                    paddle.swing(now, 0.25 if event.button == 3 else 0.55)
            if args.demo and not auto:
                mx, my = pygame.mouse.get_pos()
                paddle.set_aim((mx / C.WIDTH - 0.5) * 2 * 35, (0.5 - my / C.HEIGHT) * 2 * 30)
            if auto:
                auto.step(match, paddle, now)
            if args.smoke or args.demo:
                swings = paddle.poll(now)
            else:                   # live swing times are host clock: shift them into game time
                host_now = time.perf_counter()
                swings = [replace(s, time=now - (host_now - s.time)) for s in paddle.poll(host_now)]
            if swings and match.state in ("ready", "over") and paddle.ready:
                match.start(now)
                swings = []
            match.set_aim(paddle.yaw, paddle.loft)
            match.update(now, dt, swings, ready=paddle.ready)
            renderer.draw(match, paddle, now, debug)
            pygame.display.flip()
            frame += 1
            if args.smoke:
                if frame >= args.smoke:
                    out = ROOT / "logs" / "smoke.png"
                    out.parent.mkdir(exist_ok=True)
                    pygame.image.save(screen, str(out))
                    print("smoke ok: frames={} score={} hits={} perfect={} best_rally={} screenshot={}".format(
                        frame, match.score, match.hits, match.perfects, match.best_rally, out))
                    running = False
            else:
                clock.tick(C.FPS)
    finally:
        paddle.close()
        pygame.quit()
    return 0


def main(argv=None):
    return run(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
