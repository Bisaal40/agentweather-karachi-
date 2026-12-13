import html
import json
import os
import re

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AgentWeather: Karachi",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# Paths (unchanged)
# ----------------------------------------------------------------------------
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORECAST_CSV = os.path.join(ROOT_DIR, "app", "data", "latest_forecast.csv")
ALERTS_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_alerts.json")
REPORT_TXT = os.path.join(ROOT_DIR, "app", "data", "latest_report.txt")
REPORT_JSON = os.path.join(ROOT_DIR, "app", "data", "latest_report.json")
APP_CALL_LOG_CSV = os.path.join(ROOT_DIR, "app", "data", "agent_call_log.csv")
ROOT_CALL_LOG_CSV = os.path.join(ROOT_DIR, "data", "agent_call_log.csv")
RESULTS_CSV = os.path.join(ROOT_DIR, "reports", "model_results.csv")
FIG_DIR = os.path.join(ROOT_DIR, "figures")

# ----------------------------------------------------------------------------
# Theme tokens
# ----------------------------------------------------------------------------
INK = "#0F2A3D"
MUTED = "#5B7285"
LINE = "#DCE9F1"
SKY = "#0EA5E9"
TEAL = "#14B8A6"

AQI_BANDS = [
    (50, "Good", "#22C55E"),
    (100, "Moderate", "#EAB308"),
    (150, "Unhealthy for sensitive groups", "#F97316"),
    (200, "Unhealthy", "#EF4444"),
    (300, "Very unhealthy", "#A855F7"),
    (10_000, "Hazardous", "#9F1239"),
]
UV_BANDS = [
    (2.9, "Low", "#22C55E"),
    (5.9, "Moderate", "#EAB308"),
    (7.9, "High", "#F97316"),
    (10.9, "Very high", "#EF4444"),
    (100, "Extreme", "#A855F7"),
]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp, button, input, select, textarea {
  font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp { background: linear-gradient(180deg, #E6F4FB 0%, #F1F7FB 340px); color: #0F2A3D; }
header[data-testid="stHeader"], #MainMenu, footer { display: none !important; }
.block-container { max-width: 1180px; padding-top: 84px !important; padding-bottom: 48px; }
h1, h2, h3, h4 { letter-spacing: -0.01em; color: #0F2A3D; }

/* ---------- Navbar ---------- */
.aw-nav {
  position: fixed; top: 0; left: 0; right: 0; height: 60px; z-index: 999;
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 28px; background: rgba(255,255,255,.92);
  backdrop-filter: blur(10px); border-bottom: 1px solid #DCE9F1;
}
.aw-brand { display: flex; align-items: center; gap: 10px; font-size: 17px; font-weight: 700; color: #0F2A3D; }
.aw-logo {
  width: 32px; height: 32px; border-radius: 9px; display: grid; place-items: center;
  background: linear-gradient(135deg, #38BDF8, #14B8A6); font-size: 17px;
}
.aw-nav-right { display: flex; align-items: center; gap: 14px; font-size: 13px; color: #5B7285; font-weight: 500; }
.aw-live { display: inline-flex; align-items: center; gap: 6px; background: #E6FAF6; color: #0F766E; padding: 5px 11px; border-radius: 999px; font-weight: 600; }
.aw-live i { width: 7px; height: 7px; border-radius: 50%; background: #14B8A6; display: inline-block; }

/* ---------- Tabs as nav pills ---------- */
div[data-baseweb="tab-list"] {
  gap: 6px; background: #fff; padding: 6px; border-radius: 14px;
  border: 1px solid #DCE9F1; width: fit-content; margin-bottom: 18px;
}
button[data-baseweb="tab"] {
  height: 40px; padding: 0 18px; border-radius: 10px; background: transparent;
  font-weight: 600; font-size: 14px; color: #5B7285;
}
button[data-baseweb="tab"][aria-selected="true"] { background: #0EA5E9; color: #fff; }
button[data-baseweb="tab"]:hover { color: #0F2A3D; }
button[data-baseweb="tab"][aria-selected="true"]:hover { color: #fff; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display: none; }

/* ---------- Alert banner ---------- */
.aw-banner {
  display: flex; align-items: center; gap: 16px; padding: 16px 20px; border-radius: 16px;
  margin-bottom: 18px; border: 1px solid; }
.aw-banner .ic { font-size: 28px; }
.aw-banner b { font-size: 16px; display: block; }
.aw-banner span { font-size: 14px; opacity: .9; }
.aw-banner.ok   { background: #E7FAF1; border-color: #A7EBCB; color: #065F46; }
.aw-banner.mod  { background: #FFF6E0; border-color: #FBD98A; color: #8A4B00; }
.aw-banner.high { background: #FEECEC; border-color: #F7B4B4; color: #9B1C1C; }

/* ---------- Hero ---------- */
.aw-hero {
  background: linear-gradient(135deg, #0EA5E9 0%, #14B8A6 100%); color: #fff;
  border-radius: 22px; padding: 28px 30px; height: 100%; min-height: 330px;
  display: flex; flex-direction: column; justify-content: space-between;
}
.aw-hero .loc { font-size: 14px; font-weight: 600; opacity: .92; }
.aw-hero .main { display: flex; align-items: center; gap: 18px; margin: 10px 0; }
.aw-hero .icon { font-size: 76px; line-height: 1; }
.aw-hero .temp { font-size: 76px; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }
.aw-hero .cond { font-size: 20px; font-weight: 600; }
.aw-hero .sub { font-size: 14px; opacity: .9; margin-top: 2px; }
.aw-hero .pills { display: flex; gap: 10px; flex-wrap: wrap; }
.aw-hero .pill { background: rgba(255,255,255,.2); border-radius: 12px; padding: 8px 14px; font-size: 13px; font-weight: 600; }

/* ---------- Report card ---------- */
.aw-report { background: #fff; border: 1px solid #DCE9F1; border-radius: 22px; padding: 26px 30px; height: 100%; min-height: 330px; box-sizing: border-box; text-align: left; }
.aw-report .head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; gap: 10px; flex-wrap: wrap; }
.aw-report .ttl { display: flex; align-items: center; gap: 12px; }
.aw-report .ic { width: 36px; height: 36px; border-radius: 10px; background: #E8F4FC; display: grid; place-items: center; font-size: 18px; flex: 0 0 auto; }
.aw-report h3 { margin: 0; padding: 0; font-size: 18px; font-weight: 700; line-height: 1.2; }
.aw-tag { font-size: 12px; font-weight: 600; background: #E8F4FC; color: #0369A1; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }
.aw-report p { font-size: 15px; line-height: 1.7; color: #1F3B50; margin: 0 0 14px; padding: 0; width: 100%; max-width: none; text-align: left; }
.aw-report p:last-of-type { margin-bottom: 0; }
.aw-report .stamp { font-size: 12px; color: #5B7285; margin-top: 16px; padding-top: 12px; border-top: 1px solid #E6F0F6; }

/* ---------- Section titles ---------- */
.aw-h { font-size: 18px; font-weight: 700; margin: 26px 0 12px; display: flex; align-items: baseline; gap: 10px; }
.aw-h small { font-size: 13px; font-weight: 500; color: #5B7285; }

/* ---------- Hourly strip ---------- */
.aw-strip { display: flex; gap: 10px; overflow-x: auto; padding: 4px 2px 10px; }
.aw-hr {
  flex: 0 0 auto; width: 84px; background: #fff; border: 1px solid #DCE9F1; border-radius: 16px;
  padding: 12px 6px; text-align: center; }
.aw-hr.now { background: #0EA5E9; color: #fff; border-color: #0EA5E9; }
.aw-hr .t { font-size: 12px; font-weight: 600; color: #5B7285; }
.aw-hr.now .t { color: #E0F4FF; }
.aw-hr .i { font-size: 26px; margin: 6px 0 2px; }
.aw-hr .d { font-size: 17px; font-weight: 700; }
.aw-hr .r { font-size: 12px; font-weight: 600; color: #0284C7; margin-top: 2px; }
.aw-hr.now .r { color: #fff; }

/* ---------- Metric tiles ---------- */
.aw-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
@media (max-width: 1000px) { .aw-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 520px) { .aw-grid { grid-template-columns: 1fr; } }
.aw-tile { background: #fff; border: 1px solid #DCE9F1; border-radius: 20px; padding: 20px 18px 16px;
  display: flex; flex-direction: column; align-items: center; text-align: center; }
.aw-tile .top { display: flex; flex-direction: column; align-items: center; gap: 4px; font-size: 13px; font-weight: 600; color: #5B7285; }
.aw-tile .top .ico { font-size: 24px; line-height: 1; }
.aw-tile .val { font-size: 36px; font-weight: 700; letter-spacing: -0.02em; margin: 8px 0 6px; color: #0F2A3D; line-height: 1.1; }
.aw-tile .val small { font-size: 15px; font-weight: 600; color: #5B7285; margin-left: 3px; }
.aw-tile .status { font-size: 12.5px; font-weight: 700; display: inline-block; padding: 4px 12px; border-radius: 999px; margin-bottom: 14px; }
.aw-tile .vis { width: 100%; min-height: 84px; display: flex; align-items: center; justify-content: center; }
.aw-tile .foot { font-size: 12px; color: #5B7285; margin-top: auto; padding-top: 12px; font-weight: 500; line-height: 1.4; }
.aw-scale { position: relative; height: 10px; border-radius: 999px; width: 100%; }
.aw-scale .dot { position: absolute; top: 50%; width: 18px; height: 18px; border-radius: 50%; background: #fff; border: 4px solid #0F2A3D; transform: translate(-50%, -50%); box-shadow: 0 1px 4px rgba(0,0,0,.25); }
.aw-bar { height: 10px; border-radius: 999px; background: #E6F0F6; overflow: hidden; width: 100%; }
.aw-bar > div { height: 100%; border-radius: 999px; }

/* ---------- Alert cards ---------- */
.aw-alert { background: #fff; border: 1px solid #DCE9F1; border-left: 8px solid; border-radius: 18px; padding: 20px 22px; margin-bottom: 16px; }
.aw-alert.MODERATE { border-left-color: #F59E0B; }
.aw-alert.HIGH { border-left-color: #EF4444; }
.aw-alert .hd { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-bottom: 14px; }
.aw-alert .em { font-size: 30px; }
.aw-alert .ttl { font-size: 18px; font-weight: 700; }
.aw-sev { font-size: 12px; font-weight: 700; padding: 4px 11px; border-radius: 999px; }
.aw-sev.MODERATE { background: #FEF3C7; color: #92400E; }
.aw-sev.HIGH { background: #FEE2E2; color: #991B1B; }
.aw-alert .meta { margin-left: auto; text-align: right; font-size: 13px; color: #5B7285; }
.aw-alert .meta b { display: block; font-size: 20px; color: #0F2A3D; }
.aw-aud { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; }
.aw-aud > div { background: #F4F9FC; border-radius: 14px; padding: 14px 16px; font-size: 14px; line-height: 1.55; color: #1F3B50; }
.aw-aud h5 { margin: 0 0 6px; font-size: 14px; font-weight: 700; color: #0F2A3D; }

/* ---------- Native widgets ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] { background: #fff; border-radius: 18px; border-color: #DCE9F1; }
div[data-testid="stExpander"] { background: #fff; border-radius: 16px; border: 1px solid #DCE9F1; }
img { border-radius: 12px; }

@media (max-width: 720px) {
  .aw-nav { padding: 0 14px; } .aw-nav-right .loc-txt { display: none; }
  .aw-hero .temp, .aw-hero .icon { font-size: 56px; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Data loading (unchanged)
# ----------------------------------------------------------------------------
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


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def deg_to_compass(deg: float) -> str:
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return dirs[int((deg + 11.25) // 22.5) % 16]


def band(value: float, bands):
    for limit, label, color in bands:
        if value <= limit:
            return label, color
    return bands[-1][1], bands[-1][2]


def h(markup: str) -> None:
    """Render HTML safely (strips indentation so Markdown never treats it as code)."""
    st.markdown("\n".join(line.strip() for line in markup.strip().splitlines()), unsafe_allow_html=True)


def condition(row) -> tuple[str, str]:
    hour = row.name.hour
    day = 6 <= hour < 18
    if row["rain_probability"] >= 60 or row["precipitation_mm"] >= 1:
        return "🌧️", "Rainy"
    if row["rain_probability"] >= 30:
        return "🌦️", "Chance of rain"
    if row["wind_speed"] >= 35:
        return "💨", "Windy"
    return ("☀️", "Sunny") if day else ("🌙", "Clear night")


def tint(color: str) -> str:
    return f"background:{color}22;color:{color};"


def fmt_time(ts: str) -> str:
    try:
        return pd.to_datetime(ts).strftime("%I:%M %p, %d %b").lstrip("0")
    except Exception:
        return str(ts)



def humanize_times(text: str) -> str:
    """Turn 2026-12-13 23:00:00+05:00 into 11:00 PM, 13 Dec."""
    return re.sub(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}", lambda m: fmt_time(m.group(0)), text)


def fmt_updated(ts: str) -> str:
    try:
        return pd.to_datetime(ts, utc=True).tz_convert("Asia/Karachi").strftime("%I:%M %p, %d %b").lstrip("0") + " PKT"
    except Exception:
        return str(ts)


def ring(pct: float, color: str, label: str) -> str:
    c = 2 * 3.14159 * 34
    dash = max(0, min(100, pct)) / 100 * c
    return (
        f'<svg class="aw-ring" width="84" height="84" viewBox="0 0 84 84">'
        f'<circle cx="42" cy="42" r="34" fill="none" stroke="#E6F0F6" stroke-width="9"/>'
        f'<circle cx="42" cy="42" r="34" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" '
        f'stroke-dasharray="{dash:.1f} {c:.1f}" transform="rotate(-90 42 42)"/>'
        f'<text x="42" y="47" text-anchor="middle" font-size="15" font-weight="700" fill="{INK}" '
        f'font-family="Inter,sans-serif">{label}</text></svg>'
    )


def scale(pos_pct: float, stops: str) -> str:
    pos = max(2, min(98, pos_pct))
    return f'<div class="aw-scale" style="background:linear-gradient(90deg,{stops})"><div class="dot" style="left:{pos}%"></div></div>'


AQI_STOPS = "#22C55E 0%,#22C55E 16%,#EAB308 22%,#EAB308 32%,#F97316 38%,#F97316 48%,#EF4444 54%,#EF4444 64%,#A855F7 72%,#9F1239 100%"
UV_STOPS = "#22C55E 0%,#22C55E 20%,#EAB308 30%,#EAB308 40%,#F97316 50%,#F97316 62%,#EF4444 72%,#A855F7 100%"


def compass(deg: float) -> str:
    rot = (deg + 180) % 360  # arrow shows where the wind is heading
    return (
        f'<svg class="aw-ring" width="84" height="84" viewBox="0 0 84 84">'
        f'<circle cx="42" cy="42" r="36" fill="#F4F9FC" stroke="#DCE9F1" stroke-width="2"/>'
        f'<g font-size="9" font-weight="700" fill="#5B7285" text-anchor="middle" font-family="Inter,sans-serif">'
        f'<text x="42" y="13">N</text><text x="73" y="45">E</text><text x="42" y="78">S</text><text x="11" y="45">W</text></g>'
        f'<g transform="rotate({rot:.0f} 42 42)"><polygon points="42,18 49,46 42,41 35,46" fill="{SKY}"/>'
        f'<polygon points="42,66 36,50 42,54 48,50" fill="#B6D7EA"/></g></svg>'
    )


def tile(icon, name, value, unit, status, color, visual, foot) -> str:
    return (
        f'<div class="aw-tile"><div class="top"><span class="ico">{icon}</span><span>{name}</span></div>'
        f'<div class="val">{value}<small>{unit}</small></div>'
        f'<span class="status" style="{tint(color)}">{status}</span>'
        f'<div class="vis">{visual}</div>'
        f'<div class="foot">{foot}</div></div>'
    )


def alert_icon(cat: str) -> str:
    c = cat.lower()
    if "air" in c or "aqi" in c:
        return "😷"
    if "uv" in c:
        return "🕶️"
    if "heat" in c or "temp" in c:
        return "🔥"
    if "rain" in c or "precip" in c:
        return "🌧️"
    if "wind" in c:
        return "💨"
    return "⚠️"


def style_chart(chart: alt.Chart) -> alt.Chart:
    return (
        chart.configure(font="Inter")
        .configure_view(strokeWidth=0)
        .configure_axis(grid=True, gridColor="#EAF2F7", domain=False, tickColor="#EAF2F7",
                        labelColor=MUTED, labelFontSize=11)
    )


def metric_chart(df: pd.DataFrame, key: str, color: str, domain=None) -> alt.Chart:
    data = df[[key]].reset_index().rename(columns={key: "value"})
    data["timestamp"] = data["timestamp"].dt.tz_localize(None)  # keep Karachi local time
    y = alt.Y("value:Q", title=None, scale=alt.Scale(domain=domain) if domain else alt.Scale(zero=False))
    x = alt.X("timestamp:T", title=None, axis=alt.Axis(format="%I %p", labelOverlap=True, tickCount=6))
    tip = [alt.Tooltip("timestamp:T", format="%I:%M %p", title="Time"), alt.Tooltip("value:Q", format=".1f", title="Value")]
    base = alt.Chart(data).encode(x=x, y=y, tooltip=tip)
    if key == "wind_direction":
        mark = base.mark_circle(size=60, color=color)
    else:
        grad = alt.Gradient(gradient="linear", stops=[alt.GradientStop(color=color, offset=0),
                                                       alt.GradientStop(color="#FFFFFF00", offset=1)],
                            x1=1, x2=1, y1=0, y2=1)
        mark = base.mark_area(line={"color": color, "strokeWidth": 2.5}, color=grad, interpolate="monotone", opacity=0.35)
    return style_chart(mark.properties(height=190))


# ----------------------------------------------------------------------------
# Navbar
# ----------------------------------------------------------------------------
h("""
<div class="aw-nav">
  <div class="aw-brand"><div class="aw-logo">🌤️</div>AgentWeather: Karachi</div>
  <div class="aw-nav-right"><span class="loc-txt">24.86°N, 67.00°E</span><span class="aw-live"><i></i>24-hour forecast</span></div>
</div>
""")

if not os.path.exists(FORECAST_CSV) or not os.path.exists(ALERTS_JSON):
    st.error("Forecast files not found in `app/data/`. Run `python agents/graph.py` first to generate them.")
    st.stop()

forecast_df = load_forecast(FORECAST_CSV)
alerts_data = load_alerts(ALERTS_JSON)
report_text, report_source = load_text_report(REPORT_TXT, REPORT_JSON)
call_log_df = load_call_log(APP_CALL_LOG_CSV, ROOT_CALL_LOG_CSV)
triggered_alerts = alerts_data.get("alerts", [])

pivot_df = forecast_df.pivot(index="timestamp", columns="metric", values="forecast").sort_index()
curr = pivot_df.iloc[0]
nxt = pivot_df.iloc[1] if len(pivot_df) > 1 else curr

tab_forecast, tab_alerts, tab_eda, tab_shap = st.tabs(["Forecast", "Alerts", "EDA", "Model explainability"])

# ============================================================================
# FORECAST
# ============================================================================
with tab_forecast:
    # ---- Alert banner
    if triggered_alerts:
        worst = "high" if any(a.get("severity", "").upper() == "HIGH" for a in triggered_alerts) else "mod"
        names = ", ".join(a.get("category", "Advisory") for a in triggered_alerts)
        n = len(triggered_alerts)
        h(f"""
        <div class="aw-banner {worst}"><div class="ic">{'🚨' if worst == 'high' else '⚠️'}</div>
        <div><b>{n} active alert{'s' if n > 1 else ''} for the next 24 hours</b><span>{html.escape(names)}. Open the Alerts tab for guidance.</span></div></div>
        """)
    else:
        h("""
        <div class="aw-banner ok"><div class="ic">✅</div>
        <div><b>No alerts</b><span>All weather and air quality readings stay within safe limits for the next 24 hours.</span></div></div>
        """)

    # ---- Hero + report
    icon, cond = condition(curr)
    hi, lo = pivot_df["temperature"].max(), pivot_df["temperature"].min()
    col_hero, col_report = st.columns([5, 7], gap="medium")
    with col_hero:
        h(f"""
        <div class="aw-hero">
          <div class="loc">📍 Karachi, Pakistan · {curr.name.strftime('%I:%M %p, %d %b').lstrip('0')}</div>
          <div><div class="main"><div class="icon">{icon}</div><div class="temp">{curr['temperature']:.0f}°</div></div>
          <div class="cond">{cond}</div>
          <div class="sub">High {hi:.0f}° · Low {lo:.0f}° over the next 24 hours</div></div>
          <div class="pills">
            <div class="pill">💧 {curr['humidity']:.0f}% humidity</div>
            <div class="pill">💨 {curr['wind_speed']:.0f} km/h {deg_to_compass(float(curr['wind_direction']))}</div>
            <div class="pill">☔ {curr['rain_probability']:.0f}% rain</div>
          </div>
        </div>
        """)
    with col_report:
        if report_text:
            badge = "AI written (Groq)" if report_source == "groq" else "Auto summary"
            clean = humanize_times(report_text)
            paras = "".join(f"<p>{html.escape(p.strip())}</p>" for p in re.split(r"\n\s*\n", clean) if p.strip())
            h(f"""
            <div class="aw-report"><div class="head"><div class="ttl"><span class="ic">📰</span><h3>Karachi weather report</h3></div><span class="aw-tag">{badge}</span></div>
            {paras}<div class="stamp">Updated {fmt_updated(alerts_data.get('generated_at_utc', ''))}</div></div>
            """)
        else:
            st.info("Weather report not generated yet. Run `python agents/graph.py` to generate `latest_report.txt`.")

    # ---- Hourly strip
    h('<div class="aw-h">Hour by hour<small>Next 24 hours</small></div>')
    cards = []
    for i, (ts, row) in enumerate(pivot_df.iterrows()):
        row.name = ts
        ic, _ = condition(row)
        label = "Now" if i == 0 else ts.strftime("%I %p").lstrip("0")
        cards.append(
            f'<div class="aw-hr {"now" if i == 0 else ""}"><div class="t">{label}</div><div class="i">{ic}</div>'
            f'<div class="d">{row["temperature"]:.0f}°</div><div class="r">💧{row["rain_probability"]:.0f}%</div></div>'
        )
    h(f'<div class="aw-strip">{"".join(cards)}</div>')

    # ---- Metric tiles
    h('<div class="aw-h">Conditions now<small>Compared with the next hour</small></div>')
    aqi_label, aqi_color = band(curr["aqi"], AQI_BANDS)
    uv_label, uv_color = band(curr["uv_index"], UV_BANDS)
    wind_deg = float(curr["wind_direction"])
    hum_label = "Dry" if curr["humidity"] < 30 else "Comfortable" if curr["humidity"] <= 60 else "Humid"
    rain_max = pivot_df["rain_probability"].max()
    rain_label = "Unlikely" if curr["rain_probability"] < 30 else "Possible" if curr["rain_probability"] < 60 else "Likely"
    rain_color = "#22C55E" if rain_label == "Unlikely" else "#F59E0B" if rain_label == "Possible" else "#0284C7"
    precip_total = pivot_df["precipitation_mm"].sum()
    hum_txt = f"{curr['humidity']:.0f}%"
    rain_txt = f"{curr['rain_probability']:.0f}%"

    tiles = [
        tile("🌡️", "Temperature", f"{curr['temperature']:.1f}", "°C", cond, SKY,
             f'<div class="aw-bar"><div style="width:{(curr["temperature"] - lo) / max(hi - lo, 0.1) * 100:.0f}%;background:linear-gradient(90deg,#38BDF8,#F59E0B)"></div></div>',
             f"{nxt['temperature'] - curr['temperature']:+.1f} °C next hour · range {lo:.0f}° to {hi:.0f}°"),
        tile("😷", "Air quality (US AQI)", f"{curr['aqi']:.0f}", "", aqi_label, aqi_color,
             scale(curr["aqi"] / 300 * 100, AQI_STOPS),
             f"{nxt['aqi'] - curr['aqi']:+.0f} next hour · peak {pivot_df['aqi'].max():.0f}"),
        tile("💧", "Humidity", f"{curr['humidity']:.0f}", "%", hum_label, TEAL,
             ring(curr["humidity"], TEAL, hum_txt),
             f"{nxt['humidity'] - curr['humidity']:+.0f}% next hour"),
        tile("☔", "Rain chance", f"{curr['rain_probability']:.0f}", "%", rain_label, rain_color,
             ring(curr["rain_probability"], "#0284C7", rain_txt),
             f"Highest today {rain_max:.0f}% · {precip_total:.2f} mm expected"),
        tile("🕶️", "UV index", f"{curr['uv_index']:.1f}", "", uv_label, uv_color,
             scale(curr["uv_index"] / 12 * 100, UV_STOPS),
             f"{nxt['uv_index'] - curr['uv_index']:+.1f} next hour · peak {pivot_df['uv_index'].max():.1f}"),
        tile("🌧️", "Precipitation", f"{curr['precipitation_mm']:.2f}", " mm",
             "Dry" if curr["precipitation_mm"] < 0.1 else "Light" if curr["precipitation_mm"] < 2.5 else "Heavy",
             "#0284C7",
             f'<div class="aw-bar"><div style="width:{min(curr["precipitation_mm"] / 5 * 100, 100):.0f}%;background:#0EA5E9"></div></div>',
             f"{precip_total:.2f} mm total over 24h"),
        tile("💨", "Wind speed", f"{curr['wind_speed']:.1f}", " km/h",
             "Calm" if curr["wind_speed"] < 12 else "Breezy" if curr["wind_speed"] < 35 else "Strong", "#0D9488",
             f'<div class="aw-bar"><div style="width:{min(curr["wind_speed"] / 50 * 100, 100):.0f}%;background:#14B8A6"></div></div>',
             f"{nxt['wind_speed'] - curr['wind_speed']:+.1f} km/h next hour"),
        tile("🧭", "Wind direction", f"{wind_deg:.0f}°", f" {deg_to_compass(wind_deg)}", f"From the {deg_to_compass(wind_deg)}", "#6366F1",
             compass(wind_deg),
             f"Arrow = where it blows to · next hr {nxt['wind_direction']:.0f}° ({deg_to_compass(float(nxt['wind_direction']))})"),
    ]
    h(f'<div class="aw-grid">{"".join(tiles)}</div>')

    # ---- Charts
    h('<div class="aw-h">24-hour trends<small>All 8 metrics</small></div>')
    chart_specs = [
        ("temperature", "🌡️ Temperature (°C)", "#0EA5E9", None),
        ("aqi", "😷 US Air Quality Index", "#F97316", None),
        ("uv_index", "🕶️ UV index", "#EAB308", None),
        ("rain_probability", "☔ Rain probability (%)", "#0284C7", [0, 100]),
        ("precipitation_mm", "🌧️ Precipitation (mm)", "#6366F1", None),
        ("humidity", "💧 Relative humidity (%)", "#14B8A6", [0, 100]),
        ("wind_speed", "💨 Wind speed (km/h)", "#10B981", None),
        ("wind_direction", "🧭 Wind direction (°)", "#8B5CF6", [0, 360]),
    ]
    for i in range(0, len(chart_specs), 2):
        cols = st.columns(2, gap="medium")
        for col, (key, title, color, domain) in zip(cols, chart_specs[i:i + 2]):
            with col:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.altair_chart(metric_chart(pivot_df, key, color, domain), use_container_width=True)

    with st.expander("Full 24-hour forecast table"):
        table_df = pivot_df.copy()
        table_df["wind_compass"] = table_df["wind_direction"].apply(deg_to_compass)
        st.dataframe(table_df, use_container_width=True)

    with st.expander("Agent activity (last 10 LLM calls)"):
        if not call_log_df.empty:
            cols_to_show = [c for c in ["time", "latency", "status", "error"] if c in call_log_df.columns]
            st.dataframe(call_log_df[cols_to_show], use_container_width=True, hide_index=True)
        else:
            st.info("No LLM call logs recorded yet.")

# ============================================================================
# ALERTS
# ============================================================================
with tab_alerts:
    st.markdown("### Health & weather alerts")
    st.caption(f"Next 24 hours · evaluated {alerts_data.get('generated_at_utc', 'N/A')} UTC")

    if not triggered_alerts:
        h("""
        <div class="aw-banner ok"><div class="ic">✅</div>
        <div><b>All clear</b><span>No hazardous conditions expected in Karachi over the next 24 hours.</span></div></div>
        """)
    else:
        for alert in triggered_alerts:
            sev = alert.get("severity", "MODERATE").upper()
            sev = sev if sev in ("MODERATE", "HIGH") else "MODERATE"
            cat = alert.get("category", "Weather advisory")
            msgs = alert.get("messages", {})
            gp = html.escape(msgs.get("general_public", "No specific advisory."))
            sg = html.escape(msgs.get("sensitive_groups", "No specific advisory."))
            ow = html.escape(msgs.get("outdoor_workers", "No specific advisory."))
            h(f"""
            <div class="aw-alert {sev}">
              <div class="hd"><span class="em">{alert_icon(cat)}</span>
                <span class="ttl">{html.escape(cat)}</span><span class="aw-sev {sev}">{sev.title()}</span>
                <div class="meta">Peak<b>{html.escape(str(alert.get('trigger_value', '')))}</b>{fmt_time(alert.get('peak_time', ''))}</div></div>
              <div class="aw-aud">
                <div><h5>👥 General public</h5>{gp}</div>
                <div><h5>🫁 Sensitive groups</h5>{sg}</div>
                <div><h5>👷 Outdoor workers</h5>{ow}</div>
              </div>
            </div>
            """)

    with st.expander("How alerts are triggered"):
        st.markdown(
            """
            * **US AQI:** `101–150` Unhealthy for sensitive groups (moderate) | `151+` Unhealthy (high)
            * **UV index:** `> 8.0` Very high UV radiation (high)
            * **Temperature:** `> 40.0°C` Extreme heat (high)
            * **Rain:** `≥ 60%` rain probability or `≥ 5.0 mm/hr` heavy rain (moderate)
            * **Wind:** `≥ 35 km/h` Strong wind advisory (moderate)
            """
        )

# ============================================================================
# EDA (content unchanged)
# ============================================================================
with tab_eda:
    st.markdown("### Exploratory data analysis")
    st.caption("4,297 hourly observations (June 2026 – November 2026) from Hopsworks Feature Store (`karachi_weather_features` v1).")
    eda_items = [
        ("01_aqi_trend_dist.png", "US Air Quality Index: trend & distribution", "Karachi's AQI stays moderate during breezy summer/monsoon months and rises sharply in October–November as drier autumn winds trap particulates."),
        ("02_temp_trend_dist.png", "Temperature (2m): trend & distribution", "Temperature follows a consistent diurnal cycle and cools gradually from summer highs (~37°C) down to ~18°C in late November, with zero out-of-range anomalies."),
        ("03_precip_trend_dist.png", "Precipitation (mm): trend & distribution", "Rainfall is heavily zero-inflated (~88.9% dry hours) with episodic monsoon spikes concentrated between July and September."),
        ("04_humidity_trend_dist.png", "Relative humidity (2m): trend & distribution", "Coastal humidity stays high (70%–95%) during summer/monsoon before dropping sharply in October–November as wind direction shifts inland."),
        ("05_uv_trend_dist.png", "UV index: trend & distribution", "UV Index drops to 0 every night and peaks reliably at solar noon (~12:00 PKT), reaching 8–10.65 during clear midday hours."),
        ("06_wind_speed_trend_dist.png", "Wind speed (10m): trend & distribution", "Wind speed centers around ~12 km/h, with stronger Arabian Sea breezes in summer/monsoon helping disperse urban air pollution."),
        ("07_wind_dir_trend_dist.png", "Wind direction (10m): trend & distribution", "Prevailing south-westerly sea breezes (220°–270°) dominate summer/monsoon, shifting toward north-easterly directions (0°–90°) in autumn."),
        ("08_hourly_diurnal_patterns.png", "Hourly daily cycles (Asia/Karachi timezone check)", "Peak UV occurs at 12:00 PKT, peak temperature at 13:00 PKT, and peak humidity at 04:00 PKT, confirming exact local timezone alignment."),
        ("09_outliers_boxplots.png", "Outlier inspection (box plots)", "Upper-tail spikes in US AQI and precipitation reflect genuine post-monsoon pollution episodes and monsoon rain events rather than sensor errors, so all rows were retained."),
        ("10_aqi_categories_and_rain_zeros.png", "US AQI categories & rain zero-inflation", "Most days fall in Good/Moderate AQI with autumn Unhealthy spikes, while 88.9% dry hours highlight why rainfall models must be evaluated beyond simple zero-baseline accuracy."),
        ("11_correlation_heatmap.png", "Feature & +24h target correlation heatmap", "US AQI correlates strongly with PM2.5/PM10 and negatively with wind speed/humidity, while strong +24h autocorrelations confirm predictive signal."),
    ]
    for fname, heading, finding in eda_items:
        img_path = os.path.join(FIG_DIR, fname)
        with st.container(border=True):
            st.markdown(f"**{heading}**")
            if os.path.exists(img_path):
                st.image(img_path, use_container_width=True)
                st.caption(f"**Finding:** {finding}")
            else:
                st.warning(f"Figure `{fname}` not found in `figures/`.")

# ============================================================================
# SHAP (content unchanged)
# ============================================================================
with tab_shap:
    st.markdown("### Model explainability (SHAP) & validation")
    with st.container(border=True):
        st.markdown("**1. Validation performance (RMSE, MAE, R²)**")
        if os.path.exists(RESULTS_CSV):
            res_df = load_model_results(RESULTS_CSV)
            metric_options = ["All metrics"] + sorted(res_df["metric"].unique().tolist())
            selected_metric = st.selectbox("Filter by target metric", metric_options)
            display_res = res_df if selected_metric == "All metrics" else res_df[res_df["metric"] == selected_metric]
            st.dataframe(display_res, use_container_width=True, hide_index=True)
        else:
            st.warning("`reports/model_results.csv` not found.")

    with st.container(border=True):
        st.markdown("**2. Random Forest feature importance (top 15)**")
        rf_imp_path = os.path.join(FIG_DIR, "12_rf_feature_importance.png")
        if os.path.exists(rf_imp_path):
            st.image(rf_imp_path, use_container_width=True)
            st.caption("**Finding:** Current temperature (`temperature_2m`) dominates +24h temperature predictions, while 24h rolling PM2.5 (`pm2_5_roll_mean_24h`) and current particulates drive +24h US AQI.")

    st.markdown("**3. SHAP feature attribution (TreeExplainer on validation sample)**")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown("**Temperature (+24h): beeswarm**")
            p13 = os.path.join(FIG_DIR, "13_shap_temp_beeswarm.png")
            if os.path.exists(p13):
                st.image(p13, use_container_width=True)
            st.markdown("**Temperature (+24h): mean impact**")
            p14 = os.path.join(FIG_DIR, "14_shap_temp_bar.png")
            if os.path.exists(p14):
                st.image(p14, use_container_width=True)
            st.caption("**Insight:** High current `temperature_2m` pushes +24h temperature forecasts sharply higher, followed by 24h rolling wind speed, UV index, and rolling temperature.")
    with c2:
        with st.container(border=True):
            st.markdown("**US AQI (+24h): beeswarm**")
            p15 = os.path.join(FIG_DIR, "15_shap_aqi_beeswarm.png")
            if os.path.exists(p15):
                st.image(p15, use_container_width=True)
            st.markdown("**US AQI (+24h): mean impact**")
            p16 = os.path.join(FIG_DIR, "16_shap_aqi_bar.png")
            if os.path.exists(p16):
                st.image(p16, use_container_width=True)
            st.caption("**Insight:** Elevated `pm2_5_roll_mean_24h` and `pm2_5` push +24h AQI upward, while higher coastal humidity and wind speed help disperse pollutants and reduce predicted AQI.")