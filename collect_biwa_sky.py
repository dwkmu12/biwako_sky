import csv
import os
from datetime import datetime, timezone, timedelta
import requests

CSV_FILE = "biwa_sky_data.csv"
LAT, LON = 35.27, 136.16
AMEDAS_POINT = "60216"
JST = timezone(timedelta(hours=9))


def safe_get_val(obs, key):
    val = obs.get(key)
    return val[0] if isinstance(val, list) and len(val) > 0 else None


def fetch_jma():
    try:
        t_res = requests.get(
            "https://www.jma.go.jp/bosai/amedas/data/latest_time.txt", timeout=15
        )
        t_res.raise_for_status()
        dt = datetime.fromisoformat(t_res.text.strip())
        hh = f"{(dt.hour // 3) * 3:02d}"
        date_key = f"{dt.strftime('%Y%m%d')}_{hh}"
        url = f"https://www.jma.go.jp/bosai/amedas/data/point/{AMEDAS_POINT}/{date_key}.json"
        data = requests.get(url, timeout=15).json()
        latest_key = sorted(data.keys())[-1]
        obs = data[latest_key]
        return {
            "jma_time": latest_key,
            "jma_temp": safe_get_val(obs, "temp"),
            "jma_humidity": safe_get_val(obs, "humidity"),
            "jma_wind": safe_get_val(obs, "wind"),
            "jma_wind_dir": safe_get_val(obs, "windDirection"),
            "jma_precip1h": safe_get_val(obs, "precipitation1h"),
            "jma_sun1h": safe_get_val(obs, "sun1h"),
            "jma_gust": safe_get_val(obs, "gust"),
        }
    except Exception as e:
        print(f"[JMA Error] {e}")
        return {}


def fetch_open_meteo_weather():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "current": (
            "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,"
            "precipitation,cloud_cover,surface_pressure,visibility,wind_gusts_10m"
        ),
        "wind_speed_unit": "ms",
        "timezone": "Asia/Tokyo",
    }
    try:
        c = requests.get(url, params=params, timeout=15).json().get("current", {})
        return {
            "om_temp": c.get("temperature_2m"),
            "om_humidity": c.get("relative_humidity_2m"),
            "om_wind": c.get("wind_speed_10m"),
            "om_wind_dir": c.get("wind_direction_10m"),
            "om_precip": c.get("precipitation"),
            "om_cloud_cover": c.get("cloud_cover"),
            "om_pressure": c.get("surface_pressure"),
            "om_visibility": c.get("visibility"),
            "om_gust": c.get("wind_gusts_10m"),
        }
    except Exception as e:
        print(f"[OM Weather Error] {e}")
        return {}


def fetch_open_meteo_aq():
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "current": (
            "pm2_5,pm10,dust,aerosol_optical_depth,european_aqi,"
            "nitrogen_dioxide,ozone,sulphur_dioxide"
        ),
        "timezone": "Asia/Tokyo",
    }
    try:
        c = requests.get(url, params=params, timeout=15).json().get("current", {})
        return {
            "aq_pm2_5": c.get("pm2_5"),
            "aq_pm10": c.get("pm10"),
            "aq_dust": c.get("dust"),
            "aq_aod": c.get("aerosol_optical_depth"),
            "aq_eaqi": c.get("european_aqi"),
            "aq_no2": c.get("nitrogen_dioxide"),
            "aq_ozone": c.get("ozone"),
            "aq_so2": c.get("sulphur_dioxide"),
        }
    except Exception as e:
        print(f"[OM AQ Error] {e}")
        return {}


def main():
    now_str = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    row = {"recorded_at": now_str}
    row.update(fetch_jma())
    row.update(fetch_open_meteo_weather())
    row.update(fetch_open_meteo_aq())

    fieldnames = [
        "recorded_at",
        "jma_time", "jma_temp", "jma_humidity", "jma_wind", "jma_wind_dir",
        "jma_precip1h", "jma_sun1h", "jma_gust",
        "om_temp", "om_humidity", "om_wind", "om_wind_dir", "om_precip",
        "om_cloud_cover", "om_pressure", "om_visibility", "om_gust",
        "aq_pm2_5", "aq_pm10", "aq_dust", "aq_aod", "aq_eaqi",
        "aq_no2", "aq_ozone", "aq_so2",
    ]

    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


if __name__ == "__main__":
    main()
