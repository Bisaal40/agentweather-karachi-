import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, TypedDict
import pandas as pd
from langgraph.graph import END, START, StateGraph

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from agents.alert import evaluate_alerts
from pipelines.forecast import INFERENCE_PATH, generate_24h_forecast

APP_DATA_DIR = os.path.join(ROOT_DIR, "app", "data")
LATEST_FORECAST_CSV = os.path.join(APP_DATA_DIR, "latest_forecast.csv")
LATEST_ALERTS_JSON = os.path.join(APP_DATA_DIR, "latest_alerts.json")

class WeatherAgentState(TypedDict):
    features: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    alerts: list[dict[str, Any]]

def forecast_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> forecast_node] Generating +24h forecast...")
    if not state.get("features") and os.path.exists(INFERENCE_PATH):
        df_feat = pd.read_csv(INFERENCE_PATH)
        features_records = df_feat.to_dict(orient="records")
    else:
        features_records = state.get("features", [])

    forecast_df = generate_24h_forecast()

    # Save deployment-ready snapshot to app/data/latest_forecast.csv
    os.makedirs(APP_DATA_DIR, exist_ok=True)
    forecast_df.to_csv(LATEST_FORECAST_CSV, index=False)
    print(f"[LangGraph -> forecast_node] Saved dashboard snapshot: {LATEST_FORECAST_CSV}")

    return {
        "features": features_records,
        "forecast": forecast_df.to_dict(orient="records"),
    }

def alert_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> alert_node] Evaluating alert rules...")
    forecast_df = pd.DataFrame(state["forecast"])
    triggered_alerts = evaluate_alerts(forecast_df)

    # Save deployment-ready alerts snapshot to app/data/latest_alerts.json
    os.makedirs(APP_DATA_DIR, exist_ok=True)
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00"),
        "alert_count": len(triggered_alerts),
        "alerts": triggered_alerts,
    }
    with open(LATEST_ALERTS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"[LangGraph -> alert_node] Saved dashboard alerts: {LATEST_ALERTS_JSON}")

    return {"alerts": triggered_alerts}

def build_weather_graph():
    builder = StateGraph(WeatherAgentState)
    builder.add_node("forecast_node", forecast_node)
    builder.add_node("alert_node", alert_node)

    builder.add_edge(START, "forecast_node")
    builder.add_edge("forecast_node", "alert_node")
    builder.add_edge("alert_node", END)

    return builder.compile()

weather_agent_app = build_weather_graph()

if __name__ == "__main__":
    final_state = weather_agent_app.invoke({"features": [], "forecast": [], "alerts": []})
    print(f"\nDone! Generated {len(final_state['forecast'])} forecast rows and {len(final_state['alerts'])} alert(s).")
