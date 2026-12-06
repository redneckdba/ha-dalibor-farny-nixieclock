"""Night-mode schedule (parameter ``nmstr``).

The clock stores which hours use the night brightness as 42 letters A-P:
21 bytes, two letters per byte (high nibble first, A = 0 ... P = 15),
3 bytes per day, Sunday first. Within a day hour 0 is the top bit of the
first byte. A set bit means night brightness during that hour.

Same encoding as the clock's own settings page.
"""
from __future__ import annotations

from collections.abc import Mapping
import json
from typing import Any

# Day order inside nmstr (index 0 = Sunday, like "wd" in /v1/info minus 1)
DAYS = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
LENGTH = 42

type Schedule = list[list[bool]]  # [day][hour], day 0 = Sunday


def decode(value: str) -> Schedule:
    """Decode nmstr into 7 x 24 booleans (True = night)."""
    if len(value) != LENGTH or any(not "A" <= char <= "P" for char in value):
        raise ValueError(f"Invalid night schedule: {value!r}")
    schedule: Schedule = []
    for day in range(7):
        hours: list[bool] = []
        for part in range(3):
            index = 2 * (day * 3 + part)
            byte = ((ord(value[index]) - 65) << 4) | (ord(value[index + 1]) - 65)
            hours.extend(bool(byte & (0x80 >> bit)) for bit in range(8))
        schedule.append(hours)
    return schedule


def encode(schedule: Schedule) -> str:
    """Encode 7 x 24 booleans into nmstr."""
    letters: list[str] = []
    for day in range(7):
        for part in range(3):
            byte = 0
            for bit in range(8):
                if schedule[day][part * 8 + bit]:
                    byte |= 0x80 >> bit
            letters.append(chr(65 + (byte >> 4)) + chr(65 + (byte & 15)))
    return "".join(letters)


def hours_between(start: int, end: int) -> list[bool]:
    """Night hours from start up to (not including) end, wrapping at midnight.

    end 0 means midnight; start == end means the whole day.
    """
    if start == end:
        return [True] * 24
    if start < end:
        return [start <= hour < end for hour in range(24)]
    return [hour >= start or hour < end for hour in range(24)]


def ranges(hours: list[bool]) -> str:
    """Readable night hours of one day, e.g. "00:00-07:00, 22:00-24:00"."""
    parts: list[str] = []
    hour = 0
    while hour < 24:
        if hours[hour]:
            start = hour
            while hour < 24 and hours[hour]:
                hour += 1
            parts.append(f"{start:02d}:00-{hour:02d}:00")
        else:
            hour += 1
    return ", ".join(parts) if parts else "-"


def to_json(schedule: Schedule) -> dict[str, list[int]]:
    """Schedule as {"1": [24 x 0/1], ..., "7": [...]}, 1 = Sunday."""
    return {str(day + 1): [int(h) for h in hours] for day, hours in enumerate(schedule)}


def from_json(data: Any) -> Schedule:
    """Parse {"1": [24 x 0/1], ..., "7": [...]} (1 = Sunday), dict or JSON string."""
    if isinstance(data, str):
        data = json.loads(data)
    if not isinstance(data, Mapping):
        raise ValueError("Schedule must be an object with the keys 1-7")
    days = {str(key): value for key, value in data.items()}
    schedule: Schedule = []
    for day in range(1, 8):
        hours = days.get(str(day))
        if not isinstance(hours, list) or len(hours) != 24:
            raise ValueError(f"Day {day} must be a list of 24 values (0 or 1)")
        if any(hour not in (0, 1) for hour in hours):
            raise ValueError(f"Day {day} may only contain 0 or 1")
        schedule.append([bool(hour) for hour in hours])
    if set(days) - {str(day) for day in range(1, 8)}:
        raise ValueError("Only the keys 1-7 are allowed (1 = Sunday)")
    return schedule
