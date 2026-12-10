# Edge-on ready pose and motion training

> **Summary:** Use an upright, edge-on paddle at recenter and collect a separate profile from that stance.
> **Status:** Candidate installed on COM5 and COM6 for two-player testing on 2026-12-10. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Check the signed normal, compact strokes, both serves and a three-return rally. Held-out replay recognized 7 of 8 strokes, with one missed forehand.

## Ready pose and court axes

Hold the paddle in front with the head up and the thin edge toward the screen. For the current right-handed setup, point the marked hitting face (sensor -Z) toward the player's right. The two edge-on orientations differ by 180 degrees. The IMU cannot determine which edge points toward the screen on its own, so the recenter prompt must identify the face direction.

Set court right to the signed face normal, court up to the paddle head, and court forward to up crossed with right. Use the same convention in the Pico and desktop live paths. The physical ready pose should appear edge-on in the court and Motion Lab. Contact animation should still turn the blade to meet the ball, then blend back to the live wrist pose. Verify both paddles' local viewpoints and update the recenter prompts and instructions.

## Recording and deployment

- Keep the existing face-forward captures and profile. Tag new trials and profiles with the edge-on ready convention and use a separate local training directory with no bundled seeds. Keep the inverse of the measured ready quaternion as the motion feature reference in both runtimes. A physical edge-on recenter and new trials produce the matching input for inference.
- Make edge-on recording available through the existing native raw-stream path before installing the new gameplay firmware. Check that fresh trials keep their labels and counts after restart. Keep the existing gameplay available while collecting.
- Record eight or more examples of each live stroke: forehand, backhand, smash, and dink. Start and recover edge-on on every trial. Include compact strokes and normal-paced strokes. Record idle, wrist twists, backswing, and recovery as negative examples. Use separate validation trials from both paddles and check side swaps, missed strokes, false hits, and latency. Verify the Pico stroke check with the new profile as part of acceptance.
- Build the Pico W game with the new profile and verify the desktop/firmware convention match before installation. Flashing either paddle requires explicit authorization. Reconnect both boards, recenter, check both serves and attempt a three-return rally.

## Software checks

Test the edge-on pose, signed turn and tilt, temporary loss of readiness, contact blend and mirrored court views. Verify that face-forward trials cannot populate the edge-on profile and the firmware builder accepts a matching profile. Run light tests and a desktop smoke check. Physical dataset collection requires a player holding the paddle.
