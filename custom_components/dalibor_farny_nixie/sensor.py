"""Sensor platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import NixieConfigEntry
from .entity import NixieClockEntity, NixieEntityDescription


@dataclass(frozen=True, kw_only=True)
class NixieSensorDescription(SensorEntityDescription, NixieEntityDescription):
    """Describes a clock sensor."""

    local_only: bool = False


SENSORS = (
    NixieSensorDescription(
        key="firmware",
        name="Firmware",
        icon="mdi:chip",
        unique_suffix="firmware",
    ),
    NixieSensorDescription(
        key="rssi",
        name="WiFi Signal",
        icon="mdi:wifi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        unique_suffix="rssi",
    ),
    NixieSensorDescription(
        key="ip_address",
        name="IP Address",
        icon="mdi:ip-network",
        entity_category=EntityCategory.DIAGNOSTIC,
        unique_suffix="ip_address",
        local_only=True,
    ),
)

STATUS_SENSOR = NixieSensorDescription(
    key="online", name="Status", unique_suffix="status"
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NixieConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Dalibor Farny Nixie Clock sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        NixieClockSensor(coordinator, description)
        for description in SENSORS
        if coordinator.is_local or not description.local_only
    ]
    entities.append(NixieClockStatusSensor(coordinator, STATUS_SENSOR))
    async_add_entities(entities)


class NixieClockSensor(NixieClockEntity, SensorEntity):
    """Sensor showing a value of the clock."""

    @property
    def native_value(self) -> str | int | None:
        """Return the value."""
        return self.value


class NixieClockStatusSensor(NixieClockEntity, SensorEntity):
    """Online status sensor.

    Cloud: is the clock connected to the cloud. Local: does the clock answer.
    """

    @property
    def available(self) -> bool:
        """Status is available whenever the last update succeeded."""
        return self.coordinator.last_update_success

    @property
    def native_value(self) -> str:
        """Return the status."""
        return "online" if self.value else "offline"

    @property
    def icon(self) -> str:
        """Return icon based on status."""
        return "mdi:clock-check" if self.value else "mdi:clock-alert"
