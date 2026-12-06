"""Select platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CATHODE_CLEANING_MODES,
    COLON_MODES,
    CONNECTIVITY_MODES,
    DATE_DISPLAY_MODES,
    DST_MODES,
    SYSTEM_LED_MODES,
    TIME_SYNC_MODES,
    TIMEZONE_MAP,
    TRANSITION_MODES,
)
from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription, is_supported


@dataclass(frozen=True, kw_only=True)
class NixieSelectDescription(SelectEntityDescription, NixieEntityDescription):
    """Describes a select backed by an enumerated clock parameter."""

    values: dict[int, str]


SELECTS = (
    NixieSelectDescription(
        key="transition",
        name="Transition",
        icon="mdi:transition",
        values=TRANSITION_MODES,
        unique_suffix="transition",
    ),
    NixieSelectDescription(
        key="colonmode",
        name="Colon Mode",
        icon="mdi:dots-vertical",
        values=COLON_MODES,
        unique_suffix="colon_mode",
        products=(2, 6, 8, 15),
    ),
    NixieSelectDescription(
        key="datedisplay",
        name="Date Display",
        icon="mdi:calendar",
        values=DATE_DISPLAY_MODES,
        unique_suffix="date_display",
    ),
    NixieSelectDescription(
        key="photonled",
        name="System LED",
        icon="mdi:led-on",
        values=SYSTEM_LED_MODES,
        unique_suffix="system_led",
    ),
    NixieSelectDescription(
        key="dst",
        name="Daylight Saving",
        icon="mdi:clock-time-four",
        values=DST_MODES,
        unique_suffix="dst",
    ),
    NixieSelectDescription(
        key="timezone",
        name="Timezone",
        icon="mdi:map-clock",
        values=TIMEZONE_MAP,
        unique_suffix="timezone",
    ),
    NixieSelectDescription(
        key="slotmachineperiod",
        name="Cathode Cleaning",
        icon="mdi:broom",
        values=CATHODE_CLEANING_MODES,
        unique_suffix="cathode_cleaning",
        entity_category=EntityCategory.CONFIG,
    ),
    NixieSelectDescription(
        key="timesync",
        name="Time Source",
        icon="mdi:clock-check-outline",
        values=TIME_SYNC_MODES,
        unique_suffix="time_sync",
        entity_category=EntityCategory.CONFIG,
    ),
    NixieSelectDescription(
        key="connectivitymode",
        name="Connectivity Mode",
        icon="mdi:cloud-outline",
        values=CONNECTIVITY_MODES,
        unique_suffix="connectivity_mode",
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock selects."""
    coordinator = entry.runtime_data
    async_add_entities(
        NixieClockSelect(coordinator, description)
        for description in SELECTS
        if is_supported(coordinator, description)
    )


class NixieClockSelect(NixieClockEntity, SelectEntity):
    """Select for an enumerated clock parameter."""

    entity_description: NixieSelectDescription

    @property
    def options(self) -> list[str]:
        """Return the available options."""
        return list(self.entity_description.values.values())

    @property
    def current_option(self) -> str | None:
        """Return the selected option."""
        value = self.value
        if value is None:
            return None
        return self.entity_description.values.get(int(value))

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        for key, label in self.entity_description.values.items():
            if label == option:
                await self.coordinator.async_set_parameter(
                    self.entity_description.key, key
                )
                return
