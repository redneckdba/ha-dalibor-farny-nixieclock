"""Base entity for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CLOCK_PRODUCTS, DOMAIN


class NixieClockEntity(CoordinatorEntity):
    """Base entity for Nixie Clock."""

    def __init__(self, coordinator, clock_id: str, device_info: dict, clock_name: str, product_name: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._clock_id = clock_id
        self._device_info_data = device_info
        self._clock_name = clock_name
        self._product_name = product_name

    @property
    def available(self) -> bool:
        """Entities are unavailable while the clock is offline."""
        return super().available and bool((self.coordinator.data or {}).get("online"))

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        product_id = self._device_info_data.get("product_id", "unknown")
        model = CLOCK_PRODUCTS.get(str(product_id), self._product_name)
        
        return DeviceInfo(
            identifiers={(DOMAIN, self._clock_id)},
            name=self._clock_name,
            manufacturer="Dalibor Farny",
            model=model,
            sw_version=self.coordinator.data.get("firmware", "unknown"),
            configuration_url="https://user.daliborfarny.com",
        )

    @property
    def extra_state_attributes(self) -> dict:
        """Return extra state attributes."""
        attributes = {}
        
        if mac := self._device_info_data.get("mac_address"):
            attributes["mac_address"] = mac
        
        if sys_fw := self._device_info_data.get("system_firmware"):
            attributes["system_firmware"] = sys_fw
        
        if product_id := self._device_info_data.get("product_id"):
            attributes["product_id"] = product_id
            attributes["clock_type"] = CLOCK_PRODUCTS.get(str(product_id), "Unknown")
        
        return attributes
