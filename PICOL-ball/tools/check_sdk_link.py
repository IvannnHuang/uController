"""Check native acknowledgements, heartbeat recovery and raw recording.

Parent: Pico processing plan. Status: USB acceptance check; leaves game paused.
"""
import argparse
import json
import time
import serial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True)
    args = parser.parse_args()
    with serial.Serial(args.port, 115200, timeout=.1) as link:
        def state(predicate=lambda packet: True, seconds=3):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                try:
                    packet = json.loads(link.readline())
                except (ValueError, UnicodeError):
                    continue
                if packet.get('type') == 'state' and predicate(packet):
                    return packet
            raise RuntimeError('Expected device state did not arrive')

        first = state()
        sequence = first['ack']
        identity = first['session']

        def send(action):
            nonlocal sequence
            sequence += 1
            payload = (json.dumps(dict(session=identity, seq=sequence, action=action)) + '\n').encode()
            link.write(payload)
            result = state(lambda packet: packet['ack'] >= sequence)
            return payload, result

        send('benchmark')
        payload, paused = send('pause')
        assert paused['match'][17] is True
        link.write(payload)
        duplicate = state(lambda packet: packet['seq'] > paused['seq'])
        assert duplicate['ack'] == sequence and duplicate['match'][17] is True
        send('pause')
        expired = state(lambda packet: not packet.get('benchmark') and packet['match'][12], seconds=4)
        assert expired['ready'] is False
        send('heartbeat')
        send('raw')
        count = 0
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            try:
                packet = json.loads(link.readline())
            except (ValueError, UnicodeError):
                continue
            if packet.get('type') == 'imu':
                count += 1
                assert len(packet['accel_g']) == len(packet['gyro_dps']) == 3
        assert count >= 70, count
        _, final = send('play')
        assert final['ready'] is False
        print('Duplicate command, heartbeat expiry/recovery and raw recording passed; raw packets:', count)


if __name__ == '__main__':
    main()
