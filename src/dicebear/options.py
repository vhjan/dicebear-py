"""Global avatar options and the value types shared by every style."""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from functools import lru_cache
from typing import Any, ClassVar, Literal, Union

from ._core.descriptor import describe as describe_model
from ._core.model import StyleModel
from ._core.validate import validate_options
from ._naming import did_you_mean, suggest, to_camel, to_snake
from .errors import ErrorDetail, OptionsValidationError

__all__ = ["Options", "Color", "Animation", "ColorOption", "NumberRange", "Flip", "ColorFill", "ColorOrder"]

Flip = Literal["none", "horizontal", "vertical", "both"]
ColorFill = Literal["solid", "linear", "radial"]
ColorOrder = Literal["random", "fixed"]
NumberRange = Union[float, tuple[float, float], Sequence[float]]
"""A fixed number, or ``(low, high)`` to let the seed pick a value in between."""

_COLOR_PARTS = {"Fill": "fill", "FillStops": "stops", "Angle": "angle", "Order": "order"}
_ANIMATION_PARTS = {"Speed": "speed", "Delay": "delay"}


def _plain(value: Any) -> Any:
    """Tuples and other sequences become lists, mappings dicts; strings stay strings."""
    if isinstance(value, Mapping):
        return {key: _plain(inner) for key, inner in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(inner) for inner in value]
    return value


@dataclass(frozen=True, init=False)
class Color:
    """One or more hex colors plus how they are used.

    >>> Color("#ff0000", "00ff00", fill="linear", angle=45)

    ``fill`` draws a solid color or a gradient (``"linear"``/``"radial"``, the seed
    picks when you give a list), ``stops`` is the number of gradient colors,
    ``angle`` rotates gradients and ``order="fixed"`` uses the colors in the
    given order instead of letting the seed shuffle them.
    """

    values: tuple[str, ...]
    fill: ColorFill | Sequence[ColorFill] | None
    stops: int | tuple[int, int] | None
    angle: NumberRange | None
    order: ColorOrder | None

    def __init__(
        self,
        *values: str,
        fill: ColorFill | Sequence[ColorFill] | None = None,
        stops: int | tuple[int, int] | None = None,
        angle: NumberRange | None = None,
        order: ColorOrder | None = None,
    ) -> None:
        object.__setattr__(self, "values", tuple(values))
        object.__setattr__(self, "fill", fill)
        object.__setattr__(self, "stops", stops)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "order", order)

    def options(self, prefix: str) -> dict[str, Any]:
        """The upstream option keys for color group ``prefix``, e.g. ``hairColor``, ``hairColorFill``."""
        result: dict[str, Any] = {}
        if self.values:
            result[f"{prefix}Color"] = list(self.values)
        for suffix, attribute in _COLOR_PARTS.items():
            value = getattr(self, attribute)
            if value is not None:
                result[f"{prefix}Color{suffix}"] = _plain(value)
        return result


@dataclass(frozen=True)
class Animation:
    """Settings of one named animation: ``enabled=None`` follows the global ``animation`` switch."""

    enabled: bool | None = True
    speed: NumberRange | None = None
    delay: NumberRange | None = None

    def options(self, prefix: str) -> dict[str, Any]:
        result: dict[str, Any] = {}
        if self.enabled is not None:
            result[f"{prefix}Animation"] = self.enabled
        for suffix, attribute in _ANIMATION_PARTS.items():
            value = getattr(self, attribute)
            if value is not None:
                result[f"{prefix}Animation{suffix}"] = _plain(value)
        return result


ColorOption = Union[str, Sequence[str], Color]
"""A hex color, a list of colors (the seed picks), or a :class:`Color`."""


def expand(key: str, value: Any) -> dict[str, Any]:
    """Upstream option(s) for one camelCase key; :class:`Color` and :class:`Animation` fan out."""
    if isinstance(value, Color) and key.endswith("Color"):
        return value.options(key[: -len("Color")])
    if isinstance(value, Animation) and key.endswith("Animation"):
        return value.options(key[: -len("Animation")])
    return {key: _plain(value)}


def flatten(options: Mapping[str, Any]) -> dict[str, Any]:
    """camelCase options with ``None`` dropped and :class:`Color`/:class:`Animation` fanned out."""
    result: dict[str, Any] = {}
    for key, value in options.items():
        if value is not None:
            result.update(expand(key, value))
    return result


def group(data: Mapping[str, Any], colors: Iterable[str], animations: Iterable[str]) -> dict[str, Any]:
    """Folds flat upstream keys (``hairColorFill``, ``blinkAnimationSpeed``...) into Color/Animation values.

    Keys may be camelCase or snake_case; the result uses camelCase keys.
    """
    camel = {to_camel(key): value for key, value in data.items()}
    result: dict[str, Any] = {}
    parts: dict[str, dict[str, Any]] = {}

    for prefix in colors:
        found = {
            attribute: camel.pop(f"{prefix}Color{suffix}")
            for suffix, attribute in _COLOR_PARTS.items()
            if f"{prefix}Color{suffix}" in camel
        }
        if found:
            parts[f"{prefix}Color"] = found

    for prefix in animations:
        found = {
            attribute: camel.pop(f"{prefix}Animation{suffix}")
            for suffix, attribute in _ANIMATION_PARTS.items()
            if f"{prefix}Animation{suffix}" in camel
        }
        if found:
            parts[f"{prefix}Animation"] = found

    for key, value in camel.items():
        result[key] = value

    for key, found in parts.items():
        base = result.pop(key, None)
        if key.endswith("Color"):
            values = [] if base is None else ([base] if isinstance(base, str) else list(base))
            result[key] = Color(*values, **found)
        else:
            result[key] = Animation(enabled=None if base is None else base, **found)

    return result


def check(raw: Mapping[str, Any], allowed: Mapping[str, Mapping[str, Any]], owner: str) -> None:
    """Validates upstream-keyed options against the schema and the option descriptor ``allowed``.

    Every problem is collected; paths use the Python (snake_case) option names.
    """
    issues: list[ErrorDetail] = []
    unknown: set[str] = set()

    for key, value in raw.items():
        field = allowed.get(key)
        path = "/" + to_snake(key)
        if field is None:
            unknown.add(path)
            hint = did_you_mean(to_snake(key), [to_snake(name) for name in allowed])
            issues.append(ErrorDetail(path, f"is not an option of {owner}.{hint}"))
            continue
        if key.endswith("Variant") and field.get("type") == "enum":
            issues.extend(_check_variants(path, value, field["values"]))

    try:
        validate_options(raw)
    except OptionsValidationError as error:
        for detail in map(snake_path, error.errors):
            if "/" + detail.path[1:].split("/", 1)[0] not in unknown:
                issues.append(detail)

    if issues:
        raise OptionsValidationError(sorted(issues, key=lambda detail: detail.path))


def _check_variants(path: str, value: Any, known: list[str]) -> Iterable[ErrorDetail]:
    if isinstance(value, str):
        names = [value]
    elif isinstance(value, Mapping):
        names = list(value)
    elif isinstance(value, (list, tuple)):
        names = list(value)
    else:
        return
    for name in names:
        if isinstance(name, str) and name not in known:
            matches = suggest(name, known)
            hint = (
                f" Did you mean {' or '.join(repr(m) for m in matches)}?"
                if matches
                else f" Choose from {', '.join(known[:12])}{', ...' if len(known) > 12 else ''}."
            )
            yield ErrorDetail(path, f"{name!r} is not a known variant.{hint}")


def snake_path(detail: ErrorDetail) -> ErrorDetail:
    """The same error with the option name in its path in snake_case (``/hairColor/0`` -> ``/hair_color/0``)."""
    if not detail.path:
        return detail
    head, _, rest = detail.path[1:].partition("/")
    return ErrorDetail("/" + to_snake(head) + ("/" + rest if rest else ""), detail.message)


def describe_fields(descriptor: Mapping[str, Mapping[str, Any]], keys: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Descriptor entries keyed by Python name, each with its upstream ``key``."""
    return {to_snake(key): {"key": key, **copy.deepcopy(dict(descriptor[key]))} for key in keys}


@lru_cache(maxsize=1)
def _global_descriptor() -> dict[str, dict[str, Any]]:
    descriptor = describe_model(StyleModel({"canvas": {"width": 1, "height": 1, "elements": []}}))
    descriptor["tags"] = {"type": "enum", "values": [], "list": True, "open": True}
    descriptor["animation"] = {"type": "boolean"}
    descriptor["animationSpeed"] = {"type": "range", "min": 0.1, "max": 10}
    descriptor["animationDelay"] = {"type": "range", "min": -3600, "max": 3600}
    descriptor["animationRespectReducedMotion"] = {"type": "boolean"}
    descriptor.pop("seed")
    return descriptor


GLOBAL_KEYS: frozenset[str] = frozenset(_global_descriptor())
"""Upstream keys owned by :class:`Options` rather than by a style."""


@dataclass(frozen=True, kw_only=True, repr=False)
class Options:
    """Options every style understands. All are optional; ranges let the seed pick a value.

    >>> Options(size=128, background_color=["b6e3f4", "c0aede"], border_radius=50, rotate=(0, 20))
    """

    size: int | None = None
    """Width and height in pixels (1 to 4096). Without it the SVG scales to its container."""
    title: str | None = None
    """Accessible name; without it the SVG is ``aria-hidden``."""
    flip: Flip | Sequence[Flip] | None = None
    rotate: NumberRange | None = None
    scale: NumberRange | None = None
    translate_x: NumberRange | None = None
    translate_y: NumberRange | None = None
    border_radius: NumberRange | None = None
    """Rounded corners in percent (0 to 50; 50 makes a circle)."""
    background_color: ColorOption | None = None
    """Background color(s); ``[]`` gives a transparent background."""
    font_family: str | Sequence[str] | None = None
    font_weight: int | Sequence[int] | None = None
    tags: str | Sequence[str] | None = None
    """Variant filter such as ``"hairLength:long"`` or ``"!facialHair"``."""
    id_randomization: bool | None = None
    """Random id suffixes, for showing the same avatar several times on one page."""
    animation: bool | None = None
    animation_speed: NumberRange | None = None
    animation_delay: NumberRange | None = None
    animation_respect_reduced_motion: bool | None = None

    _owner: ClassVar[str] = "Options"

    def __post_init__(self) -> None:
        check(self.to_dict(), _global_descriptor(), self._owner)

    def to_dict(self) -> dict[str, Any]:
        """The set options with DiceBear's (camelCase) names."""
        return flatten({to_camel(name): value for name, value in self._set_fields()})

    def _set_fields(self) -> list[tuple[str, Any]]:
        return [
            (field.name, getattr(self, field.name)) for field in fields(self) if getattr(self, field.name) is not None
        ]

    def __repr__(self) -> str:
        return f"Options({', '.join(f'{name}={value!r}' for name, value in self._set_fields())})"

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Options:
        """Builds options from snake_case or DiceBear (camelCase) keys, e.g. parsed JSON or form data."""
        grouped = group(data, ["background"], [])
        check(flatten(grouped), _global_descriptor(), cls._owner)
        return cls(**{to_snake(key): value for key, value in grouped.items()})

    @classmethod
    def describe(cls) -> dict[str, dict[str, Any]]:
        """Every global option (also the flat ``background_color_*`` ones) with type, range and DiceBear key."""
        descriptor = _global_descriptor()
        return describe_fields(descriptor, descriptor)
