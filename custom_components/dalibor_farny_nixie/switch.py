"""Switch platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription, is_supported


@dataclass(frozen=True, kw_only=True)
class NixieSwitchDescription(SwitchEntityDescription, NixieEntityDescription):
    """Describes a switch backed by a two-valued clock parameter."""

    on_value: int
    off_value: int


SWITCHES = (
    NixieSwitchDescription(
        key="format",
        name="24h Format",
        icon="mdi:clock-time-twelve",
        on_value=24,
        off_value=12,
        unique_suffix="24h_format",
    ),
    NixieSwitchDescription(
        key="leadingzero",
        name="Leading Zero",
        icon="mdi:numeric-0-box-outline",
        on_value=2,
        off_value=1,
        unique_suffix="leading_zero",
    ),
    NixieSwitchDescription(
        key="powerlight",
        name="Power Light",
        icon="mdi:lightbulb-on-outline",
        on_value=1,
        off_value=2,
        unique_suffix="power_light",
        products=(3, 9),
    ),
    NixieSwitchDescription(
        key="windowled",
        name="Window LED",
        icon="mdi:led-outline",
        on_value=2,
        off_value=1,
        unique_suffix="window_led",
        products=(20,),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock switches."""
    coordinator = entry.runtime_data
    async_add_entities(
        NixieClockSwitch(coordinator, description)
        for description in SWITCHES
        if is_supported(coordinator, description)
    )


class NixieClockSwitch(NixieClockEntity, SwitchEntity):
    """Switch for a two-valued clock parameter."""

    entity_description: NixieSwitchDescription

    @property
    def is_on(self) -> bool | None:
        """Return true if the switch is on."""
        if (value := self.value) is None:
            return None
        return int(value) == self.entity_description.on_value

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        await self.coordinator.async_set_parameter(
            self.entity_description.key, self.entity_description.on_value
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        await self.coordinator.async_set_parameter(
            self.entity_description.key, self.entity_description.off_value
        )
