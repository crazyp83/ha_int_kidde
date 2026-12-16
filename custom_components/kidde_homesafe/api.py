"""Clean-room client for the Kidde HomeSafe cloud.

Protocol facts (host, paths, status codes, cookie session, JSON field names)
are recorded in ``docs/api-contract.md``. This file does not contain source
from the GPL-3.0 ``kidde-homesafe`` package.

The names exported here are the ones the rest of this integration already
imports. The request flow and the dataset assembly are original.
"""

from __future__ import annotations

import asyncio
import ssl
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import aiohttp

API_ROOT = "https://api.homesafe.kidde.com/api/v4"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=20)

_AUTH_STATUSES = frozenset({401, 403})
_TLS_ERRORS = (aiohttp.ClientSSLError, aiohttp.ServerFingerprintMismatch, ssl.SSLError)


class KiddeCommand(StrEnum):
    """Device commands the Kidde cloud accepts on a device URL."""

    IDENTIFY = "identify"
    IDENTIFYCANCEL = "identifycancel"
    TEST = "test"
    HUSH = "hush"


class KiddeClientError(Exception):
    """Base exception for Kidde client errors."""


class KiddeClientAuthError(KiddeClientError):
    """The Kidde cloud rejected the credentials or session cookies."""


class KiddeClientCommunicationError(KiddeClientError):
    """The Kidde cloud could not be reached or returned an error."""


def is_unreachable(err: KiddeClientCommunicationError) -> bool:
    """Return whether the cloud gave no answer at all.

    True for a connection error or a timeout. False for an HTTP error status,
    a reply that could not be read, and a TLS or certificate failure, because
    the host answered. Only the direct cause is checked. See
    ``docs/decisions.md``.
    """
    cause = err.__cause__
    if cause is None or isinstance(cause, _TLS_ERRORS):
        return False
    return isinstance(cause, (aiohttp.ClientConnectionError, TimeoutError))


@dataclass(frozen=True)
class KiddeDataset:
    """Locations, devices, and events from one account poll.

    Each mapping is keyed by the numeric ``id`` field of the cloud record.
    """

    locations: dict[int, dict[str, Any]]
    devices: dict[int, dict[str, Any]]
    events: dict[int, dict[str, Any]]


def _index_records(rows: list[Any], what: str) -> dict[int, dict[str, Any]]:
    """Key cloud records by ``id``. A later duplicate replaces an earlier one."""
    indexed: dict[int, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or "id" not in row:
            raise KiddeClientCommunicationError(f"{what} record has no id")
        indexed[row["id"]] = row
    return indexed


def _as_record_list(payload: Any, what: str) -> list[Any]:
    """Require a JSON list of records."""
    if not isinstance(payload, list):
        raise KiddeClientCommunicationError(f"{what} payload was not a list")
    return payload


def _event_records(payload: Any) -> list[Any]:
    """Accept the event shapes observed for this API.

    A 204 or JSON null means there are no events. A list is the events
    themselves. An object carries them under ``events``.
    """
    if payload is None:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        rows = payload.get("events", [])
        if isinstance(rows, list):
            return rows
    raise KiddeClientCommunicationError("Event payload was not a list")


def _cookie_map(response: aiohttp.ClientResponse) -> dict[str, str]:
    """Copy Set-Cookie pairs off a response."""
    return {morsel.key: morsel.value for morsel in response.cookies.values()}


class KiddeClient:
    """Cookie session for one Kidde HomeSafe account.

    ``email`` and ``password`` are optional. When both are set, a rejected
    session triggers one login and one retry of the failed request.
    """

    def __init__(
        self,
        cookies: Mapping[str, str],
        session: aiohttp.ClientSession | None = None,
        *,
        email: str | None = None,
        password: str | None = None,
    ) -> None:
        """Store cookies and, when opted in, the credentials for one renewal."""
        self.cookies = dict(cookies)
        self._session = session
        self._email = email or None
        self._password = password or None
        self._renewed = False

    @classmethod
    async def from_login(
        cls,
        email: str,
        password: str,
        session: aiohttp.ClientSession | None = None,
    ) -> KiddeClient:
        """Create a client by logging in. The password is not kept on it."""
        client = cls({}, session)
        client.cookies = await client._login(email, password)
        return client

    def _open(
        self,
        method: str,
        url: str,
        body: Mapping[str, Any] | None,
        cookies: Mapping[str, str] | None,
    ) -> Any:
        """Start one request on the shared session, or a short-lived one."""
        kwargs: dict[str, Any] = {"timeout": REQUEST_TIMEOUT}
        if body is not None:
            kwargs["json"] = dict(body)
        if cookies is not None:
            kwargs["cookies"] = dict(cookies)
        if self._session is not None:
            return self._session.request(method, url, **kwargs)
        return aiohttp.request(method, url, **kwargs)

    async def _decode(self, response: aiohttp.ClientResponse, *, read_json: bool) -> Any:
        """Turn a status into a payload or a typed error."""
        if response.status in _AUTH_STATUSES:
            raise KiddeClientAuthError("Kidde cloud rejected the session")
        if response.status >= 400:
            raise KiddeClientCommunicationError(f"HTTP {response.status}")
        if not read_json or response.status == 204:
            return None
        try:
            return await response.json()
        except (aiohttp.ClientError, ValueError, TypeError) as err:
            raise KiddeClientCommunicationError("Response was not JSON") from err

    async def _login(self, email: str, password: str) -> dict[str, str]:
        """Exchange an email and password for a fresh cookie map."""
        url = f"{API_ROOT}/auth/login"
        try:
            async with self._open(
                "POST", url, {"email": email, "password": password}, cookies=None
            ) as response:
                await self._decode(response, read_json=False)
                cookies = _cookie_map(response)
        except KiddeClientError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KiddeClientCommunicationError(str(err)) from err
        if not cookies:
            raise KiddeClientCommunicationError("Login did not return a session")
        return cookies

    async def _renew_session(self) -> bool:
        """Log in at most once. Return whether a new cookie map was stored."""
        if self._renewed or not self._email or not self._password:
            return False
        self._renewed = True
        self.cookies = await self._login(self._email, self._password)
        return True

    async def _perform(
        self,
        method: str,
        path: str,
        body: Mapping[str, Any] | None = None,
        *,
        read_json: bool = True,
    ) -> Any:
        """Perform one authenticated call, renewing the session a single time."""
        url = f"{API_ROOT}/{path}"
        try:
            async with self._open(method, url, body, self.cookies) as response:
                return await self._decode(response, read_json=read_json)
        except KiddeClientAuthError:
            if not await self._renew_session():
                raise
        except KiddeClientError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KiddeClientCommunicationError(str(err)) from err

        try:
            async with self._open(method, url, body, self.cookies) as response:
                return await self._decode(response, read_json=read_json)
        except KiddeClientError:
            raise
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KiddeClientCommunicationError(str(err)) from err

    async def get_data(
        self, get_devices: bool = True, get_events: bool = True
    ) -> KiddeDataset:
        """Load locations, then devices and events for every location."""
        self._renewed = False
        location_rows = _as_record_list(
            await self._perform("GET", "location"), "Location"
        )
        locations = _index_records(location_rows, "Location")

        device_paths = [
            f"location/{location_id}/device" for location_id in locations
        ] if get_devices else []
        event_paths = [
            f"location/{location_id}/event" for location_id in locations
        ] if get_events else []

        batches: list[Any] = []
        if device_paths or event_paths:
            batches = list(
                await asyncio.gather(
                    *(self._perform("GET", path) for path in device_paths),
                    *(self._perform("GET", path) for path in event_paths),
                )
            )

        device_rows: list[Any] = []
        for payload in batches[: len(device_paths)]:
            device_rows.extend(_as_record_list(payload, "Device"))
        event_rows: list[Any] = []
        for payload in batches[len(device_paths) :]:
            event_rows.extend(_event_records(payload))

        return KiddeDataset(
            locations,
            _index_records(device_rows, "Device"),
            _index_records(event_rows, "Event"),
        )

    async def device_command(
        self, location_id: int, device_id: int, command: KiddeCommand
    ) -> None:
        """Send a command to one device."""
        self._renewed = False
        await self._perform(
            "POST",
            f"location/{location_id}/device/{device_id}/{command}",
            read_json=True,
        )
