"""Парсинг аргументов команд."""

from __future__ import annotations

import re

_ID_RE = re.compile(r"^(?:id)?(\d+)$", re.IGNORECASE)
_LINK_RE = re.compile(r"(?:vk\.com/|vk\.ru/|\[)(?:id)?(\d+)")


def parse_user_id(raw: str) -> int | None:
    """Извлечь user_id из числа, id123 или ссылки vk.com/id123."""
    if not raw:
        return None
    raw = raw.strip()

    match = _ID_RE.match(raw)
    if match is not None:
        return int(match.group(1))

    match = _LINK_RE.search(raw)
    if match is not None:
        return int(match.group(1))

    return None