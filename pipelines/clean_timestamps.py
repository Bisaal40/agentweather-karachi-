import os
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw_path = os.path.join(ROOT_DIR, "data", "karachi_historical_6m.csv")
out_path = os.path.join(ROOT_DIR, "data", "karachi_cleaned_timestamps.csv")

print("=== Step 1: Cleaning & Standardizing Timestamps ===")

# 1. Raw data load karo
df = pd.read_csv(raw_path)
initial_rows = len(df)
print(f"Initial rows loaded: {initial_rows}")

# 2. Timestamp ko datetime mein badlo aur Asia/Karachi timezone mein rakho
df["timestamp"] = pd.to_datetime(df["timestamp"])
if df["timestamp"].dt.tz is None:
    df["timestamp"] = df["timestamp"].dt.tz_localize("Asia/Karachi")
else:
    df["timestamp"] = df["timestamp"].dt.tz_convert("Asia/Karachi")

# 3. Duplicate timestamps hatao aur time ke hisaab se sort karo
duplicates_count = df.duplicated(subset=["timestamp"]).sum()
df = df.drop_duplicates(subset=["timestamp"], keep="first")
df = df.sort_values("timestamp").reset_index(drop=True)
print(f"Duplicate timestamps removed: {duplicates_count}")

# 4. Complete hourly range banao taake koi bhi missing ghanta NaN ke saath aa jaye
full_range = pd.date_range(
    start=df["timestamp"].min(),
    end=df["timestamp"].max(),
    freq="1h",
    tz="Asia/Karachi",
)

df = df.set_index("timestamp").reindex(full_range).reset_index()
df.rename(columns={"index": "timestamp"}, inplace=True)

missing_hours_inserted = len(df) - (initial_rows - duplicates_count)
print(f"Missing hourly rows inserted (with NaN): {missing_hours_inserted}")
print(f"Final continuous hourly rows: {len(df)}")
print(f"Timezone: {df['timestamp'].dt.tz}")

# 5. Save cleaned timestamp dataset
df.to_csv(out_path, index=False)
print(f"Saved to: {out_path}")
