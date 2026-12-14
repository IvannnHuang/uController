#!/usr/bin/env python3
"""Make the report's hero photo from the raw phone video in photos/.

iPhone HEVC .MOV files do not play in every browser, and their names break the
course filename rules. This takes one still frame and writes it as a JPEG with
a name that uses only letters, digits and underscores. The originals in photos/
are never modified. Needs ffmpeg.

Run from PICOL-ball/: python3 tools/report_media.py
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "photos", ROOT / "report" / "web"

# Stills taken from videos: source, web name, time s
FRAMES = [
    ("IMG_5376.MOV", "frame_paddle", 3.3),
]


def main():
    for src, name, at in FRAMES:
        if not (SRC / src).exists():
            print(f"skipped {src}: not in photos/ (keeping the existing web copy)")
            continue
        subprocess.run(["ffmpeg", "-y", "-ss", str(at), "-i", str(SRC / src), "-frames:v", "1", "-vf", "scale=1600:-2",
                        "-q:v", "4", str(OUT / f"{name}.jpg")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p = OUT / f"{name}.jpg"
        print(f"{p.name}: {p.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
