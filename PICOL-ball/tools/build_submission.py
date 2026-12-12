#!/usr/bin/env python3
"""Build the course-submission copy of the report site.

Starts from report/web/index.html (the live site, left unchanged) and adds what the
ECE 5730 final-report rubric asks for: big "required section" banners, a report map,
rationale, background math, patents/IP, results, program listings and a schematic
appendix. Videos are replaced by their poster images (no large files).

Output:
  report/submission/zk67_adl94_qh229/      one flat folder, relative links only
  report/submission/zk67_adl94_qh229.zip   upload this to Box
  <portfolio>/picolball_submission.html    test copy (assets in assets/picolball_submission/)

Run from PICOL-ball/: python3 -I tools/build_submission.py [portfolio_dir]
"""
import html as H
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "report" / "web"
NAME = "zk67_adl94_qh229"
OUT = ROOT / "report" / "submission" / NAME
SITE = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "zkarim28.github.io"
PREFIX = "assets/picolball_submission/"

src = (WEB / "index.html").read_text(encoding="utf-8")


def sub(old, new, s=None):
    global src
    assert src.count(old) == 1, (old[:80], src.count(old))
    src = src.replace(old, new)


def banner(title, anchor):
    return f'<div class="req" id="{anchor}"><strong>{title}</strong></div>\n'


def rub(text):
    return f'    <p class="kick rubk">{text}</p>\n'


# ---------- no videos: posters instead ----------
src = re.sub(r'<video class="hv" id="heroVideo".*?</video>',
             '<img class="hv" src="hero_wide_poster.jpg" alt="">', src, flags=re.S)
src, n = re.subn(r'<video [^>]*poster="([a-z_]+\.jpg)"[^>]*></video>',
                 r'<img src="\1" alt="Still from a lab video of Pico(l)-ball" loading="lazy">', src)
assert n == 2 and "<video" not in src and ".mp4" not in src

# ---------- head, nav ----------
sub('<link rel="stylesheet" href="report.css">', '<link rel="stylesheet" href="report.css">\n<link rel="stylesheet" href="submission.css">')
sub('<a href="#intro">Intro</a>', '<a href="#map">Report map</a>\n    <a href="#intro">Intro</a>')
sub('<a href="#build">Build</a>', '<a href="#build">Build</a>\n    <a href="#results">Results</a>')

# ---------- report map ----------
MAP = """<!-- REPORT MAP (submission) -->
<section class="section" id="map">
  <div class="wrap">
    <div class="req"><span>ECE 5730 final report</span><strong>Where each required section is</strong></div>
    <div class="tablewrap"><table class="map">
      <tr><th>Section</th><th>Rubric items</th></tr>
      <tr><td><a href="#req1">1. Project Introduction</a></td><td><a href="#intro">sound bite</a> · <a href="#intro">summary of what we did and why</a></td></tr>
      <tr><td><a href="#req2">2. High level design</a></td><td><a href="#hld">rationale and sources</a> · <a href="#math">background math</a> · <a href="#logic">logical structure</a> · <a href="#tradeoffs">hardware/software tradeoffs</a> · <a href="#patents">patents, copyrights, trademarks</a></td></tr>
      <tr><td><a href="#req3">3. Program/hardware design</a></td><td><a href="#program">program details and tricky parts</a> · <a href="#hardware">hardware details</a> · <a href="#borrowed">code and designs from others</a> · <a href="#notwork">things that did not work</a> · <a href="#ai">AI use</a></td></tr>
      <tr><td><a href="#req4">4. Results of the design</a></td><td><a href="#testdata">test data</a> · <a href="#speed">speed of execution</a> · <a href="#accuracy">accuracy</a> · <a href="#safety">safety</a> · <a href="#usability">usability</a></td></tr>
      <tr><td><a href="#req5">5. Conclusions</a></td><td><a href="#conclusions">results vs. expectations, next time</a> · <a href="#standards">standards</a> · <a href="#ip">intellectual property</a></td></tr>
      <tr><td><a href="#reqA">Appendix A: permissions</a></td><td>course website and YouTube opt-in</td></tr>
      <tr><td><a href="#listings">Appendices B to E</a></td><td><a href="#listings">program listings</a> · <a href="#schematic">schematic</a> · <a href="#tasks">tasks per member</a> · <a href="#refs">references</a></td></tr>
    </table></div>
  </div>
</section>

"""
sub("<!-- INTRODUCTION -->", MAP + "<!-- INTRODUCTION -->")

# ---------- 1. introduction ----------
sub('    <span class="kick">Project introduction</span>',
    banner("Project Introduction", "req1")
    + rub("Sound bite")
    + '    <p class="bite2">Pickleball... but on the Pico, so…Pico-ball!</p>\n'
    + rub("Summary of what we did and why"))

# ---------- 2. high level design ----------
HLD = """<!-- HIGH LEVEL DESIGN (submission) -->
<section class="section" id="hld">
  <div class="wrap">
""" + banner("High level design", "req2") + rub("Rationale and sources of the project idea") + """    <div class="two">
      <p>In the recent advent of pickleball popularity, we sought out to celebrate its reckoning by recreating it digitally. We were inspired by the mechanics of the popular game Wii Sports, especially the tennis gameplay mode. Our preparation push for this project most definitely came up from ECE 5730’s Lab 3, where we first worked with gyro and accelerometer data, making a seamless transition into our final projects work!</p>
      <figure style="margin:0"><img src="wii_sports_tennis.jpg" alt="Wii Sports tennis: cartoon players on a grass court, seen from behind the near player" loading="lazy"><figcaption>Wii Sports tennis (Nintendo, 2006), our inspiration. Screenshot © Nintendo, shown for reference.</figcaption></figure>
    </div>
    <p class="note">The scroll stories below show the strokes, a full rally step by step and the system's logical structure. Background math follows the timing story.</p>
  </div>
</section>

"""
sub("<!-- SWING: 2D sketch plays each stroke -->", HLD + "<!-- SWING: 2D sketch plays each stroke -->")
sub("<!-- RALLY:", '<div class="wrap req-band" id="logic">'
    + '<p>The live rally shows which part runs on the Pico (C) and which on the PC (Python) at every step; the block diagram after it shows the data flow.</p></div>\n\n<!-- RALLY:')

MATH = """<!-- BACKGROUND MATH (submission) -->
<section class="section" id="math">
  <div class="wrap">
""" + rub("Background math · the equations") + """    <h2>The equations, <span>in short</span>.</h2>
    <p>The equations behind the game, with the values the firmware uses. ω is the gyro turn rate, a the acceleration, g gravity.</p>
    <div class="mathlist">
      <div><h4>1. Tracking rotation (Mahony filter [7])</h4>
        <p class="eq">q ← normalize( q + ½ Δt · q ⊗ (0, ω′) ),  Δt = 5 ms</p>
        <p class="eq">ω′ = ω + K<sub>P</sub> · (â × v̂),  K<sub>P</sub> = 2</p>
        <p>The quaternion q stores the paddle's 3D rotation and is advanced by the gyro every sample. â is the measured gravity direction and v̂ the direction the current estimate predicts; their cross product nudges tilt back. The correction is used only while the paddle is calm (|ω| &lt; 120 °/s and |a| within 15% of 1 g), because swing forces would fool it.</p></div>
      <div><h4>2. Finding a swing</h4>
        <p class="eq">opens: |ω| ≥ 150 °/s   closes: |ω| &lt; 0.5 · peak or after 0.35 s</p>
        <p>A swing counts only if its peak is at least 250 °/s; the same swing cannot count twice within 0.12 s. The last 4 swings are kept, and the game uses the latest one whose peak is at least 0.75 × the strongest, so the takeaway before a forward swing is skipped.</p></div>
      <div><h4>3. Timing</h4>
        <p class="eq">e = t<sub>peak</sub> − t<sub>ideal</sub></p>
        <p>|e| ≤ 70 ms PERFECT, ≤ 180 ms GOOD, −500 to +400 ms EARLY or LATE, −800 to +560 ms SAVED! (a soft lob), otherwise MISSED. t<sub>ideal</sub> is when the ball reaches the contact height, 0.9 m, on its way down after the bounce, shifted 50 ms for screen lag.</p></div>
      <div><h4>4. Pace</h4>
        <p class="eq">P = (0.5 · ĝ + 0.5 · â<sub>d</sub>)<sup>1.8</sup></p>
        <p class="eq">ĝ = clamp((peak − 250) / (900 − 250)),  â<sub>d</sub> = clamp((|R·a − g| − 0.3 g) / (2.5 g − 0.3 g))</p>
        <p>ĝ uses the gyro peak in °/s; â<sub>d</sub> is the acceleration left after removing gravity with the paddle's rotation R. Both are clamped to 0 to 1. P sets the ball's speed and depth.</p></div>
      <div><h4>5. Which stroke</h4>
        <p class="eq">θ = atan2(ω<sub>pitch</sub>, ω<sub>yaw</sub>)</p>
        <p>−125° ≤ θ ≤ −65° smash (downward), 55° ≤ θ ≤ 113° dink (upward), otherwise forehand if ω<sub>yaw</sub> ≥ 0 and backhand if not.</p></div>
      <div><h4>6. Ball flight and bounce</h4>
        <p class="eq">v<sub>z</sub> ← v<sub>z</sub> − g′Δt,  p ← p + v Δt,  Δt = 1/240 s,  g′ = 9.81 · 0.7² ≈ 4.81 m/s²</p>
        <p class="eq">bounce: v<sub>z</sub> ← −0.62 v<sub>z</sub>,  v<sub>x</sub>, v<sub>y</sub> ← 0.85 v<sub>x</sub>, v<sub>y</sub></p>
        <p>The lower gravity makes the ball 30% slower than real while keeping the same arcs. The net is checked each time the ball crosses the middle line.</p></div>
      <div><h4>7. Aiming a shot</h4>
        <p class="eq">v<sub>z</sub> = √(2g′(h − z<sub>0</sub>)),  T = v<sub>z</sub>/g′ + √(2(h − r)/g′),  v<sub>xy</sub> = (target − p<sub>0</sub>) / T</p>
        <p>Pick a landing spot and an apex height h, then solve for the launch velocity. If the arc would hit the net, h is raised by 0.25 m and solved again.</p></div>
      <div><h4>8. Moving the players</h4>
        <p class="eq">x ← x + clamp(x<sub>goal</sub> − x, −vΔt, vΔt) per axis,  v = 5 m/s (paddle), 3.6 m/s (CPU)</p>
        <p>The contact point is predicted by running the ball physics ahead; both the paddle and the CPU slide toward it.</p></div>
      <div><h4>9. Comparing swings (Dynamic Time Warping [8])</h4>
        <p class="eq">D(i, j) = d(i, j) + min( D(i−1, j), D(i, j−1), D(i−1, j−1) ),  |i − j| ≤ 6</p>
        <p>Each swing is resampled to 20 points of 6 channels; d is the RMS difference between two points. The band lets a swing run a little faster or slower than a recording, which diminishes temporal shifting.</p></div>
    </div>
  </div>
</section>

"""
sub("<!-- MODES:", MATH + "<!-- MODES:")
sub('<!-- TRADEOFFS -->\n<section class="section">\n  <div class="wrap">\n',
    '<!-- TRADEOFFS -->\n<section class="section" id="tradeoffs">\n  <div class="wrap">\n' + rub("Hardware/software tradeoffs"))
sub('    <span class="kick">Tradeoffs</span>\n', '')
PAT = """<section class="section" id="patents" style="padding-top:0">
  <div class="wrap">
""" + rub("Existing patents, copyrights and trademarks") + """    <ul class="tight">
      <li><b>Patents:</b> motion-controlled sports games and motion-sensing controllers are established commercial products, and patents exist in this area. We did not do a formal patent search. Pico(l)-ball uses no hardware, code, art or sound from those products.</li>
      <li><b>Copyrights:</b> all code, the paddle model, the graphics and this site are our own, except the open-source libraries listed under <a href="#borrowed">code and designs from others</a>, used under their licences, and the Wii Sports screenshot in the rationale (© Nintendo, shown for reference).</li>
      <li><b>Trademarks:</b> Raspberry Pi and Pico are trademarks of Raspberry Pi Ltd, and MPU-6050 is a TDK InvenSense part name; we use them only to name the parts we bought. Wii Sports is a trademark of Nintendo; we name it only as our inspiration. "Pickleball" is the name of the sport; court sizes and rules come from the public USA Pickleball rulebook.</li>
    </ul>
  </div>
</section>

"""
sub("<!-- PROGRAM / HARDWARE -->", PAT + "<!-- PROGRAM / HARDWARE -->")

# ---------- 3. program / hardware ----------
sub('    <span class="kick">Program and hardware design</span>',
    banner("Program/hardware design", "req3")
    + '    <div id="program">' + rub("Program details") + '</div>\n')
sub("    <h3>Tricky parts</h3>", rub("What parts were tricky to write"))
sub("    <h3>Hardware</h3>", '    <div id="hardware">' + rub("Hardware details: could someone else build this?") + "</div>\n")
sub("    <h3>Borrowed code and designs</h3>", '    <div id="borrowed">' + rub("Design and code used from someone else") + "</div>\n")
sub("    <h3>What did not work</h3>", '    <div id="notwork">' + rub("Things we tried which did not work") + "</div>\n")
sub("    <h3>AI use</h3>", '    <div id="ai">' + rub("Discussion of AI use") + "</div>\n")
sub("      <li><b>Went wrong:</b>",
    "      <li><b>How we worked with it:</b> for any non-trivial feature the assistant first wrote a plan in <code>docs/plans/</code>; a team member approved it before any code was written. It was never allowed to flash the Pico, change pins or sensor ranges, or add dependencies without asking.</li>\n"
    "      <li><b>What stayed ours:</b> the game idea, the choice of C on the Pico, stroke rules, the timing zones, all hardware wiring and the paddle design, recording the swing data, and every on-board test.</li>\n"
    "      <li><b>Went wrong:</b>")
sub("an assistant substituted its own lid design.</li>",
    "an assistant substituted its own lid design. In both cases we caught it by checking against the datasheet or the CAD files and corrected it.</li>")
sub('<section class="section" id="model" data-nav="model">\n  <div class="wrap">\n',
    '<section class="section" id="model" data-nav="model">\n  <div class="wrap">\n' + rub("Hardware details · the printed paddle"))
sub('    <span class="kick">The paddle</span>\n', '')

# ---------- 4. results ----------
# The recorded-swing-shapes story moves here from the design chapter: it shows the system's own data.
i, j = src.index("<!-- STROKES -->"), src.index("<!-- SWING TO SHOT")
STROKES = src[i:j].replace('<span class="kick">Recorded data</span>', '<span class="kick">Accuracy · recorded swing shapes</span>')
assert STROKES.count("Accuracy · recorded swing shapes") == 1
src = src[:i] + src[j:]
RES = """<!-- RESULTS (submission) -->
<section class="section" id="results" data-nav="results">
  <div class="wrap">
""" + banner("Results of the design", "req4") + """    <h2>How it <span>performed</span>.</h2>
    <div id="testdata">""" + rub("Test data") + """</div>
    <div class="tablewrap"><table>
      <tr><th>Test (on the Pico boards)</th><th>Paddle 1</th><th>Paddle 2</th></tr>
      <tr><td>Sensor readings per second over 60 s, game running (goal 200)</td><td class="num">199.66</td><td class="num">200.38</td></tr>
      <tr><td>Missed readings in those 60 s (about 12,000 each)</td><td class="num">1</td><td class="num">0</td></tr>
      <tr><td>Failed I²C sensor reads</td><td class="num">0</td><td class="num">0</td></tr>
      <tr><td>Late game updates (100 per second)</td><td class="num">0</td><td class="num">0</td></tr>
    </table></div>
    <ul class="tight">
      <li><b>Worst game update</b> (final firmware, on the board): 5.7 ms with one ball and 6.0 ms with two, inside the 10 ms budget. In that heavier benchmark 2 to 3 sensor readings were missed per 10 s, so contact prediction is the next thing to make cheaper.</li>
      <li><b>Software tests:</b> 168 automated tests pass, plus a 600-frame simulated game in all four modes. The C firmware engine and the Python desktop engine give the same ball path in every mode.</li>
      <li><b>How we measured:</b> both boards, each with a real MPU-6050, ran for 60 s while our USB monitor (<code>tools/monitor_sdk.py --benchmark</code>) read the boards' own counters; the swings were computer-generated. We did not capture oscilloscope traces.</li>
    </ul>
    <div id="speed">""" + rub("Speed of execution: hesitation, flicker, interactiveness, concurrency") + """</div>
    <ul class="tight">
      <li>The sensor is read every 5 ms, the game updates every 10 ms, and the PC gets a snapshot every 50 ms. The PC draws 50 ms behind and blends between snapshots, so motion looks smooth instead of jumping every 50 ms.</li>
      <li>Concurrency on one loop: three clocks share it, Dynamic Time Warping is spread out (one recording per pass), and USB output never blocks, so a slow PC cannot stall sampling.</li>
      <li>Swing-to-screen delay has not been measured with video yet; the timing window is shifted 50 ms to allow for screen lag.</li>
    </ul>
    <div id="accuracy">""" + rub("Accuracy") + """</div>
    <ul class="tight">
      <li>Swing direction picked the right stroke for <b>60 of 64</b> recorded swings. These recordings also set the thresholds, so this is not an independent test.</li>
      <li>Matching swings with Dynamic Time Warping on the first 33 recordings (leave one out): 28 correct, 5 unknown, none mistaken for a different stroke.</li>
      <li>Timing resolution is 5 ms (one sample), well inside the ±70 ms PERFECT window.</li>
    </ul>
  </div>
</section>
""" + STROKES + """<section class="section res-cont">
  <div class="wrap">
    <div id="safety">""" + rub("How we enforced safety") + """</div>
    <ul class="tight">
      <li>Low voltage only: USB bus power (5 V) and 3.3 V logic, no battery to overheat.</li>
      <li>The electronics sit under the paddle's closed, hot-glued lid, and the grip is rounded.</li>
      <li>The USB cable tethers the paddle, so players stand apart and swing in a clear area; if the USB link drops, the screen asks you to reconnect and the PC retries every second.</li>
    </ul>
    <div id="usability">""" + rub("Usability by us and other people") + """</div>
    <ul class="tight">
      <li>The paddle moves to the ball by itself, so a player only times the swing.</li>
      <li>Early or late swings still return the ball (EARLY/LATE, SAVED!), serves wait until you swing, and the ball starts slow and speeds up during a rally.</li>
      <li>Setup is two keys: hold still to calibrate, press R to recenter. One or two players, with a menu for solo, versus and 2v2.</li>
    </ul>
  </div>
</section>

"""
sub("<!-- CONCLUSIONS -->", RES + "<!-- CONCLUSIONS -->")

# ---------- 5. conclusions ----------
sub('    <span class="kick">Conclusions</span>',
    banner("Conclusions", "req5")
    + rub("How the results met our expectations · what we would do differently"))
sub('<li><b>It works on the Pico:</b> sensing, swing reading and the whole game run at 200 Hz, for one or two players.</li>',
    '<li><b>Expectations:</b> we expected the Pico to run the sensor and the whole game in C at 200 Hz, and it did, for one or two players. Reading strokes by name was less reliable than we hoped, so hits now come from timing and force. Position tracking failed, as drift predicted.</li>')
sub('      <div><h3>Standards</h3>', '      <div id="standards">' + rub("Conformance to applicable standards"))
sub('      <div><h3>Reuse</h3>', '      <div>' + rub("Reuse of code and designs"))
IP = """    <div id="ip">""" + rub("Intellectual property considerations") + """</div>
    <dl class="ipqa">
      <dt>Did you reuse code or someone else's design? Did you use anyone else's IP?</dt>
      <dd>We used open-source libraries under their licences: the Pico C SDK (BSD-3) on the Pico, and pygame-ce (LGPL), pyserial (BSD), CadQuery (Apache-2.0) and trimesh (MIT) on the PC. The Mahony filter and Dynamic Time Warping come from published papers [7, 8]; we wrote our own code for both. Lab 3 shaped how we set up and read the sensor.</dd>
      <dt>Did you use code in the public domain?</dt>
      <dd>No. All third-party code is open source under the licences above.</dd>
      <dt>Are you reverse-engineering a design? How did you deal with patent/trademark issues?</dt>
      <dd>No reverse engineering. We use no commercial game's hardware, code or art; Wii Sports is named only as our inspiration, and part names appear only to identify what we bought (see <a href="#patents">patents, copyrights and trademarks</a>).</dd>
      <dt>Did you have to sign a non-disclosure agreement to get a sample part?</dt>
      <dd>No. All parts are off-the-shelf, from the lab.</dd>
      <dt>Are there patent opportunities for your project?</dt>
      <dd>We don't think so: motion-controlled racket games are well-known prior art. Running the whole game on a low-cost microcontroller inside the paddle is a nice design, but not a new invention.</dd>
    </dl>
"""
sub('        <ul class="tight"><li>Open-source libraries under their licences.</li><li>Lab 3 shaped how we set up and read the sensor.</li><li>Off-the-shelf parts.</li></ul></div>\n    </div>\n',
    '        <ul class="tight"><li>Open-source libraries under their licences.</li><li>Lab 3 shaped how we set up and read the sensor.</li><li>Off-the-shelf parts.</li></ul></div>\n    </div>\n' + IP)

# ---------- appendices ----------
sub('    <h2>Appendix A: permissions</h2>',
    '<div class="req" id="reqA"><strong>Appendix A: permissions</strong></div>\n')
FILES = [("firmware/sdk/main.cpp", "Pico firmware · main: 200 Hz sensor loop, game clock, USB link"),
         ("firmware/sdk/motion.cpp", "Pico firmware · motion: orientation, swing detection, Dynamic Time Warping"),
         ("firmware/sdk/game.cpp", "Pico firmware · game: ball physics, rules, CPU players, score"),
         ("firmware/sdk/game.hpp", "Pico firmware · game declarations"),
         ("firmware/sdk/core.hpp", "Pico firmware · shared math types and constants"),
         ("firmware/sdk/CMakeLists.txt", "Pico firmware · build file"),
         ("desktop/config.py", "PC (Python) · shared tunable settings"),
         ("desktop/device.py", "PC (Python) · reads snapshots from the paddle and smooths them")]
lst = ['    <h3 id="listings">Appendix B: program listings</h3>\n',
       '    <p>The commented source of the Pico firmware and the two PC files that talk to it. Click a file to open it. The full project (desktop game, tests, CAD) is in our repository.</p>\n']
for path, label in FILES:
    code = (ROOT / path).read_text(encoding="utf-8")
    lines = code.count("\n") + 1
    lst.append(f'    <details class="listing"><summary>{H.escape(label)} <small>{lines} lines</small></summary><pre><code>{H.escape(code)}</code></pre></details>\n')
sub('    <h3>Appendix B: program listings</h3>\n    <p><code>firmware/sdk/</code>, <code>desktop/</code>, <code>cad/paddle.py</code>.</p>\n', "".join(lst))
svg = re.search(r'<svg viewBox="0 0 520 330".*?</svg>', src, re.S).group(0)
sub('    <h3>Appendix C: wiring</h3>\n    <p>See the wiring diagram under <a href="#build">Hardware</a>: four wires between the Pico and the MPU-6050, nothing else.</p>\n',
    '    <h3 id="schematic">Appendix C: schematic</h3>\n    <p>The only hardware outside the Pico board is the MPU-6050 breakout, joined by four wires. Each paddle is wired the same way.</p>\n'
    f'    <figure class="schem">{svg}</figure>\n')
sub('    <h3>Appendix D: tasks</h3>', '    <h3 id="tasks">Appendix D: tasks per team member</h3>')
sub('    <h3>Appendix E: references</h3>', '    <h3 id="refs">Appendix E: references</h3>')
sub('      <li>pygame-ce, pyserial, CadQuery, trimesh documentation.</li>',
    '      <li>pygame-ce, pyserial, CadQuery, trimesh documentation.</li>\n'
    '      <li>Vendor sites: <a href="https://www.raspberrypi.com/documentation/microcontrollers/">raspberrypi.com/documentation/microcontrollers</a>, '
    '<a href="https://invensense.tdk.com/products/motion-tracking/6-axis/mpu-6050/">invensense.tdk.com (MPU-6050)</a>, '
    '<a href="https://pyga.me/">pyga.me</a>, <a href="https://pyserial.readthedocs.io/">pyserial.readthedocs.io</a>, '
    '<a href="https://cadquery.readthedocs.io/">cadquery.readthedocs.io</a>, <a href="https://trimesh.org/">trimesh.org</a>, '
    '<a href="https://usapickleball.org/">usapickleball.org</a>.</li>')

# ---------- story labels: rubric item names instead of chapter names ----------
for old, new in [("The game", "Logical structure · the four strokes"), ("Live walkthrough", "Logical structure · one live rally"),
                 ("High level design", "Logical structure · block diagram"), ("Game design", "Background math · from swing to shot"), ("Game design · timing", "Background math · timing windows"),
                 ("Game modes", "Logical structure · game modes")]:
    sub('<div class="stage-head"><span class="kick">' + old + '</span>', '<div class="stage-head"><span class="kick">' + new + '</span>')

# ---------- write the folder ----------
names = sorted(set(re.findall(r'(?:src|href|poster)="([A-Za-z0-9_]+\.[a-z0-9]+)"', src)) | {"submission.css"})
bad = [n for n in names if not re.fullmatch(r"[A-Za-z0-9_]+\.[a-z0-9]+", n)]
assert not bad, bad
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for n in names:
    s = ROOT / "tools" / "submission.css" if n == "submission.css" else WEB / n
    assert s.exists(), n
    shutil.copy2(s, OUT / n)
(OUT / "index.html").write_text(src, encoding="utf-8")
zp = OUT.parent / (NAME + ".zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.iterdir()):
        z.write(p, f"{NAME}/{p.name}")
size = sum(p.stat().st_size for p in OUT.iterdir())
print(f"{OUT}: {len(names) + 1} files, {size / 1e6:.1f} MB; zip {zp.stat().st_size / 1e6:.1f} MB")

# ---------- portfolio test copy ----------
if (SITE / "index.html").exists():
    out = SITE / PREFIX
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for n in names:
        shutil.copy2(OUT / n, out / n)
    stamp = time.strftime("%Y%m%d%H%M")
    known = "|".join(re.escape(n) for n in names)
    page = re.sub(r'(src|href|poster)="(' + known + ')"',
                  lambda m: f'{m.group(1)}="{PREFIX}{m.group(2)}' + (f'?v={stamp}"' if m.group(2).endswith((".css", ".js")) else '"'), src)
    page = page.replace('<a class="logo" href="#hero"><i></i>Pico(l)-ball</a>',
                        '<span style="display:flex;align-items:center;gap:12px"><a href="index.html" title="Back to the portfolio" '
                        'style="color:inherit;text-decoration:none;opacity:.75">&larr;</a><a class="logo" href="#hero"><i></i>Pico(l)-ball</a></span>', 1)
    page = page.replace("</title>", "</title>\n<meta name=\"robots\" content=\"noindex\">", 1)
    (SITE / "picolball_submission.html").write_text(page, encoding="utf-8")
    print(f"portfolio test copy: {SITE / 'picolball_submission.html'}")
