"""Install an explicitly authorized UF2 through the Pico bootloader.

Parent: Pico processing plan. Requires prior owner permission for board writes.
"""
import argparse
import json
from pathlib import Path
import shutil
import string
import time
import serial
from serial.tools import list_ports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('uf2', type=Path)
    parser.add_argument('--port', required=True)
    args = parser.parse_args()
    if not args.uf2.is_file():
        parser.error('UF2 does not exist')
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
        for letter in string.ascii_uppercase:
            drive = Path(letter + ':/')
            info = drive / 'INFO_UF2.TXT'
            if info.is_file() and 'RP2350' in info.read_text(errors='replace'):
                shutil.copyfile(args.uf2, drive / 'picol.uf2')
                print('Installed', args.uf2, 'on', drive)
                reconnect_deadline = time.monotonic() + 15
                while time.monotonic() < reconnect_deadline:
                    ports = [port.device for port in list_ports.comports()
                             if port.vid == 0x2E8A and port.pid != 0x000C]
                    if ports:
                        print('Device reconnected on', ', '.join(ports))
                        return
                    time.sleep(.2)
                raise RuntimeError('Firmware copied, but USB serial did not reconnect')
        time.sleep(.2)
    raise RuntimeError('RP2350 bootloader volume did not appear')


if __name__ == '__main__':
    main()
