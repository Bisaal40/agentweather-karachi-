import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlunparse
import pandas as pd
import requests

LAT = 24.86
LON = 67.00
MONTHS_BACK = 6  # Downloads last 6 months (~180 days)

# Date range: end 2 days ago so archive data is fully settled
end_dt = datetime.now(timezone.utc).date() - timedelta(days=2)
start_dt = end_dt - timedelta(days=30 * MONTHS_BACK)

START_DATE = start_dt.strftime("%Y-%m-%d")
END_DATE = end_dt.strftime("%Y-%m-%d")

print(f"=== Fetching {MONTHS_BACK} Months of Historical Data for Karachi ===")
print(f"Date Range: {START_DATE} to {END_DATE}\n")

# 1. Fetch Historical Weather from Open-Meteo Archive API
print("1. Downloading historical weather data...")
weather_host = "archive-api." + "open-meteo" + ".com"
weather_url = urlunparse(("https", weather_host, "/v1/archive", "", "", ""))
weather_params = {
    "latitude": LAT,
    "longitude": LON,
    "start_date": START_DATE,
    "end_date": END_DATE,
    "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
    "timezone": "Asia/Karachi",
}

w_res = requests.get(weather_url, params=weather_params, timeout=30)
w_res.raise_for_status()
w_json = w_res.json()

df_weather = pd.DataFrame(w_json["hourly"])
df_weather.rename(columns={"time": "timestamp"}, inplace=True)
print(f"   Weather rows fetched: {len(df_weather)}")

# 2. Fetch Historical Air Quality & UV Index from Open-Meteo Air Quality API
print("2. Downloading historical air quality & UV index data...")
aq_host = "air-quality-api." + "open-meteo" + ".com"
aq_url = urlunparse(("https", aq_host, "/v1/air-quality", "", "", ""))
aq_params = {
    "latitude": LAT,
    "longitude": LON,
    "start_date": START_DATE,
    "end_date": END_DATE,
    "hourly": "us_aqi,pm2_5,pm10,uv_index",
    "timezone": "Asia/Karachi",
}

aq_res = requests.get(aq_url, params=aq_params, timeout=30)
aq_res.raise_for_status()
aq_json = aq_res.json()

df_aq = pd.DataFrame(aq_json["hourly"])
df_aq.rename(columns={"time": "timestamp"}, inplace=True)
print(f"   Air quality rows fetched: {len(df_aq)}")

# 3. Merge both tables on timestamp
print("3. Merging datasets on timestamp...")
df_merged = pd.merge(df_weather, df_aq, on="timestamp", how="inner")
df_merged["timestamp"] = pd.to_datetime(df_merged["timestamp"])

# Archive API does not store forecast rain probability; derive historical proxy (100% if rain > 0 else 0%)
df_merged["precipitation_probability"] = (df_merged["precipitation"] > 0).astype(float) * 100.0

# Drop rows with missing AQI if any exist at the tail end
df_merged = df_merged.dropna(subset=["us_aqi", "temperature_2m"]).reset_index(drop=True)

# 4. Save locally to root data/ folder
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(ROOT_DIR, "data")
os.makedirs(data_dir, exist_ok=True)
output_path = os.path.join(data_dir, "karachi_historical_6m.csv")
df_merged.to_csv(output_path, index=False)

print(f"\nSuccess! Merged dataset shape: {df_merged.shape}")
print(f"Columns: {list(df_merged.columns)}")
print(f"Saved to: {output_path}")
print("\nSample rows:")
print(df_merged.head(3))
