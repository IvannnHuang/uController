"""Background serial reader. Never sends bytes or firmware commands."""
import json
import queue
import threading

from .model import Sample


def list_ports():
    try:
        from serial.tools import list_ports as ports
        return [p.device for p in ports.comports()]
    except ImportError:
        return []


def find_pico_port():
    """First Raspberry Pi USB serial port running MicroPython (VID 0x2E8A, PID 0x0005)."""
    try:
        from serial.tools import list_ports as ports
    except ImportError:
        return None
    for port in ports.comports():
        if port.vid == 0x2E8A and port.pid == 0x0005:
            return port.device
    return None


class SerialReader:
    def __init__(self, port):
        self.port = port
        self.events = queue.Queue(maxsize=1000)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _emit(self, kind, value):
        try:
            self.events.put_nowait((kind, value))
        except queue.Full:
            # Drop oldest data rather than let a slow UI grow memory indefinitely.
            try:
                self.events.get_nowait()
            except queue.Empty:
                pass
            self.events.put_nowait((kind, value))

    def _run(self):
        try:
            import serial
        except ImportError:
            self._emit("error", "Install USB support: python -m pip install -r requirements.txt")
            return
        try:
            with serial.Serial(self.port, 115200, timeout=.1) as connection:
                self._emit("opened", self.port)
                pending = b""
                while not self.stop_event.is_set():
                    pending += connection.read(min(max(connection.in_waiting, 1), 4096))
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        if not line.strip():
                            continue
                        if len(line) > 2048:
                            self._emit("invalid", "Oversized serial line")
                            continue
                        try:
                            text = line.decode("utf-8")
                            data = json.loads(text)
                            if isinstance(data, dict) and data.get("type") == "error":
                                self._emit("device_error", str(data.get("message", "Sensor error"))[:200])
                            elif isinstance(data, dict) and data.get("type") == "status":
                                self._emit("status", str(data.get("message", "Pico ready"))[:200])
                            else:
                                self._emit("sample", Sample.from_line(text))
                        except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
                            self._emit("invalid", "Unrecognized serial data")
                    if len(pending) > 4096:
                        pending = b""
                        self._emit("invalid", "Serial data has no line breaks")
        except (serial.SerialException, OSError, ValueError) as exc:
            self._emit("error", "USB connection failed: " + str(exc))

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=.4)
