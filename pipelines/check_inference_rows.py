import os
import joblib
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFERENCE_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_inference_latest.csv")
FEATURE_COLS_PATH = os.path.join(ROOT_DIR, "models", "saved", "feature_cols.joblib")

print("=== Day 9 Step 1: Verifying Latest 24 Inference Rows for +24h Forecast ===")

df_inf = pd.read_csv(INFERENCE_PATH)
df_inf.columns = [c.lower() for c in df_inf.columns]
df_inf["timestamp"] = pd.to_datetime(df_inf["timestamp"])
df_inf = df_inf.sort_values("timestamp").reset_index(drop=True)

feature_cols = joblib.load(FEATURE_COLS_PATH)

# 1. Shape & NaN check across all 48 model features
total_nans = df_inf[feature_cols].isna().sum().sum()
print(f"1. Inference rows shape : {df_inf.shape} (Expected: 24 rows)")
print(f"2. Total NaNs in features: {total_nans} (Must be 0)")
assert len(df_inf) == 24, f"Expected 24 rows, found {len(df_inf)}"
assert total_nans == 0, f"Found {total_nans} NaN values in inference features!"

# 2. Show how input timestamp t maps to forecast timestamp (t + 24 hours)
df_inf["forecast_timestamp"] = df_inf["timestamp"] + pd.Timedelta(hours=24)

print("\n3. Forecast Window Mapping (Input Time t -> Forecast Time t + 24h):")
print(f"   Input Window   : {df_inf['timestamp'].min()}  -->  {df_inf['timestamp'].max()}")
print(f"   Forecast Window: {df_inf['forecast_timestamp'].min()}  -->  {df_inf['forecast_timestamp'].max()}")

print("\nSample mapping (first 3 & last 2 hours):")
print(df_inf[["timestamp", "forecast_timestamp", "temperature_2m", "us_aqi"]].iloc[[0, 1, 2, -2, -1]])
