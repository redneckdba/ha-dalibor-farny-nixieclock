"""Dalibor Farny Nixie Clock Integration."""
from __future__ import annotations

import logging

from homeassistant.const import CONF_EMAIL, CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import (
    DaliborFarnyAPI,
    DaliborFarnyAPIError,
    DaliborFarnyAuthError,
    DaliborFarnyLocalAPI,
)
from .const import (
    CONF_CLOCK_ID,
    CONF_CONNECTION,
    CONNECTION_CLOUD,
    CONNECTION_LOCAL,
    DOMAIN,
)
from .coordinator import (
    CloudCoordinator,
    LocalCoordinator,
    NixieClockCoordinator,
    NixieConfigEntry,
)
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LIGHT,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration services."""
    async_setup_services(hass)
    return True


async def _async_setup_cloud(
    hass: HomeAssistant, entry: NixieConfigEntry
) -> CloudCoordinator:
    """Create the coordinator for a cloud connected clock."""
    api = DaliborFarnyAPI(
        session=async_get_clientsession(hass),
        email=entry.data[CONF_EMAIL],
        password=entry.data[CONF_PASSWORD],
    )
    try:
        clocks = await api.get_clocks()  # authenticates automatically
    except DaliborFarnyAuthError as err:
        raise ConfigEntryError(
            f"Failed to authenticate with Dalibor Farny API: {err}"
        ) from err
    except DaliborFarnyAPIError as err:
        # Transient (e.g. 503): let HA retry the setup later
        raise ConfigEntryNotReady(f"Dalibor Farny API not reachable: {err}") from err

    if not clocks:
        raise ConfigEntryError("No clocks found for this account")

    clock_id = entry.data.get(CONF_CLOCK_ID) or clocks[0]["id"]
    clock = next((c for c in clocks if c.get("id") == clock_id), clocks[0])

    coordinator = CloudCoordinator(hass, api, clock)
    await coordinator.async_config_entry_first_refresh()
    await coordinator.async_load_device_info()
    return coordinator


async def _async_setup_local(
    hass: HomeAssistant, entry: NixieConfigEntry
) -> LocalCoordinator:
    """Create the coordinator for a clock reached over the local API."""
    api = DaliborFarnyLocalAPI(async_get_clientsession(hass), entry.data[CONF_HOST])
    coordinator = LocalCoordinator(hass, api, entry.unique_id or api.host)
    await coordinator.async_config_entry_first_refresh()
    return coordinator


async def async_setup_entry(hass: HomeAssistant, entry: NixieConfigEntry) -> bool:
    """Set up Dalibor Farny Nixie Clock from a config entry."""
    coordinator: NixieClockCoordinator
    if entry.data.get(CONF_CONNECTION, CONNECTION_CLOUD) == CONNECTION_LOCAL:
        coordinator = await _async_setup_local(hass, entry)
    else:
        coordinator = await _async_setup_cloud(hass, entry)

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NixieConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
