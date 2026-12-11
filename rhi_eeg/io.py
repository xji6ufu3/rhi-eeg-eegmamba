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
    ev = pd.read_csv(Path(raw_dir) / f"{sid}_task-rhi_events.csv", encoding="utf-8-sig")
    ev = ev[ev["event"] != "aborted"].reset_index(drop=True)
    rp = Path(raw_dir) / f"{sid}_task-rhi_ratings.csv"
    ratings = pd.read_csv(rp, encoding="utf-8-sig") if rp.exists() else None
    return ev, ratings


def align(raw, log, offset=None):
    """Add column `eeg_time` (s, relative to raw start) to every CSV event. Returns (log, info)."""
    sf = raw.info["sfreq"]
    ev = read_events(raw)
    log = log.copy()
    is_block = log["event"] == "block_start"
    csv_codes = log.loc[is_block, "code"].astype(int).to_numpy()
    eeg_block = ev[np.isin(ev[:, 1], list(EC.BLOCK_CODES))] if len(ev) else np.zeros((0, 2), int)
    info = {"n_eeg_events": int(len(ev)), "n_eeg_block_starts": int(len(eeg_block)),
            "n_csv_block_starts": int(len(csv_codes))}
    if offset is None and len(eeg_block) == len(csv_codes) and len(csv_codes) >= 2 \
            and np.array_equal(eeg_block[:, 1], csv_codes):
        t_eeg = (eeg_block[:, 0] - raw.first_samp) / sf
        t_csv = log.loc[is_block, "t"].astype(float).to_numpy()
        slope, icpt = np.polyfit(t_csv, t_eeg, 1)
        resid = t_eeg - (slope * t_csv + icpt)
        info.update(method="triggers", slope=float(slope), intercept=float(icpt),
                    max_residual_ms=float(np.abs(resid).max() * 1000))
        log["eeg_time"] = slope * log["t"].astype(float) + icpt
    else:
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


def block_table(log):
    """One row per block: tapping onset (first press), rest start / end, labels (EEG time, s)."""
    rows = []
    for b, g in log[log["block"].notna() & (log["block"] != "")].groupby("block"):
        g = g.set_index("event")
        first = g.iloc[0]

        def tt(name):
            v = g.loc[name, "eeg_time"] if name in g.index else np.nan
            return float(v.iloc[0]) if isinstance(v, pd.Series) else float(v)
        rows.append({"block": int(float(b)), "round": int(float(first["round"])), "hand": first["hand"],
                     "viewed": first["viewed"], "tap_on": tt("tap_press"), "block_end": tt("block_end"),
                     "rest_start": tt("rest_start"), "rest_end": tt("rest_end")})
    return pd.DataFrame(rows).sort_values("block").reset_index(drop=True)
