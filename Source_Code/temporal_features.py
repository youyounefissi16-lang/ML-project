"""Step 10 - Feature engineering for time series (past information only).

Usage:  python temporal_features.py     -> Data/temporal_features.csv + Data/temporal_feature_manifest.json

Features (all deterministic, no parameter is learned from data):
  hour_sin, hour_cos        daily-cycle encoding of the timestamp hour (justified by the hourly profiles in Phase 2)
  lag1_<v>, lag2_<v>        previous and second-previous reading of the SAME sensor (shift within sensor_node_id)
  rm3_<v>                   mean of the 3 previous readings of the same sensor (window ends one step BEFORE the current row)
  hours_since_prev_reading  hours elapsed since the same sensor's previous reading (past only)
No target value is ever used. Rows without enough history (first 1-3 readings of each sensor) get NaN and are
imputed inside each CV fold with the training-fitted imputer.
"""
from common import *

LAG_VARS = ["air_temperature_c", "relative_humidity_pct", "soil_moisture_pct"]


def build_temporal_features(clean: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    df = clean[["row_id", TIMESTAMP] + LAG_VARS].merge(meta[["row_id", "sensor_node_id"]], on="row_id")
    df = df.sort_values([TIMESTAMP, "row_id"]).reset_index(drop=True)
    out = pd.DataFrame({"row_id": df["row_id"]})
    hour = df[TIMESTAMP].dt.hour + df[TIMESTAMP].dt.minute / 60
    out["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    g = df.groupby("sensor_node_id", sort=False)
    for v in LAG_VARS:
        out[f"lag1_{v}"] = g[v].shift(1)
        out[f"lag2_{v}"] = g[v].shift(2)
        out[f"rm3_{v}"] = g[v].transform(lambda s: s.shift(1).rolling(3, min_periods=3).mean())
    out["hours_since_prev_reading"] = g[TIMESTAMP].diff().dt.total_seconds() / 3600
    return out.sort_values("row_id").reset_index(drop=True)


FEATURE_COLUMNS = (["hour_sin", "hour_cos", "hours_since_prev_reading"]
                   + [f"{p}_{v}" for v in LAG_VARS for p in ("lag1", "lag2", "rm3")])

if __name__ == "__main__":
    feats = build_temporal_features(load_clean(), load_meta())
    feats.to_csv(DATA / "temporal_features.csv", index=False)
    n_na = feats[FEATURE_COLUMNS].isna().sum()
    save_json(dict(
        dataset_version=DATASET_VERSION, script="temporal_features.py",
        source_columns=LAG_VARS + [TIMESTAMP, "sensor_node_id"],
        features=dict(
            hour_sin="sin(2*pi*hour/24)", hour_cos="cos(2*pi*hour/24)",
            lag1="previous available measurement of the same sensor",
            lag2="measurement two readings earlier for the same sensor",
            rm3="mean of the 3 readings preceding the current one (same sensor)",
            hours_since_prev_reading="timestamp - previous timestamp of the same sensor, in hours"),
        lag_direction="past only (shift(+k) within sensor); no future information",
        grouping="computed separately for each sensor_node_id because rows of different sensors are interleaved in one global stream",
        availability_assumption="at prediction time the sensor's previous readings are known; the current row's own target is not used anywhere",
        sampling_note="A sensor reports on average every ~15 h (30 sensors share one 30-min global stream), so lag1 is a ~15 h-old reading, not a 30-min-old one",
        boundary_handling="first 1-3 readings per sensor have NaN; imputed inside each fold with training-fitted median (see 05_step11_experiments.py). "
                          "Lag values may come from rows that belong to a different fold's validation set, but only as past FEATURE values, never labels.",
        missing_values_per_feature=n_na.to_dict(), n_features=len(FEATURE_COLUMNS)), DATA / "temporal_feature_manifest.json")
    print(feats.shape); print(n_na[n_na > 0])
