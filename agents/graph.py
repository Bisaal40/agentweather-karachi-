import os
import sys
from typing import Any, TypedDict
import pandas as pd
from langgraph.graph import END, START, StateGraph

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from agents.alert import evaluate_alerts
from pipelines.forecast import INFERENCE_PATH, generate_24h_forecast


# 1. Shared State Dictionary across LangGraph nodes
class WeatherAgentState(TypedDict):
    features: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    alerts: list[dict[str, Any]]


# 2. Node 1: Generate +24h forecasts & append to ledger
def forecast_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> forecast_node] Loading latest 24 features and generating +24h forecast...")
    if not state.get("features") and os.path.exists(INFERENCE_PATH):
        df_feat = pd.read_csv(INFERENCE_PATH)
        features_records = df_feat.to_dict(orient="records")
    else:
        features_records = state.get("features", [])

    forecast_df = generate_24h_forecast()
    forecast_records = forecast_df.to_dict(orient="records")

    return {
        "features": features_records,
        "forecast": forecast_records,
    }


# 3. Node 2: Evaluate deterministic alert rules on generated forecast
def alert_node(state: WeatherAgentState) -> dict[str, Any]:
    print("[LangGraph -> alert_node] Evaluating Karachi weather & AQI alert rules...")
    forecast_df = pd.DataFrame(state["forecast"])
    triggered_alerts = evaluate_alerts(forecast_df)
    return {"alerts": triggered_alerts}


# 4. Build and compile StateGraph: START -> forecast_node -> alert_node -> END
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
    print("=== Day 9 Step 6: End-to-End LangGraph Agent Test & Sanity Check ===\n")
    initial_state: WeatherAgentState = {
        "features": [],
        "forecast": [],
        "alerts": [],
    }

    final_state = weather_agent_app.invoke(initial_state)

    fc_df = pd.DataFrame(final_state["forecast"])
    pivot_fc = fc_df.pivot(index="timestamp", columns="metric", values="forecast")

    print("\n=== 24-Hour Karachi Forecast Table (All 8 Metrics) ===")
    print(pivot_fc.to_string())

    print("\n=== Physical Range Sanity Summary (Next 24 Hours) ===")
    for col in pivot_fc.columns:
        print(f"  {col:<18}: min={pivot_fc[col].min():.2f} | mean={pivot_fc[col].mean():.2f} | max={pivot_fc[col].max():.2f}")

    print(f"\n=== Triggered Alerts ({len(final_state['alerts'])}) ===")
    if not final_state["alerts"]:
        print("  No severe alerts triggered (all metrics within safe thresholds).")
    else:
        for idx, alert in enumerate(final_state["alerts"], 1):
            print(f"  [{idx}] {alert['category']} ({alert['severity']}) — {alert['trigger_value']} at {alert['peak_time']}")
            for audience, msg in alert["messages"].items():
                print(f"      - {audience}: {msg}")
