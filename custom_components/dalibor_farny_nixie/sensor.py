"""Sensor platform for Dalibor Farny Nixie Clock."""
from __future__ import annotations

import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT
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
    """Set up Dalibor Farny Nixie Clock sensors."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    clock_id = data["clock_id"]
    device_info = data["device_info"]
    clock_name = data["clock_name"]
    product_name = data["product_name"]

    async_add_entities(
        [
            NixieClockFirmwareSensor(coordinator, clock_id, device_info, clock_name, product_name),
            NixieClockRSSISensor(coordinator, clock_id, device_info, clock_name, product_name),
            NixieClockStatusSensor(coordinator, clock_id, device_info, clock_name, product_name),
        ]
    )


class NixieClockFirmwareSensor(NixieClockEntity, SensorEntity):
    """Firmware version sensor."""

    _attr_icon = "mdi:chip"

    def __init__(self, coordinator, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._attr_unique_id = f"{clock_id}_firmware"
        self._attr_name = f"{clock_name} Firmware"

    @property
    def native_value(self) -> str | None:
        """Return the firmware version."""
        return self.coordinator.data.get("firmware")


class NixieClockRSSISensor(NixieClockEntity, SensorEntity):
    """WiFi signal strength sensor."""

    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_icon = "mdi:wifi"

    def __init__(self, coordinator, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._attr_unique_id = f"{clock_id}_rssi"
        self._attr_name = f"{clock_name} WiFi Signal"

    @property
    def native_value(self) -> int | None:
        """Return the signal strength."""
        return self.coordinator.data.get("rssi")


class NixieClockStatusSensor(NixieClockEntity, SensorEntity):
    """Online status sensor."""

    _attr_icon = "mdi:clock-digital"

    def __init__(self, coordinator, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, clock_id, device_info, clock_name, product_name)
        self._attr_unique_id = f"{clock_id}_status"
        self._attr_name = f"{clock_name} Status"

    @property
    def available(self) -> bool:
        """Status is available whenever the API answered."""
        return self.coordinator.last_update_success

    @property
    def native_value(self) -> str:
        """Return the status."""
        return "online" if self.coordinator.data.get("online") else "offline"

    @property
    def icon(self) -> str:
        """Return icon based on status."""
        if self.coordinator.data.get("online"):
            return "mdi:clock-check"
        return "mdi:clock-alert"
