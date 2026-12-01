import os
import re

import requests

GEOCODING_URL = os.environ.get("GEOCODING_URL", "https://geocoding-api.open-meteo.com/v1/search")
FORECAST_URL = os.environ.get("FORECAST_URL", "https://api.open-meteo.com/v1/forecast")
TIMEOUT = 6

WEATHER_CODES = {
    0: "Ясно", 1: "Переважно ясно", 2: "Мінлива хмарність", 3: "Похмуро", 45: "Туман", 48: "Паморозь",
    51: "Слабка мряка", 53: "Мряка", 55: "Сильна мряка", 61: "Слабкий дощ", 63: "Дощ", 65: "Сильний дощ",
    66: "Крижаний дощ", 67: "Сильний крижаний дощ", 71: "Слабкий сніг", 73: "Сніг", 75: "Сильний сніг",
    77: "Снігова крупа", 80: "Короткочасний дощ", 81: "Злива", 82: "Сильна злива", 85: "Снігопад",
    86: "Сильний снігопад", 95: "Гроза", 96: "Гроза з градом", 99: "Сильна гроза з градом",
}


class ApiError(Exception):
    """Помилка зовнішнього API; текст повідомлення показується користувачу."""


def validate_city(name):
    if not name:
        return "Введіть назву міста."
    if len(name) < 2 or len(name) > 60:
        return "Назва міста повинна містити від 2 до 60 символів."
    if not re.fullmatch(r"[A-Za-zА-Яа-яІіЇїЄєҐґ'’ .-]+", name):
        return "Назва міста може містити лише літери, пробіл, апостроф і дефіс."
    return None


def _get(url, params):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        raise ApiError("Open-Meteo не відповів вчасно. Спробуйте пізніше.")
    except requests.exceptions.ConnectionError:
        raise ApiError("Немає з’єднання з сервісом Open-Meteo.")
    except requests.exceptions.HTTPError as err:
        raise ApiError(f"Open-Meteo повернув помилку {err.response.status_code}.")
    except ValueError:
        raise ApiError("Open-Meteo повернув некоректні дані.")


def search_cities(name):
    data = _get(GEOCODING_URL, {"name": name, "count": 10, "language": "uk", "format": "json"})
    cities = []
    for item in data.get("results", []):
        cities.append({
            "external_id": item.get("id"),
            "name": item.get("name", "—"),
            "country": item.get("country", "—"),
            "region": item.get("admin1", "—"),
            "latitude": item.get("latitude"),
            "longitude": item.get("longitude"),
            "population": item.get("population") or 0,
            "timezone": item.get("timezone", "auto"),
        })
    return cities


def get_forecast(latitude, longitude):
    data = _get(FORECAST_URL, {
        "latitude": latitude, "longitude": longitude, "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code",
    })
    current = data.get("current", {})
    daily = data.get("daily", {})
    days = []
    for i, day in enumerate(daily.get("time", [])):
        days.append({
            "date": day,
            "t_max": daily["temperature_2m_max"][i],
            "t_min": daily["temperature_2m_min"][i],
            "precipitation": daily["precipitation_sum"][i],
            "description": WEATHER_CODES.get(daily["weather_code"][i], "—"),
        })
    return {
        "temperature": current.get("temperature_2m"),
        "humidity": current.get("relative_humidity_2m"),
        "wind": current.get("wind_speed_10m"),
        "description": WEATHER_CODES.get(current.get("weather_code"), "—"),
        "time": current.get("time", "").replace("T", " "),
        "days": days,
    }
