"""Binary sensor platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription
from .schedule import decode


@dataclass(frozen=True, kw_only=True)
class NixieBinarySensorDescription(
    BinarySensorEntityDescription, NixieEntityDescription
):
    """Describes a clock binary sensor."""


NIGHT_MODE = NixieBinarySensorDescription(
    key="nmstr",
    name="Night Mode",
    icon="mdi:weather-night",
    unique_suffix="night_mode",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock binary sensors."""
    coordinator = entry.runtime_data
    if coordinator.supports(NIGHT_MODE.key):
        async_add_entities([NixieClockNightModeSensor(coordinator, NIGHT_MODE)])


class NixieClockNightModeSensor(NixieClockEntity, BinarySensorEntity):
    """On while the schedule says night brightness, at the clock's own time."""

    @property
    def is_on(self) -> bool | None:
        """Return True if the current hour of the clock is a night hour."""
        data = self.coordinator.data or {}
        weekday, local_time = data.get("weekday"), data.get("local_time")
        try:
            schedule = decode(str(self.value))
            day = int(weekday) - 1  # wd: 1 = Sunday, schedule: 0 = Sunday
            hour = int(str(local_time).split(":", 1)[0])
            return schedule[day][hour]
        except (TypeError, ValueError, IndexError):
            return None
