# M1-P2 Brief serve drop

> **Summary:** Animate a short ball drop before forehand/backhand serve contact.
> **Status:** Approved and installed on COM3, 2026-12-04. **Parent:** ../phases/M1-P2-hardware-bringup.md.
> **Next:** Owner checks physical timing for both serves.

## Behavior
- Player waits with the ball approximately 0.20 m above the existing contact height.
- A recognized forehand or backhand starts a 0.20 s accelerating downward animation, ending exactly at the existing contact point.
- Blend the paddle toward contact over the same interval; launch the serve only when the drop completes.
- Use shared SERVE_DROP_S and SERVE_DROP_HEIGHT settings in desktop/config.py.
- Preserve shot power, target solving and ordinary rally timing. Do not integrate measured IMU acceleration.
- Recognition starts the animation; alignment with the physical swing is approximate and requires owner feedback.

## Implementation
Update firmware/sdk/game.cpp and matching desktop/game/match.py behavior. Keep the existing waiting-serve state and pending gesture; no protocol change. Reset or cancelled serves restore the elevated waiting ball; pause/disconnect cancel the pending hit without a stale launch. Keep the endpoint at the existing contact height to preserve serve trajectories. Update comments that describe stationary serves.

## Validation and delivery
Add focused checks for both serve labels, no premature launch, intermediate downward movement, endpoint contact and pause/reset cancellation. Run light tests, documentation checks and desktop smoke. Build and native comparison checks depend on restoring available SDK/build tooling. Installing the revised firmware requires firmware-write authorization; this proposal requests that authorization alongside implementation approval. After installation, run live smoke and ask the owner to try both serves and judge timing. Keep recorded captures untouched.

## Results
- Both engines use a 200 ms accelerating drop from 0.20 m above contact; pause/cancel restores the waiting ball.
- 89 synthetic tests pass, including native serve cancellation and desktop/native parity; both 600-frame smoke checks pass.
- Restored SDK 2.2.0 and build tools, rebuilt the existing 33-template profile, installed UF2 on COM3.
- Physical swing alignment remains an owner check; recognition still triggers the animation.
