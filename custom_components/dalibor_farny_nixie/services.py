"""Services for Dalibor Farny Nixie Clocks."""
from __future__ import annotations

import math

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr

from . import schedule as nm
from .const import DOMAIN
from .coordinator import NixieClockCoordinator

SERVICE_DISPLAY_TEXT = "display_text"
SERVICE_START_COUNTDOWN = "start_countdown"
SERVICE_STOPWATCH = "stopwatch"
SERVICE_SET_NIGHT_SCHEDULE = "set_night_schedule"

ATTR_TEXT = "text"
ATTR_TIMEOUT = "timeout"
ATTR_DURATION = "duration"
ATTR_ACTION = "action"
ATTR_DAYS = "days"
ATTR_START = "start"
ATTR_END = "end"
ATTR_SCHEDULE = "schedule"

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


SET_NIGHT_SCHEDULE_SCHEMA = vol.Schema(
    {
        **_DEVICES,
        vol.Optional(ATTR_DAYS): vol.All(cv.ensure_list, [vol.In(nm.DAYS)]),
        vol.Optional(ATTR_START): cv.time,
        vol.Optional(ATTR_END): cv.time,
        vol.Optional(ATTR_SCHEDULE): vol.Any(dict, cv.string),
    },
    extra=vol.ALLOW_EXTRA,
)


def _night_schedule(call: ServiceCall, current: str) -> str:
    """Build the new nmstr from the service data and the current schedule."""
    data = call.data
    if ATTR_SCHEDULE in data:
        if any(key in data for key in (ATTR_DAYS, ATTR_START, ATTR_END)):
            raise ServiceValidationError(
                "Use either schedule or days/start/end, not both"
            )
        try:
            return nm.encode(nm.from_json(data[ATTR_SCHEDULE]))
        except ValueError as err:  # includes JSONDecodeError
            raise ServiceValidationError(f"Invalid schedule: {err}") from err

    start, end = data.get(ATTR_START), data.get(ATTR_END)
    if (start is None) != (end is None):
        raise ServiceValidationError("Give both start and end, or neither")
    if start is not None and (start.minute or end.minute):
        raise ServiceValidationError(
            "The clock switches on full hours only: use times like 22:00"
        )
    hours = (
        nm.hours_between(start.hour, end.hour) if start is not None else [False] * 24
    )
    try:
        schedule = nm.decode(current)
    except ValueError:
        schedule = [[False] * 24 for _ in range(7)]
    for day in data.get(ATTR_DAYS) or nm.DAYS:
        schedule[nm.DAYS.index(day)] = list(hours)
    return nm.encode(schedule)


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

    async def set_night_schedule(call: ServiceCall) -> None:
        for coordinator in _coordinators(hass, call):
            if not coordinator.supports("nmstr"):
                raise ServiceValidationError(
                    "The night schedule is only available over the local API"
                )
            value = _night_schedule(call, str(coordinator.data.get("nmstr", "")))
            await coordinator.async_set_parameter("nmstr", value)

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_NIGHT_SCHEDULE,
        set_night_schedule,
        schema=SET_NIGHT_SCHEDULE_SCHEMA,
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
