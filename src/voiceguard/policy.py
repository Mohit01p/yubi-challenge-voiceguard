from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def load_policy(path=None):
    p = Path(path) if path else ROOT / "policy" / "policy.yaml"
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)