"""Trigger back-ends. All have .send(code) and .close().

dummy     prints / logs only (use before the EEG tutorial session; no hardware needed)
parallel  PsychoPy parallel port, as in the TA's sample (address 0x3FF8)
serial    sends one byte to a USB-serial device (USB-TTL adapter that puts the 8-bit
          code on the amplifier's trigger input); only if there is no parallel port
"""
import time


class DummyTrigger:
    def __init__(self, verbose=True):
        self.verbose = verbose
        self.sent = []

    def send(self, code):
        self.sent.append((time.perf_counter(), int(code)))
        if self.verbose:
            print(f"[trigger] {int(code)}")

    def close(self):
        pass


class ParallelTrigger:
    def __init__(self, address, pulse_ms=10):
        from psychopy import parallel          # only available inside the PsychoPy environment
        self.port = parallel.ParallelPort(address=address)
        self.pulse = pulse_ms / 1000.0
        self.port.setData(0)

    def send(self, code):
        self.port.setData(int(code))
        time.sleep(self.pulse)
        self.port.setData(0)

    def close(self):
        self.port.setData(0)


class SerialTrigger:
    def __init__(self, port, pulse_ms=10, baud=115200):
        import serial                           # pip install pyserial
        self.ser = serial.Serial(port, baud, timeout=0)
        time.sleep(2.0)                         # some adapters reset when the port opens
        self.pulse = pulse_ms / 1000.0

    def send(self, code):
        self.ser.write(bytes([int(code) & 0xFF]))   # the adapter sets the pulse width

    def close(self):
        self.ser.close()


def make_trigger(cfg, override=None):
    t = cfg["trigger"]
    backend = override or t["backend"]
    if backend == "parallel":
        addr = t["parallel_address"]
        addr = int(addr, 16) if isinstance(addr, str) else int(addr)
        return ParallelTrigger(addr, t["pulse_ms"])
    if backend == "serial":
        return SerialTrigger(t["serial_port"], t["pulse_ms"])
    return DummyTrigger()
