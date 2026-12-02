"""Run on the Pico with MicroPython to check the GP15 calibration button."""

from machine import Pin
from time import sleep_ms, ticks_diff, ticks_ms


BUTTON_GPIO = 15
DEBOUNCE_MS = 30


def check_button():
    """Print debounced transitions; this does not calibrate the IMU yet."""
    button = Pin(BUTTON_GPIO, Pin.IN, Pin.PULL_UP)
    stable = button.value()
    candidate = stable
    changed_at = ticks_ms()
    print("GP15 (physical pin 20): button + series resistor to GND")
    print("Expected: released=1, pressed=0. Ctrl-C stops this check.")
    print("Initial state:", "released" if stable else "pressed")
    while True:
        value = button.value()
        now = ticks_ms()
        if value != candidate:
            candidate = value
            changed_at = now
        elif candidate != stable and ticks_diff(now, changed_at) >= DEBOUNCE_MS:
            stable = candidate
            print("Button released" if stable else "Button pressed")
        sleep_ms(5)


if __name__ == "__main__":
    check_button()
