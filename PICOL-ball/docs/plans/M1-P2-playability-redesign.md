# M1-P2 Playability and interface redesign

> **Summary:** Raise the court in the window, soften low-power returns, and improve the pygame interface and controls.
> **Status:** approved and implemented. **Parent:** [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Owner checks gentle and firm swings and confirms the corrected direction.

## Findings

The current camera projects the near baseline at screen Y = 813 in a 720-pixel window. A deep, low contact projects at Y = 932. Minimum-power neutral hits launch at about 10.1 m/s and fly for 0.99 seconds. The fixed apex keeps flight duration almost constant across power levels.

## Proposed changes

The simulation reconstruction below is the first implementation step. Camera, shot tuning, and interface changes follow it.

### Shared contact and motion

- Replace the independent screen-space paddle fitting with camera framing that shows the reachable play area. Draw the ball and paddle through the same camera from their world positions.
- Define the paddle position at the center of its hitting face. At impact, place the ball center one ball radius from that surface, including paddle thickness. Use this position for the outgoing trajectory, flash, and trail.
- Guide the paddle smoothly toward a reachable predicted intercept. Accept an in-window swing as an intent to hit, then resolve the contact when the ball reaches the paddle. Handle late-arriving USB events using the swing timestamp and a bounded contact tolerance. Award a hit only once and only after the required bounce.
- Drive approach, contact, and recovery from one match contact event. Hold the contact pose through the visible impact before recovering. Eliminate the current immediate position snap followed by movement toward the ready position in the same update.
- Use one corrected orientation for the rendered paddle, shot aim, and aim preview. Apply the user-requested reversal consistently, derive aim at the swing peak, and verify forward/backward swing classification against that mapping.
- Keep auto-alignment based on the game ball and the paddle's orientation and swing inputs. Mark unreachable balls as misses.

### Framing, response, and interface

1. Move the court higher in the composition and pull the camera back. Start with camera position (0, -14.3, 5.9), target (0, 0.3, 0), and 54-degree field of view. This projects the near baseline at approximately Y = 560 and the deep contact at Y = 598. Reserve the bottom area for controls and shot feedback. Verify the full paddle at extreme poses.
2. Make the low end of the swing-power curve gentler, using a configurable nonlinear response. Give gentle returns a shorter landing target and a higher arc to reduce horizontal speed. Initial target is about 7 m/s horizontal speed and at least 1.25 seconds of flight for a neutral soft return. Keep harder swings progressively deeper and faster. Recompute the launch velocity from the target and flight arc, and use the same solver for previews.
3. Add light, time-based smoothing and a small neutral dead zone to live aiming. Sample the processed aim at the swing peak for shots. Expose all gains and thresholds in desktop/config.py. Verify small hand movements produce gradual changes and that deliberate swings remain responsive.
4. Redesign the pygame screen with a restrained navy background, blue court, clear white lines, and a bright ball with a readable shadow. Place score and rally information at the top. Put connection and calibration status beside the score. Use the bottom margin for aim, recent shot strength, and actionable controls. Keep detailed sensor diagnostics behind F1.
5. Provide visible buttons with keyboard equivalents for Start, Pause, Calibrate, Recenter, and Reset. Preserve keyboard demo aiming, roll, and swings. Show one relevant instruction while calibrating or waiting for a ready pose. Prevent UI clicks from also triggering demo swings. Pause and resume must preserve ball position and contact timing.
6. Keep run_demo.bat usable for both keyboard and live COM20 checks. Label the active mode clearly. Check the live animation correction against aim and preview, and document any remaining physical direction discrepancy explicitly.

## Acceptance checks

- Inspect consecutive frames before, during, and after impact. The ball touches the visible face before leaving it, and the flash and outgoing trail begin at that contact.
- Exercise early, on-time, late, duplicate, and delayed swings. Confirm exactly one hit or an explained miss, including low and deep contacts and both paddle faces.
- The complete court and deep-contact paddle fit above the bottom controls at 1280 by 720 and fullscreen scaling.
- Measure soft, medium, and hard returns through the actual match path. Verify increasing power increases depth and that soft shots travel visibly slower than the current baseline.
- Verify preview and first-bounce agreement, net clearance, lob response, swing timing, and a synthetic three-return rally.
- Exercise keyboard and mouse buttons, calibration, recenter, match reset, and pause/resume. Confirm current controls and live reconnect still work.
- Run the unit suite, 600-frame demo smoke test, docs check, and inspect screenshots of ready, active rally, and diagnostics states.
- Open the live demo for the owner to compare gentle and firm swings and confirm direction and comfort. Record measured software results separately from physical confirmation.

## Implementation results

- Follow-up correction: rotation pivots at the grip bottom, using a shared face-position transform for drawing and contact. Removed the 350 ms post-hit display-pose hold and reduced filtering to 12 ms. A four-second COM20 check observed 396 samples, 10 ms median and 16 ms maximum arrival spacing, with zero missed sensor samples. Motion-to-screen latency still needs physical measurement.

- Camera framing places the near baseline around Y = 542 with space for the bottom controls. Paddle and ball share world-space projection.
- Accepted swings wait until the intercept and a reachable ball. The face center and ball surface meet at contact, followed by a 100 ms hold and recovery. Timestamp age and duplicate-event checks gate contacts.
- Low-power horizontal speed is approximately 7 m/s with 1.26 seconds of flight. Live aim, preview, and filtering use the corrected orientation.
- Added clickable game and calibration controls, P pause/resume, a clearer score and connection display, and optional F1 diagnostics.
- 45 tests passed, including contact alignment, stale swings, duplicate hits, pause timing, power response, and live aim direction. A 3600-frame smoke run completed and controls were exercised through the event loop. Physical rally acceptance is pending.
