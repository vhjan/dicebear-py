"""Read-only view over a (validated) style definition."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any

from .text import sort_key

Element = dict[str, Any]


@dataclass(frozen=True)
class Range:
    low: float
    high: float
    step: float | None = None

    @classmethod
    def from_definition(cls, data: dict[str, Any] | None) -> Range | None:
        if data is None:
            return None
        return cls(data["min"], data["max"], data.get("step"))


@dataclass(frozen=True)
class Variant:
    elements: list[Element]
    weight: float = 1
    tags: tuple[str, ...] = ()
    hides: tuple[str, ...] = ()

    def has_tag(self, category: str, value: str | None = None) -> bool:
        """Matches a whole category (``category`` or ``category:*``) or one exact ``category:value`` tag."""
        if value is None:
            return any(tag == category or tag.startswith(category + ":") for tag in self.tags)
        return f"{category}:{value}" in self.tags


@dataclass(frozen=True)
class Component:
    name: str
    width: float
    height: float
    variants: dict[str, Variant]
    extends: str | None = None
    probability: float = 100
    rotate: Range | None = None
    scale: Range | None = None
    translate_x: Range | None = None
    translate_y: Range | None = None

    @property
    def source_name(self) -> str:
        """The option prefix: the extended component for an alias, else the own name."""
        return self.extends or self.name


@dataclass(frozen=True)
class ColorGroup:
    values: list[str]
    not_equal_to: list[str] = field(default_factory=list)
    contrast_to: str | None = None
    min_contrast: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Hider:
    component: str
    variants: frozenset[str]


def _variant(data: dict[str, Any]) -> Variant:
    return Variant(
        elements=data["elements"],
        weight=data.get("weight", 1),
        tags=tuple(data.get("tags", ())),
        hides=tuple(data.get("hides", ())),
    )


class StyleModel:
    """Lazily decomposed style definition, as the resolver and renderer read it."""

    def __init__(self, definition: dict[str, Any]) -> None:
        self.definition = definition

    @property
    def width(self) -> float:
        width: float = self.definition["canvas"]["width"]
        return width

    @property
    def height(self) -> float:
        height: float = self.definition["canvas"]["height"]
        return height

    @property
    def elements(self) -> list[Element]:
        elements: list[Element] = self.definition["canvas"]["elements"]
        return elements

    @property
    def attributes(self) -> dict[str, Any]:
        attributes: dict[str, Any] = self.definition.get("attributes", {})
        return attributes

    def meta(self, section: str, key: str) -> str | None:
        """A ``meta`` value such as ``meta("source", "name")``."""
        value: str | None = self.definition.get("meta", {}).get(section, {}).get(key)
        return value

    @cached_property
    def components(self) -> dict[str, Component]:
        """Every component; base components first, then aliases (which share their source's data)."""
        raw: dict[str, Any] = self.definition.get("components", {})
        result: dict[str, Component] = {}

        for name, data in raw.items():
            if "extends" not in data:
                translate = data.get("translate", {})
                result[name] = Component(
                    name=name,
                    width=data["width"],
                    height=data["height"],
                    variants={key: _variant(value) for key, value in data["variants"].items()},
                    probability=data.get("probability", 100),
                    rotate=Range.from_definition(data.get("rotate")),
                    scale=Range.from_definition(data.get("scale")),
                    translate_x=Range.from_definition(translate.get("x")),
                    translate_y=Range.from_definition(translate.get("y")),
                )

        for name, data in raw.items():
            if "extends" in data and data["extends"] in result:
                source = result[data["extends"]]
                result[name] = Component(
                    name=name,
                    width=source.width,
                    height=source.height,
                    variants=source.variants,
                    extends=source.name,
                    probability=source.probability,
                    rotate=source.rotate,
                    scale=source.scale,
                    translate_x=source.translate_x,
                    translate_y=source.translate_y,
                )

        return result

    @cached_property
    def colors(self) -> dict[str, ColorGroup]:
        return {
            name: ColorGroup(
                values=data["values"],
                not_equal_to=data.get("notEqualTo", []),
                contrast_to=data.get("contrastTo"),
                min_contrast=data.get("minContrast", {}),
            )
            for name, data in self.definition.get("colors", {}).items()
        }

    @cached_property
    def _hiders(self) -> dict[str, list[Hider]]:
        index: dict[str, dict[str, set[str]]] = {}

        for hider, component in self.components.items():
            for variant_name, variant in component.variants.items():
                for target in variant.hides:
                    for reached in self._reached_by(target):
                        index.setdefault(reached, {}).setdefault(hider, set()).add(variant_name)

        return {
            name: [Hider(component, frozenset(variants)) for component, variants in by_hider.items()]
            for name, by_hider in index.items()
        }

    def hiders_of(self, name: str) -> list[Hider]:
        """Components whose picked variant can hide ``name``, with the variants that do."""
        return self._hiders.get(name, [])

    def _reached_by(self, target: str) -> list[str]:
        """A base component's name reaches its aliases too; an alias's name only itself."""
        component = self.components.get(target)
        if component is None:
            return []
        if component.extends is not None:
            return [target]
        return [name for name, entry in self.components.items() if name == target or entry.extends == target]

    def _all_elements(self) -> Iterator[Element]:
        def walk(elements: list[Element]) -> Iterator[Element]:
            for element in elements:
                yield element
                yield from walk(element.get("children", []))

        yield from walk(self.elements)
        for data in self.definition.get("components", {}).values():
            if "extends" not in data:
                for variant in data["variants"].values():
                    yield from walk(variant["elements"])

    @cached_property
    def has_animations(self) -> bool:
        return any(element.get("animations") for element in self._all_elements())

    @cached_property
    def animation_names(self) -> list[str]:
        """Sorted distinct names of the definition's animation timelines."""
        names = {
            animation["name"]
            for element in self._all_elements()
            for animation in element.get("animations", [])
            if "name" in animation
        }
        return sorted(names, key=sort_key)

    @cached_property
    def tags(self) -> list[str]:
        """Sorted distinct variant tags of the base components."""
        found = {
            tag
            for component in self.components.values()
            if component.extends is None
            for variant in component.variants.values()
            for tag in variant.tags
        }
        return sorted(found, key=sort_key)
