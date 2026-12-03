import os
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
in_path = os.path.join(ROOT_DIR, "data", "karachi_features.csv")
out_path = os.path.join(ROOT_DIR, "data", "karachi_rolling_features.csv")

print("=== Step 4: Building Rolling Averages & Rate-of-Change Features ===")

df = pd.read_csv(in_path)
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

metrics = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "us_aqi",
    "pm2_5",
    "pm10",
    "uv_index",
]

windows = [3, 6, 24]
new_cols = []

for col in metrics:
    # 1. Past-only rolling averages (center=False is default -> strictly past + current, zero future leakage)
    for w in windows:
        roll_col = f"{col}_roll_mean_{w}h"
        df[roll_col] = df[col].rolling(window=w, min_periods=w).mean()
        new_cols.append(roll_col)

    # 2. Rate of change: current hour value minus previous hour value
    roc_col = f"{col}_roc_1h"
    df[roc_col] = df[col].diff(1)
    new_cols.append(roc_col)

# Drop the first 23 rows where 24h rolling window is incomplete (NaN)
before_rows = len(df)
df = df.dropna().reset_index(drop=True)
dropped_rows = before_rows - len(df)

df.to_csv(out_path, index=False)

print(f"Success! Added {len(new_cols)} rolling & rate-of-change features.")
print(f"Dropped first {dropped_rows} warm-up rows; final shape: {df.shape}")
print(f"Saved to: {out_path}")
