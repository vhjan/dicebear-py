"""Keyed pseudorandom numbers: the same seed and key always give the same value.

Every draw hashes ``"{seed}:{key}"`` with FNV-1a (over UTF-16 code units) and
feeds the hash to Mulberry32, so draws never depend on the order they happen in.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from typing import TypeVar

from .text import js_round, js_string, sort_key

T = TypeVar("T")

_MASK = 0xFFFFFFFF


def fnv1a(value: str) -> int:
    """Unsigned 32-bit FNV-1a hash of the UTF-16 code units of ``value``."""
    units = value.encode("utf-16-le", "surrogatepass")
    result = 0x811C9DC5

    for index in range(0, len(units), 2):
        result ^= units[index] | (units[index + 1] << 8)
        result = (result * 0x01000193) & _MASK

    return result


def fnv1a_hex(value: str) -> str:
    return format(fnv1a(value), "08x")


class Mulberry32:
    """Tommy Ettinger's Mulberry32 generator on 32-bit unsigned state."""

    def __init__(self, seed: int) -> None:
        self.state = seed & _MASK

    def next(self) -> int:
        self.state = (self.state + 0x6D2B79F5) & _MASK
        z = self.state
        z = ((z ^ (z >> 15)) * (z | 1)) & _MASK
        z ^= (z + (((z ^ (z >> 7)) * (z | 61)) & _MASK)) & _MASK
        return (z ^ (z >> 14)) & _MASK

    def next_float(self) -> float:
        return self.next() / 4294967296


def _unique(items: Iterable[T]) -> list[T]:
    """Drops values whose string form was already seen, keeping the first."""
    seen: set[str] = set()
    result: list[T] = []

    for item in items:
        text = js_string(item)
        if text not in seen:
            seen.add(text)
            result.append(item)

    return result


class Prng:
    def __init__(self, seed: str) -> None:
        self._seed = seed

    def value(self, key: str) -> float:
        """A float in ``[0, 1)`` derived from the seed and ``key``."""
        return Mulberry32(fnv1a(f"{self._seed}:{key}")).next_float()

    def pick(self, key: str, items: Sequence[T]) -> T | None:
        if not items:
            return None
        if len(items) == 1:
            return items[0]

        candidates = sorted(_unique(items), key=sort_key)
        if len(candidates) == 1:
            return candidates[0]

        return candidates[int(self.value(key) * len(candidates))]

    def weighted_pick(self, key: str, weights: Mapping[str, float]) -> str | None:
        names = list(weights)
        if not names:
            return None
        if len(names) == 1:
            return names[0]

        names.sort(key=sort_key)
        total: float = 0
        for name in names:
            total += weights[name]

        if total == 0:
            return self.pick(key, names)

        threshold = self.value(key) * total
        cumulative: float = 0
        for name in names:
            cumulative += weights[name]
            if threshold < cumulative:
                return name

        return names[-1]

    def chance(self, key: str, likelihood: float = 50) -> bool:
        """``True`` with the given likelihood in percent."""
        return self.value(key) * 100 < likelihood

    def number(self, key: str, low: float, high: float, step: float | None = None) -> float:
        """A value in the range, rounded to four decimals; with ``step`` drawn from the grid."""
        low, high = min(low, high), max(low, high)

        if step is not None and step > 0:
            buckets = math.floor((high - low) / step) + 1
            result = low + math.floor(self.value(key) * buckets) * step
        else:
            result = low + self.value(key) * (high - low)

        return js_round(result * 10000) / 10000

    def integer(self, key: str, low: float, high: float) -> float:
        low, high = min(low, high), max(low, high)
        return math.floor(self.value(key) * (high - low + 1)) + low

    def shuffle(self, key: str, items: Sequence[T]) -> list[T]:
        """Fisher-Yates shuffle with one chained Mulberry32 state; duplicates are dropped."""
        if len(items) <= 1:
            return list(items)

        result = sorted(_unique(items), key=sort_key)
        generator = Mulberry32(fnv1a(f"{self._seed}:{key}"))

        for index in range(len(result) - 1, 0, -1):
            other = int(generator.next_float() * (index + 1))
            result[index], result[other] = result[other], result[index]

        return result
