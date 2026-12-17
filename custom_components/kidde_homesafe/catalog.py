"""Cloud binary-sensor catalog.

Home Assistant device-class strings live here so tests can check them
without importing Home Assistant. ``binary_sensor.py`` is the only
platform that turns these strings into ``BinarySensorDeviceClass``.

``connectivity`` means on = connected. Flags that are true when the link
is gone are marked ``invert``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class BinarySensorSpec:
    """One cloud binary sensor and the way its raw value is shown."""

    key: str
    name: str
    icon: str
    device_class: str | None = None
    diagnostic: bool = False
    invert: bool = False
    kind: Literal["flag", "battery_state"] = "flag"
    available_when_offline: bool = False


CLOUD_BINARY_SENSORS: tuple[BinarySensorSpec, ...] = (
    BinarySensorSpec(
        key="smoke_alarm",
        name="Smoke Alarm",
        icon="mdi:smoke-detector-variant-alert",
        device_class="smoke",
    ),
    BinarySensorSpec(
        key="smoke_hushed",
        name="Smoke Hushed",
        icon="mdi:smoke-detector-variant-off",
    ),
    BinarySensorSpec(
        key="co_alarm",
        name="CO Alarm",
        icon="mdi:molecule-co",
        device_class="carbon_monoxide",
    ),
    BinarySensorSpec(
        key="hardwire_smoke",
        name="Hardwire Smoke Alarm",
        icon="mdi:smoke-detector-variant-alert",
        device_class="smoke",
    ),
    BinarySensorSpec(
        key="too_much_smoke",
        name="Too Much Smoke",
        icon="mdi:smoke-detector-variant-alert",
        device_class="smoke",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="contact_lost",
        name="Cloud contact",
        icon="mdi:smoke-detector-variant-off",
        device_class="connectivity",
        invert=True,
    ),
    BinarySensorSpec(
        key="lost",
        name="Lost",
        icon="mdi:smoke-detector-variant-off",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="water_alarm",
        name="Water Alert",
        icon="mdi:water-alert",
        device_class="moisture",
    ),
    BinarySensorSpec(
        key="low_temp_alarm",
        name="Freeze Alert",
        icon="mdi:snowflake-alert",
        device_class="cold",
    ),
    BinarySensorSpec(
        key="low_battery_alarm",
        name="Battery Low Alert",
        icon="mdi:battery-alert-variant",
        device_class="battery",
    ),
    BinarySensorSpec(
        key="reset_flag",
        name="Reset Flag",
        icon="mdi:history",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_lwbat_mb",
        name="Main Board Low Battery Fault",
        icon="mdi:battery-alert",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_lwbat_wb",
        name="Wireless Board Low Battery Fault",
        icon="mdi:battery-alert",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_fat_lwbat",
        name="Fatal Low Battery Fault",
        icon="mdi:battery-alert",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_fat_eol",
        name="Fatal End of Life Fault",
        icon="mdi:calendar-alert",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_eol",
        name="End of Life Fault",
        icon="mdi:calendar-alert",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_pho",
        name="Photoelectric Sensor Fault",
        icon="mdi:alert-circle",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_co",
        name="CO Sensor Fault",
        icon="mdi:alert-circle",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="flt_i2c",
        name="I2C Bus Fault",
        icon="mdi:alert-circle",
        device_class="problem",
        diagnostic=True,
    ),
    BinarySensorSpec(
        key="offline",
        name="Online",
        icon="mdi:wifi-alert",
        device_class="connectivity",
        invert=True,
        available_when_offline=True,
    ),
    BinarySensorSpec(
        key="battery_state",
        name="Battery State",
        icon="mdi:battery",
        device_class="battery",
        kind="battery_state",
    ),
)

_BY_KEY = {spec.key: spec for spec in CLOUD_BINARY_SENSORS}


def binary_sensor_spec(key: str) -> BinarySensorSpec:
    """Return the catalog entry for one cloud binary sensor."""
    return _BY_KEY[key]


def binary_state(spec: BinarySensorSpec, raw: Any) -> bool | None:
    """Return the on/off value Home Assistant should show.

    ``None`` stays unknown. Battery text is low unless it is ``Good`` or
    ``ok``. An inverted flag is on when the raw value is false, which is
    how connectivity is defined (on means connected).
    """
    if raw is None:
        return None
    if spec.kind == "battery_state":
        return raw not in ("Good", "ok")
    if spec.invert:
        return not bool(raw)
    return bool(raw)
