# Issues and Fixes Log

## Day 1: API Testing (`test_apis.py`)

### Issue 1: `NameResolutionError` / URL Subdomains & Paths Stripped
* **Error Message:** `Failed to resolve 'openweathermap.org24.86...'` and `'waqi.info:24.86;67.0' is not a valid host or port`
* **Cause:** Copy-pasting raw URLs stripped subdomains (`api.`) and endpoint paths (`/data/2.5/weather`, `/v1/forecast`), leaving broken hostnames.
* **Fix:** Constructed URLs safely using `urllib.parse.urlunparse()`, string concatenation for hostnames (`"api." + "open-meteo" + ".com"`), and passed query parameters via `requests.get(url, params=...)`.
