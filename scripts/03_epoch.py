# -*- coding: utf-8 -*-
"""Step 3: cut segments and tap epochs.

Outputs (data/derivatives/sub-XX/):
  sub-XX_segments.npz   X (N, 32, 800) float32 uV @200 Hz, ch_names
  sub-XX_segments.csv   metadata per segment (block, round, hand, viewed, kind tap/rest, seg_idx, bad)
  sub-XX_tap-epo.fif    press-locked epochs (only if epoching.press_locked: true)
usage: python scripts/03_epoch.py --sub 1
"""
import argparse

import mne
import numpy as np
import pandas as pd

import _common
from rhi_eeg import epoching
from rhi_eeg.config import load_analysis, sub_dirs


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    for s in a.sub:
        sid, _, der, res = sub_dirs(cfg, s)
        raw = mne.io.read_raw_fif(der / f"{sid}_prep_raw.fif", preload=True, verbose=False)
        blocks = pd.read_csv(der / f"{sid}_blocks.csv")
        log = pd.read_csv(der / f"{sid}_events_aligned.csv")
        X, meta = epoching.segments(raw, blocks, cfg)
        np.savez_compressed(der / f"{sid}_segments.npz", X=X, ch_names=np.array(raw.ch_names))
        meta.to_csv(der / f"{sid}_segments.csv", index=False)
        tap_file = der / f"{sid}_tap-epo.fif"
        if cfg["epoching"].get("press_locked", False):
            ep = epoching.tap_epochs(raw, log, cfg)
            ep.save(tap_file, overwrite=True, verbose=False)
            n_ep = len(ep)
        else:                                   # press timing not trusted -> no press-locked analyses
            tap_file.unlink(missing_ok=True)
            n_ep = "off (epoching.press_locked: false)"
        summ = meta.groupby(["hand", "kind", "label"]).agg(n=("bad", "size"), n_bad=("bad", "sum")).reset_index()
        print(f"=== {sid}: X {X.shape}, press-locked epochs: {n_ep}")
        print(summ.to_string(index=False))
        summ.to_csv(res / f"{sid}_segment_counts.csv", index=False)


if __name__ == "__main__":
    main()
