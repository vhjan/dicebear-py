"""Turns options plus a style into concrete picks (variants, colors, transforms...).

Each value is drawn lazily and memoized under its option name. The memo doubles
as the "resolved options" snapshot, so its key order is the order in which the
renderer asked for the values, which every DiceBear port reproduces.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, TypeVar

from ..errors import CircularColorReferenceError
from . import color
from .model import Component, Range, StyleModel, Variant
from .prng import Prng
from .text import js_number, well_formed

T = TypeVar("T")


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return list(value) if isinstance(value, list) else [value]


def _as_range(value: Any) -> Range | None:
    """A bare number is a fixed value, a list spans its smallest to its largest entry."""
    if value is None:
        return None
    if isinstance(value, list):
        return Range(min(value), max(value)) if value else None
    return Range(value, value)


class _TagFilter:
    def __init__(self, tokens: Iterable[str]) -> None:
        self.allows: dict[str, list[str]] = {}
        self.bares: list[str] = []
        self.disallows: list[tuple[str, str | None]] = []
        self.bare_disallows: set[str] = set()

        for token in tokens:
            negated = token.startswith("!")
            body = token[1:] if negated else token
            category, _, value = body.partition(":")
            tag_value = value if ":" in body else None

            if negated:
                self.disallows.append((category, tag_value))
                if tag_value is None:
                    self.bare_disallows.add(category)
            elif tag_value is not None:
                self.allows.setdefault(category, []).append(tag_value)
            elif category not in self.bares:
                self.bares.append(category)

    def names(self, variants: Mapping[str, Variant]) -> list[str]:
        """Variant names passing the filter, in definition order.

        Within a category named by ``cat:value`` allows a variant needs one of the
        values or no tag of that category; a bare ``cat`` requires the category
        (only where some variant uses it); ``!`` tokens drop matching variants.
        """
        required = [
            category
            for category in self.bares
            if category not in self.bare_disallows and any(v.has_tag(category) for v in variants.values())
        ]

        names = []
        for name, variant in variants.items():
            allowed = all(
                not variant.has_tag(category) or any(variant.has_tag(category, value) for value in values)
                for category, values in self.allows.items()
            ) and all(variant.has_tag(category) for category in required)
            disallowed = any(variant.has_tag(category, value) for category, value in self.disallows)

            if allowed and not disallowed:
                names.append(name)

        return names


class Resolver:
    def __init__(self, style: StyleModel, options: Mapping[str, Any]) -> None:
        self._style = style
        self._options = options
        self._result: dict[str, Any] = {}
        self._color_stack: list[str] = []
        self._hide_stack: list[str] = []
        self._tag_filter: _TagFilter | None = None
        self.seed = well_formed(options["seed"]) if isinstance(options.get("seed"), str) else ""
        self._prng = Prng(self.seed)

    # -- memo --------------------------------------------------------------------------------------

    def _memo(self, key: str, compute: Callable[[], T]) -> T:
        if key in self._result:
            value: T = self._result[key]
            return value
        value = compute()
        self._result[key] = value
        return value

    def _memo_number(self, key: str, value_range: Range | None, fallback: float) -> float:
        def compute() -> float:
            if value_range is None:
                return fallback
            return self._prng.number(key, value_range.low, value_range.high, value_range.step)

        return self._memo(key, compute)

    def _option(self, key: str) -> Any:
        return self._options.get(key)

    def resolved(self) -> dict[str, Any]:
        """Every value picked so far, without the seed and without unset values."""

        def plain(value: Any) -> Any:
            if isinstance(value, list):
                return [plain(item) for item in value]
            return js_number(value)

        return {key: plain(value) for key, value in self._result.items() if value is not None}

    # -- global options ----------------------------------------------------------------------------

    def size(self) -> float | None:
        size: float | None = self._memo("size", lambda: self._option("size"))
        return size

    def id_randomization(self) -> bool:
        return self._memo("idRandomization", lambda: bool(self._option("idRandomization")))

    def title(self) -> str | None:
        def compute() -> str | None:
            title = self._option("title")
            return well_formed(title) if isinstance(title, str) else title

        return self._memo("title", compute)

    def flip(self) -> str:
        return self._memo("flip", lambda: self._prng.pick("flip", _as_list(self._option("flip"))) or "none")

    def font_family(self) -> str:
        return self._memo(
            "fontFamily", lambda: self._prng.pick("fontFamily", _as_list(self._option("fontFamily"))) or "system-ui"
        )

    def font_weight(self) -> float:
        def compute() -> float:
            picked = self._prng.pick("fontWeight", _as_list(self._option("fontWeight")))
            return 400 if picked is None else picked

        return self._memo("fontWeight", compute)

    def scale(self) -> float:
        return self._memo_number("scale", _as_range(self._option("scale")), 1)

    def border_radius(self) -> float:
        return self._memo_number("borderRadius", _as_range(self._option("borderRadius")), 0)

    def rotate(self) -> float:
        return self._memo_number("rotate", _as_range(self._option("rotate")), 0)

    def translate_x(self) -> float:
        return self._memo_number("translateX", _as_range(self._option("translateX")), 0)

    def translate_y(self) -> float:
        return self._memo_number("translateY", _as_range(self._option("translateY")), 0)

    # -- animation ---------------------------------------------------------------------------------

    def animation(self) -> bool:
        """The global switch; never seed dependent."""
        return self._memo("animation", lambda: bool(self._option("animation")))

    def animation_plays(self, name: str | None) -> bool:
        """A named timeline follows its own switch when set, every other one the global switch."""
        value = None if name is None else self._option(f"{name}Animation")
        if name is None or value is None:
            return self.animation()
        return self._memo(f"{name}Animation", lambda: bool(value))

    def animation_speed(self, name: str | None = None) -> float:
        value_range = None if name is None else _as_range(self._option(f"{name}AnimationSpeed"))
        if name is None or value_range is None:
            return self._memo_number("animationSpeed", _as_range(self._option("animationSpeed")), 1)
        return self._memo_number(f"{name}AnimationSpeed", value_range, 1)

    def animation_delay(self, name: str | None = None) -> float:
        value_range = None if name is None else _as_range(self._option(f"{name}AnimationDelay"))
        if name is None or value_range is None:
            return self._memo_number("animationDelay", _as_range(self._option("animationDelay")), 0)
        return self._memo_number(f"{name}AnimationDelay", value_range, 0)

    def animation_respect_reduced_motion(self) -> bool:
        def compute() -> bool:
            value = self._option("animationRespectReducedMotion")
            return True if value is None else bool(value)

        return self._memo("animationRespectReducedMotion", compute)

    # -- components --------------------------------------------------------------------------------

    def variant(self, name: str) -> str | None:
        def compute() -> str | None:
            component = self._style.components.get(name)
            if component is None or self._is_hidden(name) or not self._is_visible(name, component):
                return None
            return self._prng.weighted_pick(f"{name}Variant", self._variant_weights(component))

        return self._memo(f"{name}Variant", compute)

    def component_transform(self, component: Component) -> tuple[float, float, float, float]:
        """``(rotate, translate_x, translate_y, scale)`` of one component."""
        name = component.name
        return (
            self._memo_number(f"{name}Rotate", component.rotate, 0),
            self._memo_number(f"{name}TranslateX", component.translate_x, 0),
            self._memo_number(f"{name}TranslateY", component.translate_y, 0),
            self._memo_number(f"{name}Scale", component.scale, 1),
        )

    def _is_hidden(self, name: str) -> bool:
        """Whether the picked variant of another component hides this one (no chains, so one step)."""
        if name in self._hide_stack:
            return False

        self._hide_stack.append(name)
        try:
            for hider in self._style.hiders_of(name):
                picked = self.variant(hider.component)
                if picked is not None and picked in hider.variants:
                    return True
            return False
        finally:
            self._hide_stack.pop()

    def _is_visible(self, name: str, component: Component) -> bool:
        probability = self._option(f"{component.source_name}Probability")
        return self._prng.chance(f"{name}Probability", component.probability if probability is None else probability)

    def _variant_weights(self, component: Component) -> dict[str, float]:
        """The pool a variant is drawn from: the ``…Variant`` option, else the tags filter, else everything."""
        named = self._named_variants(component.source_name)

        if named is not None:
            names: Iterable[str] = named
        elif self._option("tags") is not None and _as_list(self._option("tags")):
            names = self._tags().names(component.variants)
        else:
            names = component.variants

        return {
            name: (named[name] if named is not None else component.variants[name].weight)
            for name in names
            if name in component.variants
        }

    def _named_variants(self, source_name: str) -> dict[str, float] | None:
        raw = self._option(f"{source_name}Variant")
        if raw is None:
            return None
        if isinstance(raw, str):
            return {raw: 1}
        if isinstance(raw, list):
            return {name: 1 for name in raw}
        return dict(raw)

    def _tags(self) -> _TagFilter:
        if self._tag_filter is None:
            self._tag_filter = _TagFilter(_as_list(self._option("tags")))
        return self._tag_filter

    # -- colors ------------------------------------------------------------------------------------

    def color(self, name: str) -> list[str]:
        return self._memo(f"{name}Color", lambda: self._resolve_color(name))

    def color_fill(self, name: str) -> str:
        return self._memo(
            f"{name}ColorFill",
            lambda: self._prng.pick(f"{name}ColorFill", _as_list(self._option(f"{name}ColorFill"))) or "solid",
        )

    def color_angle(self, name: str) -> float:
        return self._memo_number(f"{name}ColorAngle", _as_range(self._option(f"{name}ColorAngle")), 0)

    def _color_order_fixed(self, name: str) -> bool:
        return bool(self._option(f"{name}ColorOrder") == "fixed")

    def _resolve_color(self, name: str) -> list[str]:
        user = self._option(f"{name}Color")
        group = self._style.colors.get(name)
        source = _as_list(user) if user is not None else (group.values if group else [])

        candidates = [color.to_hex(value) for value in source]
        fixed = self._color_order_fixed(name)
        fill = self.color_fill(name)
        stops = 1 if fill == "solid" else self._fill_stops(name, len(candidates) if fixed else 2)

        if group is None:
            return self._order(name, candidates, fixed)[:stops]

        if name in self._color_stack:
            raise CircularColorReferenceError([*self._color_stack, name])

        self._color_stack.append(name)
        try:
            if group.contrast_to and not fixed:
                reference = self.color(group.contrast_to)
                if reference:
                    candidates = color.sort_by_contrast(candidates, reference[0])

            if group.not_equal_to:
                excluded = [value for other in group.not_equal_to for value in self.color(other)]
                candidates = color.filter_not_equal_to(candidates, excluded)

            ordered = candidates if group.contrast_to else self._order(name, candidates, fixed)
            references = [
                (value, group.min_contrast[other])
                for other in sorted(group.min_contrast)
                for value in self.color(other)
            ]
            return color.filter_min_contrast(ordered, references)[:stops]
        finally:
            self._color_stack.pop()

    def _order(self, name: str, candidates: list[str], fixed: bool) -> list[str]:
        return candidates if fixed else self._prng.shuffle(f"{name}Color", candidates)

    def _fill_stops(self, name: str, fallback: int) -> int:
        value_range = _as_range(self._option(f"{name}ColorFillStops"))
        if value_range is None:
            return fallback
        return int(self._prng.integer(f"{name}ColorFillStops", value_range.low, value_range.high))
