"""Tests for opt-in password storage. No Home Assistant and no real secrets."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_PATH = Path(__file__).parents[1] / "custom_components" / "kidde_homesafe" / "const.py"
_spec = importlib.util.spec_from_file_location("kidde_const", _PATH)
assert _spec is not None and _spec.loader is not None
const = importlib.util.module_from_spec(_spec)
sys.modules["kidde_const"] = const
_spec.loader.exec_module(const)


def test_password_is_stored_only_when_silent_relogin_is_on() -> None:
    stored = const.merge_cloud_credentials(
        {},
        email="person@example.com",
        cookies={"session": "example-cookie"},
        silent=True,
        password="not-a-real-secret",
    )
    assert stored["password"] == "not-a-real-secret"
    assert stored["silent_relogin"] is True

    cookies_only = const.merge_cloud_credentials(
        stored,
        email="person@example.com",
        cookies={"session": "example-cookie"},
        silent=False,
        password="not-a-real-secret",
    )
    assert "password" not in cookies_only
    assert cookies_only["silent_relogin"] is False


def test_blank_password_keeps_the_saved_one_until_the_option_is_turned_off() -> None:
    previous = {
        "connection_type": "cloud",
        "password": "not-a-real-secret",
        "silent_relogin": True,
    }
    kept = const.merge_cloud_credentials(
        previous,
        email="person@example.com",
        cookies={"session": "example-cookie"},
        silent=True,
        password=None,
    )
    assert kept["password"] == "not-a-real-secret"

    with pytest.raises(const.PasswordRequiredError):
        const.merge_cloud_credentials(
            {},
            email="person@example.com",
            cookies={"session": "example-cookie"},
            silent=True,
            password=None,
        )


def test_client_receives_the_password_only_when_opted_in() -> None:
    data = {
        "email": "person@example.com",
        "password": "not-a-real-secret",
        "silent_relogin": False,
    }
    assert const.client_credentials(data) == ("person@example.com", None)
    data["silent_relogin"] = True
    assert const.client_credentials(data) == ("person@example.com", "not-a-real-secret")


def test_reload_key_ignores_cookie_changes() -> None:
    base = {
        "cookies": {"session": "one"},
        "silent_relogin": True,
        "password": "not-a-real-secret",
        "update_interval": 30,
    }
    options = {"update_interval": 30}
    renewed = dict(base)
    renewed["cookies"] = {"session": "two"}
    assert const.reload_key(base, options) == const.reload_key(renewed, options)

    changed = dict(base)
    changed["password"] = "different-example"
    assert const.reload_key(base, options) != const.reload_key(changed, options)
    off = dict(base)
    off["silent_relogin"] = False
    assert const.reload_key(base, options) != const.reload_key(off, options)
