# M1-P2 Out shots and net play

> **Summary:** Badly timed or off-center hits can go wide, long or into the net. Short balls draw both players to the kitchen line, where balls above the net are volleyed for fast mid-air exchanges.
> **Status:** Approved (D1-D5 as recommended) and implemented 2026-12-10 in both engines; installed on COM5 and COM6 the same day. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** A physical rally with volleys and deliberate mis-hits.

## Results (2026-12-10)
- Light tests (124) and the 600-frame smoke test pass. Native and desktop engines agree on spray targets, volley plans, scores and the autoplay game. The Pico W build `logs/sdk-build-net-play` passes; its config fingerprint matches the desktop.
- Simulated player, 400 points per timing spread (s.d. 0.08 / 0.15 / 0.25 s):
  - average rally 10.6 / 10.4 / 9.2;
  - about one player volley per point;
  - player OUT or NET in 0 / 5 / 35 points;
  - no miss from a well-timed swing.
- Frames inspected: the player waits at the kitchen line after a dink, and both sides volley at their lines.

## Deviations found while testing
- **Paddle keeps pace in the late window.** It used to follow the ball at a fixed 5 m/s, so drives left reach about 0.14 s after contact. About half of the simulated well-timed swings ended as MISSED; this predated the change. It now tracks at ball speed after contact, so a late swing is graded and sprays long.
- **Net-clearance margin of 3 cm** (`NET_CLEAR_MARGIN`). The stepped flight runs about 1 cm below the analytic arc, so the new flat shots clipped the net while the check said they cleared.
- **Short landings move both sides in.** Dinks from the baseline arc high and are met deep, so the landing point (not the contact point) decides net play.
- **Late volley swings may play the ball after its legal bounce.**
- **`SPRAY_LONG` is 3 m, not 2 m**, so a late Rescue lob can pass the baseline.
- The firmware fingerprints from before this change stay accepted, so the installed image still renders.

## Revision: wider angles (owner request, 2026-12-10)
- Stronger timing pull: `STROKE_TIMING_PULL` 4 -> 7 m/s. Perfect/Good may reach `SAFE_SIDE` (0.3 m inside the sideline) instead of a third of the width.
- More sideways spray (`SPRAY_SIDE` 2.5 -> 3.5 m), so EARLY/LATE hits beyond about 0.3 s go out wide. Perfect/Good still never go out (D1 kept).
- The SAVED! lob still aims at the middle, so it can land in after an out-going LATE.
- CPU drives and deep shots aim within +/-2.8 m (was 2.4).
- Simulated player, own-OUT points per 400 at s.d. 0.08 / 0.15 / 0.25 s: 0 / 60 / 206 (was 0 / 5 / 35).
- 124 tests pass. `logs/sdk-build-wide-angles` installed on COM5 and COM6 (2026-12-10).

## Files (ownership)
Claude changes only:
- `firmware/sdk/game.*`
- `desktop/game/*`
- `desktop/config.py`
- `tests/test_contact.py`, `tests/test_sdk.py`, `tests/native_probe.cpp`, and a new `tests/test_net_play.py`
- this plan and the status docs

The ball-spin graphics brief for Codex ([M1-P2-ball-spin-codex.md](M1-P2-ball-spin-codex.md)) owns the rendering files. Nothing here touches `desktop/render.py`, `desktop/court_art.py` or any new ball-art module. Figures and paddles already follow the game positions, so net play needs no renderer change.

## Today
- Every return is forced in:
  - the lateral target is clamped to the middle two thirds of the court;
  - the apex is raised until the ball clears the net;
  - Rescue lobs always land in.
- The paddle snaps to the ball center at contact, so position never matters.
- Every shot must bounce before it is hit (`bounced == 1`). Both players stay near their baselines (`PLAYER_Y` -6.2, `AI_Y` 6.0).

## A. Out shots: timing and position decide the result
- **Error amount `q`:** 0 inside the Good window, rising to 1 at the outer Rescue edge.
- **Position error `p`:** the ball's offset from the paddle center at contact, divided by the reach limit. The paddle follows at a limited speed, so wide balls are met off-center instead of snapped. When `p` is small the paddle still centers on the ball as today.
- **Spray = max(q, p):**
  - Lateral: the existing timing pull is no longer clamped to the middle third. It may reach the sideline plus 1.5 m, so a late forehand can go wide.
  - Depth: late or off-center contact adds up to 2 m of length, so hard, late hits can pass the baseline. Early contact lowers the apex.
  - Net: the net-clearance loop runs only while spray is under 0.5, so very early or edge hits can find the net.
- Perfect and Good never go out, which keeps the game learnable. Rescue becomes a pop-up that usually lands in but can sail long at the window edge.
- Results are deterministic, not random, so players can learn the cause. The physics step already scores OUT and NET for the hitter.

## B. Net play: short balls lead to volleys at the kitchen line
- **Positions:** each side is either back (baseline) or at the net (kitchen line, |y| = 2.13 + 0.35 m). No IMU position is used; movement is automatic.
- **Move up:** after hitting a short ball (target inside the kitchen + 1.0 m, such as dinks), or when receiving one.
- **Move back:** when a lob passes the volley plane higher than `VOLLEY_MAX_Z` (2.0 m). The ball is then played after its bounce, as today.
- **Two-bounce rule:** the serve and the return must bounce. From the third shot on, a side at the net plans a volley instead of a bounce contact.
  - The volley point is where the incoming ball crosses that side's volley plane at a reachable height (0.35-2.0 m), before it bounces.
  - Balls that would cross lower than that bounce in the kitchen and are played after the bounce, giving dink exchanges.
- **Volley shots:** a new `volley` profile with a short, low target (opponent's feet, y 2.5-5.0 m) and a flat apex just over the net. Strong swings on high balls use the smash profile as a put-away. Timing zones, the ring and the swing buffer work unchanged on the volley contact time.
- **Rules kept:** no volley contact inside the kitchen. Contact points over the kitchen are fine; the player stands at the line, as in real pickleball.
- **CPU:** the same position logic, volleys with its current reach and miss chance, and a small extra miss chance on hard volleys.
- **Two-player:** works unchanged, because each flight is simulated in its receiver's frame.

## Risks
- Volley flights are short, about 0.5-0.8 s. The 0.8 s early window can hold a recovery swing from your own last shot. Mitigation: drop buffered swings older than the opponent's hit.
- Faster exchanges raise latency sensitivity; the 50 ms display-lag offset is still an estimate.
- Firmware changes need a reflash of both paddles (approval at that time).

## Verification
- Native and desktop parity tests:
  - Good/Perfect always land in;
  - late OK/Rescue sprays wide or long by the expected amount;
  - very early edge hits can net;
  - off-center wide contact sprays.
- Volley tests:
  - the serve and return must bounce;
  - a dink brings both sides to the net;
  - balls above the net are volleyed before the bounce;
  - a lob sends the side back;
  - no swing means a miss.
- Light tests, 600-frame smoke, Pico W build, docs check, then a physical rally.

## Owner decisions
| # | Question | Recommendation |
|---|---|---|
| D1 | Can Perfect/Good ever go out? | No; only OK/Rescue and off-center hits |
| D2 | Out results deterministic or random? | Deterministic |
| D3 | Volleys from the kitchen line (real rule) or inside the kitchen (arcade)? | Kitchen line |
| D4 | Enforce the two-bounce rule? | Yes |
| D5 | Should the CPU come to the net and volley too? | Yes |
