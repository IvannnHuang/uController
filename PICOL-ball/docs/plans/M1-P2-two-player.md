# M1-P2 Two-player split screen

> **Summary** Add a startup mode menu and local head-to-head play with two USB Pico 2 paddles.
> **Status** Approved and implemented. Hardware acceptance pending. Parent [hardware bring-up](../phases/M1-P2-hardware-bringup.md).
> **Next step** Play a three-return rally and verify unplug/replug with both RP2040 paddles.

## What the players see

Opening run_game.bat shows two clickable choices, also selectable with keys 1 and 2: “1 Player vs CPU” and “2 Players”. Solo opens the current full-window game. Head-to-head setup identifies each paddle by board identity, assigns sides explicitly, shows each player's calibration/recenter readiness, and waits for both before starting. With one paddle connected, show which player is missing and allow returning to the menu.

The left viewport follows Player 1 and the right follows Player 2. Each camera looks over its player's baseline with the player's own paddle nearest. Both views show the same ball and point, a readable shared score and server indication. Fit each court in its viewport and support window resizing/fullscreen. Keep headless smoke entry points unattended.

## Firmware and link

Build one UF2 for both Pico W boards with the existing IMU/button wiring and motion profile. Each samples and classifies locally. Player 1's Pico simulates the match. The desktop relays Player 2's pose, readiness and timestamped swing events over the two existing USB links. Negotiate supported roles on connection. Send swings promptly, sequence and acknowledge them, and translate times into the match clock using measured clock offsets. Keep pose updates bounded so neither link blocks acquisition. Bind player slots to board identities across reconnects. On disconnect or reboot, pause, discard stale swings and require readiness before resuming.

Generalize the native game and snapshots so either human can serve, receive, score and trigger the assisted drop. Reuse court-local transforms for mirrored aim, pose, timing pull, contact and out-ball tracking. Solo retains the existing CPU and difficulty ramp. Update startup/run instructions and protocol reference.

## Verification

Use two simulated serial endpoints to check assignment, same-side duplicate rejection, clock skew, delayed/duplicate swings, disconnect and reconnect. Exercise both serving directions, first and second bounces, timing, scoring, out-balls, reset and the solo path. Render both viewports at supported sizes and check opposite perspectives, matching score and visible ball. Run light tests, docs check, solo and multiplayer smoke, and build the UF2. Flash available approved game boards and check live USB state. With both paddles attached, verify both players can serve, trade three returns, and pause/resume safely after unplugging either board. Check acquisition counters and compare local versus relayed swing latency on real hardware.

The shared UF2 builds. Native tests exercise alternating receivers, five hits and service rotation. Two synthetic USB endpoints exercise mode selection, rendering, timestamp translation, event deduplication and identity binding. Windows denied COM3 access on the deployment attempt and the subsequent read-only check. That initial installation blocker was resolved. Both RP2040 paddles now have the same multiplayer firmware. See the [December 4 checkpoint](../checkpoints/2026-12-04-two-player.md).
