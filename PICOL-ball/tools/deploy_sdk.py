"""Install an explicitly authorized UF2 through the Pico bootloader.

Parent: Pico processing plan. Requires prior owner permission for board writes.
"""
import argparse
import json
from pathlib import Path
import shutil
import string
import struct
import time
import serial
from serial.tools import list_ports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('uf2', type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--port')
    source.add_argument('--drive', type=Path, help='mounted BOOTSEL drive root')
    args = parser.parse_args()
    if not args.uf2.is_file():
        parser.error('UF2 does not exist')
    header = args.uf2.read_bytes()[:32]
    if len(header) != 32:
        parser.error('Incomplete UF2 header')
    magic, magic2, flags, _, _, _, _, family = struct.unpack('<8I', header)
    families = {0xE48BFF56: 'RPI-RP2', 0xE48BFF59: 'RP2350'}
    if (magic, magic2) != (0x0A324655, 0x9E5D5157) or not flags & 0x2000 or family not in families:
        parser.error('Expected an RP2040 or RP2350 Arm UF2')
    board = families[family]
    before = {p.device for p in list_ports.comports() if p.device != args.port}
    if args.port:
        with serial.Serial(args.port, 115200, timeout=.2) as link:
            state = None
            end = time.monotonic() + 2
            while time.monotonic() < end:
                try:
                    packet = json.loads(link.readline())
                except (ValueError, UnicodeError):
                    continue
                if packet.get('v') == 3:
                    state = packet
                    break
            if state:
                command = dict(session=state['session'], seq=state['ack'] + 1, action='bootloader')
                link.write((json.dumps(command) + '\n').encode())
            else:
                link.write(b'\x03\x03')
                time.sleep(.2)
                link.reset_input_buffer()
                link.write(b'\x01')
                banner = link.read_until(b'>')
                if b'raw REPL' not in banner:
                    raise RuntimeError('Expected MicroPython raw REPL before bootloader entry')
                link.write(b'import machine; machine.bootloader()\x04')
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        drives = [args.drive] if args.drive else [Path(letter + ':/') for letter in string.ascii_uppercase]
        matching = [d for d in drives if (d / 'INFO_UF2.TXT').is_file() and
                    ('Board-ID: ' + board) in (d / 'INFO_UF2.TXT').read_text(errors='replace').splitlines()]
        if len(matching) > 1:
            raise RuntimeError('Multiple matching BOOTSEL drives. Specify --drive.')
        for drive in matching:
            info = drive / 'INFO_UF2.TXT'
            if info.is_file():
                shutil.copyfile(args.uf2, drive / 'picol.uf2')
                print('Installed', args.uf2, 'on', drive)
                reconnect_deadline = time.monotonic() + 15
                while time.monotonic() < reconnect_deadline:
                    ports = [port.device for port in list_ports.comports()
                             if port.vid == 0x2E8A and port.pid != 0x000C and port.device not in before]
                    if ports:
                        print('Device reconnected on', ', '.join(ports))
                        return
                    time.sleep(.2)
                raise RuntimeError('Firmware copied, but USB serial did not reconnect')
        time.sleep(.2)
    raise RuntimeError(f'Expected {board} bootloader volume did not appear')


if __name__ == '__main__':
    main()
