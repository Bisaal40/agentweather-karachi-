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
