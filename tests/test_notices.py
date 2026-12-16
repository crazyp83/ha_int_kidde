"""Tests for the cloud-unreachable repairs id and its translation."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).parents[1]
_PATH = _ROOT / "custom_components" / "kidde_homesafe" / "notices.py"
_spec = importlib.util.spec_from_file_location("kidde_notices", _PATH)
assert _spec is not None and _spec.loader is not None
notices = importlib.util.module_from_spec(_spec)
sys.modules["kidde_notices"] = notices
_spec.loader.exec_module(notices)


def test_unreachable_issue_id_is_per_entry() -> None:
    assert notices.unreachable_issue_id("abc") == "cloud_unreachable_abc"
    assert notices.unreachable_issue_id("abc") != notices.unreachable_issue_id("def")


def test_strings_describe_what_to_do_while_the_cloud_is_down() -> None:
    strings = json.loads(
        (_ROOT / "custom_components" / "kidde_homesafe" / "strings.json").read_text()
    )
    issue = strings["issues"][notices.CLOUD_UNREACHABLE]
    assert "{entry}" in issue["description"]
    assert "Kidde app" in issue["description"]
    assert "all-clear" in issue["description"]
    english = json.loads(
        (
            _ROOT / "custom_components" / "kidde_homesafe" / "translations" / "en.json"
        ).read_text()
    )
    assert english["issues"][notices.CLOUD_UNREACHABLE] == issue
