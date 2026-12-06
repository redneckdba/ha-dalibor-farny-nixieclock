"""Select platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    COLON_MODES,
    DATE_DISPLAY_MODES,
    DOMAIN,
    DST_MODES,
    SYSTEM_LED_MODES,
    TIMEZONE_MAP,
    TRANSITION_MODES,
)
from .entity import NixieClockEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock selects."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]
    clock_id = data["clock_id"]
    device_info = data["device_info"]
    clock_name = data["clock_name"]
    product_name = data["product_name"]

    async_add_entities(
        [
            NixieClockTransitionSelect(coordinator, api, clock_id, device_info, clock_name, product_name),
            NixieClockColonModeSelect(coordinator, api, clock_id, device_info, clock_name, product_name),
            NixieClockDateDisplaySelect(coordinator, api, clock_id, device_info, clock_name, product_name),
            NixieClockSystemLEDSelect(coordinator, api, clock_id, device_info, clock_name, product_name),
            NixieClockDSTSelect(coordinator, api, clock_id, device_info, clock_name, product_name),
            NixieClockTimezoneSelect(coordinator, api, clock_id, device_info, clock_name, product_name),
        ]
    )


class NixieClockTransitionSelect(NixieClockEntity, SelectEntity):
    """Transition mode select."""

    _attr_icon = "mdi:transition"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_transition"
        self._attr_name = f"{clock_name} Transition"
        self._attr_options = list(TRANSITION_MODES.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("transition")
        return TRANSITION_MODES.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        # Find the key for this value
        for key, value in TRANSITION_MODES.items():
            if value == option:
                await self.coordinator.async_set_parameter("transition", key)
                break


class NixieClockColonModeSelect(NixieClockEntity, SelectEntity):
    """Colon mode select."""

    _attr_icon = "mdi:dots-vertical"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_colon_mode"
        self._attr_name = f"{clock_name} Colon Mode"
        self._attr_options = list(COLON_MODES.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("colon_mode")
        return COLON_MODES.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, value in COLON_MODES.items():
            if value == option:
                await self.coordinator.async_set_parameter("colonmode", key)
                break


class NixieClockDateDisplaySelect(NixieClockEntity, SelectEntity):
    """Date display mode select."""

    _attr_icon = "mdi:calendar"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_date_display"
        self._attr_name = f"{clock_name} Date Display"
        self._attr_options = list(DATE_DISPLAY_MODES.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("date_display")
        return DATE_DISPLAY_MODES.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, value in DATE_DISPLAY_MODES.items():
            if value == option:
                await self.coordinator.async_set_parameter("datedisplay", key)
                break


class NixieClockSystemLEDSelect(NixieClockEntity, SelectEntity):
    """System LED mode select."""

    _attr_icon = "mdi:led-on"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_system_led"
        self._attr_name = f"{clock_name} System LED"
        self._attr_options = list(SYSTEM_LED_MODES.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("system_led_mode")
        return SYSTEM_LED_MODES.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, value in SYSTEM_LED_MODES.items():
            if value == option:
                await self.coordinator.async_set_parameter("photonled", key)
                break


class NixieClockDSTSelect(NixieClockEntity, SelectEntity):
    """DST mode select."""

    _attr_icon = "mdi:clock-time-four"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_dst"
        self._attr_name = f"{clock_name} Daylight Saving"
        self._attr_options = list(DST_MODES.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("dst")
        return DST_MODES.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, value in DST_MODES.items():
            if value == option:
                await self.coordinator.async_set_parameter("dst", key)
                break


class NixieClockTimezoneSelect(NixieClockEntity, SelectEntity):
    """Timezone select."""

    _attr_icon = "mdi:map-clock"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the select."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_timezone"
        self._attr_name = f"{clock_name} Timezone"
        self._attr_options = list(TIMEZONE_MAP.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.coordinator.data.get("timezone")
        return TIMEZONE_MAP.get(value)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, value in TIMEZONE_MAP.items():
            if value == option:
                await self.coordinator.async_set_parameter("timezone", key)
                break
