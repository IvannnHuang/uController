#!/usr/bin/env python3
"""Convert the raw phone media in photos/ into small web files for report/web/.

iPhone HEIC photos and HEVC .MOV videos do not play in every browser, and their
names break the course filename rules. This writes JPEG photos and silent H.264
MP4 clips (with JPEG posters) using only letters, digits and underscores.
The originals in photos/ are never modified. Needs ffmpeg and macOS sips.

Run from PICOL-ball/: python3 tools/report_media.py
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "photos", ROOT / "report" / "web"

PHOTOS = {  # source -> web name
    "IMG_5374.HEIC": "photo_hero",
}
# Stills taken from videos (opener tiles): source, web name, time s
FRAMES = [
    ("IMG_5376.MOV", "frame_paddle", 3.3),
    ("IMG_5332.MOV", "frame_duel", 12.3),
    ("IMG_5375.MOV", "frame_swing", 9.9),
    ("IMG_5377.MOV", "frame_court", 3.1),
]
# source, web name, start s, length s, output width x height
CLIPS = [
    ("IMG_5272.MOV", "clip_screen", 1.0, 8.0, "540:960"),
    ("IMG_5274.MOV", "clip_room", 2.0, 8.0, "960:540"),
    ("IMG_5284.MOV", "clip_print", 0.0, 4.7, "540:960"),
]


def run(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def have(src):
    if (SRC / src).exists():
        return True
    print(f"skipped {src}: not in photos/ (keeping the existing web copy)")
    return False


def main():
    for src, name in PHOTOS.items():
        if not have(src):
            continue
        run("sips", "-s", "format", "jpeg", "-s", "formatOptions", "78", "-Z", "1600",
            str(SRC / src), "--out", str(OUT / f"{name}.jpg"))
    for src, name, at in FRAMES:
        if have(src):
            run("ffmpeg", "-y", "-ss", str(at), "-i", str(SRC / src), "-frames:v", "1", "-vf", "scale=1600:-2",
                "-q:v", "4", str(OUT / f"{name}.jpg"))
    for src, name, start, length, size in CLIPS:
        if not have(src):
            continue
        w, h = size.split(":")
        fit = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30"
        run("ffmpeg", "-y", "-ss", str(start), "-t", str(length), "-i", str(SRC / src), "-an", "-vf", fit,
            "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(OUT / f"{name}.mp4"))
        run("ffmpeg", "-y", "-ss", str(start + 0.5), "-i", str(SRC / src), "-frames:v", "1", "-vf", fit,
            "-q:v", "4", str(OUT / f"{name}_poster.jpg"))
    for p in sorted(OUT.glob("photo_*.jpg")) + sorted(OUT.glob("frame_*.jpg")) + sorted(OUT.glob("*.mp4")) + sorted(OUT.glob("*_poster.jpg")):
        print(f"{p.name}: {p.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
