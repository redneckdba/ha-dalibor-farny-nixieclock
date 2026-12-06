"""Base entity for Dalibor Farny Nixie Clock."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import NixieClockCoordinator


@dataclass(frozen=True, kw_only=True)
class NixieEntityDescription(EntityDescription):
    """Describes a clock entity.

    ``key`` is the API parameter, ``unique_suffix`` is appended to the clock id
    to build the unique id (kept stable across versions).
    """

    unique_suffix: str
    # Product ids that have this setting (None = all models)
    products: tuple[int, ...] | None = None


def is_supported(
    coordinator: NixieClockCoordinator, description: NixieEntityDescription
) -> bool:
    """Return True if the entity should be created for this clock."""
    if not coordinator.supports(description.key):
        return False
    return (
        description.products is None
        or coordinator.product_id is None
        or coordinator.product_id in description.products
    )


class NixieClockEntity(CoordinatorEntity[NixieClockCoordinator]):
    """Base entity for Nixie Clock."""

    _attr_has_entity_name = True
    entity_description: NixieEntityDescription

    def __init__(
        self, coordinator: NixieClockCoordinator, description: NixieEntityDescription
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.unique_base}_{description.unique_suffix}"
        self._attr_device_info = coordinator.device

    @property
    def value(self) -> Any:
        """Current value of this entity's parameter."""
        return (self.coordinator.data or {}).get(self.entity_description.key)

    @property
    def available(self) -> bool:
        """Entities are unavailable while the clock is offline."""
        return super().available and bool((self.coordinator.data or {}).get("online"))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra state attributes."""
        return self.coordinator.attributes or None
