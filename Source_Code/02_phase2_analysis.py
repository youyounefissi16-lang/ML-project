"""Phase 2 - Temporal and spatial analysis (diagnostics only, nothing is fitted for modelling).

Outputs (Results/Tables): Exploratory_temporal.csv, spatial_diagnostics.csv, sensor_zone_cross_tab.csv,
                          lead_lag_analysis.csv
Outputs (Data):           spatial_group_decision.md
Outputs (Results/Figures): timestamp_checks.png, spatial_scatter.png, acf_pacf.png, seasonality_mesure.png,
                           target_drift_mesure.png, date_per_hour.png, lead_lag_plot.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency
from statsmodels.tsa.stattools import adfuller, kpss, acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

from common import *

clean = load_clean()
meta = load_meta()
df = clean.merge(meta[["row_id"] + METADATA], on="row_id").sort_values(TIMESTAMP).reset_index(drop=True)
ts = df[TIMESTAMP]
rows = []  # Exploratory_temporal.csv (all sections)


def add(section, item, value, interp=""):
    rows.append(dict(section=section, item=item, value=value, interpretation=interp))


# ============================================================ Step 1 - time axis
diffs = ts.diff().dropna().dt.total_seconds() / 60
expected_n = int((ts.max() - ts.min()).total_seconds() / 60 / FREQ_MIN) + 1
vc = diffs.value_counts().sort_index()
add("time_axis", "n_timestamps", len(ts))
add("time_axis", "min_timestamp", ts.min()); add("time_axis", "max_timestamp", ts.max())
add("time_axis", "chronological_order", bool(ts.is_monotonic_increasing))
add("time_axis", "duplicated_timestamps", int(ts.duplicated().sum()))
add("time_axis", "observed_intervals_min", "; ".join(f"{k:g} min x {v}" for k, v in vc.items()))
add("time_axis", "expected_observations_if_regular", expected_n)
add("time_axis", "missing_intervals", expected_n - ts.nunique(),
    "No missing 30-minute slots" if expected_n == ts.nunique() else "Gaps present")
regular = bool((diffs == FREQ_MIN).all())
add("time_axis", "regular_30min_sampling", regular,
    "The 48-row gap equals 24 h" if regular else "Do NOT use 48 rows = 24 h")
weekly = df.set_index(TIMESTAMP).resample("W").size()
add("time_axis", "observations_per_week_min_max", f"{weekly.min()} / {weekly.max()}",
    "Last (partial) week is shorter; no sparse period" if weekly.iloc[:-1].min() == weekly.iloc[:-1].max() else "Sparse weeks exist")

fig, ax = plt.subplots(2, 1, figsize=(11, 6))
ax[0].plot(ts.iloc[1:], diffs, ".", ms=2, color="#3b7a57"); ax[0].axhline(FREQ_MIN, color="r", ls="--", lw=0.8)
ax[0].set_ylabel("interval (min)"); ax[0].set_title("Interval between consecutive observations (expected 30 min)")
ax[1].bar(weekly.index, weekly.values, width=5, color="#4c8a6a"); ax[1].set_ylabel("obs / week")
ax[1].set_title("Observations per week (336 = complete week at 30 min)")
plt.tight_layout(); plt.savefig(FIG / "timestamp_checks.png", dpi=150); plt.close()

# ============================================================ Step 2 - sensors and spatial groups
cross = pd.crosstab(df["sensor_node_id"], df["field_zone"])
cross.to_csv(TAB / "sensor_zone_cross_tab.csv")
lat_all, lon_all = df["latitude"].std(), df["longitude"].std()


def bbox(g):
    return g["latitude"].min(), g["latitude"].max(), g["longitude"].min(), g["longitude"].max()


def overlap_frac(a, b):
    """Share of bounding box a that is covered by bounding box b."""
    la = max(0, min(a[1], b[1]) - max(a[0], b[0])); lo = max(0, min(a[3], b[3]) - max(a[2], b[2]))
    area_a = (a[1] - a[0]) * (a[3] - a[2])
    return la * lo / area_a if area_a > 0 else 0.0


diag = []
for cand in ["sensor_node_id", "field_zone"]:
    boxes = {k: bbox(g) for k, g in df.groupby(cand)}
    for k, g in df.groupby(cand):
        others = [overlap_frac(boxes[k], boxes[o]) for o in boxes if o != k]
        n_coords = g[["latitude", "longitude"]].drop_duplicates().shape[0]
        diag.append(dict(
            candidate_group=cand, group_id=k, n_observations=len(g),
            n_zones=g["field_zone"].nunique(), n_sensors=g["sensor_node_id"].nunique(),
            n_unique_coordinates=n_coords,
            coordinate_stable=bool(n_coords == 1 or (g["latitude"].std() < 1e-3 and g["longitude"].std() < 1e-3)),
            lat_std=g["latitude"].std(), lon_std=g["longitude"].std(),
            within_group_lat_std_ratio=g["latitude"].std() / lat_all,
            within_group_lon_std_ratio=g["longitude"].std() / lon_all,
            lat_min=g["latitude"].min(), lat_max=g["latitude"].max(),
            lon_min=g["longitude"].min(), lon_max=g["longitude"].max(),
            mean_bbox_overlap_with_other_groups=float(np.mean(others))))
diag = pd.DataFrame(diag)
diag.round(5).to_csv(TAB / "spatial_diagnostics.csv", index=False)

s = diag[diag.candidate_group == "sensor_node_id"]; z = diag[diag.candidate_group == "field_zone"]
chi2, pval, _, _ = chi2_contingency(cross.values)
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
for zn, g in df.groupby("field_zone"):
    ax[0].scatter(g["longitude"], g["latitude"], s=2, label=zn, alpha=0.5)
ax[0].legend(markerscale=5, fontsize=8); ax[0].set_title("Coordinates coloured by field_zone"); ax[0].set_xlabel("lon"); ax[0].set_ylabel("lat")
for sn in df["sensor_node_id"].unique()[:5]:
    g = df[df.sensor_node_id == sn]; ax[1].scatter(g["longitude"], g["latitude"], s=3, label=sn, alpha=0.5)
ax[1].legend(markerscale=5, fontsize=8); ax[1].set_title("Coordinates of 5 example sensors"); ax[1].set_xlabel("lon")
plt.tight_layout(); plt.savefig(FIG / "spatial_scatter.png", dpi=150); plt.close()

decision = f"""# Spatial group decision

## Evidence
- Distinct sensors: **{df['sensor_node_id'].nunique()}** ({int(s.n_observations.min())}-{int(s.n_observations.max())} observations each); distinct zones: **{df['field_zone'].nunique()}**.
- Zones per sensor: min **{int(s.n_zones.min())}**, max **{int(s.n_zones.max())}** -> every sensor reports from all {df['field_zone'].nunique()} zones (see `sensor_zone_cross_tab.csv`). Chi-square test of sensor x zone independence: p = {pval:.3f} (no association between a sensor and a zone).
- Coordinates: each sensor has {int(s.n_unique_coordinates.min())}-{int(s.n_unique_coordinates.max())} distinct coordinate pairs (about one per observation); stable coordinates for **{int(s.coordinate_stable.sum())}/{len(s)}** sensors.
- Within-sensor spread of latitude is {s.within_group_lat_std_ratio.mean():.2f}x the spread of the whole dataset (1.00 would mean the sensor ID carries no location information). Same ratio for zones: {z.within_group_lat_std_ratio.mean():.2f}.
- Mean bounding-box overlap between zones: **{z.mean_bbox_overlap_with_other_groups.mean():.0%}**; between sensors: **{s.mean_bbox_overlap_with_other_groups.mean():.0%}**.

## Decision
1. `sensor_node_id` is **not** a stable physical location: it moves across all zones and its coordinates change on every row. GroupKFold by sensor therefore tests generalization to *unseen sensor identifiers*, not to unseen physical stations.
2. `field_zone` zones overlap almost completely in space and every sensor appears in every zone, so zones are **not independent geographical units** and a held-out zone still contains the sensors seen in training.
3. A **reliable spatial GroupKFold for unseen physical locations is NOT possible** with this metadata. We do not fabricate independent spatial groups.
4. Because the mini-project explicitly requires the two GroupKFold evaluations, both are run in Step 11 **only as technical group-isolation tests** (sensor IDs / zone labels never shared between train and validation) and must be reported with this limitation. They must not be interpreted as evidence of generalization to new physical sites.
"""
(DATA / "spatial_group_decision.md").write_text(decision, encoding="utf-8")
add("spatial", "sensors / zones", f"{df['sensor_node_id'].nunique()} / {df['field_zone'].nunique()}",
    "Every sensor appears in every zone; coordinates are not stable per sensor -> no reliable spatial groups")

# ============================================================ Step 3 - temporal dependencies and cycles
VARS = ["air_temperature_c", "relative_humidity_pct", "soil_moisture_pct", "solar_radiation_w_m2"]
st = df.set_index(TIMESTAMP)
LAGS = 96  # 48 h

fig, axes = plt.subplots(len(VARS), 2, figsize=(13, 2.6 * len(VARS)))
for i, v in enumerate(VARS):
    x = df[v].astype(float)
    plot_acf(x, lags=LAGS, ax=axes[i, 0], title=f"ACF - {v}", zero=False)
    plot_pacf(x, lags=LAGS, ax=axes[i, 1], title=f"PACF - {v}", zero=False, method="ywm")
    adf_stat, adf_p, adf_lag, *_ = adfuller(x, autolag="AIC")
    kp_stat, kp_p, kp_lag, _ = kpss(x, regression="c", nlags="auto")
    lb = acorr_ljungbox(x, lags=[10, 48], return_df=True)
    a = acf(x, nlags=LAGS, fft=True)
    sig = [k for k in range(1, LAGS + 1) if abs(a[k]) > 1.96 / np.sqrt(len(x))]
    add("tests", f"{v} | ADF", f"stat={adf_stat:.3f}, p={adf_p:.4g}, lags={adf_lag}",
        "Rejects a unit root (series behaves as stationary around a constant mean)" if adf_p < 0.05 else "Cannot reject a unit root")
    add("tests", f"{v} | KPSS", f"stat={kp_stat:.3f}, p={kp_p:.4g}, lags={kp_lag}",
        "Does not reject level-stationarity" if kp_p > 0.05 else "Rejects level-stationarity (trend / drift)")
    for L in (10, 48):
        p = float(lb.loc[L, "lb_pvalue"])
        add("tests", f"{v} | Ljung-Box lag {L}", f"stat={lb.loc[L, 'lb_stat']:.2f}, p={p:.4g}",
            "Autocorrelation present" if p < 0.05 else "No evidence of autocorrelation (close to white noise)")
    add("tests", f"{v} | significant ACF lags (|r|>1.96/sqrt(N), up to {LAGS})", f"{len(sig)} lags", f"first: {sig[:8]}")
plt.tight_layout(); plt.savefig(FIG / "acf_pacf.png", dpi=130); plt.close()
add("tests", "note", "-", "Tests describe the past sample only; they do not prove future behaviour will match. The series is a global stream mixing 30 sensors (one sensor per timestamp).")

# hourly profiles / seasonality
df["hour"] = ts.dt.hour; df["dow"] = ts.dt.dayofweek; df["month"] = ts.dt.month
fig, axes = plt.subplots(2, 2, figsize=(12, 7))
for a, v in zip(axes.ravel(), VARS):
    g = df.groupby("hour")[v].agg(["mean", "sem"])
    a.plot(g.index, g["mean"], color="#3b7a57"); a.fill_between(g.index, g["mean"] - 1.96 * g["sem"], g["mean"] + 1.96 * g["sem"], alpha=0.25, color="#3b7a57")
    a.set_title(f"{v} - mean by hour (95% CI)"); a.set_xlabel("hour of day")
    amp = g["mean"].max() - g["mean"].min()
    add("seasonality", f"{v} hourly range (max-min of hourly means)", f"{amp:.3f}", f"overall std = {df[v].std():.3f}")
plt.tight_layout(); plt.savefig(FIG / "seasonality_mesure.png", dpi=150); plt.close()

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
cnt = df.groupby("hour").size(); ax[0].bar(cnt.index, cnt.values, color="#4c8a6a"); ax[0].set_title("Observations per hour of day"); ax[0].set_xlabel("hour")
cnt2 = df.groupby("dow").size(); ax[1].bar(cnt2.index, cnt2.values, color="#4c8a6a"); ax[1].set_title("Observations per weekday (0=Mon)"); ax[1].set_xlabel("weekday")
plt.tight_layout(); plt.savefig(FIG / "date_per_hour.png", dpi=150); plt.close()

# target drift
fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
for a, key in zip(ax, ["month", "hour"]):
    tab = pd.crosstab(df[key], df[TARGET], normalize="index")
    tab.plot(kind="bar", stacked=True, ax=a, width=0.85, colormap="viridis"); a.set_ylabel("class share"); a.set_title(f"Target distribution by {key}")
    a.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1.0, 1.0))
    ct = pd.crosstab(df[key], df[TARGET]); c2, p, dof, _ = chi2_contingency(ct)
    V = np.sqrt(c2 / (ct.values.sum() * (min(ct.shape) - 1)))
    add("target_drift", f"chi2 target x {key}", f"chi2={c2:.1f}, dof={dof}, p={p:.4g}, Cramer V={V:.3f}",
        "Class mix changes with this variable" if p < 0.05 else "No significant change in class mix")
h1, h2 = df.iloc[: len(df) // 2][TARGET], df.iloc[len(df) // 2:][TARGET]
ct = pd.concat([h1.value_counts(), h2.value_counts()], axis=1).fillna(0); c2, p, *_ = chi2_contingency(ct.values)
add("target_drift", "chi2 first half vs second half", f"chi2={c2:.2f}, p={p:.4g}",
    "Distribution shift between halves" if p < 0.05 else "No significant drift between first and second half")
plt.tight_layout(); plt.savefig(FIG / "target_drift_mesure.png", dpi=150); plt.close()

# ============================================================ Step 4 - lead-lag
PAIRS = [("solar_radiation_w_m2", "air_temperature_c"), ("air_temperature_c", "soil_temperature_c"),
         ("rainfall_mm", "soil_moisture_pct"), ("rainfall_mm", "leaf_wetness_pct"),
         ("relative_humidity_pct", "leaf_wetness_pct"), ("evapotranspiration_mm", "soil_moisture_pct"),
         ("air_temperature_c", "relative_humidity_pct"), ("solar_radiation_w_m2", "evapotranspiration_mm")]
MAXLAG = 12  # +-6 h at 30 min
ll = []
for xv, yv in PAIRS:
    res = {}
    for k in range(-MAXLAG, MAXLAG + 1):
        res[k] = df[xv].shift(k).corr(df[yv])      # k>0: x taken k steps in the PAST; k<0: x taken from the FUTURE
    valid = {k: r for k, r in res.items() if k >= 0}
    best = max(valid, key=lambda k: abs(valid[k]))
    for k, r in res.items():
        direction = "past->present (valid predictor)" if k > 0 else ("contemporaneous" if k == 0 else "FUTURE-DIRECTED (not allowed as predictor)")
        ll.append(dict(variable_x=xv, variable_y=yv, lag_steps=k, lag_hours=k * FREQ_MIN / 60, correlation=r, direction=direction,
                       selected_lag=bool(k == best),
                       computed_per_sensor=False,
                       interpretation=("Selected: strongest |r| among non-future lags" if k == best else "")))
ll = pd.DataFrame(ll)
ll["correlation"] = ll["correlation"].round(5)
ll.to_csv(TAB / "lead_lag_analysis.csv", index=False)
strong = ll[ll.correlation.abs() > 0.1]
add("lead_lag", "pairs with |r|>0.1 at any lag", len(strong.groupby(["variable_x", "variable_y"])),
    "Computed on the global stream (consecutive rows come from different sensors), so a lag of k steps is k x 30 min of the whole network, not of a single sensor.")

fig, axes = plt.subplots(2, 4, figsize=(17, 7), sharey=True)
for a, (xv, yv) in zip(axes.ravel(), PAIRS):
    g = ll[(ll.variable_x == xv) & (ll.variable_y == yv)]
    a.axvspan(-MAXLAG - 0.5, -0.5, color="red", alpha=0.08)
    a.bar(g.lag_steps, g.correlation, color=["#c0392b" if k < 0 else "#3b7a57" for k in g.lag_steps])
    a.set_title(f"{xv}\n-> {yv}", fontsize=8); a.set_xlabel("lag (steps of 30 min; <0 = future, forbidden)", fontsize=7)
axes[0, 0].set_ylabel("corr"); axes[1, 0].set_ylabel("corr")
plt.tight_layout(); plt.savefig(FIG / "lead_lag_plot.png", dpi=140); plt.close()

pd.DataFrame(rows).to_csv(TAB / "Exploratory_temporal.csv", index=False)
print(pd.DataFrame(rows).to_string(max_colwidth=70))
print(diag[["candidate_group", "n_zones", "n_unique_coordinates", "within_group_lat_std_ratio", "mean_bbox_overlap_with_other_groups"]].groupby("candidate_group").mean())
