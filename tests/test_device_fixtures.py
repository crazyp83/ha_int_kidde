"""P4010 and 60WLDR-W fixtures through the client and the device-class catalog.

The JSON files are synthetic. See tests/fixtures/README.md.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).parents[1]
_FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


api = _load("kidde_api_fixtures", _ROOT / "custom_components" / "kidde_homesafe" / "api.py")
catalog = _load(
    "kidde_catalog_fixtures", _ROOT / "custom_components" / "kidde_homesafe" / "catalog.py"
)


def _device(name: str) -> dict[str, Any]:
    return json.loads((_FIXTURES / name).read_text(encoding="utf-8"))


class _Morsel:
    def __init__(self, key: str, value: str) -> None:
        self.key = key
        self.value = value


class _Cookies:
    def values(self) -> list[_Morsel]:
        return []


class _Response:
    def __init__(self, payload: Any) -> None:
        self.status = 200
        self._payload = payload
        self.cookies = _Cookies()

    async def json(self) -> Any:
        return self._payload


class _Result:
    def __init__(self, response: _Response) -> None:
        self._response = response

    async def __aenter__(self) -> _Response:
        return self._response

    async def __aexit__(self, *_args: object) -> None:
        return None


class _Script:
    def __init__(self, payloads: list[Any]) -> None:
        self._payloads = list(payloads)

    def request(self, *_args: object, **_kwargs: object) -> _Result:
        return _Result(_Response(self._payloads.pop(0)))


def test_fixtures_contain_no_account_material() -> None:
    for path in _FIXTURES.glob("*.json"):
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        assert "@" not in text
        assert "password" not in lowered
        assert "cookie" not in lowered
        device = json.loads(text)
        assert device["synthetic"] is True
        assert str(device["serial_number"]).startswith("EXAMPLE-")
        assert device.get("ssid", "example-ssid") == "example-ssid"
        assert device["latitude"] == 0
        assert device["longitude"] == 0


def test_p4010_fixture_maps_smoke_and_co_for_homekit() -> None:
    device = _device("p4010acscoaq_wf.json")
    assert device["product_example"] == "P4010ACSCOAQ-WF"
    assert device["model"] == "wifiiaqdetector"
    for key, device_class in (
        ("smoke_alarm", "smoke"),
        ("co_alarm", "carbon_monoxide"),
        ("hardwire_smoke", "smoke"),
    ):
        assert key in device
        assert catalog.binary_sensor_spec(key).device_class == device_class
    assert "water_alarm" not in device
    assert device["iaq_temperature"]["Unit"] == "F"
    assert device["humidity"]["value"] == 40


def test_leak_fixture_maps_moisture_cold_and_battery() -> None:
    device = _device("60wldr_w.json")
    assert device["product_example"] == "60WLDR-W"
    assert device["model"] == "waterleakdetector"
    expected = {
        "water_alarm": "moisture",
        "low_temp_alarm": "cold",
        "low_battery_alarm": "battery",
        "contact_lost": "connectivity",
    }
    for key, device_class in expected.items():
        assert key in device
        spec = catalog.binary_sensor_spec(key)
        assert spec.device_class == device_class
    assert catalog.binary_sensor_spec("water_alarm").name == "Water Alert"
    assert catalog.binary_sensor_spec("low_temp_alarm").name == "Freeze Alert"
    wet = dict(device)
    wet["water_alarm"] = True
    cold = dict(device)
    cold["low_temp_alarm"] = True
    assert catalog.binary_state(catalog.binary_sensor_spec("water_alarm"), wet["water_alarm"])
    assert catalog.binary_state(
        catalog.binary_sensor_spec("low_temp_alarm"), cold["low_temp_alarm"]
    )
    assert (
        catalog.binary_state(
            catalog.binary_sensor_spec("contact_lost"), device["contact_lost"]
        )
        is True
    )


def test_client_returns_both_example_devices() -> None:
    smoke = _device("p4010acscoaq_wf.json")
    leak = _device("60wldr_w.json")
    script = _Script(
        [
            [{"id": 100, "name": "Example home"}],
            [smoke, leak],
            {"events": []},
        ]
    )
    dataset = asyncio.run(api.KiddeClient({}, script).get_data())
    assert set(dataset.devices) == {1001, 1002}
    assert dataset.devices[1001]["product_example"] == "P4010ACSCOAQ-WF"
    assert dataset.devices[1002]["model"] == "waterleakdetector"
    assert dataset.devices[1001]["co2"]["value"] == 600
