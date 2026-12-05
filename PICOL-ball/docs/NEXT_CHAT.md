# Next chat handoff

> **Summary:** Resume physical acceptance of the two-paddle Pico W game.
> **Status:** M1-P2 in progress. Parent [status](STATUS.md).
> **Next:** Read the [December 4 benchmark](checkpoints/2026-12-04-two-player.md) and the [physical checklist](phases/M1-P2-hardware-bringup.md).

Launch `run_game.bat --port COM5 --port2 COM6`, select Two Players, hold both paddles still to calibrate, recenter with R, and start with Enter. Each board recognizes its own swings. COM5 owns the ball and score, and the PC relays COM6 events and renders both views. The solo mode still supports Motion Lab.

Try both serve directions, a three-return rally, early/late placement from each end, and pause/recovery after a USB disconnect. Time five minutes of play and measure physical swing-to-screen latency. Independent gesture accuracy and new-player acceptance remain open. Paddle-face aiming and a separate per-shot pace control are [proposed](plans/M1-P2-face-aim-pace.md).
