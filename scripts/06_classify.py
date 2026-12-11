# -*- coding: utf-8 -*-
"""Step 6: classification with the EEG foundation model (EEGMamba) vs a band-power baseline.

Tasks (within participant, leave-one-round-out CV):
  viewed       Own vs Other vs Print  (main question, per stimulated hand, chance 1/3)
  tap_vs_rest  tapping vs rest        (positive control, chance 1/2)
  hand         L vs R stimulation     (only if both hands were recorded)
Feature sets x classifiers:
  BP           log band power (32 ch x 5 bands)        + LDA / SVM-linear
  EEGMamba-A   frozen, mean over channels & patches     + LR
  EEGMamba-B   frozen, mean over patches (32 x 200)     + LR / SVM-linear / SVM-rbf
  EEGMamba-B regions  same, but only the channels of one region are fed to the model
  EEGMamba-FT  (optional, classify.finetune.enabled) last blocks fine-tuned inside each fold
Significance: block-level permutation test for the best BP and the best EEGMamba model.

usage: python scripts/06_classify.py --sub 1 [--n-perm 500] [--no-regions] [--weights path] [--finetune]
Embeddings are cached in data/derivatives/sub-XX/ (tagged with the weights file; a cache from other weights is recomputed automatically).
"""
import argparse
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import _common  # noqa: E402
from rhi_eeg import classify as C  # noqa: E402
from rhi_eeg import features, foundation  # noqa: E402
from rhi_eeg.config import load_analysis, sub_dirs  # noqa: E402


def _weights_tag(weights):
    """Fingerprint of the weights file so a cache built with other (or random) weights is never reused."""
    w = Path(weights) if weights else None
    if w is None or not w.exists():
        return "random"
    st = w.stat()
    return f"{w.name}:{st.st_size}:{int(st.st_mtime)}"


def get_embeddings(X, ch, cfg, der, sid, name, idx, weights):
    p = der / f"{sid}_emb_{name}.npz"
    tag = _weights_tag(weights)
    if p.exists():
        d = np.load(p)
        if d["A"].shape[0] == len(X) and "weights_tag" in d and str(d["weights_tag"]) == tag:
            return {"A": d["A"], "B": d["B"]}
        print(f"  cache {p.name} is stale (different weights or data) -> recomputing")
    t0 = time.time()
    E = foundation.embed(X[:, idx], weights)
    np.savez_compressed(p, weights_tag=np.array(tag), **E)
    print(f"  embeddings [{name}] {E['B'].shape} in {time.time() - t0:.1f} s")
    return E


def tasks_for(meta):
    ok = ~meta["bad"]
    T = {}
    for hand in sorted(meta["hand"].unique()):
        sel = ok & (meta["hand"] == hand) & (meta["kind"] == "tap")
        classes = [c for c in ["Own", "Other", "Print"] if c in set(meta.loc[sel, "viewed"])]
        T[f"viewed_{hand}"] = (sel.to_numpy(), meta.loc[sel, "viewed"].map({c: i for i, c in enumerate(classes)}), classes,
                               meta.loc[sel, "block"].to_numpy())
        sel2 = ok & (meta["hand"] == hand)
        T[f"tap_vs_rest_{hand}"] = (sel2.to_numpy(), (meta.loc[sel2, "kind"] == "tap").astype(int), ["rest", "tap"],
                                    (meta.loc[sel2, "block"] * 10 + (meta.loc[sel2, "kind"] == "tap")).to_numpy())
    if meta["hand"].nunique() == 2:
        sel = ok & (meta["kind"] == "tap")
        T["hand"] = (sel.to_numpy(), (meta.loc[sel, "hand"] == "R").astype(int), ["L", "R"], meta.loc[sel, "block"].to_numpy())
    return T


def main(argv=None):
    ap = _common.add_sub_arg(argparse.ArgumentParser())
    ap.add_argument("--n-perm", type=int, default=None)
    ap.add_argument("--no-regions", action="store_true")
    ap.add_argument("--weights", default=None)
    ap.add_argument("--finetune", action="store_true", help="also run EEGMamba-FT (overrides classify.finetune.enabled)")
    a = ap.parse_args(argv)
    cfg = load_analysis(a.config)
    if a.finetune:
        cfg["classify"]["finetune"]["enabled"] = True
    n_perm = cfg["classify"]["n_perm"] if a.n_perm is None else a.n_perm
    weights = a.weights or cfg["paths"]["weights"]
    if not __import__("pathlib").Path(weights).exists():
        print(f"!! weights not found ({weights}) -> RANDOM EEGMamba weights (pipeline test only)")
        weights = None
    M = C.models(cfg)
    for s in a.sub:
        sid, _, der, res = sub_dirs(cfg, s)
        d = np.load(der / f"{sid}_segments.npz")
        X, ch = d["X"], list(d["ch_names"])
        meta = pd.read_csv(der / f"{sid}_segments.csv")
        BP = features.band_power(X, cfg["bands"])[0].reshape(len(X), -1)
        feats = {"BP": BP}
        E = get_embeddings(X, ch, cfg, der, sid, "all", list(range(len(ch))), weights)
        feats["EEGMamba-A"], feats["EEGMamba-B"] = E["A"], E["B"]
        if not a.no_regions:
            for reg, chans in cfg["regions"].items():
                idx = [ch.index(c) for c in chans if c in ch]
                feats[f"EEGMamba-B[{reg}]"] = get_embeddings(X, ch, cfg, der, sid, reg, idx, weights)["B"]
        combos = [("BP", "LDA"), ("BP", "SVM-linear"), ("EEGMamba-A", "LR"),
                  ("EEGMamba-B", "LR"), ("EEGMamba-B", "SVM-linear"), ("EEGMamba-B", "SVM-rbf")]
        combos += [(f, "LR") for f in feats if f.startswith("EEGMamba-B[")]
        results, table = {}, []
        for task, (sel, y, classes, units) in tasks_for(meta).items():
            y = np.asarray(y)
            rounds = meta.loc[sel, "round"].to_numpy()
            R = {"classes": classes, "n": int(len(y)), "n_per_class": np.bincount(y).tolist()}
            for fname, mname in combos:
                if task.startswith("tap_vs_rest") and "[" in fname:
                    continue
                est, grid = M[mname]
                pred = C.loro_predict(est, grid, feats[fname][sel], y, rounds)
                R[f"{fname} + {mname}"] = C.scores(y, pred, classes)
            if cfg["classify"]["finetune"]["enabled"] and weights:
                pred = np.empty_like(y)
                for r in np.unique(rounds):
                    tr, te = rounds != r, rounds == r
                    pr = foundation.finetune_predict(X[sel][tr], y[tr], X[sel][te], weights, len(classes),
                                                     cfg["classify"]["finetune"], seed=cfg["seed"])
                    pred[te] = pr.argmax(1)
                R["EEGMamba-FT"] = C.scores(y, pred, classes)
            # permutation test for the best BP model and the best EEGMamba model
            keys = [k for k in R if isinstance(R[k], dict) and "bal_acc" in R[k]]
            for family in ("BP", "EEGMamba"):
                fam = [k for k in keys if k.startswith(family) and "[" not in k and "FT" not in k]
                if not fam or n_perm <= 0:
                    continue
                best = max(fam, key=lambda k: R[k]["bal_acc"])
                fname, mname = best.split(" + ")
                est, _ = M[mname]
                null = C.block_permutation(est, feats[fname][sel], y, rounds, units, n_perm, cfg["seed"])
                R[best]["perm_p"] = float((1 + np.sum(null >= R[best]["bal_acc"])) / (n_perm + 1))
                R[best]["perm_null_95"] = float(np.percentile(null, 95))
            results[task] = R
            for k in keys:
                table.append({"task": task, "model": k, "bal_acc": R[k]["bal_acc"], "kappa": R[k]["kappa"],
                              "macro_f1": R[k]["macro_f1"], "chance": R[k]["chance"], "perm_p": R[k].get("perm_p", np.nan)})
            # figure: bar chart + confusion of the best model
            tk = pd.DataFrame([t for t in table if t["task"] == task])
            fig, ax = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [2, 1]})
            ax[0].barh(tk["model"], tk["bal_acc"], color=["#DD8452" if m.startswith("BP") else "#4C72B0" for m in tk["model"]])
            ax[0].axvline(tk["chance"].iloc[0], ls="--", c="k", lw=1)
            ax[0].set_xlabel("balanced accuracy (leave-one-round-out)"); ax[0].set_xlim(0, 1)  # noqa: E702
            bk = tk.loc[tk["bal_acc"].idxmax(), "model"]
            cm = np.array(R[bk]["confusion"])
            ax[1].imshow(cm, cmap="Blues")
            for i in range(cm.shape[0]):
                for j in range(cm.shape[1]):
                    ax[1].text(j, i, cm[i, j], ha="center", va="center")
            ax[1].set_xticks(range(len(classes)), classes); ax[1].set_yticks(range(len(classes)), classes)  # noqa: E702
            ax[1].set_xlabel("predicted"); ax[1].set_ylabel("true"); ax[1].set_title(bk, fontsize=8)  # noqa: E702
            fig.suptitle(f"{sid} {task}")
            fig.tight_layout(); fig.savefig(res / f"{sid}_classify_{task}.png", dpi=110); plt.close("all")  # noqa: E702
        _common.save_json(results, res / f"{sid}_classify.json")
        tab = pd.DataFrame(table)
        tab.to_csv(res / f"{sid}_classify_table.csv", index=False)
        print(f"=== {sid}\n" + tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
