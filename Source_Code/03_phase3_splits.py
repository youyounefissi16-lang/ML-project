"""Phase 3 - Build the splits BEFORE any learned preprocessing.

Layout (chronological):  [ DEVELOPMENT ] [ 24 h GAP = 48 rows ] [ FINAL TEST ]
Folds are created only inside DEVELOPMENT.

Outputs (Data): dev_index.csv, gap_index.csv, test_index.csv, split_summary.json,
                splits_stratified.csv/.json, stratified_class_counts.csv, stratified_cv_config.json,
                splits_temporal.csv/.json, temporal_fold_summary.csv, temporal_class_counts.csv, temporal_cv_config.json,
                splits_spatial.csv/.json, spatial_cv_config.json, step11_fold_definitions.csv, leakage_checks.csv
"""
from sklearn.model_selection import (RepeatedStratifiedKFold, StratifiedKFold, TimeSeriesSplit, GroupKFold)

from common import *

clean = load_clean().sort_values([TIMESTAMP, "row_id"]).reset_index(drop=True)
meta = load_meta()
clean = clean.merge(meta[["row_id", "sensor_node_id", "field_zone"]], on="row_id")
assert clean["row_id"].is_unique
step = clean[TIMESTAMP].diff().dropna().dt.total_seconds() / 60
assert (step == FREQ_MIN).all(), "30-minute sampling not verified -> 48 rows would NOT equal 24 h"

# ------------------------------------------------------------------ Step 5: dev / gap / test
n = len(clean)
n_test = int(round(TEST_FRACTION * n))
n_dev = n - n_test - GAP_ROWS
dev = clean.iloc[:n_dev].copy()
gap = clean.iloc[n_dev:n_dev + GAP_ROWS].copy()
test = clean.iloc[n_dev + GAP_ROWS:].copy()
for name, part in (("development", dev), ("gap", gap), ("test", test)):
    out = part[["row_id", TIMESTAMP]].copy(); out["partition"] = name
    out.to_csv(DATA / f"{'dev' if name == 'development' else name}_index.csv", index=False)

assert set(dev.row_id).isdisjoint(gap.row_id) and set(dev.row_id).isdisjoint(test.row_id) and set(gap.row_id).isdisjoint(test.row_id)
save_json(dict(
    rule="chronological: development | gap | final test (last {:.0%} of rows)".format(TEST_FRACTION),
    dataset_version=DATASET_VERSION, gap_rows=GAP_ROWS, gap_hours=GAP_ROWS * FREQ_MIN / 60,
    sampling_interval_verified_min=FREQ_MIN,
    development=dict(rows=len(dev), start=str(dev[TIMESTAMP].min()), end=str(dev[TIMESTAMP].max())),
    gap=dict(rows=len(gap), start=str(gap[TIMESTAMP].min()), end=str(gap[TIMESTAMP].max())),
    test=dict(rows=len(test), start=str(test[TIMESTAMP].min()), end=str(test[TIMESTAMP].max())),
    class_counts=dict(development=dev[TARGET].value_counts().to_dict(), test=test[TARGET].value_counts().to_dict()),
    note="A future-time test (this file) and a new-location test assess different deployment scenarios. "
         "No reliable new-location test exists for this dataset (see spatial_group_decision.md), so the single fixed test is a future-time test.",
), DATA / "split_summary.json")

X_ids = dev["row_id"].to_numpy(); y = dev[TARGET].to_numpy()
dev_idx = dev.set_index("row_id")

# ------------------------------------------------------------------ Step 6: Stratified K-fold (10 x 3)
N_SPLITS, N_REPEATS = 10, 3
rskf = RepeatedStratifiedKFold(n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=SEED)
strat_rows, strat_json, strat_cc = [], [], []
for i, (tr, va) in enumerate(rskf.split(X_ids, y)):
    rep, fold = i // N_SPLITS, i % N_SPLITS
    for split, idx in (("train", tr), ("validation", va)):
        strat_rows.append(pd.DataFrame(dict(repeat_id=rep, fold_id=fold, row_id=X_ids[idx], split=split)))
        strat_cc.append(class_counts_table(dev_idx.loc[X_ids[idx], TARGET], repeat_id=rep, fold_id=fold, split=split))
    strat_json.append(dict(repeat_id=rep, fold_id=fold, train_row_ids=X_ids[tr].tolist(), validation_row_ids=X_ids[va].tolist()))
pd.concat(strat_rows).to_csv(DATA / "splits_stratified.csv", index=False)
save_json(strat_json, DATA / "splits_stratified.json")
pd.concat(strat_cc).to_csv(DATA / "stratified_class_counts.csv", index=False)
save_json(dict(strategy="RepeatedStratifiedKFold", n_splits=N_SPLITS, n_repeats=N_REPEATS, random_state=SEED,
               target_column=TARGET, dataset_version=DATASET_VERSION, fold_evaluations=N_SPLITS * N_REPEATS,
               note="Exchangeable-observation reference; NOT a future-prediction evaluation."), DATA / "stratified_cv_config.json")

# ------------------------------------------------------------------ Step 7: TimeSeriesSplit (5 folds, gap 48)
tscv = TimeSeriesSplit(n_splits=5, gap=GAP_ROWS)
t_rows, t_json, t_sum, t_cc = [], [], [], []
temporal_defs = []
for f, (tr, va) in enumerate(tscv.split(dev)):
    gp = np.arange(tr[-1] + 1, va[0])                    # rows skipped between train and validation
    parts = {"train": tr, "gap": gp, "validation": va}
    for split, idx in parts.items():
        t_rows.append(pd.DataFrame(dict(fold_id=f, row_id=dev["row_id"].to_numpy()[idx], timestamp=dev[TIMESTAMP].to_numpy()[idx], split=split)))
        if split != "gap":
            t_cc.append(class_counts_table(dev[TARGET].iloc[idx], fold_id=f, split=split))
    t_json.append(dict(fold_id=f, **{f"{k}_row_ids": dev["row_id"].to_numpy()[v].tolist() for k, v in parts.items()}))
    t_sum.append(dict(fold_id=f, train_rows=len(tr), gap_rows=len(gp), validation_rows=len(va),
                      train_start=dev[TIMESTAMP].iloc[tr[0]], train_end=dev[TIMESTAMP].iloc[tr[-1]],
                      gap_start=dev[TIMESTAMP].iloc[gp[0]], gap_end=dev[TIMESTAMP].iloc[gp[-1]],
                      validation_start=dev[TIMESTAMP].iloc[va[0]], validation_end=dev[TIMESTAMP].iloc[va[-1]]))
pd.concat(t_rows).to_csv(DATA / "splits_temporal.csv", index=False)
save_json(t_json, DATA / "splits_temporal.json")
tsum = pd.DataFrame(t_sum); tsum.to_csv(DATA / "temporal_fold_summary.csv", index=False)
pd.concat(t_cc).to_csv(DATA / "temporal_class_counts.csv", index=False)
save_json(dict(strategy="TimeSeriesSplit", n_splits=5, gap=GAP_ROWS, timestamp_column=TIMESTAMP,
               ordering_rule="development rows sorted by timestamp (then row_id); expanding training window; validation always later than train + gap",
               dataset_version=DATASET_VERSION, stratification="not forced (would break chronological order)"), DATA / "temporal_cv_config.json")

# ------------------------------------------------------------------ Step 8: Spatial GroupKFold (technical groups, see decision file)
sp_rows, sp_json, sp_defs = [], [], []
for gtype, col in (("sensor_node_id", "sensor_node_id"), ("field_zone", "field_zone")):
    groups = dev[col].to_numpy()
    for f, (tr, va) in enumerate(GroupKFold(n_splits=5).split(dev, groups=groups)):
        for split, idx in (("train", tr), ("validation", va)):
            sp_rows.append(pd.DataFrame(dict(group_type=gtype, fold_id=f, row_id=dev["row_id"].to_numpy()[idx], group_id=groups[idx], split=split)))
        sp_json.append(dict(group_type=gtype, fold_id=f, train_group_ids=sorted(set(groups[tr])), validation_group_ids=sorted(set(groups[va])),
                            train_row_ids=dev["row_id"].to_numpy()[tr].tolist(), validation_row_ids=dev["row_id"].to_numpy()[va].tolist()))
pd.concat(sp_rows).to_csv(DATA / "splits_spatial.csv", index=False)
save_json(sp_json, DATA / "splits_spatial.json")
save_json(dict(strategy="GroupKFold", n_splits=5, group_definitions=["sensor_node_id", "field_zone"], dataset_version=DATASET_VERSION,
               validity="TECHNICAL group isolation only - sensors/zones are not stable independent physical locations (see spatial_group_decision.md)"),
          DATA / "spatial_cv_config.json")

# ------------------------------------------------------------------ Step 11 fold definitions (same indices reused for every model/config)
s11 = []
for f, (tr, va) in enumerate(StratifiedKFold(5, shuffle=True, random_state=SEED).split(X_ids, y)):
    for split, idx in (("train", tr), ("validation", va)):
        s11.append(pd.DataFrame(dict(validation_strategy="stratified_kfold", fold_id=f, row_id=X_ids[idx], split=split)))
for f, (tr, va) in enumerate(tscv.split(dev)):
    for split, idx in (("train", tr), ("validation", va)):
        s11.append(pd.DataFrame(dict(validation_strategy="time_series_split", fold_id=f, row_id=X_ids[idx], split=split)))
    gp = np.arange(tr[-1] + 1, va[0])
    s11.append(pd.DataFrame(dict(validation_strategy="time_series_split", fold_id=f, row_id=X_ids[gp], split="gap")))
for name, col in (("group_kfold_sensor", "sensor_node_id"), ("group_kfold_zone", "field_zone")):
    groups = dev[col].to_numpy()
    for f, (tr, va) in enumerate(GroupKFold(n_splits=5).split(dev, groups=groups)):
        for split, idx in (("train", tr), ("validation", va)):
            s11.append(pd.DataFrame(dict(validation_strategy=name, fold_id=f, row_id=X_ids[idx], split=split)))
s11 = pd.concat(s11); s11.to_csv(DATA / "step11_fold_definitions.csv", index=False)

# ------------------------------------------------------------------ Mandatory leakage checks (computed, not asserted by hand)
ts_of = clean.set_index("row_id")[TIMESTAMP]
chk = []
def rec(name, ok, detail): chk.append(dict(check=name, result="PASS" if ok else "FAIL", detail=detail))

rec("Row identity", clean.row_id.is_unique and clean.row_id.min() == 0 and clean.row_id.max() == n - 1, "row_id unique, 0..N-1 preserved from raw")
def overlap_all(df_, keys):
    bad = 0
    for _, g in df_.groupby(keys):
        bad += len(set(g.loc[g.split == "train", "row_id"]) & set(g.loc[g.split == "validation", "row_id"]))
    return bad
sa = pd.concat(strat_rows); rec("Train/validation overlap (stratified 10x3)", overlap_all(sa, ["repeat_id", "fold_id"]) == 0, "0 shared row_id in all 30 folds")
rec("Train/validation overlap (temporal)", overlap_all(pd.concat(t_rows), ["fold_id"]) == 0, "0 shared row_id in all 5 folds")
rec("Train/validation overlap (step 11, all strategies)", overlap_all(s11, ["validation_strategy", "fold_id"]) == 0, "0 shared row_id in every fold")
v_once = sa[sa.split == "validation"].groupby("repeat_id")["row_id"].apply(lambda s: s.is_unique and len(s) == len(dev)).all()
rec("Each dev row validated once per repetition", bool(v_once), "10-fold x 3 repeats")
all_fold_ids = set(s11.row_id) | set(sa.row_id) | set(pd.concat(t_rows).row_id) | set(pd.concat(sp_rows).row_id)
rec("Development/test overlap", all_fold_ids.isdisjoint(set(test.row_id)) and all_fold_ids.isdisjoint(set(gap.row_id)),
    "no final-test or final-gap row_id appears in any fold file")
ok_t = bool((tsum.train_end < tsum.gap_start).all() and (tsum.gap_end < tsum.validation_start).all() and (tsum.gap_rows == GAP_ROWS).all())
rec("Temporal ordering + gap", ok_t, f"train < gap < validation in 5 folds; gap = {GAP_ROWS} rows")
rec("Final test is later than development", dev[TIMESTAMP].max() < gap[TIMESTAMP].min() < test[TIMESTAMP].min(), "dev | gap | test strictly chronological")
sg = pd.concat(sp_rows); iso = all(set(g.loc[g.split == "train", "group_id"]).isdisjoint(g.loc[g.split == "validation", "group_id"]) for _, g in sg.groupby(["group_type", "fold_id"]))
rec("Spatial group isolation", iso, "train_group_ids and validation_group_ids disjoint in every fold (sensor and zone)")
sc = pd.concat(strat_cc); full = dev[TARGET].value_counts(normalize=True)
dev_max = max(abs(g.set_index("class")["proportion"].reindex(full.index).fillna(0) - full).max() for _, g in sc.groupby(["repeat_id", "fold_id", "split"]))
rec("Stratification", dev_max < 0.01, f"max |class proportion - dev proportion| = {dev_max:.4f} over all stratified folds")
for name in ["Scaler/imputer/encoder", "Feature selection/PCA", "Outlier thresholds", "Resampling"]:
    chk.append(dict(check=name, result="BY DESIGN", detail="fitted inside sklearn Pipeline on each fold's training rows only (05_step11_experiments.py); no resampling used"))
chk.append(dict(check="Test independence", result="BY DESIGN", detail="test_index.csv is not read by any Step 11 script; used only in Part 2 / final evaluation"))
pd.DataFrame(chk).to_csv(DATA / "leakage_checks.csv", index=False)

print(f"dev={len(dev)} gap={len(gap)} test={len(test)}")
print(tsum[["fold_id", "train_rows", "gap_rows", "validation_rows"]].to_string(index=False))
print(pd.DataFrame(chk).to_string(index=False, max_colwidth=80))
