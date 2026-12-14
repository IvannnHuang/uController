# Final report requirements

> **Summary:** ECE5730 final report sections, the two required permission sentences and the web submission procedure, copied from the course instructions (2026-12-04).
> **Status:** Final site in [report/web/index.html](../../report/web/index.html); see [report/README.md](../../report/README.md). **Parent:** [PLAN](../PLAN.md).
> **Next:** Finish the wording edits, then package with `tools/build_submission.py`.

## Group decisions

- 2026-12-04: The group approves **both** the course website and the course YouTube channel. The report must contain these exact sentences (Appendix A):
  - "The group approves this report for inclusion on the course website."
  - "The group approves the video for inclusion on the course youtube channel."
- Leaving either sentence out costs 5 points each.

## Report sections

You may omit specific sections that are not relevant to the project.

1. **Project Introduction**
   - One-sentence "sound bite" that describes the project.
   - A summary of what you did and why.
2. **High level design**
   - Rationale and sources of the project idea.
   - Background math.
   - Logical structure.
   - Hardware/software tradeoffs.
   - Existing patents, copyrights and trademarks relevant to the project.
3. **Program/hardware design**
   - Program details. What parts were tricky to write?
   - Hardware details. Could someone else build this from what you have written?
   - Specifically reference any design or code used from someone else.
   - Things you tried which did not work.
   - Thorough discussion of AI use.
4. **Results of the design**
   - Any and all test data, scope traces, waveforms, etc.
   - Speed of execution (hesitation, flicker, interactiveness, concurrency).
   - Accuracy (numeric, music frequencies, video signal timing, etc).
   - How you enforced safety in the design.
   - Usability by you and other people.
5. **Conclusions**
   - Analyse the design in terms of how the results met your expectations. What might you do differently next time?
   - How did the design conform to the applicable standards?
   - Intellectual property considerations:
     - Did you reuse code or someone else's design? Did you use anyone else's IP?
     - Did you use code in the public domain?
     - Are you reverse-engineering a design? How did you deal with patent/trademark issues?
     - Did you have to sign a non-disclosure agreement to get a sample part?
     - Are there patent opportunities for the project?

## Appendices

- **Appendix A (permissions), required:**
  - Course page: one of "The group approves this report for inclusion on the course website." / "The group does not approve this report for inclusion on the course website."
  - Course YouTube channel: one of "The group approves the video for inclusion on the course youtube channel." / "The group does not approve the video for inclusion on the course youtube channel."
  - Each sentence is a new Cornell requirement; missing one loses 5 points. The instructor suggests opting in if you will ask for a recommendation.
- Commented C and other program listings.
- Schematics for any hardware external to the Pico board (free software: expresspcb.com).
- The specific tasks carried out by each team member.
- References: data sheets, vendor sites, code/designs borrowed from others, background sites/papers.

## Submission procedure

1. Put all web page files in one directory named with the group's concatenated netids, e.g. `vha3_brl4`.
2. Filename case must match the hyperlinks exactly (`PNG` and `png` differ).
3. Filenames: only letters, digits and underscores (no spaces, no punctuation).
4. All links must be relative to the main page.
5. ZIP the directory.
6. Open it on a partner's computer and on as many operating systems as possible to check rendering.
7. Upload it to the Cornell Box link Hunter provides.

`tools/build_submission.py` checks the file names, builds the folder and the ZIP in `report/submission/main/` (the one to submit), plus no-JavaScript and plain HTML backups in `backup/` and `backup_plain/`. Items 6–7 stay manual.
