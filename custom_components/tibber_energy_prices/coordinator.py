import logging
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from aiohttp import ClientError
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import fetch_prices, ApiError
from .prices import current, INTERVAL

class PriceCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, session):
        super().__init__(hass, logging.getLogger(__name__), name="Tibber Energy Prices",
                         config_entry=entry, update_interval=timedelta(hours=1))
        self.session = session
        self.home_id = entry.data["home_id"]
        self.tz = ZoneInfo(hass.config.time_zone)

    async def _async_update_data(self):
        now = datetime.now(self.tz)
        since = datetime.combine(now.date(), time.min, self.tz).astimezone(timezone.utc)
        end = datetime.combine(now.date() + timedelta(days=2), time.min, self.tz).astimezone(timezone.utc)
        cached = {start: values for start, values in (self.data or {}).items() if since <= start < end}
        if current(cached, now) and (all(start in cached for start in interval_starts(since, end)) or (now.hour < 14 and all(start in cached for start in interval_starts(since, datetime.combine(now.date() + timedelta(days=1), time.min, self.tz).astimezone(timezone.utc))))):
            return cached
        await self.session.async_ensure_token_valid()
        try:
            rows = await fetch_prices(async_get_clientsession(self.hass),
                                      self.session.token["access_token"], self.home_id, since, end)
            rows = {**cached, **rows}
            if not current(rows, now):
                raise ValueError("Current interval missing")
            return rows
        except ApiError as exc:
            if exc.status == 401:
                raise ConfigEntryAuthFailed("Tibber authorization rejected") from None
            raise UpdateFailed(str(exc)) from None
        except (ClientError, TimeoutError, ValueError, KeyError, TypeError, ArithmeticError):
            raise UpdateFailed("Unable to retrieve valid Tibber prices") from None


def interval_starts(start, end):
    while start < end:
        yield start
        start += INTERVAL
