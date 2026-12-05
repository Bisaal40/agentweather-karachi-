import os
import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_features_clean.csv")
TRAIN_OUT_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_training_ready.csv")
INFERENCE_OUT_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_inference_latest.csv")

print("=== Day 4 Steps 1–3: Building Targets & Separating Inference Rows ===")

df = pd.read_csv(IN_PATH)
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

# 1. Verify continuous 1-hour spacing (Day 3 gap check)
diffs = df["timestamp"].diff().dropna()
gaps = (diffs != pd.Timedelta(hours=1)).sum()
assert gaps == 0, f"Found {gaps} hourly timestamp gaps! Fix timestamps before shifting."
print(f"1. Hourly continuity verified: 0 timestamp gaps across {len(df)} rows.")

# 2. Create 24-hour ahead targets using shift(-24) (including wind_dir_sin & wind_dir_cos)
target_mapping = {
    "target_aqi": "us_aqi",
    "target_temp": "temperature_2m",
    "target_precip_mm": "precipitation",
    "target_rain_prob": "precipitation_probability",
    "target_humidity": "relative_humidity_2m",
    "target_uv_index": "uv_index",
    "target_wind_speed": "wind_speed_10m",
    "target_wind_dir_sin": "wind_dir_sin",
    "target_wind_dir_cos": "wind_dir_cos",
}

target_cols = list(target_mapping.keys())
for target_col, source_col in target_mapping.items():
    df[target_col] = df[source_col].shift(-24)

# 3. Separate the last 24 rows (NaN targets -> saved for live forecasting) from training rows
has_targets_mask = df[target_cols].notna().all(axis=1)

df_train = df[has_targets_mask].reset_index(drop=True)
df_inference = df[~has_targets_mask].drop(columns=target_cols).reset_index(drop=True)

# 4. Save both datasets separately
df_train.to_csv(TRAIN_OUT_PATH, index=False)
df_inference.to_csv(INFERENCE_OUT_PATH, index=False)

print(f"2. Training rows (with valid +24h targets): {df_train.shape} -> {TRAIN_OUT_PATH}")
print(f"3. Inference rows (last 24 rows, NaN targets removed): {df_inference.shape} -> {INFERENCE_OUT_PATH}")
