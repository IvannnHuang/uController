"""Local two-paddle USB relay: split screen (paddle against paddle) or one shared view (2v2 vs CPUs).
Parent: M1-P2 two-player plan and plan M1-P2-doubles-two-balls. Physical acceptance requires two
mounted paddles.
"""
import copy
import ctypes
import json
import sys
import warnings
import time
from collections import deque

import pygame
import serial
from serial.tools import list_ports

from . import config as C
from .audio import HitSound, as_played, hit_stroke, recorded_stroke
from .device import decode, interpolate
from .device_schema import compatible_config_ids
from .render import Renderer, TEXT, GREEN, AMBER, RED, BORDER, BALL, shot_result

def menu_background(size):
    backdrop = pygame.Surface(size)
    court = Renderer(backdrop)
    backdrop.blit(court.background, (0, 0))
    backdrop.blit(court.net_layer, (0, 0))
    # A foreground pickleball frames the controls on the right.
    w, h = size
    radius = max(1, round(min(w, h) * .075))
    cx, cy = round(w * .84), round(h * .72)
    pygame.draw.circle(backdrop, (131, 147, 49), (cx, cy), radius)
    pygame.draw.circle(backdrop, BALL, (cx-radius//12, cy-radius//12), max(1, radius*11//12))
    for x, y in ((-.48, -.43), (.22, -.62), (-.06, -.05),
                 (.60, .05), (-.52, .32), (.18, .60)):
        center = round(cx + x * radius), round(cy + y * radius)
        pygame.draw.circle(backdrop, (85, 99, 38), center, max(1, round(.15 * radius)))

    # Draw at a fixed design size so the grip bands and edge guard scale together.
    paddle = pygame.Surface((96, 176), pygame.SRCALPHA)
    pygame.draw.rect(paddle, (178, 151, 107), (38, 100, 20, 73), border_radius=5)
    for y in range(126, 166, 8):
        pygame.draw.line(paddle, (89, 65, 49), (39, y + 5), (56, y), 3)
    face = [(20, 3), (75, 3), (92, 17), (92, 84), (80, 100),
            (56, 119), (40, 119), (15, 100), (4, 84), (4, 18)]
    pygame.draw.polygon(paddle, (67, 164, 158), face)
    pygame.draw.polygon(paddle, (151, 221, 207), face, 4)
    pygame.draw.polygon(paddle, (28, 92, 105), [(8, 72), (88, 31), (88, 46), (8, 87)])
    scale = min(w, h) / 800
    paddle = pygame.transform.rotozoom(paddle, -32, scale)
    backdrop.blit(paddle, (round(.04 * w), round(.04 * h)))
    return backdrop


MODES = ('1   Player vs CPU', '2   Two players', '3   2v2 vs CPUs')


def menu(screen, balls=1):
    """Returns (choice, balls): choice 1 solo, 2 paddle against paddle, 3 2v2; 0 quits.
    B toggles one or two balls for every mode; F11 toggles fullscreen."""
    font = pygame.font.SysFont('segoeui', 32)
    title = pygame.font.SysFont('segoeui', 44, bold=True).render('PICOL-ball', True, TEXT)
    clock = pygame.time.Clock()
    backdrop = None
    while True:
        width, height = screen.get_size()
        buttons = []
        if backdrop is None or backdrop.get_size() != (width, height):
            backdrop = menu_background((width, height))
        screen.blit(backdrop, (0, 0))
        screen.blit(title, title.get_rect(midtop=(width//2, round(height * .065))))
        for i, label in enumerate(MODES + ('B   Balls: {}'.format(balls),)):
            rect = pygame.Rect(0, 0, min(380, width-16), 56)
            rect.center = (width//2, round(height*.4)+i*68)
            buttons.append(rect)
            pygame.draw.rect(screen, BORDER, rect, border_radius=8)
            text = font.render(label, True, TEXT if i < len(MODES) else GREEN)
            screen.blit(text, text.get_rect(center=rect.center))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return 0, balls
            if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            keys = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_b: 4}
            choice = keys.get(e.key) if e.type == pygame.KEYDOWN else None
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                choice = next((i+1 for i, rect in enumerate(buttons) if rect.collidepoint(e.pos)), None)
            if choice == 4:
                balls = 3 - balls
            elif choice:
                return choice, balls
        clock.tick(30)


class Endpoint:
    def __init__(self, role, mode=None):
        self.role = role
        self.mode = mode    # host only: "<team 0|1> <balls 1|2>" for the mode command
        self.identity = self.port = self.link = None
        self.previous_session = None
        self.expected_configs = compatible_config_ids()
        self.clear()

    def clear(self):
        self.peer_stroke = None
        self.done_before = [False, False]   # balls already dead at the previous packet (two balls)
        self.buffer = b''
        self.packet = self.match = self.previous_match = None
        self.results = {}   # player -> (stroke or None, grade or 'MISS'); hits and misses only
        self.feedback_key = None
        self.previous_time = 0
        self.session = None
        self.sequence = 0
        self.commands = deque()
        self.sent = self.received = 0
        self.offset = None
        self.status = 'Connect paddle by USB'

    def close(self):
        if self.link:
            self.link.close()
        self.link = None
        self.clear()

    def queue(self, action, **fields):
        if self.session and len(self.commands) < 16:
            self.sequence += 1
            self.commands.append(dict(session=self.session, seq=self.sequence, action=action, **fields))

    def receive(self, now, hit_sound=None):
        self.buffer += self.link.read(min(self.link.in_waiting, C.DEVICE_LINE_LIMIT))
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            try:
                packet, match = decode(line)
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            # The first 2v2 image (config 50d986af) reports a linked 2v2 host as "solo".
            if packet.get('role') == 'solo' and (packet.get('extra') or {}).get('mode') == 'team':
                packet['role'] = 'host'
            if packet.get('duel') != 1 or packet.get('config') not in self.expected_configs:
                self.status = 'Install matching two-player firmware'
                self.packet = None
                return
            if self.session != packet['session']:
                self.session = packet['session']
                self.commands.clear()
                self.sequence = max(0, packet['ack'])
                self.offset = None
                resume = self.previous_session == self.session and packet.get('role') == self.role
                self.queue('hold' if resume else self.role)
                # Firmware without 2v2 has no `extra` and would never acknowledge a mode command.
                if self.role == 'host' and self.mode and not resume and 'extra' in packet:
                    self.queue('mode', data=self.mode)
                self.previous_session = self.session
            if self.packet and self.packet['session'] == self.session and packet['seq'] <= self.packet['seq']:
                continue
            while self.commands and self.commands[0]['seq'] <= packet['ack']:
                self.commands.popleft()
                self.sent = 0
            # Smallest arrival offset rejects serial scheduling delays.
            offset = now - packet['now']
            self.offset = offset if self.offset is None else min(offset, self.offset)
            self.previous_match = None
            if (self.packet and self.packet['session'] == self.session and
                    self.packet.get('near') == packet.get('near')):
                self.previous_match, self.previous_time = self.match, self.packet['now']
            if self.role == 'host':
                if (hit_sound and self.packet and self.packet['session'] == self.session
                        and self.packet.get('role') == packet.get('role') == 'host'):
                    if (packet.get('extra') or {}).get('mode') != 'team' and not two_ball_versus(match):
                        # One-ball versus: after contact the host turns the court toward the receiver.
                        stroke = as_played(match, recorded_stroke(packet) if packet['near'] != 1 else self.peer_stroke)
                    else:   # P1 (host), P2 (relayed) or a CPU: whoever's paddle just flashed
                        stroke = hit_stroke(match, (recorded_stroke(packet), self.peer_stroke))
                    hit_sound.update(self.match.state, self.match.rally, match, stroke)
                if self.packet is None or self.packet['session'] != self.session or match.state == 'ready':
                    self.results.clear()
                    self.feedback_key = None
                self.remember_result(packet, match)
            self.packet, self.match, self.received = packet, match, now
            self.status = packet['status']
        if len(self.buffer) > C.DEVICE_LINE_LIMIT:
            raise OSError('Oversized USB frame')
        if now-self.received > C.DEVICE_HEARTBEAT_S:
            raise OSError('Paddle stopped sending state')

    def remember_result(self, packet, match):
        """Record a player's result when the host reports a completed hit or a missed return."""
        extra = getattr(match, 'extra', None)
        before, self.done_before = self.done_before, list(extra.done) if extra else [False, False]
        if packet.get('role') != 'host' or not match.feedback:
            return
        message, _, expires = match.feedback
        if (message, expires) == self.feedback_key or expires < packet['now']:
            return
        self.feedback_key = (message, expires)
        result = shot_result(message)
        if result is None:
            return
        kind, grade = result
        if two_ball_versus(match):
            # One fixed court (P1's frame): the hitter's paddle flashed; a miss is the receiver's.
            extra = match.extra
            if kind == 'hit':
                player = 1 if match.contact_flash >= extra.flash2 else 2
            else:
                finished = [f for f in (0, 1) if extra.done[f] and not before[f]] or [0, 1]
                player = 1 + extra.seat[finished[0]]
        elif kind == 'hit':
            # A completed hit turns the native court toward the next receiver.
            player = 3 - packet['near']
        else:
            player = packet['near']
        stroke = None if kind != 'hit' else recorded_stroke(packet) if player == 1 else self.peer_stroke
        self.results[player] = (stroke, grade)

    def send(self, now):
        if not self.commands and now-self.sent >= C.DEVICE_HEARTBEAT_SEND_S:
            self.queue('heartbeat')
        if self.commands and (not self.sent or now-self.sent >= C.DEVICE_HEARTBEAT_SEND_S):
            self.link.write((json.dumps(self.commands[0], separators=(',', ':'))+'\n').encode())
            self.sent = now


def attach(slots, preferred, now):
    ports = sorted((p for p in list_ports.comports() if p.vid == C.PICO_USB_VID and p.pid != C.PICO_DEBUG_PROBE_PID
                    and p.serial_number), key=lambda p: p.device)
    used = {s.identity for s in slots if s.identity}
    for slot, wanted in zip(slots, preferred):
        if slot.link:
            continue
        for p in ports:
            if slot.identity and p.serial_number != slot.identity:
                continue
            if not slot.identity and (p.serial_number in used or (wanted and p.device != wanted)
                                      or (not wanted and p.device in preferred)):
                continue
            try:
                slot.link = serial.Serial(p.device, 115200, timeout=0, write_timeout=.05)
            except serial.SerialException:
                slot.status = f'{p.device} unavailable'
                continue
            slot.identity, slot.port, slot.received = p.serial_number, p.device, now
            used.add(slot.identity)
            break


def mirror(v):
    return (-v[0], -v[1], v[2])


def single_scene(view, index, match, slots, shown_now):
    """One ball: the host simulates each flight in its receiver's frame (`near`). Returns whether
    this view's player serves next."""
    host = slots[0]
    local = host.packet['near'] == index+1
    far = (*match.ai_pos, C.CONTACT_Z)
    near_pos = match.paddle_pos if local else mirror(far)
    far_pos = far if local else mirror(match.paddle_pos)
    other = slots[1-index].packet
    own = slots[index].packet
    neutral = ((0,1,0),(0,0,1))
    near_pose = match.display_pose if local else (own or {}).get('pose', neutral)
    far_pose = (other or {}).get('pose', neutral) if local else match.display_pose
    far_axes = tuple(mirror(axis) for axis in far_pose)
    view.figure(('far', index), view.far_foot(far_pos), 2-index, shown_now, facing=True,
                grip=view._paddle_grip(far_pos, *far_axes))
    view.paddle(far_pos, *far_axes, 0)
    view.figure_arm()
    ball = copy.copy(match.ball)
    if ball and not local:
        ball.pos = mirror(ball.pos)
    if ball and ball.pos[1] > 0:
        view.ball(ball, False)
    view.screen.blit(view.net_layer, (0,0))
    view.figure(('near', index), view.near_foot(near_pos), index+1, shown_now,
                grip=view._paddle_grip(near_pos, *near_pose),
                hit=local and match.contact_flash > C.CONTACT_RECOVERY_S)
    view.paddle(near_pos, *near_pose, 0)
    view.figure_arm()
    if ball and ball.pos[1] <= 0:
        view.ball(ball, False)
    if local:   # the receiver's view: the host simulates each flight in its frame
        view.timing_ring(match, shown_now)
    server = host.packet['near'] if match.server == 'player' else 3-host.packet['near']
    return match.state in ('ready', 'serve', 'serve_wait') and server == index+1


# Two-ball versus point results (Game::settle), as each player reads them.
POINT_RESULTS = {'P1 TAKES BOTH': 0, 'P2 TAKES BOTH': 1, 'TIE': None}


def point_banner(view, index, match, now):
    """Bold point result in each half: the winner's view, the loser's view, or a tie for both."""
    if not match.feedback or match.feedback[0] not in POINT_RESULTS or now >= match.feedback[2]:
        return
    message, _, until = match.feedback
    winner = POINT_RESULTS[message]
    if winner is None:
        view.banner('TIE - NO POINT', AMBER, now, until)
    elif winner == index:
        view.banner('WINNING POINT!', GREEN, now, until)
    else:
        view.banner(f'POINT TO PLAYER {winner + 1}', RED, now, until)


def two_ball_versus(match):
    extra = getattr(match, 'extra', None)
    return extra is not None and extra.mode == 'versus' and extra.balls == 2


def versus_scene(view, index, match, shown_now):
    """Two balls, paddle vs paddle (plan M1-P2-versus-two-balls): the snapshot is in P1's frame and
    P2's view mirrors it. Each view shows its own player near, both balls and its own timing rings."""
    extra = match.extra
    turn = (lambda p: tuple(p)) if index == 0 else mirror
    players = [(tuple(match.paddle_pos), match.display_pose, match.contact_flash),
               (tuple(extra.paddle2), tuple(mirror(axis) for axis in extra.pose2), extra.flash2)]
    (near_pos, near_pose, near_flash), (far_pos, far_pose, _) = players[index], players[1 - index]
    near_pos, far_pos = turn(near_pos), turn(far_pos)
    near_pose, far_pose = (tuple(turn(axis) for axis in near_pose), tuple(turn(axis) for axis in far_pose))
    balls = []
    for slot, (ball, receiver, contact) in enumerate(((match.ball, match.receiver, match.contact),
                                                       (extra.ball2, extra.receiver2, extra.contact2))):
        if ball is None:
            continue
        shown = copy.copy(ball)
        shown.pos, shown.slot = turn(ball.pos), slot
        mine = (receiver == 'player') == (index == 0)
        balls.append((shown, 'player' if mine else 'ai', contact and (contact[0], turn(contact[1]))))
    view.figure(('far', index), view.far_foot(far_pos), 2-index, shown_now, facing=True,
                grip=view._paddle_grip(far_pos, *far_pose))
    view.paddle(far_pos, *far_pose, 0)
    view.figure_arm()
    for ball, *_ in balls:
        if ball.pos[1] > 0:
            view.ball(ball, False)
    view.screen.blit(view.net_layer, (0,0))
    view.figure(('near', index), view.near_foot(near_pos), index+1, shown_now,
                grip=view._paddle_grip(near_pos, *near_pose), hit=near_flash > C.CONTACT_RECOVERY_S)
    view.paddle(near_pos, *near_pose, 0)
    view.figure_arm()
    for ball, *_ in balls:
        if ball.pos[1] <= 0:
            view.ball(ball, False)
    ring = copy.copy(match)
    ring.waiting_serve = False          # the other ball may still wait for its serve
    for flight in balls:
        view.timing_ring(ring, shown_now, flight)


def draw_views(views, slots):
    host, remote = slots
    match = host.match
    if host.previous_match and match:
        duration = max(.001, host.packet['now'] - host.previous_time)
        fraction = 1 + (time.perf_counter()-host.received-C.DEVICE_INTERPOLATION_S)/duration
        match = interpolate(host.previous_match, match, fraction)
    for index, view in enumerate(views):
        if match and host.packet.get('role') == 'host':
            view.backdrop(match, host.packet['now'] + time.perf_counter() - host.received - C.DEVICE_INTERPOLATION_S,
                          any_point=True)
        else:
            view.backdrop()
        if match and host.packet.get('role') == 'host':
            shown_now = host.packet['now'] + time.perf_counter() - host.received - C.DEVICE_INTERPOLATION_S
            if two_ball_versus(match):
                versus_scene(view, index, match, shown_now)
                point_banner(view, index, match, shown_now)
                serving = (getattr(match.extra, 'serve', None) or [False, False])[index]
            else:
                serving = single_scene(view, index, match, slots, shown_now)
            p1_near = host.packet['near'] == 1
            scores = [match.score['player'], match.score['ai']]
            if not p1_near:
                scores.reverse()
            hint = ''
            if match.paused:
                hint = 'Paused'
            elif match.state == 'over':
                hint = f'Player {1 if scores[0] > scores[1] else 2} wins!'
            elif serving:
                hint = 'Your serve'
            if hint:
                view.text(hint, (view.w//2, 72), color=GREEN, anchor='midtop')
        if not remote.packet or not host.packet:
            view.text('Waiting for both paddles', (16, 108), color=GREEN)
        slot = slots[index]
        view.text(f'Player {index+1}   {slot.port or ""}',
                  (16 if index == 0 else view.w-16, 12), color=TEXT,
                  anchor='topleft' if index == 0 else 'topright')
        status = 'Ready' if slot.packet and slot.packet['ready'] else slot.status
        anchor = 'bottomleft' if index == 0 else 'bottomright'
        edge = 16 if index == 0 else view.w-16
        result = host.results.get(index+1)
        if result and match and host.packet.get('role') == 'host' and match.state != 'ready':
            stroke, grade = result
            view.result_chip(stroke, grade, None, (edge, view.h-36), anchor)
        else:
            view.text(status, (edge,view.h-39), view.small, anchor=anchor)



def draw_commands(screen, font, match):
    commands = ['R Recenter', 'C Calibrate', 'Enter Start', 'P Pause', 'Backspace Reset',
                'F11 Fullscreen', 'Esc Menu']
    if not match or match.state == 'ready':
        commands.insert(0, 'S Swap sides')
    text = font.render('   |   '.join(commands), True, TEXT)
    width = min(text.get_width(), max(1, screen.get_width()-16))
    if width < text.get_width():
        text = pygame.transform.smoothscale_by(text, width/text.get_width())
    rect = text.get_rect(midbottom=(screen.get_width()//2, screen.get_height()-5))
    pygame.draw.rect(screen, (18,22,28), rect.inflate(10,4), border_radius=4)
    screen.blit(text, rect)


def draw_score(screen, views, host):
    if not host.match or host.packet.get('role') != 'host':
        return
    score = host.match.score
    left, right = score['player'], score['ai']
    if host.packet['near'] == 2:
        left, right = right, left
    font = views[0].score_font
    text = font.render(f'P1  {left}  -  {right}  P2', True, TEXT)
    rect = text.get_rect(midtop=(screen.get_width()//2, 8))
    pygame.draw.rect(screen, (18, 22, 28), rect.inflate(20, 6), border_radius=6)
    screen.blit(text, rect)

def draw_team(renderer, slots):
    """2v2 vs CPUs: one shared view; P1 (host) on the left, P2 (controller) on the right."""
    host, remote = slots
    match = host.match
    ready = bool(host.packet and remote.packet and host.packet['ready'] and remote.packet['ready'])
    if not ready:
        status = next((f'Player {i+1}: {s.status}' for i, s in enumerate(slots)
                       if not (s.packet and s.packet['ready'])), 'Waiting for both paddles')
    else:
        status = 'P1 left  /  P2 right'
    paddle = type('Paddles', (), dict(label='PICO 2v2', ready=ready, game_ready=ready, status_line=status,
                                      stroke=recorded_stroke(host.packet) if host.packet else 'forehand',
                                      stroke2=host.peer_stroke,       # P2's relayed label, for the P2 hit box
                                      rate_dps=0, stats=None, left_handed=False,
                                      display_pose=((0, 1, 0), (0, 0, 1))))()
    if not match or host.packet.get('role') != 'host':
        renderer.screen.blit(renderer.background, (0, 0))
        renderer.text(status, (40, 100), renderer.font, TEXT)
        return
    if getattr(match, 'extra', None) is None or match.extra.mode != 'team':
        renderer.screen.blit(renderer.background, (0, 0))
        renderer.text('Install the 2v2 firmware on the host paddle' if getattr(match, 'extra', None) is None
                      else 'Setting up 2v2...', (40, 100), renderer.font, TEXT)
        return
    shown = match
    if host.previous_match:
        duration = max(.001, host.packet['now'] - host.previous_time)
        fraction = 1 + (time.perf_counter()-host.received-C.DEVICE_INTERPOLATION_S)/duration
        shown = interpolate(host.previous_match, match, fraction)
    now = host.packet['now'] + time.perf_counter() - host.received - C.DEVICE_INTERPOLATION_S
    renderer.draw(shown, paddle, now)


def multiplayer(screen, args, team=False, balls=1):
    hit_sound = HitSound()
    host, remote = slots = [Endpoint('host', f'{int(team)} {balls}'), Endpoint('controller')]
    renderer = None
    clock = pygame.time.Clock()
    last_scan = 0
    views = []
    last_event = last_sample = None
    sessions = None
    ready_before = False
    size = None
    try:
        while True:
            now = time.perf_counter()
            if now-last_scan >= 1:
                attach(slots, (args.port, args.port2), now)
                last_scan = now
            for slot in slots:
                if slot.link:
                    try:
                        slot.receive(now, hit_sound)
                    except (OSError, serial.SerialException):
                        slot.close()
            pair = tuple(s.session for s in slots)
            paired = all(s.packet and s.packet.get('role') == s.role for s in slots)
            both_ready = paired and all(s.packet['ready'] for s in slots)
            if pair != sessions:
                if sessions is not None:
                    for slot in slots:
                        if slot.packet and slot.packet.get('role') == slot.role:
                            slot.queue('hold')
                last_sample = last_event = None
                ready_before = False
                sessions = pair
            if remote.packet and host.packet and paired:
                pkt = remote.packet
                # Event: [id, label, peak time, power], plus peak dps (timing-and-force firmware)
                # and peak acceleration in g (pace firmware); missing values relay as 0.
                event, label, timestamp, power, *rest = pkt['event']
                peak = rest[0] if rest else 0
                accel = rest[1] if len(rest) > 1 else 0
                if last_event is None or not both_ready:
                    last_event = event
                if last_sample != pkt['seq'] and not host.commands:
                    fresh = (both_ready and ready_before and event != last_event and
                             0 <= now-(timestamp+remote.offset) <= C.SWING_EVENT_MAX_AGE)
                    values = [int(both_ready), *pkt['pose'][0], *pkt['pose'][1],
                              label if fresh else -1, timestamp+remote.offset-host.offset if fresh else 0, power,
                              peak if fresh else 0, accel if fresh else 0]
                    host.queue('peer', data=' '.join(f'{value:.7g}' for value in values))
                    if fresh and 0 <= label < len(C.MOTION_ACTIONS):
                        host.peer_stroke = C.MOTION_ACTIONS[label]
                    last_event, last_sample = event, pkt['seq']
            elif ready_before:
                host.queue('peer', data='0 0 1 0 0 0 1 -1 0 0')
            ready_before = both_ready
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return False
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        return True
                    if e.key == pygame.K_F11:
                        pygame.display.toggle_fullscreen()
                    if e.key == pygame.K_F3:
                        Renderer.show_figures = not Renderer.show_figures
                    if e.key == pygame.K_F4:
                        Renderer.show_venue = hit_sound.crowd = not Renderer.show_venue
                    if e.key == pygame.K_s and paired and host.match.state == 'ready' and not team:
                        host, remote = slots = [remote, host]
                        host.role, remote.role = 'host', 'controller'
                        host.mode, remote.mode = remote.mode, None
                        for slot in slots:
                            slot.queue(slot.role)
                        sessions = None
                        ready_before = False
                        last_event = last_sample = None
                    if e.key in (pygame.K_r, pygame.K_c):
                        for slot in slots:
                            slot.queue('recenter' if e.key == pygame.K_r else 'calibrate')
                    if paired and e.key in (pygame.K_RETURN, pygame.K_p, pygame.K_BACKSPACE):
                        if e.key != pygame.K_RETURN or both_ready:
                            host.queue({pygame.K_RETURN:'start',pygame.K_p:'pause',pygame.K_BACKSPACE:'reset'}[e.key])
            for slot in slots:
                if slot.link:
                    try:
                        slot.send(now)
                    except (OSError, serial.SerialException):
                        slot.close()
            if screen.get_size() != size:
                size = screen.get_size()
                w, h = size
                views = [Renderer(screen.subsurface((x,0,width,h)), fit_viewport=True) for x,width in
                         ((0,w//2),(w//2,w-w//2))]
                renderer = Renderer(screen, fit_viewport=True) if team else None
            if team:
                draw_team(renderer, slots)
            else:
                draw_views(views, slots)
                pygame.draw.line(screen, BORDER,(size[0]//2,0),(size[0]//2,size[1]),2)
                draw_score(screen, views, host)
                draw_commands(screen, views[0].small, host.match)
            pygame.display.flip()
            clock.tick(C.FPS)
    finally:
        for slot in slots:
            slot.close()


def window(args):
    """The one game window shared by the menu, solo and the relayed modes, so a maximized,
    resized or fullscreen (F11) window stays that way between them."""
    pygame.init()
    screen = pygame.display.get_surface()
    if screen is None:
        flags = pygame.FULLSCREEN if args.fullscreen else pygame.RESIZABLE
        screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
    pygame.display.set_caption('PICOL-ball')
    return screen


def maximize():
    """Fill the screen with the window, keeping its title bar, once a mode is picked
    (C.AUTO_MAXIMIZE). A full-screen window (F11, --fullscreen) stays full screen."""
    if not C.AUTO_MAXIMIZE or pygame.display.is_fullscreen():
        return
    try:
        with warnings.catch_warnings():     # from_display_module() warns about surface rendering only
            warnings.simplefilter('ignore', DeprecationWarning)
            pygame.Window.from_display_module().maximize()
    except (AttributeError, pygame.error):  # a later pygame-ce without it: ask Windows directly
        handle = pygame.display.get_wm_info().get('window')
        if handle and sys.platform == 'win32':
            ctypes.windll.user32.ShowWindow(handle, 3)      # SW_MAXIMIZE


def choose_mode(args):
    """Menu loop; solo returns 1 with args.balls set (the window stays open for it), the
    relayed modes run here. Quitting closes the window."""
    screen = window(args)
    balls = getattr(args, 'balls', 1)
    while True:
        choice, balls = menu(screen, balls)
        args.balls = balls
        if choice in (1, 2, 3):
            maximize()
        if choice == 1:
            return choice
        if choice not in (2, 3) or not multiplayer(screen, args, team=choice == 3, balls=balls):
            pygame.quit()
            return 0
