# Issues and Fixes Log

## Day 1: API Testing (`test_apis.py`)

### Issue 1: `NameResolutionError` / URL Subdomains & Paths Stripped
* **Error Message:** `Failed to resolve 'openweathermap.org24.86...'` and `'waqi.info:24.86;67.0' is not a valid host or port`
* **Cause:** Copy-pasting raw URLs stripped subdomains (`api.`) and endpoint paths (`/data/2.5/weather`, `/v1/forecast`), leaving broken hostnames.
* **Fix:** Constructed URLs safely using `urllib.parse.urlunparse()`, string concatenation for hostnames (`"api." + "open-meteo" + ".com"`), and passed query parameters via `requests.get(url, params=...)`.

## Day 2: Data Sourcing, Hopsworks Connection & Sanity Check

### Issue 1: Relative `data/` Folder Path Bug (`pipelines/data/`)
* **Problem:** Running `fetch_historical_data.py` from inside the `pipelines/` directory created a nested `pipelines/data/` folder instead of saving to the top-level `data/` folder ignored by `.gitignore`.
* **Fix:** Anchored file paths to the repository root using `os.path.dirname(os.path.dirname(os.path.abspath(__file__)))` so CSV outputs always save in `agentweather-karachi-/data/`.

### Issue 2: Missing Historical `precipitation_probability` in Open-Meteo Archive
* **Problem:** Open-Meteo's Historical Archive API (`/v1/archive`) does not store past forecast `precipitation_probability` or `uv_index`.
* **Fix:** Retrieved historical `uv_index` from the Open-Meteo Air Quality API (`/v1/air-quality`) and derived a binary baseline for historical `precipitation_probability` (`100.0` when `precipitation > 0`, `0.0` otherwise).

### Sanity Check Results (`df.describe()` & `df.isna().sum()`)
* **Dataset Shape:** `4,344` hourly rows × `11` columns (6 months for Karachi: `24.86°N, 67.00°E`).
* **Missing Values:** `0` missing values across all 11 columns.
* **Value Ranges:** Temperature `18.0°C – 37.2°C` (mean `28.66°C`), Humidity `10% – 99%`, Wind Speed `0.3 – 25.0 km/h`, `us_aqi` `30 – 250+`, UV Index `0.0 – 10.65`. All values are meteorologically valid.


## Day 3: Timestamp Standardization & Missing Value Imputation

### Imputation Strategy
* **Continuous Variables (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`, `us_aqi`, `pm2_5`, `pm10`, `uv_index`):** Applied time-based linear interpolation for short gaps up to **3 hours** (`limit=3`), followed by forward-fill (`ffill`) and back-fill (`bfill`) for any longer remaining gaps.
* **Wind Direction (`wind_direction_10m`):** Converted degrees (`0°–360°`) into unit-circle `sin` and `cos` components before interpolating, then converted back via `arctan2` to prevent wrap-around errors between `359°` and `1°`.
* **Precipitation & Rain Probability (`precipitation`, `precipitation_probability`):** Filled missing slots with `0.0` so artificial rainfall spikes are not introduced.
* **Missing Values Count:** `0` missing values before imputation across all 4,344 continuous hourly rows; `0` missing values after imputation.

### Unified Feature Pipeline (`pipelines/feature_pipeline.py`)
* Consolidated `clean_timestamps()`, `impute_missing()`, and `add_features()` into a single modular script (`pipelines/feature_pipeline.py`) ready for hourly GitHub Actions automation.
* Added cyclical time features (`hour`, `day_of_week`, `month`, `is_weekend`), cyclical wind direction (`wind_dir_sin`, `wind_dir_cos`), past-only rolling means (`3h`, `6h`, `24h`), and 1-hour rate-of-change (`diff(1)`), dropping the first 23 warm-up rows (`4,321 rows × 49 columns`) and saving to `data/processed/karachi_features_clean.csv`.

## Day 4: Target Engineering & Hopsworks Feature Store

### Target Variables (`pipelines/build_targets.py`)
* Verified 0 hourly timestamp gaps across 4,321 rows before applying `shift(-24)` so every target maps strictly +24 hours ahead.
* Created 9 targets: `target_aqi`, `target_temp`, `target_precip_mm`, `target_rain_prob`, `target_humidity`, `target_uv_index`, `target_wind_speed`, plus cyclical wind targets `target_wind_dir_sin` and `target_wind_dir_cos`.
* Separated the last 24 rows (whose +24h targets are `NaN`) into `data/processed/karachi_inference_latest.csv` for forecasting, leaving `4,297` complete training rows.

### Hopsworks Feature Store Issues & Fixes (`pipelines/upload_to_hopsworks.py`)
* **Issue 1 (`FeatureStoreException: Cannot use time_travel_format='DELTA'`):** Hopsworks v5 defaults to Delta format, which requires the `deltalake` package. Fixed by passing `time_travel_format="HUDI"` in `fs.get_or_create_feature_group()`.
* **Issue 2 (`ModuleNotFoundError: Confluent Kafka package not found`):** `fg.insert()` requires Kafka client dependencies to stream rows into the online/offline feature store. Fixed by installing `confluent-kafka` and adding it to `requirements.txt`.
* **Verification & Backfill (`pipelines/verify_hopsworks.py`, `pipelines/backfill.py`):** Verified `fg.read()` returns `(4297, 58)` matching the uploaded dataset, and consolidated the full backfill flow into `pipelines/backfill.py`.

## Day 5: Exploratory Data Analysis (`notebooks/01_eda.ipynb`)

### Key Findings & Data Quality Verification
* **Dataset Coverage:** Verified `4,297` hourly rows × `58` columns spanning `179.00 days` (`2026-06-03` to `2026-11-29`) loaded directly from Hopsworks Feature Group `karachi_weather_features` (`v1`), with `0.00%` missing values across all columns.
* **Diurnal & Timezone Sanity Check (`Asia/Karachi`):** Hourly averages confirmed physically accurate cycles for Karachi—**Peak UV at `12:00` PKT (`6.64`)**, **Peak Temperature at `13:00` PKT (`31.83°C`)**, and **Peak Humidity at `04:00` PKT (`82.45%`)**—proving zero timezone shift errors.
* **Seasonal & Wind Patterns:** Prevailing south-westerly Arabian Sea breezes (`220°–270°`) keep summer/monsoon humidity high (`70%–95%`), shifting in October–November toward drier north-easterly winds (`0°–90°`) with higher particulate/AQI spikes.
* **Outliers & Zero-Inflation Modeling Caveat:**
  * Upper-tail spikes in `us_aqi` and `precipitation` represent genuine post-monsoon pollution episodes and monsoon rainfall rather than sensor glitches, so all outliers were retained.
  * **Rain Zero-Inflation (~88.9% zeros):** Roughly `88.9%` of hours have `0.0 mm` precipitation (`11.1%` rainy hours). Standard regression models risk predicting all zeros while still scoring low overall MAE, so Day 6+ model evaluation must explicitly track error on non-zero rainy hours as well as overall metrics.
* **Saved Figures:** Exported 10 publication-ready charts to `figures/` (`01_aqi_trend_dist.png` through `10_aqi_categories_and_rain_zeros.png`) for the Streamlit dashboard and final report.


## Day 6: Time-Based Split, Evaluation Framework & Ridge Baseline (`notebooks/02_modeling.ipynb`)

### Chronological Train / Validation Split (Zero Shuffling)
* **Train Set (80%):** `3,437` rows (`~143.2 days`, `2026-06-03 18:00:00+00:00` to `2026-10-24 22:00:00+00:00`).
* **Validation Set (20%):** `860` rows (`~35.8 days / ~5.1 weeks`, `2026-10-24 23:00:00+00:00` to `2026-11-29 18:00:00+00:00`).
* Verified zero temporal overlap between splits and fit `StandardScaler` strictly on `X_train` only.

### Baseline & Ridge Model Findings (`reports/model_results.csv`)
* **Reusable Evaluation Module (`models/evaluate.py`):** Created `evaluate_predictions()` and `evaluate_model()` returning `RMSE`, `MAE`, and `R²` across all 9 `+24h` targets.
* **Ridge vs. Naive Persistence:**
  * Ridge outperformed Naive Persistence on `target_aqi` (`RMSE: 12.3860` vs. `15.6037`) and `target_precip_mm` (`RMSE: 0.0633` vs. `0.0741`), confirming valid feature-to-target alignment without data leakage.
  * Ridge had higher error than persistence on non-linear diurnal targets (`target_uv_index` `0.3798` vs. `0.1386`, `target_temp` `1.3033` vs. `1.2080`) and seasonal rain probability (`31.1228` vs. `11.8125`) because linear regression extrapolates summer monsoon slopes into drier late-autumn validation weeks. Tree-based models (Random Forest) and time-series models (SARIMAX/Prophet) in Day 7 will address these non-linearities.
* **Saved Artifacts:** Saved `reports/model_results.csv`, `standard_scaler.joblib`, `feature_cols.joblib`, and 9 `ridge_*.joblib` models in `models/saved/`.




## Day 7: Random Forest, Feature Importance & SARIMAX Modeling (`notebooks/02_modeling.ipynb`)

### Model Comparison & Why Certain Models Trail Baseline on Specific Metrics
* **US AQI (`target_aqi`):** **Ridge (`RMSE: 12.3860`)** clearly beats Naive Persistence (`15.6037`), SARIMAX (`16.4694`), and Random Forest (`16.7840`). Multi-feature linear combinations of `pm2_5_roll_mean_24h`, `pm2_5`, `relative_humidity_2m_roll_mean_24h`, and `wind_speed_10m` generalize best across the autumn AQI rise.
* **Temperature (`target_temp`):** **SARIMAX (`RMSE: 1.2433°C`)** beats Ridge (`1.3033°C`) and Random Forest (`1.9892°C`) by explicitly modeling the 24-hour seasonal diurnal cycle. Decision trees trail on validation temperature because tree leaves cannot extrapolate below the warmer summer/monsoon training range (`June–Oct`) into cooler late-November nights (`18°C`).
* **Precipitation (`target_precip_mm` & `target_rain_prob`):** **Random Forest (`RMSE: 0.0549 mm`)** achieves the lowest rainfall error, whereas `target_rain_prob` is heavily zero-inflated (~88.9% dry hours, with almost zero rain in the November validation window), causing models trained on summer monsoon rain to slightly over-predict rain probability compared to persistence.
* **Humidity & Wind (`target_humidity`, `target_wind_speed`, `target_wind_dir_*`):** Karachi's abrupt seasonal shift from humid south-westerly monsoon sea breezes (`70%–95%` humidity) in training to dry north-easterly inland winds (`10%–40%` humidity) in validation creates distribution shift, making 24-hour persistence difficult to beat without multi-year seasonal training data.

### Bug Caught & Fixed in SARIMAX Evaluation
* **Issue (`dynamic=t + 1` Leakage):** Passing global index `t + 1` to `get_prediction(start=t + 1, end=t + 24, dynamic=...)` in `statsmodels` treated `dynamic` as a relative offset, peeking at actual validation rows up to `t + 23` and producing unrealistically low RMSE (`0.3171°C`).
* **Fix:** Changed to `dynamic=0` so all 24 forecast steps run strictly out-of-sample from timestamp `t`, yielding true `+24h` validation RMSE (`1.2433°C`).

### Saved Artifacts
* Exported `figures/12_rf_feature_importance.png`, updated `reports/model_results.csv` with all 4 models, and saved 9 `rf_*.joblib` and 3 `sarimax_*.joblib` models in `models/saved/`.

## Day 8: PyTorch LSTM, Best Model Selection (`best_models.json`) & SHAP Explainability

### Multi-Output LSTM (`notebooks/02_modeling.ipynb`)
* Built sliding-window 3D sequences (`samples × 24 hours × 48 features`) in strict chronological order (`shuffle=False`), fitting `StandardScaler` on both `X_train` and `y_train` strictly on the training split to prevent leakage.
* Trained a compact 2-layer PyTorch `WeatherLSTM` (`64` hidden units + Linear layer outputting all 9 targets simultaneously) with `Adam` (`lr=1e-3`), `MSELoss`, and early stopping on validation loss (`patience=7`), then inverse-transformed predictions back to physical units.
* **Observation:** On ~3,400 hourly rows with a strong autumn seasonal shift, linear (`Ridge`) and statistical (`SARIMAX`) models outperformed the deep neural network on several targets—a well-known small-sample tabular/time-series behavior documented in `reports/model_results.csv`.

### Per-Metric Best Model Selection (`models/saved/best_models.json`)
* Programmatically selected the lowest-RMSE trained model for each target that beat `Naive_Persistence` (falling back to `Naive_Persistence` where seasonal distribution shift made baseline strongest) and saved the mapping to `models/saved/best_models.json`.

### SHAP Explainability (`figures/13_*.png` – `16_*.png`)
* Ran `shap.TreeExplainer` on a 300-row validation sample of the Random Forest models and exported Beeswarm and Bar summary plots for both Temperature (+24h) and US AQI (+24h) to `figures/` for the Streamlit dashboard.

## Day 9: +24h Inference Pipeline, Forecast Ledger & LangGraph Agent (`pipelines/forecast.py`, `agents/`)

### Forecast Generation & Cumulative Ledger (`pipelines/forecast.py`)
* Built `generate_24h_forecast()` to read `models/saved/best_models.json`, dynamically load each target's winning model (`Ridge`, `random_forest`, `sarimax`, `lstm`, or `Naive_Persistence`), predict `+24h` ahead on the latest 24 inference rows (`karachi_inference_latest.csv`), enforce physical bounds (`rain_probability` clipped to `0–100%`, `precipitation_mm >= 0`), and reconstruct `0°–360°` wind direction via `np.arctan2(sin, cos)`.
* Implemented `append_to_forecast_ledger()` to append every forecast run (`created_at, target_time, metric, value`) to `data/forecast_ledger.csv` without overwriting previous history.

### Deterministic Alert Engine & LangGraph Orchestration (`agents/alert.py`, `agents/graph.py`)
* Centralized all warning thresholds in `ALERT_THRESHOLDS` (`aqi_sensitive: 101`, `aqi_unhealthy: 151`, `uv_high: 8.0`, `temp_heat: 40.0`, `rain_prob_high: 60.0`, `precip_mm_heavy: 5.0`, `wind_speed_high: 35.0`) with deterministic `if/else` rules generating 3 tailored advisories (`general_public`, `sensitive_groups`, `outdoor_workers`).
* Connected `forecast_node` and `alert_node` inside a compiled LangGraph `StateGraph` (`START -> forecast_node -> alert_node -> END`) and verified realistic Karachi late-autumn/December temperatures (`~18°C–30°C`) and daytime UV peaks.

## Day 11: Groq News Briefing Agent, Fallback Template, Call Logging & Dashboard Polish

### Groq Model Deprecation & Reasoning Token Fix (`agents/report_agent.py`)
* **Issue 1 (`NotFoundError: model_not_found`):** Both `llama-3.1-8b-instant` and `llama-3.3-70b-versatile` returned `404` on the Groq free tier. Switched `DEFAULT_GROQ_MODEL` to **`openai/gpt-oss-20b`**.
* **Issue 2 (Empty Content on Reasoning Model):** `openai/gpt-oss-20b` exhausted `max_tokens=600` on internal reasoning tokens, leaving `message.content` empty. Fixed by setting `reasoning_effort="low"` and `max_tokens=2000`.
* **Fallback & Call Logging:** Wrapped the Groq API call in a `15s` timeout `try/except` block with a deterministic f-string fallback template (`build_fallback_report()`), logging every call (`time`, `prompt`, `response`, `latency`, `status`, `error`) to `data/agent_call_log.csv` and verified both `success` and `401 AuthenticationError` failure rows.


## Day 12: Automated Hourly GitHub Actions Pipeline (`.github/workflows/hourly.yml`, `pipelines/run_hourly.py`)

### Unified Hourly Execution & Cloud Runner Fixes
* **Unified Script (`pipelines/run_hourly.py`):** Combined live Open-Meteo weather/AQI ingestion (`past_days=5`), AQICN live station verification, Day 3 feature engineering, Hopsworks Feature Store sync, and LangGraph agent execution (`forecast_node -> alert_node -> report_node`) into a single command.
* **Issue 1 (`ModuleNotFoundError: No module named 'torch'` in GitHub Actions):** Added `torch` to the workflow dependency install step and made `pipelines/forecast.py` lazy-import `torch` and pad the initial 23-hour LSTM sequence window from inference rows when `/data/processed/karachi_training_ready.csv` is absent on the cloud runner.
* **Issue 2 (Cloud-Safe SARIMAX Fallback):** Added a fallback to `ridge_{target_col}.joblib` in `pipelines/forecast.py` when the 428 MB local SARIMAX `.joblib` files are excluded from Git.
* **Automated Dashboard Sync (`permissions: contents: write`):** Configured `.github/workflows/hourly.yml` (`cron: '0 * * * *'` + `workflow_dispatch`) to automatically commit and push updated `app/data/` snapshots (`latest_forecast.csv`, `latest_alerts.json`, `latest_report.txt`, `latest_report.json`, `agent_call_log.csv`, and `forecast_ledger.csv`) so Streamlit Community Cloud stays updated automatically. Note: GitHub Actions `schedule` triggers can run 10–30 minutes after the top of the hour depending on runner load, which is normal behavior. Daily retraining (`train.yml`) is deferred to Phase 2.
