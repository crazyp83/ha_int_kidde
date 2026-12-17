"""Coordinators for the Kidde HomeSafe integration."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothDataUpdateCoordinator,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from .api import (
    KiddeClient,
    KiddeClientAuthError,
    KiddeClientCommunicationError,
    KiddeDataset,
    is_unreachable,
)
from .ble import KiddeBLEAdvertisement, parse_service_info
from .const import CLOUD_TIMEOUT, CONF_COOKIES, DOMAIN, reload_key
from .identity import diagnostic_token
from .notices import CLOUD_UNREACHABLE, unreachable_issue_id

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

type KiddeConfigEntry = ConfigEntry[KiddeCoordinator | KiddeBLECoordinator]


class KiddeCoordinator(DataUpdateCoordinator[KiddeDataset]):
    """Coordinator for Kidde HomeSafe cloud polling."""

    config_entry: KiddeConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: KiddeConfigEntry,
        client: KiddeClient,
        update_interval: int,
    ) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=update_interval),
        )
        self.client = client
        self.reload_key = reload_key(config_entry.data, config_entry.options)

    def _persist_cookies(self) -> None:
        """Save renewed cookies without treating that write as a settings change."""
        fresh = dict(self.client.cookies)
        if self.config_entry.data.get(CONF_COOKIES) == fresh:
            return
        data = dict(self.config_entry.data)
        data[CONF_COOKIES] = fresh
        self.hass.config_entries.async_update_entry(self.config_entry, data=data)

    def _set_unreachable_notice(self, unreachable: bool) -> None:
        """Show or clear the repairs notice for a cloud that gave no answer."""
        issue_id = unreachable_issue_id(self.config_entry.entry_id)
        if not unreachable:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=CLOUD_UNREACHABLE,
            translation_placeholders={"entry": self.config_entry.title},
            config_entry_id=self.config_entry.entry_id,
        )

    async def _async_update_data(self) -> KiddeDataset:
        """Fetch data from the Kidde cloud."""
        try:
            async with asyncio.timeout(CLOUD_TIMEOUT):
                dataset = await self.client.get_data(get_events=False)
        except KiddeClientAuthError as err:
            self._set_unreachable_notice(False)
            raise ConfigEntryAuthFailed from err
        except TimeoutError as err:
            self._set_unreachable_notice(True)
            raise UpdateFailedUnreachable(
                f"No answer from the Kidde cloud within {CLOUD_TIMEOUT} s"
            ) from err
        except KiddeClientCommunicationError as err:
            if is_unreachable(err):
                self._set_unreachable_notice(True)
                raise UpdateFailedUnreachable(
                    "Cannot reach the Kidde cloud "
                    f"({type(err.__cause__).__name__}): {err}"
                ) from err
            self._set_unreachable_notice(False)
            raise UpdateFailed(
                f"Error communicating with the Kidde cloud: {err}"
            ) from err
        else:
            self._set_unreachable_notice(False)
            self._persist_cookies()
            return dataset


class KiddeBLECoordinator(PassiveBluetoothDataUpdateCoordinator):
    """Coordinator receiving passive BLE advertisements from a Kidde alarm.

    See docs/design.md for why this is push-only with no polling fallback.
    """

    config_entry: KiddeConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            address=address,
            mode=BluetoothScanningMode.PASSIVE,
            connectable=False,
        )
        self.advertisement: KiddeBLEAdvertisement | None = None
        self.last_service_info: BluetoothServiceInfoBleak | None = None
        # Seed with the most recent advertisement HA has already seen, so
        # entities have data immediately after setup.
        if service_info := bluetooth.async_last_service_info(
            hass, address, connectable=False
        ):
            self._parse(service_info)

    def _parse(self, service_info: BluetoothServiceInfoBleak) -> bool:
        """Parse an advertisement; return True if it parsed as a Kidde one."""
        parsed = parse_service_info(service_info)
        if parsed is None:
            return False
        self.last_service_info = service_info
        self.advertisement = parsed
        return True

    @callback
    def _async_handle_bluetooth_event(
        self,
        service_info: BluetoothServiceInfoBleak,
        change: BluetoothChange,
    ) -> None:
        """Handle a Bluetooth advertisement event."""
        previous = self.advertisement
        if self._parse(service_info):
            current = self.advertisement
            if (
                previous is not None
                and current is not None
                and previous.status_payload != current.status_payload
            ):
                _LOGGER.info(
                    (
                        "Unmapped Kidde BLE payload changed for device token %s "
                        "from %s to %s; this is diagnostic protocol data, not a "
                        "verified alarm or fault"
                    ),
                    diagnostic_token(service_info.address),
                    previous.status_payload_hex,
                    current.status_payload_hex,
                )
        # Always feed the base coordinator, even for adv packets that didn't
        # carry a parseable Kidde payload (e.g. a scan response with only the
        # name), so last-seen/availability bookkeeping doesn't stall.
        super()._async_handle_bluetooth_event(service_info, change)


@callback
def async_ble_cloud_link(hass: HomeAssistant, serial_number: str | None) -> bool | None:
    """Return the cloud link reported over BLE by the alarm with this serial.

    None when no loaded Bluetooth entry tracks that serial, the alarm has not
    been heard recently, or its payload does not carry a mapped link state.
    """
    if not serial_number:
        return None
    wanted = serial_number.strip().upper()
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        coordinator = entry.runtime_data
        if not isinstance(coordinator, KiddeBLECoordinator):
            continue
        advertisement = coordinator.advertisement
        if (
            advertisement is None
            or not coordinator.available
            or (advertisement.serial_number or "").strip().upper() != wanted
        ):
            continue
        return advertisement.cloud_link
    return None
