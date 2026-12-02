"""MicroPython MPU-6050 USB stream. Run on Pico 2; optionally save as main.py.

SDA GP8, SCL GP9, active-low button GP15. Desktop performs calibration.
Register/scaling reference: Adafruit's MPU6050 driver and TDK register map.
"""
import json
import struct
from machine import I2C, Pin
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms


class MPU6050:
    def __init__(self, bus):
        self.bus = bus
        self.address = None
        for address in (0x68, 0x69):
            try:
                if bus.readfrom_mem(address, 0x75, 1)[0] == 0x68:
                    self.address = address
                    break
            except OSError:
                pass
        if self.address is None:
            raise OSError("MPU-6050 identity not found at 0x68/0x69. Check GP8/GP9 and power.")
        self.configure()

    def configure(self):
        """Restore volatile settings after startup or sensor-only power loss."""
        bus = self.bus
        # Wake, PLL X gyro clock; DLPF enabled; sensor output at 50 Hz.
        bus.writeto_mem(self.address, 0x6B, b"\x01")
        sleep_ms(100)
        bus.writeto_mem(self.address, 0x1A, b"\x03")
        bus.writeto_mem(self.address, 0x19, b"\x13")
        # Wide ranges for paddle motion: +/-16 g, +/-2000 degrees/second.
        bus.writeto_mem(self.address, 0x1C, b"\x18")
        bus.writeto_mem(self.address, 0x1B, b"\x18")
        sleep_ms(100)

    def read(self):
        raw = self.bus.readfrom_mem(self.address, 0x3B, 14)
        if raw == b"\x00" * 14:
            # A sensor-only reset leaves the Pico running but the IMU asleep.
            if self.bus.readfrom_mem(self.address, 0x6B, 1)[0] & 0x40:
                self.configure()
                raw = self.bus.readfrom_mem(self.address, 0x3B, 14)
            if raw == b"\x00" * 14:
                raise OSError("IMU returned all-zero registers; check sensor power/connection.")
        ax, ay, az, temp, gx, gy, gz = struct.unpack(">hhhhhhh", raw)
        return ([ax/2048, ay/2048, az/2048],
                [gx/16.4, gy/16.4, gz/16.4], temp/340 + 36.53)


def emit(kind, message):
    print(json.dumps({"v": 1, "type": kind, "message": message}))


def stream():
    try:
        bus = I2C(0, sda=Pin(8), scl=Pin(9), freq=100_000)
        sensor = MPU6050(bus)
        button = Pin(15, Pin.IN, Pin.PULL_UP)
    except OSError as exc:
        emit("error", str(exc))
        return
    emit("status", "MPU-6050 ready: 50 Hz, +/-16 g, +/-2000 deg/s. GP15 calibrates in desktop GUI.")
    previous = ticks_ms()
    deadline = previous
    elapsed = 0
    candidate = stable = button.value()
    changed_at = previous
    while True:
        now = ticks_ms()
        elapsed += ticks_diff(now, previous)
        previous = now
        value = button.value()
        if value != candidate:
            candidate = value
            changed_at = now
        elif ticks_diff(now, changed_at) >= 30:
            stable = candidate
        try:
            accel, gyro, temp = sensor.read()
            print(json.dumps({"v": 1, "type": "imu", "t_ms": elapsed,
                              "accel_g": accel, "gyro_dps": gyro,
                              "temp_c": temp, "button": stable == 0}))
        except OSError as exc:
            emit("error", "IMU read failed: " + str(exc))
            sleep_ms(250)
        deadline = ticks_add(deadline, 20)
        delay = ticks_diff(deadline, ticks_ms())
        if delay > 0:
            sleep_ms(delay)
        else:
            deadline = ticks_ms()


if __name__ == "__main__":
    try:
        stream()
    except KeyboardInterrupt:
        pass
