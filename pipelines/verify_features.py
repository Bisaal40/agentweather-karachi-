import os
import matplotlib.pyplot as plt
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
in_path = os.path.join(ROOT_DIR, "data", "karachi_rolling_features.csv")
plot_path = os.path.join(ROOT_DIR, "data", "feature_check_plots.png")

print("=== Step 5: Verifying Engineered Features ===")

df = pd.read_csv(in_path)
df["timestamp"] = pd.to_datetime(df["timestamp"])

# 1. Shape & head check
print(f"\nDataset Shape: {df.shape}")
print("\n--- First 5 Rows (Sample Columns) ---")
sample_cols = [
    "timestamp",
    "temperature_2m",
    "temperature_2m_roll_mean_24h",
    "temperature_2m_roc_1h",
    "us_aqi",
    "us_aqi_roll_mean_24h",
    "wind_dir_sin",
    "wind_dir_cos",
]
print(df[sample_cols].head())

# 2. Missing values check
total_na = df.isna().sum().sum()
print(f"\n--- Total Missing Values Across All {df.shape[1]} Columns: {total_na} ---")
if total_na > 0:
    print(df.isna().sum()[df.isna().sum() > 0])

# 3. Plot last 7 days (168 hours) of Temperature & AQI vs 24h Rolling Average
recent = df.tail(168)

fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

# Plot 1: Temperature vs 24h Rolling Mean
axes[0].plot(recent["timestamp"], recent["temperature_2m"], label="Hourly Temp (°C)", alpha=0.6)
axes[0].plot(
    recent["timestamp"],
    recent["temperature_2m_roll_mean_24h"],
    label="24h Rolling Average (°C)",
    linewidth=2,
    color="crimson",
)
axes[0].set_title("Karachi Temperature vs 24h Rolling Average (Last 7 Days)")
axes[0].set_ylabel("Temperature (°C)")
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# Plot 2: US AQI vs 24h Rolling Mean
axes[1].plot(recent["timestamp"], recent["us_aqi"], label="Hourly US AQI", alpha=0.6, color="teal")
axes[1].plot(
    recent["timestamp"],
    recent["us_aqi_roll_mean_24h"],
    label="24h Rolling Average (AQI)",
    linewidth=2,
    color="darkorange",
)
axes[1].set_title("Karachi US AQI vs 24h Rolling Average (Last 7 Days)")
axes[1].set_ylabel("US AQI")
axes[1].set_xlabel("Timestamp (Asia/Karachi)")
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(plot_path, dpi=150)
print(f"\nSuccess! Verification plots saved to: {plot_path}")
