"""Preprocessing: channel mapping -> notch -> band-pass -> resample -> bad channels -> ICA
-> interpolate -> average reference.  Parameters come from config/analysis.yaml.
"""
import inspect
import warnings

import mne
import numpy as np

# MNE >= 1.13 renamed the template 10-20 montage; use whichever this MNE version has
MONTAGE = "colin27_1020" if "colin27_1020" in mne.channels.get_builtin_montages() else "standard_1020"


def map_channels(raw, wanted, eog):
    """Case-insensitive rename to the config names; set EOG types; keep only wanted + EOG."""
    lut = {c.lower(): c for c in wanted + list(eog)}
    raw.rename_channels({c: lut[c.lower()] for c in raw.ch_names if c.lower() in lut and c != lut[c.lower()]})
    eog_present = [c for c in eog if c in raw.ch_names]
    if eog_present:
        raw.set_channel_types({c: "eog" for c in eog_present})
    missing = [c for c in wanted if c not in raw.ch_names]
    if missing:
        raise ValueError(f"channels missing in the recording: {missing}\n"
                         f"recording has: {raw.ch_names}\n-> edit `channels:` in config/analysis.yaml")
    raw.pick(wanted + eog_present)
    raw.reorder_channels(wanted + eog_present)
    raw.set_channel_types({c: "eeg" for c in wanted})
    raw.set_montage(MONTAGE, match_case=False, on_missing="warn")
    return raw, eog_present


def detect_bad_channels(raw, z=5.0):
    x = raw.get_data(picks="eeg")
    sd = np.log(x.std(axis=1) + 1e-20)
    zs = (sd - np.median(sd)) / (1.4826 * np.median(np.abs(sd - np.median(sd))) + 1e-12)
    flat = x.std(axis=1) < 1e-7
    names = np.array(mne.pick_info(raw.info, mne.pick_types(raw.info, eeg=True)).ch_names)
    return sorted(set(names[(np.abs(zs) > z) | flat]))


def run(raw, cfg, ica_exclude=None, manual_bads=None, log=print):
    P = cfg["preprocess"]
    raw, eog = map_channels(raw, cfg["channels"], cfg.get("eog_channels") or [])
    report = {"orig_sfreq": raw.info["sfreq"], "eog": eog}
    if P["notch"]:
        nyq = raw.info["sfreq"] / 2
        freqs = [f for f in np.arange(P["notch"], nyq, P["notch"])]
        raw.notch_filter(freqs, picks=["eeg", "eog"], verbose=False)
    raw.filter(P["l_freq"], min(P["h_freq"], raw.info["sfreq"] / 2 - 1), picks=["eeg", "eog"], verbose=False)
    if raw.info["sfreq"] != P["resample"]:
        raw.resample(P["resample"], verbose=False)
    bads = detect_bad_channels(raw, P["bad_channel_z"]) + list(manual_bads or [])
    raw.info["bads"] = sorted(set(bads))
    report["bad_channels"] = raw.info["bads"]
    log(f"  bad channels: {raw.info['bads']}")
    ica = None
    if P["ica"]:
        fit = raw.copy().filter(1.0, None, verbose=False)
        kw = {"rng" if "rng" in inspect.signature(mne.preprocessing.ICA).parameters else "random_state": P["ica_random_state"]}
        try:
            import picard  # noqa: F401  (faster, more robust; pip install python-picard)
            kw.update(method="picard", fit_params=dict(ortho=True, extended=True))
        except ImportError:
            pass
        ica = mne.preprocessing.ICA(n_components=min(P["ica_n_components"], len(cfg["channels"]) - len(bads) - 1),
                                    max_iter=1000, **kw)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ica.fit(fit, picks="eeg", decim=P.get("ica_decim", 2), verbose=False)
        if ica_exclude is not None:
            excl, how = list(ica_exclude), "manual (--ica-exclude)"
        else:
            proxy = eog or [c for c in ("Fp1", "Fp2") if c in raw.ch_names]   # no EOG -> frontal-pole proxy
            excl = [int(i) for i in ica.find_bads_eog(fit, ch_name=proxy, verbose=False)[0]] if proxy else []
            how = f"auto, EOG reference = {proxy}"
        ica.exclude = excl
        report["ica_exclude"] = [int(i) for i in excl]
        report["ica_exclude_method"] = how
        log(f"  ICA components excluded: {excl} [{how}] -> check the component figure; override with --ica-exclude")
        ica.apply(raw, verbose=False)
    if raw.info["bads"]:
        raw.interpolate_bads(reset_bads=True, verbose=False)
    raw.set_eeg_reference(P["reference"], projection=False, verbose=False)
    if eog:
        raw.drop_channels(eog)
    return raw, ica, report
