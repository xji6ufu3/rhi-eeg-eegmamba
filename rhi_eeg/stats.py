"""Statistics for one participant (block = unit of analysis, never single segments).

block_means       average segment features within each block (15 blocks in Phase 1)
perm_f_test       one-way F across viewed-hand conditions per channel x band; labels are
                  permuted *within rounds*; max-statistic over channels -> FWER-corrected p
tap_vs_rest       positive control: paired Wilcoxon (tap vs rest of the same block)
ratings_test      Friedman test of questionnaire ratings across conditions (rounds = repeated measures)
"""
import numpy as np
import pandas as pd
from scipy.stats import friedmanchisquare, wilcoxon


def block_means(F, meta, kind="tap"):
    m = meta[(meta["kind"] == kind) & (~meta["bad"])]
    groups = m.groupby("block").indices
    blocks = sorted(groups)
    Y = np.stack([F[m.index[groups[b]]].mean(0) for b in blocks])
    bm = m.drop_duplicates("block").set_index("block").loc[blocks].reset_index()
    return Y, bm


def _f_stat(Y, labels):
    """Y (n, ...) ; one-way ANOVA F along axis 0."""
    cats = np.unique(labels)
    grand = Y.mean(0)
    ssb = sum((labels == c).sum() * (Y[labels == c].mean(0) - grand) ** 2 for c in cats)
    ssw = sum(((Y[labels == c] - Y[labels == c].mean(0)) ** 2).sum(0) for c in cats)
    dfb, dfw = len(cats) - 1, len(Y) - len(cats)
    return (ssb / dfb) / (ssw / dfw + 1e-20)


def perm_f_test(Y, labels, rounds, n_perm=2000, seed=0):
    """Y (n_blocks, C, B). Returns F (C,B), p_unc (C,B), p_fwer (C,B) (max over channels per band)."""
    rng = np.random.default_rng(seed)
    labels, rounds = np.asarray(labels), np.asarray(rounds)
    F0 = _f_stat(Y, labels)
    cnt = np.zeros_like(F0)
    maxcnt = np.zeros_like(F0)
    for _ in range(n_perm):
        lp = labels.copy()
        for r in np.unique(rounds):
            idx = np.where(rounds == r)[0]
            lp[idx] = rng.permutation(lp[idx])
        Fp = _f_stat(Y, lp)
        cnt += Fp >= F0
        maxcnt += Fp.max(0, keepdims=True) >= F0
    return F0, (cnt + 1) / (n_perm + 1), (maxcnt + 1) / (n_perm + 1)


def tap_vs_rest(F, meta, ch_idx, band_idx):
    """Per block: mean tap vs mean rest of feature F[:, ch_idx, band_idx]; paired Wilcoxon."""
    rows = []
    for b, g in meta[~meta["bad"]].groupby("block"):
        t = g[g["kind"] == "tap"].index
        r = g[g["kind"] == "rest"].index
        if len(t) and len(r):
            rows.append((b, F[t][:, ch_idx, band_idx].mean(), F[r][:, ch_idx, band_idx].mean()))
    d = pd.DataFrame(rows, columns=["block", "tap", "rest"])
    if len(d) < 5:
        return d, {"n_blocks": len(d), "p": float("nan")}
    st = wilcoxon(d["tap"], d["rest"])
    diff = d["tap"] - d["rest"]
    return d, {"n_blocks": len(d), "median_diff_log10": float(diff.median()), "W": float(st.statistic),
               "p": float(st.pvalue), "effect_r_rank_biserial": float(_rank_biserial(diff))}


def _rank_biserial(diff):
    diff = np.asarray(diff)
    diff = diff[diff != 0]
    if not len(diff):
        return 0.0
    r = pd.Series(np.abs(diff)).rank().to_numpy()
    return (r[diff > 0].sum() - r[diff < 0].sum()) / r.sum()


def ratings_test(ratings):
    out = {}
    if ratings is None or not len(ratings):
        return out
    for (hand, item), g in ratings.groupby(["hand", "item"]):
        pv = g.pivot_table(index="round", columns="viewed", values="rating")
        pv = pv.dropna()
        res = {"mean": g.groupby("viewed")["rating"].mean().round(2).to_dict(), "n_rounds": int(len(pv))}
        if pv.shape[1] >= 3 and len(pv) >= 3:
            st = friedmanchisquare(*[pv[c] for c in pv.columns])
            res.update(chi2=float(st.statistic), p=float(st.pvalue))
        out[f"{hand}|{item}"] = res
    return out
