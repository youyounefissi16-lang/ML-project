"""Shared configuration and helpers (import this from every script)."""
from pathlib import Path
import json
import hashlib
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data"
RAW = DATA / "raw"
FIG = ROOT / "Results" / "Figures"
TAB = ROOT / "Results" / "Tables"
for _p in (DATA, RAW, FIG, TAB):
    _p.mkdir(parents=True, exist_ok=True)

RAW_FILE = RAW / "precision_agriculture_dataset.csv"
TARGET = "environmental_condition"
TIMESTAMP = "timestamp"
DATASET_VERSION = "v1.0"
SCRIPT_VERSION = "1.0"
SEED = 42
FREQ_MIN = 30          # expected sampling interval (minutes), verified in Phase 1/2
GAP_ROWS = 48          # 24 h gap = 48 rows only if the 30-min interval is verified
TEST_FRACTION = 0.15   # last 15 % of the timeline = final test set

# Columns that directly reveal the target (see cleaning_decisions.csv for evidence)
LEAKY = ["irrigation_status", "irrigation_amount_l", "water_flow_rate_l_min"]
# Audit / spatial metadata: kept out of the predictors
METADATA = ["sensor_node_id", "field_zone", "latitude", "longitude"]


def save_json(obj, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_clean():
    return pd.read_csv(DATA / "data_clean.csv", parse_dates=[TIMESTAMP])


def load_meta():
    return pd.read_csv(DATA / "data_metadata.csv")


def class_counts_table(y, **keys):
    """Long table (class, count, proportion) for a label Series, with extra key columns."""
    vc = y.value_counts()
    out = pd.DataFrame({"class": vc.index, "count": vc.values})
    out["proportion"] = out["count"] / out["count"].sum()
    for k, v in keys.items():
        out[k] = v
    cols = list(keys) + ["class", "count", "proportion"]
    return out[cols].sort_values(list(keys) + ["class"]).reset_index(drop=True)
