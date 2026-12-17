"""Device-class catalog tests. These do not import Home Assistant."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_PATH = Path(__file__).parents[1] / "custom_components" / "kidde_homesafe" / "catalog.py"
_spec = importlib.util.spec_from_file_location("kidde_catalog", _PATH)
assert _spec is not None and _spec.loader is not None
catalog = importlib.util.module_from_spec(_spec)
sys.modules["kidde_catalog"] = catalog
_spec.loader.exec_module(catalog)


def test_life_safety_device_classes() -> None:
    """Water, freeze, low battery, and contact use HomeKit-facing classes."""
    assert catalog.binary_sensor_spec("water_alarm").device_class == "moisture"
    assert catalog.binary_sensor_spec("low_temp_alarm").device_class == "cold"
    assert catalog.binary_sensor_spec("low_battery_alarm").device_class == "battery"
    contact = catalog.binary_sensor_spec("contact_lost")
    assert contact.device_class == "connectivity"
    assert contact.invert is True
    assert contact.name == "Cloud contact"


def test_connectivity_is_on_only_while_contact_is_present() -> None:
    contact = catalog.binary_sensor_spec("contact_lost")
    online = catalog.binary_sensor_spec("offline")
    assert catalog.binary_state(contact, False) is True
    assert catalog.binary_state(contact, True) is False
    assert catalog.binary_state(online, False) is True
    assert catalog.binary_state(online, True) is False
    assert online.available_when_offline is True


def test_alarm_flags_and_battery_text() -> None:
    water = catalog.binary_sensor_spec("water_alarm")
    freeze = catalog.binary_sensor_spec("low_temp_alarm")
    battery = catalog.binary_sensor_spec("low_battery_alarm")
    state = catalog.binary_sensor_spec("battery_state")
    lost = catalog.binary_sensor_spec("lost")
    assert catalog.binary_state(water, True) is True
    assert catalog.binary_state(freeze, False) is False
    assert catalog.binary_state(battery, True) is True
    assert catalog.binary_state(water, None) is None
    assert catalog.binary_state(state, "ok") is False
    assert catalog.binary_state(state, "Good") is False
    assert catalog.binary_state(state, "Low") is True
    assert lost.device_class == "problem"
    assert lost.invert is False


def test_catalog_keys_are_unique() -> None:
    keys = [spec.key for spec in catalog.CLOUD_BINARY_SENSORS]
    assert len(keys) == len(set(keys))
