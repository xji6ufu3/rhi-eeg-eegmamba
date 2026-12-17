# -*- coding: utf-8 -*-
"""Make a synthetic participant (default sub-90) that follows the real protocol and trigger codes.
Run the full pipeline on it BEFORE recording: if a known effect is not recovered, the code is wrong.

usage: python scripts/01_make_synthetic.py [--sub 90] [--effect 1.0] [--sfreq 250] [--hand L]
       --effect 0  -> no condition effect (accuracy should be at chance: checks for leakage!)
"""
import argparse

import _common  # noqa: F401
from rhi_eeg.config import load_analysis, load_experiment, sub_id
from rhi_eeg.synthetic import make_raw, simulate_log


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", default="90")
    ap.add_argument("--effect", type=float, default=1.0)
    ap.add_argument("--sfreq", type=float, default=250.0)
    ap.add_argument("--rounds", type=int, default=None, help="override n_rounds (smaller = faster test)")
    ap.add_argument("--hand", default=None, choices=["R", "L"], help="stimulated hand (default: config)")
    a = ap.parse_args(argv)
    cfg, ecfg = load_analysis(), load_experiment()
    if a.rounds:
        ecfg["n_rounds"] = a.rounds
    if a.hand:
        ecfg["hand"] = a.hand
    sid = sub_id(a.sub)
    out = cfg["paths"]["raw_dir"] / sid
    out.mkdir(parents=True, exist_ok=True)
    log, ratings, dur = simulate_log(int(a.sub), ecfg, setup_s=5.0, q_s=5.0)
    raw = make_raw(log, dur, cfg["channels"], sub=int(a.sub), sf=a.sfreq, effect=a.effect)
    log.to_csv(out / f"{sid}_task-rhi_events.csv", index=False, encoding="utf-8-sig")
    ratings.to_csv(out / f"{sid}_task-rhi_ratings.csv", index=False, encoding="utf-8-sig")
    raw.save(out / f"{sid}_task-rhi_eeg.fif", overwrite=True, verbose=False)
    print(f"synthetic {sid}: {dur / 60:.1f} min, {len(log)} events, effect={a.effect} -> {out}")


if __name__ == "__main__":
    main()
