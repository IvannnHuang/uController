"""Rebuild shot training from a session log's raw data with the current pipeline.

Usage: python tools/retrain_from_session.py SESSION.csv [--write]
Labels come from the log's "TRAINED as <SHOT>" events. Each regrouped stroke takes
the label of the training event closest to it. Prints leave-one-out accuracy;
--write replaces the user's shots.json (a .bak copy is kept).
"""
import csv
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop.model import Motion, Sample  # noqa: E402
from desktop.shots import SHOTS, PlayerFrame, ShotBook, StrokeGrouper, features  # noqa: E402
from desktop.tracking import SwingDetector  # noqa: E402


def replay(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    labelled = []
    for r in rows:
        for shot in SHOTS:
            if "TRAINED as " + shot.upper() + " " in r["event"]:
                labelled.append((float(r["t_ms"])/1000, shot))
    motion, detector, grouper, frame = Motion(), SwingDetector(), StrokeGrouper(), PlayerFrame()
    motion.calibrate(ready=True)
    strokes = []
    for r in rows:
        if "ready" in r["event"].split(" | "):
            motion.calibrate(ready=True)
        sample = Sample(float(r["t_ms"]), tuple(float(r[k]) for k in ("ax", "ay", "az")),
                        tuple(float(r[k]) for k in ("gx", "gy", "gz")), float(r["temp_c"]))
        anchoring = motion.calibrating and motion.cal_ready
        motion.update(sample, correct_tilt=detector.state != "swing")
        if anchoring and not motion.calibrating:
            frame = PlayerFrame(motion.q)
        if motion.calibrating:
            continue
        swing = detector.update(sample, motion.q, motion.bias, motion.gravity_reference)
        if detector.rest_time > .5:
            motion.refine_bias(sample.gyro)
        t = sample.t_ms/1000
        if swing:
            grouper.add(swing, t)
        stroke = grouper.poll(t)
        if stroke:
            strokes.append((stroke, frame))
    examples = []
    for stroke, frame in strokes:
        t_end = (stroke.t_ms/1000)+stroke.duration_s
        near = [(abs(t-t_end), label) for t, label in labelled if abs(t-t_end) < 1.5]
        if near:
            examples.append((min(near)[1], features(stroke, frame)))
    return examples, len(labelled)


def leave_one_out(examples):
    book = ShotBook.__new__(ShotBook)
    correct, confusion = 0, {}
    for i, (label, f) in enumerate(examples):
        book.examples = examples[:i]+examples[i+1:]
        predicted = book.classify(f)[0]
        correct += predicted == label
        confusion.setdefault(label, {}).setdefault(predicted, 0)
        confusion[label][predicted] += 1
    return correct, confusion


def main():
    path = Path(sys.argv[1])
    examples, events = replay(path)
    counts = {}
    for label, _ in examples:
        counts[label] = counts.get(label, 0)+1
    print("{} training events -> {} strokes: {}".format(events, len(examples), counts))
    correct, confusion = leave_one_out(examples)
    print("leave-one-out: {}/{} = {:.0%}".format(correct, len(examples), correct/max(1, len(examples))))
    for label, row in confusion.items():
        print("  {:18s} -> {}".format(label, row))
    if "--write" in sys.argv:
        book = ShotBook()
        if book.path.exists():
            shutil.copy(book.path, book.path.with_suffix(".json.bak"))
        book.examples = examples
        book.save()
        print("wrote", book.path)


if __name__ == "__main__":
    main()
