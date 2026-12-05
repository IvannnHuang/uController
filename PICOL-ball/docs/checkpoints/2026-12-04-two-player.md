# December 4 two-player checkpoint

> **Summary:** Two RP2040 Pico W paddles on USB, measured on the installed December 4 firmware.
> **Status:** Bench checks complete. Parent [M1-P2](../phases/M1-P2-hardware-bringup.md).
> **Next:** Measure physical swing latency, both serving directions, three-return rallies and disconnect recovery.

## Bench results

Both boards had a real MPU-6050 attached. Two instances of `tools/monitor_sdk.py` ran concurrently for 60 seconds with `--benchmark`, one per port. The stimulus was synthetic. COM5 ran recognition and automatic rallies. COM6 entered benchmark mode while assigned the controller role, exercising acquisition and recognition with its local match update disabled.

| Board | Sample rate | Missed intervals | I2C errors | Game overruns | Valid snapshots |
|---|---:|---:|---:|---:|---:|
| Paddle 1, COM5 | 199.66 Hz | 1 | 0 | 0 | 1,150 |
| Paddle 2, COM6 | 200.38 Hz | 0 | 0 | 0 | 1,164 |

Each reader discarded one partial JSON line on opening its stream. Raw reports are available locally in `logs/2026-12-04-COM5-stress.json` and `logs/2026-12-04-COM6-stress.json`.

A separate 10-second check negotiated live host/controller roles and queued 194 controller pose updates over USB. At the last snapshot the host had acknowledged all but the latest command. It used the setup state without injecting swings. When a game window acquired the ports, the first link/display check could not connect. Closing it allowed the relay and the 600-frame COM5 display check to pass. The keyboard 600-frame smoke check and all 99 synthetic tests passed.

## Gameplay at this checkpoint

- The startup menu offers solo and local two-player. Split screen shows opposing baseline views, shared score, serving player and individual stroke timing. Player 1 simulates the shared match on COM5.
- Both paddles use 33 templates, with shape tolerances widened by 10%. Forehand/backhand serves use a 200 ms drop. The paddle tracks wide and long incoming balls until the point ends.
- Rally peaks are eligible from 610 ms early to 560 ms late while the ball is playable. Perfect requires timing within 45 ms. Every non-Perfect return uses the signed timing offset for placement (early left and late right from the hitter's view). Assisted serves give no automatic Perfect.
- Flight pace rises from 5 to 45 active rally seconds. Solo CPU planned misses rise from 5% to 50% across that interval. Each point resets the ramp.
- Direct face-angle aiming and extra per-shot pace are [proposed](../plans/M1-P2-face-aim-pace.md). Independent recognition accuracy, end-to-end physical latency and new-player acceptance are still unmeasured.
