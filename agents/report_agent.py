import json
import os
import time
from datetime import datetime, timezone
import pandas as pd
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORECAST_CSV = os.path.join(ROOT_DIR, "app", "data", "latest_forecast.csv")
ALERTS_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_alerts.json")
CALL_LOG_CSV = os.path.join(ROOT_DIR, "app", "data", "agent_call_log.csv")

DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

def _deg_to_compass(deg: float) -> str:
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return dirs[int((deg + 11.25) // 22.5) % 16]

def extract_forecast_summary(forecast_df: pd.DataFrame) -> dict:
    """Compute exact summary statistics from the 24-hour forecast table."""
    pivot = forecast_df.pivot(index="timestamp", columns="metric", values="forecast").sort_index()
    wind_dir_avg = float(pivot["wind_direction"].mean())
    return {
        "start_time": str(pivot.index.min()),
        "end_time": str(pivot.index.max()),
        "temp_min": float(pivot["temperature"].min()),
        "temp_max": float(pivot["temperature"].max()),
        "temp_mean": float(pivot["temperature"].mean()),
        "aqi_min": float(pivot["aqi"].min()),
        "aqi_max": float(pivot["aqi"].max()),
        "aqi_mean": float(pivot["aqi"].mean()),
        "hum_min": float(pivot["humidity"].min()),
        "hum_max": float(pivot["humidity"].max()),
        "hum_mean": float(pivot["humidity"].mean()),
        "uv_max": float(pivot["uv_index"].max()),
        "rain_prob_max": float(pivot["rain_probability"].max()),
        "precip_total": float(pivot["precipitation_mm"].sum()),
        "wind_mean": float(pivot["wind_speed"].mean()),
        "wind_max": float(pivot["wind_speed"].max()),
        "wind_dir_avg": wind_dir_avg,
        "wind_compass": _deg_to_compass(wind_dir_avg),
    }

def build_weather_prompt(forecast_df: pd.DataFrame, alerts: list[dict]) -> str:
    """Build a strict, fact-grounded prompt with exact numbers so the LLM does not hallucinate."""
    s = extract_forecast_summary(forecast_df)

    if alerts:
        alerts_lines = "\n".join(
            f"- {a['category']} ({a['severity']}): Peak {a['trigger_value']} at {a['peak_time']}"
            for a in alerts
        )
    else:
        alerts_lines = "- None (all weather and air quality metrics remain within safe thresholds)."

    return f"""Write a short, clear, news-style weather and air quality briefing (120-160 words) for Karachi, Pakistan covering the 24-hour forecast window from {s['start_time']} to {s['end_time']}.

Use ONLY the exact verified figures provided below. Do NOT invent, round differently, or assume any numbers outside this list:
- Temperature: Min {s['temp_min']:.1f}°C, Max {s['temp_max']:.1f}°C, Average {s['temp_mean']:.1f}°C
- US Air Quality Index (AQI): Min {s['aqi_min']:.0f}, Max {s['aqi_max']:.0f}, Average {s['aqi_mean']:.0f}
- Relative Humidity: Min {s['hum_min']:.0f}%, Max {s['hum_max']:.0f}%, Average {s['hum_mean']:.0f}%
- Peak UV Index: {s['uv_max']:.1f}
- Rain Probability (Max): {s['rain_prob_max']:.0f}% | Total Expected Precipitation: {s['precip_total']:.2f} mm
- Wind Speed: Average {s['wind_mean']:.1f} km/h, Peak {s['wind_max']:.1f} km/h | Prevailing Direction: {s['wind_dir_avg']:.0f}° ({s['wind_compass']})
- Active Health & Weather Alerts:
{alerts_lines}

Structure the briefing in 2 concise paragraphs:
1. Overall 24-hour temperature, sky/UV, humidity, wind, and rain outlook for Karachi.
2. Air quality summary and actionable health guidance based on the active alerts above."""

def build_fallback_report(forecast_df: pd.DataFrame, alerts: list[dict]) -> str:
    """Deterministic f-string template report used when Groq API is unavailable, times out, or returns empty."""
    s = extract_forecast_summary(forecast_df)

    if alerts:
        alert_summary = "; ".join(
            f"{a['category']} ({a['severity']}, peak {a['trigger_value']} around {a['peak_time']})"
            for a in alerts
        )
        health_note = f"Active advisories for Karachi: {alert_summary}. Sensitive groups and outdoor workers should take recommended precautions."
    else:
        health_note = "No severe weather or air quality alerts are active; conditions remain within safe thresholds across Karachi."

    return (
        f"Over the next 24 hours in Karachi ({s['start_time']} to {s['end_time']}), expect a high of "
        f"{s['temp_max']:.1f}°C and a low of {s['temp_min']:.1f}°C (average {s['temp_mean']:.1f}°C), with "
        f"relative humidity averaging {s['hum_mean']:.0f}% and peak UV index reaching {s['uv_max']:.1f}. "
        f"Winds will average {s['wind_mean']:.1f} km/h (gusting up to {s['wind_max']:.1f} km/h) from the "
        f"{s['wind_compass']} ({s['wind_dir_avg']:.0f}°), with maximum rain probability at {s['rain_prob_max']:.0f}% "
        f"({s['precip_total']:.2f} mm expected).\n\n"
        f"US Air Quality Index (AQI) is forecast to average {s['aqi_mean']:.0f} and peak at {s['aqi_max']:.0f}. "
        f"{health_note}"
    )

def log_llm_call(
    prompt: str,
    response: str,
    latency: float,
    status: str,
    error: str = "",
    log_path: str = CALL_LOG_CSV,
) -> None:
    """Append every LLM call record to data/agent_call_log.csv without overwriting previous entries."""
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    record = pd.DataFrame(
        [
            {
                "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00"),
                "prompt": prompt,
                "response": response,
                "latency": round(float(latency), 3),
                "status": status,
                "error": error,
            }
        ]
    )
    file_exists = os.path.exists(log_path) and os.path.getsize(log_path) > 0
    record.to_csv(log_path, mode="a", header=not file_exists, index=False)

def generate_weather_report(
    forecast_df: pd.DataFrame,
    alerts: list[dict],
    model: str = DEFAULT_GROQ_MODEL,
    timeout_sec: float = 15.0,
) -> tuple[str, str]:
    """
    Generate a news-style Karachi weather briefing via Groq API with 15s timeout,
    logging every attempt (time, prompt, response, latency, status, error) to
    data/agent_call_log.csv and falling back cleanly on failure.
    Returns: (report_text, source) where source is 'groq' or 'fallback'.
    """
    prompt = build_weather_prompt(forecast_df, alerts)
    api_key = (os.getenv("GROQ_API_KEY") or "").strip()

    if not api_key:
        err_msg = "GROQ_API_KEY missing from environment"
        log_llm_call(prompt=prompt, response="", latency=0.0, status="failed", error=err_msg)
        return build_fallback_report(forecast_df, alerts), "fallback"

    t0 = time.perf_counter()
    try:
        client = Groq(api_key=api_key, timeout=timeout_sec, max_retries=1)

        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a factual meteorological news anchor for Karachi. Never invent numbers not present in the user prompt.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=2000,
            reasoning_effort="low",
        )
        latency = time.perf_counter() - t0
        content = (response.choices[0].message.content or "").strip()

        if not content:
            err_msg = "Empty response content returned by Groq API"
            log_llm_call(prompt=prompt, response="", latency=latency, status="failed", error=err_msg)
            return build_fallback_report(forecast_df, alerts), "fallback"

        log_llm_call(prompt=prompt, response=content, latency=latency, status="success", error="")
        return content, "groq"

    except Exception as exc:
        latency = time.perf_counter() - t0
        err_msg = f"{type(exc).__name__}: {exc} | cause: {repr(exc.__cause__)}"
        log_llm_call(prompt=prompt, response="", latency=latency, status="failed", error=err_msg)
        return build_fallback_report(forecast_df, alerts), "fallback"

if __name__ == "__main__":
    print("=== Day 11 Step 4: Testing Report Agent + Call Logging ===\n")
    df_fc = pd.read_csv(FORECAST_CSV)
    with open(ALERTS_JSON, "r", encoding="utf-8") as f:
        alerts_payload = json.load(f)

    report_text, source = generate_weather_report(df_fc, alerts_payload.get("alerts", []))
    print(f"Report Source: {source.upper()}\n")
    print(report_text)

    log_df = pd.read_csv(CALL_LOG_CSV)
    print(f"\n=== Logged to {CALL_LOG_CSV} (Total Entries: {len(log_df)}) ===")
    print(log_df[["time", "latency", "status", "error"]].tail(3).to_string(index=False))
