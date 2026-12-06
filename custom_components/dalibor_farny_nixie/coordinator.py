"""Data update coordinators for Dalibor Farny Nixie Clocks."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import (
    CONNECTION_NETWORK_MAC,
    DeviceInfo,
    format_mac,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    DaliborFarnyAPI,
    DaliborFarnyAPIError,
    DaliborFarnyConnectionError,
    DaliborFarnyLocalAPI,
)
from .const import CLOCK_PRODUCTS, DOMAIN, MANUFACTURER

_LOGGER = logging.getLogger(__name__)

# Local API: one request for the status, one for all settings
LOCAL_UPDATE_INTERVAL = timedelta(seconds=30)

# /v1/settings reports this value for settings the clock model does not have
UNSUPPORTED_VALUE = 255

# Cloud API: how often the coordinator runs (online check + due parameters)
CLOUD_UPDATE_INTERVAL = timedelta(seconds=60)

# Cloud API: parameter -> how often it is re-read.
# Every cloud read is forwarded to the clock, so settings are polled rarely.
CLOUD_PARAMETERS: dict[str, timedelta] = {
    "rssi": timedelta(minutes=5),
    "brightnessday": timedelta(minutes=15),
    "brightnessnight": timedelta(minutes=15),
    "transition": timedelta(minutes=15),
    "format": timedelta(minutes=15),
    "colonmode": timedelta(minutes=15),
    "datedisplay": timedelta(minutes=15),
    "dst": timedelta(minutes=15),
    "timezone": timedelta(minutes=15),
    "photonled": timedelta(minutes=15),
    "firmware": timedelta(hours=6),
}

type NixieConfigEntry = ConfigEntry[NixieClockCoordinator]


def _product_id(value: Any) -> int | None:
    """Product id as int, or None."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _model(product: Any, fallback: str | None) -> str:
    """Return a readable model name for a product id or name."""
    if product is not None and str(product) in CLOCK_PRODUCTS:
        return CLOCK_PRODUCTS[str(product)]
    if isinstance(product, str) and product and not product.isdigit():
        return product
    return fallback or "Nixie Clock"


def local_clock_name(info: dict[str, Any]) -> str:
    """Build a device name like the cloud does, e.g. "Puri Nixie Clock #95"."""
    base = info.get("name") or _model(info.get("product"), None)
    serial = info.get("serial")
    if serial is None or str(serial).strip() == "" or "#" in base:
        return base or info.get("hostname") or "Nixie Clock"
    serial = str(serial).strip()
    if serial.isdigit():
        serial = str(int(serial))  # "0095" -> "95", like the cloud
    return f"{base} #{serial}"


class NixieClockCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Common base for the local and the cloud coordinator.

    ``data`` holds the clock parameters under their API names (e.g.
    ``brightnessday``) plus ``online``, ``rssi`` and ``firmware``.
    """

    is_local = False

    def __init__(
        self,
        hass: HomeAssistant,
        name: str,
        update_interval: timedelta,
        unique_base: str,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(hass, _LOGGER, name=name, update_interval=update_interval)
        # Prefix for the unique ids of all entities of this clock
        self.unique_base = unique_base
        self.device = DeviceInfo(
            identifiers={(DOMAIN, unique_base)}, manufacturer=MANUFACTURER
        )
        # Extra state attributes shown on every entity
        self.attributes: dict[str, Any] = {}
        # Dalibor Farny product id (e.g. 6 = Puri 4-tube), None if unknown
        self.product_id: int | None = None

    def supports(self, parameter: str) -> bool:
        """Return True if the clock exposes this parameter."""
        return parameter in (self.data or {})

    async def _async_write(self, parameter: str, value: Any) -> Any:
        """Write a parameter, return the value the clock confirmed."""
        raise NotImplementedError

    def _after_write(self, parameter: str) -> None:
        """Hook called after a successful write."""

    async def async_set_parameter(self, parameter: str, value: Any) -> None:
        """Write a parameter and update local state without re-polling."""
        try:
            confirmed = await self._async_write(parameter, value)
        except DaliborFarnyAPIError as err:
            raise HomeAssistantError(
                f"Failed to set {parameter} to {value}: {err}"
            ) from err

        self._after_write(parameter)
        if self.data is not None and parameter in self.data:
            self.async_set_updated_data({**self.data, parameter: confirmed})


class LocalCoordinator(NixieClockCoordinator):
    """Polls the clock directly over the local API."""

    is_local = True

    def __init__(
        self, hass: HomeAssistant, api: DaliborFarnyLocalAPI, unique_id: str
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass, f"{DOMAIN}_{api.host}", LOCAL_UPDATE_INTERVAL, unique_id
        )
        self.api = api

    def supports(self, parameter: str) -> bool:
        """The clock reports 255 for settings its model does not have."""
        data = self.data or {}
        return parameter in data and data[parameter] != UNSUPPORTED_VALUE

    def _set_device(self, info: dict[str, Any]) -> None:
        """Build the device info from /v1/info."""
        mac = format_mac(str(info["mac"])) if info.get("mac") else None
        model = _model(info.get("product"), None)
        self.product_id = _product_id(info.get("product"))
        serial = info.get("serial")
        hardware = info.get("hw")
        self.device = DeviceInfo(
            identifiers={(DOMAIN, self.unique_base)},
            connections={(CONNECTION_NETWORK_MAC, mac)} if mac else set(),
            name=local_clock_name(info),
            manufacturer=MANUFACTURER,
            model=model,
            sw_version=info.get("fw"),
            hw_version=str(hardware) if hardware is not None else None,
            serial_number=str(serial) if serial is not None else None,
            configuration_url=f"{self.api.base_url}/",
        )
        attributes = {
            "mac_address": mac,
            "system_firmware": info.get("sysfw"),
            "product_id": info.get("product"),
            "clock_type": model,
            "tubes": info.get("tubes"),
        }
        self.attributes = {k: v for k, v in attributes.items() if v is not None}

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch status and all settings from the clock."""
        data: dict[str, Any] = dict(self.data or {})
        try:
            info = await self.api.get_info()
            settings = await self.api.get_settings()
        except DaliborFarnyConnectionError as err:
            if not data:
                raise UpdateFailed(
                    f"Clock not reachable at {self.api.host}: {err}"
                ) from err
            if data.get("online"):
                _LOGGER.info("Clock at %s is not reachable: %s", self.api.host, err)
            data["online"] = False
            return data
        except DaliborFarnyAPIError as err:
            raise UpdateFailed(f"Error reading the clock: {err}") from err

        if not data:
            self._set_device(info)

        data.update(settings)
        data.update(
            online=True,
            rssi=info.get("rssi"),
            firmware=info.get("fw"),
            ip_address=info.get("ip"),
            # Clock's own local time, used for the night mode sensor
            weekday=info.get("wd"),  # 1 = Sunday
            local_time=info.get("lt"),
        )
        return data

    async def _async_write(self, parameter: str, value: Any) -> Any:
        return await self.api.set_parameter(parameter, value)


class CloudCoordinator(NixieClockCoordinator):
    """Polls the clock through the cloud, but only the values that are due."""

    def __init__(
        self, hass: HomeAssistant, api: DaliborFarnyAPI, clock: dict[str, Any]
    ) -> None:
        """Initialize the coordinator."""
        clock_id = clock["id"]
        super().__init__(
            hass, f"{DOMAIN}_{clock_id}", CLOUD_UPDATE_INTERVAL, clock_id
        )
        self.api = api
        self.clock_id = clock_id
        self._clock = clock
        self._last_fetch: dict[str, datetime] = {}

    def supports(self, parameter: str) -> bool:
        """Only the polled parameters are available through the cloud."""
        return parameter in CLOUD_PARAMETERS

    async def async_load_device_info(self) -> None:
        """Read the static device information (once, after the first refresh)."""
        info: dict[str, Any] = {}
        for key, parameter in (
            ("mac_address", "macaddr"),
            ("system_firmware", "systemfirmware"),
            ("product_id", "productid"),
        ):
            try:
                info[key] = await self.api.get_parameter(self.clock_id, parameter)
            except DaliborFarnyAPIError as err:
                _LOGGER.warning("Could not fetch %s: %s", parameter, err)

        product_id = info.get("product_id") or self._clock.get("id_product")
        model = _model(product_id, self._clock.get("product_name"))
        self.product_id = _product_id(product_id)
        self.device = DeviceInfo(
            identifiers={(DOMAIN, self.clock_id)},
            name=self._clock.get("name", "Nixie Clock"),
            manufacturer=MANUFACTURER,
            model=model,
            sw_version=(self.data or {}).get("firmware"),
            configuration_url="https://user.daliborfarny.com",
        )
        if product_id is not None:
            info["clock_type"] = model
        self.attributes = info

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
        for parameter, interval in CLOUD_PARAMETERS.items():
            last = self._last_fetch.get(parameter)
            if last is not None and now - last < interval:
                continue
            try:
                data[parameter] = await self.api.get_parameter(
                    self.clock_id, parameter
                )
                self._last_fetch[parameter] = now
            except DaliborFarnyAPIError as err:
                # Keep the last known value, retry on the next run
                failed.append(parameter)
                _LOGGER.debug("Could not read %s: %s", parameter, err)

        if failed:
            if not any(parameter in data for parameter in CLOUD_PARAMETERS):
                raise UpdateFailed(
                    f"Could not read any parameter ({', '.join(failed)})"
                )
            _LOGGER.debug("Keeping previous values for: %s", ", ".join(failed))

        return data

    async def _async_write(self, parameter: str, value: Any) -> Any:
        if not await self.api.set_parameter(self.clock_id, parameter, value):
            raise DaliborFarnyAPIError(f"Clock rejected {parameter}={value}")
        return value

    def _after_write(self, parameter: str) -> None:
        if parameter in CLOUD_PARAMETERS:
            self._last_fetch[parameter] = dt_util.utcnow()
