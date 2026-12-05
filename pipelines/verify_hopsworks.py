import os
import hopsworks
from dotenv import load_dotenv

load_dotenv()

HOPSWORKS_API_KEY = os.getenv("HOPSWORKS_API_KEY")

print("=== Day 4 Step 6: Reading Back from Hopsworks Feature Group ===")

project = hopsworks.login(api_key_value=HOPSWORKS_API_KEY)
fs = project.get_feature_store()

fg = fs.get_feature_group(name="karachi_weather_features", version=1)
df_read = fg.read()

print(f"\nRead-back Shape: {df_read.shape}")
print("\nFirst 5 Rows (Sorted by timestamp):")
df_read = df_read.sort_values("timestamp").reset_index(drop=True)
print(df_read[["timestamp", "temperature_2m", "target_temp", "us_aqi", "target_aqi", "target_wind_dir_sin"]].head())
