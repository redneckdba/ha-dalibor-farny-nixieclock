"""Light platform for Dalibor Farny Nixie Clock (tube brightness)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import BRIGHTNESS_MAP, BRIGHTNESS_REVERSE_MAP
from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription, is_supported

BRIGHTNESS_OFF = 1
BRIGHTNESS_LOWEST = 6  # "Very Low"


@dataclass(frozen=True, kw_only=True)
class NixieLightDescription(LightEntityDescription, NixieEntityDescription):
    """Describes a brightness light."""


LIGHTS = (
    NixieLightDescription(
        key="brightnessday",
        name="Brightness (Day)",
        unique_suffix="brightness_day",
    ),
    NixieLightDescription(
        key="brightnessnight",
        name="Brightness (Night)",
        unique_suffix="brightness_night",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock lights."""
    coordinator = entry.runtime_data
    async_add_entities(
        NixieClockLight(coordinator, description)
        for description in LIGHTS
        if is_supported(coordinator, description)
    )


class NixieClockLight(NixieClockEntity, LightEntity):
    """Tube brightness for day or night mode."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    @property
    def brightness(self) -> int | None:
        """Return the brightness of this light."""
        if (value := self.value) is None:
            return None
        return BRIGHTNESS_MAP.get(value, 128)

    @property
    def is_on(self) -> bool | None:
        """Return true if light is on."""
        if (brightness := self.brightness) is None:
            return None
        return brightness > 0

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on, rounded to the nearest level the clock supports."""
        brightness = kwargs.get(ATTR_BRIGHTNESS, 255)
        closest = min(BRIGHTNESS_REVERSE_MAP, key=lambda x: abs(x - brightness))
        api_value = BRIGHTNESS_REVERSE_MAP[closest]
        if api_value == BRIGHTNESS_OFF:
            # Turning on with a very low brightness must not switch the tubes off
            api_value = BRIGHTNESS_LOWEST
        await self.coordinator.async_set_parameter(self.entity_description.key, api_value)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        await self.coordinator.async_set_parameter(
            self.entity_description.key, BRIGHTNESS_OFF
        )
