# Report page structure

> **Summary:** The order and parts of `report/web/index.html`, the final report website, as of 2026-12-13. Use it to find where a piece of text lives before editing.
> **Status:** Matches commit 7c5fb1b plus the backup versions after it. **Parent:** [report README](README.md).
> **Next:** Update this outline when a section is added, moved or removed.

## How the page is built

- **Top bar** (`<header id="top">`): logo "Pico(l)-ball" and six links: Introduction, High level design, Program/hardware design, Results, Conclusions, Appendix. The link for the section on screen is highlighted (`data-nav` in `report.js`).
- **Bands** (`<div class="chap">`): the large blue gradient bars that open each rubric section, with a pickleball graphic and a bouncing arrow. Sub-bands (Logical structure, Background math, Tradeoffs, Patents) show "High level design" above their title.
- **Labels** (`<p class="kick rubk">`): the small blue capital labels. They use the course rubric item names, with no numbers and no "Rubric item" or "Required section" prefix.
- **Owner headings** (`<h3>`): the team's own headings under a label, for example "How we used AI" under "Discussion of AI use".
- **Stories** (`<section class="story">`): scroll-driven parts. The section is tall, the picture stays pinned, and scrolling steps through the pills under it. The pill text (`data-caption`) shows above the pills, and is empty where the owner asked for no caption.
- **Sections** (`<section class="section">`): normal reading parts.

## Page order

| # | Part | Id | What is in it |
|---|---|---|---|
| 1 | Hero (story) | `#hero` | Photo `frame_paddle.jpg`, title Pico(l)-ball, one-liner "Pickleball… but on the Pico. PICOL-ball!", names and netids. Pills: Meet, Inside, Play. |
| 2 | **Band: Project Introduction** | `#req1` | |
| 3 | Introduction | `#intro` | Labels: Sound bite, Summary of what we did and why. Heading "Real swings. No camera." Two owner paragraphs, "Three things matter when we swing." and the Timing, Force, Direction cards with pictograms. |
| 4 | **Band: High level design** | `#req2` | |
| 5 | Rationale | `#hld` | Label: Rationale and sources of the project idea. Owner paragraph and the Wii Sports tennis screenshot. |
| 6 | **Band: Logical structure** | `#logic` | |
| 7 | Game modes (story) | `#modes` | Top view of the court. Pills: Solo, Versus, 2v2, Two balls, Net play, Venue. No captions. |
| 8 | One live rally (story) | `#rally` | Side and top view of a simulated rally, Pico and PC task lists and the three clocks (no code card, removed at the owner's request). Pills: Clocks, CPU shot, Predict, Auto-move, Flight, Bounce, Swing, Hit, To screen, CPU reply. |
| 9 | The four strokes (story) | `#swing` | A 2D paddle plays each stroke. Pills: Forehand, Backhand, Smash, Dink. |
| 10 | Block diagram (story) | `#pipeline` | "Wrist to court, every 5 ms." Pico and PC lanes with pictogram blocks. Pills: Sense, Fuse, Detect, Hit, Play, Render, Two paddles, Match, Train. |
| 11 | **Band: Background math** | `#bgmath` | |
| 12 | From swing to shot (story) | `#gate` | Paddle, turn-speed trace and stroke dial. Pills: Ready, Takeaway, Forward, Hit, Pace, Direction. No captions. |
| 13 | Timing windows (story) | `#timing` | "Early or late, still in play." Pills: Window, Saved, Early, Good, Perfect, Late. |
| 14 | The math, in pictures | `#math` | Nine cards, each a picture, one plain line and a "Show the equation" toggle with only the equation lines: paddle facing (Mahony filter [7]), when is it a swing, on time, how hard, which stroke, flight and bounce, aiming over the net, getting the paddle to the ball, recorded swing match (Dynamic Time Warping [8]). |
| 15 | **Band: Hardware/software tradeoffs** | `#tradeband` | |
| 16 | Tradeoffs | `#tradeoffs` | "What we gave up, and why." Six pictogram cards, then the "Why is the game on the Pico but the court on the PC?" note. |
| 17 | **Band: Patents, copyrights and trademarks** | `#patband` | |
| 18 | Patents | `#patents` | Bold Patents, Copyrights, Trademarks bullets in the owner's words. |
| 19 | **Band: Program/hardware design** | `#req3` | |
| 20 | Program and hardware | `#build` | Label Program details: "What runs where." diagram. "How the Picos talk to the PC": animated link diagram, six short bullets, centred example messages with a caption. Label What parts were tricky to write: Timing the hit first, then five more bullets. Label Hardware details: "How we built each paddle" paragraph, parts table, wiring diagram. Label Design and code used from someone else: six short bullets. Label Things we tried which did not work: five-step timeline. Label Discussion of AI use: "How we used AI" paragraph and three bullets. |
| 21 | Printed paddle | `#model` | "One print. One hinge. No screws." 2D drawing with dimensions. |
| 22 | **Band: Results of the design** | `#req4` | |
| 23 | Results | `#results` | "How it performed." Labels Test data, Speed of execution, Accuracy, each with an owner heading and paragraph. Results table (rate, missed readings, I²C errors, late game updates over 20 ms) and the stroke test table (First version, After tuning). |
| 24 | Every stroke has a shape (story) | `#strokes` | Recorded turn-speed traces. Pills: Forehand, Backhand, Smash, Dink. |
| 25 | Safety and usability | (no id) | Labels How we enforced safety ("Safety") and Usability by us and other people ("Who tried it?"). |
| 26 | **Band: Conclusions** | `#req5` | |
| 27 | Conclusions | `#conclusions` | "What we learned." Expectations and next time, standards, reuse of code and designs, and the intellectual property questions and answers. |
| 28 | **Band: Appendices** | `#reqA` | |
| 29 | Appendix | `#appendix` | A: permissions. B: program listings (`#listings`, the firmware and the two PC files, in fold-out boxes). C: schematic (`#schematic`, same wiring drawing as the hardware section). D: tasks per team member. E: references. |
| 30 | Footer | | "Pico(l)-ball · Cornell ECE 5730 · Fall 2026." |

## Where the moving parts live

- Each story's drawing is built in `report.js`, in a `story("<id>", …)` block. The pill steps (`data-at`) and captions are in `index.html`.
- Block diagram texts: `FLOW_NODES` and the step cards in `report.js`. Labels shrink to fit their box (`fitFlow`).
- Rally steps (which tasks and clocks light up): `RSTEPS` in `report.js`.
- Swing shapes data: `stroke_data.js`, made by `tools/report_assets.py`.
- The same wiring drawing appears twice (hardware section and Appendix C). Change both.
- The no-JavaScript and plain HTML versions show each story as still pictures, taken 80% of the way through each step. Picture sizes and exceptions are `SHOT_SIZE` and `SHOT_AT` in `tools/build_submission.py`. The step captions come from the pills' `data-caption`.
