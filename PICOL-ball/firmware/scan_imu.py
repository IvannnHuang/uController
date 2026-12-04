"""Run on the Pico 2 with MicroPython, not desktop Python."""

from machine import I2C, Pin
from time import sleep_ms


def scan_imu():
    """Discover devices on the GP0/GP1 I2C0 bus used by the game firmware."""
    i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100_000)
    print("I2C0: SDA=GP0 (pin 1), SCL=GP1 (pin 2)")
    sleep_ms(100)
    addresses = i2c.scan()
    print("I2C addresses:", [hex(address) for address in addresses])
    candidates = [address for address in addresses if address in (0x68, 0x69)]
    if candidates:
        print("Device found at an MPU-6050 address:", hex(candidates[0]))
        print("Bus connection check passed; sensor identity is not yet verified.")
    else:
        print("No device at 0x68 or 0x69. Disconnect power and check wiring.")
    return addresses


if __name__ == "__main__":
    scan_imu()
