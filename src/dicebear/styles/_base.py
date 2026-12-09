"""Base classes of the typed styles and of :class:`CustomStyle`."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping, Sequence
from dataclasses import fields
from pathlib import Path
from typing import Any, ClassVar, TypeVar, Union

from .._naming import suggest, to_camel, to_snake
from ..definition import StyleDefinition, StyleMeta
from ..errors import UnknownStyleError
from ..options import GLOBAL_KEYS, Animation, ColorOption, check, describe_fields, flatten, group

__all__ = ["Style", "CustomStyle", "VariantOption", "ColorOption", "AnimationOption", "lookup"]

V = TypeVar("V", bound=str)

VariantOption = Union[V, Sequence[V], Mapping[V, float]]
"""A variant name, several names (the seed picks one), or names with weights."""

AnimationOption = Union[bool, Animation]
"""``True``/``False`` to switch one named animation on or off, or :class:`Animation` for more."""

S = TypeVar("S", bound="Style")


def style_keys(definition: StyleDefinition) -> dict[str, dict[str, Any]]:
    """The style-specific part of a style's option descriptor (global options excluded)."""
    descriptor = definition.describe()
    return {key: field for key, field in descriptor.items() if key not in GLOBAL_KEYS and key != "seed"}


def describe_style(definition: StyleDefinition) -> dict[str, Any]:
    """A JSON-serializable overview of a style, for building UIs or picking options at runtime."""
    model = definition.model
    keys = style_keys(definition)
    return {
        "name": definition.name,
        "meta": vars(definition.meta).copy(),
        "components": {
            name: {"variants": keys[f"{name}Variant"]["values"], "probability": component.probability}
            for name, component in model.components.items()
            if component.extends is None
        },
        "colors": {
            name: {"values": list(group.values), **({"contrast_to": group.contrast_to} if group.contrast_to else {})}
            for name, group in model.colors.items()
        },
        "animations": list(model.animation_names),
        "tags": list(model.tags),
        "options": describe_fields(keys, keys),
    }


def _owner(definition: StyleDefinition) -> str:
    return f"style {definition.name!r}"


class Style:
    """Base class of the generated, typed style classes (``styles.Adventurer`` and friends).

    Instances are immutable dataclasses: use :func:`dataclasses.replace` to derive
    a changed copy. Every field is validated when the instance is created.
    """

    name: ClassVar[str]
    """The style's name, e.g. ``"pixel-art"``."""
    _keys: ClassVar[dict[str, str]]
    _definition_file: ClassVar[str | None] = None

    def __post_init__(self) -> None:
        definition = type(self).definition()
        check(self.to_dict(), style_keys(definition), _owner(definition))

    @classmethod
    def definition(cls) -> StyleDefinition:
        """The style definition this class renders."""
        cached: StyleDefinition | None = cls.__dict__.get("_loaded_definition")
        if cached is None:
            if cls._definition_file is None:
                cached = StyleDefinition.builtin(cls.name)
            else:
                module_file = getattr(sys.modules[cls.__module__], "__file__", None) or "."
                cached = StyleDefinition.from_file(Path(module_file).parent / cls._definition_file, cls.name)
            setattr(cls, "_loaded_definition", cached)
        return cached

    @classmethod
    def meta(cls) -> StyleMeta:
        return cls.definition().meta

    @classmethod
    def describe(cls) -> dict[str, Any]:
        """Components, variants, color palettes, animations and every option of this style."""
        return describe_style(cls.definition())

    @classmethod
    def from_dict(cls: type[S], data: Mapping[str, Any]) -> S:
        """Builds the style from snake_case or DiceBear (camelCase) option names, e.g. parsed JSON."""
        definition = cls.definition()
        model = definition.model
        grouped = group(data, model.colors, model.animation_names)
        check(flatten(grouped), style_keys(definition), _owner(definition))
        known = {key: field for field, key in cls._keys.items()}
        return cls(**{known[key]: value for key, value in grouped.items()})

    def to_dict(self) -> dict[str, Any]:
        """The set options with DiceBear's (camelCase) names."""
        return flatten({self._keys[name]: value for name, value in self._set_fields()})

    def _set_fields(self) -> list[tuple[str, Any]]:
        return [
            (field.name, getattr(self, field.name))
            for field in fields(self)  # type: ignore[arg-type]
            if getattr(self, field.name) is not None
        ]

    def __repr__(self) -> str:
        return f"{type(self).__name__}({', '.join(f'{name}={value!r}' for name, value in self._set_fields())})"


class CustomStyle:
    """Any style definition (yours or a built-in one) with options given by name.

    >>> CustomStyle(StyleDefinition.from_file("my-style.json"), hair_variant="long01", skin_color="#ffcc00")

    Option names may be snake_case or DiceBear's camelCase and are checked
    against the definition, exactly like the typed style classes.
    """

    def __init__(
        self, definition: StyleDefinition | Mapping[str, Any] | str | os.PathLike[str], /, **options: Any
    ) -> None:
        if isinstance(definition, StyleDefinition):
            self._definition = definition
        elif isinstance(definition, Mapping):
            self._definition = StyleDefinition.from_dict(definition)
        else:
            self._definition = StyleDefinition.from_file(definition)

        raw = flatten({to_camel(key): value for key, value in options.items()})
        check(raw, style_keys(self._definition), _owner(self._definition))
        self._options = raw

    @property
    def name(self) -> str:
        return self._definition.name

    def definition(self) -> StyleDefinition:
        return self._definition

    def meta(self) -> StyleMeta:
        return self._definition.meta

    def describe(self) -> dict[str, Any]:
        return describe_style(self._definition)

    def to_dict(self) -> dict[str, Any]:
        return dict(self._options)

    @classmethod
    def from_dict(cls, definition: StyleDefinition, data: Mapping[str, Any]) -> CustomStyle:
        return cls(definition, **{to_camel(key): value for key, value in data.items()})

    def __repr__(self) -> str:
        options = ", ".join(f"{to_snake(key)}={value!r}" for key, value in self._options.items())
        return f"CustomStyle({self._definition!r}{', ' if options else ''}{options})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CustomStyle):
            return NotImplemented
        return self._definition is other._definition and self._options == other._options

    def __hash__(self) -> int:
        return hash((id(self._definition), repr(sorted(self._options.items()))))


def _normalize(name: str) -> str:
    return name.lower().replace("-", "").replace("_", "")


def lookup(classes: Sequence[type[Style]], name: str) -> type[Style]:
    """Finds a style class by ``"pixel-art"``, ``"pixel_art"`` or ``"PixelArt"``."""
    if not isinstance(name, str):
        raise UnknownStyleError(repr(name))
    wanted = _normalize(name)
    for cls in classes:
        if _normalize(cls.name) == wanted:
            return cls
    raise UnknownStyleError(name, suggest(name.lower().replace("_", "-"), [cls.name for cls in classes]))
