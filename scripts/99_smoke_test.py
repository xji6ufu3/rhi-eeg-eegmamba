# -*- coding: utf-8 -*-
"""Acceptance test of the whole software chain BEFORE using the EEG equipment.

1. experiment script dry run (console UI, 200x speed)       -> CSV log is written and complete
2. synthetic participant WITH a known effect (sub-90)        -> pipeline must recover it
3. synthetic participant WITHOUT an effect (sub-91)          -> accuracy must stay near chance (no leakage)
Prints PASS / FAIL for each check.

usage: python scripts/99_smoke_test.py            (about 5-15 min on a laptop CPU)
"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(args):
    print("\n>>>", " ".join(str(x) for x in args), flush=True)
    r = subprocess.call([PY, *map(str, args)], cwd=ROOT)
    if r != 0:
        sys.exit(f"FAILED: {args}")


def main():
    checks = []
    # 1. experiment dry run (3 blocks only, to keep it short)
    out = ROOT / "data" / "raw" / "sub-99"
    for f in out.glob("sub-99_task-rhi_*.csv"):
        f.unlink()
    run([ROOT / "experiment" / "run_experiment.py", "--sub", "99", "--simulate", "--speed", "200", "--start-block", "13"])
    ev = pd.read_csv(out / "sub-99_task-rhi_events.csv", encoding="utf-8-sig")
    n_press = (ev["event"] == "tap_press").sum()
    checks.append(("experiment dry run: 3 blocks x 10 presses logged", n_press == 30 and (ev["event"] == "exp_end").any()))
    # 2 + 3. synthetic data
    run([ROOT / "scripts" / "01_make_synthetic.py", "--sub", "90", "--effect", "1.0"])
    run([ROOT / "scripts" / "01_make_synthetic.py", "--sub", "91", "--effect", "0.0"])
    run([ROOT / "scripts" / "01_inspect_raw.py", "--sub", "90"])
    run([ROOT / "scripts" / "run_pipeline.py", "--sub", "90", "91", "--fast"])
    res = ROOT / "results"
    t90 = pd.read_csv(res / "sub-90" / "sub-90_classify_table.csv")
    t91 = pd.read_csv(res / "sub-91" / "sub-91_classify_table.csv")
    bp90 = t90[(t90.task == "viewed_R") & (t90.model == "BP + LDA")].bal_acc.iloc[0]
    bp91 = t91[(t91.task == "viewed_R") & (t91.model == "BP + LDA")].bal_acc.iloc[0]
    tr90 = t90[(t90.task == "tap_vs_rest_R") & (t90.model == "BP + LDA")].bal_acc.iloc[0]
    checks.append((f"known effect recovered (BP+LDA viewed acc {bp90:.2f} > 0.6)", bp90 > 0.6))
    checks.append((f"no effect -> near chance (BP+LDA viewed acc {bp91:.2f} < 0.55)", bp91 < 0.55))
    checks.append((f"positive control tap vs rest (acc {tr90:.2f} > 0.8)", tr90 > 0.8))
    st = json.load(open(res / "sub-90" / "sub-90_stats_summary.json", encoding="utf-8"))
    checks.append(("permutation F test finds significant channels", len(st.get("R_significant_fwer", [])) > 0))
    print("\n================ SMOKE TEST ================")
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    print("ALL PASS" if all(ok for _, ok in checks) else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
