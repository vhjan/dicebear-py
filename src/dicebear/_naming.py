"""Mapping between Python (snake_case) and DiceBear (camelCase) option names."""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterable

_UPPER = re.compile(r"[A-Z]")


def to_snake(key: str) -> str:
    """``translateX`` -> ``translate_x``; ``shape01Color`` -> ``shape01_color``."""
    return _UPPER.sub(lambda match: "_" + match[0].lower(), key)


def to_camel(key: str) -> str:
    """``translate_x`` -> ``translateX``; camelCase input is returned unchanged."""
    head, *rest = key.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in rest)


def suggest(name: str, choices: Iterable[str], limit: int = 3) -> list[str]:
    return difflib.get_close_matches(name, list(choices), n=limit, cutoff=0.6)


def did_you_mean(name: str, choices: Iterable[str]) -> str:
    matches = suggest(name, choices)
    return f" Did you mean {' or '.join(repr(match) for match in matches)}?" if matches else ""
