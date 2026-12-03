import os
import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
in_path = os.path.join(ROOT_DIR, "data", "karachi_imputed.csv")
out_path = os.path.join(ROOT_DIR, "data", "karachi_features.csv")

print("=== Step 3: Building Time & Wind Features ===")

df = pd.read_csv(in_path)
df["timestamp"] = pd.to_datetime(df["timestamp"])

# 1. Time features from timestamp
df["hour"] = df["timestamp"].dt.hour
df["day_of_week"] = df["timestamp"].dt.dayofweek  # 0=Monday, 6=Sunday
df["month"] = df["timestamp"].dt.month
df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

# 2. Wind direction cyclical features (sin & cos)
wind_rad = np.deg2rad(df["wind_direction_10m"])
df["wind_dir_sin"] = np.sin(wind_rad)
df["wind_dir_cos"] = np.cos(wind_rad)

# Save updated feature dataset
df.to_csv(out_path, index=False)

new_cols = ["hour", "day_of_week", "month", "is_weekend", "wind_dir_sin", "wind_dir_cos"]
print(f"Success! Dataset shape: {df.shape}")
print(f"Added columns: {new_cols}")
print("\nSample rows:")
print(df[["timestamp", "wind_direction_10m"] + new_cols].head())
