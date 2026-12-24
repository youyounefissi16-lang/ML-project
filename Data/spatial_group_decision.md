# Spatial group decision

## Evidence
- Distinct sensors: **30** (453-553 observations each); distinct zones: **5**.
- Zones per sensor: min **5**, max **5** -> every sensor reports from all 5 zones (see `sensor_zone_cross_tab.csv`). Chi-square test of sensor x zone independence: p = 0.061 (no association between a sensor and a zone).
- Coordinates: each sensor has 453-553 distinct coordinate pairs (about one per observation); stable coordinates for **0/30** sensors.
- Within-sensor spread of latitude is 1.00x the spread of the whole dataset (1.00 would mean the sensor ID carries no location information). Same ratio for zones: 1.00.
- Mean bounding-box overlap between zones: **100%**; between sensors: **100%**.

## Decision
1. `sensor_node_id` is **not** a stable physical location: it moves across all zones and its coordinates change on every row. GroupKFold by sensor therefore tests generalization to *unseen sensor identifiers*, not to unseen physical stations.
2. `field_zone` zones overlap almost completely in space and every sensor appears in every zone, so zones are **not independent geographical units** and a held-out zone still contains the sensors seen in training.
3. A **reliable spatial GroupKFold for unseen physical locations is NOT possible** with this metadata. We do not fabricate independent spatial groups.
4. Because the mini-project explicitly requires the two GroupKFold evaluations, both are run in Step 11 **only as technical group-isolation tests** (sensor IDs / zone labels never shared between train and validation) and must be reported with this limitation. They must not be interpreted as evidence of generalization to new physical sites.
