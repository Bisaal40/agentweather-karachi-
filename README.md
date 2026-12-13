# AgentWeather: Karachi 🌤️

**End-to-End 24-Hour Air Quality & Weather Forecasting with Agentic Health Alerts & Automated LLM News Briefings for Karachi, Pakistan (`24.86°N, 67.00°E`).**

🔗 **Live Deployed Dashboard:** [https://streamlit.app](https://streamlit.app)

---

## What This Project Does
`AgentWeather: Karachi` ingests hourly meteorological and air-quality observations for Karachi, engineers lag/rolling/cyclical time-series features into a **Hopsworks Feature Store**, trains and benchmarks statistical, linear, tree-based, and deep-learning models (`Naive Persistence`, `Ridge`, `Random Forest`, `SARIMAX`, and `PyTorch LSTM`) to predict **8 weather and air-quality metrics 24 hours ahead**, evaluates deterministic health/weather thresholds via a **LangGraph agent**, generates a fact-grounded news briefing via **Groq LLM** (with automatic deterministic fallback), and updates a public **Streamlit** dashboard every hour via **GitHub Actions**.

---

## Core System Components (One-Line Summary)
* **Data & Feature Store (`pipelines/`):** Fetches historical and live hourly weather/AQI from Open-Meteo & AQICN, engineers 48 time-series features (`Asia/Karachi`), and syncs to Hopsworks Feature Store (`karachi_weather_features` v1).
* **Modeling & Explainability (`models/`, `notebooks/`):** Trains and evaluates 5 model families across all `+24h` targets (`reports/model_results.csv`), exports `best_models.json`, and explains key drivers via `SHAP` (`figures/`).
* **Agentic Layer (`agents/`):** Orchestrates `forecast_node -> alert_node -> report_node` in `LangGraph` to produce audience-specific advisories (`General Public`, `Sensitive Groups`, `Outdoor Workers`) and a Groq LLM weather report with call logging.
* **Dashboard & Automation (`app/`, `.github/workflows/`):** Serves a 4-tab Streamlit web application refreshed automatically every hour by GitHub Actions (`cron: '0 * * * *'`).

---

## Folder Structure
```text
agentweather-karachi-/
├── .github/workflows/
│   └── hourly.yml                  # Hourly GitHub Actions automation & auto-commit
├── agents/
│   ├── alert.py                    # Deterministic threshold rules & 3-audience advisories
│   ├── graph.py                    # LangGraph StateGraph (forecast -> alert -> report)
│   └── report_agent.py             # Groq LLM news briefing + fallback template & call log
├── app/
│   ├── app.py                      # 4-tab Streamlit dashboard (Forecast, Alerts, EDA, SHAP)
│   └── data/                       # Deployment-ready forecast, alerts, report & log snapshots
├── figures/                        # Saved EDA, Feature Importance & SHAP summary plots
├── models/
│   ├── evaluate.py                 # Reusable RMSE, MAE, and R² evaluation functions
│   └── saved/                      # Trained Ridge, Random Forest, LSTM weights & best_models.json
├── notebooks/
│   ├── 01_eda.ipynb                # Exploratory Data Analysis (trends, diurnal cycles, outliers)
│   └── 02_modeling.ipynb           # Chronological split, training, SARIMAX/LSTM & SHAP
├── pipelines/
│   ├── feature_pipeline.py         # Timestamp cleaning, imputation & 48-feature engineering
│   ├── forecast.py                 # +24h multi-model inference & cumulative forecast ledger
│   └── run_hourly.py               # Unified end-to-end hourly ingestion-to-report script
├── reports/
│   └── model_results.csv           # Validation metrics (RMSE, MAE, R²) across all 5 models
├── issues_and_fixes.md             # Engineering log of bugs caught and resolved
├── requirements.txt                # Lightweight runtime dependencies for Streamlit Cloud
└── requirements-dev.txt            # Full training/modeling environment freeze
```

---

## Dashboard & Explainability Previews

### Hourly Diurnal Cycles (`Asia/Karachi`)
![Karachi Hourly Diurnal Patterns](figures/08_hourly_diurnal_patterns.png)

### SHAP Feature Attribution — US AQI & Temperature (`+24h`)

| US AQI (`+24h`) SHAP Summary | Temperature (`+24h`) SHAP Summary |
| :---: | :---: |
| ![US AQI SHAP Beeswarm](figures/15_shap_aqi_beeswarm.png) | ![Temperature SHAP Beeswarm](figures/13_shap_temp_beeswarm.png) |

---

## Local Setup & Quickstart

### 1. Clone the Repository
```bash
git clone https://github.com
cd agentweather-karachi-
```

### 2. Create & Activate a Virtual Environment
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure `.env` (Optional — Required Only for Live Pipeline / Hopsworks / Groq)
Create a `.env` file in the project root with the following keys:
```env
OPENWEATHER_API_KEY=your_openweather_api_key
AQICN_TOKEN=your_aqicn_token
HOPSWORKS_API_KEY=your_hopsworks_api_key
GROQ_API_KEY=your_groq_api_key
```

### 5. Run the Streamlit Dashboard Locally
```bash
streamlit run app/app.py
```

### 6. Run the Full Hourly Pipeline Manually (Optional)
```bash
pip install -r requirements-dev.txt
python pipelines/run_hourly.py
```
