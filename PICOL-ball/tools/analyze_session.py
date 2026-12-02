"""Summarize a PICOL-ball session log (swings, rest, yaw drift) and draw an SVG timeline.

Usage: python tools/analyze_session.py [session.csv]   (default: newest session)
Writes <session>.svg next to the CSV. Standard library only.
"""
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop.session_log import session_folder  # noqa: E402


def load(path):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    out = []
    for row in rows:
        item = {"state": row["state"], "event": row["event"]}
        for key, value in row.items():
            if key not in item:
                try:
                    item[key] = float(value)
                except ValueError:
                    item[key] = value
        out.append(item)
    return out


def yaw_deg(r):
    w, x, y, z = (r["vqw"], r["vqx"], r["vqy"], r["vqz"])
    # Compose view frame with physical q: view = vq * q.
    aw, ax, ay, az = w, x, y, z
    bw, bx, by, bz = r["qw"], r["qx"], r["qy"], r["qz"]
    qw = aw*bw-ax*bx-ay*by-az*bz
    qx = aw*bx+ax*bw+ay*bz-az*by
    qy = aw*by-ax*bz+ay*bw+az*bx
    qz = aw*bz+ax*by-ay*bx+az*bw
    return math.degrees(math.atan2(2*(qw*qz+qx*qy), 1-2*(qy*qy+qz*qz)))


def segments(rows):
    result, start = [], 0
    for i in range(1, len(rows)+1):
        if i == len(rows) or rows[i]["state"] != rows[start]["state"]:
            result.append((rows[start]["state"], start, i-1))
            start = i
    return result


def gyro_speed(r):
    return math.sqrt(sum((r[a]-r["bias_"+a[1]])**2 for a in ("gx", "gy", "gz")))


def summarize(rows):
    t0 = rows[0]["t_ms"]
    t = [(r["t_ms"]-t0)/1000 for r in rows]
    lines = []
    dts = [b-a for a, b in zip(t, t[1:])]
    lines.append("Duration {:.1f} s, {} samples, {:.1f} Hz, {} gaps > 40 ms".format(
        t[-1], len(rows), (len(rows)-1)/max(t[-1], 1e-9), sum(d > .04 for d in dts)))
    events = [(t[i], r["event"]) for i, r in enumerate(rows) if r["event"]]
    lines.append("Events:")
    lines += ["  {:7.2f} s  {}".format(tt, e) for tt, e in events] or ["  (none)"]

    still = [r for r in rows if r["state"] in ("still", "rest") and not r["calibrating"]]
    if still:
        mags = [math.sqrt(r["ax"]**2+r["ay"]**2+r["az"]**2) for r in still]
        mean = sum(mags)/len(mags)
        lines.append("Rest |accel|: mean {:.4f} g (ref {:.3f}), spread {:.4f} g, accel cal {}".format(
            mean, still[-1]["gravity_ref"], math.sqrt(sum((m-mean)**2 for m in mags)/len(mags)),
            "ON" if still[-1]["accel_cal"] else "OFF"))

    swings = [(t[a], t[b]-t[a], max(gyro_speed(r) for r in rows[a:b+1]))
              for state, a, b in segments(rows) if state == "swing"]
    lines.append("Swing segments: {}".format(len(swings)))
    if swings:
        speeds = sorted(p for _, _, p in swings)
        lines.append("  peak deg/s p10 {:.0f} median {:.0f} p90 {:.0f}".format(
            speeds[len(speeds)//10], speeds[len(speeds)//2], speeds[9*len(speeds)//10]))

    # Yaw drift while still, between re-anchors.
    still_runs = [(a, b) for s, a, b in segments(rows) if s in ("still", "rest") and t[b]-t[a] > 3]
    for a, b in still_runs:
        rate = (yaw_deg(rows[b])-yaw_deg(rows[a]))/(t[b]-t[a])*60
        lines.append("Yaw drift while still {:.1f}-{:.1f} s: {:+.2f} deg/min".format(t[a], t[b], rate))
    lines.append("Gyro bias start {} end {}".format(
        tuple(round(rows[0]["bias_"+a], 3) for a in "xyz"),
        tuple(round(rows[-1]["bias_"+a], 3) for a in "xyz")))
    return "\n".join(lines)


def svg(rows, path):
    t0 = rows[0]["t_ms"]
    t = [(r["t_ms"]-t0)/1000 for r in rows]
    width, panel, left, right = 1400, 170, 70, 20
    panels = [
        ("Linear accel (m/s^2)", [("lin_x", 1), ("lin_y", 1), ("lin_z", 1)]),
        ("Angular speed (deg/s)", [("speed", 1)]),
        ("Yaw (deg)", [("yaw", 1)]),
    ]
    for r in rows:
        r["speed"] = gyro_speed(r)
        r["yaw"] = yaw_deg(r)
    colors = ("#1f9e89", "#3b75c4", "#d98a2b")
    height = len(panels)*panel+40
    span = max(t[-1], 1e-6)
    X = lambda v: left+(width-left-right)*v/span
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" font-family="Segoe UI" font-size="12">'.format(width, height),
           '<rect width="100%" height="100%" fill="white"/>']
    for i, (title, series) in enumerate(panels):
        top = 20+i*panel
        bottom = top+panel-30
        values = [r[k]*s for r in rows for k, s in series]
        limit = max(1e-6, max(abs(v) for v in values))
        Y = lambda v: (top+bottom)/2-(bottom-top)/2*v/limit
        # Shade non-still states.
        for state, a, b in segments(rows):
            if state == "swing":
                fill = "#fde7c8"
                out.append('<rect x="{:.1f}" y="{}" width="{:.1f}" height="{}" fill="{}"/>'.format(
                    X(t[a]), top, max(1, X(t[b])-X(t[a])), bottom-top, fill))
        out.append('<line x1="{}" x2="{}" y1="{:.1f}" y2="{:.1f}" stroke="#bbb"/>'.format(left, width-right, Y(0), Y(0)))
        out.append('<text x="{}" y="{}" font-weight="bold">{}  (+/- {:.3g})</text>'.format(left, top-4, title, limit))
        for (key, scale), color in zip(series, colors):
            points = " ".join("{:.1f},{:.1f}".format(X(tt), Y(r[key]*scale)) for tt, r in zip(t, rows))
            out.append('<polyline fill="none" stroke="{}" stroke-width="1.3" points="{}"/>'.format(color, points))
    for tt, r in zip(t, rows):
        if r["event"]:
            out.append('<line x1="{0:.1f}" x2="{0:.1f}" y1="16" y2="{1}" stroke="#c0392b" stroke-dasharray="3,3"/>'.format(X(tt), height-24))
            out.append('<text x="{:.1f}" y="{}" fill="#c0392b" font-size="10">{}</text>'.format(
                X(tt)+2, height-10, r["event"].split()[0]))
    for s in range(0, int(span)+1, max(1, int(span/20))):
        out.append('<text x="{:.1f}" y="{}" text-anchor="middle" fill="#666">{}s</text>'.format(X(s), height-26+14, s))
    out.append("</svg>")
    path.write_text("\n".join(out), encoding="utf-8")


def main():
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        files = sorted(session_folder().glob("session-*.csv"))
        if not files:
            sys.exit("No session logs in " + str(session_folder()))
        path = files[-1]
    rows = [r for r in load(path) if isinstance(r.get("t_ms"), float)]
    if len(rows) < 2:
        sys.exit("Session has too few samples")
    print(path)
    print(summarize(rows))
    out = path.with_suffix(".svg")
    svg(rows, out)
    print("Plot:", out)


if __name__ == "__main__":
    main()
