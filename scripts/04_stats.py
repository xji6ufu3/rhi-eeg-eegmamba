# -*- coding: utf-8 -*-
"""Step 4: statistical analysis (per participant; one stimulated hand, R or L).

  a) band power topomaps per viewed-hand condition (block means, relative to the mean of conditions)
  b) permutation F test across conditions per channel x band (labels permuted within rounds,
     max-statistic FWER correction over channels) -> CSV + F topomaps (significant sensors marked)
  c) positive control: tap vs rest mu / beta power at the contralateral sensorimotor electrode
  d) PSD per condition (centro-parietal and occipital averages)
  e) press-locked time-frequency (ERD/ERS) at C3/Cz/C4 per condition
  f) questionnaire (if answered): mean ratings + Friedman test
usage: python scripts/04_stats.py --sub 1 [--n-perm 2000]
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mne  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import _common  # noqa: E402
from rhi_eeg import features, io, stats  # noqa: E402
from rhi_eeg.config import load_analysis, sub_dirs  # noqa: E402
from rhi_eeg.preprocess import MONTAGE  # noqa: E402

CONTRA = {"R": "C3", "L": "C4"}


def info_for(ch_names):
    info = mne.create_info(list(ch_names), 200.0, "eeg")
    info.set_montage(MONTAGE, match_case=False, on_missing="ignore")
    return info


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    ap.add_argument("--n-perm", type=int, default=None)
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    n_perm = a.n_perm or cfg["stats"]["n_perm"]
    bands = cfg["bands"]
    for s in a.sub:
        sid, raw_dir, der, res = sub_dirs(cfg, s)
        d = np.load(der / f"{sid}_segments.npz")
        X, ch = d["X"], list(d["ch_names"])
        meta = pd.read_csv(der / f"{sid}_segments.csv")
        BP, bnames = features.band_power(X, bands)
        info = info_for(ch)
        out = {}
        for hand in sorted(meta["hand"].unique()):
            mh = meta[meta["hand"] == hand]
            Fh = BP  # meta index addresses rows of BP directly
            Y, bm = stats.block_means(Fh, mh, "tap")
            conds = [c for c in ["Own", "Other", "Print"] if c in set(bm["viewed"])]
            # ---- (b) permutation F test
            F, p_unc, p_fwer = stats.perm_f_test(Y, bm["viewed"].to_numpy(), bm["round"].to_numpy(), n_perm, cfg["seed"])
            rows = []
            for ci, c in enumerate(ch):
                for bi, b in enumerate(bnames):
                    r = {"hand": hand, "channel": c, "band": b, "F": F[ci, bi], "p_unc": p_unc[ci, bi], "p_fwer": p_fwer[ci, bi]}
                    for cond in conds:
                        r[f"mean_{cond}"] = Y[bm["viewed"].to_numpy() == cond, ci, bi].mean()
                    rows.append(r)
            df = pd.DataFrame(rows)
            df.to_csv(res / f"{sid}_stats_F_{hand}.csv", index=False)
            sig = df[df["p_fwer"] < cfg["stats"]["alpha"]]
            out[f"{hand}_n_blocks"] = int(len(Y))
            out[f"{hand}_significant_fwer"] = sig[["channel", "band", "F", "p_fwer"]].round(4).to_dict("records")
            # ---- (a)+(b) topomap figure: rows = bands, cols = conditions + F
            fig, axes = plt.subplots(len(bnames), len(conds) + 1, figsize=(2.6 * (len(conds) + 1), 2.4 * len(bnames)))
            for bi, b in enumerate(bnames):
                cm = np.stack([Y[bm["viewed"].to_numpy() == c, :, bi].mean(0) for c in conds])
                rel = cm - cm.mean(0)
                vmax = np.abs(rel).max()
                for k, c in enumerate(conds):
                    mne.viz.plot_topomap(rel[k], info, axes=axes[bi, k], show=False, cmap="RdBu_r", vlim=(-vmax, vmax))
                    axes[bi, k].set_title(f"{b} | {c}", fontsize=9)
                mask = (p_fwer[:, bi] < cfg["stats"]["alpha"])
                mne.viz.plot_topomap(F[:, bi], info, axes=axes[bi, -1], show=False, cmap="Reds", mask=mask,
                                     mask_params=dict(marker="o", markerfacecolor="k", markersize=5))
                axes[bi, -1].set_title(f"{b} | F (● p_FWER<.05)", fontsize=9)
            fig.suptitle(f"{sid} hand {hand}: log10 band power, block means relative to the condition mean")
            fig.tight_layout()
            fig.savefig(res / f"{sid}_topomaps_{hand}.png", dpi=110)
            # ---- (c) positive control: tap vs rest
            pc = {}
            for b in ("alpha_mu", "beta"):
                if b in bnames:
                    _, r = stats.tap_vs_rest(BP, mh, ch.index(CONTRA[hand]), bnames.index(b))
                    pc[f"{CONTRA[hand]}_{b}"] = r
            out[f"{hand}_tap_vs_rest"] = pc
            # ---- (d) PSD per condition
            f, P = features.psd(X)
            fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
            for ax, reg in zip(axes, ("centro_parietal", "occipital")):
                idx = [ch.index(c) for c in cfg["regions"][reg] if c in ch]
                for lab in conds + ["Rest"]:
                    sel = (mh["label"] == lab) & (~mh["bad"])
                    ax.semilogy(f, P[mh.index[sel]][:, idx].mean((0, 1)), label=lab)
                ax.set_xlim(1, 45); ax.set_title(reg); ax.set_xlabel("Hz"); ax.legend(fontsize=8)  # noqa: E702
            axes[0].set_ylabel("PSD (µV²/Hz)")
            fig.tight_layout(); fig.savefig(res / f"{sid}_psd_conditions_{hand}.png", dpi=110)  # noqa: E702
            plt.close("all")
        # ---- (e) press-locked ERD/ERS
        try:
            ep = mne.read_epochs(der / f"{sid}_tap-epo.fif", verbose=False)
            freqs = np.arange(4, 41, 1.0)
            picks = [c for c in ("C3", "Cz", "C4") if c in ep.ch_names]
            conds = [c for c in ["Own", "Other", "Print"] if c in set(ep.metadata["viewed"])]
            fig, axes = plt.subplots(len(conds), len(picks), figsize=(3.4 * len(picks), 2.6 * len(conds)), squeeze=False)
            for i, c in enumerate(conds):
                tfr = ep[ep.metadata["viewed"] == c].compute_tfr("morlet", freqs=freqs, n_cycles=freqs / 2,
                                                                 picks=picks, average=True, verbose=False)
                tfr.apply_baseline((-1.0, -0.1), mode="percent")
                for j, pch in enumerate(picks):
                    tfr.plot([pch], axes=axes[i, j], show=False, colorbar=False, vlim=(-0.5, 0.5), cmap="RdBu_r")
                    axes[i, j].set_title(f"{c} | {pch}", fontsize=9)
            fig.suptitle(f"{sid}: press-locked power change (baseline -1..-0.1 s)")
            fig.tight_layout(); fig.savefig(res / f"{sid}_tfr_press.png", dpi=110)  # noqa: E702
            plt.close("all")
        except FileNotFoundError:
            pass
        # ---- (f) questionnaire
        _, ratings = io.read_log(raw_dir, sid)
        out["ratings"] = stats.ratings_test(ratings)
        if ratings is not None and len(ratings):
            ax = ratings.pivot_table(index="viewed", columns="item", values="rating").reindex(
                [c for c in ["Own", "Other", "Print"] if c in set(ratings["viewed"])]).plot.bar(figsize=(6, 3.5))
            ax.set_ylabel("mean rating (1-7)"); ax.set_title(f"{sid} questionnaire")  # noqa: E702
            plt.tight_layout(); plt.savefig(res / f"{sid}_ratings.png", dpi=110); plt.close("all")  # noqa: E702
        _common.save_json(out, res / f"{sid}_stats_summary.json")


if __name__ == "__main__":
    main()
