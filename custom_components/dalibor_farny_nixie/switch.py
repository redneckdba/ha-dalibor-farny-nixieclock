"""Switch platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import NixieClockEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock switches."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]
    clock_id = data["clock_id"]
    device_info = data["device_info"]
    clock_name = data["clock_name"]
    product_name = data["product_name"]

    async_add_entities(
        [
            NixieClockFormatSwitch(coordinator, api, clock_id, device_info, clock_name, product_name),
        ]
    )


class NixieClockFormatSwitch(NixieClockEntity, SwitchEntity):
    """24h format switch."""

    _attr_icon = "mdi:clock-time-twelve"

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._attr_unique_id = f"{clock_id}_24h_format"
        self._attr_name = f"{clock_name} 24h Format"

    @property
    def is_on(self) -> bool:
        """Return true if 24h format is enabled."""
        value = self.coordinator.data.get("format")
        return value == 24

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on 24h format."""
        await self.coordinator.async_set_parameter("format", 24)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off 24h format (use 12h)."""
        await self.coordinator.async_set_parameter("format", 12)
