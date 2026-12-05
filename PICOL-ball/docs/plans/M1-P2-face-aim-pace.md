# M1-P2 Paddle face aim and swing pace

> **Summary:** Give both players bounded control of lateral aim and flight time with the real paddle.
> **Status:** Proposal for playtesting. **Parent:** [P2 hardware tuning](../phases/M1-P2-hardware-bringup.md).
> **Next:** Owner chooses whether to try these starting values.

- Save the calibrated horizontal hitting-face direction at peak angular speed for each recognized stroke, before the visual contact blend. Use a small neutral dead zone and cap the additional lateral shift at 1 m for about 20 degrees of face rotation. Ignore heading when the face points nearly vertically. Apply in each hitter's local court frame and clamp the combined timing and face target to the playable court.
- Reuse the measured gyro power for a separate pace factor ranging from 0.90 to 1.10, with neutral power at 1.00. Combine it once with the existing rally pace at launch. Scale solved velocity by the pace factor and flight gravity by its square so the chosen apex and landing point are preserved. Assess whether the resulting top speed feels playable late in a rally.
- Include the latched face direction with the sequenced swing event for Player 2. Match the solo and desktop reference paths, with neutral aim for inputs without orientation.
- Check early/late and left/right combinations from both ends, neutral shots, low/high power flight times and landing positions, serve legality, and a physical rally with each paddle. Compare similar-timing shots while varying one input at a time.
