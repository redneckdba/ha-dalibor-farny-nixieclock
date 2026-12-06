"""Light platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import BRIGHTNESS_MAP, BRIGHTNESS_REVERSE_MAP, DOMAIN
from .entity import NixieClockEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock lights."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    api = data["api"]
    clock_id = data["clock_id"]
    device_info = data["device_info"]
    clock_name = data["clock_name"]
    product_name = data["product_name"]

    async_add_entities(
        [
            NixieClockLight(coordinator, api, clock_id, device_info, clock_name, product_name, "day"),
            NixieClockLight(coordinator, api, clock_id, device_info, clock_name, product_name, "night"),
        ]
    )


class NixieClockLight(NixieClockEntity, LightEntity):
    """Representation of a Nixie Clock light."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, coordinator, api, clock_id: str, device_info: dict, clock_name: str, product_name: str, mode: str) -> None:
        """Initialize the light."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._api = api
        self._mode = mode
        self._attr_unique_id = f"{clock_id}_brightness_{mode}"
        self._attr_name = f"{clock_name} Brightness ({mode.title()})"

    @property
    def brightness(self) -> int | None:
        """Return the brightness of this light."""
        if self._mode == "day":
            value = self.coordinator.data.get("brightness_day")
        else:
            value = self.coordinator.data.get("brightness_night")

        if value is None:
            return None

        # Map API value to HA brightness (0-255)
        return BRIGHTNESS_MAP.get(value, 128)

    @property
    def is_on(self) -> bool:
        """Return true if light is on."""
        return self.brightness is not None and self.brightness > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on."""
        brightness = kwargs.get(ATTR_BRIGHTNESS, 255)

        # Find closest API value
        closest_ha = min(BRIGHTNESS_REVERSE_MAP.keys(), key=lambda x: abs(x - brightness))
        api_value = BRIGHTNESS_REVERSE_MAP[closest_ha]

        parameter = "brightnessday" if self._mode == "day" else "brightnessnight"

        await self.coordinator.async_set_parameter(parameter, api_value)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        parameter = "brightnessday" if self._mode == "day" else "brightnessnight"
        await self.coordinator.async_set_parameter(parameter, 1)  # 1 = Off
