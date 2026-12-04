# M1-P2 Paddle animation and controls

> **Summary:** Keep the rendered paddle visible, show its full orientation, and make keyboard and live IMU direction checks available from the demo launcher.
> **Status:** approved and implemented on 2026-12-03. **Parent:** [M1-P2 hardware bring-up](../phases/M1-P2-hardware-bringup.md).
> **Next:** Verify the displayed motion against deliberate physical paddle movements.

## Current behavior

- The paddle follows the game contact point. At a near-side reach-limit contact, its projected geometry can fall entirely below the viewport. A projection check at court-side X, Y = -7.6 m, and Z = 0.9 m put the paddle between screen Y = 806 and 897 in a 720-pixel viewport.
- The live renderer receives the normal used for aiming. The aim model flips an away-facing normal toward the net, so a physical 180-degree turn can appear as the same face direction. The remount measurements establish +Z as the face direction and -X as handle to head.
- The demo mouse overwrites aim every frame. Space emits a swing event and raises the swing meter, and the demo has no visible swing motion. C and R currently do nothing in the demo.

## Changes

1. **Viewport framing.** Fit the projected face, handle, and orientation indicator inside the visible court area. For an off-screen contact, move the rendered paddle by the smallest screen-space offset that keeps the whole shape visible. Keep the court contact point and ball physics at their world positions. Retain auto-alignment to the incoming ball.
2. **Physical orientation.** Pass the signed, fused face normal and handle-to-head vector to the renderer in the recentered court frame. Use distinguishable paddle faces and a visible handle to show rotation, including roll and which face is visible. Keep the existing shot aim and backswing checks on their current paths. In live mode the Pico orientation drives the motion. In keyboard mode apply a short angular swing whose head moves toward the net, then returns to the commanded pose. Use the same paddle geometry in both modes.
3. **Keyboard controls.** Keep mouse and click available in the hardware-free demo. Arrow keys adjust yaw and loft, Q/E roll the paddle, and Space swings (Shift for a hard swing). Let keyboard aim persist until the user moves the mouse. Enter starts play, Backspace resets the match, C starts stationary gyro calibration in live mode, and R recenters the live paddle or resets the demo paddle to neutral. F1 toggles diagnostics. Show the controls available for the active input mode in the game.
4. **Demo launcher.** Make `run_demo.bat` start keyboard mode with the orientation diagnostics visible. Add an explicit live mode via `run_demo.bat --live --port COM20` for comparing the physical paddle and its on-screen motion through the same renderer. Show signed face and head vectors in the diagnostics. Keep `run_game.bat` as the normal live launcher.

## Verification

- Reproduce the projection case at both near-side court edges. Check the entire visible paddle area at low contacts, at extreme aim and roll, and at ready pose. Confirm the render offset leaves the contact point and timing intact.
- Check that left/right aim, tilt, roll, both faces, and forward swing motion are distinct in the demo. Confirm that the visual face can point away while shot aim continues to use the court-facing direction.
- Exercise keyboard aim, swing, neutral reset, match reset, and the batch launch modes. Run the unit tests, 600-frame headless demo smoke check, and docs check.
- On COM20: keep the paddle still and press C, hold the ready pose and press R, then turn left, tilt up, twist the handle, and make a forward swing. Compare the visible paddle and aim to those motions and confirm it stays visible on a deep ball.

## Results

- Reproduced and covered deep contact clipping at both court edges and three rolls. The projection test verifies that fitting translates these poses without changing their projected dimensions.
- All 38 unit tests, the 600-frame batch-launch demo smoke test, and the docs check passed. A scripted demo run exercised keyboard aim, roll, swing, start, match reset, neutral reset, and return to mouse aim.
- The live batch launch displayed a ready paddle and a 100 Hz USB stream on COM20. Deliberate physical direction and deep-rally checks are pending.
