# -*- coding: utf-8 -*-
"""Step 7: collect every participant's results into report-ready tables.

results/summary_classification.csv   task x model x participant (balanced acc, kappa, perm p)
results/summary_classification.md    same, markdown (paste into the report draft)
results/summary_stats.csv            significant channel x band effects, tap-vs-rest, ratings
usage: python scripts/07_summary.py --sub 1 2
"""
import argparse
import json

import pandas as pd

import _common
from rhi_eeg.config import load_analysis, sub_dirs


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    out = cfg["paths"]["results_dir"]
    tabs, srows = [], []
    for s in a.sub:
        sid, _, _, res = sub_dirs(cfg, s)
        p = res / f"{sid}_classify_table.csv"
        if p.exists():
            t = pd.read_csv(p)
            t.insert(0, "subject", sid)
            tabs.append(t)
        p = res / f"{sid}_stats_summary.json"
        if p.exists():
            st = json.load(open(p, encoding="utf-8"))
            for k, v in st.items():
                if k.endswith("significant_fwer"):
                    srows += [{"subject": sid, "type": "F_fwer", **r} for r in v]
                elif k.endswith("tap_vs_rest"):
                    srows += [{"subject": sid, "type": "tap_vs_rest", "channel": kk, **vv} for kk, vv in v.items()]
                elif k == "ratings":
                    srows += [{"subject": sid, "type": "ratings", "item": kk, **{x: y for x, y in vv.items() if x != "mean"},
                               **{f"mean_{c}": m for c, m in vv.get("mean", {}).items()}} for kk, vv in v.items()]
    if tabs:
        T = pd.concat(tabs)
        T.to_csv(out / "summary_classification.csv", index=False)
        wide = T.pivot_table(index=["task", "model"], columns="subject", values="bal_acc").round(3)
        try:
            md = wide.to_markdown()          # needs the `tabulate` package
        except ImportError:
            md = wide.to_string()
        (out / "summary_classification.md").write_text(md, encoding="utf-8")
        print(wide.to_string())
    if srows:
        pd.DataFrame(srows).to_csv(out / "summary_stats.csv", index=False)
        print(f"{len(srows)} stats rows -> {out / 'summary_stats.csv'}")


if __name__ == "__main__":
    main()
