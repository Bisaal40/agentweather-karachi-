import json
import os
import shutil
import sys
from datetime import datetime, timezone
from typing import Any, TypedDict
import pandas as pd
from langgraph.graph import END, START, StateGraph

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from agents.alert import evaluate_alerts
from agents.report_agent import generate_weather_report
from pipelines.forecast import INFERENCE_PATH, generate_24h_forecast

APP_DATA_DIR = os.path.join(ROOT_DIR, "app", "data")
LATEST_FORECAST_CSV = os.path.join(APP_DATA_DIR, "latest_forecast.csv")
LATEST_ALERTS_JSON = os.path.join(APP_DATA_DIR, "latest_alerts.json")
LATEST_REPORT_JSON = os.path.join(APP_DATA_DIR, "latest_report.json")

class WeatherAgentState(TypedDict):
    features: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    alerts: list[dict[str, Any]]
    report: str
    report_source: str

def forecast_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> forecast_node] Generating +24h forecast...")
    if not state.get("features") and os.path.exists(INFERENCE_PATH):
        df_feat = pd.read_csv(INFERENCE_PATH)
        features_records = df_feat.to_dict(orient="records")
    else:
        features_records = state.get("features", [])

    forecast_df = generate_24h_forecast()

    os.makedirs(APP_DATA_DIR, exist_ok=True)
    forecast_df.to_csv(LATEST_FORECAST_CSV, index=False)
    ROOT_LEDGER_CSV = os.path.join(ROOT_DIR, "data", "forecast_ledger.csv")
    APP_LEDGER_CSV = os.path.join(APP_DATA_DIR, "forecast_ledger.csv")
    if os.path.exists(ROOT_LEDGER_CSV):
        shutil.copy2(ROOT_LEDGER_CSV, APP_LEDGER_CSV)

    return {
        "features": features_records,
        "forecast": forecast_df.to_dict(orient="records"),
    }

def alert_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> alert_node] Evaluating alert rules...")
    forecast_df = pd.DataFrame(state["forecast"])
    triggered_alerts = evaluate_alerts(forecast_df)

    os.makedirs(APP_DATA_DIR, exist_ok=True)
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00"),
        "alert_count": len(triggered_alerts),
        "alerts": triggered_alerts,
    }
    with open(LATEST_ALERTS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    return {"alerts": triggered_alerts}

LATEST_REPORT_TXT = os.path.join(APP_DATA_DIR, "latest_report.txt")
ROOT_CALL_LOG_CSV = os.path.join(ROOT_DIR, "data", "agent_call_log.csv")
APP_CALL_LOG_CSV = os.path.join(APP_DATA_DIR, "agent_call_log.csv")

def report_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> report_node] Generating Karachi weather news briefing...")
    forecast_df = pd.DataFrame(state["forecast"])
    alerts_list = state.get("alerts", [])
    if os.path.exists(APP_CALL_LOG_CSV) and not os.path.exists(ROOT_CALL_LOG_CSV):
                 os.makedirs(os.path.dirname(ROOT_CALL_LOG_CSV), exist_ok=True)
                 shutil.copy2(APP_CALL_LOG_CSV, ROOT_CALL_LOG_CSV)

    report_text, source = generate_weather_report(forecast_df, alerts_list)

    os.makedirs(APP_DATA_DIR, exist_ok=True)
    # 1. Save plain text report to app/data/latest_report.txt
    with open(LATEST_REPORT_TXT, "w", encoding="utf-8") as f:
        f.write(report_text)

    # 2. Save metadata JSON to app/data/latest_report.json
    report_payload = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00"),
        "source": source,
        "report": report_text,
    }
    with open(LATEST_REPORT_JSON, "w", encoding="utf-8") as f:
        json.dump(report_payload, f, indent=2)

    # 3. Copy latest call log snapshot to app/data/agent_call_log.csv for Streamlit Cloud
    if os.path.exists(ROOT_CALL_LOG_CSV):
        shutil.copy2(ROOT_CALL_LOG_CSV, APP_CALL_LOG_CSV)

    return {
        "report": report_text,
        "report_source": source,
    }

def build_weather_graph():
    builder = StateGraph(WeatherAgentState)
    builder.add_node("forecast_node", forecast_node)
    builder.add_node("alert_node", alert_node)
    builder.add_node("report_node", report_node)

    builder.add_edge(START, "forecast_node")
    builder.add_edge("forecast_node", "alert_node")
    builder.add_edge("alert_node", "report_node")
    builder.add_edge("report_node", END)

    return builder.compile()

weather_agent_app = build_weather_graph()

if __name__ == "__main__":
    print("=== Day 11 Step 5: Running Full LangGraph Pipeline (Forecast -> Alert -> Report) ===\n")
    initial_state: WeatherAgentState = {
        "features": [],
        "forecast": [],
        "alerts": [],
        "report": "",
        "report_source": "",
    }
    final_state = weather_agent_app.invoke(initial_state)

    print(f"\n=== LangGraph Complete | Report Source: {final_state['report_source'].upper()} ===")
    print(final_state["report"])
