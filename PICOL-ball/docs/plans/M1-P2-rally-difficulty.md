# M1-P2 Rally difficulty ramp

> **Summary:** Increase rally speed with survival time and raise the CPU miss chance so sustained returns can win points.
> **Status:** approved and implemented; physical play check pending. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Verify a long rally with the physical paddle and tune the ramp if needed.

## Player experience

Use elapsed active time within the current rally. Each new point starts at the current comfortable speed. Stationary serve waiting, pause, calibration, disconnect and point intermissions do not increase difficulty. Resetting the match resets the ramp as well. This interpretation rewards surviving exchanges without making later points permanently too fast.

Defaults, all in desktop/config.py:
- First five seconds: current 0.70 speed scale and 5% planned CPU return-miss chance.
- From 5 to 45 active rally seconds: smoothly increase speed scale from 0.70 to 1.10 and planned CPU return-miss chance from 5% to 45%.
- After 45 seconds: hold both caps. The maximum is about 57% faster than today's starting pace.
- Use one explicit capped CPU planned-miss probability, replacing the existing extra speed-based miss term. Existing shot-placement errors and physical reach can still produce misses separately.

A long rally raises the probability of winning a point; it does not guarantee a particular score or skip normal scoring. Display a compact rally-intensity indicator, current speed multiplier and CPU fatigue so the rising pressure is visible.

## Consistent physics and timing

Apply each new speed level at the next shot launch. Keep an in-flight ball's velocity and gravity fixed until its next hit, so there is no midair speed jump. Scale launch velocity and per-ball effective gravity together to preserve the target and spatial arc. Extend the existing solver and Ball copy/prediction path to share the flight's gravity; never mutate global gravity during a live rally.

Keep previews, net clearance, first bounce, AI contact, player intercept and the displayed speed consistent with the selected flight speed. Derive the predicted next-shot preview from the current ramp level. Preserve the forgiving hit windows, stationary forehand/backhand serves, live orientation and four-action detector.

Compute the CPU planned-miss probability once when a player return is launched, based on elapsed rally time at that moment. Keep seeded random behavior reproducible and visibly animate missed reach through the existing AI miss path.

## Verification

- Check ramp endpoints, monotonicity and caps; reset each point; exclude waiting and paused/disconnected time.
- Verify slower/faster flights share targets and arcs, prediction matches actual ball stepping, and mid-flight ramp changes do not change the current ball.
- Check deterministic CPU misses at specified random draws and increasing probability with rally duration; ordinary scoring still awards the point.
- Check serve and all four recorded shot profiles, existing pause/reconnect behavior, and long keyboard autoplay.
- Run the light suite, 600-frame smoke, docs checker and inspect the difficulty HUD. Then physically try a long rally.

No firmware, dependencies or recorded-capture changes are needed.

## Results, 2026-12-03
- Active flight time drives the ramp; waiting serves, pauses, disconnects and intermissions do not advance it. Each point resets it.
- Per-ball gravity is captured at launch and copied for prediction. Both shot solvers, previews and net/landing checks take explicit gravity; the global setting is never mutated during play.
- CPU miss probability is sampled once per player return. The old extra speed-based miss term was removed. HUD shows rally heat, current flight speed relative to the starting pace and the current CPU planned-miss chance.
- 78 unit tests and 600-frame smoke pass, including 120-second keyboard autoplay, endpoint/cap/reset checks, all four stroke trajectories, seeded CPU decisions, and normal scoring after a planned miss. Starting/max-level HUD screenshots inspected. Physical rally play remains pending.
