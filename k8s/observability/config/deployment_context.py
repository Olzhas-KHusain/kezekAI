"""Summarize synthetic deployment metadata without external access."""

import re


def unavailable_context() -> dict:
    return {
        "status": "unavailable",
        "previous_commit": None,
        "current_commit": None,
        "changed_files_count": None,
        "source": "local_fixture",
        "live_verified": False,
    }


def valid_sha(value: object) -> bool:
    return type(value) is str and re.fullmatch(
        r"[0-9a-f]{40}", value
    ) is not None


def summarize_deployment(metadata: object) -> dict:
    if type(metadata) is not dict:
        return unavailable_context()

    previous = metadata.get("previous_commit")
    current = metadata.get("current_commit")

    if not valid_sha(previous) or not valid_sha(current):
        return unavailable_context()

    changed_files = metadata.get("changed_files")

    if type(changed_files) is not list:
        return unavailable_context()

    if any(
        type(name) is not str
        or not name.strip()
        or chr(0) in name
        for name in changed_files
    ):
        return unavailable_context()

    if len(changed_files) != len(set(changed_files)):
        return unavailable_context()

    if previous == current and changed_files:
        return unavailable_context()

    return {
        "status": "available",
        "previous_commit": previous,
        "current_commit": current,
        "changed_files_count": len(changed_files),
        "source": "local_fixture",
        "live_verified": False,
    }
