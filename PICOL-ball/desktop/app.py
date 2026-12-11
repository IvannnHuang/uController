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
    parser.add_argument("--device-game", action="store_true", help="display the game simulated by protocol v3 Pico firmware")
    parser.add_argument("--live", dest="demo", action="store_false", help="select the real paddle")
    parser.add_argument("--recorded-database", action="store_true", help="practice with the saved four-action recordings")
    parser.add_argument("--train", action="store_true", help="open guided motion recording (live paddle)")
    parser.add_argument("--edge-on", action="store_true", help="collect an edge-on ready pose dataset with --train")
    parser.add_argument("--training-dir", type=Path, metavar="DIR",
                        help="use an isolated Motion Lab dataset without bundled recordings")
    parser.add_argument("--port", help="serial port (default: find the Pico by USB id)")
    parser.add_argument("--port2", help="optional second Pico USB port for two players")
    parser.add_argument("--pc-swing", action="store_true", help="detect swings on the PC instead of the Pico")
    parser.add_argument("--autoplay", action="store_true", help="demo source swings by itself (for tests and attract mode)")
    parser.add_argument("--smoke", type=int, metavar="FRAMES", help="run headless for FRAMES frames, save a screenshot, exit")
    parser.add_argument("--fullscreen", action="store_true")
    parser.add_argument("--debug", action="store_true", help="show diagnostics at startup (F1 toggles)")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--team", action="store_true", help="2v2 against two CPUs (demo: an auto-swinging teammate)")
    parser.add_argument("--balls", type=int, choices=(1, 2), default=1, help="balls in play per point")
    args = parser.parse_args(argv)
    if args.edge_on and (not args.train or args.recorded_database or args.smoke):
        parser.error("--edge-on requires --train for fresh motion recording")
    return args


class AutoPlayer:
    """Swings at the ideal moment with random aim: proves the loop end to end without hardware."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.planned_for = None

    def step(self, match, paddle, now):
        if match.state in ("ready", "over"):
            match.start(now)
            return
        if match.waiting_serve:
            if match._pending_swing is None and match.ball_seat == 0:
                paddle.stroke = "forehand"
                paddle.swing(now, 0.4)
            return
        contacts = match.contacts_for(0) if match.state == "rally" else []
        if not contacts:
            return
        contact = contacts[0]
        if self.planned_for != contact:
            self.planned_for = contact
            paddle.stroke = self.rng.choice(("forehand", "backhand", "smash", "dink", "slice"))
            self.power = self.rng.uniform(0.2, 0.9)
            self.offset = self.rng.uniform(-0.06, 0.06)
        if now >= contact[0] + self.offset:
            paddle.swing(now, self.power)
            self.planned_for = None


class Teammate:
    """The demo's second near player in 2v2: swings at its own balls near the ideal moment."""

    def __init__(self, seed=None):
        self.rng = random.Random(None if seed is None else seed + 1)
        self.done = set()

    def swings(self, match, now):
        from .paddle import Swing
        if match.waiting_serve and match.ball_seat == 1 and match._pending_swing is None:
            return [Swing(now, .4, 500, stroke="forehand", decision_time=now, seat=1)]
        found = []
        for contact in match.contacts_for(1) if match.state == "rally" else []:
            key = (round(contact[0], 4), contact[1])
            if key not in self.done and now >= contact[0] + self.rng.uniform(-.06, .06):
                self.done = {key}
                found.append(Swing(now, self.rng.uniform(.3, .8), 600, stroke="forehand",
                                   decision_time=now, seat=1))
        return found


def run(args):
    if args.device_game:
        from .device import run as run_device
        return run_device(args)
    if args.train or args.recorded_database:
        args.demo = False
    if args.smoke:
        args.demo = True
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    from . import config as C
    from .game.match import Match
    from .audio import HitSound, hit_stroke
    from .render import Renderer
    from .sources import DemoPaddle, LivePaddle

    pygame.init()
    hit_sound = HitSound()
    flags = pygame.SCALED | (pygame.FULLSCREEN if args.fullscreen else 0)
    screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
    pygame.display.set_caption("PICOL-ball")
    renderer = Renderer(screen)
    paddle = DemoPaddle() if args.demo else LivePaddle(args.port, pc_swing=args.pc_swing, edge_on=args.edge_on)
    trainer = None
    training_open = not args.demo
    if not args.demo:
        from .training import MotionTraining
        if args.edge_on:
            folder = args.training_dir or ROOT / "logs" / "motion-training-edge-on"
            trainer = MotionTraining(folder, edge_on=True)
        elif args.training_dir is None:
            trainer = MotionTraining(ROOT / "logs" / "motion-training", seed_folder=ROOT / "data" / "motion-training")
        else:
            trainer = MotionTraining(args.training_dir)
        paddle.training = trainer
        if (args.recorded_database or not args.train) and trainer.use_database():
            training_open = args.train
    orientation_epoch = getattr(paddle, "orientation_epoch", 0)
    def new_match():
        fresh = Match(seed=args.seed)
        fresh.set_mode(args.team, args.balls)
        return fresh

    match = new_match()
    teammate = Teammate(args.seed) if args.team else None
    auto = AutoPlayer(args.seed) if (args.autoplay or args.smoke) and args.demo else None
    clock = pygame.time.Clock()
    debug = args.debug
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
            reset_match = False
            for event in pygame.event.get():
                if trainer and event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_t:
                        if training_open and trainer.state in ('countdown','recording','review'):
                            trainer.message = 'Finish or exclude this attempt before returning to the court.'
                        else:
                            training_open = not training_open
                            match.cancel_motion()
                        continue
                    if training_open and event.key not in (pygame.K_ESCAPE, pygame.K_c, pygame.K_r, pygame.K_h, pygame.K_F11):
                        busy = trainer.state in ('countdown','recording','review')
                        try:
                            if pygame.K_1 <= event.key <= pygame.K_4 and not busy:
                                trainer.label = C.MOTION_ACTIONS[event.key-pygame.K_1]
                            elif event.key == pygame.K_TAB and not busy:
                                trainer.split = 'validation' if trainer.split=='train' else 'train'
                            elif event.key == pygame.K_SPACE:
                                trainer.start(now,paddle)
                            elif event.key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                                trainer.accept(True)
                            elif event.key == pygame.K_x:
                                if trainer.state in ('countdown','recording'):
                                    trainer.abort('Attempt cancelled; original retained.')
                                trainer.accept(False)
                            elif event.key == pygame.K_b and not busy:
                                trainer.build()
                            elif event.key == pygame.K_v and not busy:
                                trainer.validate()
                            elif event.key == pygame.K_a and not busy:
                                trainer.activate()
                        except (OSError, ValueError) as exc:
                            trainer.message = 'Could not complete action: '+str(exc)
                            trainer.activated = False
                        continue
                if training_open and event.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEMOTION):
                    continue
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = renderer.action_at(event.pos, paddle, match)
                    if action:
                        shortcuts = {"start": pygame.K_RETURN, "pause": pygame.K_p,
                                     "calibrate": pygame.K_c, "recenter": pygame.K_r,
                                     "reset": pygame.K_BACKSPACE}
                        event = pygame.event.Event(pygame.KEYDOWN, key=shortcuts[action])
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_F1:
                        debug = not debug
                    elif event.key == pygame.K_F3:
                        Renderer.show_figures = not Renderer.show_figures
                    elif event.key == pygame.K_F4:
                        Renderer.show_venue = hit_sound.crowd = not Renderer.show_venue
                    elif event.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    elif event.key == pygame.K_p:
                        match.user_paused = not match.user_paused
                    elif event.key == pygame.K_h:
                        paddle.left_handed = not paddle.left_handed
                        paddle.recenter()
                    elif args.demo and pygame.K_1 <= event.key <= pygame.K_5:
                        paddle.stroke = ('forehand', 'backhand', 'smash', 'dink', 'slice')[event.key - pygame.K_1]
                    elif event.key == pygame.K_r:
                        paddle.recenter()
                    elif event.key == pygame.K_c:
                        paddle.calibrate()
                    elif event.key == pygame.K_BACKSPACE:
                        match = new_match()
                        if auto:
                            auto = AutoPlayer(args.seed)
                        reset_match = True
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        match.start(now)
                    elif event.key == pygame.K_F2 and hasattr(paddle, "start_recording"):
                        if paddle.recorder:
                            paddle.stop_recording()
                        else:
                            print("Recording to", paddle.start_recording(ROOT / "logs"))
                    elif event.key == pygame.K_SPACE and args.demo and not match.user_paused:
                        hard = pygame.key.get_mods() & pygame.KMOD_SHIFT
                        paddle.swing(now, 1.0 if hard else 0.55)
                elif event.type == pygame.MOUSEBUTTONDOWN and args.demo and event.button in (1, 3) and event.pos[1] < C.HEIGHT - 120 and not match.user_paused:
                    paddle.swing(now, 0.25 if event.button == 3 else 0.55)
            if auto and not reset_match and not match.user_paused:
                auto.step(match, paddle, now)
            if trainer:
                trainer.tick(now,paddle)
            if args.smoke or args.demo:
                swings = paddle.poll(now)
            else:                   # live swing times are host clock: shift them into game time
                host_now = time.perf_counter()
                swings = [replace(s, time=now - (host_now - s.time),
                                  decision_time=None if s.decision_time is None else now-(host_now-s.decision_time))
                          for s in paddle.poll(host_now)]
            if reset_match or match.user_paused or training_open:
                swings = []
            if swings and match.state in ("ready", "over") and paddle.ready:
                match.start(now)
            if teammate and not reset_match and not match.user_paused and not training_open:
                swings = swings + teammate.swings(match, now)
            if trainer:
                if paddle.ready:
                    match.live_pose = paddle.display_pose
                if orientation_epoch != paddle.orientation_epoch:
                    orientation_epoch = paddle.orientation_epoch
                    match.cancel_motion()
                    swings = []
            match.set_aim(0, 0)
            old_state, old_rally = match.state, match.rally
            match.update(now, dt, swings, ready=(paddle.game_ready and not training_open) if trainer else paddle.ready)
            strokes = (match.stroke, match.seat_view(1)["stroke"] if match.seats == 2 else None)
            hit_sound.update(old_state, old_rally, match, hit_stroke(match, strokes))
            if training_open:
                renderer.training_screen(trainer,paddle,now)
            else:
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
        if trainer and trainer.current is not None:
            trainer.abort("Application closed during capture; retry.")
        paddle.close()
        pygame.quit()
    return 0


def main(argv=None):
    return run(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
