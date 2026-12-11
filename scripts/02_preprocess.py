# -*- coding: utf-8 -*-
"""Step 2: align events + preprocess (notch, 0.3-75 Hz, 200 Hz, bad channels, ICA, average ref).

Outputs (data/derivatives/sub-XX/):
  sub-XX_events_aligned.csv  every PsychoPy event with its EEG time
  sub-XX_blocks.csv          one row per block (tap onset, rest start/end, labels)
  sub-XX_prep_raw.fif        preprocessed continuous EEG (32 ch, 200 Hz, uV-ready)
  sub-XX_ica.fif             fitted ICA (for re-inspection)
results/sub-XX/: ICA component maps, PSD after preprocessing, preprocess_report.json

usage:
  python scripts/02_preprocess.py --sub 1
  python scripts/02_preprocess.py --sub 1 --ica-exclude 0 3 --bads T7     (after inspecting the ICA figure)
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import _common  # noqa: E402
from rhi_eeg import io, preprocess  # noqa: E402
from rhi_eeg.config import load_analysis, sub_dirs  # noqa: E402


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    ap.add_argument("--eeg", default=None)
    ap.add_argument("--offset", type=float, default=None, help="manual alignment if triggers failed")
    ap.add_argument("--ica-exclude", type=int, nargs="*", default=None)
    ap.add_argument("--bads", nargs="*", default=None, help="extra bad channels")
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    for s in a.sub:
        sid, raw_dir, der, res = sub_dirs(cfg, s)
        print(f"=== {sid} preprocess")
        raw = io.read_raw(a.eeg or io.find_eeg_file(raw_dir))
        log, _ = io.read_log(raw_dir, sid)
        log, ainfo = io.align(raw, log, a.offset)
        log, redone = io.keep_last_attempt(log)
        if redone:
            print(f"  blocks started more than once (resumed): {redone} -> keeping the last attempt")
        ainfo["redone_blocks"] = redone
        log.to_csv(der / f"{sid}_events_aligned.csv", index=False)
        blocks = io.block_table(log)
        blocks.to_csv(der / f"{sid}_blocks.csv", index=False)
        print(f"  aligned ({ainfo['method']}), {len(blocks)} blocks")
        raw, ica, rep = preprocess.run(raw, cfg, ica_exclude=a.ica_exclude, manual_bads=a.bads)
        rep["alignment"] = ainfo
        raw.save(der / f"{sid}_prep_raw.fif", overwrite=True, verbose=False)
        if ica is not None:
            ica.save(der / f"{sid}_ica.fif", overwrite=True, verbose=False)
            figs = ica.plot_components(show=False)
            for i, fg in enumerate(figs if isinstance(figs, list) else [figs]):
                fg.savefig(res / f"{sid}_ica_components_{i}.png", dpi=90)
        fig = raw.compute_psd(fmax=80).plot(show=False)
        fig.savefig(res / f"{sid}_qc_psd_prep.png", dpi=100)
        plt.close("all")
        _common.save_json(rep, res / f"{sid}_preprocess_report.json")


if __name__ == "__main__":
    main()
