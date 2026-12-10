# Forehand and backhand recognition

> **Summary:** Reject wrist adjustments and ambiguous groundstroke matches during live play.
> **Status:** Installed on COM5 and COM6 on 2026-12-10. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Check wrist adjustments, compact strokes, and serves on both paddles.

The native matcher requires 12 degrees of accumulated rotation perpendicular to the handle or at least 45 ms of continuous acceleration change of 0.12 g or more. These initial thresholds passed synthetic tests. The existing confidence margin applies until fresh physical trials show whether tighter forehand/backhand separation is needed.

## Current behavior

The native segmenter starts from total gyro speed. A small, fast twist can cross that threshold. The matcher normalizes gyro magnitude by the segment peak, then scores the resulting gyro and acceleration traces against templates. It already penalizes peak and duration differences and rejects close scores across labels. The reported failures have not been reproduced with fresh physical trials.

Recenter uses the paddle face as the game forward direction and takes the whole pose as the template reference. Use the head-up, roughly vertical blade with the hitting face toward the screen for the current profile. Recover to that relaxed stance between strokes. An edge-on reference would change both the game axes and the template input frame.

## Proposed change

- Keep gyro speed as the segment trigger. Before accepting a forehand or backhand, check for sustained stroke motion across the segment. Evaluate angular excursion perpendicular to the paddle handle and corroborating change in acceleration in the ready frame. This should reject short twists while allowing compact strokes with clear swing evidence. Preserve live wrist orientation for aiming and display.
- Inspect forehand and backhand distances on ambiguous trials. If the existing global margin accepts side swaps, require more separation specifically between those two labels. Reject ambiguous strokes as unknown. Keep smash and dink on their existing acceptance path.
- Use the current ready pose for the first pass. Supporting an edge-on ready pose would require an explicit screen-forward reference and template collection or validation for the new convention.

## Verification

- Replay synthetic brief twists and recovery motions alongside clear and compact strokes. Verify unknowns emit no hit and that forehand, backhand, smash and dink still pass their intended cases.
- With fresh Motion Lab trials, compare false hits, side swaps, missed strokes and recognition latency. Include both serves, quick ready-pose adjustments and a three-return rally on the real paddle. Choose thresholds from those results and report the tradeoff between rejected motions and missed compact strokes.
