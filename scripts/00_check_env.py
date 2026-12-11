# -*- coding: utf-8 -*-
"""Step 0: check the analysis environment (packages, GPU, config, EEGMamba weights).
usage: python scripts/00_check_env.py
"""
import importlib
import platform

import _common  # noqa: F401
from rhi_eeg.config import load_analysis, load_experiment

PKGS = ["numpy", "scipy", "pandas", "matplotlib", "mne", "sklearn", "torch", "yaml"]


def main():
    ok = True
    print("Python", platform.python_version(), platform.system())
    for p in PKGS:
        try:
            m = importlib.import_module(p)
            print(f"  [OK] {p:<11} {getattr(m, '__version__', '')}")
        except ImportError:
            ok = False
            print(f"  [!!] {p:<11} missing -> pip install -r requirements-analysis.txt")
    try:
        import torch
        print("  CUDA available:", torch.cuda.is_available(),
              torch.cuda.get_device_name(0) if torch.cuda.is_available() else "(CPU is fine: 32x4 tokens per segment)")
    except ImportError:
        pass
    cfg = load_analysis()
    ecfg = load_experiment()
    print("  channels in config:", len(cfg["channels"]), "| hands:", ecfg["hands"], "| rounds:", ecfg["n_rounds"])
    if len(set(cfg["channels"])) != len(cfg["channels"]):
        ok = False
        print("  [!!] duplicated channel names in config/analysis.yaml")
    w = cfg["paths"]["weights"]
    if w.exists():
        try:
            from rhi_eeg.eegmamba_torch import load_pretrained
            import torch
            m = load_pretrained(str(w))
            n = sum(p.numel() for p in m.parameters())
            y = m(torch.zeros(1, 32, 4, 200))
            print(f"  [OK] EEGMamba weights load (strict), {n / 1e6:.2f} M params, output {tuple(y.shape)}")
        except Exception as e:  # noqa
            ok = False
            print("  [!!] weights exist but failed to load:", e)
    else:
        print(f"  [--] weights not found at {w} -> python scripts/00_download_weights.py "
              "(pipeline still runs with random weights for testing)")
    print("ENVIRONMENT OK" if ok else "FIX THE ITEMS MARKED [!!]")


if __name__ == "__main__":
    main()
