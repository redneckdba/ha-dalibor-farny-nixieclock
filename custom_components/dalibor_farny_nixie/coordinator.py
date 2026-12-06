"""Data update coordinator for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DaliborFarnyAPI, DaliborFarnyAPIError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

# How often the coordinator runs (online check + due parameters)
UPDATE_INTERVAL = timedelta(seconds=60)

# data key -> (API parameter, how often it is re-read)
# Settings only change via HA (we update them locally after a write) or via
# the official app, so they do not need to be polled every minute.
PARAMETERS: dict[str, tuple[str, timedelta]] = {
    "rssi": ("rssi", timedelta(minutes=5)),
    "brightness_day": ("brightnessday", timedelta(minutes=15)),
    "brightness_night": ("brightnessnight", timedelta(minutes=15)),
    "transition": ("transition", timedelta(minutes=15)),
    "format": ("format", timedelta(minutes=15)),
    "colon_mode": ("colonmode", timedelta(minutes=15)),
    "date_display": ("datedisplay", timedelta(minutes=15)),
    "dst": ("dst", timedelta(minutes=15)),
    "timezone": ("timezone", timedelta(minutes=15)),
    "system_led_mode": ("photonled", timedelta(minutes=15)),
    "firmware": ("firmware", timedelta(hours=6)),
}

PARAMETER_TO_KEY = {param: key for key, (param, _) in PARAMETERS.items()}


class NixieClockCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the clock, but only the values that are due."""

    def __init__(self, hass: HomeAssistant, api: DaliborFarnyAPI, clock_id: str) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{clock_id}",
            update_interval=UPDATE_INTERVAL,
        )
        self.api = api
        self.clock_id = clock_id
        self._last_fetch: dict[str, datetime] = {}

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from API."""
        data: dict[str, Any] = dict(self.data or {})

        try:
            online = await self.api.is_online(self.clock_id)
        except DaliborFarnyAPIError as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err

        was_online = data.get("online")
        data["online"] = online
        if not online:
            return data
        if was_online is False:
            # Clock came back: settings may have changed meanwhile, re-read all
            self._last_fetch.clear()

        now = dt_util.utcnow()
        failed: list[str] = []
        for key, (parameter, interval) in PARAMETERS.items():
            last = self._last_fetch.get(key)
            if last is not None and now - last < interval:
                continue
            try:
                data[key] = await self.api.get_parameter(self.clock_id, parameter)
                self._last_fetch[key] = now
            except DaliborFarnyAPIError as err:
                # Keep the last known value, retry on the next run
                failed.append(parameter)
                _LOGGER.debug("Could not read %s: %s", parameter, err)

        if failed:
            if not any(key in data for key in PARAMETERS):
                raise UpdateFailed(f"Could not read any parameter ({', '.join(failed)})")
            _LOGGER.debug("Keeping previous values for: %s", ", ".join(failed))

        return data

    async def async_set_parameter(self, parameter: str, value: Any) -> None:
        """Write a parameter and update local state without re-polling."""
        try:
            ok = await self.api.set_parameter(self.clock_id, parameter, value)
        except DaliborFarnyAPIError as err:
            raise HomeAssistantError(f"Failed to set {parameter}: {err}") from err
        if not ok:
            raise HomeAssistantError(f"Clock rejected {parameter}={value}")

        if key := PARAMETER_TO_KEY.get(parameter):
            self._last_fetch[key] = dt_util.utcnow()
            self.async_set_updated_data({**(self.data or {}), key: value})
