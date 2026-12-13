import os
import sys
import hopsworks
import pandas as pd
import requests
from dotenv import load_dotenv
import csv


load_dotenv()
os.makedirs("app/data", exist_ok=True)
LOG = "app/data/agent_call_log.csv"
if not os.path.exists(LOG):
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["time", "prompt", "response", "latency_s", "status", "error"])

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from agents.graph import weather_agent_app
from pipelines.feature_pipeline import add_features, clean_timestamps, impute_missing

INFERENCE_OUT_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_inference_latest.csv")

LAT = 24.8607
LON = 67.0011

def fetch_recent_karachi_data(past_days: int = 5) -> pd.DataFrame:
    """Fetch the most recent hourly weather & air quality data for Karachi from Open-Meteo (+ live AQICN check)."""
    print(f"1. Fetching recent {past_days} days of hourly Karachi weather & air quality data...")
    weather_url = "https://api.open-meteo.com/v1/forecast"
    weather_params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,precipitation_probability,wind_speed_10m,wind_direction_10m,uv_index",
        "timezone": "Asia/Karachi",
        "past_days": past_days,
        "forecast_days": 1,
    }
    w_resp = requests.get(weather_url, params=weather_params, timeout=30)
    w_resp.raise_for_status()
    w_hourly = w_resp.json()["hourly"]
    df_weather = pd.DataFrame(w_hourly).rename(columns={"time": "timestamp"})
    aqi_url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    aqi_params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": "us_aqi,pm2_5,pm10",
        "timezone": "Asia/Karachi",
        "past_days": past_days,
        "forecast_days": 1,
    }
    a_resp = requests.get(aqi_url, params=aqi_params, timeout=30)
    a_resp.raise_for_status()
    a_hourly = a_resp.json()["hourly"]
    df_aqi = pd.DataFrame(a_hourly).rename(columns={"time": "timestamp"})
    df_merged = pd.merge(df_weather, df_aqi, on="timestamp", how="inner")
    df_merged["timestamp"] = pd.to_datetime(df_merged["timestamp"]).dt.tz_localize("Asia/Karachi")
    now_karachi = pd.Timestamp.now(tz="Asia/Karachi").floor("h")
    df_merged = df_merged[df_merged["timestamp"] <= now_karachi].sort_values("timestamp").reset_index(drop=True)
    aqicn_token = os.getenv("AQICN_TOKEN")
    if aqicn_token:
        try:
            aq_url = "https://api.waqi.info/feed/karachi/?token=" + aqicn_token
            aq_resp = requests.get(aq_url, timeout=10)
            aq_json = aq_resp.json()
            if aq_json.get("status") == "ok":
                live_aqi = aq_json["data"].get("aqi")
                print(f"   Live AQICN Karachi reading verified: {live_aqi}")
        except Exception as e:
            print(f"   AQICN live check skipped ({e})")
    print(f"   Fetched {len(df_merged)} completed hourly rows up to {df_merged['timestamp'].max()}.")
    return df_merged

def build_and_sync_features(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean timestamps, impute missing values, engineer 48 features, save latest 24 inference rows, and sync to Hopsworks."""
    print("2. Cleaning timestamps, imputing missing values, and engineering features...")
    clean_df = clean_timestamps(raw_df)
    imputed_df = impute_missing(clean_df)
    featured_df = add_features(imputed_df)
    latest_24 = featured_df.tail(24).reset_index(drop=True)
    os.makedirs(os.path.dirname(INFERENCE_OUT_PATH), exist_ok=True)
    latest_24.to_csv(INFERENCE_OUT_PATH, index=False)
    print(f"   Saved latest 24 inference rows ({latest_24['timestamp'].min()} -> {latest_24['timestamp'].max()}) to {INFERENCE_OUT_PATH}")
    hopsworks_key = os.getenv("HOPSWORKS_API_KEY")
    if hopsworks_key and len(featured_df) > 24:
        try:
            df_hw = featured_df.copy()
            df_hw.columns = [c.lower() for c in df_hw.columns]
            df_hw["precipitation_probability"] = df_hw["precipitation_probability"].astype("float64")
            for int_col in ["hour", "day_of_week", "month"]:
                df_hw[int_col] = df_hw[int_col].astype("int64")

            df_hw["timestamp"] = pd.to_datetime(df_hw["timestamp"], utc=True)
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
            for t_col, s_col in target_mapping.items():
                df_hw[t_col] = df_hw[s_col].shift(-24)
            df_hw_ready = df_hw.dropna(subset=list(target_mapping.keys())).reset_index(drop=True)
            if not df_hw_ready.empty:
                project = hopsworks.login(api_key_value=hopsworks_key)
                fs = project.get_feature_store()
                fg = fs.get_feature_group(name="karachi_weather_features", version=1)
                fg.insert(df_hw_ready, wait=False)
                print(f"   Synced {len(df_hw_ready)} completed rows to Hopsworks Feature Store.")
        except Exception as e:
            print(f"   Hopsworks sync warning (continuing with local inference): {e}")
    return latest_24

def run_hourly_pipeline():
    print("=== Running Unified Hourly Karachi Pipeline (pipelines/run_hourly.py) ===\n")
    raw_df = fetch_recent_karachi_data(past_days=5)
    build_and_sync_features(raw_df)
    print("\n3. Invoking LangGraph Agent (Forecast -> Alerts -> Groq News Report)...")
    final_state = weather_agent_app.invoke(
        {
            "features": [],
            "forecast": [],
            "alerts": [],
            "report": "",
            "report_source": "",
        }
    )
    print("\n=== Hourly Pipeline Completed Successfully! ===")
    print(f"Forecast rows generated : {len(final_state['forecast'])}")
    print(f"Active alerts triggered : {len(final_state['alerts'])}")
    print(f"Report source           : {final_state['report_source'].upper()}")

if __name__ == "__main__":
    run_hourly_pipeline()
