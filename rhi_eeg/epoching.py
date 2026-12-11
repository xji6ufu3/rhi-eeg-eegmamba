"""Cut the preprocessed recording into analysis units.

segments  4-s non-overlapping pieces of the 20-60 s window of each tapping block
          (label = viewed hand) and of each rest period (label = 'Rest').
          X: (N, 32, 800) float32 in uV at 200 Hz  -> EEGMamba input is X.reshape(N, 32, 4, 200)
          meta: one row per segment (block, round, hand, viewed, kind, seg_idx, t_in_block, bad)
tap epochs  press-locked mne.Epochs (tap_tmin..tap_tmax) inside the analysis window,
          with metadata, for ERD / time-frequency / time-resolved decoding.
"""
import mne
import numpy as np
import pandas as pd


def segments(raw, blocks, cfg):
    E = cfg["epoching"]
    sf = raw.info["sfreq"]
    n_seg_samp = int(round(E["seg_len"] * sf))
    data = raw.get_data(picks="eeg", units="uV")
    X, rows = [], []
    for _, b in blocks.iterrows():
        spans = []
        if np.isfinite(b["tap_on"]):
            start = b["tap_on"] + E["discard_first"]
            n = int(E["analysis_len"] // E["seg_len"])
            spans += [("tap", b["viewed"], start + k * E["seg_len"], k) for k in range(n)]
        if np.isfinite(b["rest_start"]) and np.isfinite(b["rest_end"]):
            start = b["rest_start"] + E["rest_skip"]
            n = int((b["rest_end"] - start) // E["seg_len"])
            spans += [("rest", "Rest", start + k * E["seg_len"], k) for k in range(n)]
        for kind, label, t0, k in spans:
            i0 = int(round(t0 * sf))
            if i0 < 0 or i0 + n_seg_samp > data.shape[1]:
                continue
            seg = data[:, i0:i0 + n_seg_samp]
            X.append(seg.astype(np.float32))
            rows.append({"block": int(b["block"]), "round": int(b["round"]), "hand": b["hand"],
                         "viewed": b["viewed"], "kind": kind, "label": label, "seg_idx": k,
                         "t_in_block": (E["discard_first"] + k * E["seg_len"]) if kind == "tap" else k * E["seg_len"],
                         "onset_s": t0, "ptp_uv": float(np.ptp(seg, axis=1).max())})
    X = np.stack(X)
    meta = pd.DataFrame(rows)
    meta["bad"] = meta["ptp_uv"] > E.get("reject_uv", 250.0)
    return X, meta


def tap_epochs(raw, log, cfg):
    """Press-locked epochs (only presses inside the analysis window of each block)."""
    E = cfg["epoching"]
    sf = raw.info["sfreq"]
    presses = log[log["event"] == "tap_press"].copy()
    presses["block"] = presses["block"].astype(float).astype(int)
    on = presses.groupby("block")["eeg_time"].transform("min")
    presses = presses[presses["eeg_time"] >= on + E["discard_first"] - 1e-6]
    ev = np.column_stack([np.round(presses["eeg_time"].to_numpy() * sf).astype(int) + raw.first_samp,
                          np.zeros(len(presses), int), np.ones(len(presses), int)])
    md = presses[["block", "round", "hand", "viewed"]].reset_index(drop=True)
    md["round"] = md["round"].astype(float).astype(int)
    ep = mne.Epochs(raw, ev, {"press": 1}, tmin=E["tap_tmin"], tmax=E["tap_tmax"], baseline=None,
                    metadata=md, preload=True, picks="eeg", reject_by_annotation=False, verbose=False)
    return ep
