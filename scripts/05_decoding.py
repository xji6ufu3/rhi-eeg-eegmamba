# -*- coding: utf-8 -*-
"""Step 5: decoding analysis -- which channels / bands / regions / time periods discriminate
the viewed-hand conditions (band power + shrinkage LDA, leave-one-round-out).

Outputs results/sub-XX/: decoding_<hand>.json, decoding_channels_<hand>.png (accuracy topomap),
decoding_time_<hand>.png (accuracy vs time in block and vs time after press).
usage: python scripts/05_decoding.py --sub 1
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mne  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import _common  # noqa: E402
from rhi_eeg import decoding, features  # noqa: E402
from rhi_eeg.config import load_analysis, sub_dirs  # noqa: E402
from rhi_eeg.preprocess import MONTAGE  # noqa: E402


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    ap.add_argument("--decim", type=int, default=5, help="time-resolved decoding: keep every n-th sample")
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    for s in a.sub:
        sid, _, der, res = sub_dirs(cfg, s)
        d = np.load(der / f"{sid}_segments.npz")
        X, ch = d["X"], list(d["ch_names"])
        meta = pd.read_csv(der / f"{sid}_segments.csv")
        BP, bnames = features.band_power(X, cfg["bands"])
        try:
            ep = mne.read_epochs(der / f"{sid}_tap-epo.fif", verbose=False)
        except FileNotFoundError:
            ep = None
        for hand in sorted(meta["hand"].unique()):
            sel = ((meta["hand"] == hand) & (meta["kind"] == "tap") & (~meta["bad"])).to_numpy()
            m = meta[sel]
            classes = [c for c in ["Own", "Other", "Print"] if c in set(m["viewed"])]
            y = m["viewed"].map({c: i for i, c in enumerate(classes)}).to_numpy()
            rounds = m["round"].to_numpy()
            B = BP[sel]
            R = {"classes": classes, "chance": 1 / len(classes), "n_segments": int(len(y))}
            R["channelwise"] = dict(zip(ch, decoding.channelwise(B, y, rounds).round(4)))
            R["bandwise"] = dict(zip(bnames, decoding.bandwise(B, y, rounds).round(4)))
            R["regionwise"] = decoding.regionwise(B, y, rounds, ch, cfg["regions"])
            R["by_position_s"] = decoding.by_position(B, y, rounds, m["t_in_block"].to_numpy())
            # topomap of channel-wise accuracy
            info = mne.create_info(ch, 200.0, "eeg")
            info.set_montage(MONTAGE, match_case=False, on_missing="ignore")
            fig, ax = plt.subplots(1, 2, figsize=(9, 3.8))
            im, _ = mne.viz.plot_topomap(np.array(list(R["channelwise"].values())), info, axes=ax[0], show=False,
                                         cmap="viridis", vlim=(R["chance"], None))
            plt.colorbar(im, ax=ax[0], shrink=0.7, label="balanced acc.")
            ax[0].set_title("channel-wise decoding (band power)")
            keys = list(R["bandwise"]) + list(R["regionwise"])
            vals = list(R["bandwise"].values()) + list(R["regionwise"].values())
            ax[1].barh(keys, vals, color=["#4C72B0"] * len(R["bandwise"]) + ["#DD8452"] * len(R["regionwise"]))
            ax[1].axvline(R["chance"], ls="--", c="k", lw=1)
            ax[1].set_xlabel("balanced accuracy (LORO)"); ax[1].set_title("bands (blue) / regions (orange)")  # noqa: E702
            fig.suptitle(f"{sid} hand {hand}: {' vs '.join(classes)}")
            fig.tight_layout(); fig.savefig(res / f"{sid}_decoding_channels_{hand}.png", dpi=110)  # noqa: E702
            # time
            fig, ax = plt.subplots(1, 2 if ep is not None else 1, figsize=(10 if ep is not None else 5.5, 3.4),
                                   squeeze=False)
            ax = ax[0]
            pos = R["by_position_s"]
            ax[0].plot([p + 2 for p in pos], list(pos.values()), "o-")
            ax[0].axhline(R["chance"], ls="--", c="k", lw=1)
            ax[0].set_xlabel("time in block (s, segment centre)"); ax[0].set_ylabel("accuracy")  # noqa: E702
            ax[0].set_title("when within the 20-60 s window")
            if ep is not None:
                em = ep.metadata
                es = ((em["hand"] == hand) & em["viewed"].isin(classes)).to_numpy()
                Xe = ep.get_data(units="uV")[es]
                ye = em.loc[es, "viewed"].map({c: i for i, c in enumerate(classes)}).to_numpy()
                acc = decoding.time_resolved(Xe, ye, em.loc[es, "round"].to_numpy(), a.decim)
                tt = ep.times[::a.decim]
                R["time_resolved"] = {"times": tt.round(3).tolist(), "acc": acc.round(4).tolist()}
                ax[1].plot(tt, acc)
                ax[1].axhline(R["chance"], ls="--", c="k", lw=1)
                ax[1].axvline(0, c="r", lw=1); ax[1].axvline(3, c="gray", lw=1)  # noqa: E702
                ax[1].set_xlabel("time from press (s)  [red = press, gray = release]")
                ax[1].set_title("time-resolved decoding (voltage)")
            fig.tight_layout(); fig.savefig(res / f"{sid}_decoding_time_{hand}.png", dpi=110)  # noqa: E702
            plt.close("all")
            _common.save_json(R, res / f"{sid}_decoding_{hand}.json")
            print(f"=== {sid} {hand}: all-feature {R['regionwise']['all']:.3f} (chance {R['chance']:.3f}), "
                  f"regions {({k: round(v, 3) for k, v in R['regionwise'].items()})}")


if __name__ == "__main__":
    main()
