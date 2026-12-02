import os
from urllib.parse import urlunparse
import requests
from dotenv import load_dotenv

load_dotenv()

LAT = 24.86
LON = 67.00

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
AQICN_TOKEN = os.getenv("AQICN_TOKEN")

print("=== Testing Karachi APIs (Lat: 24.86, Lon: 67.00) ===\n")

# 1. OpenWeatherMap (Current Weather)
print("1. Testing OpenWeatherMap...")
try:
    ow_url = urlunparse(("https", "api.openweathermap.org", "/data/2.5/weather", "", "", ""))
    ow_params = {
        "lat": LAT,
        "lon": LON,
        "appid": OPENWEATHER_API_KEY,
        "units": "metric",
    }
    ow_res = requests.get(ow_url, params=ow_params, timeout=10)
    ow_data = ow_res.json()
    if ow_res.status_code == 200:
        temp = ow_data["main"]["temp"]
        humidity = ow_data["main"]["humidity"]
        wind = ow_data["wind"]["speed"]
        desc = ow_data["weather"][0]["description"]
        print(f"   Success! Temp: {temp}°C | Humidity: {humidity}% | Wind: {wind} m/s | Condition: {desc}")
    else:
        print(f"   Error ({ow_res.status_code}): {ow_data}")
except Exception as e:
    print(f"   Request failed: {e}")

# 2. AQICN (Current AQI)
print("\n2. Testing AQICN...")
try:
    aqi_url = urlunparse(("https", "api.waqi.info", f"/feed/geo:{LAT};{LON}/", "", "", ""))
    aqi_params = {"token": AQICN_TOKEN}
    aqi_res = requests.get(aqi_url, params=aqi_params, timeout=10)
    aqi_data = aqi_res.json()
    if aqi_res.status_code == 200 and aqi_data.get("status") == "ok":
        aqi = aqi_data["data"]["aqi"]
        station = aqi_data["data"]["city"]["name"]
        print(f"   Success! AQI: {aqi} | Station: {station}")
    else:
        print(f"   Error: {aqi_data}")
except Exception as e:
    print(f"   Request failed: {e}")

# 3. Open-Meteo (No API Key Required)
print("\n3. Testing Open-Meteo...")
try:
    om_host = "api." + "open-meteo" + ".com"
    om_url = urlunparse(("https", om_host, "/v1/forecast", "", "", ""))
    om_params = {
        "latitude": LAT,
        "longitude": LON,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
    }
    om_res = requests.get(om_url, params=om_params, timeout=20)
    om_data = om_res.json()
    if om_res.status_code == 200:
        curr = om_data["current"]
        print(f"   Success! Temp: {curr['temperature_2m']}°C | Humidity: {curr['relative_humidity_2m']}% | Wind: {curr['wind_speed_10m']} km/h")
    else:
        print(f"   Error ({om_res.status_code}): {om_data}")
except Exception as e:
    print(f"   Request failed: {e}")
