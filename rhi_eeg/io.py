"""Read EEG recordings, their trigger events and the PsychoPy CSV log, and align them.

Supported EEG formats (by extension): CURRY .cdt/.dat (CURRY 7-9), .fif, .edf, .bdf,
EEGLAB .set, BrainVision .vhdr.  If CURRY files cannot be read directly, export from
CURRY 9 to EDF/BDF (keep the trigger channel) and use that file.

Alignment strategy
  1. Triggers found in the EEG: block-start codes in the EEG must equal the block sequence
     in the CSV log (checked); every CSV event is mapped to EEG time with a linear fit
     (offset + clock drift) on the matched block-start events.
  2. No usable triggers (hardware failure): fall back to the CSV times plus a manual offset
     (--offset seconds = EEG time of the exp_start event), reported as a warning.
"""
from pathlib import Path

import mne
import numpy as np
import pandas as pd

from . import event_codes as EC

EEG_EXT = [".cdt", ".dat", ".fif", ".edf", ".bdf", ".set", ".vhdr"]


def find_eeg_file(raw_dir):
    files = [p for p in sorted(Path(raw_dir).iterdir()) if p.suffix.lower() in EEG_EXT
             and not p.name.endswith("_events.csv")]
    if not files:
        raise FileNotFoundError(f"no EEG file ({', '.join(EEG_EXT)}) in {raw_dir}")
    pri = {e: i for i, e in enumerate(EEG_EXT)}
    return min(files, key=lambda p: pri[p.suffix.lower()])


def read_raw(path):
    path = Path(path)
    ext = path.suffix.lower()
    if ext in (".cdt", ".dat"):
        raw = mne.io.read_raw_curry(path, preload=True)
    else:
        raw = mne.io.read_raw(path, preload=True)
    return raw


def read_events(raw):
    """Return (n, 2) array [sample, code]. Uses a stim channel if present, else numeric annotations."""
    stim = mne.pick_types(raw.info, stim=True)
    if len(stim):
        ev = mne.find_events(raw, stim_channel=raw.ch_names[stim[0]], shortest_event=1, verbose=False)
        if len(ev):
            return ev[:, [0, 2]]
    rows = []
    for ann in raw.annotations:
        try:
            code = int(float(str(ann["description"]).split("/")[-1].strip()))
        except ValueError:
            continue
        rows.append((raw.time_as_index(ann["onset"], use_rounding=True)[0] + raw.first_samp, code))
    return np.array(rows, dtype=int).reshape(-1, 2)


def read_log(raw_dir, sid):
    """Read the PsychoPy CSV logs.

    Each launch of run_experiment.py (first start or a --start-block resume) begins with an
    `exp_start` row and restarts the PsychoPy clock at 0, so a `run` column (1, 2, ...) is added:
    times are only comparable within a run.  Ratings keep the last answer per (block, item),
    so a questionnaire repeated after a resume replaces the aborted one."""
    ev = pd.read_csv(Path(raw_dir) / f"{sid}_task-rhi_events.csv", encoding="utf-8-sig")
    ev["run"] = (ev["event"] == "exp_start").cumsum().clip(lower=1)
    ev = ev[ev["event"] != "aborted"].reset_index(drop=True)
    rp = Path(raw_dir) / f"{sid}_task-rhi_ratings.csv"
    ratings = pd.read_csv(rp, encoding="utf-8-sig") if rp.exists() else None
    if ratings is not None and len(ratings):
        ratings = ratings.drop_duplicates(["block", "item"], keep="last").reset_index(drop=True)
    return ev, ratings


def align(raw, log, offset=None):
    """Add column `eeg_time` (s, relative to raw start) to every CSV event. Returns (log, info).

    The block-start trigger codes in the EEG must equal the CSV block_start codes in order
    (aborted attempts included, since their triggers were sent too).  Each run has its own clock,
    so the linear map t_csv -> t_eeg (clock drift + offset) is fitted per run.  A run with a single
    block start borrows the drift of the other runs."""
    sf = raw.info["sfreq"]
    ev = read_events(raw)
    log = log.copy()
    if "run" not in log:
        log["run"] = 1
    is_block = (log["event"] == "block_start").to_numpy()
    csv_codes = log.loc[is_block, "code"].astype(int).to_numpy()
    eeg_block = ev[np.isin(ev[:, 1], list(EC.BLOCK_CODES))] if len(ev) else np.zeros((0, 2), int)
    runs = sorted(log["run"].unique())
    info = {"n_eeg_events": int(len(ev)), "n_eeg_block_starts": int(len(eeg_block)),
            "n_csv_block_starts": int(len(csv_codes)), "n_runs": len(runs)}
    if offset is None and len(eeg_block) == len(csv_codes) and len(csv_codes) >= 2 \
            and np.array_equal(eeg_block[:, 1], csv_codes):
        t_eeg_all = (eeg_block[:, 0] - raw.first_samp) / sf
        run_of_block = log.loc[is_block, "run"].to_numpy()
        t_csv_all = log.loc[is_block, "t"].astype(float).to_numpy()
        fits = {}
        for r in runs:
            m = run_of_block == r
            if m.sum() >= 2:
                fits[r] = np.polyfit(t_csv_all[m], t_eeg_all[m], 1)
        slope_ref = float(np.median([f[0] for f in fits.values()])) if fits else 1.0
        log["eeg_time"] = np.nan
        resid_all, per_run = [], []
        for r in runs:
            m = run_of_block == r
            if r in fits:
                slope, icpt = fits[r]
            elif m.sum() == 1:
                slope, icpt = slope_ref, t_eeg_all[m][0] - slope_ref * t_csv_all[m][0]
            else:
                per_run.append({"run": int(r), "n_block_starts": 0})
                continue                       # run aborted before any block: nothing to align
            resid_all.extend(t_eeg_all[m] - (slope * t_csv_all[m] + icpt))
            rows = (log["run"] == r).to_numpy()
            log.loc[rows, "eeg_time"] = slope * log.loc[rows, "t"].astype(float) + icpt
            per_run.append({"run": int(r), "n_block_starts": int(m.sum()), "slope": float(slope), "intercept": float(icpt)})
        info.update(method="triggers", runs=per_run, max_residual_ms=float(np.abs(resid_all).max() * 1000))
        if len(per_run) == 1:
            info.update(slope=per_run[0]["slope"], intercept=per_run[0]["intercept"])
    else:
        if len(runs) > 1:
            raise RuntimeError(
                f"The log has {len(runs)} runs (the experiment was resumed) but the EEG block-start codes "
                f"{eeg_block[:, 1].tolist() if len(eeg_block) else []} != CSV {csv_codes.tolist()}; a single "
                "offset cannot align several runs. Fix the trigger/marker list first.")
        if offset is None:
            # try exp_start trigger as a single anchor
            es = ev[ev[:, 1] == EC.EXP_START] if len(ev) else []
            if len(es):
                offset = (es[0, 0] - raw.first_samp) / sf - float(log.loc[log["event"] == "exp_start", "t"].iloc[0])
            else:
                raise RuntimeError(
                    f"Cannot align: EEG block-start codes {eeg_block[:, 1].tolist() if len(eeg_block) else []} "
                    f"!= CSV {csv_codes.tolist()}. Check triggers, or pass --offset <EEG time of exp_start>.")
        info.update(method="offset", offset=float(offset))
        log["eeg_time"] = log["t"].astype(float) + offset
        print(f"WARNING: aligned by a constant offset ({offset:.3f} s); verify visually.")
    return log, info


def keep_last_attempt(log):
    """If a block was started more than once (aborted, then redone after --start-block),
    keep only its events from the last run that started it. Returns (log, dropped_blocks)."""
    if "run" not in log:
        return log, []
    blk = log["block"].where(log["block"].astype(str) != "")
    starts = log[log["event"] == "block_start"]
    last_run = starts.groupby(starts["block"].astype(float))["run"].max()
    attempts = starts.groupby(starts["block"].astype(float))["run"].nunique()
    keep = pd.Series(True, index=log.index)
    has_blk = blk.notna()
    b = blk[has_blk].astype(float)
    keep[has_blk] = log.loc[has_blk, "run"].to_numpy() == b.map(last_run).to_numpy()
    dropped = [int(k) for k, v in attempts.items() if v > 1]
    return log[keep].reset_index(drop=True), dropped


TAP_ONSET_AFTER_BLOCK_START = 0.1   # run_experiment.py starts the first tap cycle 0.1 s after block_start


def block_table(log):
    """One row per block: tapping onset, rest start / end, labels (EEG time, s).
    The tapping onset is taken from the block_start marker (+0.1 s, as programmed), not from the
    individual press events, whose timing is only the beep time."""
    rows = []
    for b, g in log[log["block"].notna() & (log["block"] != "")].groupby("block"):
        g = g.set_index("event")
        first = g.iloc[0]

        def tt(name):
            v = g.loc[name, "eeg_time"] if name in g.index else np.nan
            return float(v.iloc[0]) if isinstance(v, pd.Series) else float(v)
        rows.append({"block": int(float(b)), "round": int(float(first["round"])), "hand": first["hand"],
                     "viewed": first["viewed"], "tap_on": tt("block_start") + TAP_ONSET_AFTER_BLOCK_START, "block_end": tt("block_end"),
                     "rest_start": tt("rest_start"), "rest_end": tt("rest_end")})
    return pd.DataFrame(rows).sort_values("block").reset_index(drop=True)
