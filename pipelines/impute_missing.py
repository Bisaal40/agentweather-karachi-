import os
import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
in_path = os.path.join(ROOT_DIR, "data", "karachi_cleaned_timestamps.csv")
out_path = os.path.join(ROOT_DIR, "data", "karachi_imputed.csv")

print("=== Step 2: Imputing Missing Values ===")

df = pd.read_csv(in_path)
df["timestamp"] = pd.to_datetime(df["timestamp"])

print("\n--- Missing Values BEFORE Imputation ---")
before_na = df.isna().sum()
print(before_na)

# Set timestamp as index for time-based interpolation
df = df.set_index("timestamp")

# 1. Continuous weather & AQI columns: time-based interpolation up to 3 hours, then ffill/bfill
continuous_cols = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "us_aqi",
    "pm2_5",
    "pm10",
    "uv_index",
]
df[continuous_cols] = df[continuous_cols].interpolate(method="time", limit=3)
df[continuous_cols] = df[continuous_cols].ffill().bfill()

# 2. Circular wind direction (0-360 deg): interpolate via sin/cos components to avoid 359->1 wrap-around bug
if df["wind_direction_10m"].isna().any():
    rad = np.deg2rad(df["wind_direction_10m"])
    sin_w = pd.Series(np.sin(rad), index=df.index).interpolate(method="time", limit=3).ffill().bfill()
    cos_w = pd.Series(np.cos(rad), index=df.index).interpolate(method="time", limit=3).ffill().bfill()
    df["wind_direction_10m"] = (np.rad2deg(np.arctan2(sin_w, cos_w)) + 360) % 360

# 3. Precipitation & rain probability: fill short gaps with 0.0 (conservative dry assumption)
precip_cols = ["precipitation", "precipitation_probability"]
df[precip_cols] = df[precip_cols].fillna(0.0)

df = df.reset_index()

print("\n--- Missing Values AFTER Imputation ---")
after_na = df.isna().sum()
print(after_na)

df.to_csv(out_path, index=False)
print(f"\nSuccess! Clean imputed dataset saved to: {out_path}")
