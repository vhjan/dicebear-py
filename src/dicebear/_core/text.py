"""Text and number helpers whose output must match every other DiceBear port.

DiceBear's reference implementation is JavaScript, so strings are compared and
hashed as UTF-16 code units and numbers follow JavaScript's rounding rules.
"""

from __future__ import annotations

import math
import unicodedata
from typing import Any
from urllib.parse import quote

_XML_ENTITIES = {"&": "&amp;", "'": "&apos;", '"': "&quot;", "<": "&lt;", ">": "&gt;"}
_XML_TABLE = str.maketrans(_XML_ENTITIES)
_APOSTROPHES = str.maketrans("", "", "`´'ʼ")


def utf16_units(value: str) -> bytes:
    """Big-endian UTF-16 code units; lone surrogates are kept as-is."""
    return value.encode("utf-16-be", "surrogatepass")


def utf16_length(value: str) -> int:
    return len(utf16_units(value)) // 2


def sort_key(value: Any) -> bytes:
    """Orders values like JavaScript's default string comparison (by UTF-16 code unit)."""
    return utf16_units(js_string(value))


def js_round(value: float) -> int:
    """``Math.round``: nearest integer, halves round towards positive infinity."""
    floor = math.floor(value)
    return floor + 1 if value - floor >= 0.5 else floor


def js_number(value: Any) -> Any:
    """Returns integral floats as ``int`` so JSON output matches JavaScript (``1`` not ``1.0``)."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def js_string(value: Any) -> str:
    """``String(value)`` for the strings, numbers and booleans DiceBear options can hold."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        value = js_number(value)
    return str(value)


def format_number(value: float) -> str:
    """Formats a number for SVG output, rounded to at most five decimals."""
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"

    scaled = js_round(float(value) * 100000)
    sign = "-" if scaled < 0 else ""
    integer, fraction = divmod(abs(scaled), 100000)
    digits = str(fraction).rjust(5, "0").rstrip("0")

    return f"{sign}{integer}.{digits}" if digits else f"{sign}{integer}"


def well_formed(value: str) -> str:
    """Joins surrogate pairs and replaces every lone surrogate with U+FFFD."""
    result: list[str] = []
    index = 0

    while index < len(value):
        char = value[index]
        code = ord(char)

        if 0xD800 <= code <= 0xDBFF and index + 1 < len(value) and 0xDC00 <= ord(value[index + 1]) <= 0xDFFF:
            result.append(chr(0x10000 + ((code - 0xD800) << 10) + (ord(value[index + 1]) - 0xDC00)))
            index += 2
            continue

        result.append("�" if 0xD800 <= code <= 0xDFFF else char)
        index += 1

    return "".join(result)


def xml_escape(value: str) -> str:
    return value.translate(_XML_TABLE)


def data_uri(svg: str) -> str:
    """``data:`` URI with the SVG encoded like JavaScript's ``encodeURIComponent``."""
    return "data:image/svg+xml;charset=utf-8," + quote(svg, safe="-_.!~*'()")


def _is_letter(char: str) -> bool:
    return unicodedata.category(char).startswith("L")


def _is_mark(char: str) -> bool:
    return unicodedata.category(char).startswith("M")


def _words(value: str) -> list[str]:
    """Runs of a letter followed by letters and combining marks."""
    words: list[str] = []
    current = ""

    for char in value:
        if current and (_is_letter(char) or _is_mark(char)):
            current += char
        elif _is_letter(char):
            current = char
        else:
            if current:
                words.append(current)
            current = ""

    if current:
        words.append(current)

    return words


def _leading_letters(word: str, count: int) -> str:
    """The first ``count`` letters of ``word``, each with the marks that follow it."""
    end = 0
    letters = 0

    while end < len(word):
        if _is_letter(word[end]):
            if letters == count:
                break
            letters += 1
        end += 1

    return word[:end]


def initials(seed: str, discard_at_symbol: bool = True) -> str:
    """One or two uppercase initials for ``seed``; an e-mail address counts as one word."""
    text = seed.split("@", 1)[0] if discard_at_symbol else seed
    words = _words(text.translate(_APOSTROPHES))

    if not words:
        return initials(seed, False) if discard_at_symbol else ""

    if len(words) == 1:
        return _leading_letters(words[0], 2).upper()

    return (_leading_letters(words[0], 1) + _leading_letters(words[-1], 1)).upper()
