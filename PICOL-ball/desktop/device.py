"""Display client for the Pico-owned game; parent: Pico processing plan.

Status: protocol v3 client; next: physical transport acceptance.
"""
import json
import copy
import math
import os
from concurrent.futures import Future
from pathlib import Path
from threading import Thread
import time
from types import SimpleNamespace

from . import config as C
from .device_schema import MATCH_FIELDS, compatible_config_ids


class State(SimpleNamespace):
    def window_open(self, now):
        return (self.state == 'rally' and self.receiver == 'player' and self.contact is not None
                and self.bounced >= 1 and self.contact[0] - C.HIT_EARLY <= now <= self.contact[0] + C.HIT_LATE)


def decode(line):
    def reject_constant(value):
        raise ValueError('Non-finite number')
    packet = json.loads(line, parse_constant=reject_constant)
    if not isinstance(packet, dict):
        raise ValueError('Expected an object')
    if packet.get('v') != 3 or packet.get('type') != 'state':
        raise ValueError('Expected a device state packet')
    if not isinstance(packet.get('session'), str) or not 1 <= len(packet['session']) <= 64 or type(packet.get('seq')) is not int or packet['seq'] < 0:
        raise ValueError('Invalid state identity')
    if not isinstance(packet.get('now'), (float, int)) or not math.isfinite(packet['now']):
        raise ValueError('Invalid clock')
    if not isinstance(packet.get('match'), list) or len(packet['match']) != len(MATCH_FIELDS):
        raise ValueError('Invalid match state')
    match = State(**dict(zip(MATCH_FIELDS, packet['match'])))
    if type(packet.get('ack')) is not int or type(packet.get('ready')) is not bool:
        raise ValueError('Invalid acknowledgement or readiness')
    for name in ('status', 'motion'):
        if not isinstance(packet.get(name), str) or len(packet[name]) > 256:
            raise ValueError('Invalid status text')
    if match.state not in ('ready', 'serve', 'serve_wait', 'rally', 'point', 'over'):
        raise ValueError('Invalid match stage')
    if match.receiver not in (None, 'player', 'ai') or match.server not in ('player', 'ai'):
        raise ValueError('Invalid player')
    def vector(value, count):
        if not isinstance(value, list) or len(value) != count or any(type(x) not in (int, float) or not math.isfinite(x) for x in value):
            raise ValueError('Invalid vector')
    vector(match.ai_pos, 2)
    vector(match.paddle_pos, 3)
    for pose in (packet.get('pose'), match.display_pose):
        if not isinstance(pose, list) or len(pose) != 2:
            raise ValueError('Invalid pose')
        for axis in pose:
            vector(axis, 3)
    if not isinstance(match.score, dict) or any(type(match.score.get(name)) is not int or match.score[name] < 0 for name in ('player', 'ai')):
        raise ValueError('Invalid score')
    if match.contact is not None:
        if not isinstance(match.contact, list) or len(match.contact) != 2:
            raise ValueError('Invalid contact')
        vector([match.contact[0]], 1)
        vector(match.contact[1], 3)
    for name in ('contact_flash', 'flight_speed_scale', 'last_power', 'rally_intensity', 'cpu_miss_chance', 'shot_gravity'):
        vector([getattr(match, name)], 1)
    for name in ('paused', 'user_paused', 'waiting_serve'):
        if type(getattr(match, name)) is not bool:
            raise ValueError('Invalid game flag')
    vector([packet.get('rate')], 1)
    if match.feedback is not None and (not isinstance(match.feedback, list) or len(match.feedback) != 3 or match.feedback[1] not in ('good', 'bad', 'warn')):
        raise ValueError('Invalid feedback')
    if match.ball is not None:
        if not isinstance(match.ball, dict):
            raise ValueError('Invalid ball')
        vector(match.ball.get('pos'), 3)
        vector(match.ball.get('vel'), 3)
        if not isinstance(match.ball.get('trail'), list) or len(match.ball['trail']) > 64:
            raise ValueError('Invalid trail')
        for point in match.ball['trail']:
            vector(point, 3)
        match.ball = SimpleNamespace(**match.ball)
    match.extra = _extra(packet.get('extra'), vector) if 'extra' in packet else None
    return packet, match


def _extra(extra, vector):
    """Optional 2v2 / two-ball state (plan M1-P2-doubles-two-balls); older firmware omits it."""
    if not isinstance(extra, dict) or extra.get('mode') not in ('solo', 'versus', 'team') or extra.get('balls') not in (1, 2):
        raise ValueError('Invalid extra state')
    for name in ('seat', 'cpu'):
        if not isinstance(extra.get(name), list) or len(extra[name]) != 2 or any(v not in (0, 1) for v in extra[name]):
            raise ValueError('Invalid extra slots')
    if not isinstance(extra.get('done'), list) or len(extra['done']) != 2 or any(type(v) is not bool for v in extra['done']):
        raise ValueError('Invalid extra flags')
    if extra.get('receiver2') not in (None, 'player', 'ai'):
        raise ValueError('Invalid extra receiver')
    vector(extra.get('paddle2'), 3)
    vector(extra.get('cpu2'), 2)
    vector([extra.get('flash2'), extra.get('scale2'), extra.get('bounced2')], 3)
    pose = extra.get('pose2')
    if not isinstance(pose, list) or len(pose) != 2:
        raise ValueError('Invalid extra pose')
    for axis in pose:
        vector(axis, 3)
    if extra.get('contact2') is not None:
        if not isinstance(extra['contact2'], list) or len(extra['contact2']) != 2:
            raise ValueError('Invalid extra contact')
        vector([extra['contact2'][0]], 1)
        vector(extra['contact2'][1], 3)
    ball = extra.get('ball2')
    if ball is not None:
        if not isinstance(ball, dict):
            raise ValueError('Invalid extra ball')
        vector(ball.get('pos'), 3)
        vector(ball.get('vel'), 3)
        ball = SimpleNamespace(pos=ball['pos'], vel=ball['vel'], trail=[])
    return SimpleNamespace(**{**extra, 'ball2': ball})


def interpolate(previous, current, fraction):
    """Interpolate display geometry between authoritative snapshots."""
    if previous is None or previous.state != current.state or previous.score != current.score or previous.bounced != current.bounced:
        return current
    from .paddle import blend_pose
    weight = max(0.0, min(1.0, fraction))
    def mix(a, b):
        return tuple(x + (y - x) * weight for x, y in zip(a, b))
    shown = copy.copy(current)
    shown.paddle_pos = mix(previous.paddle_pos, current.paddle_pos)
    shown.ai_pos = mix(previous.ai_pos, current.ai_pos)
    shown.display_pose = blend_pose(previous.display_pose, current.display_pose, weight)
    if previous.ball and current.ball:
        shown.ball = copy.copy(current.ball)
        shown.ball.pos = mix(previous.ball.pos, current.ball.pos)
    before, after = getattr(previous, 'extra', None), getattr(current, 'extra', None)
    if before is not None and after is not None:
        shown.extra = copy.copy(after)
        shown.extra.paddle2 = mix(before.paddle2, after.paddle2)
        shown.extra.cpu2 = mix(before.cpu2, after.cpu2)
        shown.extra.pose2 = blend_pose(before.pose2, after.pose2, weight)
        if before.ball2 and after.ball2 and before.bounced2 == after.bounced2:
            shown.extra.ball2 = copy.copy(after.ball2)
            shown.extra.ball2.pos = mix(before.ball2.pos, after.ball2.pos)
    return shown


def run(args):
    """Menu -> solo game; Esc in the game returns to the menu, as in the relayed modes."""
    while True:
        if not args.smoke and not args.train:
            from .duel import choose_mode
            if not choose_mode(args):
                return 0
        result = _run_display(args)
        while result == 'train':
            from .app import run as run_training
            training = copy.copy(args)
            training.device_game = False
            training.train = not args.recorded_database
            training.demo = False
            run_training(training)
            result = _run_display(args)
        if result != 'menu' or args.smoke:
            import pygame
            pygame.quit()
            return 0


def _run_display(args):
    if args.smoke:
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame
    import serial
    from .render import Renderer
    from .audio import HitSound, hit_stroke, recorded_stroke
    from .sources import find_pico_port

    from .duel import window
    screen = window(args)          # the menu's window: resizable, F11 fullscreen
    hit_sound = HitSound()
    renderer = Renderer(screen, fit_viewport=True)   # same court zoom as the 2-player and 2v2 views
    renderer.exit_hint = 'Esc menu'
    clock = pygame.time.Clock()
    link = None
    opening = None
    pending = b''
    session = None
    sequence = 0
    received_sequence = -1
    commands = []
    last_send = last_received = 0.0
    last_sent_sequence = -1
    training_sequence = None
    expected_configs = compatible_config_ids()
    previous_match = None
    previous_now = 0.0
    match = None
    now = 0.0
    debug = args.debug
    paddle = SimpleNamespace(label='PICO GAME', ready=False, game_ready=False,
                             left_handed=False, rate_dps=0, stats=None,
                             display_pose=((0, 1, 0), (0, 0, 1)), stroke='forehand',
                             status_line='Waiting for Pico game firmware', detection_status='')
    running = True
    result = 'quit'
    reconnect_at = 0.0
    frame = 0
    try:
        while running:
            host = time.perf_counter()
            for event in pygame.event.get():
                action = None
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running, result = False, 'menu'
                    elif event.key == pygame.K_F1:
                        debug = not debug
                    elif event.key == pygame.K_F3:
                        Renderer.show_figures = not Renderer.show_figures
                    elif event.key == pygame.K_F4:
                        Renderer.show_venue = hit_sound.crowd = not Renderer.show_venue
                    elif event.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    action = {pygame.K_RETURN: 'start', pygame.K_p: 'pause',
                              pygame.K_BACKSPACE: 'reset', pygame.K_r: 'recenter',
                              pygame.K_c: 'calibrate', pygame.K_t: 'raw'}.get(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and match:
                    action = renderer.action_at(event.pos, paddle, match)
                if action and session and len(commands) < 16:
                    sequence += 1
                    commands.append(dict(session=session, seq=sequence, action=action))
                    if action == 'raw':
                        training_sequence = sequence
            try:
                if opening is not None and opening.done():
                    attempt, opening = opening, None
                    link = attempt.result()
                if link is None and opening is None and host >= reconnect_at:
                    port = args.port or find_pico_port()
                    if port:
                        opening = Future()

                        def open_port(result, port_name):
                            try:
                                result.set_result(serial.Serial(port_name, 115200, timeout=0, write_timeout=0.05))
                            except (OSError, ValueError) as exc:
                                result.set_exception(exc)

                        Thread(target=open_port, args=(opening, port), daemon=True).start()
                        paddle.status_line = f'Opening {port} / reconnect the paddle if this persists'
                    reconnect_at = host + 1
                if link:
                    pending += link.read(min(link.in_waiting, C.DEVICE_LINE_LIMIT))
                    while b'\n' in pending:
                        line, pending = pending.split(b'\n', 1)
                        try:
                            packet, candidate = decode(line)
                        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                            continue
                        if packet.get('engine') == 'sdk' and packet.get('config') not in expected_configs:
                            raise ValueError('Pico settings differ from desktop; rebuild firmware')
                        if packet['session'] != session:
                            session = packet['session']
                            commands.clear()
                            sequence = max(0, packet['ack'])
                            received_sequence = -1
                            previous_match = None
                            match = None
                            training_sequence = None
                            sequence += 1
                            commands.append(dict(session=session, seq=sequence, action='raw' if args.train else 'play'))
                            # Ball count (plan M1-P2-doubles-two-balls); firmware without `extra`
                            # would never acknowledge the command.
                            if not args.train and 'extra' in packet:
                                sequence += 1
                                commands.append(dict(session=session, seq=sequence, action='mode',
                                                     data='0 {}'.format(getattr(args, 'balls', 1))))
                            if args.train:
                                training_sequence = sequence
                                args.train = False
                        if packet['seq'] <= received_sequence:
                            continue
                        received_sequence = packet['seq']
                        commands = [command for command in commands if command['seq'] > packet['ack']]
                        previous_match, previous_now = match, now
                        match, now = candidate, packet['now']
                        if previous_match is not None:
                            stroke = hit_stroke(match, (recorded_stroke(packet),))   # None: a CPU hit
                            hit_sound.update(previous_match.state, previous_match.rally, match, stroke)
                        paddle.ready = paddle.game_ready = packet['ready']
                        paddle.display_pose = packet['pose']
                        paddle.rate_dps = packet['rate']
                        paddle.status_line = packet['status']
                        paddle.detection_status = packet['motion']   # classifier style label (F1 only)
                        swing_stroke = recorded_stroke(packet)          # direction label of the latest swing
                        if swing_stroke in C.MOTION_ACTIONS:
                            paddle.stroke = swing_stroke
                        if packet.get('timing'):
                            timing = packet['timing']
                            paddle.stats = SimpleNamespace(sample_hz=round(timing['samples'] * 1000 / max(1, timing['elapsed_ms'])), missed=timing['missed'])
                        if training_sequence is not None and packet['ack'] >= training_sequence:
                            result = 'train'
                            running = False
                        last_received = host
                    if len(pending) > C.DEVICE_LINE_LIMIT:
                        raise ValueError('Oversized device packet')
                    if session:
                        if not commands and host - last_send >= C.DEVICE_HEARTBEAT_SEND_S:
                            sequence += 1
                            commands.append(dict(session=session, seq=sequence, action='heartbeat'))
                        if commands and (commands[0]['seq'] != last_sent_sequence or host - last_send >= C.DEVICE_HEARTBEAT_SEND_S):
                            payload = (json.dumps(commands[0]) + '\n').encode()
                            if link.write(payload) != len(payload):
                                raise OSError('Incomplete command write')
                            last_sent_sequence = commands[0]['seq']
                            last_send = host
            except (serial.SerialException, OSError, ValueError) as exc:
                if link:
                    link.close()
                link = None
                pending = b''
                session = None
                commands.clear()
                reconnect_at = host + 1
                paddle.status_line = str(exc)
            if host - last_received > C.DEVICE_HEARTBEAT_S:
                paddle.ready = paddle.game_ready = False
                if link is not None:
                    paddle.status_line = 'Device state unavailable / reconnect and recenter'
            screen = pygame.display.get_surface()
            if screen.get_size() != (renderer.w, renderer.h):   # resized, maximized or F11
                renderer = Renderer(screen, fit_viewport=True)
                renderer.exit_hint = 'Esc menu'
            if match:
                display_now = now + host - last_received - C.DEVICE_INTERPOLATION_S
                fraction = (display_now - previous_now) / max(.001, now - previous_now)
                renderer.draw(interpolate(previous_match, match, fraction), paddle, display_now, debug)
            else:
                screen.fill((15, 25, 35))
                renderer.text(paddle.status_line, (40, 100), renderer.font, (240, 240, 240))
            pygame.display.flip()
            frame += 1
            if args.smoke and frame >= args.smoke:
                if match is None:
                    raise RuntimeError('Device smoke received no valid game state')
                destination = Path(__file__).resolve().parents[1] / 'logs' / 'device-smoke.png'
                pygame.image.save(screen, str(destination))
                print('device smoke ok:', frame, 'frames, session', session)
                running = False
            clock.tick(C.FPS)
    finally:
        if opening is not None:
            def close_unused_port(attempt):
                if attempt.exception() is None:
                    attempt.result().close()

            opening.add_done_callback(close_unused_port)
        if link:
            link.close()
    return result
