# Group07 - Precision Agriculture mini-project, Part 1 (data exploration, cleaning, cross-validation)

## Task and target
Multi-class classification of `environmental_condition` (Optimal, Dry_Stress, Adverse, High_Humidity, Heat_Stress) from IoT sensor readings.
The workflow PDF mentions "PM2.5", but the dataset has no PM2.5 column; `environmental_condition` is used as the target (to be confirmed with the instructor).

## Input dataset
`Data/raw/precision_agriculture_dataset.csv` (15,000 rows x 32 columns, 30 sensors, 5 zones, 30-min timestamps, 2024-01-01 to 2024-11-08). Never modified.

## Folder contents
| Folder | Content |
|---|---|
| `Source_Code/` | all scripts (`common.py` = shared settings) |
| `Data/` | cleaned data, metadata, manifests, split indices (CSV/JSON), leakage checks, `spatial_group_decision.md` |
| `Results/Tables/` | quality report, descriptive stats, temporal/spatial diagnostics, lead-lag, `fold_metrics.csv`, `fold_predictions.csv`, `compare_cv_results.csv` |
| `Results/Figures/` | all PNG figures |
| `Report/`, `Presentation/` | report (PDF) and slides (PPTX + PDF) |

## Execution order
```
pip install -r requirements.txt
cd Source_Code
python run_all.py            # or run the scripts one by one:
python 01_phase1_prepare.py                 # Phase 1: cleaning, quality report, EDA, manifest
python 02_phase2_analysis.py                # Phase 2: time axis, sensors/zones, ACF/PACF, seasonality, drift, lead-lag
python 03_phase3_splits.py                  # Phase 3: dev/gap/test split, all CV folds, leakage checks
python temporal_features.py                 # Step 10: past-only temporal features
python 05_step11_experiments.py --model LogisticRegression
python 05_step11_experiments.py --model RandomForest
python 05_step11_experiments.py --aggregate # tables + figures of Step 11
python make_report.py                       # Report/Group07_Report.pdf (reportlab)
python make_presentation.py                 # Presentation/*.pptx (node + pptxgenjs); the PDF copy is exported with LibreOffice
```
Tested with Python 3.12, pandas 3.x, scikit-learn 1.9, statsmodels 0.15, matplotlib 3.11. All random seeds are fixed to 42.

## Key decisions (details in `Data/cleaning_decisions.csv`)
- `irrigation_status`, `irrigation_amount_l`, `water_flow_rate_l_min` are dropped: they are non-zero / "On" only for the Dry_Stress class (target leakage).
- `sensor_node_id`, `field_zone`, latitude, longitude are metadata only. Sensors appear in all zones and coordinates change on every row, so no reliable spatial group exists (`Data/spatial_group_decision.md`). The two GroupKFold runs are technical group-isolation tests only.
- Split: development (first 12,702 rows) | 48-row (24 h) gap | final test (last 2,250 rows). The test set is not read by any script of this part.
- All learned preprocessing (imputer, winsorizer, scaler, one-hot) is fitted inside a sklearn `Pipeline` on each fold's training rows only.
- Temporal features are computed per sensor from past readings only; a sensor reports about every 15 h on average because 30 sensors share one 30-min stream.
- Step 11 uses Logistic Regression and Random Forest as stand-in candidate models; replace them in `05_step11_experiments.py` (`make_model`) if other models are assigned.
