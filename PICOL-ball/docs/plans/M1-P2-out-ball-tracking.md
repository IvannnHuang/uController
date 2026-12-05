# M1-P2 Track incoming out-balls

> **Summary:** Keep the human player's on-screen paddle tracking incoming out-balls.
> **Status:** Installed on COM3, 2026-12-04. **Parent:** ../phases/M1-P2-hardware-bringup.md.
> **Next:** Owner checks incoming out-ball movement and unchanged scoring.

## Scope
The owner clarified that this request concerns their on-screen paddle, not the CPU. Current contact prediction rejects an out-of-bounds first bounce, causing the paddle to return toward its resting position before the ball lands.

## Proposed behavior
- Keep legal contact prediction authoritative for swing eligibility and scoring.
- Add a separate movement-only target for incoming player-side balls with no legal contact prediction: project the first landing position and constrain the paddle target to its playable movement region.
- Follow that target with the existing movement speed until the point ends; then recover normally. Keep existing movement for legal returns and serves.
- Do not expose the legal/out prediction through movement target selection. No automatic return or scoring change for out-balls.
- Apply equivalent behavior in native firmware and desktop reference. Put any new movement bounds in desktop/config.py; keep the USB schema unchanged.

## Validation
Synthetic in/out paired trajectories should both move the paddle toward the incoming ball before landing. Verify bounded movement, no illegal contact, unchanged out scoring, normal recovery and preserved serve-drop behavior. Run native parity, light tests, docs checks and desktop smoke; build and deploy after approval, then live smoke. Owner checks that early paddle movement no longer reveals an out-ball.

## Results, 2026-12-04
- Native and desktop use a separate first-landing projection only when incoming player balls have no legal contact. Existing court/reach bounds constrain movement; no new tunables or protocol fields.
- Wide and long balls move the paddle, remain unhittable and score out; tracking clears at point end. Legal contacts and serve-drop behavior remain unchanged.
- 92 tests, native build and desktop 600-frame smoke pass.
- Two deployment attempts failed with COM3 access denied despite closing game processes. Live smoke received no state. No firmware installed; stopped per two-failure rule. Owner should reconnect the board before retry.

- After owner reconnected the Pico without the probe, deployment succeeded on COM3 and live 600-frame smoke passed. Physical visual acceptance remains pending.
