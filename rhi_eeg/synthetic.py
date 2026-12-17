"""Synthetic recording that follows the real protocol -> test the whole pipeline before recording.

1. run the experiment script in --simulate mode logic (schedule + timing) to get a CSV log,
2. build a 32-channel 1000-Hz mne Raw with pink-ish noise + alpha, plus:
     - tapping: mu/beta suppression over the contralateral sensorimotor cortex (C3 right hand, C4 left hand)
     - condition effect (known ground truth): centro-parietal alpha/beta lower for Own < Other < Print
     - a short tap-evoked response at each press
     - 60-Hz line noise and occasional blinks on Fp1/Fp2 (to exercise the filters / ICA)
   and a stim channel 'STI' carrying the same trigger codes as the real experiment,
3. save <raw_dir>/sub-XX/sub-XX_task-rhi_eeg.fif + _events.csv + _ratings.csv.
"""
import numpy as np
import pandas as pd
import mne

from . import event_codes as EC
from .schedule import make_schedule

RATING_COLS = ["subject", "block", "round", "hand", "viewed", "item", "rating", "t"]
COND_GAIN = {"Own": 0.55, "Other": 0.75, "Print": 1.0}   # multiplier on centro-parietal alpha/beta


def simulate_log(sub, ecfg, setup_s=20.0, q_s=15.0):
    T = ecfg["timing"]
    rows, t = [], 5.0
    sid = f"sub-{int(sub):02d}"

    def add(ev, code, b=None, tt=None):
        b = b or {}
        rows.append({"subject": sid, "block": b.get("block", ""), "round": b.get("round", ""), "hand": b.get("hand", ""),
                     "viewed": b.get("viewed", ""), "event": ev, "code": code, "t": round(tt if tt is not None else t, 4),
                     "wall_time": ""})
    add("exp_start", EC.EXP_START)
    ratings, last = [], None
    rng = np.random.default_rng(int(sub))
    for b in make_schedule(sub, ecfg):
        if b["round"] != last:
            t += 1.0
            add("round_start", EC.ROUND_BASE + b["round"], b)
            last = b["round"]
        t += setup_s + 3
        add("block_start", EC.block_code(b["hand"], b["viewed"]), b)
        on = t + 0.1
        n = int(T["tapping"] // (T["press"] + T["release"]))
        for c in range(n):
            tp = on + c * (T["press"] + T["release"])
            add("tap_press", EC.TAP_PRESS, b, tp)
            add("tap_release", EC.TAP_RELEASE, b, tp + T["press"])
        t = on + T["tapping"]
        add("block_end", EC.BLOCK_END, b)
        with_q = ecfg["questionnaire"].get("enabled", True)
        if with_q:
            add("question", EC.QUESTION, b)
        base = {"Own": 6, "Other": 4.5, "Print": 3}[b["viewed"]]
        for item in ecfg["questionnaire"]["items"] if with_q else []:
            v = int(np.clip(round(base + rng.normal(0, 0.8) - (2 if "control" in item["id"] else 0)), 1, 7))
            ratings.append({"subject": sid, "block": b["block"], "round": b["round"], "hand": b["hand"],
                            "viewed": b["viewed"], "item": item["id"], "rating": v, "t": t})
        t += q_s if with_q else 0
        add("shake", EC.SHAKE, b)
        t += T["shake"]
        add("rest_start", EC.REST_START, b)
        t += T["rest"]
        add("rest_end", EC.REST_END, b)
    t += 2
    add("exp_end", EC.EXP_END)
    return pd.DataFrame(rows), pd.DataFrame(ratings, columns=RATING_COLS), t + 5


def _band_noise(rng, n, sf, lo, hi):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / sf)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n)


def make_raw(log, dur, ch_names, sub=90, sf=1000.0, effect=1.0, clock_drift=1.00002, t_offset=3.0):
    rng = np.random.default_rng(1000 + int(sub))
    n = int(dur * sf)
    C = len(ch_names)
    t = np.arange(n) / sf
    # background: 1/f noise (independent per channel) + shared component
    white = rng.standard_normal((C, n))
    W = np.fft.rfft(white, axis=1)
    f = np.fft.rfftfreq(n, 1 / sf)
    W /= np.maximum(f, 1.0) ** 0.9
    data = np.fft.irfft(W, n, axis=1)
    data = data / data.std(axis=1, keepdims=True) * 8.0                      # ~8 uV
    alpha = _band_noise(rng, n, sf, 8, 13)
    beta = _band_noise(rng, n, sf, 15, 25)
    alpha, beta = alpha / alpha.std() * 6.0, beta / beta.std() * 3.0
    # modulation of sensorimotor rhythms, separately for the left and right hemisphere:
    # touching the RIGHT hand suppresses mu/beta mostly over the LEFT hemisphere (C3) and vice versa
    gainL, gainR = np.ones(n), np.ones(n)
    occ = np.ones(n)
    lg = log.copy()
    lg["te"] = lg["t"].astype(float) * clock_drift + t_offset               # EEG clock != PsychoPy clock
    blocks = lg[lg["event"] == "block_start"]
    for _, b in blocks.iterrows():
        on = b["te"] + 0.1
        i0, i1 = int(on * sf), int((on + 60) * sf)
        g = 0.8 * (1 - effect + effect * COND_GAIN[b["viewed"]]) if effect else 0.8
        contra, ipsi = (gainL, gainR) if b.get("hand", "R") == "R" else (gainR, gainL)
        contra[i0:i1] = g
        ipsi[i0:i1] = 0.5 * (1 + g)          # weaker ipsilateral suppression
        occ[i0:i1] = 1.0
    pos = {c: i for i, c in enumerate(ch_names)}
    left = ("C3", "CP3", "FC3", "P3")
    right = ("C4", "CP4", "FC4", "P4")
    mid = ("Cz", "CPz", "Pz")
    wL = np.array([1.0 if c in left else 0.5 if c in mid else 0.1 for c in ch_names])
    wR = np.array([1.0 if c in right else 0.5 if c in mid else 0.1 for c in ch_names])
    w_occ = np.array([1.0 if c in ("O1", "Oz", "O2", "PO3", "PO4") else 0.2 for c in ch_names])
    data += np.outer(wL, (alpha + beta) * gainL) + np.outer(wR, (alpha + beta) * gainR) \
        + np.outer(w_occ, alpha * 1.2 * occ)
    # tap-evoked response at each press, over the hemisphere contralateral to the touched hand
    erp = np.exp(-((np.arange(int(0.5 * sf)) / sf - 0.15) ** 2) / (2 * 0.04 ** 2)) * 6.0
    for _, e in lg[lg["event"] == "tap_press"].iterrows():
        i = int(e["te"] * sf)
        chs = ("C3", "CP3") if e.get("hand", "R") == "R" else ("C4", "CP4")
        for ch, w in ((chs[0], 1.0), (chs[1], 0.8), ("Cz", 0.5)):
            if ch in pos and i + len(erp) < n:
                data[pos[ch], i:i + len(erp)] += w * erp
    # line noise + blinks
    data += 4.0 * np.sin(2 * np.pi * 60 * t)
    blink = np.hanning(int(0.3 * sf)) * 80
    for bt in rng.uniform(5, dur - 5, int(dur / 6)):
        i = int(bt * sf)
        for ch, w in (("Fp1", 1.0), ("Fp2", 1.0), ("F3", 0.4), ("F4", 0.4), ("Fz", 0.4)):
            if ch in pos:
                data[pos[ch], i:i + len(blink)] += w * blink
    stim = np.zeros((1, n))
    for _, e in lg.iterrows():
        if e["code"] != "" and not pd.isna(e["code"]):
            i = int(round(e["te"] * sf))
            stim[0, i:i + int(0.01 * sf)] = int(e["code"])
    info = mne.create_info(list(ch_names) + ["STI"], sf, ["eeg"] * C + ["stim"])
    raw = mne.io.RawArray(np.vstack([data * 1e-6, stim]), info, verbose=False)
    return raw
