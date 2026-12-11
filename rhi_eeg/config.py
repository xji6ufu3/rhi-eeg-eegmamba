"""Load YAML configs and resolve paths relative to the project root."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_analysis(path=None):
    cfg = load_yaml(path or ROOT / "config" / "analysis.yaml")
    for k, v in cfg["paths"].items():
        p = Path(v)
        cfg["paths"][k] = p if p.is_absolute() else ROOT / p
    return cfg


def load_experiment(path=None):
    return load_yaml(path or ROOT / "config" / "experiment.yaml")


def sub_id(sub):
    """'1' / '01' / 'sub-01' -> 'sub-01'."""
    s = str(sub)
    if s.startswith("sub-"):
        return s
    return f"sub-{int(s):02d}" if s.isdigit() else f"sub-{s}"


def sub_dirs(cfg, sub):
    sid = sub_id(sub)
    raw = cfg["paths"]["raw_dir"] / sid
    der = cfg["paths"]["deriv_dir"] / sid
    res = cfg["paths"]["results_dir"] / sid
    for d in (der, res):
        d.mkdir(parents=True, exist_ok=True)
    return sid, raw, der, res
