import os
import hopsworks
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAIN_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_training_ready.csv")

HOPSWORKS_API_KEY = os.getenv("HOPSWORKS_API_KEY")

print("=== Day 4 Step 4: Creating Feature Group in Hopsworks ===")

# 1. Load training-ready dataset
df = pd.read_csv(TRAIN_PATH)

# 2. Enforce lowercase column names (required by Hopsworks)
df.columns = [col.lower() for col in df.columns]

# 3. Ensure timestamp is proper UTC datetime for event_time & primary_key
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

print(f"1. Loaded dataset: {df.shape} | All columns lowercase: {all(c == c.lower() for c in df.columns)}")

# 4. Login to Hopsworks and get Feature Store
project = hopsworks.login(api_key_value=HOPSWORKS_API_KEY)
fs = project.get_feature_store()
print(f"2. Connected to Feature Store: {fs.name}")

# 5. Get or create Feature Group 'karachi_weather_features' (version 1)
fg = fs.get_or_create_feature_group(
    name="karachi_weather_features",
    version=1,
    description="Hourly Karachi weather, air quality, engineered features, and +24h targets",
    primary_key=["timestamp"],
    event_time="timestamp",
    online_enabled=True,
    time_travel_format="HUDI",
)

# 6. Insert data into Hopsworks Feature Group
print("3. Uploading rows to Hopsworks (this may take 30-60 seconds)...")
fg.insert(df, wait=True)

print("\nSuccess! Feature Group 'karachi_weather_features' (v1) created and populated in Hopsworks.")
