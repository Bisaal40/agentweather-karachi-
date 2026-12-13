# AgentWeather: Karachi — End-to-End 24-Hour Air Quality & Weather Forecasting with Agentic Alerts

* **Author:** Bisaal (`Bisaal40`)
* **Location:** Karachi, Pakistan (`24.8607°N, 67.0011°E`, Timezone: `Asia/Karachi`)
* **Live Dashboard:** `agentweather-karachi.streamlit.app`
* **GitHub Repository:** `https://github.com`

---

## 1. Project Purpose & System Architecture
Urban residents, asthma/cardiorespiratory patients, and outdoor workers in Karachi face rapid seasonal shifts between humid Arabian Sea monsoon winds and stagnant post-monsoon air pollution episodes. **AgentWeather: Karachi** solves this by combining:
1. **Automated Data & Feature Pipeline (`pipelines/`):** Ingests hourly weather and air quality data, engineers 48 time-series features, and synchronizes them to **Hopsworks Feature Store** (`karachi_weather_features` v1).
2. **Multi-Model Forecasting (`models/`, `notebooks/`):** Trains and evaluates 5 model families (`Naive Persistence`, `Ridge`, `Random Forest`, `SARIMAX`, and `PyTorch LSTM`) to predict **8 key metrics 24 hours ahead**.
3. **Agentic Decision & Briefing Layer (`agents/`):** Uses a **LangGraph** workflow (`forecast_node -> alert_node -> report_node`) to trigger deterministic health/weather advisories across 3 audience segments and generate a fact-grounded **Groq LLM** news report with automatic fallback logging.
4. **Live Web Dashboard & CI/CD (`app/`, `.github/workflows/`):** Serves a 4-tab **Streamlit** dashboard refreshed automatically every hour via **GitHub Actions**.

---

## 2. Data Sources & Missing Value Strategy
* **Historical & Live Weather API:** Open-Meteo Forecast & Historical API (`temperature_2m`, `relative_humidity_2m`, `precipitation`, `precipitation_probability`, `wind_speed_10m`, `wind_direction_10m`, `uv_index`).
* **Air Quality APIs:** Open-Meteo Air Quality API (`us_aqi`, `pm2_5`, `pm10`) paired with live station verification from **AQICN** (`waqi.info`).
* **Dataset Span:** `4,297` completed hourly rows (`June 2026 – November 2026`) stored in Hopsworks Feature Store, plus live hourly updates from December 2026 onward.
* **Missing Value & Outlier Strategy:**
  * Checked hourly continuity in `Asia/Karachi` (`UTC+5`) and applied bounded time-series forward/backward interpolation (`limit=3`) for short sensor gaps while preserving zero-inflated rainfall (`88.9%` dry hours).
  * Retained upper-tail spikes in `us_aqi` (`>150` in autumn) and `precipitation` (`July–September` monsoon showers) after verifying via box plots (`figures/09_outliers_boxplots.png`) that they represent genuine meteorological events rather than sensor faults.

---

## 3. Feature Engineering (`48` Model Features)
Engineered strictly using past and current observations up to timestamp `t` to predict targets at `t + 24h` without future leakage:
* **Calendar & Diurnal Features:** `hour`, `day_of_week`, `month`, `is_weekend`.
* **Cyclical Wind Encoding:** Converted circular `wind_direction_10m` (`0°–360°`) into `wind_dir_sin` and `wind_dir_cos` (and reconstructed `0°–360°` at inference via `np.arctan2`).
* **Lag Features:** `1h`, `3h`, `6h`, `12h`, and `24h` lags for core weather and pollutant signals.
* **Rolling Window Statistics:** `3h`, `6h`, `12h`, and `24h` rolling means and standard deviations (`pm2_5_roll_mean_24h`, `temperature_2m_roll_mean_24h`, `wind_speed_10m_roll_mean_24h`, `uv_index_roll_mean_24h`).

---

## 4. Exploratory Data Analysis (EDA) Key Findings
* **Seasonal Air Quality Shift (`figures/01_aqi_trend_dist.png`):** Karachi's US AQI remains Good-to-Moderate during breezy summer/monsoon months (`June–September`) and rises sharply into Unhealthy levels (`120–180+`) in October–November as wind speeds drop and inland winds trap particulates.
* **Diurnal Alignment (`figures/08_hourly_diurnal_patterns.png`):** Peak UV occurs at `12:00 PKT`, peak temperature at `13:00 PKT`, and peak humidity at `04:00 PKT`, confirming exact local timezone alignment.
* **Correlation Structure (`figures/11_correlation_heatmap.png`):** `us_aqi` correlates strongly with `pm2_5` and `pm10`, and negatively with `wind_speed_10m` and `relative_humidity_2m` (sea breezes disperse urban pollution).

---

## 5. Modeling & Final Evaluation Comparison
The dataset was split chronologically without shuffling into an **80% training set** (`3,437` rows, `2026-06-03` to `2026-10-24`) and a **20% validation set** (`860` rows, `2026-10-24` to `2026-11-29`), fitting all scalers strictly on the training split. Five model families—**Naive Persistence**, **Ridge**, **Random Forest**, **SARIMAX**, and **PyTorch LSTM**—were evaluated across all 9 `+24h` targets (`reports/model_results.csv`):

| Target Metric (`+24h`) | Naive Persistence (RMSE / MAE / R²) | Ridge (RMSE / MAE / R²) | Random Forest (RMSE / MAE / R²) | SARIMAX (RMSE / MAE / R²) | PyTorch LSTM (RMSE / MAE / R²) | Best Selected Model |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`target_aqi`** | 15.604 / 12.364 / 0.147 | **12.386 / 9.480 / 0.462** | 16.784 / 12.965 / 0.013 | 16.469 / 12.806 / 0.049 | 14.127 / 11.519 / 0.316 | **Ridge** |
| **`target_temp` (°C)** | **1.208 / 0.957 / 0.911** | 1.303 / 1.068 / 0.897 | 1.989 / 1.514 / 0.759 | 1.243 / 0.993 / 0.906 | 2.101 / 1.618 / 0.728 | **Naive Persistence** *(SARIMAX 2nd)* |
| **`target_precip_mm` (mm)** | 0.074 / 0.005 / -0.972 | 0.063 / 0.032 / -0.440 | 0.055 / 0.016 / -0.081 | — | **0.053 / 0.007 / 0.028** | **PyTorch LSTM** |
| **`target_rain_prob` (%)** | 11.812 / 1.395 / -0.514 | 31.123 / 25.374 / -9.510 | 18.143 / 13.930 / -2.572 | — | **10.673 / 4.909 / -0.203** | **PyTorch LSTM** |
| **`target_humidity` (%)** | **17.697 / 12.138 / 0.445** | 18.864 / 15.007 / 0.370 | 18.789 / 14.862 / 0.375 | 19.824 / 16.762 / 0.304 | 22.553 / 17.331 / 0.111 | **Naive Persistence** |
| **`target_uv_index`** | **0.139 / 0.052 / 0.995** | 0.380 / 0.231 / 0.964 | 0.467 / 0.232 / 0.945 | — | 0.737 / 0.408 / 0.862 | **Naive Persistence** |
| **`target_wind_speed` (km/h)** | 2.964 / 2.202 / -0.192 | 2.967 / 2.255 / -0.195 | 3.571 / 2.831 / -0.730 | — | **2.827 / 2.241 / -0.091** | **PyTorch LSTM** |
| **`target_wind_dir_sin`** | **0.527 / 0.345 / 0.354** | 0.745 / 0.556 / -0.290 | 0.645 / 0.484 / 0.032 | — | 0.750 / 0.537 / -0.300 | **Naive Persistence** |
| **`target_wind_dir_cos`** | **0.401 / 0.268 / 0.558** | 0.490 / 0.392 / 0.342 | 0.410 / 0.341 / 0.538 | — | 0.427 / 0.318 / 0.497 | **Naive Persistence** |

### Key Evaluation Takeaways
* **Where ML Beat Baseline:** **Ridge** cut `target_aqi` RMSE by `20.6%` (`12.386` vs. `15.604`, `R² = 0.462`) by linearly combining rolling PM2.5, humidity, and wind signals, while **PyTorch LSTM** achieved the lowest RMSE across `target_precip_mm` (`0.053 mm`), `target_rain_prob` (`10.673%`), and `target_wind_speed` (`2.827 km/h`) by learning 24-hour temporal sequence dynamics.
* **Why Persistence Remained Strong on Temperature, Humidity, UV & Wind Direction:** Karachi shifts sharply from warm, humid south-westerly monsoon sea breezes in training (`June–Oct`) to cooler, drier north-easterly autumn winds in validation (`late Oct–Nov`). Decision trees cannot extrapolate below summer temperature/humidity bounds, while `88.9%` zero-inflated rainfall and a single-season (`~3,437`-row) training window make 24-hour persistence difficult to beat on strongly diurnal (`UV R² = 0.995`, `Temp R² = 0.911`) or seasonally shifting variables.

---

## 6. Model Explainability (SHAP) Insights (`figures/13_*.png` – `16_*.png`)
* **Temperature (`+24h`):** `shap.TreeExplainer` confirms current `temperature_2m` is the dominant driver (high current temperatures push `+24h` predictions sharply upward), followed by 24h rolling wind speed, UV index, and rolling temperature.
* **US AQI (`+24h`):** `pm2_5_roll_mean_24h` and current `pm2_5` have the largest positive SHAP attributions, while higher coastal humidity and wind speed exert negative SHAP contributions by dispersing particulates.

---

## 7. Deterministic Alert Rules & LangGraph Agent (`agents/`)
* **Centralized Thresholds (`agents/alert.py`):**
  * **US AQI:** `101–150` (`MODERATE` — Sensitive Groups) | `151+` (`HIGH` — Unhealthy for Everyone)
  * **UV Index:** `> 8.0` (`HIGH` — Very High UV Exposure)
  * **Temperature:** `> 40.0°C` (`HIGH` — Extreme Heat Alert)
  * **Rain / Precipitation:** `≥ 60%` Rain Probability or `≥ 5.0 mm/hr` (`MODERATE`)
  * **Wind Speed:** `≥ 35.0 km/h` (`MODERATE` — Strong Wind Advisory)
* **Audience-Specific Guidance:** Every triggered alert generates tailored recommendations for **General Public**, **Sensitive Groups (Asthma, Elderly, Children)**, and **Outdoor Workers**.
* **LLM News Briefing & Resilience (`agents/report_agent.py`):** Uses Groq (`openai/gpt-oss-20b`, `reasoning_effort="low"`, `15s` timeout) grounded strictly in verified forecast statistics, falling back automatically to a deterministic f-string template if the API fails and logging every call to `agent_call_log.csv`.

### Agent Performance & Alert Trigger Examples (`agent_call_log.csv`)
Across local validation and pipeline runs (`data/agent_call_log.csv`), the Report Agent recorded the following reliability and latency metrics:

| Agent Metric | Value | Notes |
| :--- | :---: | :--- |
| **Total LLM Calls Logged** | **6** | Recorded with timestamps, prompts, responses, latency, and error traces |
| **Successful Groq Calls (`status = success`)** | **5** | Generated via `openai/gpt-oss-20b` (`reasoning_effort="low"`, `0.808 s – 1.269 s`) |
| **Failed Calls (`status = failed`)** | **1** | Intentional invalid API key resilience test (`401 AuthenticationError` at `0.451 s`) |
| **Fallback Recovery Rate** | **100%** | Automatically fell back to `build_fallback_report()` with zero pipeline crashes |
| **Average Response Latency** | **1.002 s** | Fast sub-1.3s end-to-end briefing generation |

---

## 8. Issues and Fixes (Real Engineering Challenges Resolved)
Throughout development and cloud deployment (`issues_and_fixes.md`), seven real-world engineering issues were diagnosed and resolved:

1. **Historical API & Timezone Alignment Gaps:** AQICN's free tier lacked multi-month hourly archives, and raw Open-Meteo timestamps needed strict `Asia/Karachi` (`UTC+5`) localization. **Fix:** Combined Open-Meteo's Historical Weather and Air Quality archives (`June–November 2026`) for 6-month training, used AQICN for live hourly verification, and validated local diurnal peaks (`UV` at `12:00 PKT`, `Temp` at `13:00 PKT`).
2. **Seasonal Distribution Shift & Tree Extrapolation Limits:** Training data (`June–October`) captured warm, humid south-westerly monsoon sea breezes, whereas validation (`late October–November`) shifted abruptly to cooler, drier north-easterly autumn winds. Random Forest could not extrapolate below summer temperature/humidity bounds. **Fix:** Benchmarked 5 diverse model families and implemented per-metric model selection (`models/saved/best_models.json`), letting **Ridge** handle AQI trend extrapolation (`20.6%` RMSE improvement) and **PyTorch LSTM** capture rainfall/wind sequences.
3. **SARIMAX Out-of-Sample Evaluation Leakage (`dynamic=t + 1` vs. `dynamic=0`):** Passing global index `t + 1` to `get_prediction()` in `statsmodels` treated `dynamic` as a relative offset and peeked at validation rows (`RMSE: 0.317°C`). **Fix:** Changed to `dynamic=0` to enforce true 24-step out-of-sample forecasting (`RMSE: 1.243°C`).
4. **Groq Model Deprecation & Reasoning Token Exhaustion:** Retired `llama-3.1-8b-instant` and `llama-3.3-70b-versatile` endpoints returned `404`, and replacement reasoning model `openai/gpt-oss-20b` initially consumed all `600` tokens on internal reasoning, returning blank output. **Fix:** Configured `openai/gpt-oss-20b` with `reasoning_effort="low"`, `max_tokens=2000`, a `15s` timeout, and a deterministic fallback template logged to `agent_call_log.csv`.
5. **GitHub 100 MB Large File Rejection (`sarimax_*.joblib`):** Fitted SARIMAX `.joblib` artifacts (`428 MB` each) blocked `git push`. **Fix:** Removed them from Git history with `git filter-branch`, ignored `models/saved/sarimax_*.joblib` in `.gitignore`, and added a cloud-safe Ridge fallback in `pipelines/forecast.py`.
6. **Streamlit Cloud Missing Snapshot Directory (`app/data/`):** Global `data/` in `.gitignore` accidentally excluded `app/data/` during deployment. **Fix:** Scoped `.gitignore` to `/data/` and tracked lightweight `app/data/` snapshots so Streamlit Cloud loads without needing live API keys.
7. **GitHub Actions Linux Runner & Hopsworks Schema Mismatches:** Hourly cloud runs hit missing `torch` / local CSV dependencies and Hopsworks `int` vs. `bigint` type mismatches. **Fix:** Cast schema columns explicitly in `pipelines/run_hourly.py`, added `torch` and sequence padding in `pipelines/forecast.py`, and verified end-to-end green (`✅`) automated hourly commits.

---

## 9. Limitations and Future Work

### Current Limitations
* **Single-City Geographic Scope:** Models, thresholds, and EDA insights are calibrated specifically for Karachi (`24.8607°N, 67.0011°E`) and do not generalize directly to inland or northern cities without local retraining.
* **Single-Season Historical Span (`6 Months`):** Because training covers `June–November 2026`, the models have not yet observed a full multi-year cycle (winter `December–February` or pre-monsoon heatwaves `April–May`), limiting ML gains over persistence on strongly seasonal temperature and humidity shifts.
* **Fixed 24-Hour Forecast Horizon:** Current targets predict `+24h` ahead only rather than multi-day (`48h–72h`) trajectories.
* **Zero-Inflated Rainfall Difficulty:** With `88.9%` dry hours and minimal November validation rainfall, `target_rain_prob` remains noisy (`R² < 0`) compared to continuous variables like temperature (`R² = 0.911`) and UV index (`R² = 0.995`).
* **Free-Tier API Constraints:** Relies on free-tier Open-Meteo, AQICN, and Groq endpoints, which can experience occasional transient network timeouts (handled gracefully via fallback templates).

### Future Work (Phase 2 Roadmap)
* **Automated Drift Detection & Scheduled Retraining (`train.yml`):** Monitor rolling forecast error in `forecast_ledger.csv` and trigger automated weekly/monthly retraining on newly accumulated Hopsworks Feature Store rows as winter and spring data arrive.
* **Formal Model Registry & Versioning:** Promote winning models and scalers via Hopsworks Model Registry with automated rollback if validation RMSE degrades.
* **Multi-City Expansion:** Parameterize coordinates, timezones, and local AQI/heat thresholds to support Lahore, Islamabad, Peshawar, and Quetta from a unified pipeline.
* **Stronger Deep Learning & Probabilistic Architectures:** Train Temporal Fusion Transformers (TFT) or quantile gradient-boosted models on 2–3 years of multi-station data to output calibrated prediction intervals (`10th–90th` percentiles) alongside point forecasts.
