"""Shared helpers for the numbered scripts."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import mne  # noqa: E402
import numpy as np  # noqa: E402

mne.set_log_level("WARNING")


class NpEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        return super().default(o)


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, cls=NpEncoder)
    print("  saved", path)


def add_sub_arg(ap):
    ap.add_argument("--sub", required=True, nargs="+", help="participant number(s), e.g. 1 2")
    ap.add_argument("--config", default=None, help="analysis config (default config/analysis.yaml)")
    return ap
