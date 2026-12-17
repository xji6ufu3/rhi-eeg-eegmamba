# -*- coding: utf-8 -*-
"""On-site trigger test (EEG tutorial session / before each recording).

Sends a known sequence of codes; check that CURRY shows exactly these markers with ~1 s spacing.
  python experiment/test_trigger.py --backend parallel --address 0x3FF8
  python experiment/test_trigger.py --backend serial --port COM3
  python experiment/test_trigger.py --backend dummy          (no hardware, just prints)
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from triggers import DummyTrigger, ParallelTrigger, SerialTrigger  # noqa: E402

SEQ = [1, 2, 11, 12, 13, 21, 22, 23, 30, 40, 50, 60, 61, 100, 101, 64]   # 64 = TA sample code


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="dummy", choices=["dummy", "parallel", "serial"])
    ap.add_argument("--address", default="0x3FF8")
    ap.add_argument("--port", default="COM3")
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--repeat", type=int, default=1)
    a = ap.parse_args()
    if a.backend == "parallel":
        trig = ParallelTrigger(int(a.address, 16))
    elif a.backend == "serial":
        trig = SerialTrigger(a.port)
    else:
        trig = DummyTrigger()
    t0 = time.perf_counter()
    for _ in range(a.repeat):
        for code in SEQ:
            trig.send(code)
            print(f"{time.perf_counter() - t0:7.3f} s  sent {code}")
            time.sleep(a.interval)
    trig.close()
    print("Done. Compare the CURRY marker list with:", SEQ * a.repeat)


if __name__ == "__main__":
    main()
