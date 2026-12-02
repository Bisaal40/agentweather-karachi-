# agentweather-karachi-
## Data Sources & Metrics Mapping (Karachi: 24.86°N, 67.00°E)

All three APIs succeeded during Day 1 testing. **Open-Meteo** is prioritized for historical and forecast weather metrics because it is free, requires no API key, and provides all required hourly/daily variables (including UV index and rain probability). **AQICN** is used for real-time Air Quality Index data, with **OpenWeatherMap** serving as a live current-weather backup.

| Metric | Primary API Source | Backup / Alternative Source | API Parameter / Field Name | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **AQI (Air Quality Index)** | AQICN | Open-Meteo Air Quality API | `data.aqi` (AQICN) / `us_aqi` | Real-time ground station reading for Karachi |
| **Temperature (°C)** | Open-Meteo | OpenWeatherMap | `temperature_2m` | Free historical archive + 7-day forecast |
| **Precipitation (mm)** | Open-Meteo | OpenWeatherMap | `precipitation` / `rain` | Measured in millimeters (mm) |
| **Rain Probability (%)** | Open-Meteo | OpenWeatherMap (Forecast) | `precipitation_probability` | Available in Open-Meteo hourly/daily forecast |
| **Humidity (%)** | Open-Meteo | OpenWeatherMap | `relative_humidity_2m` | Relative humidity percentage |
| **UV Index** | Open-Meteo | OpenWeatherMap | `uv_index` | Directly available in Open-Meteo without extra keys |
| **Wind Speed** | Open-Meteo | OpenWeatherMap | `wind_speed_10m` | `km/h` in Open-Meteo (`m/s` in OpenWeatherMap) |
| **Wind Direction (°)** | Open-Meteo | OpenWeatherMap | `wind_direction_10m` | Measured in degrees (`0°–360°`) |
