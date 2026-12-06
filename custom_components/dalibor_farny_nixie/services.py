"""Services for Dalibor Farny Nixie Clocks."""
from __future__ import annotations

import math

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr

from .const import DOMAIN
from .coordinator import NixieClockCoordinator

SERVICE_DISPLAY_TEXT = "display_text"
SERVICE_START_COUNTDOWN = "start_countdown"
SERVICE_STOPWATCH = "stopwatch"

ATTR_TEXT = "text"
ATTR_TIMEOUT = "timeout"
ATTR_DURATION = "duration"
ATTR_ACTION = "action"

STOPWATCH_ACTIONS = {"start": 1, "pause": 0, "reset": 2}

# customdatatimeout: seconds until the clock returns to time = value²
MAX_TEXT_TIMEOUT = 255**2
MAX_COUNTDOWN = 359999

_DEVICES = {vol.Required(ATTR_DEVICE_ID): vol.All(cv.ensure_list, [cv.string])}

DISPLAY_TEXT_SCHEMA = vol.Schema(
    {
        **_DEVICES,
        vol.Required(ATTR_TEXT): vol.All(cv.string, vol.Length(min=1, max=8)),
        vol.Optional(ATTR_TIMEOUT): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=MAX_TEXT_TIMEOUT)
        ),
    },
    extra=vol.ALLOW_EXTRA,
)

START_COUNTDOWN_SCHEMA = vol.Schema(
    {
        **_DEVICES,
        vol.Required(ATTR_DURATION): vol.All(
            cv.time_period,
            lambda value: int(value.total_seconds()),
            vol.Range(min=1, max=MAX_COUNTDOWN),
        ),
    },
    extra=vol.ALLOW_EXTRA,
)

STOPWATCH_SCHEMA = vol.Schema(
    {**_DEVICES, vol.Required(ATTR_ACTION): vol.In(list(STOPWATCH_ACTIONS))},
    extra=vol.ALLOW_EXTRA,
)


def _coordinators(hass: HomeAssistant, call: ServiceCall) -> list[NixieClockCoordinator]:
    """Return the coordinators of the targeted devices."""
    registry = dr.async_get(hass)
    coordinators: list[NixieClockCoordinator] = []
    for device_id in call.data[ATTR_DEVICE_ID]:
        if (device := registry.async_get(device_id)) is None:
            raise ServiceValidationError(f"Unknown device: {device_id}")
        for entry_id in device.config_entries:
            entry = hass.config_entries.async_get_entry(entry_id)
            if (
                entry is not None
                and entry.domain == DOMAIN
                and entry.state is ConfigEntryState.LOADED
            ):
                coordinators.append(entry.runtime_data)
                break
        else:
            raise ServiceValidationError(
                f"{device.name} is not a loaded Dalibor Farny Nixie Clock"
            )
    return coordinators


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services of the integration."""

    async def display_text(call: ServiceCall) -> None:
        timeout = call.data.get(ATTR_TIMEOUT)
        for coordinator in _coordinators(hass, call):
            if timeout is not None:
                await coordinator.async_set_parameter(
                    "customdatatimeout", math.ceil(math.sqrt(timeout))
                )
            await coordinator.async_set_parameter("customdata", call.data[ATTR_TEXT])

    async def start_countdown(call: ServiceCall) -> None:
        for coordinator in _coordinators(hass, call):
            await coordinator.async_set_parameter(
                "startcountdown", call.data[ATTR_DURATION]
            )

    async def stopwatch(call: ServiceCall) -> None:
        for coordinator in _coordinators(hass, call):
            if not coordinator.is_local:
                raise ServiceValidationError(
                    "The stopwatch is only available over the local API"
                )
            await coordinator.async_set_parameter(
                "stopwatch", STOPWATCH_ACTIONS[call.data[ATTR_ACTION]]
            )

    hass.services.async_register(
        DOMAIN, SERVICE_DISPLAY_TEXT, display_text, schema=DISPLAY_TEXT_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_START_COUNTDOWN, start_countdown, schema=START_COUNTDOWN_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_STOPWATCH, stopwatch, schema=STOPWATCH_SCHEMA
    )
