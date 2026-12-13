import json
import os
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AgentWeather: Karachi",
    page_icon="🌤️",
    layout="wide",
)

# Deep Navy Weather App Theme + Compact Top Bar + Bordered Glass Cards
st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {
        background: transparent;
        height: 2rem;
    }
    .stApp {
        background: linear-gradient(180deg, #161D31 0%, #1B243B 55%, #13192B 100%);
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.2rem;
        max-width: 1340px;
    }
    .brand-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: rgba(35, 45, 75, 0.85);
        border: 1px solid rgba(250, 204, 21, 0.25);
        border-radius: 14px;
        padding: 0.65rem 1.2rem;
        margin-bottom: 0.9rem;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
    }
    .brand-left {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .brand-name {
        font-size: 1.3rem;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
    }
    .brand-loc {
        font-size: 0.85rem;
        color: #CBD5E1;
    }
    .live-pill {
        background: rgba(250, 204, 21, 0.15);
        color: #FACC15;
        border: 1px solid rgba(250, 204, 21, 0.4);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
    }
    div[data-testid="stMetric"] {
        background: rgba(35, 45, 75, 0.85);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 14px;
        padding: 0.95rem 1.15rem;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
    }
    div[data-testid="stMetricLabel"] {
        color: #CBD5E1 !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.65rem;
        font-weight: 800;
        color: #FFFFFF;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(35, 45, 75, 0.85);
        padding: 6px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 7px 16px;
        font-weight: 700;
        color: #E2E8F0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FACC15 !important;
        color: #0F172A !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORECAST_CSV = os.path.join(ROOT_DIR, "app", "data", "latest_forecast.csv")
ALERTS_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_alerts.json")
REPORT_TXT = os.path.join(ROOT_DIR, "app", "data", "latest_report.txt")
REPORT_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_report.json")
APP_CALL_LOG_CSV = os.path.join(ROOT_DIR, "app", "data", "agent_call_log.csv")
ROOT_CALL_LOG_CSV = os.path.join(ROOT_DIR, "data", "agent_call_log.csv")
RESULTS_CSV = os.path.join(ROOT_DIR, "reports", "model_results.csv")
FIG_DIR = os.path.join(ROOT_DIR, "figures")

@st.cache_data(ttl=300)
def load_forecast(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df

@st.cache_data(ttl=300)
def load_alerts(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

@st.cache_data(ttl=300)
def load_text_report(txt_path: str, json_path: str) -> tuple[str, str]:
    text = ""
    source = "groq"
    if os.path.exists(txt_path):
        with open(txt_path, "r", encoding="utf-8") as f:
            text = f.read().strip()
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
            source = meta.get("source", source)
            if not text:
                text = meta.get("report", "").strip()
    return text, source

@st.cache_data(ttl=300)
def load_call_log(app_log: str, root_log: str) -> pd.DataFrame:
    target = app_log if os.path.exists(app_log) else root_log
    if os.path.exists(target):
        df = pd.read_csv(target)
        return df.tail(10).iloc[::-1].reset_index(drop=True)
    return pd.DataFrame()

@st.cache_data(ttl=300)
def load_model_results(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

def deg_to_compass(deg: float) -> str:
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    idx = int((deg + 11.25) // 22.5) % 16
    return dirs[idx]

if not os.path.exists(FORECAST_CSV) or not os.path.exists(ALERTS_JSON):
    st.error("Forecast files not found in `app/data/`. Run `python agents/graph.py` first to generate them.")
    st.stop()

forecast_df = load_forecast(FORECAST_CSV)
alerts_data = load_alerts(ALERTS_JSON)
report_text, report_source = load_text_report(REPORT_TXT, REPORT_JSON)
call_log_df = load_call_log(APP_CALL_LOG_CSV, ROOT_CALL_LOG_CSV)

# Compact Single-Line Brand Header
st.markdown(
    f"""
    <div class="brand-bar">
        <div class="brand-left">
            <span style="font-size:1.5rem;">🌤️</span>
            <span class="brand-name">AgentWeather: Karachi</span>
            <span class="brand-loc">• 📍 Karachi, Sindh (24.86°N, 67.00°E)</span>
        </div>
        <span class="live-pill">⚡ 24-Hour AI Forecast • Updated {alerts_data.get('generated_at_utc', 'N/A')}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_forecast, tab_alerts, tab_eda, tab_shap = st.tabs(
    ["🌤️ Forecast", "🚨 Alerts", "📊 EDA", "🧠 Model Explainability (SHAP)"]
)

with tab_forecast:
    st.subheader("📰 Karachi Weather & Air Quality Report")
    if report_text:
        with st.container(border=True):
            badge = "✨ Groq AI Anchor (`openai/gpt-oss-20b`)" if report_source == "groq" else "📋 Deterministic Fallback Template"
            st.caption(f"Source: **{badge}** | Updated (UTC): `{alerts_data.get('generated_at_utc', 'N/A')}`")
            st.write(report_text)
    else:
        st.info("Weather report not generated yet. Run `python agents/graph.py` to generate `latest_report.txt`.")
    st.markdown("### ⏱️ 24-Hour Karachi Forecast")
    pivot_df = forecast_df.pivot(index="timestamp", columns="metric", values="forecast").sort_index()
    curr = pivot_df.iloc[0]
    nxt = pivot_df.iloc[1] if len(pivot_df) > 1 else curr
    r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
    r1_c1.metric("🌡️ Temperature (Now)", f"{curr['temperature']:.1f} °C", f"{nxt['temperature'] - curr['temperature']:+.1f} °C next hr")
    r1_c2.metric("😷 US AQI (Now)", f"{curr['aqi']:.0f}", f"{nxt['aqi'] - curr['aqi']:+.0f} next hr", delta_color="inverse")
    r1_c3.metric("☀️ UV Index (Now)", f"{curr['uv_index']:.1f}", f"{nxt['uv_index'] - curr['uv_index']:+.1f} next hr")
    r1_c4.metric("🌧️ Rain Probability (Now)", f"{curr['rain_probability']:.0f}%", f"Max {pivot_df['rain_probability'].max():.0f}% in 24h")
    wind_deg_now = float(curr["wind_direction"])
    wind_compass_now = deg_to_compass(wind_deg_now)
    r2_c1, r2_c2, r2_c3, r2_c4 = st.columns(4)
    r2_c1.metric("💧 Humidity (Now)", f"{curr['humidity']:.0f}%", f"{nxt['humidity'] - curr['humidity']:+.0f}% next hr")
    r2_c2.metric("☔ Precipitation (Now)", f"{curr['precipitation_mm']:.2f} mm", f"Total {pivot_df['precipitation_mm'].sum():.2f} mm (24h)")
    r2_c3.metric("💨 Wind Speed (Now)", f"{curr['wind_speed']:.1f} km/h", f"{nxt['wind_speed'] - curr['wind_speed']:+.1f} km/h next hr")
    r2_c4.metric(
        "🧭 Wind Direction (Now)",
        f"{wind_deg_now:.0f}° ({wind_compass_now})",
        f"Next hr: {nxt['wind_direction']:.0f}° ({deg_to_compass(float(nxt['wind_direction']))})",
    )
    st.divider()
    st.markdown("### 📈 Hourly 24-Hour Trends (All 8 Metrics)")
    chart_specs = [
        ("temperature", "🌡️ Temperature (°C)", "#FACC15"),
        ("aqi", "😷 US Air Quality Index (AQI)", "#FB923C"),
        ("uv_index", "☀️ UV Index", "#FDE047"),
        ("rain_probability", "🌧️ Rain Probability (%)", "#38BDF8"),
        ("precipitation_mm", "☔ Precipitation (mm)", "#0EA5E9"),
        ("humidity", "💧 Relative Humidity (%)", "#34D399"),
        ("wind_speed", "💨 Wind Speed (km/h)", "#2DD4BF"),
        ("wind_direction", "🧭 Wind Direction (Degrees 0°–360°)", "#A78BFA"),
    ]
    for i in range(0, len(chart_specs), 2):
        col_a, col_b = st.columns(2)
        for col_widget, (metric_key, chart_title, color_hex) in zip([col_a, col_b], chart_specs[i : i + 2]):
            with col_widget:
                with st.container(border=True):
                    st.markdown(f"**{chart_title}**")
                    st.line_chart(pivot_df[[metric_key]], color=color_hex, height=215)
    with st.expander("📋 View Full 24-Hour Forecast Data Table (with Compass Direction)"):
        table_df = pivot_df.copy()
        table_df["wind_compass"] = table_df["wind_direction"].apply(deg_to_compass)
        st.dataframe(table_df, use_container_width=True)
    st.divider()
    st.subheader("🤖 Agent Activity (Last 10 LLM Calls)")
    if not call_log_df.empty:
        cols_to_show = [c for c in ["time", "latency", "status", "error"] if c in call_log_df.columns]
        st.dataframe(call_log_df[cols_to_show], use_container_width=True, hide_index=True)
    else:
        st.info("No LLM call logs recorded yet.")
with tab_alerts:
    st.subheader("🚨 Health & Weather Alerts (Next 24 Hours)")
    st.caption(f"Evaluated at (UTC): `{alerts_data.get('generated_at_utc', 'N/A')}`")
    triggered_alerts = alerts_data.get("alerts", [])
    if not triggered_alerts:
        st.success("✅ No hazardous conditions expected in Karachi over the next 24 hours. All weather and air quality metrics remain within safe thresholds.")
    else:
        st.info(f"**{len(triggered_alerts)} Active Advisory / Alert(s)** triggered based on Karachi forecast thresholds.")
        for idx, alert in enumerate(triggered_alerts, 1):
            severity = alert.get("severity", "MODERATE").upper()
            category = alert.get("category", "Weather Advisory")
            trigger_val = alert.get("trigger_value", "")
            peak_time = alert.get("peak_time", "")
            header_text = f"**[{idx}] {category} ({severity})** — Peak: `{trigger_val}` around `{peak_time}`"
            if severity == "HIGH":
                st.error(f"🚨 {header_text}")
            else:
                st.warning(f"⚠️ {header_text}")
            msgs = alert.get("messages", {})
            col_gp, col_sg, col_ow = st.columns(3)
            with col_gp:
                with st.container(border=True):
                    st.markdown("**👥 General Public**")
                    st.write(msgs.get("general_public", "No specific advisory."))
            with col_sg:
                with st.container(border=True):
                    st.markdown("**🫁 Sensitive Groups (Asthma, Elderly, Children)**")
                    st.write(msgs.get("sensitive_groups", "No specific advisory."))
            with col_ow:
                with st.container(border=True):
                    st.markdown("**👷 Outdoor Workers**")
                    st.write(msgs.get("outdoor_workers", "No specific advisory."))
    with st.expander("⚙️ View Deterministic Alert Thresholds"):
        st.markdown(
            """
            * **😷 US AQI:** `101–150` Unhealthy for Sensitive Groups (`MODERATE`) | `151+` Unhealthy (`HIGH`)
            * **☀️ UV Index:** `> 8.0` Very High UV Radiation (`HIGH`)
            * **🌡️ Temperature:** `> 40.0°C` Extreme Heat Alert (`HIGH`)
            * **🌧️ Rain / Precipitation:** `≥ 60%` Rain Probability or `≥ 5.0 mm/hr` Heavy Rain (`MODERATE`)
            * **💨 Wind Speed:** `≥ 35 km/h` Strong Wind Advisory (`MODERATE`)
            """
        )

with tab_eda:
    st.subheader("📊 Exploratory Data Analysis (6 Months Karachi Historical Data)")
    st.caption("4,297 hourly observations (June 2026 – November 2026) from Hopsworks Feature Store (`karachi_weather_features` v1).")
    eda_items = [
        ("01_aqi_trend_dist.png", "😷 US Air Quality Index (US AQI) — Trend & Distribution", "Karachi's AQI stays moderate during breezy summer/monsoon months and rises sharply in October–November as drier autumn winds trap particulates."),
        ("02_temp_trend_dist.png", "🌡️ Temperature (2m) — Trend & Distribution", "Temperature follows a consistent diurnal cycle and cools gradually from summer highs (~37°C) down to ~18°C in late November, with zero out-of-range anomalies."),
        ("03_precip_trend_dist.png", "☔ Precipitation (mm) — Trend & Distribution", "Rainfall is heavily zero-inflated (~88.9% dry hours) with episodic monsoon spikes concentrated between July and September."),
        ("04_humidity_trend_dist.png", "💧 Relative Humidity (2m) — Trend & Distribution", "Coastal humidity stays high (70%–95%) during summer/monsoon before dropping sharply in October–November as wind direction shifts inland."),
        ("05_uv_trend_dist.png", "☀️ UV Index — Trend & Distribution", "UV Index drops to 0 every night and peaks reliably at solar noon (~12:00 PKT), reaching 8–10.65 during clear midday hours."),
        ("06_wind_speed_trend_dist.png", "💨 Wind Speed (10m) — Trend & Distribution", "Wind speed centers around ~12 km/h, with stronger Arabian Sea breezes in summer/monsoon helping disperse urban air pollution."),
        ("07_wind_dir_trend_dist.png", "🧭 Wind Direction (10m) — Trend & Distribution", "Prevailing south-westerly sea breezes (220°–270°) dominate summer/monsoon, shifting toward north-easterly directions (0°–90°) in autumn."),
        ("08_hourly_diurnal_patterns.png", "🕒 Hourly Diurnal Cycles (Asia/Karachi Timezone Check)", "Peak UV occurs at 12:00 PKT, peak temperature at 13:00 PKT, and peak humidity at 04:00 PKT—confirming exact local timezone alignment."),
        ("09_outliers_boxplots.png", "📦 Outlier Inspection (Box Plots)", "Upper-tail spikes in US AQI and precipitation reflect genuine post-monsoon pollution episodes and monsoon rain events rather than sensor errors, so all rows were retained."),
        ("10_aqi_categories_and_rain_zeros.png", "📋 US AQI Categories & Rain Zero-Inflation Breakdown", "Most days fall in Good/Moderate AQI with autumn Unhealthy spikes, while 88.9% dry hours highlight why rainfall models must be evaluated beyond simple zero-baseline accuracy."),
        ("11_correlation_heatmap.png", "🔥 Feature & +24h Target Correlation Heatmap", "US AQI correlates strongly with PM2.5/PM10 and negatively with wind speed/humidity, while strong +24h autocorrelations confirm predictive signal."),
    ]
    for fname, heading, finding in eda_items:
        img_path = os.path.join(FIG_DIR, fname)
        with st.container(border=True):
            st.markdown(f"#### {heading}")
            if os.path.exists(img_path):
                st.image(img_path, use_container_width=True)
                st.caption(f"**Finding:** {finding}")
            else:
                st.warning(f"Figure `{fname}` not found in `figures/`.")

with tab_shap:
    st.subheader("🧠 Model Explainability (SHAP) & Validation Comparison")
    st.markdown("### 1. 🏆 Validation Performance Comparison (RMSE, MAE, R²)")
    if os.path.exists(RESULTS_CSV):
        res_df = load_model_results(RESULTS_CSV)
        metric_options = ["All Metrics"] + sorted(res_df["metric"].unique().tolist())
        selected_metric = st.selectbox("Filter by Target Metric:", metric_options)
        display_res = res_df if selected_metric == "All Metrics" else res_df[res_df["metric"] == selected_metric]
        st.dataframe(display_res, use_container_width=True, hide_index=True)
    else:
        st.warning("`reports/model_results.csv` not found.")
    st.divider()
    st.markdown("### 2. 🌲 Random Forest Feature Importance (Top 15 Predictors)")
    rf_imp_path = os.path.join(FIG_DIR, "12_rf_feature_importance.png")
    if os.path.exists(rf_imp_path):
        with st.container(border=True):
            st.image(rf_imp_path, use_container_width=True)
            st.caption("**Finding:** Current temperature (`temperature_2m`) dominates +24h temperature predictions, while 24h rolling PM2.5 (`pm2_5_roll_mean_24h`) and current particulates drive +24h US AQI.")
    st.divider()
    st.markdown("### 3. 🔍 SHAP Feature Attribution (TreeExplainer on Validation Sample)")
    shap_col1, shap_col2 = st.columns(2)
    with shap_col1:
        with st.container(border=True):
            st.markdown("#### 🌡️ Temperature (+24h) — SHAP Beeswarm")
            p13 = os.path.join(FIG_DIR, "13_shap_temp_beeswarm.png")
            if os.path.exists(p13):
                st.image(p13, use_container_width=True)
            st.markdown("#### 🌡️ Temperature (+24h) — SHAP Mean Impact (Bar)")
            p14 = os.path.join(FIG_DIR, "14_shap_temp_bar.png")
            if os.path.exists(p14):
                st.image(p14, use_container_width=True)
            st.caption("**Temperature SHAP Insight:** High current `temperature_2m` (red dots) pushes +24h temperature forecasts sharply higher, followed by 24h rolling wind speed, UV index, and rolling temperature.")
    with shap_col2:
        with st.container(border=True):
            st.markdown("#### 😷 US AQI (+24h) — SHAP Beeswarm")
            p15 = os.path.join(FIG_DIR, "15_shap_aqi_beeswarm.png")
            if os.path.exists(p15):
                st.image(p15, use_container_width=True)
            st.markdown("#### 😷 US AQI (+24h) — SHAP Mean Impact (Bar)")
            p16 = os.path.join(FIG_DIR, "16_shap_aqi_bar.png")
            if os.path.exists(p16):
                st.image(p16, use_container_width=True)
            st.caption("**US AQI SHAP Insight:** Elevated `pm2_5_roll_mean_24h` and `pm2_5` push +24h AQI upward, while higher coastal humidity and wind speed help disperse pollutants and reduce predicted AQI.")
