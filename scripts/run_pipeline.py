# -*- coding: utf-8 -*-
"""Run steps 02-06 (and 07) for one or more participants in order; stops at the first error.

usage: python scripts/run_pipeline.py --sub 1 2 [--from 3] [--to 6] [--fast]
  --from / --to   run only part of the chain (e.g. --from 4 after changing analysis settings)
  --fast          fewer permutations (quick check, NOT for the report)
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = {2: "02_preprocess.py", 3: "03_epoch.py", 4: "04_stats.py", 5: "05_decoding.py", 6: "06_classify.py", 7: "07_summary.py"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", nargs="+", required=True)
    ap.add_argument("--from", dest="start", type=int, default=2)
    ap.add_argument("--to", dest="end", type=int, default=7)
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--config", default=None)
    a = ap.parse_args()
    for k in range(a.start, a.end + 1):
        cmd = [sys.executable, str(HERE / STEPS[k]), "--sub", *a.sub]
        if a.config:
            cmd += ["--config", a.config]
        if a.fast and k == 4:
            cmd += ["--n-perm", "200"]
        if a.fast and k == 6:
            cmd += ["--n-perm", "20"]
        print("\n>>>", " ".join(cmd), flush=True)
        if subprocess.call(cmd) != 0:
            sys.exit(f"step {k} failed")
    print("\nPIPELINE DONE")


if __name__ == "__main__":
    main()
