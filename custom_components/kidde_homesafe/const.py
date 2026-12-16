"""Constants for the Kidde HomeSafe integration."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any, Final

DOMAIN: Final = "kidde_homesafe"
MANUFACTURER: Final = "Kidde"

# Config entry data keys
CONF_CONNECTION_TYPE: Final = "connection_type"
CONF_COOKIES: Final = "cookies"
CONF_UPDATE_INTERVAL: Final = "update_interval"
CONF_SILENT_RELOGIN: Final = "silent_relogin"
CONF_EMAIL: Final = "email"
CONF_PASSWORD: Final = "password"

# Connection types
CONNECTION_TYPE_CLOUD: Final = "cloud"
CONNECTION_TYPE_BLUETOOTH: Final = "bluetooth"

# Cloud polling
DEFAULT_UPDATE_INTERVAL: Final = 30
MIN_UPDATE_INTERVAL: Final = 5
MAX_UPDATE_INTERVAL: Final = 3600
CLOUD_TIMEOUT: Final = 30

# Event entity
EVENT_TYPE_STATUS_CHANGED: Final = "status_changed"


class PasswordRequiredError(ValueError):
    """Automatic sign-in was requested and no password is available."""


def merge_cloud_credentials(
    previous: Mapping[str, Any],
    *,
    email: str,
    cookies: Mapping[str, str],
    silent: bool,
    password: str | None,
) -> dict[str, Any]:
    """Return entry data with the session, and the password only if opted in.

    A blank ``password`` while silent re-login stays on keeps the password
    already stored. Turning the option off removes it. ``previous`` supplies
    every other key, so a reauth does not drop the connection type.
    """
    data = dict(previous)
    data[CONF_CONNECTION_TYPE] = data.get(CONF_CONNECTION_TYPE, CONNECTION_TYPE_CLOUD)
    data[CONF_EMAIL] = email
    data[CONF_COOKIES] = dict(cookies)
    data[CONF_SILENT_RELOGIN] = bool(silent)
    if not silent:
        data.pop(CONF_PASSWORD, None)
        return data
    if password:
        data[CONF_PASSWORD] = password
        return data
    if not data.get(CONF_PASSWORD):
        raise PasswordRequiredError
    return data


def client_credentials(data: Mapping[str, Any]) -> tuple[str | None, str | None]:
    """Return the email and password the cloud client may use to renew.

    The password is omitted unless silent re-login is on, even if a previous
    version of the entry left one behind.
    """
    email = data.get(CONF_EMAIL)
    if not data.get(CONF_SILENT_RELOGIN):
        return email, None
    password = data.get(CONF_PASSWORD) or None
    return email, password


def reload_key(data: Mapping[str, Any], options: Mapping[str, Any]) -> tuple[Any, ...]:
    """Identify settings that require a reload. Cookie changes do not.

    The password is hashed so the key can be compared without keeping a
    second copy of it. The hash is not a substitute for storage encryption.
    """
    interval = options.get(
        CONF_UPDATE_INTERVAL,
        data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
    )
    silent = bool(data.get(CONF_SILENT_RELOGIN))
    secret = data.get(CONF_PASSWORD, "") if silent else ""
    digest = hashlib.sha256(secret.encode()).hexdigest() if secret else ""
    return (interval, silent, digest)
