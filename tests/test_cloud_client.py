"""Clean-room client tests against scripted HTTP responses.

No Home Assistant runtime and no account data. Payloads are tiny stand-ins
for the shapes in docs/api-contract.md.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

_PATH = Path(__file__).parents[1] / "custom_components" / "kidde_homesafe" / "api.py"
_spec = importlib.util.spec_from_file_location("kidde_api_contract", _PATH)
assert _spec is not None and _spec.loader is not None
api = importlib.util.module_from_spec(_spec)
sys.modules["kidde_api_contract"] = api
_spec.loader.exec_module(api)


class _Response:
    def __init__(self, status: int, payload: Any = None, cookies: dict[str, str] | None = None) -> None:
        self.status = status
        self._payload = payload
        self.cookies = _CookieJar(cookies or {})

    async def json(self) -> Any:
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _Morsel:
    def __init__(self, key: str, value: str) -> None:
        self.key = key
        self.value = value


class _CookieJar:
    def __init__(self, cookies: dict[str, str]) -> None:
        self._cookies = cookies

    def values(self) -> list[_Morsel]:
        return [_Morsel(key, value) for key, value in self._cookies.items()]


class _Result:
    def __init__(self, response: _Response) -> None:
        self._response = response

    async def __aenter__(self) -> _Response:
        return self._response

    async def __aexit__(self, *_args: object) -> None:
        return None


class _Script:
    """Returns a prepared response for each request, in call order."""

    def __init__(self, responses: list[_Response]) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> _Result:
        self.calls.append((method, url, kwargs))
        if not self._responses:
            raise AssertionError(f"unexpected request {method} {url}")
        return _Result(self._responses.pop(0))


def _run(coro: Any) -> Any:
    return asyncio.run(coro)


def test_poll_indexes_locations_devices_and_events() -> None:
    script = _Script(
        [
            _Response(200, [{"id": 7, "name": "Example home"}]),
            _Response(
                200,
                [
                    {"id": 1, "location_id": 7, "label": "Hall"},
                    {"id": 1, "location_id": 7, "label": "Hall replaced"},
                ],
            ),
            _Response(200, {"events": [{"id": 3, "event_type": "test"}]}),
        ]
    )
    dataset = _run(api.KiddeClient({}, script).get_data())  # type: ignore[arg-type]
    assert dataset.locations[7]["name"] == "Example home"
    assert dataset.devices[1]["label"] == "Hall replaced"
    assert dataset.events[3]["event_type"] == "test"
    assert script.calls[0][1].endswith("/location")
    assert script.calls[1][1].endswith("/location/7/device")
    assert script.calls[2][1].endswith("/location/7/event")


def test_event_list_and_empty_body_are_accepted() -> None:
    script = _Script(
        [
            _Response(200, [{"id": 4, "name": "Example"}]),
            _Response(200, []),
            _Response(204, None),
        ]
    )
    dataset = _run(api.KiddeClient({}, script).get_data())  # type: ignore[arg-type]
    assert dataset.devices == {}
    assert dataset.events == {}


def test_malformed_device_payload_is_a_communication_error() -> None:
    script = _Script(
        [
            _Response(200, [{"id": 4, "name": "Example"}]),
            _Response(200, {"devices": []}),
        ]
    )
    with pytest.raises(api.KiddeClientCommunicationError):
        _run(api.KiddeClient({}, script).get_data(get_events=False))  # type: ignore[arg-type]


def test_login_requires_a_cookie() -> None:
    script = _Script([_Response(200, {"ok": True}, cookies={})])
    with pytest.raises(api.KiddeClientCommunicationError):
        _run(api.KiddeClient.from_login("person@example.com", "not-a-real-secret", script))  # type: ignore[arg-type]
    body = script.calls[0][2]["json"]
    assert body == {"email": "person@example.com", "password": "not-a-real-secret"}
    assert script.calls[0][1].endswith("/auth/login")


def test_login_stores_cookies_and_drops_the_password() -> None:
    script = _Script([_Response(204, None, cookies={"session": "example-cookie"})])
    client = _run(
        api.KiddeClient.from_login("person@example.com", "not-a-real-secret", script)  # type: ignore[arg-type]
    )
    assert client.cookies == {"session": "example-cookie"}
    assert client._password is None


def test_rejected_session_renews_once_when_credentials_were_provided() -> None:
    script = _Script(
        [
            _Response(401),
            _Response(204, None, cookies={"session": "renewed-example"}),
            _Response(200, [{"id": 8, "name": "Example home"}]),
        ]
    )
    client = api.KiddeClient(
        {"session": "stale-example"},
        script,  # type: ignore[arg-type]
        email="person@example.com",
        password="not-a-real-secret",
    )
    dataset = _run(client.get_data(get_devices=False, get_events=False))
    assert dataset.locations[8]["name"] == "Example home"
    assert client.cookies == {"session": "renewed-example"}
    assert script.calls[1][0] == "POST"
    assert script.calls[2][2]["cookies"] == {"session": "renewed-example"}


def test_rejected_session_without_credentials_stays_an_auth_error() -> None:
    script = _Script([_Response(403)])
    with pytest.raises(api.KiddeClientAuthError):
        _run(api.KiddeClient({}, script).get_data(get_events=False))  # type: ignore[arg-type]
    assert len(script.calls) == 1


def test_a_second_rejection_after_renewal_is_not_retried() -> None:
    script = _Script(
        [
            _Response(401),
            _Response(204, None, cookies={"session": "renewed-example"}),
            _Response(401),
        ]
    )
    client = api.KiddeClient(
        {},
        script,  # type: ignore[arg-type]
        email="person@example.com",
        password="not-a-real-secret",
    )
    with pytest.raises(api.KiddeClientAuthError):
        _run(client.get_data(get_devices=False, get_events=False))
    assert len(script.calls) == 3


def test_command_posts_the_command_name() -> None:
    script = _Script([_Response(204)])
    _run(
        api.KiddeClient({"session": "example-cookie"}, script).device_command(  # type: ignore[arg-type]
            4, 9, api.KiddeCommand.HUSH
        )
    )
    method, url, kwargs = script.calls[0]
    assert method == "POST"
    assert url.endswith("/location/4/device/9/hush")
    assert kwargs["cookies"] == {"session": "example-cookie"}
