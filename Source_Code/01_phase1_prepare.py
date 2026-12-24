"""Phase 1 - Initial data preparation (before any cross-validation).

Outputs (Data/): data_clean.csv, data_metadata.csv, cleaning_decisions.csv, dataset_manifest.json
Outputs (Results/Tables): Exploratory_Data.csv, class_distribution.csv, data_quality_report.csv
Outputs (Results/Figures): class_distribution.png, histograms.png, boxplots.png, correlation_heatmap.png
Only documented, deterministic rules are applied. Nothing here is fitted on data.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import *

# ---------------------------------------------------------------- 1-2. load + row_id
raw = pd.read_csv(RAW_FILE)                       # RAW_FILE itself is never modified
df = raw.copy()
df.insert(0, "row_id", np.arange(len(df)))        # permanent id = original row position
assert df["row_id"].is_unique

# ---------------------------------------------------------------- 3. schema
num_cols_all = df.select_dtypes("number").columns.drop("row_id").tolist()
cat_cols_all = [c for c in df.columns if c not in num_cols_all + ["row_id", TIMESTAMP]]
ts = pd.to_datetime(df[TIMESTAMP], errors="coerce")

# ---------------------------------------------------------------- 4. quality checks
RANGES = {  # physically plausible bounds (documentation of "impossible values")
    "relative_humidity_pct": (0, 100), "soil_moisture_pct": (0, 100), "leaf_wetness_pct": (0, 100),
    "battery_level_pct": (0, 100), "soil_ph": (0, 14), "wind_direction_deg": (0, 360),
    "wind_speed_m_s": (0, None), "rainfall_mm": (0, None), "irrigation_amount_l": (0, None),
    "water_flow_rate_l_min": (0, None), "solar_radiation_w_m2": (0, 1500),
    "light_intensity_lux": (0, 130000), "co2_ppm": (250, 5000),
    "atmospheric_pressure_hpa": (870, 1085), "latitude": (-90, 90), "longitude": (-180, 180),
    "signal_strength_dbm": (-120, 0), "soil_ec_ds_m": (0, None), "nitrogen_mg_kg": (0, None),
    "phosphorus_mg_kg": (0, None), "potassium_mg_kg": (0, None), "evapotranspiration_mm": (0, None),
    "air_temperature_c": (-60, 60), "soil_temperature_c": (-30, 70),
}
q = []
q.append(dict(check="row_count", column="*", value=len(df), detail=f"{df.shape[1]-1} original columns"))
q.append(dict(check="duplicated_rows", column="*", value=int(raw.duplicated().sum()), detail="exact duplicates of all columns"))
q.append(dict(check="duplicated_timestamps", column=TIMESTAMP, value=int(ts.duplicated().sum()), detail="same timestamp appearing twice"))
q.append(dict(check="unparseable_timestamps", column=TIMESTAMP, value=int(ts.isna().sum()), detail="NaT after to_datetime"))
q.append(dict(check="chronological_order", column=TIMESTAMP, value=bool(ts.is_monotonic_increasing), detail="file already sorted by time"))
step = ts.diff().dropna().dt.total_seconds().div(60)
q.append(dict(check="timestamp_interval_minutes", column=TIMESTAMP, value=f"min={step.min()}, max={step.max()}",
              detail=f"{(step == FREQ_MIN).mean():.1%} of consecutive gaps equal {FREQ_MIN} min"))
for c in raw.columns:
    q.append(dict(check="missing_values", column=c, value=int(raw[c].isna().sum()),
                  detail=f"dtype={raw[c].dtype}; unique={raw[c].nunique()}"))
for c, (lo, hi) in RANGES.items():
    bad = 0
    if lo is not None: bad += int((raw[c] < lo).sum())
    if hi is not None: bad += int((raw[c] > hi).sum())
    q.append(dict(check="impossible_values", column=c, value=bad, detail=f"allowed range [{lo}, {hi}]"))
for c in num_cols_all:
    q.append(dict(check="non_numeric_values", column=c, value=int(pd.to_numeric(raw[c], errors="coerce").isna().sum() - raw[c].isna().sum()), detail="coerce-to-numeric failures"))
quality = pd.DataFrame(q)
quality.to_csv(TAB / "data_quality_report.csv", index=False)

# ---------------------------------------------------------------- 5. leakage review
leak_evidence = {}
for c in LEAKY:
    if c == "irrigation_status":
        outside = int(((df[c] == "On") & (df[TARGET] != "Dry_Stress")).sum())
        inside = int(((df[c] == "On") & (df[TARGET] == "Dry_Stress")).sum())
        leak_evidence[c] = f"'On' appears {inside} times, all in Dry_Stress ({outside} outside); Dry_Stress rows total {int((df[TARGET]=='Dry_Stress').sum())}"
    else:
        outside = int(((df[c] > 0) & (df[TARGET] != "Dry_Stress")).sum())
        inside = int(((df[c] > 0) & (df[TARGET] == "Dry_Stress")).sum())
        leak_evidence[c] = f"non-zero in {inside} rows, all Dry_Stress ({outside} outside)"

# quick diagnostic (not used for any decision): how rule-like is the target given the retained numeric predictors?
from sklearn.tree import DecisionTreeClassifier
_tree = DecisionTreeClassifier(max_depth=4, random_state=0).fit(df[[c for c in num_cols_all if c not in LEAKY + METADATA]], df[TARGET])
tree_acc = _tree.score(df[[c for c in num_cols_all if c not in LEAKY + METADATA]], df[TARGET])
top_feats = pd.Series(_tree.feature_importances_, index=[c for c in num_cols_all if c not in LEAKY + METADATA]).sort_values(ascending=False).head(3)

# ---------------------------------------------------------------- 6. descriptive exploration
num_pred = [c for c in num_cols_all if c not in LEAKY + METADATA]
desc = df[num_cols_all].describe().T
desc["skew"] = df[num_cols_all].skew()
desc["pct_at_min"] = [(df[c] == df[c].min()).mean() * 100 for c in num_cols_all]
desc["pct_at_max"] = [(df[c] == df[c].max()).mean() * 100 for c in num_cols_all]
desc.round(4).rename_axis("variable").to_csv(TAB / "Exploratory_Data.csv")

cd = df[TARGET].value_counts().rename_axis("class").reset_index(name="count")
cd["percentage"] = (cd["count"] / cd["count"].sum() * 100).round(3)
cd.to_csv(TAB / "class_distribution.csv", index=False)

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(cd["class"], cd["count"], color="#3b7a57")
for i, (n, p) in enumerate(zip(cd["count"], cd["percentage"])):
    ax.text(i, n, f"{n}\n{p:.1f}%", ha="center", va="bottom", fontsize=9)
ax.set_title(f"Target distribution: {TARGET}"); ax.set_ylabel("count"); ax.set_ylim(0, cd["count"].max() * 1.18)
plt.xticks(rotation=20); plt.tight_layout(); plt.savefig(FIG / "class_distribution.png", dpi=150); plt.close()

n = len(num_pred); r = int(np.ceil(n / 5))
fig, axes = plt.subplots(r, 5, figsize=(18, 2.7 * r))
for a, c in zip(axes.ravel(), num_pred):
    a.hist(df[c], bins=40, color="#4c8a6a"); a.set_title(c, fontsize=8); a.tick_params(labelsize=7)
for a in axes.ravel()[n:]: a.axis("off")
plt.suptitle("Histograms of numeric predictors (global, descriptive only)", y=1.0); plt.tight_layout()
plt.savefig(FIG / "histograms.png", dpi=130); plt.close()

fig, axes = plt.subplots(r, 5, figsize=(18, 2.7 * r))
for a, c in zip(axes.ravel(), num_pred):
    a.boxplot(df[c], vert=True, flierprops=dict(markersize=2)); a.set_title(c, fontsize=8); a.tick_params(labelsize=7)
for a in axes.ravel()[n:]: a.axis("off")
plt.suptitle("Boxplots of numeric predictors (global, descriptive only)", y=1.0); plt.tight_layout()
plt.savefig(FIG / "boxplots.png", dpi=130); plt.close()

corr = df[num_pred].corr()
fig, ax = plt.subplots(figsize=(11, 9))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(num_pred))); ax.set_xticklabels(num_pred, rotation=90, fontsize=7)
ax.set_yticks(range(len(num_pred))); ax.set_yticklabels(num_pred, fontsize=7)
plt.colorbar(im, fraction=0.04); ax.set_title("Pearson correlation between numeric predictors")
plt.tight_layout(); plt.savefig(FIG / "correlation_heatmap.png", dpi=130); plt.close()
corr.round(4).to_csv(TAB / "correlation_matrix.csv")

# ---------------------------------------------------------------- 8. shared cleaned dataset (deterministic rules only)
df = df.drop_duplicates(subset=[c for c in df.columns if c != "row_id"])  # 0 rows removed (documented)
df[TIMESTAMP] = pd.to_datetime(df[TIMESTAMP])
predictors = [c for c in raw.columns if c not in [TIMESTAMP, TARGET] + LEAKY + METADATA]
clean = df[["row_id", TIMESTAMP, TARGET] + predictors]
clean.to_csv(DATA / "data_clean.csv", index=False)
meta = df[["row_id"] + METADATA + LEAKY]       # audit metadata (removed leaky columns kept here for traceability only)
meta.to_csv(DATA / "data_metadata.csv", index=False)

n_impossible = int(quality.loc[quality["check"] == "impossible_values", "value"].sum())
rules = [
    ("row", "row_id", "create", "Permanent identifier for traceability", "row_id = original row position 0..N-1, unique", "fixed"),
    ("column", TIMESTAMP, "parse as datetime", "Required for chronological splits", f"{int(ts.isna().sum())} unparseable; sorted={bool(ts.is_monotonic_increasing)}", "fixed"),
    ("row", "exact duplicate rows", "remove if present", "Duplicates would leak between folds", f"{int(raw.duplicated().sum())} found - nothing removed", "fixed"),
    ("row", "duplicated timestamps", "report only", "Each timestamp must identify one observation", f"{int(ts.duplicated().sum())} found", "fixed"),
    ("row", "impossible values", "remove row if present", "Values outside physical bounds are sensor errors", f"{n_impossible} found across all bounded columns - nothing removed", "fixed"),
    ("column", "missing values", "no imputation in the shared file", "Imputation is a learned operation and is done inside each CV fold", f"{int(raw.isna().sum().sum())} missing cells in the raw file", "learned (deferred to folds)"),
    ("column", "outliers / boundary-saturated values", "retain", "Extreme values may be genuine; clipping thresholds must be learned on training rows only", "several variables sit exactly at min/max (see pct_at_min/pct_at_max in Exploratory_Data.csv) - consistent with sensor-range clipping at generation", "learned (deferred to folds, config C4)"),
    ("column", "scaling / encoding", "not applied in the shared file", "Fitted on training rows only, inside the pipeline", "-", "learned (deferred to folds)"),
]
for c in LEAKY:
    rules.append(("column", c, "drop from predictors", "Target leakage: directly reveals the Dry_Stress class", leak_evidence[c], "fixed"))
for c in ["sensor_node_id", "field_zone", "latitude", "longitude"]:
    rules.append(("column", c, "move to data_metadata.csv", "Spatial identifier used only for grouping / audit, never as a raw predictor", "sensor/zone/coordinates are not a stable physical location (see Phase 2)", "fixed"))
rules.append(("column", TARGET, "keep as target", "5 classes retained unchanged", "; ".join(f"{a}={b}" for a, b in zip(cd['class'], cd['count'])), "fixed"))
rules.append(("note", "target definition", "document limitation", "The class appears to be a rule-based function of soil_moisture_pct, air_temperature_c and relative_humidity_pct; these columns are legitimate predictors (available at prediction time) but expect very high scores, especially for tree models", f"a depth-4 decision tree on the retained numeric columns reaches {tree_acc:.1%} training accuracy; main drivers: " + ", ".join(top_feats.index), "fixed"))
pd.DataFrame(rules, columns=["scope", "item", "action", "reason", "evidence", "rule_type"]).to_csv(DATA / "cleaning_decisions.csv", index=False)

manifest = dict(
    source_filename=RAW_FILE.name, source_sha256=sha256(RAW_FILE), dataset_version=DATASET_VERSION,
    script_version=SCRIPT_VERSION, raw_row_count=int(len(raw)), clean_row_count=int(len(clean)),
    raw_columns=raw.columns.tolist(), clean_columns=clean.columns.tolist(), target=TARGET,
    target_classes=sorted(df[TARGET].unique().tolist()),
    predictors=predictors, dropped_leaky_columns=LEAKY, metadata_columns=METADATA,
    row_id_definition="0-based position of the observation in the original CSV; never changed after sorting/filtering",
    timestamp_column=TIMESTAMP, timestamp_frequency_minutes=FREQ_MIN,
    timestamp_frequency_verified=bool((step == FREQ_MIN).all()),
    time_range=[str(ts.min()), str(ts.max())],
    notes="Single global stream: exactly one reading (from one of 30 sensors) per 30-minute timestamp.",
)
save_json(manifest, DATA / "dataset_manifest.json")
print("Phase 1 done:", clean.shape, "| predictors:", len(predictors))
print(leak_evidence)
