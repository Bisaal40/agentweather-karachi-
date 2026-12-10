import os
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORECAST_PATH = os.path.join(ROOT_DIR, "data", "processed", "karachi_forecast_24h.csv")

# Centralized thresholds config dict (easy to inspect and document in final report)
ALERT_THRESHOLDS = {
    "aqi_sensitive": 101.0,       # 101 - 150: Unhealthy for Sensitive Groups
    "aqi_unhealthy": 151.0,       # 151+: Unhealthy for Everyone
    "uv_high": 8.0,               # > 8.0: Very High UV Exposure
    "temp_heat": 40.0,            # > 40.0°C: Extreme Heat Alert
    "rain_prob_high": 60.0,       # >= 60%: High Rain Probability Alert
    "precip_mm_heavy": 5.0,       # >= 5.0 mm/hr: Heavy Rainfall Alert
    "wind_speed_high": 35.0,      # >= 35 km/h: Strong Wind Advisory
}


def evaluate_alerts(forecast_df: pd.DataFrame, thresholds: dict = ALERT_THRESHOLDS) -> list[dict]:
    """
    Evaluate deterministic if/else alert rules over the 24-hour forecast table
    (columns: timestamp, metric, forecast) and return structured alerts with
    3 audience-specific messages: general_public, sensitive_groups, outdoor_workers.
    """
    alerts = []

    if forecast_df.empty:
        return alerts

    # Summarize peak value and peak timestamp per metric over the 24h window
    peak_summary = {}
    for metric, grp in forecast_df.groupby("metric"):
        max_idx = grp["forecast"].idxmax()
        peak_summary[metric] = {
            "max_val": float(grp.loc[max_idx, "forecast"]),
            "peak_time": str(grp.loc[max_idx, "timestamp"]),
        }

    # 1. Air Quality Index (US AQI) Rules
    if "aqi" in peak_summary:
        max_aqi = peak_summary["aqi"]["max_val"]
        peak_time = peak_summary["aqi"]["peak_time"]

        if max_aqi >= thresholds["aqi_unhealthy"]:
            alerts.append(
                {
                    "category": "Air Quality (AQI)",
                    "severity": "HIGH",
                    "trigger_value": f"{max_aqi:.1f} US AQI",
                    "peak_time": peak_time,
                    "messages": {
                        "general_public": f"Unhealthy air quality expected in Karachi (peak AQI {max_aqi:.0f} around {peak_time}). Limit prolonged outdoor exertion and keep windows closed.",
                        "sensitive_groups": f"High risk for asthma patients, elderly citizens, and children (AQI {max_aqi:.0f}). Stay indoors with filtered/clean air and keep rescue inhalers accessible.",
                        "outdoor_workers": f"Unhealthy pollution levels (AQI {max_aqi:.0f}). Wear a well-fitted N95/KN95 mask during outdoor shifts and take frequent indoor breaks.",
                    },
                }
            )
        elif max_aqi >= thresholds["aqi_sensitive"]:
            alerts.append(
                {
                    "category": "Air Quality (AQI)",
                    "severity": "MODERATE",
                    "trigger_value": f"{max_aqi:.1f} US AQI",
                    "peak_time": peak_time,
                    "messages": {
                        "general_public": f"Moderate-to-sensitive air quality in Karachi (peak AQI {max_aqi:.0f} around {peak_time}). Sensitive individuals should pace heavy outdoor exercise.",
                        "sensitive_groups": f"Air quality reaches unhealthy levels for sensitive groups (AQI {max_aqi:.0f}). People with asthma, children, and older adults should reduce strenuous outdoor activity.",
                        "outdoor_workers": f"Elevated dust/particulates (AQI {max_aqi:.0f}). Consider wearing a protective mask during dusty roadside or construction work.",
                    },
                }
            )

    # 2. UV Index Exposure Rule (> 8)
    if "uv_index" in peak_summary:
        max_uv = peak_summary["uv_index"]["max_val"]
        peak_time = peak_summary["uv_index"]["peak_time"]

        if max_uv > thresholds["uv_high"]:
            alerts.append(
                {
                    "category": "UV Exposure",
                    "severity": "HIGH",
                    "trigger_value": f"UV Index {max_uv:.1f}",
                    "peak_time": peak_time,
                    "messages": {
                        "general_public": f"Very high UV radiation expected (peak UV {max_uv:.1f} around {peak_time}). Use SPF 30+ sunscreen, sunglasses, and seek shade between 11:00 AM and 3:00 PM.",
                        "sensitive_groups": f"Strong midday sun (UV {max_uv:.1f}). Keep children and elderly adults out of direct midday sunlight to prevent sunburn and skin/eye irritation.",
                        "outdoor_workers": f"High UV exposure (UV {max_uv:.1f}). Wear full-sleeve breathable clothing, a wide-brimmed hat/cap, and UV-protective eyewear.",
                    },
                }
            )

    # 3. Extreme Heat / Temperature Rule (> 40°C)
    if "temperature" in peak_summary:
        max_temp = peak_summary["temperature"]["max_val"]
        peak_time = peak_summary["temperature"]["peak_time"]

        if max_temp > thresholds["temp_heat"]:
            alerts.append(
                {
                    "category": "Extreme Heat",
                    "severity": "HIGH",
                    "trigger_value": f"{max_temp:.1f}°C",
                    "peak_time": peak_time,
                    "messages": {
                        "general_public": f"Extreme heat alert for Karachi (peak {max_temp:.1f}°C around {peak_time}). Stay hydrated, wear light cotton clothes, and avoid unnecessary afternoon travel.",
                        "sensitive_groups": f"Dangerous heat levels ({max_temp:.1f}°C) for elderly individuals, infants, and heart/respiratory patients. Stay in cool ventilated rooms and drink fluids regularly.",
                        "outdoor_workers": f"Heatstroke hazard ({max_temp:.1f}°C). Reschedule heavy physical labor to early morning/evening, rest in shade every 30 minutes, and drink water/ORS.",
                    },
                }
            )

    # 4. Heavy Rain / High Rain Probability Rule
    max_rain_prob = peak_summary.get("rain_probability", {}).get("max_val", 0.0)
    max_precip_mm = peak_summary.get("precipitation_mm", {}).get("max_val", 0.0)
    rain_peak_time = peak_summary.get("rain_probability", {}).get("peak_time", "N/A")

    if max_rain_prob >= thresholds["rain_prob_high"] or max_precip_mm >= thresholds["precip_mm_heavy"]:
        alerts.append(
            {
                "category": "Rainfall & Wet Weather",
                "severity": "MODERATE",
                "trigger_value": f"{max_rain_prob:.0f}% prob / {max_precip_mm:.1f} mm",
                "peak_time": rain_peak_time,
                "messages": {
                    "general_public": f"Rain expected in Karachi (up to {max_rain_prob:.0f}% probability / {max_precip_mm:.1f} mm around {rain_peak_time}). Carry an umbrella and watch for slippery roads or waterlogging.",
                    "sensitive_groups": f"Wet and humid weather ahead ({max_rain_prob:.0f}% rain chance). Elderly citizens and children should avoid waterlogged streets and sudden temperature drops.",
                    "outdoor_workers": f"Rain advisory ({max_rain_prob:.0f}% probability). Secure electrical equipment, wear non-slip footwear, and pause open-air electrical or height work during showers.",
                },
            }
        )

    # 5. Strong Wind Rule (>= 35 km/h)
    if "wind_speed" in peak_summary:
        max_wind = peak_summary["wind_speed"]["max_val"]
        peak_time = peak_summary["wind_speed"]["peak_time"]

        if max_wind >= thresholds["wind_speed_high"]:
            alerts.append(
                {
                    "category": "Strong Wind",
                    "severity": "MODERATE",
                    "trigger_value": f"{max_wind:.1f} km/h",
                    "peak_time": peak_time,
                    "messages": {
                        "general_public": f"Strong winds forecast in Karachi (up to {max_wind:.1f} km/h around {peak_time}). Secure loose balcony items and drive carefully on open coastal roads.",
                        "sensitive_groups": f"Gusty winds ({max_wind:.1f} km/h) may kick up dust. Asthma and allergy sufferers should keep windows shut and carry medication.",
                        "outdoor_workers": f"High wind caution ({max_wind:.1f} km/h). Exercise extra safety on scaffolding, cranes, billboards, and roadside sites.",
                    },
                }
            )

    return alerts


if __name__ == "__main__":
    print("=== Day 9 Step 4: Running Karachi Weather & AQI Alert Rules ===")
    df_fc = pd.read_csv(FORECAST_PATH)
    triggered = evaluate_alerts(df_fc)

    if not triggered:
        print("No severe alerts triggered for the next 24 hours. All metrics are within safe thresholds.")
    else:
        print(f"Triggered {len(triggered)} alert(s):\n")
        for idx, alert in enumerate(triggered, 1):
            print(f"[{idx}] {alert['category']} ({alert['severity']}) — Peak: {alert['trigger_value']} at {alert['peak_time']}")
            for audience, msg in alert["messages"].items():
                print(f"    - {audience}: {msg}")
            print()
