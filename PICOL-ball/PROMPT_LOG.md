# Prompt Log — PICOL-ball (ECE5730 final project)

Each entry records the date, the prompt, a summary of the answer, files changed and test status.
AI assistants: Claude Code (Claude Opus 5.5) as main assistant; OpenAI GPT via Codex CLI for read-only design consult and code review.
Earlier AI-assisted work (2026-11-12 to 2026-12-02, M0 prototype and handle CAD) is recorded in `docs/archive/2026-11-imu-prototype/project_log.md`.

---

## 1. Reorganize the project, fix the simulation and paddle recognition
**Date:** 2026-12-02

**Prompt (summary):**
> Analyze the code and files and organize the project like my personal projects (no Chinese in the repo). Update the code to be better organized, rewrite if needed. The simulation isn't working as expected and paddle movement isn't recognized properly. Consult Claude and GPT on the setup, implementation and plan; major changes are allowed, but not a full rewrite. One week until the final demo.

**Answer:**
- Diagnosis: there was no game yet (the "simulation" only fed synthetic IMU data to a 3D paddle viewer), and paddle position came from double-integrating accelerometer data, which drifts by metres within seconds (rest reads 0.84-0.85 g). 50 Hz sampling also gave only 4-7 samples per swing.
- Design consult: Claude proposed options; GPT reviewed them independently. The owner chose pygame (GPT's suggestion over Claude's three.js), Pico-side 200 Hz sampling + swing detection in MicroPython with PC-side fusion, and a paddle that auto-aligns with the ball (no position tracking).
- Implementation:
  - Firmware rewritten (`firmware/main.py`, `firmware/swing.py`): DATA_RDY-paced 200 Hz, I2C 400 kHz, on-board swing detector, protocol v2 with stats.
  - Desktop rewritten as a game (`desktop/`): fusion with a swing gate, paddle aim model with a backswing filter, USB auto-reconnect, shot solver, rules, CPU opponent and a pygame renderer.
  - Docs reorganized into STATUS / PLAN / milestones / phases / ref / log; the M0 material moved to `docs/archive/`.

**Files:** ADDED `firmware/main.py`, `firmware/swing.py`, `desktop/{config,protocol,fusion,paddle,sources,render,__main__}.py`, `desktop/game/{physics,shots,match}.py`, `tests/test_{firmware,input,game}.py`, `docs/{STATUS,PLAN}.md`, `docs/{milestones,phases,ref,log,templates,plans}/*`, `tools/docs_check.py`, `run_game.bat`, `run_demo.bat`, `CLAUDE.md`, `PROMPT_LOG.md`. CHANGED `desktop/app.py` (full rewrite), `AGENTS.md`, `README.md`, `requirements.txt`, `.gitignore`. REMOVED `desktop/{model,scene,tracking,transport}.py`, `firmware/stream_imu.py`, old tests, HTML doc builders, `run_gui.bat`, `run_live_gui.bat`.

**Review:** GPT read-only code review found 8 issues; 7 fixed, 1 deferred to hardware tuning (see docs/phases/M1-P1-game-rewrite.md).

**Test status:** 34 unit tests pass; headless 30 s autoplay smoke test passes. Not yet run on the real paddle (next phase M1-P2).
