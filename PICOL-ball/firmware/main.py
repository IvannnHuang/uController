"""PICOL-ball paddle firmware: MicroPython on Pico 2. Copy with swing.py to the board.

  mpremote cp firmware/main.py :main.py + cp firmware/swing.py :swing.py + reset

Wiring: MPU-6050 SDA GP0, SCL GP1 (I2C0); button GP15 to GND (internal pull-up).
Loop: wait for the MPU-6050 DATA_RDY flag (200 Hz), burst-read 14 bytes, run the
swing detector, send `imu` lines at 100 Hz, `swing` lines at once, `stats` at 1 Hz.
Protocol: docs/ref/protocol.md. Registers: MPU-6000/6050 Register Map rev 4.2
(SMPLRT_DIV 0x19, CONFIG 0x1A, GYRO_CONFIG 0x1B, ACCEL_CONFIG 0x1C, INT_ENABLE 0x38,
INT_STATUS 0x3A, ACCEL_XOUT_H 0x3B, PWR_MGMT_1 0x6B, WHO_AM_I 0x75).
"""
import struct
from machine import I2C, Pin
from time import sleep_ms, ticks_diff, ticks_ms, ticks_us

from swing import SwingDetector

# ---- configuration ----
SDA_PIN = 0
SCL_PIN = 1
BUTTON_PIN = 15
I2C_FREQS = (400_000, 100_000)   # try fast mode first, fall back to standard mode
SAMPLE_HZ = 200                  # with DLPF on, rate = 1 kHz / (1 + SMPLRT_DIV)
DLPF_CFG = 0x02                  # accel 94 Hz / gyro 98 Hz bandwidth, ~3 ms delay
IMU_EVERY = 2                    # send every 2nd sample -> 100 Hz imu lines
ACCEL_LSB_PER_G = 2048.0         # +/-16 g (ACCEL_CONFIG 0x18)
GYRO_LSB_PER_DPS = 16.4          # +/-2000 deg/s (GYRO_CONFIG 0x18)
DEBOUNCE_MS = 30
DATA_TIMEOUT_MS = 50
STATS_MS = 1000

IMU_LINE = ('{"v":2,"type":"imu","seq":%d,"t_ms":%d,"accel_g":[%.4f,%.4f,%.4f],'
            '"gyro_dps":[%.2f,%.2f,%.2f],"temp_c":%.1f,"button":%s}')
SWING_LINE = '{"v":2,"type":"swing","seq":%d,"t_ms":%d,"peak_dps":%.1f,"gyro_dps":[%.1f,%.1f,%.1f]}'
STATS_LINE = ('{"v":2,"type":"stats","sample_hz":%d,"busy_us_max":%d,"missed":%d,'
              '"swings":%d,"i2c_khz":%d}')


def emit(kind, message):
    print('{"v":2,"type":"%s","message":"%s"}' % (kind, message.replace('"', "'")))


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
            raise OSError("MPU-6050 not found at 0x68/0x69; check GP%d/GP%d and power"
                          % (SDA_PIN, SCL_PIN))
        self.configure()

    def configure(self):
        """Restore volatile settings after startup or a sensor-only power loss."""
        write = self.bus.writeto_mem
        write(self.address, 0x6B, b"\x01")                       # wake, PLL with X gyro
        sleep_ms(100)
        write(self.address, 0x1A, bytes([DLPF_CFG]))
        write(self.address, 0x19, bytes([1000 // SAMPLE_HZ - 1]))
        write(self.address, 0x1C, b"\x18")                       # +/-16 g
        write(self.address, 0x1B, b"\x18")                       # +/-2000 deg/s
        write(self.address, 0x38, b"\x01")                       # DATA_RDY interrupt flag
        sleep_ms(50)

    def wait_ready(self, timeout_ms=DATA_TIMEOUT_MS):
        """Poll INT_STATUS.DATA_RDY (cleared by the read). Return False on timeout."""
        start = ticks_ms()
        while not self.bus.readfrom_mem(self.address, 0x3A, 1)[0] & 0x01:
            if ticks_diff(ticks_ms(), start) > timeout_ms:
                return False
        return True

    def read(self):
        raw = self.bus.readfrom_mem(self.address, 0x3B, 14)
        if raw == b"\x00" * 14:
            # A sensor-only reset leaves the Pico running but the IMU asleep.
            if self.bus.readfrom_mem(self.address, 0x6B, 1)[0] & 0x40:
                self.configure()
                raw = self.bus.readfrom_mem(self.address, 0x3B, 14)
            if raw == b"\x00" * 14:
                raise OSError("IMU returned all-zero registers; check sensor power")
        ax, ay, az, temp, gx, gy, gz = struct.unpack(">hhhhhhh", raw)
        return (ax / ACCEL_LSB_PER_G, ay / ACCEL_LSB_PER_G, az / ACCEL_LSB_PER_G,
                gx / GYRO_LSB_PER_DPS, gy / GYRO_LSB_PER_DPS, gz / GYRO_LSB_PER_DPS,
                temp / 340 + 36.53)


def open_sensor():
    last = None
    for freq in I2C_FREQS:
        try:
            bus = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=freq)
            return MPU6050(bus), freq
        except OSError as exc:
            last = exc
    raise last


class Button:
    def __init__(self, pin):
        self.pin = pin
        self.candidate = self.stable = pin.value()
        self.changed_ms = 0

    def pressed(self, now_ms):
        value = self.pin.value()
        if value != self.candidate:
            self.candidate = value
            self.changed_ms = now_ms
        elif now_ms - self.changed_ms >= DEBOUNCE_MS:
            self.stable = value
        return self.stable == 0


def run():
    led = Pin("LED", Pin.OUT)
    button = Button(Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP))
    while True:                       # retry until the sensor answers
        try:
            sensor, freq = open_sensor()
            break
        except OSError as exc:
            emit("error", str(exc))
            led.toggle()
            sleep_ms(1000)
    emit("status", "PICOL paddle ready: %d Hz sampling, I2C %d kHz, swing detection on board"
         % (SAMPLE_HZ, freq // 1000))
    detector = SwingDetector()
    t0 = ticks_ms()
    period_ms = 1000 // SAMPLE_HZ
    seq = 0
    samples = busy_max = missed = 0
    last_t = None
    stats_at = 0
    while True:
        try:
            if not sensor.wait_ready():
                emit("error", "IMU data-ready timeout")
                sensor.configure()
                continue
            started = ticks_us()
            ax, ay, az, gx, gy, gz, temp = sensor.read()
        except OSError as exc:
            emit("error", "IMU read failed: " + str(exc))
            sleep_ms(250)
            continue
        t = ticks_diff(ticks_ms(), t0)
        if last_t is not None and t - last_t > period_ms * 3 // 2 + 1:
            missed += (t - last_t) // period_ms - 1
        last_t = t
        samples += 1
        event = detector.update(t, gx, gy, gz)
        if event is not None:
            peak_ms, peak, vec = event
            print(SWING_LINE % (detector.count, peak_ms, peak, vec[0], vec[1], vec[2]))
        if samples % IMU_EVERY == 0:
            seq += 1
            print(IMU_LINE % (seq, t, ax, ay, az, gx, gy, gz, temp,
                              "true" if button.pressed(t) else "false"))
        else:
            button.pressed(t)
        busy = ticks_diff(ticks_us(), started)
        if busy > busy_max:
            busy_max = busy
        if t - stats_at >= STATS_MS:
            print(STATS_LINE % (samples * 1000 // max(1, t - stats_at), busy_max, missed,
                                detector.count, freq // 1000))
            stats_at = t
            samples = busy_max = missed = 0
            led.toggle()              # 0.5 Hz blink = streaming


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        pass
