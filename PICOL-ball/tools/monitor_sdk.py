"""Measure native firmware sampling and optional synthetic game stress.

Parent: Pico processing plan. Status: device measurement tool; does not use captures.
"""
import argparse
import json
from pathlib import Path
import sys
import time
import serial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desktop.device import decode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True)
    parser.add_argument('--seconds', type=float, default=30)
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    first = last = None
    count = invalid = 0
    session = None
    sequence = 0
    sent = 0
    benchmark_sent = False
    rejected = []
    with serial.Serial(args.port, 115200, timeout=.1) as link:
        deadline = time.monotonic() + args.seconds
        while time.monotonic() < deadline:
            line = link.readline()
            if not line:
                continue
            try:
                packet, match = decode(line)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                invalid += 1
                if len(rejected) < 5:
                    rejected.append(dict(error=str(exc), prefix=line[:160].decode('utf-8', errors='replace')))
                continue
            if session != packet['session']:
                session = packet['session']
                sequence = packet['ack']
            if time.monotonic() - sent >= .2:
                sequence += 1
                action = 'benchmark' if args.benchmark and not benchmark_sent else 'heartbeat'
                link.write((json.dumps(dict(session=session, seq=sequence, action=action)) + '\n').encode())
                benchmark_sent = benchmark_sent or action == 'benchmark'
                sent = time.monotonic()
            first = first or packet
            last = packet
            count += 1
        if last:
            sequence += 1
            link.write((json.dumps(dict(session=session, seq=sequence, action='play')) + '\n').encode())
    if first is None or last is None:
        raise RuntimeError('No valid state packets received')
    elapsed = (last['timing']['elapsed_ms'] - first['timing']['elapsed_ms']) / 1000
    report = dict(packets=count, invalid=invalid, rejected=rejected, first=first, last=last,
                  sample_hz=(last['timing']['samples'] - first['timing']['samples']) / elapsed,
                  missed=last['timing']['missed'] - first['timing']['missed'])
    print(json.dumps({key: value for key, value in report.items() if key not in ('first', 'last')}, indent=2))
    print('Last timing', last['timing'])
    print('Last status', last['status'])
    if args.output:
        args.output.write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
