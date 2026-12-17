"""Binary sensor platform for Kidde Homesafe integration."""

from __future__ import annotations

import logging

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import CLOUD_BINARY_SENSORS, BinarySensorSpec, binary_state
from .coordinator import KiddeBLECoordinator, KiddeConfigEntry, KiddeCoordinator
from .entity import KiddeBLEEntity, KiddeEntity

PARALLEL_UPDATES = 0

# Constants for dictionary keys
KEY_MODEL = "model"

logger = logging.getLogger(__name__)


def _description(spec: BinarySensorSpec) -> BinarySensorEntityDescription:
    """Build a Home Assistant description from the catalog."""
    device_class = (
        BinarySensorDeviceClass(spec.device_class) if spec.device_class else None
    )
    return BinarySensorEntityDescription(
        key=spec.key,
        name=spec.name,
        icon=spec.icon,
        device_class=device_class,
        entity_category=EntityCategory.DIAGNOSTIC if spec.diagnostic else None,
    )


_BLE_CLOUD_LINK_DESCRIPTION = BinarySensorEntityDescription(
    key="cloud_link",
    translation_key="cloud_link",
    device_class=BinarySensorDeviceClass.CONNECTIVITY,
    entity_category=EntityCategory.DIAGNOSTIC,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KiddeConfigEntry,
    async_add_devices: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensor platform."""
    coordinator = entry.runtime_data
    if isinstance(coordinator, KiddeBLECoordinator):
        async_add_devices(
            [KiddeBLECloudLinkEntity(coordinator, _BLE_CLOUD_LINK_DESCRIPTION)]
        )
        return
    sensors: list[BinarySensorEntity] = []

    for device_id, device_data in coordinator.data.devices.items():
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug(
                "Checking model: [%s]",
                coordinator.data.devices[device_id].get(KEY_MODEL, "Unknown"),
            )

        for spec in CLOUD_BINARY_SENSORS:
            if spec.key in device_data:
                sensors.append(KiddeBinarySensorEntity(coordinator, device_id, spec))

    async_add_devices(sensors)


class KiddeBinarySensorEntity(KiddeEntity, BinarySensorEntity):
    """Binary sensor for one cloud device field."""

    def __init__(
        self,
        coordinator: KiddeCoordinator,
        device_id: int,
        spec: BinarySensorSpec,
    ) -> None:
        """Initialize from the catalog entry."""
        super().__init__(coordinator, device_id, _description(spec))
        self._spec = spec
        self._available_when_offline = spec.available_when_offline

    @property
    def is_on(self) -> bool | None:
        """Return the value of the binary sensor."""
        return binary_state(self._spec, self.kidde_device.get(self._spec.key))


class KiddeBLECloudLinkEntity(KiddeBLEEntity, BinarySensorEntity):
    """Cloud link as reported by the alarm in its BLE broadcast.

    Works during an internet outage, when the cloud entry cannot report it.
    """

    coordinator: KiddeBLECoordinator

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle an updated advertisement."""
        self.async_write_ha_state()

    @property
    def is_on(self) -> bool | None:
        """Return True while the alarm reports a working cloud link."""
        advertisement = self.coordinator.advertisement
        return advertisement.cloud_link if advertisement else None
