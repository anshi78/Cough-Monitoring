# backend/services/environment_service.py
# Fetches real-time AQI and weather data from external APIs
# Stores readings in database every hour during active sessions

import httpx
import asyncio
from datetime import datetime
from typing import Optional
from backend.config import settings


# AQI category mapping
AQI_CATEGORIES = {
    (0, 50): "Good",
    (51, 100): "Moderate",
    (101, 150): "Unhealthy for Sensitive Groups",
    (151, 200): "Unhealthy",
    (201, 300): "Very Unhealthy",
    (301, 500): "Hazardous"
}


def get_aqi_category(aqi: int) -> str:
    """Get AQI category string from numeric value."""
    for (low, high), category in AQI_CATEGORIES.items():
        if low <= aqi <= high:
            return category
    return "Unknown"


class EnvironmentService:
    """
    Fetches environmental data from WAQI and OpenWeatherMap APIs.
    Uses async HTTP for non-blocking API calls.
    """

    def __init__(self):
        self.waqi_token = settings.waqi_api_token
        self.owm_key = settings.openweather_api_key
        self.city = settings.default_city
        self.lat = settings.default_lat
        self.lon = settings.default_lon
        self._location_detected = False

        # Cache last reading to avoid hammering APIs
        self._cache = {}
        self._cache_time = None
        self._cache_duration = 300  # Cache for 5 minutes

    async def _detect_location(self, forced_lat=None, forced_lon=None):
        """Auto-detect user's city and coordinates via IP geolocation or use forced coordinates."""
        if forced_lat is not None and forced_lon is not None:
            self.lat = float(forced_lat)
            self.lon = float(forced_lon)
            self._location_detected = True
            # Let OpenWeatherMap resolve the city name later
            return

        if self._location_detected:
            return
        self._location_detected = True
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get("http://ip-api.com/json/?fields=city,lat,lon,status")
                data = resp.json()
                if data.get("status") == "success" and data.get("city"):
                    self.city = data["city"]
                    self.lat = float(data["lat"])
                    self.lon = float(data["lon"])
                    print(f"📍 Auto-detected location: {self.city} ({self.lat}, {self.lon})")
        except Exception as e:
            print(f"⚠ Location auto-detect failed, using .env defaults: {e}")

    async def get_current_conditions(self, lat: Optional[float] = None, lon: Optional[float] = None) -> dict:
        """
        Fetch current AQI and weather conditions.
        Returns cached data if less than 5 minutes old.
        """
        # If coordinates are changed, bypass cache
        bypass_cache = False
        if lat is not None and lon is not None:
            if abs(self.lat - float(lat)) > 0.01 or abs(self.lon - float(lon)) > 0.01:
                bypass_cache = True
                self._location_detected = False

        # Auto-detect location on first call or coordinate update
        await self._detect_location(lat, lon)

        now = datetime.now()

        # Return cached data if fresh and coordinates didn't change
        if not bypass_cache and (self._cache and self._cache_time and
                (now - self._cache_time).seconds < self._cache_duration):
            return self._cache

        # Fetch fresh data from both APIs concurrently
        async with httpx.AsyncClient(timeout=10.0) as client:
            aqi_task = self._fetch_aqi(client)
            weather_task = self._fetch_weather(client)

            aqi_data, weather_data = await asyncio.gather(
                aqi_task, weather_task,
                return_exceptions=True
            )

        # Build combined result
        result = self._build_result(aqi_data, weather_data, now)

        # Cache it
        self._cache = result
        self._cache_time = now

        return result

    async def _fetch_aqi(self, client: httpx.AsyncClient) -> dict:
        """Fetch AQI data from WAQI API using coordinates."""
        if not self.waqi_token:
            return self._demo_aqi()

        try:
            # Query WAQI by exact coordinates
            url = f"https://api.waqi.info/feed/geo:{self.lat};{self.lon}/"
            params = {"token": self.waqi_token}
            response = await client.get(url, params=params)
            data = response.json()

            if data.get('status') == 'ok':
                d = data['data']
                iaqi = d.get('iaqi', {})
                return {
                    'aqi': int(d.get('aqi', 0)),
                    'pm25': float(iaqi.get('pm25', {}).get('v', 0)),
                    'pm10': float(iaqi.get('pm10', {}).get('v', 0)),
                    'no2': float(iaqi.get('no2', {}).get('v', 0)),
                    'source': 'waqi'
                }
        except Exception as e:
            print(f"WAQI API error: {e}")

        return self._demo_aqi()

    async def _fetch_weather(self, client: httpx.AsyncClient) -> dict:
        """Fetch weather data from OpenWeatherMap API."""
        if not self.owm_key:
            return self._demo_weather()

        try:
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {
                "lat": self.lat,
                "lon": self.lon,
                "appid": self.owm_key,
                "units": "metric"
            }
            response = await client.get(url, params=params)
            data = response.json()

            if response.status_code == 200:
                return {
                    'temperature': round(data['main']['temp'], 1),
                    'humidity': int(data['main']['humidity']),
                    'weather_desc': data['weather'][0]['description'],
                    'city_name': data.get('name', ''),
                    'source': 'openweathermap'
                }
        except Exception as e:
            print(f"OpenWeatherMap API error: {e}")

        return self._demo_weather()

    def _build_result(self, aqi_data, weather_data, timestamp) -> dict:
        """Combine AQI and weather data into unified response."""
        # Handle exceptions from gather
        if isinstance(aqi_data, Exception):
            aqi_data = self._demo_aqi()
        if isinstance(weather_data, Exception):
            weather_data = self._demo_weather()

        aqi = aqi_data.get('aqi', 0)

        return {
            'timestamp': timestamp.isoformat(),
            'aqi': aqi,
            'aqi_category': get_aqi_category(aqi),
            'pm25': aqi_data.get('pm25', 0.0),
            'pm10': aqi_data.get('pm10', 0.0),
            'no2': aqi_data.get('no2', 0.0),
            'temperature': weather_data.get('temperature', 0.0),
            'humidity': weather_data.get('humidity', 0),
            'weather_desc': weather_data.get('weather_desc', 'unknown'),
            'city': weather_data.get('city_name') or self.city,
            'data_source': f"{aqi_data.get('source','demo')}"
                           f"+{weather_data.get('source','demo')}"
        }

    def _demo_aqi(self) -> dict:
        """Demo AQI data when API key not configured."""
        return {
            'aqi': 156,
            'pm25': 87.3,
            'pm10': 124.6,
            'no2': 32.1,
            'source': 'demo'
        }

    def _demo_weather(self) -> dict:
        """Demo weather data when API key not configured."""
        return {
            'temperature': 34.2,
            'humidity': 65,
            'weather_desc': 'haze (demo)',
            'source': 'demo'
        }
