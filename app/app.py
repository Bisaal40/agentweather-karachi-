import json
import os
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AgentWeather: Karachi",
    page_icon="🌤️",
    layout="wide",
)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORECAST_CSV = os.path.join(ROOT_DIR, "app", "data", "latest_forecast.csv")
ALERTS_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_alerts.json")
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
def load_model_results(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

def deg_to_compass(deg: float) -> str:
    """Convert wind degrees (0-360) into compass direction (N, NE, E, SE, S, SW, W, NW)."""
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    idx = int((deg + 11.25) // 22.5) % 16
    return dirs[idx]

st.title("AgentWeather: Karachi")
st.caption("24-Hour Air Quality & Weather Forecasting with Agentic Alerts (24.86°N, 67.00°E)")

if not os.path.exists(FORECAST_CSV) or not os.path.exists(ALERTS_JSON):
    st.error("Forecast files not found in `app/data/`. Run `python agents/graph.py` first to generate them.")
    st.stop()

forecast_df = load_forecast(FORECAST_CSV)
alerts_data = load_alerts(ALERTS_JSON)

tab_forecast, tab_alerts, tab_eda, tab_shap = st.tabs(
    ["Forecast", "Alerts", "EDA", "Model Explainability (SHAP)"]
)

with tab_forecast:
    st.subheader("24-Hour Karachi Forecast")
    st.caption(f"Last Generated (UTC): `{alerts_data.get('generated_at_utc', 'N/A')}`")

    pivot_df = forecast_df.pivot(index="timestamp", columns="metric", values="forecast").sort_index()

    # Current (Hour 0) & Next Hour (Hour 1) values for top metric cards
    curr = pivot_df.iloc[0]
    nxt = pivot_df.iloc[1] if len(pivot_df) > 1 else curr

    # Row 1 KPI Cards: Temperature, US AQI, UV Index, Rain Probability (%)
    r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
    r1_c1.metric(
        label="Temperature (Now)",
        value=f"{curr['temperature']:.1f} °C",
        delta=f"{nxt['temperature'] - curr['temperature']:+.1f} °C next hr",
    )
    r1_c2.metric(
        label="US AQI (Now)",
        value=f"{curr['aqi']:.0f}",
        delta=f"{nxt['aqi'] - curr['aqi']:+.0f} next hr",
        delta_color="inverse",
    )
    r1_c3.metric(
        label="UV Index (Now)",
        value=f"{curr['uv_index']:.1f}",
        delta=f"{nxt['uv_index'] - curr['uv_index']:+.1f} next hr",
    )
    r1_c4.metric(
        label="Rain Probability (Now)",
        value=f"{curr['rain_probability']:.0f}%",
        delta=f"Max {pivot_df['rain_probability'].max():.0f}% in 24h",
    )

    # Row 2 KPI Cards: Humidity, Precipitation (mm), Wind Speed, Wind Direction (Deg + Compass)
    wind_deg_now = float(curr["wind_direction"])
    wind_compass_now = deg_to_compass(wind_deg_now)

    r2_c1, r2_c2, r2_c3, r2_c4 = st.columns(4)
    r2_c1.metric(
        label="Humidity (Now)",
        value=f"{curr['humidity']:.0f}%",
        delta=f"{nxt['humidity'] - curr['humidity']:+.0f}% next hr",
    )
    r2_c2.metric(
        label="Precipitation (Now)",
        value=f"{curr['precipitation_mm']:.2f} mm",
        delta=f"Total {pivot_df['precipitation_mm'].sum():.2f} mm (24h)",
    )
    r2_c3.metric(
        label="Wind Speed (Now)",
        value=f"{curr['wind_speed']:.1f} km/h",
        delta=f"{nxt['wind_speed'] - curr['wind_speed']:+.1f} km/h next hr",
    )
    r2_c4.metric(
        label="Wind Direction (Now)",
        value=f"{wind_deg_now:.0f}° ({wind_compass_now})",
        delta=f"Next hr: {nxt['wind_direction']:.0f}° ({deg_to_compass(float(nxt['wind_direction']))})",
    )

    st.divider()
    st.markdown("### Hourly 24-Hour Trends (All 8 Metrics)")

    chart_specs = [
        ("temperature", "Temperature (°C)", "#e63946"),
        ("aqi", "US Air Quality Index (AQI)", "#f77f00"),
        ("uv_index", "UV Index", "#fcbf49"),
        ("rain_probability", "Rain Probability (%)", "#457b9d"),
        ("precipitation_mm", "Precipitation (mm)", "#1d3557"),
        ("humidity", "Relative Humidity (%)", "#2a9d8f"),
        ("wind_speed", "Wind Speed (km/h)", "#43aa8b"),
        ("wind_direction", "Wind Direction (Degrees 0°–360°)", "#6d597a"),
    ]

    for i in range(0, len(chart_specs), 2):
        col_a, col_b = st.columns(2)
        for col_widget, (metric_key, chart_title, color_hex) in zip([col_a, col_b], chart_specs[i : i + 2]):
            with col_widget:
                st.markdown(f"**{chart_title}**")
                st.line_chart(pivot_df[[metric_key]], color=color_hex, height=220)

    with st.expander("View Full 24-Hour Forecast Data Table (with Compass Direction)"):
        table_df = pivot_df.copy()
        table_df["wind_compass"] = table_df["wind_direction"].apply(deg_to_compass)
        st.dataframe(table_df, use_container_width=True)
with tab_alerts:
    st.subheader("Health & Weather Alerts (Next 24 Hours)")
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

            # Color-coded alert banner: st.error for HIGH, st.warning for MODERATE
            if severity == "HIGH":
                st.error(f"🚨 {header_text}")
            else:
                st.warning(f"⚠️ {header_text}")

            # 3 audience-specific message cards beneath each alert
            msgs = alert.get("messages", {})
            col_gp, col_sg, col_ow = st.columns(3)

            with col_gp:
                st.markdown("**👥 General Public**")
                st.write(msgs.get("general_public", "No specific advisory."))

            with col_sg:
                st.markdown("**🫁 Sensitive Groups (Asthma, Elderly, Children)**")
                st.write(msgs.get("sensitive_groups", "No specific advisory."))

            with col_ow:
                st.markdown("**👷 Outdoor Workers**")
                st.write(msgs.get("outdoor_workers", "No specific advisory."))

            st.divider()

    with st.expander("View Deterministic Alert Thresholds"):
        st.markdown(
            """
            * **US AQI:** `101–150` Unhealthy for Sensitive Groups (`MODERATE`) | `151+` Unhealthy (`HIGH`)
            * **UV Index:** `> 8.0` Very High UV Radiation (`HIGH`)
            * **Temperature:** `> 40.0°C` Extreme Heat Alert (`HIGH`)
            * **Rain / Precipitation:** `≥ 60%` Rain Probability or `≥ 5.0 mm/hr` Heavy Rain (`MODERATE`)
            * **Wind Speed:** `≥ 35 km/h` Strong Wind Advisory (`MODERATE`)
            """
        )

with tab_eda:
    st.subheader("Exploratory Data Analysis (6 Months Karachi Historical Data)")
    st.caption("4,297 hourly observations (June 2026 – November 2026) from Hopsworks Feature Store (`karachi_weather_features` v1).")

    eda_items = [
        (
            "01_aqi_trend_dist.png",
            "US Air Quality Index (US AQI) — Trend & Distribution",
            "Karachi's AQI stays moderate during breezy summer/monsoon months and rises sharply in October–November as drier autumn winds trap particulates.",
        ),
        (
            "02_temp_trend_dist.png",
            "Temperature (2m) — Trend & Distribution",
            "Temperature follows a consistent diurnal cycle and cools gradually from summer highs (~37°C) down to ~18°C in late November, with zero out-of-range anomalies.",
        ),
        (
            "03_precip_trend_dist.png",
            "Precipitation (mm) — Trend & Distribution",
            "Rainfall is heavily zero-inflated (~88.9% dry hours) with episodic monsoon spikes concentrated between July and September.",
        ),
        (
            "04_humidity_trend_dist.png",
            "Relative Humidity (2m) — Trend & Distribution",
            "Coastal humidity stays high (70%–95%) during summer/monsoon before dropping sharply in October–November as wind direction shifts inland.",
        ),
        (
            "05_uv_trend_dist.png",
            "UV Index — Trend & Distribution",
            "UV Index drops to 0 every night and peaks reliably at solar noon (~12:00 PKT), reaching 8–10.65 during clear midday hours.",
        ),
        (
            "06_wind_speed_trend_dist.png",
            "Wind Speed (10m) — Trend & Distribution",
            "Wind speed centers around ~12 km/h, with stronger Arabian Sea breezes in summer/monsoon helping disperse urban air pollution.",
        ),
        (
            "07_wind_dir_trend_dist.png",
            "Wind Direction (10m) — Trend & Distribution",
            "Prevailing south-westerly sea breezes (220°–270°) dominate summer/monsoon, shifting toward north-easterly directions (0°–90°) in autumn.",
        ),
        (
            "08_hourly_diurnal_patterns.png",
            "Hourly Diurnal Cycles (Asia/Karachi Timezone Check)",
            "Peak UV occurs at 12:00 PKT, peak temperature at 13:00 PKT, and peak humidity at 04:00 PKT—confirming exact local timezone alignment.",
        ),
        (
            "09_outliers_boxplots.png",
            "Outlier Inspection (Box Plots)",
            "Upper-tail spikes in US AQI and precipitation reflect genuine post-monsoon pollution episodes and monsoon rain events rather than sensor errors, so all rows were retained.",
        ),
        (
            "10_aqi_categories_and_rain_zeros.png",
            "US AQI Categories & Rain Zero-Inflation Breakdown",
            "Most days fall in Good/Moderate AQI with autumn Unhealthy spikes, while 88.9% dry hours highlight why rainfall models must be evaluated beyond simple zero-baseline accuracy.",
        ),
        (
            "11_correlation_heatmap.png",
            "Feature & +24h Target Correlation Heatmap",
            "US AQI correlates strongly with PM2.5/PM10 and negatively with wind speed/humidity, while strong +24h autocorrelations confirm predictive signal.",
        ),
    ]

    for fname, heading, finding in eda_items:
        img_path = os.path.join(FIG_DIR, fname)
        st.markdown(f"#### {heading}")
        if os.path.exists(img_path):
            st.image(img_path, use_container_width=True)
            st.caption(f"**Finding:** {finding}")
        else:
            st.warning(f"Figure `{fname}` not found in `figures/`.")
        st.divider()

with tab_shap:
    st.subheader("Model Explainability (SHAP) & Validation Comparison")

    # 1. Model Comparison Table (Baseline, Ridge, Random Forest, SARIMAX, LSTM)
    st.markdown("### 1. Validation Performance Comparison (RMSE, MAE, R²)")
    if os.path.exists(RESULTS_CSV):
        res_df = load_model_results(RESULTS_CSV)
        metric_options = ["All Metrics"] + sorted(res_df["metric"].unique().tolist())
        selected_metric = st.selectbox("Filter by Target Metric:", metric_options)

        display_res = res_df if selected_metric == "All Metrics" else res_df[res_df["metric"] == selected_metric]
        st.dataframe(display_res, use_container_width=True, hide_index=True)
    else:
        st.warning("`reports/model_results.csv` not found.")

    st.divider()

    # 2. Random Forest Feature Importance
    st.markdown("### 2. Random Forest Feature Importance (Top 15 Predictors)")
    rf_imp_path = os.path.join(FIG_DIR, "12_rf_feature_importance.png")
    if os.path.exists(rf_imp_path):
        st.image(rf_imp_path, use_container_width=True)
        st.caption(
            "**Finding:** Current temperature (`temperature_2m`) dominates +24h temperature predictions, while 24h rolling PM2.5 (`pm2_5_roll_mean_24h`) and current particulates drive +24h US AQI."
        )

    st.divider()

    # 3. SHAP Summary (Beeswarm) & Bar Plots
    st.markdown("### 3. SHAP Feature Attribution (TreeExplainer on Validation Sample)")
    shap_col1, shap_col2 = st.columns(2)

    with shap_col1:
        st.markdown("#### Temperature (+24h) — SHAP Beeswarm")
        p13 = os.path.join(FIG_DIR, "13_shap_temp_beeswarm.png")
        if os.path.exists(p13):
            st.image(p13, use_container_width=True)

        st.markdown("#### Temperature (+24h) — SHAP Mean Impact (Bar)")
        p14 = os.path.join(FIG_DIR, "14_shap_temp_bar.png")
        if os.path.exists(p14):
            st.image(p14, use_container_width=True)

        st.caption(
            "**Temperature SHAP Insight:** High current `temperature_2m` (red dots) pushes +24h temperature forecasts sharply higher, followed by 24h rolling wind speed, UV index, and rolling temperature."
        )

    with shap_col2:
        st.markdown("#### US AQI (+24h) — SHAP Beeswarm")
        p15 = os.path.join(FIG_DIR, "15_shap_aqi_beeswarm.png")
        if os.path.exists(p15):
            st.image(p15, use_container_width=True)

        st.markdown("#### US AQI (+24h) — SHAP Mean Impact (Bar)")
        p16 = os.path.join(FIG_DIR, "16_shap_aqi_bar.png")
        if os.path.exists(p16):
            st.image(p16, use_container_width=True)

        st.caption(
            "**US AQI SHAP Insight:** Elevated `pm2_5_roll_mean_24h` and `pm2_5` push +24h AQI upward, while higher coastal humidity and wind speed help disperse pollutants and reduce predicted AQI."
        )

