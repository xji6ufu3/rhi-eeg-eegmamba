# -*- coding: utf-8 -*-
"""Download the official EEGMamba pretrained checkpoint (MIT licence, ~13 MB).
Source: huggingface.co/weighting666/EEGMamba  (linked from github.com/wjq-learning/EEGMamba)

usage: python scripts/00_download_weights.py [--url URL]
If the download fails (file renamed / no internet), download it in a browser and save it to
models/pretrained_EEGMamba.pth, then run scripts/00_check_env.py.
"""
import argparse
import urllib.request

import _common  # noqa: F401
from rhi_eeg.config import load_analysis

URL = "https://huggingface.co/weighting666/EEGMamba/resolve/main/pretrained_EEGMamba.pth"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    a = ap.parse_args()
    dst = load_analysis()["paths"]["weights"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        print("already exists:", dst)
        return
    print("downloading", a.url)
    urllib.request.urlretrieve(a.url, dst)
    print("saved", dst, f"{dst.stat().st_size / 1e6:.1f} MB -> now run scripts/00_check_env.py")


if __name__ == "__main__":
    main()
