"""Hex color normalization and the WCAG contrast rules used to pick colors."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from ._srgb import SRGB_TO_LINEAR


def to_hex(value: str) -> str:
    """Lowercase ``#rrggbb`` or ``#rrggbbaa``; short forms are expanded."""
    digits = value.removeprefix("#").lower()

    if len(digits) in (3, 4):
        digits = "".join(char * 2 for char in digits)

    return "#" + digits


def to_rgb_hex(value: str) -> str:
    """Like :func:`to_hex`, without the alpha channel."""
    return to_hex(value)[:7]


def parse_hex(value: str) -> tuple[int, int, int]:
    digits = to_hex(value)[1:]
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def luminance(value: str) -> float:
    """WCAG 2.1 relative luminance."""
    red, green, blue = parse_hex(value)
    return 0.2126 * SRGB_TO_LINEAR[red] + 0.7152 * SRGB_TO_LINEAR[green] + 0.0722 * SRGB_TO_LINEAR[blue]


def contrast_ratio(first: float, second: float) -> float:
    """WCAG 2.1 contrast ratio between two relative luminances (1 to 21)."""
    return (max(first, second) + 0.05) / (min(first, second) + 0.05)


def sort_by_contrast(candidates: Iterable[str], reference: str) -> list[str]:
    """Candidates ordered from most to least contrast against ``reference`` (stable)."""
    reference_luminance = luminance(reference)
    return sorted(candidates, key=lambda color: -contrast_ratio(luminance(color), reference_luminance))


def filter_not_equal_to(candidates: Sequence[str], excluded: Iterable[str]) -> list[str]:
    """Candidates without the excluded colors, or all candidates if none would remain."""
    banned = {to_rgb_hex(color) for color in excluded}
    remaining = [color for color in candidates if to_rgb_hex(color) not in banned]
    return remaining or list(candidates)


def filter_min_contrast(candidates: Sequence[str], references: Sequence[tuple[str, float]]) -> list[str]:
    """Candidates reaching every ``(color, ratio)`` minimum, in their order.

    When none does, the candidates that come closest (by the reference they miss
    the most, relative to its minimum) are returned instead.
    """
    reference_luminances = [(luminance(color), ratio) for color, ratio in references]
    rated: list[tuple[str, bool, float]] = []

    for color in candidates:
        own = luminance(color)
        passes = True
        score = float("inf")

        for other, ratio in reference_luminances:
            contrast = contrast_ratio(own, other)
            passes = passes and contrast >= ratio
            score = min(score, contrast / ratio)

        rated.append((color, passes, score))

    passing = [color for color, passes, _ in rated if passes]
    if passing:
        return passing

    best = max((score for _, _, score in rated), default=0.0)
    best = max(best, 0.0)
    return [color for color, _, score in rated if score == best]
