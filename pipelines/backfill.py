import os
import subprocess
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STEPS = [
    ("1. Fetch 6-Month Historical Data", os.path.join(ROOT_DIR, "pipelines", "fetch_historical_data.py")),
    ("2. Clean Timestamps & Engineer Features", os.path.join(ROOT_DIR, "pipelines", "feature_pipeline.py")),
    ("3. Build +24h Targets & Split Inference Rows", os.path.join(ROOT_DIR, "pipelines", "build_targets.py")),
    ("4. Upload Training Features to Hopsworks", os.path.join(ROOT_DIR, "pipelines", "upload_to_hopsworks.py")),
]

def run_backfill():
    print("=== Running Full Karachi Historical Backfill Pipeline ===\n")
    for label, script_path in STEPS:
        print(f"--- {label} ---")
        result = subprocess.run([sys.executable, script_path], check=True)
        if result.returncode != 0:
            raise RuntimeError(f"Step failed: {label}")
        print()
    print("=== Backfill Completed Successfully! ===")

if __name__ == "__main__":
    run_backfill()
