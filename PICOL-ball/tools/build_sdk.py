"""Generate native settings/profile headers and build the Pico SDK firmware.

Parent: Pico processing plan. Status: development; next: hardware acceptance.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desktop import config as C
from desktop.motion import Profile, metadata
from desktop.device_schema import config_id


def number(value):
    rendered = format(float(value), '.9g')
    return rendered + ('f' if '.' in rendered or 'e' in rendered else '.0f')


def headers(output, profile_path, *, edge_on=False):
    output.mkdir(parents=True, exist_ok=True)
    lines = ['// Generated from desktop/config.py. Rebuild after tuning.', '#pragma once', 'namespace settings {']
    for name in dir(C):
        value = getattr(C, name)
        if name.isupper() and type(value) in (int, float):
            lines.append('constexpr ' + ('int ' if type(value) is int else 'float ') + name +
                         ' = ' + (str(value) if type(value) is int else number(value)) + ';')
    profiles = [C.STROKE_PROFILES[label] for label in C.MOTION_ACTIONS + ('volley',)]
    lines.append(f'constexpr float STROKE_PROFILES[{len(profiles)}][3] = {{' + ','.join(
        '{' + ','.join(number(x) for x in row) + '}' for row in profiles) + '};')
    lines.append('}')
    lines.append('constexpr const char *CONFIG_ID = "' + config_id(edge_on=edge_on) + '";')
    (output / 'settings.hpp').write_text('\n'.join(lines) + '\n')
    hardware = {}
    for node in ast.parse((ROOT / 'firmware' / 'main.py').read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            try:
                hardware[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    names = ('SDA_PIN', 'SCL_PIN', 'BUTTON_PIN', 'SAMPLE_HZ', 'DLPF_CFG', 'ACCEL_LSB_PER_G', 'GYRO_LSB_PER_DPS', 'DEBOUNCE_MS')
    (output / 'hardware_settings.hpp').write_text('// Generated from firmware/main.py constants.\n#pragma once\n' +
        '\n'.join('constexpr auto HW_' + name + ' = ' + (number(hardware[name]) if isinstance(hardware[name], float) else str(hardware[name])) + ';' for name in names) + '\n')
    profile = Profile.load(profile_path, metadata(edge_on=edge_on))
    labels = ('forehand', 'backhand', 'smash', 'dink', 'idle', 'backswing', 'recovery', 'other')
    lines = ['// Generated inference data; original recordings remain on the PC.', '#pragma once',
             'struct Template { int label; float peak, duration; float points[20][6]; };',
             f'constexpr bool EDGE_ON_READY = {str(edge_on).lower()};',
             'constexpr const char *PROFILE_ID = "' + hashlib.sha256(profile_path.read_bytes()).hexdigest() + '";',
             'constexpr float LIMITS[4] = {' + ','.join(number(profile.limits[x]) for x in labels[:4]) + '};',
             'constexpr Template TEMPLATES[] = {']
    for template in profile.templates:
        feature = template['feature']
        rows = ','.join('{' + ','.join(number(x) for x in row) + '}' for row in feature['points'])
        lines.append('{%d,%s,%s,{%s}},' % (labels.index(template['label']), number(feature['peak']),
                                        number(feature['duration']), rows))
    lines += ['};', 'constexpr int TEMPLATE_COUNT = sizeof(TEMPLATES) / sizeof(TEMPLATES[0]);']
    (output / 'profile.hpp').write_text('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--edge-on', action='store_true', help='require a profile recorded from the edge-on ready pose')
    parser.add_argument('--board', choices=('pico_w', 'pico2', 'pico2_w'), default='pico_w')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = (args.output or ROOT / 'logs' / ('sdk-build-' + args.board)).resolve()
    family = 0xE48BFF56 if args.board == 'pico_w' else 0xE48BFF59
    headers(output / 'generated', args.profile, edge_on=args.edge_on)
    env = dict(os.environ, PICO_SDK_PATH=str(args.sdk.resolve()), PICO_TOOLCHAIN_PATH=str(args.toolchain.resolve()))
    env['PATH'] = str(ROOT / '.venv' / 'Scripts') + os.pathsep + env['PATH']
    cmake = str(ROOT / '.venv' / 'Scripts' / 'cmake.exe')
    subprocess.run([cmake, '-S', str(ROOT / 'firmware' / 'sdk'), '-B', str(output), '-G', 'Ninja',
                    f'-DPICO_BOARD={args.board}', '-DPICO_NO_PICOTOOL=1', '-DCMAKE_BUILD_TYPE=Release'], env=env, check=True)
    subprocess.run([cmake, '--build', str(output)], env=env, check=True)
    binary = (output / 'picol_game.bin').read_bytes()
    count = (len(binary) + 255) // 256
    with (output / 'picol_game.uf2').open('wb') as uf2:
        for block in range(count):
            payload = binary[block * 256:(block + 1) * 256].ljust(476, b'\0')
            uf2.write(struct.pack('<8I', 0x0A324655, 0x9E5D5157, 0x2000,
                                  0x10000000 + block * 256, 256, block, count, family))
            uf2.write(payload)
            uf2.write(struct.pack('<I', 0x0AB16F30))


if __name__ == '__main__':
    main()
