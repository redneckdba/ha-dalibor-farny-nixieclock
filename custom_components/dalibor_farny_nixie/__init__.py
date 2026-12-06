"""Dalibor Farny Nixie Clock Integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DaliborFarnyAPI, DaliborFarnyAPIError, DaliborFarnyAuthError
from .const import DOMAIN
from .coordinator import NixieClockCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SELECT,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Dalibor Farny Nixie Clock from a config entry."""
    session = async_get_clientsession(hass)

    api = DaliborFarnyAPI(
        session=session,
        email=entry.data["email"],
        password=entry.data["password"],
    )

    try:
        clocks = await api.get_clocks()  # authenticates automatically
    except DaliborFarnyAuthError as err:
        _LOGGER.error("Failed to authenticate with Dalibor Farny API: %s", err)
        return False
    except DaliborFarnyAPIError as err:
        # Transient (e.g. 503): let HA retry the setup later
        raise ConfigEntryNotReady(f"Dalibor Farny API not reachable: {err}") from err

    if not clocks:
        _LOGGER.error("No clocks found for this account")
        return False

    clock_id = entry.data.get("clock_id") or clocks[0]["id"]
    clock = next((c for c in clocks if c.get("id") == clock_id), clocks[0])

    # Fetch device information (only once, doesn't change)
    device_info: dict = {}
    for key, parameter in (
        ("mac_address", "macaddr"),
        ("system_firmware", "systemfirmware"),
        ("product_id", "productid"),
    ):
        try:
            device_info[key] = await api.get_parameter(clock_id, parameter)
        except DaliborFarnyAPIError as err:
            _LOGGER.warning("Could not fetch %s: %s", parameter, err)

    coordinator = NixieClockCoordinator(hass, api, clock_id)

    # Fetch initial data
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "api": api,
        "clock_id": clock_id,
        "device_info": device_info,
        "clock_name": clock.get("name", "Nixie Clock"),
        "product_name": clock.get("product_name", "Nixie Clock"),
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
