"""Repair-issue ids for the Kidde cloud.

The issue registry itself is called from the coordinator. This module only
decides the id and the translation key so tests can check them without
Home Assistant.
"""

from __future__ import annotations

CLOUD_UNREACHABLE = "cloud_unreachable"


def unreachable_issue_id(entry_id: str) -> str:
    """Return the repairs id for one config entry.

    The entry id is part of the issue id so two accounts do not overwrite
    each other.
    """
    return f"{CLOUD_UNREACHABLE}_{entry_id}"
