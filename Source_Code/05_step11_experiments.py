"""Steps 9 + 11 - leakage-safe preprocessing inside each fold and model/configuration comparison.

Run:  python 05_step11_experiments.py --model LogisticRegression [--strategy stratified_kfold]
      python 05_step11_experiments.py --model RandomForest
      python 05_step11_experiments.py --aggregate       (merge partial results, write tables and figures)

Every data-dependent operation (imputer, winsorizer thresholds, scaler, one-hot categories, model) lives inside an sklearn
Pipeline that is fitted on the training rows of ONE fold and then only applied to that fold's validation rows.
The final test set (test_index.csv) is never read here.
"""
import argparse
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler, StandardScaler

from common import *
from temporal_features import FEATURE_COLUMNS

PARTIAL = TAB / "_partial"
PARTIAL.mkdir(exist_ok=True)
STRATEGIES = ["stratified_kfold", "time_series_split", "group_kfold_sensor", "group_kfold_zone"]
CAT_COLS = ["crop_type", "growth_stage", "sensor_status"]

# experiment id -> configuration (one component changed at a time with respect to C1)
CONFIGS = {
    "C1_basic":              dict(exp="E1", imputer="median", scaler=None,       clip=False, temporal=False),
    "C2_mean_imputation":    dict(exp="E2", imputer="mean",   scaler=None,       clip=False, temporal=False),
    "C3_standard_scaler":    dict(exp="E3a", imputer="median", scaler="standard", clip=False, temporal=False),
    "C3_robust_scaler":      dict(exp="E3b", imputer="median", scaler="robust",   clip=False, temporal=False),
    "C4_winsorize_1_99":     dict(exp="E4", imputer="median", scaler=None,       clip=True,  temporal=False),
    "C5_temporal_features":  dict(exp="E5", imputer="median", scaler=None,       clip=False, temporal=True),
}


SHORT = {"C1_basic": "C1\nbasic", "C2_mean_imputation": "C2\nmean imp.", "C3_standard_scaler": "C3\nstandard", "C3_robust_scaler": "C3\nrobust",
         "C4_winsorize_1_99": "C4\nwinsor.", "C5_temporal_features": "C5\ntemporal"}


class Winsorizer(BaseEstimator, TransformerMixin):
    """Clip each column to training-set quantiles (thresholds are LEARNED in fit, on training rows only)."""
    def __init__(self, lower=0.01, upper=0.99):
        self.lower, self.upper = lower, upper

    def fit(self, X, y=None):
        X = np.asarray(X, float)
        self.lo_, self.hi_ = np.nanquantile(X, self.lower, axis=0), np.nanquantile(X, self.upper, axis=0)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, float), self.lo_, self.hi_)


def make_model(name):
    if name == "LogisticRegression":
        return LogisticRegression(max_iter=300, random_state=SEED)
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=100, random_state=SEED, n_jobs=-1)
    raise ValueError(name)


def make_pipeline(model_name, cfg, num_cols):
    steps = [("imputer", SimpleImputer(strategy=cfg["imputer"]))]
    if cfg["clip"]:
        steps.append(("winsorizer", Winsorizer(0.01, 0.99)))
    if cfg["scaler"] == "standard":
        steps.append(("scaler", StandardScaler()))
    elif cfg["scaler"] == "robust":
        steps.append(("scaler", RobustScaler()))
    pre = ColumnTransformer([
        ("num", Pipeline(steps), num_cols),
        ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), CAT_COLS),
    ])
    return Pipeline([("prep", pre), ("model", make_model(model_name))])


def load_data():
    clean = load_clean()
    dev_ids = set(pd.read_csv(DATA / "dev_index.csv")["row_id"])           # development only; test never loaded
    df = clean[clean.row_id.isin(dev_ids)].merge(pd.read_csv(DATA / "temporal_features.csv"), on="row_id").set_index("row_id")
    base_num = [c for c in clean.columns if c not in ["row_id", TIMESTAMP, TARGET] + CAT_COLS]
    folds = pd.read_csv(DATA / "step11_fold_definitions.csv")
    return df, base_num, folds


def fold_metrics(y_true, y_pred, classes):
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
    m = dict(accuracy=accuracy_score(y_true, y_pred), macro_f1=f1_score(y_true, y_pred, average="macro", labels=classes, zero_division=0),
             weighted_f1=f1_score(y_true, y_pred, average="weighted", labels=classes, zero_division=0),
             balanced_accuracy=balanced_accuracy_score(y_true, y_pred))
    for i, c in enumerate(classes):
        m[f"precision_{c}"], m[f"recall_{c}"], m[f"f1_{c}"] = p[i], r[i], f[i]
    return m


def run(model_name, strategies):
    df, base_num, folds = load_data()
    classes = sorted(df[TARGET].unique())
    ts_of = df[TIMESTAMP]
    for strat in strategies:
        metrics, preds = [], []
        fs = folds[folds.validation_strategy == strat]
        for cname, cfg in CONFIGS.items():
            num_cols = base_num + (FEATURE_COLUMNS if cfg["temporal"] else [])
            for fid, g in fs.groupby("fold_id"):
                tr, va = g.loc[g.split == "train", "row_id"].to_numpy(), g.loc[g.split == "validation", "row_id"].to_numpy()
                assert set(tr).isdisjoint(va), "train/validation overlap"
                if strat == "time_series_split":
                    gp = g.loc[g.split == "gap", "row_id"].to_numpy()
                    assert ts_of[tr].max() < ts_of[gp].min() and ts_of[gp].max() < ts_of[va].min() and len(gp) == GAP_ROWS
                Xtr, ytr, Xva, yva = df.loc[tr, num_cols + CAT_COLS], df.loc[tr, TARGET], df.loc[va, num_cols + CAT_COLS], df.loc[va, TARGET]
                pipe = make_pipeline(model_name, cfg, num_cols)
                t0 = time.perf_counter(); pipe.fit(Xtr, ytr); t_fit = time.perf_counter() - t0
                t0 = time.perf_counter(); proba = pipe.predict_proba(Xva); t_inf = time.perf_counter() - t0
                full = np.zeros((len(va), len(classes))); full[:, [classes.index(c) for c in pipe.classes_]] = proba
                ypred = np.array(classes)[full.argmax(1)]
                metrics.append(dict(validation_strategy=strat, repeat_id=0, fold_id=fid, model_name=model_name, experiment=cfg["exp"],
                                    preprocessing_config=cname, n_train=len(tr), n_validation=len(va),
                                    **fold_metrics(yva, ypred, classes), training_time_s=t_fit, inference_time_s=t_inf))
                p = pd.DataFrame(full.round(4), columns=[f"proba_{c}" for c in classes])
                p.insert(0, "y_pred", ypred); p.insert(0, "y_true", yva.to_numpy()); p.insert(0, "row_id", va)
                p["validation_strategy"], p["fold_id"], p["model_name"], p["preprocessing_config"] = strat, fid, model_name, cname
                preds.append(p)
            m = pd.DataFrame(metrics); last = m[(m.preprocessing_config == cname)]
            print(f"{model_name:18s} {strat:20s} {cname:22s} macroF1={last.macro_f1.mean():.4f}  acc={last.accuracy.mean():.4f}  fit={last.training_time_s.mean():.1f}s", flush=True)
        pd.DataFrame(metrics).to_csv(PARTIAL / f"metrics_{model_name}_{strat}.csv", index=False)
        pd.concat(preds).to_csv(PARTIAL / f"preds_{model_name}_{strat}.csv", index=False)


def aggregate():
    m = pd.concat([pd.read_csv(f) for f in sorted(PARTIAL.glob("metrics_*.csv"))], ignore_index=True)
    p = pd.concat([pd.read_csv(f) for f in sorted(PARTIAL.glob("preds_*.csv"))], ignore_index=True)
    classes = sorted(p["y_true"].unique())
    order = {s: i for i, s in enumerate(STRATEGIES)}
    m = m.sort_values(["validation_strategy", "model_name", "experiment", "fold_id"], key=lambda s: s.map(order) if s.name == "validation_strategy" else s)
    m.to_csv(TAB / "fold_metrics.csv", index=False)
    p.to_csv(TAB / "fold_predictions.csv", index=False)

    keys = ["validation_strategy", "model_name", "experiment", "preprocessing_config"]
    agg = m.groupby(keys).agg(n_folds=("fold_id", "count"),
                              **{f"{k}_{s}": (k, fn) for k in ["accuracy", "macro_f1", "weighted_f1", "balanced_accuracy"] for s, fn in (("mean", "mean"), ("std", "std"))},
                              training_time_mean_s=("training_time_s", "mean"), inference_time_mean_s=("inference_time_s", "mean")).reset_index()
    agg["_o"] = agg.validation_strategy.map(order); agg = agg.sort_values(["_o", "model_name", "experiment"]).drop(columns="_o")
    agg.round(5).to_csv(TAB / "compare_cv_results.csv", index=False)
    best = agg.sort_values("macro_f1_mean", ascending=False).groupby("validation_strategy").head(1)
    best["_o"] = best.validation_strategy.map(order); best.sort_values("_o").drop(columns="_o").round(5).to_csv(TAB / "best_by_strategy.csv", index=False)
    pd.DataFrame([dict(experiment=c["exp"], configuration=n, imputer=c["imputer"], scaler=c["scaler"] or "none",
                       outlier_treatment="winsorize 1-99% (train quantiles)" if c["clip"] else "none",
                       temporal_features="hour_sin/cos + per-sensor lags/rolling" if c["temporal"] else "none") for n, c in CONFIGS.items()]
                 ).to_csv(TAB / "experiment_design.csv", index=False)

    # ---- confusion matrices: best (model, config) per strategy, aggregated over folds
    fig, axes = plt.subplots(2, 2, figsize=(14, 12)); cms = []
    for a, strat in zip(axes.ravel(), STRATEGIES):
        b = best[best.validation_strategy == strat].iloc[0]
        q = p[(p.validation_strategy == strat) & (p.model_name == b.model_name) & (p.preprocessing_config == b.preprocessing_config)]
        cm = confusion_matrix(q.y_true, q.y_pred, labels=classes); cmn = cm / cm.sum(1, keepdims=True)
        a.imshow(cmn, cmap="Greens", vmin=0, vmax=1)
        a.set_xticks(range(len(classes))); a.set_xticklabels(classes, rotation=35, ha="right", fontsize=8)
        a.set_yticks(range(len(classes))); a.set_yticklabels(classes, fontsize=8)
        for i in range(len(classes)):
            for j in range(len(classes)):
                a.text(j, i, f"{cm[i, j]}\n{cmn[i, j]:.0%}", ha="center", va="center", fontsize=8, color="white" if cmn[i, j] > 0.6 else "black")
        a.set_xlabel("predicted"); a.set_ylabel("true")
        a.set_title(f"{strat}\n{b.model_name} / {b.preprocessing_config} (macro-F1 {b.macro_f1_mean:.3f})", fontsize=9)
        cms.append(pd.DataFrame(cm, index=classes, columns=classes).rename_axis("true").reset_index().assign(validation_strategy=strat, model_name=b.model_name, preprocessing_config=b.preprocessing_config))
    plt.suptitle("Aggregated confusion matrices (best configuration per validation strategy; counts and row %)", y=0.995)
    plt.tight_layout(); plt.savefig(FIG / "confusion_matrix.png", dpi=140); plt.close()
    pd.concat(cms).to_csv(TAB / "confusion_matrices_best.csv", index=False)

    # ---- model / configuration comparison
    models = sorted(agg.model_name.unique()); cfgs = list(CONFIGS)
    fig, axes = plt.subplots(2, 4, figsize=(20, 8), sharey="row")
    for r, metric in enumerate(["macro_f1", "balanced_accuracy"]):
        for c, strat in enumerate(STRATEGIES):
            a = axes[r, c]; w = 0.8 / len(models)
            for k, mod in enumerate(models):
                s = agg[(agg.validation_strategy == strat) & (agg.model_name == mod)].set_index("preprocessing_config").reindex(cfgs)
                a.bar(np.arange(len(cfgs)) + k * w, s[f"{metric}_mean"], w, yerr=s[f"{metric}_std"], capsize=2, label=mod)
            a.set_xticks(np.arange(len(cfgs)) + w * (len(models) - 1) / 2); a.set_xticklabels([SHORT[x] for x in cfgs], fontsize=8)
            a.set_title(f"{strat}", fontsize=10); a.set_ylabel(metric.replace("_", " ")) if c == 0 else None
            lo = max(0.0, np.nanmin(agg[f"{metric}_mean"]) - 0.1); a.set_ylim(lo, 1.0)
    axes[0, 0].legend(fontsize=8, loc="lower right")
    plt.suptitle("Cross-validation comparison: mean +/- std over folds (y-axis truncated)", y=0.995)
    plt.tight_layout(); plt.savefig(FIG / "cv_results_comparison.png", dpi=140); plt.close()
    print(agg[["validation_strategy", "model_name", "preprocessing_config", "macro_f1_mean", "macro_f1_std", "balanced_accuracy_mean", "accuracy_mean"]].round(4).to_string(index=False))
    print("\nBEST per strategy\n", best[["validation_strategy", "model_name", "preprocessing_config", "macro_f1_mean", "accuracy_mean"]].round(4).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["LogisticRegression", "RandomForest"])
    ap.add_argument("--strategy", choices=STRATEGIES)
    ap.add_argument("--aggregate", action="store_true")
    a = ap.parse_args()
    if a.aggregate:
        aggregate()
    else:
        run(a.model, [a.strategy] if a.strategy else STRATEGIES)
