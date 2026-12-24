"""Run the whole Part 1 workflow in order (about 6 minutes on one CPU core)."""
import subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
steps = [
    ["01_phase1_prepare.py"],
    ["02_phase2_analysis.py"],
    ["03_phase3_splits.py"],
    ["temporal_features.py"],
    ["05_step11_experiments.py", "--model", "LogisticRegression"],
    ["05_step11_experiments.py", "--model", "RandomForest"],
    ["05_step11_experiments.py", "--aggregate"],
    ["make_report.py"],
    ["make_presentation.py"],   # needs node + pptxgenjs
]
for s in steps:
    print(">>", " ".join(s), flush=True)
    subprocess.run([sys.executable, *s], cwd=here, check=True)
