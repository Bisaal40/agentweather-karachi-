import json
import os
from datetime import datetime, timezone
import joblib
import numpy as np
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVED_MODELS_DIR = os.path.join(ROOT_DIR, "models", "saved")
INFERENCE_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_inference_latest.csv")
TRAIN_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_training_ready.csv")
FORECAST_OUT_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_forecast_24h.csv")
LEDGER_OUT_PATH = os.path.join(ROOT_DIR, "data", "forecast_ledger.csv")

TARGET_COLS = [
    "target_aqi",
    "target_temp",
    "target_precip_mm",
    "target_rain_prob",
    "target_humidity",
    "target_uv_index",
    "target_wind_speed",
    "target_wind_dir_sin",
    "target_wind_dir_cos",
]

PERSISTENCE_SOURCE_MAP = {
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

CLEAN_METRIC_NAMES = {
    "target_aqi": "aqi",
    "target_temp": "temperature",
    "target_precip_mm": "precipitation_mm",
    "target_rain_prob": "rain_probability",
    "target_humidity": "humidity",
    "target_uv_index": "uv_index",
    "target_wind_speed": "wind_speed",
}

def append_to_forecast_ledger(forecast_df: pd.DataFrame, ledger_path: str = LEDGER_OUT_PATH) -> pd.DataFrame:
    """Append forecast rows with columns (created_at, target_time, metric, value) without overwriting."""
    created_at_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00")
    ledger_batch = pd.DataFrame(
        {
            "created_at": created_at_str,
            "target_time": forecast_df["timestamp"].astype(str),
            "metric": forecast_df["metric"],
            "value": forecast_df["forecast"],
        }
    )
    os.makedirs(os.path.dirname(ledger_path), exist_ok=True)
    file_exists = os.path.exists(ledger_path) and os.path.getsize(ledger_path) > 0
    ledger_batch.to_csv(ledger_path, mode="a", header=not file_exists, index=False)
    full_ledger = pd.read_csv(ledger_path)
    print(f"Appended {len(ledger_batch)} rows to Forecast Ledger -> {ledger_path}")
    print(f"Total cumulative rows in forecast_ledger.csv: {len(full_ledger)}")
    return full_ledger

def generate_24h_forecast() -> pd.DataFrame:
    print("=== Day 9 Steps 2 & 3: Generating +24h Karachi Forecast & Appending to Ledger ===")
    with open(os.path.join(SAVED_MODELS_DIR, "best_models.json"), "r", encoding="utf-8") as f:
        best_models = json.load(f)

    feature_cols = joblib.load(os.path.join(SAVED_MODELS_DIR, "feature_cols.joblib"))
    scaler = joblib.load(os.path.join(SAVED_MODELS_DIR, "standard_scaler.joblib"))

    df_inf = pd.read_csv(INFERENCE_PATH)
    df_inf.columns = [c.lower() for c in df_inf.columns]
    df_inf["timestamp"] = pd.to_datetime(df_inf["timestamp"])
    df_inf = df_inf.sort_values("timestamp").reset_index(drop=True)

    X_inf = df_inf[feature_cols]
    X_inf_scaled = scaler.transform(X_inf)
    forecast_timestamps = df_inf["timestamp"] + pd.Timedelta(hours=24)

    # Lazy-import torch ONLY if any target actually uses 'lstm'
    lstm_preds_df = None
    if "lstm" in best_models.values():
        import torch
        import torch.nn as nn

        class WeatherLSTM(nn.Module):
            def __init__(self, input_size: int, hidden_size: int = 64, num_layers: int = 2, output_size: int = 9):
                super().__init__()
                self.lstm = nn.LSTM(input_size=input_size, hidden_size=hidden_size, num_layers=num_layers, batch_first=True, dropout=0.2)
                self.fc = nn.Linear(hidden_size, output_size)

            def forward(self, x):
                lstm_out, _ = self.lstm(x)
                return self.fc(lstm_out[:, -1, :])

        df_train = pd.read_csv(TRAIN_PATH)
        df_train.columns = [c.lower() for c in df_train.columns]
        df_combined = pd.concat([df_train.tail(23)[feature_cols], X_inf], ignore_index=True)
        lstm_x_scaler = joblib.load(os.path.join(SAVED_MODELS_DIR, "lstm_x_scaler.joblib"))
        lstm_y_scaler = joblib.load(os.path.join(SAVED_MODELS_DIR, "lstm_y_scaler.joblib"))
        combined_scaled = lstm_x_scaler.transform(df_combined)
        seqs = np.array([combined_scaled[i - 23 : i + 1] for i in range(23, len(combined_scaled))], dtype=np.float32)
        model_pt = WeatherLSTM(input_size=len(feature_cols), hidden_size=64, num_layers=2, output_size=len(TARGET_COLS))
        model_pt.load_state_dict(torch.load(os.path.join(SAVED_MODELS_DIR, "lstm_weather_model.pt"), map_location="cpu"))
        model_pt.eval()
        with torch.no_grad():
            preds_scaled = model_pt(torch.tensor(seqs)).numpy()
        lstm_preds_df = pd.DataFrame(lstm_y_scaler.inverse_transform(preds_scaled), columns=TARGET_COLS)

    wide_preds = pd.DataFrame({"timestamp": forecast_timestamps})

    for target_col in TARGET_COLS:
        chosen = best_models[target_col]

        if chosen == "Naive_Persistence":
            source_col = PERSISTENCE_SOURCE_MAP[target_col]
            wide_preds[target_col] = df_inf[source_col].values

        elif chosen == "Ridge":
            model = joblib.load(os.path.join(SAVED_MODELS_DIR, f"ridge_{target_col}.joblib"))
            wide_preds[target_col] = model.predict(X_inf_scaled)

        elif chosen == "random_forest":
            model = joblib.load(os.path.join(SAVED_MODELS_DIR, f"rf_{target_col}.joblib"))
            wide_preds[target_col] = model.predict(X_inf)

        elif chosen == "sarimax":
            sarimax_path = os.path.join(SAVED_MODELS_DIR, f"sarimax_{target_col}.joblib")
            if os.path.exists(sarimax_path) and os.path.exists(TRAIN_PATH):
                sarimax_res = joblib.load(sarimax_path)
                source_col = PERSISTENCE_SOURCE_MAP[target_col]
                df_train = pd.read_csv(TRAIN_PATH)
                df_train.columns = [c.lower() for c in df_train.columns]
                full_series = pd.concat([df_train[source_col], df_inf[source_col]], ignore_index=True).astype(float)
                applied_res = sarimax_res.apply(full_series)
                start_idx = len(df_train)
                fc = applied_res.get_prediction(start=start_idx, end=start_idx + 23, dynamic=0).predicted_mean
                wide_preds[target_col] = fc.values
            else:
                # Fallback to lightweight Ridge model on GitHub Actions runner where 428MB SARIMAX files are excluded
                ridge_fallback = joblib.load(os.path.join(SAVED_MODELS_DIR, f"ridge_{target_col}.joblib"))
                wide_preds[target_col] = ridge_fallback.predict(X_inf_scaled)

        elif chosen == "lstm":
            wide_preds[target_col] = lstm_preds_df[target_col].values

        else:
            raise ValueError(f"Unknown model '{chosen}' for {target_col}")

    wide_preds["target_aqi"] = wide_preds["target_aqi"].clip(lower=0)
    wide_preds["target_precip_mm"] = wide_preds["target_precip_mm"].clip(lower=0)
    wide_preds["target_rain_prob"] = wide_preds["target_rain_prob"].clip(0, 100)
    wide_preds["target_humidity"] = wide_preds["target_humidity"].clip(0, 100)
    wide_preds["target_uv_index"] = wide_preds["target_uv_index"].clip(lower=0)
    wide_preds["target_wind_speed"] = wide_preds["target_wind_speed"].clip(lower=0)

    wind_deg = (np.rad2deg(np.arctan2(wide_preds["target_wind_dir_sin"], wide_preds["target_wind_dir_cos"])) + 360) % 360
    wide_preds["wind_direction"] = wind_deg

    records = []
    for target_col, clean_name in CLEAN_METRIC_NAMES.items():
        for ts, val in zip(wide_preds["timestamp"], wide_preds[target_col]):
            records.append(
                {
                    "timestamp": ts,
                    "metric": clean_name,
                    "forecast": round(float(val), 2),
                    "model_used": best_models[target_col],
                }
            )

    wind_model_label = f"{best_models['target_wind_dir_sin']}/{best_models['target_wind_dir_cos']}"
    for ts, val in zip(wide_preds["timestamp"], wide_preds["wind_direction"]):
        records.append(
            {
                "timestamp": ts,
                "metric": "wind_direction",
                "forecast": round(float(val), 1),
                "model_used": wind_model_label,
            }
        )

    forecast_df = pd.DataFrame(records)
    forecast_df.to_csv(FORECAST_OUT_PATH, index=False)
    append_to_forecast_ledger(forecast_df)
    return forecast_df

if __name__ == "__main__":
    generate_24h_forecast()
