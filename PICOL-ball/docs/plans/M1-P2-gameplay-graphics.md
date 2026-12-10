# M1-P2 gameplay graphics polish

> **Summary:** Smooth the player silhouettes, fit the headbands to the heads and give the court and players more depth.
> **Status:** Approved and implemented. **Parent:** [M1-P2 hardware bring-up](../phases/M1-P2-hardware-bringup.md).
> **Next:** Check the new artwork during live play on the demo display.

## Current frame

The keyboard demo at 1280 by 720 shows the near player's band as a straight horizontal bar crossing a round head. The rear-view hair is offset from the head center, but the band is centered on the head. The net and court already render at twice display resolution and downsample once. Most moving figure details draw directly at output resolution, including narrow strokes and filled ellipses. The torso, hair and limbs have mostly uniform fills. Both multiplayer views call the shared figure renderer.

## Changes

1. Draw each head, hairline and band together at higher resolution in a transparent local surface. Curve and clip the band around the visible head, with distinct front and rear views. Smoothly downsample to projected size. Cache reusable artwork to limit work per frame.
2. Give the existing characters rounded shoulders, tapered limbs, shaped shoes and a shaded torso. Use one light direction across hair, clothing, paddle rim and ball. Keep the animated hand attached to the projected grip through movement and contact.
3. Add grounded contact shadows, subtle court lighting and shaded net posts using the cached static court layer where possible. Preserve strong contrast around the ball and timing ring, especially on the far half of each two-player view.

## Verification

Compare the same game state before and after at native size in solo and split-screen. Inspect the band around both temples, the far figure at its smallest size, the arm during a hit, the net overlap and the timing ring. Measure draw time against the current renderer on the same machine. Run the light tests, the 600-frame smoke test and the documentation checker. Use the existing Pygame renderer and camera.

## Results

Solo and split-screen now draw cached shaded player artwork with fitted curved headbands, articulated arms, shaded pickleballs, softer contact shadows and a mesh net. The 114 light tests and 600-frame smoke run passed. Matched 1280 by 720 headless ready-state draws took a median of 0.89 ms solo and 1.32 ms split across 100 draws after warmup, compared with 0.71 and 1.18 ms before. Physical-display play testing remains open.
