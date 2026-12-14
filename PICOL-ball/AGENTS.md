# PICOL-ball — AGENTS.md

PICOL-ball is an ECE5730 final project: a pickleball game on a Windows PC display, played with a physical paddle. The paddle holds a Raspberry Pi Pico W (RP2040) and an MPU-6050 IMU. Native Pico SDK C++ firmware now owns 200 Hz acquisition, calibration, orientation fusion, gesture recognition and game simulation. The PC renders device state and provides Motion Lab training. MicroPython and the desktop simulation remain recovery/reference paths. v1 is done when a new player can hold a rally of at least 3 returns with the real paddle at the final demo (about 2026-12-09).

Single source of rules for every agent (`CLAUDE.md` -> `@AGENTS.md`). Read `docs/STATUS.md` first every session, then only the milestone and phase it links. Plan: `docs/PLAN.md`.

## Ground rules for every agent
- **Repo language: English only** (owner rule for this repo, 2026-12-02). Code, comments, docs, logs, commit messages. Chat with the owner may be Chinese.
- Global rules in `~/.claude/CLAUDE.md` apply. Agents that don't load it: **never commit or push, never flash or copy files to the Pico, never install dependencies**; do only the task in the brief.
- This is a coursework repo: log AI help in `PROMPT_LOG.md` (prompt, summary, files, test status).
- After every change: run the light tests below and report results honestly. Then give the owner a short manual check list.
- Non-trivial feature: plan in `docs/plans/<M>-<P>-<feature>.md` first; no code until the owner approves.
- **Never measure paddle position by integrating acceleration.** It drifts by meters within seconds (see `docs/archive/2026-11-imu-prototype/`). Use orientation + swing events only.
- Reuse before writing; all tunables live in `desktop/config.py` (PC) or the constants block of `firmware/main.py`. Delete code your change made obsolete.
- Fix fails twice -> stop, explain in plain words, wait for the owner.
- **Ask before:** copying firmware to the Pico, changing pins or sensor ranges, adding dependencies, deleting recorded captures.
- **Verify, don't recall:** registers against the MPU-6000/6050 register map; MicroPython APIs against docs.micropython.org.

## Tests (commands)
| Tier | When | Command |
|---|---|---|
| Light | After a small change | `.\.venv\Scripts\python.exe -m unittest discover -s tests` |
| Heavy | Before a milestone / demo | light tests + `.\.venv\Scripts\python.exe -m desktop --demo --smoke 600` (headless, 10 s of simulated play) + real-paddle play test |
- Tests use synthetic samples and the keyboard source; never the owner's recorded captures unless asked.

## Pitfall rules
- 2026-11-12 — Double-integrated IMU position ran away (Y) within seconds; rest reads 0.84-0.85 g. Position is not measurable with this IMU.
- 2026-11-12 — Rotation axes were confirmed physically in two poses; re-check after any mounting change (tilt face up -> lob, turn face left -> ball goes left).
- 2026-12-02 — Gravity feedback must pause during swings, or tilt is corrupted by swing acceleration.

## Docs: how to read and write them
- **Read:** `docs/STATUS.md` -> linked milestone -> linked phase; stop. Hardware/protocol facts -> `docs/ref/`. History -> `docs/log/` and `docs/archive/` (frozen, don't edit).
- **Every file** starts with a short summary block (summary / status + parent + plan / next step).
- **Write:** phase done -> 3-5 result lines at the phase top, milestone row done, remove from STATUS, one line in `docs/log/YYYY-MM.md`.
- **Caps:** STATUS 3 KB, milestone 6 KB, phase 5 KB. Over the cap = split or archive, never delete content. Run `python tools/docs_check.py` before ending a chat.

## Hardware / platform (source of truth: `docs/ref/hardware.md`)
| Part | Detail | Notes |
|---|---|---|
| MCU | Raspberry Pi Pico W (RP2040), Pico SDK 2.2.0 C++ | `firmware/sdk/`; MicroPython v1.29.0 recovery |
| IMU | MPU-6050 breakout at 0x68, I2C0 SDA GP0 / SCL GP1 | +/-16 g, +/-2000 dps, 200 Hz |
| Button | GP15 to GND via series resistor, internal pull-up | short press = recenter, long press = gyro calibration |
| Link | USB CDC, JSON lines v3 state / v2 raw | `docs/ref/native-runtime.md` |
| PC | Windows, Python 3.13, pygame-ce, pyserial | `.venv` in the project folder |

## Layout / docs map
| Path | Holds |
|---|---|
| `docs/STATUS.md` | Current milestone / phase, next step, blockers (<= 3 KB) |
| `docs/milestones/` | One file per milestone (<= 6 KB) |
| `docs/phases/` | One file per phase (<= 5 KB) |
| `docs/PLAN.md` | MVP scope, out of scope, tech plan, decisions |
| `docs/plans/` | Proposals and feature plans with decision records |
| `docs/ref/` | Hardware, protocol, class IMU reference |
| `docs/log/YYYY-MM.md` | One line per session |
| `docs/archive/` | Frozen history (Nov 2026 IMU prototype, drift experiment, weekly report) |
| `firmware/` | Native SDK runtime; legacy MicroPython streamer, hardware constants and bring-up checks |
| `desktop/` | PC game: protocol, fusion, swing, sources, `game/` (physics, shots, match), render, app |
| `tests/` | unittest suite (no hardware needed) |
| `cad/` | Paddle handle CAD (build123d source, STEP, STL) |
| `report/web/index.html` | **The final report website** (one page, opens directly; all its files sit next to it). Edit it there; `tools/build_submission.py` packages it. **Submit `report/submission/main/zk67_adl94_qh229.zip`** (with JavaScript); `backup/` and `backup_plain/` are emergency copies only. Read `report/README.md` first. |
| `report/submission/` | Built upload folders: `main/` is the submission, `backup/` and `backup_plain/` are emergency copies. See its README. |
| `markdown/` | General notes for this repo: the report page outline (`STRUCTURE.md`) and the owner's editing notes and prompts (`EDITING_NOTES.md`). |
| `logs/` | Recorded IMU captures (git-ignored) |

## Decisions (detail in docs/PLAN.md)
- 2026-12-02 — Drop position tracking; paddle auto-aligns to the ball; player controls face angle, timing and power — because IMU position drifts (Claude + GPT agreed; owner chose).
- 2026-12-02 — pygame renderer, single Python process — lowest demo risk in one week (GPT suggested, owner chose over three.js).
- 2026-12-02 — Pico does 200 Hz sampling + swing detection in MicroPython; PC keeps orientation fusion — real MCU work without rewriting fusion (owner confirmed MicroPython is allowed).

- 2026-12-03 — Owner approved full Pico motion/game ownership, firmware testing and build dependencies. Native SDK implementation installed; see `docs/ref/native-runtime.md`. Physical acceptance remains open.
