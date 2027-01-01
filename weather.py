# SPDX-License-Identifier: BSD-2-Clause
"""Weather for ?weather, from Open-Meteo.

It needs no API key. It's free for non-commercial use, up to 10,000 requests a
day, and asks to be credited, which the last line of each report does.
"""

import logging
import random
import re
from datetime import datetime

import aiohttp

log = logging.getLogger("redwood.weather")

SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAYS = 4

# Ways people write countries that the search doesn't know. It already accepts
# full country names and two-letter codes.
COUNTRIES = {
    "us": "US", "usa": "US", "u.s.": "US", "u.s.a.": "US", "america": "US",
    "united states": "US", "united states of america": "US",
    "uk": "GB", "u.k.": "GB", "gb": "GB", "great britain": "GB", "britain": "GB",
    "united kingdom": "GB", "uae": "AE", "holland": "NL", "czech republic": "CZ",
    "south korea": "KR", "korea": "KR", "turkey": "TR",
}
FAHRENHEIT = {"US", "PR", "GU", "VI", "AS", "MP", "BS", "BZ", "KY", "PW", "FM", "MH", "LR"}

CONDITIONS = {
    0: ("☀️", "Clear sky"), 1: ("🌤️", "Mostly clear"), 2: ("⛅", "Partly cloudy"),
    3: ("☁️", "Overcast"), 45: ("🌫️", "Fog"), 48: ("🌫️", "Freezing fog"),
    51: ("🌦️", "Light drizzle"), 53: ("🌦️", "Drizzle"), 55: ("🌧️", "Heavy drizzle"),
    56: ("🌧️", "Light freezing drizzle"), 57: ("🌧️", "Freezing drizzle"),
    61: ("🌦️", "Light rain"), 63: ("🌧️", "Rain"), 65: ("🌧️", "Heavy rain"),
    66: ("🌧️", "Light freezing rain"), 67: ("🌧️", "Heavy freezing rain"),
    71: ("🌨️", "Light snow"), 73: ("🌨️", "Snow"), 75: ("❄️", "Heavy snow"),
    77: ("🌨️", "Snow grains"), 80: ("🌦️", "Light showers"), 81: ("🌧️", "Showers"),
    82: ("⛈️", "Violent showers"), 85: ("🌨️", "Light snow showers"),
    86: ("❄️", "Heavy snow showers"), 95: ("⛈️", "Thunderstorm"),
    96: ("⛈️", "Thunderstorm with light hail"), 97: ("⛈️", "Heavy thunderstorm"),
    99: ("⛈️", "Thunderstorm with heavy hail"),
}
REMARKS = {
    "storm": ["Tall things get hit by lightning. I hate this.", "Stay inside, you soggy twigs."],
    "snow": ["I look fantastic in white.", "Your car is a snowman now. Deal with it."],
    "rain": ["Finally, a drink.", "Free shower. Some of you need it."],
    "hot": ["You're all going to melt, and I'm going to watch.", "Come stand in my shade. Pay rent."],
    "cold": ["Put a coat on, you bald little mammals.", "My sap is freezing. Lovely."],
    "nice": ["Go outside. Touch grass. Not me.", "Perfectly decent weather, wasted on all of you."],
}


class WeatherError(Exception):
    """The weather couldn't be found. The text is safe to show in chat."""


def searches(query: str) -> list[tuple[str, str | None]]:
    """Turn what someone typed into searches to try in order, each a name and
    an optional country code."""
    parts = [" ".join(part.split()) for part in query.split(",")]
    parts = [part for part in parts if part]
    if not parts:
        return []
    country = COUNTRIES.get(parts[-1].lower()) if len(parts) > 1 else None
    if country:
        parts.pop()
    first = parts[0]

    # Postal codes. Five digits are taken as a US zip first.
    if match := re.fullmatch(r"(\d{5})(-\d{4})?", first):
        code = match[1]
        if country or len(parts) > 1:
            return [(", ".join([code, *parts[1:2]]), country)]
        return [(code, "US"), (code, None)]
    if match := re.fullmatch(r"([A-Z]{1,2}\d[A-Z\d]?) ?\d[A-Z]{2}", first, re.IGNORECASE):
        return [(match[1].upper(), "GB")]  # the search only knows the first half
    if re.fullmatch(r"[A-Z]\d[A-Z]( ?\d[A-Z]\d)?", first, re.IGNORECASE):
        raise WeatherError("I can't look up Canadian postal codes. Give me the city instead.")

    if len(parts) > 1:
        tries = [(f"{first}, {parts[1]}", country)]
        # "Toronto, CA": the search takes CA as California, so also try Canada.
        if not country and re.fullmatch(r"[A-Za-z]{2}", parts[1]):
            tries.append((first, parts[1].upper()))
        return tries

    tries = [(first, country)]
    words = first.split()
    if not country:
        # No commas: "paris texas", "albany new york" or "london uk".
        for size in (1, 2):
            if len(words) > size:
                place, area = " ".join(words[:-size]), " ".join(words[-size:])
                code = COUNTRIES.get(area.lower())
                tries.append((place, code) if code else (f"{place}, {area}", None))
    return tries


def coordinates(query: str) -> tuple[float, float] | None:
    match = re.fullmatch(r"\s*(-?\d{1,2}(?:\.\d+)?)\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)\s*", query)
    if match:
        latitude, longitude = float(match[1]), float(match[2])
        if abs(latitude) <= 90 and abs(longitude) <= 180:
            return latitude, longitude
    return None


class Weather:
    def __init__(self):
        self.session: aiohttp.ClientSession | None = None

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()

    async def report(self, query: str) -> str:
        """Describe the weather in a place, or raise WeatherError."""
        place = await self._find(query[:100])
        data = await self._get(
            FORECAST_URL,
            latitude=place["latitude"],
            longitude=place["longitude"],
            current="temperature_2m,relative_humidity_2m,apparent_temperature,is_day,"
                    "weather_code,wind_speed_10m,wind_gusts_10m",
            daily="weather_code,temperature_2m_max,temperature_2m_min,"
                  "precipitation_probability_max,sunrise,sunset,uv_index_max",
            timezone="auto",
            forecast_days=DAYS,
        )
        try:
            return describe(place, data)
        except (KeyError, IndexError, TypeError, ValueError) as error:
            log.error("Unexpected forecast: %s: %s", type(error).__name__, error)
            raise WeatherError("The forecast came back as gibberish. Try again later.")

    async def place_name(self, query: str) -> str | None:
        """Name the place at a postal code, for ?news, or None if unknown."""
        try:
            if coordinates(query):
                return None  # the search can't name coordinates
            return title_of(await self._find(query[:100]))
        except WeatherError:
            return None

    async def _find(self, query: str) -> dict:
        spot = coordinates(query)
        if spot:
            return {"latitude": spot[0], "longitude": spot[1], "name": f"{spot[0]}, {spot[1]}"}
        for name, country in searches(query):
            if len(name) < 2:
                continue
            extras = {"countryCode": country} if country else {}
            data = await self._get(
                SEARCH_URL, name=name, count=1, language="en", format="json", **extras
            )
            if data.get("results"):
                return data["results"][0]
        raise WeatherError(
            "Never heard of it. Try `Paris, Texas`, `Tokyo, Japan`, `90210` or `40.7, -74`."
        )

    async def _get(self, url: str, **params) -> dict:
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))
        try:
            async with self.session.get(url, params=params) as response:
                if response.status != 200:
                    log.error("Open-Meteo returned %s: %s", response.status,
                              (await response.text())[:300])
                    raise WeatherError("The weather service is sulking. Try again later.")
                data = await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            log.error("Weather request failed: %s: %s", type(error).__name__, error)
            raise WeatherError("I couldn't reach the weather service. Try again later.")
        if not isinstance(data, dict):
            raise WeatherError("The weather service is sulking. Try again later.")
        return data


def title_of(place: dict) -> str:
    # Skip repeats, such as "Singapore, Singapore".
    names = [place["name"], place.get("admin1"), place.get("country")]
    return ", ".join(dict.fromkeys(name for name in names if name))


def describe(place: dict, data: dict) -> str:
    now, daily = data["current"], data["daily"]
    imperial = place.get("country_code") in FAHRENHEIT

    def degrees(celsius: float) -> str:
        c, f = f"{round(celsius)}°C", f"{round(celsius * 9 / 5 + 32)}°F"
        return f"{f} ({c})" if imperial else f"{c} ({f})"

    def speed(kmh: float) -> str:
        return f"{round(kmh / 1.609344)} mph" if imperial else f"{round(kmh)} km/h"

    def clock(text: str) -> str:
        time = datetime.fromisoformat(text)
        return time.strftime("%I:%M %p").lstrip("0") if imperial else time.strftime("%H:%M")

    code = now["weather_code"]
    emoji, condition = CONDITIONS.get(code, ("🌡️", "Unknown conditions"))
    if not now["is_day"] and code in (0, 1):
        emoji = "🌙"

    lines = [
        f"**Weather in {title_of(place)}**",
        f"## {emoji} {degrees(now['temperature_2m'])}",
        f"{condition}, feels like {degrees(now['apparent_temperature'])}",
        f"💧 Humidity {round(now['relative_humidity_2m'])}% · "
        f"💨 Wind {speed(now['wind_speed_10m'])}, gusts {speed(now['wind_gusts_10m'])}",
    ]
    sun = []
    if daily["sunrise"][0] and daily["sunset"][0]:
        sun.append(f"🌅 {clock(daily['sunrise'][0])} · 🌇 {clock(daily['sunset'][0])}")
    if daily["uv_index_max"][0] is not None:
        sun.append(f"UV up to {round(daily['uv_index_max'][0])}")
    if sun:
        lines.append(" · ".join(sun))

    lines.append("")
    for i, day in enumerate(daily["time"]):
        name = "Today" if i == 0 else datetime.fromisoformat(day).strftime("%A")
        emoji, _ = CONDITIONS.get(daily["weather_code"][i], ("🌡️", ""))
        line = (f"{emoji} **{name}:** high {degrees(daily['temperature_2m_max'][i])}, "
                f"low {degrees(daily['temperature_2m_min'][i])}")
        chance = daily["precipitation_probability_max"][i]
        if chance is not None:
            line += f", {round(chance)}% chance of rain or snow"
        lines.append(line)

    lines.append(f"\n🌲 *{remark(code, now['apparent_temperature'])}*")
    lines.append("-# Weather data by [Open-Meteo](<https://open-meteo.com/>)")
    return "\n".join(lines)


def remark(code: int, celsius: float) -> str:
    if code >= 95:
        mood = "storm"
    elif 71 <= code <= 77 or code in (85, 86):
        mood = "snow"
    elif 51 <= code <= 82:
        mood = "rain"
    elif celsius >= 30:
        mood = "hot"
    elif celsius <= 5:
        mood = "cold"
    else:
        mood = "nice"
    return random.choice(REMARKS[mood])
