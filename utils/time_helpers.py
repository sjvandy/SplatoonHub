"""
Date / time utility functions.
"""
from __future__ import annotations

import datetime
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")
PACIFIC = ZoneInfo("America/Los_Angeles")


def utc_now() -> datetime.datetime:
    """Return a timezone-aware UTC datetime."""
    return datetime.datetime.now(tz=UTC)


def to_utc(dt: datetime.datetime) -> datetime.datetime:
    """Ensure *dt* is UTC-aware. Naïve datetimes are assumed to be UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def discord_timestamp(dt: datetime.datetime, style: str = "F") -> str:
    """
    Convert a datetime to a Discord timestamp string.

    Styles:
        t  - Short time       (e.g. 9:41 AM)
        T  - Long time        (e.g. 9:41:30 AM)
        d  - Short date       (e.g. 04/20/2021)
        D  - Long date        (e.g. April 20, 2021)
        f  - Short date/time  (e.g. April 20, 2021 9:41 AM)
        F  - Long date/time   (e.g. Tuesday, April 20, 2021 9:41 AM)
        R  - Relative time    (e.g. 2 months ago)
    """
    ts = int(to_utc(dt).timestamp())
    return f"<t:{ts}:{style}>"


def format_rotation_time(start: datetime.datetime, end: datetime.datetime) -> str:
    """Human-friendly rotation window string using Discord timestamps."""
    return f"{discord_timestamp(start, 'R')} → {discord_timestamp(end, 't')}"


def parse_iso(value: str) -> datetime.datetime:
    """Parse an ISO-8601 string into a UTC-aware datetime."""
    dt = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return to_utc(dt)
