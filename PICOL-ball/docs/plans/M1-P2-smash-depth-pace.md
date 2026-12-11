# M1-P2 Deep smashes and swing pace

> **Summary:** A smash hit from deep in the court flies long only when swung too hard (revised 2026-12-10; it used to always net). The paddle's swing acceleration (pace) makes shots faster and deeper.
> **Status:** Approved (D1-D4 as recommended) and implemented 2026-12-10 in both engines; installed on COM5 and COM6 the same day. Revision R1 (owner request, same day) installed from `logs/sdk-build-smash-overhit` on COM5 and COM6 the same day. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md); extends [out shots and net play](M1-P2-out-shots-net-play.md).
> **Next:** Physically compare soft and snappy swings, and smashes from the back and at the net.

## Results (2026-12-10)
- 129 light tests (5 new in `tests/test_smash_pace.py`), the 600-frame smoke test and the Pico W build pass. Native and desktop agree on targets, apex, speed and outcome for smash depth and pace. The relay test carries acceleration.
- **Simulated player** (timing s.d. 0.12 s, 400 points per case):
  - soft swings (0.3-0.8 g): median 29 km/h;
  - snappy swings (2-3 g): median 36 km/h (90th percentile 43), with no more OUT calls;
  - with 15% smashes, mostly from the back: 146 points end in NET.
- The installed image's fingerprint stays accepted until the reflash.

## Revision R1 (2026-12-10, owner request): overhit, not net
- **Problem:** the owner, at the net, was lobbed deep and lost a PERFECT smash into the net. A grid of 4536 simulated PERFECT smashes netted only from |y| 4.6 m back: rule A, which ignores timing. Forehands at the back were also often labeled smash, so they netted too.
- **Rule now:** `deep` (same 4.5-5.8 m ramp, `SMASH_DEEP_Y`) times how far pace exceeds `SMASH_OVERHIT_PACE` 0.85 (about 2.2 g, the top of recorded swings) pushes the target up to `SMASH_OVERHIT_LONG` 2.5 m long, after the Perfect/Good clamp. The net assist stays on. Only the smash profile (contact above 1.4 m) is affected; Rescue lobs ignore it. `shots.overhit` mirrors `Game::resolve`.
- **Detection:** the smash direction sector is narrowed from -135..-55 deg to -125..-65 deg, so a forehand swung up to 65 deg downward stays a forehand.
- **Check:** 560 simulated Perfect/Good smashes (y -0.8..-6.4, 0.3-3 g): 0 net; out only from 5.2 m back at 2.3 g or more. 154 light tests, smoke in all modes and the Pico build pass.
- Rule A below is superseded and kept for the record.

## Before R1
- **Smash:** the smash label (a downward swing) uses the smash profile when contact is above 1.4 m, and is a forehand otherwise. Where it is hit from does not matter.
- **Acceleration:** each swing carries its peak dynamic acceleration `|R*a - g|`, a magnitude that is never integrated. It only feeds `power`, as half of the blend, and power sets depth along the stroke profile. The apex, and so the speed, is fixed per profile.
- **Player 2:** relayed swings carry label, time, power and peak, but not acceleration.

## A. Deep smash goes into the net (superseded by R1)
- Depth share `deep` runs from 0 at |contact y| 4.5 m to 1 at 5.8 m. The baseline is 6.7 m, and the usual contact is about 6.2 m.
- For a smash label, the apex is pulled toward the contact height and the target toward 1 m past the net, by `deep`. The net assist is off whenever `deep > 0`.
- At full depth, the ball always hits the net; mid-court smashes may clip it; smashes at the kitchen line (volleys) are unchanged.
- This applies to every timing grade, because it is a shot-choice error and not a timing error.
- **Risk:** a forehand misread as a smash at the baseline will also net. The direction rule labeled 60/64 recorded swings correctly, so expect about one surprise per 15 strokes.

## B. Pace from paddle acceleration
- Pace runs from 0 at 0.6 g to 1 at 2.5 g of swing acceleration (tune).
- **Deeper:** pace adds up to 1.2 m of depth. Perfect/Good stay clamped 0.3 m inside the baseline.
- **Faster:** pace removes up to 60% of the apex above the lowest arc. The net assist still raises it until the ball clears for Perfect/Good, so a fast shot still clears the net.
  - A full-pace forehand goes from about 6.6 m/s to about 10 m/s horizontal.
  - The HUD km/h shows the difference.
- Dinks and SAVED! lobs ignore pace.
- **Reward:** the CPU misses more often on fast balls, up to +15% from 8 to 11 m/s. Speeds are measured relative to the current rally speed-up.
- **Player 2:** the swing acceleration is added as a sixth snapshot event value and a twelfth peer value. Older desktops and firmware treat it as missing (pace 0), so nothing breaks; both paddles need the new image.

## Files
Same set as the net-play plan:
- `firmware/sdk/{game,core}.*` and `main.cpp` (event and peer field);
- `desktop/game/*`, `desktop/config.py`;
- `desktop/paddle.py` (`Swing.accel`), `desktop/duel.py` (relay), `desktop/audio.py` (event length);
- tests.

Nothing in the Codex ball-spin files.

## Verification
- Parity tests:
  - a baseline smash nets for every grade;
  - a kitchen-line smash does not;
  - a mid-court smash lies between the two;
  - pace raises speed and depth, and Perfect/Good still land in at full pace;
  - the relay carries acceleration.
- Simulated-player run, light tests, smoke, Pico build, then a physical check with soft versus snappy swings.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | Deep smash nets even with Perfect timing? | Yes; shot choice, not timing |
| D2 | Where does "deep" start? | Nets from 5.8 m; partial from 4.5 m |
| D3 | Pace from acceleration alone (power keeps its gyro+accel blend)? | Yes |
| D4 | CPU misses more on fast balls? | Yes, up to +15% |
| R1 | Deep smash: always net, or long only when too hard? | Owner: long only when too hard; narrower smash sector |
