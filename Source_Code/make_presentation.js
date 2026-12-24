// Builds Presentation/Group07_Presentation.pptx (run through make_presentation.py, which exports Data/deck_data.json first)
const pptxgen = require("pptxgenjs");
const path = require("path");
let applyTheme = async () => {};
try { ({ applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js")); } catch (_) {
  try { ({ applyTheme } = require(path.join(process.env.USERPROFILE || "", ".agents", "skills", "pptx", "scripts", "apply_theme.js"))); } catch (_) {}
}
const D = require(path.join(__dirname, "..", "Data", "deck_data.json"));
const OUT = path.join(__dirname, "..", "Presentation", "Group07_Presentation.pptx");

const THEME = {
  name: "AgriGreen", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2A22", lt1: "FFFFFF", dk2: "1F4D35", lt2: "EAF3EE", accent1: "2F6B4A", accent2: "E0A030",
            accent3: "7FB08F", accent4: "C0563B", accent5: "4C6A7A", accent6: "A7BEAE", hlink: "2F6B4A", folHlink: "4C6A7A" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Precision Agriculture Mini-project - Part 1";
pres.author = "Group 07";
const C = pres.SchemeColor;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 8.4, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 8.4, h: 1.6, fontSize: 20, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 34, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Group 07 - Precision Agriculture mini-project, Part 1", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent5 },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK", background: { color: C.text2 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.1, h: 0.95, fontSize: 34, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } }],
});

// ---------------------------------------------------------------- helpers
const card = (s, x, y, w, h, name, fill) =>
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || C.background2 }, line: { type: "none" }, objectName: name });
const txt = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, valign: "top" }, o));
const sgn = (v, d = 3) => (v >= 0 ? "+" : "\u2212") + Math.abs(v).toFixed(d);
const fmt = (n) => n.toLocaleString("en-US");

// ---------------------------------------------------------------- 1 title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
s.addText("Precision Agriculture Monitoring", { placeholder: "title" });
s.addText([{ text: "Part 1: data exploration, cleaning and cross-validation", options: { breakLine: true } },
           { text: "Group 07 - Nefissi Mohamed Youcef, Soundous HADJ", options: { fontSize: 16 } }], { placeholder: "body" });
s.addShape(pres.ShapeType.ellipse, { x: 9.6, y: 1.2, w: 3.6, h: 3.6, fill: { color: C.accent1, transparency: 35 }, line: { type: "none" }, objectName: "Motif large circle" });
s.addShape(pres.ShapeType.ellipse, { x: 10.9, y: 3.7, w: 2.1, h: 2.1, fill: { color: C.accent3, transparency: 45 }, line: { type: "none" }, objectName: "Motif medium circle" });
s.addShape(pres.ShapeType.ellipse, { x: 9.2, y: 4.7, w: 1.1, h: 1.1, fill: { color: C.accent2, transparency: 20 }, line: { type: "none" }, objectName: "Motif small circle" });
s.addNotes("Part 1 of the mini-project: build a reproducible, leakage-free validation design and compare two models under controlled preprocessing choices.");

// ---------------------------------------------------------------- 2 data
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
s.addText("A 15,000-row sensor stream with five classes", { placeholder: "title" });
[["15,000", "readings, one every 30 min", 0.6, 1.6], ["30", "sensor nodes", 3.6, 1.6], ["5", "field zones", 0.6, 3.5], ["5", "target classes", 3.6, 3.5]].forEach(([n, l, x, y]) => {
  card(s, x, y, 2.8, 1.7, "Stat card " + l);
  txt(s, n, { x: x + 0.25, y: y + 0.15, w: 2.4, h: 0.85, fontSize: 44, bold: true, color: C.accent1 });
  txt(s, l, { x: x + 0.25, y: y + 1.05, w: 2.4, h: 0.5, fontSize: 14, color: C.text1 });
});
txt(s, [{ text: "Target: ", options: { bold: true } }, { text: "environmental_condition. The workflow text mentions PM2.5, which is not in this dataset; to be confirmed with the instructor." }],
    { x: 0.6, y: 5.5, w: 5.8, h: 1.1, fontSize: 14, color: C.text1 });
s.addChart(pres.charts.BAR, [{ name: "Rows", labels: D.classes.map((c) => c.name.replace("_", " ")), values: D.classes.map((c) => c.count) }], {
  x: 6.9, y: 1.5, w: 5.9, h: 5.2, barDir: "col", chartColors: [HEX.accent1], showTitle: true, title: "Rows per class", titleFontSize: 14, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1, dataLabelFormatCode: "#,##0",
  catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt", valAxisLabelColor: HEX.accent5,
  valGridLine: { color: "D9E3DC", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 7500,
});
s.addNotes("Optimal is 42.6% of rows, Heat_Stress only 4.0%, so macro-F1 and balanced accuracy matter next to accuracy.");

// ---------------------------------------------------------------- 3 cleaning
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
s.addText("Cleaning: one leak removed, one trap noted", { placeholder: "title" });
const cards3 = [
  ["Removed: leakage", "3 columns", C.accent4, "irrigation_status, irrigation_amount_l and water_flow_rate_l_min are active only when the class is Dry_Stress: 3,557 of 3,557 rows."],
  ["Checked: nothing to fix", "0", C.accent1, "missing values, duplicated rows, duplicated timestamps and impossible values. Imputation, clipping and scaling are postponed to the CV folds."],
  ["Kept: a near-rule target", "94.6%", C.accent1, "A depth-4 decision tree on soil moisture, air temperature and humidity already reaches this, so expect scores near the ceiling."],
];
cards3.forEach(([h, big, col, body], k) => {
  const x = 0.6 + k * 4.1;
  card(s, x, 1.6, 3.9, 4.9, "Cleaning card " + (k + 1));
  txt(s, h, { x: x + 0.3, y: 1.85, w: 3.3, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
  txt(s, big, { x: x + 0.3, y: 2.55, w: 3.3, h: 0.95, fontSize: 44, bold: true, color: col });
  txt(s, body, { x: x + 0.3, y: 3.75, w: 3.3, h: 2.5, fontSize: 15, color: C.text1 });
});
s.addNotes("The irrigation variables reveal the label directly. Soil moisture, temperature and humidity are legitimate inputs but the class follows thresholds on them.");

// ---------------------------------------------------------------- 4 time
pres.addSection({ title: "Temporal and spatial analysis" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Temporal and spatial analysis" });
s.addText("Time: regular, cyclic, no drift", { placeholder: "title" });
const im1 = D.images["seasonality_mesure.png"]; const w1 = 7.0;
s.addImage({ path: im1.path, x: 0.6, y: 1.65, w: w1, h: w1 / im1.ratio, altText: "Hourly profiles of temperature, humidity, soil moisture and solar radiation" });
txt(s, "Mean by hour of day with 95% band", { x: 0.6, y: 1.65 + w1 / im1.ratio + 0.1, w: w1, h: 0.3, fontSize: 11, color: C.accent5 });
txt(s, [
  { text: "Regular axis: ", options: { bold: true } }, { text: "15,000 timestamps, every gap 30 min, so 48 rows = 24 h", options: { breakLine: true } },
  { text: "Daily cycle: ", options: { bold: true } }, { text: "air temperature swings 12.3 \u00B0C over the day; soil moisture barely moves", options: { breakLine: true } },
  { text: "No drift: ", options: { bold: true } }, { text: "class mix is stable across months (p = 0.63) but depends on the hour (Cram\u00E9r V = 0.32)", options: { breakLine: true } },
  { text: "Lead-lag: ", options: { bold: true } }, { text: "strongest links are same-time (air vs soil temperature r = 0.96); past lags add nothing" },
], { x: 7.9, y: 1.65, w: 4.9, h: 4.9, fontSize: 15, color: C.text1, paraSpaceAfter: 12 });
s.addNotes("ADF/KPSS show stationarity, Ljung-Box shows strong autocorrelation for temperature, humidity and solar radiation because of the daily cycle. Future-directed lags are flagged and never used.");

// ---------------------------------------------------------------- 5 space
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Temporal and spatial analysis" });
s.addText("Space: sensors and zones are not locations", { placeholder: "title" });
const im2 = D.images["spatial_scatter.png"]; const w2 = 7.6;
s.addImage({ path: im2.path, x: 0.6, y: 1.6, w: w2, h: w2 / im2.ratio, altText: "Coordinates colored by zone and by sensor, both covering the same area" });
card(s, 0.6, 5.2, 7.6, 1.5, "Decision card");
txt(s, [{ text: "Decision: ", options: { bold: true } }, { text: "no valid spatial GroupKFold for new physical sites. Sensor and zone GroupKFold run only as technical isolation tests." }],
    { x: 0.85, y: 5.4, w: 7.1, h: 1.1, fontSize: 16, color: C.text1, valign: "middle" });
txt(s, [
  { text: "All 30 sensors report from all 5 zones", options: { bullet: true, breakLine: true } },
  { text: "Coordinates change on every row; a sensor's spread equals the whole area (ratio 1.00)", options: { bullet: true, breakLine: true } },
  { text: "Zone bounding boxes overlap by 99.9%", options: { bullet: true } },
], { x: 8.7, y: 1.7, w: 4.1, h: 4.5, fontSize: 16, color: C.text1, paraSpaceAfter: 14 });
s.addNotes("A held-out sensor or zone still shares its physical area with the training data, so these folds do not measure generalisation to new sites.");

// ---------------------------------------------------------------- 6 splits
pres.addSection({ title: "Validation design" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Validation design" });
s.addText("Splits: the past trains, the future tests", { placeholder: "title" });
const X0 = 0.6, TW = 12.1, gapW = 0.14;
const devW = (TW - gapW) * D.split.development.rows / (D.split.development.rows + D.split.test.rows), testW = TW - gapW - devW;
s.addShape(pres.ShapeType.rect, { x: X0, y: 2.15, w: devW, h: 1.0, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "Development bar" });
s.addShape(pres.ShapeType.rect, { x: X0 + devW, y: 2.15, w: gapW, h: 1.0, fill: { color: C.accent4 }, line: { type: "none" }, objectName: "Gap marker" });
s.addShape(pres.ShapeType.rect, { x: X0 + devW + gapW, y: 2.15, w: testW, h: 1.0, fill: { color: C.accent2 }, line: { type: "none" }, objectName: "Test bar" });
txt(s, "Development: " + fmt(D.split.development.rows) + " rows (all folds are built here)", { x: X0 + 0.2, y: 2.15, w: devW - 0.4, h: 1.0, fontSize: 18, bold: true, color: C.background1, valign: "middle" });
txt(s, "Test", { x: X0 + devW + gapW, y: 2.15, w: testW, h: 1.0, fontSize: 18, bold: true, color: C.text1, align: "center", valign: "middle" });
txt(s, D.split.development.start.slice(0, 10) + " to " + D.split.development.end.slice(0, 10), { x: X0, y: 3.25, w: 5, h: 0.35, fontSize: 12, color: C.accent5 });
txt(s, fmt(D.split.test.rows) + " rows, " + D.split.test.start.slice(0, 10) + " to " + D.split.test.end.slice(0, 10), { x: X0 + TW - 5.0, y: 3.25, w: 5.0, h: 0.35, fontSize: 12, color: C.accent5, align: "right" });
txt(s, "24 h gap (48 rows), not to scale", { x: X0 + devW - 3.0, y: 1.65, w: 3.14, h: 0.35, fontSize: 12, bold: true, color: C.accent4, align: "right" });
const strat = [
  ["Stratified K-Fold", "Random folds keep class shares. A random reference, not a forecast."],
  ["TimeSeriesSplit", "5 expanding folds with a 48-row gap. Train earlier, validate later."],
  ["GroupKFold: sensor", "30 sensors over 5 folds. Unseen sensor IDs only."],
  ["GroupKFold: zone", "5 zones, one per fold. Technical test only."],
];
strat.forEach(([h, b], k) => {
  const x = 0.6 + k * 3.07;
  card(s, x, 4.0, 2.9, 2.6, "Strategy card " + (k + 1));
  txt(s, h, { x: x + 0.25, y: 4.2, w: 2.4, h: 0.7, fontSize: 18, bold: true, color: C.text2 });
  txt(s, b, { x: x + 0.25, y: 4.95, w: 2.4, h: 1.5, fontSize: 14, color: C.text1 });
});
s.addNotes("Development, gap and test are disjoint and chronological. The test set is not read by any script in Part 1.");

// ---------------------------------------------------------------- 7 pipeline
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Validation design" });
s.addText("No learned step ever sees validation data", { placeholder: "title" });
const boxes = [[0.6, 3.5, "Training rows of one fold", C.background2, C.text1], [4.9, 3.7, "Fit on training rows only: imputer, outlier clip, scaler, one-hot, model", C.accent1, C.background1], [9.4, 3.3, "Validation rows: apply the fitted steps, predict, score", C.background2, C.text1]];
boxes.forEach(([x, w, t, fill, col], k) => {
  s.addShape(pres.ShapeType.roundRect, { x, y: 1.7, w, h: 2.0, rectRadius: 0.12, fill: { color: fill }, line: { type: "none" }, objectName: "Flow box " + (k + 1) });
  txt(s, t, { x: x + 0.25, y: 1.85, w: w - 0.5, h: 1.7, fontSize: 18, bold: true, color: col, valign: "middle" });
});
[4.2, 8.7].forEach((x, k) => s.addShape(pres.ShapeType.rightArrow, { x, y: 2.45, w: 0.6, h: 0.5, fill: { color: C.accent3 }, line: { type: "none" }, objectName: "Flow arrow " + (k + 1) }));
txt(s, "One change at a time from the C1 baseline", { x: 0.6, y: 4.25, w: 8, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
const exps = [["E1", "C1 basic: median imputation, no scaling"], ["E2", "Mean instead of median imputation"], ["E3", "StandardScaler or RobustScaler"], ["E4", "Winsorise to 1st-99th percentile"], ["E5", "Hour sin/cos plus per-sensor lags"]];
exps.forEach(([id, t], k) => {
  const x = 0.6 + k * 2.45;
  card(s, x, 4.85, 2.3, 1.75, "Experiment card " + id);
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.2, y: 5.0, w: 0.55, h: 0.55, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "Badge " + id });
  txt(s, id, { x: x + 0.2, y: 5.0, w: 0.55, h: 0.55, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
  txt(s, t, { x: x + 0.2, y: 5.65, w: 1.95, h: 0.9, fontSize: 14, color: C.text1 });
});
s.addNotes("Every transformer lives inside an sklearn Pipeline fitted on the training rows of a single fold. No resampling, feature selection or PCA was used. The code asserts that train and validation are disjoint and that train < gap < validation in time.");

// ---------------------------------------------------------------- 8 results chart
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Results: model choice and scaling dominate", { placeholder: "title" });
s.addChart(pres.charts.BAR, D.series.map((r) => ({ name: r.name, labels: D.strategies, values: r.values })), {
  x: 0.6, y: 1.5, w: 8.5, h: 5.3, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent4, HEX.accent2, HEX.accent1],
  showTitle: true, title: "Macro-F1, mean of 5 folds", titleFontSize: 14, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.00",
  catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisLabelFontSize: 11, valAxisLabelFontFace: "+mn-lt", valAxisLabelColor: HEX.accent5,
  valAxisMinVal: 0, valAxisMaxVal: 1.1, valAxisMajorUnit: 0.2, valGridLine: { color: "D9E3DC", size: 0.5 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
});
const lrC1 = D.series[0].values[1], lrC3 = D.series[1].values[1], rfMin = Math.min(...D.series[2].values);
card(s, 9.4, 1.6, 3.4, 2.3, "Callout RF");
txt(s, rfMin.toFixed(2) + "+", { x: 9.65, y: 1.75, w: 2.9, h: 0.9, fontSize: 44, bold: true, color: C.accent1 });
txt(s, "Random Forest macro-F1 on every strategy and configuration", { x: 9.65, y: 2.7, w: 2.9, h: 1.1, fontSize: 14, color: C.text1 });
card(s, 9.4, 4.2, 3.4, 2.4, "Callout LR");
txt(s, lrC1.toFixed(2) + " \u2192 " + lrC3.toFixed(2), { x: 9.65, y: 4.35, w: 2.9, h: 0.9, fontSize: 36, bold: true, color: C.accent4 });
txt(s, "Logistic Regression under temporal validation, before and after StandardScaler", { x: 9.65, y: 5.3, w: 2.9, h: 1.2, fontSize: 14, color: C.text1 });
s.addNotes("Differences among Random Forest configurations (about 0.001) are smaller than the fold standard deviations (0.002 to 0.007). Temporal validation is the strategy to emphasise since the aim is to classify future observations.");

// ---------------------------------------------------------------- 9 preprocessing effects
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("What each preprocessing choice changed", { placeholder: "title" });
const eff = [
  ["C2 Imputation", sgn(D.delta_impute.rf), "No missing values exist, so mean and median give identical results. We did not invent gaps.", D.delta_impute],
  ["C3 Scaling", sgn(D.delta_scaling.lr), "Decisive for Logistic Regression (big number), irrelevant for Random Forest.", D.delta_scaling],
  ["C4 Outlier clipping", sgn(D.delta_outlier.rf), "Extremes are genuine, bounded readings; clipping neither helps nor hurts beyond fold noise.", D.delta_outlier],
  ["C5 Temporal features", sgn(D.delta_features.rf), "Per-sensor lags are about 15 h old and the class follows current readings. Not carried forward.", D.delta_features],
];
eff.forEach(([h, big, body, d], k) => {
  const x = 0.6 + (k % 2) * 6.15, y = 1.6 + Math.floor(k / 2) * 2.7;
  card(s, x, y, 5.95, 2.5, "Effect card " + (k + 1));
  txt(s, h, { x: x + 0.3, y: y + 0.2, w: 3.0, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
  txt(s, big, { x: x + 0.3, y: y + 0.75, w: 2.2, h: 0.9, fontSize: 40, bold: true, color: k === 1 ? C.accent1 : C.accent5 });
  txt(s, "Logistic " + sgn(d.lr) + "  |  Random Forest " + sgn(d.rf), { x: x + 0.3, y: y + 1.75, w: 3.0, h: 0.5, fontSize: 12, color: C.accent5 });
  txt(s, body, { x: x + 3.0, y: y + 0.3, w: 2.7, h: 1.9, fontSize: 14, color: C.text1 });
});
s.addNotes("Macro-F1 change versus C1 under temporal validation. Small differences are inside the fold standard deviation and should not be over-interpreted.");

// ---------------------------------------------------------------- 10 errors
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Where the remaining errors are", { placeholder: "title" });
const im3 = D.images["confusion_matrix.png"]; const h3 = 5.3;
s.addImage({ path: im3.path, x: 0.6, y: 1.55, w: h3 * im3.ratio, h: h3, altText: "Aggregated confusion matrices of the best configuration per validation strategy" });
const stats = [
  [fmt(D.rf_adverse_optimal_errors) + " of " + fmt(D.rf_val_rows), "Random Forest errors under temporal validation; all sit on the Adverse/Optimal boundary", C.accent1],
  [D.rf_heat_to_adverse + " of " + D.rf_heat_total, "Heat_Stress rows labelled Adverse, the rare class at a 34 \u00B0C threshold", C.accent1],
  [fmt(D.lr_adverse_to_optimal) + " of " + fmt(D.lr_adverse_total), "Adverse rows that scaled Logistic Regression calls Optimal: a non-linear rule", C.accent4],
];
stats.forEach(([n, t, col], k) => {
  const y = 1.55 + k * 1.55;
  txt(s, n, { x: 7.3, y, w: 5.5, h: 0.6, fontSize: 28, bold: true, color: col });
  txt(s, t, { x: 7.3, y: y + 0.6, w: 5.5, h: 0.8, fontSize: 14, color: C.text1 });
});
txt(s, "Temporal folds improve with training size: macro-F1 " + D.rf_first_fold.toFixed(3) + " on " + fmt(D.rf_first_fold_train) + " rows, " + D.rf_last_fold.toFixed(3) + " on " + fmt(D.rf_last_fold_train) + ".",
    { x: 7.3, y: 6.2, w: 5.5, h: 0.6, fontSize: 14, italic: true, color: C.accent5 });
s.addNotes("The confusion matrices show the best configuration per validation strategy, aggregated over folds.");

// ---------------------------------------------------------------- 11 closing
pres.addSection({ title: "Wrap-up" });
s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Wrap-up" });
s.addText("Limits and next steps", { placeholder: "title" });
txt(s, "Limits", { x: 0.6, y: 1.65, w: 5.6, h: 0.5, fontSize: 22, bold: true, color: C.accent2 });
txt(s, [
  { text: "The class is almost a threshold rule, so near-perfect scores are expected", options: { bullet: true, breakLine: true } },
  { text: "Target and models are our assumptions where the brief was silent", options: { bullet: true, breakLine: true } },
  { text: "Spatial folds do not test new physical sites", options: { bullet: true, breakLine: true } },
  { text: "Single 5-fold run, default hyperparameters, test set untouched", options: { bullet: true } },
], { x: 0.6, y: 2.3, w: 5.6, h: 4.2, fontSize: 16, color: C.background1, paraSpaceAfter: 12 });
txt(s, "Part 2", { x: 7.0, y: 1.65, w: 5.6, h: 0.5, fontSize: 22, bold: true, color: C.accent2 });
txt(s, [
  { text: "Confirm the target and the assigned models", options: { bullet: true, breakLine: true } },
  { text: "Tune Random Forest (C1) and scaled linear models", options: { bullet: true, breakLine: true } },
  { text: "Train once and score the untouched test set", options: { bullet: true, breakLine: true } },
  { text: "Ablation and robustness: perturb the three dominant variables", options: { bullet: true, breakLine: true } },
  { text: "Significance tests and explainability", options: { bullet: true } },
], { x: 7.0, y: 2.3, w: 5.7, h: 4.2, fontSize: 16, color: C.background1, paraSpaceAfter: 12 });
s.addNotes("Part 2 deadline: after the winter break (the PDF says 14 January 2026, probably 2027).");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
