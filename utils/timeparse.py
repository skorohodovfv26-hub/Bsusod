"""Парсер времени для мутов: 10s / 10m / 10h / 10d."""

from __future__ import annotations

import re
from datetime import timedelta

_PATTERN = re.compile(r"^(\d+)\s*([smhd])$", re.IGNORECASE)

_UNITS = {
    "s": "seconds",
    "m": "minutes",
    "h": "hours",
    "d": "days",
}


def parse_duration(text: str) -> timedelta | None:
    """Распарсить строку вида 10s/10m/10h/10d в timedelta.

    Возвращает None при неверном формате или нулевой длительности.
    """
    if not text:
        return None

    match = _PATTERN.match(text.strip())
    if match is None:
        return None

    value = int(match.group(1))
    unit = match.group(2).lower()
    if value <= 0:
        return None

    return timedelta(**{_UNITS[unit]: value})