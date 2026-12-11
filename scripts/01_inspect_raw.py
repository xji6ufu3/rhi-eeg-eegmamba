# -*- coding: utf-8 -*-
"""Step 1 (right after each recording): verify the file BEFORE any analysis.

Prints sampling rate, duration, channel names (vs config), trigger codes found in the EEG,
and checks them against the PsychoPy CSV log (alignment + clock drift).
Also saves a raw-trace plot and a PSD plot for a quick quality look.

usage: python scripts/01_inspect_raw.py --sub 1 [--eeg path/to/file.cdt]
"""
import argparse
from collections import Counter

import matplotlib
matplotlib.use("Agg")

import _common  # noqa: E402
from rhi_eeg import event_codes as EC  # noqa: E402
from rhi_eeg import io  # noqa: E402
from rhi_eeg.config import load_analysis, sub_dirs  # noqa: E402


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    ap.add_argument("--eeg", default=None)
    ap.add_argument("--offset", type=float, default=None)
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    for s in a.sub:
        sid, raw_dir, der, res = sub_dirs(cfg, s)
        f = a.eeg or io.find_eeg_file(raw_dir)
        print(f"=== {sid}: {f}")
        raw = io.read_raw(f)
        print(f"  sfreq {raw.info['sfreq']} Hz, duration {raw.times[-1] / 60:.1f} min, {len(raw.ch_names)} channels")
        print("  channels:", raw.ch_names)
        low = {c.lower() for c in raw.ch_names}
        miss = [c for c in cfg["channels"] if c.lower() not in low]
        print("  config channels missing in file:", miss or "none")
        ev = io.read_events(raw)
        cnt = Counter(ev[:, 1].tolist()) if len(ev) else {}
        print("  EEG trigger codes:", {f"{k}({EC.NAMES.get(k, '?')})": v for k, v in sorted(cnt.items())})
        log, ratings = io.read_log(raw_dir, sid)
        print(f"  CSV log: {len(log)} events, {log['block'].dropna().nunique()} blocks; ratings: "
              f"{0 if ratings is None else len(ratings)} rows")
        try:
            log, info = io.align(raw, log, a.offset)
            print("  alignment:", info)
            if info.get("method") == "triggers" and info["max_residual_ms"] > 20:
                print("  [!!] residual > 20 ms: some triggers may be missing or delayed")
        except RuntimeError as e:
            print("  [!!]", e)
        fig = raw.copy().pick("eeg").plot(duration=20, n_channels=32, show=False, scalings="auto")
        fig.savefig(res / f"{sid}_qc_raw.png", dpi=80)
        fig = raw.compute_psd(fmax=100, picks="eeg").plot(show=False)
        fig.savefig(res / f"{sid}_qc_psd_raw.png", dpi=100)
        print("  QC figures ->", res)


if __name__ == "__main__":
    main()
