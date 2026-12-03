import os
import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(ROOT_DIR, "data", "karachi_historical_6m.csv")
PROCESSED_DIR = os.path.join(ROOT_DIR, "data", "processed")
OUT_PATH = os.path.join(PROCESSED_DIR, "karachi_features_clean.csv")


def clean_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize timestamps to Asia/Karachi, deduplicate, sort, and build a continuous 1h grid."""
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    if df["timestamp"].dt.tz is None:
        df["timestamp"] = df["timestamp"].dt.tz_localize("Asia/Karachi")
    else:
        df["timestamp"] = df["timestamp"].dt.tz_convert("Asia/Karachi")

    df = df.drop_duplicates(subset=["timestamp"], keep="first")
    df = df.sort_values("timestamp").reset_index(drop=True)

    full_range = pd.date_range(
        start=df["timestamp"].min(),
        end=df["timestamp"].max(),
        freq="1h",
        tz="Asia/Karachi",
    )
    df = df.set_index("timestamp").reindex(full_range).reset_index()
    df.rename(columns={"index": "timestamp"}, inplace=True)
    return df


def impute_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Impute short gaps via time-based interpolation (<=3h), sin/cos for wind angle, and 0.0 for rain."""
    df = df.copy().set_index("timestamp")

    continuous_cols = [
        "temperature_2m",
        "relative_humidity_2m",
        "wind_speed_10m",
        "us_aqi",
        "pm2_5",
        "pm10",
        "uv_index",
    ]
    df[continuous_cols] = df[continuous_cols].interpolate(method="time", limit=3).ffill().bfill()

    if df["wind_direction_10m"].isna().any():
        rad = np.deg2rad(df["wind_direction_10m"])
        sin_w = pd.Series(np.sin(rad), index=df.index).interpolate(method="time", limit=3).ffill().bfill()
        cos_w = pd.Series(np.cos(rad), index=df.index).interpolate(method="time", limit=3).ffill().bfill()
        df["wind_direction_10m"] = (np.rad2deg(np.arctan2(sin_w, cos_w)) + 360) % 360

    precip_cols = ["precipitation", "precipitation_probability"]
    df[precip_cols] = df[precip_cols].fillna(0.0)

    return df.reset_index()


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create time, cyclical wind, past-only rolling averages (3h, 6h, 24h), and 1h rate-of-change features."""
    df = df.copy().sort_values("timestamp").reset_index(drop=True)

    # 1. Time features
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek
    df["month"] = df["timestamp"].dt.month
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

    # 2. Cyclical wind direction features
    wind_rad = np.deg2rad(df["wind_direction_10m"])
    df["wind_dir_sin"] = np.sin(wind_rad)
    df["wind_dir_cos"] = np.cos(wind_rad)

    # 3. Past-only rolling averages and 1-hour rate of change (zero future leakage)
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
    for col in metrics:
        for w in (3, 6, 24):
            df[f"{col}_roll_mean_{w}h"] = df[col].rolling(window=w, min_periods=w).mean()
        df[f"{col}_roc_1h"] = df[col].diff(1)

    # Drop initial 23 warm-up rows with incomplete 24h windows
    df = df.dropna().reset_index(drop=True)
    return df


def run_feature_pipeline(raw_path: str = RAW_PATH, out_path: str = OUT_PATH) -> pd.DataFrame:
    print("=== Running Unified Feature Pipeline ===")
    raw_df = pd.read_csv(raw_path)
    print(f"1. Loaded raw data: {raw_df.shape}")

    clean_df = clean_timestamps(raw_df)
    print(f"2. Standardized timestamps (Asia/Karachi, 1h grid): {clean_df.shape}")

    imputed_df = impute_missing(clean_df)
    print(f"3. Imputed missing values (remaining NaNs: {imputed_df.isna().sum().sum()})")

    featured_df = add_features(imputed_df)
    print(f"4. Engineered time, wind, rolling & rate-of-change features: {featured_df.shape}")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    featured_df.to_csv(out_path, index=False)
    print(f"5. Saved processed dataset to: {out_path}")
    return featured_df


if __name__ == "__main__":
    run_feature_pipeline()
