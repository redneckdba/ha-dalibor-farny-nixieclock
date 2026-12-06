"""Button platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription


@dataclass(frozen=True, kw_only=True)
class NixieButtonDescription(ButtonEntityDescription, NixieEntityDescription):
    """Describes a button that writes a fixed value to a parameter."""

    press_value: int = 1


BUTTONS = (
    NixieButtonDescription(
        key="switchtotimemode",
        name="Show Time",
        icon="mdi:clock-outline",
        unique_suffix="show_time",
    ),
    NixieButtonDescription(
        key="slotmachinemode",
        name="Run Cathode Cleaning",
        icon="mdi:broom",
        unique_suffix="run_cathode_cleaning",
    ),
    NixieButtonDescription(
        key="reset",
        name="Restart",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
        unique_suffix="restart",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        NixieClockButton(coordinator, description) for description in BUTTONS
    )


class NixieClockButton(NixieClockEntity, ButtonEntity):
    """Button that triggers an action on the clock."""

    entity_description: NixieButtonDescription

    async def async_press(self) -> None:
        """Send the command to the clock."""
        await self.coordinator.async_set_parameter(
            self.entity_description.key, self.entity_description.press_value
        )
