"""Generates typed Python style classes from style definitions.

The built-in classes in :mod:`dicebear.styles` are produced by this module, and
``python -m dicebear generate my-style.json`` produces the same kind of class
for your own definitions.
"""

from __future__ import annotations

import json
import keyword
import textwrap
from collections.abc import Sequence

from ._naming import to_snake
from .definition import StyleDefinition
from .styles._base import style_keys

_WIDTH = 100


def class_name(style_name: str) -> str:
    """``"pixel-art"`` -> ``"PixelArt"``, ``"gaze-3d"`` -> ``"Gaze3D"``."""
    parts = [part for part in style_name.replace("_", "-").split("-") if part]
    result = "".join(part[:1].upper() + part[1:] for part in parts)
    if not result.isidentifier() or keyword.iskeyword(result):
        result = "Style" + result
    if not result.isidentifier():
        raise ValueError(f"cannot derive a class name from {style_name!r}; pass one explicitly")
    return result


def module_name(style_name: str) -> str:
    """``"pixel-art"`` -> ``"pixel_art"``."""
    result = style_name.replace("-", "_").lower()
    if not result.isidentifier() or keyword.iskeyword(result):
        raise ValueError(f"cannot derive a module name from {style_name!r}")
    return result


def _pascal(name: str) -> str:
    return name[:1].upper() + name[1:]


def _q(value: str) -> str:
    """A double-quoted Python string literal."""
    return json.dumps(value)


def _literal(alias: str, values: Sequence[str]) -> str:
    items = ", ".join(_q(value) for value in values)
    line = f"{alias}: TypeAlias = Literal[{items}]"
    if len(line) <= _WIDTH:
        return line
    body = textwrap.fill(items, width=_WIDTH - 4, initial_indent="    ", subsequent_indent="    ")
    return f"{alias}: TypeAlias = Literal[\n{body}\n]"


def _docstring(definition: StyleDefinition, display_name: str) -> str:
    meta = definition.meta
    model = definition.model
    lines = [
        f"{meta.title or display_name} by {meta.creator or 'unknown'}, licensed under {meta.license or 'unknown'}."
    ]
    if meta.source_url:
        lines += ["", f"Source: {meta.source_url}"]
    lines += ["", f"Attribution: {meta.attribution}"] if meta.attribution else []

    components = [
        f"{name} ({len(component.variants)})"
        for name, component in model.components.items()
        if component.extends is None
    ]
    if components:
        lines += ["", "Components (variants): " + ", ".join(components)]

    for name, group in model.colors.items():
        lines += [f"Default {name} colors: " + ", ".join(group.values)]

    if model.animation_names:
        lines += ["Animations: " + ", ".join(model.animation_names)]

    wrapped = []
    for line in lines:
        wrapped += textwrap.wrap(line, width=_WIDTH - 4, break_on_hyphens=False) or [""]
    body = "\n".join(f"    {line}" if line else "" for line in wrapped).lstrip()
    body = body.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return f'    """{body}\n    """'


def generate_module(
    definition: StyleDefinition,
    *,
    name: str | None = None,
    class_name_override: str | None = None,
    definition_file: str | None = None,
    header: str,
) -> str:
    """Source code of a module with one typed style class.

    Built-in styles (``definition_file=None``) load their definition from
    ``dicebear-styles``; other classes load ``definition_file`` relative to the
    generated module.
    """
    style_name = name or definition.name
    cls = class_name_override or class_name(style_name)
    keys = style_keys(definition)

    aliases: list[str] = []
    fields: list[str] = []
    mapping: list[tuple[str, str]] = []

    for key, field in keys.items():
        if key.endswith("Variant"):
            component = key[: -len("Variant")]
            alias = f"{_pascal(component)}Variant"
            aliases.append(_literal(alias, field["values"]))
            annotation = f"VariantOption[{alias}] | None"
        elif key.endswith("Probability"):
            annotation = "float | None"
        elif key.endswith("Color"):
            annotation = "ColorOption | None"
        elif key.endswith("Animation"):
            annotation = "AnimationOption | None"
        else:
            continue  # Fill, stops, angle, order, speed and delay are part of Color / Animation.

        field_name = to_snake(key)
        if not field_name.isidentifier() or keyword.iskeyword(field_name):
            raise ValueError(f"option {key!r} can not be a Python field name")
        fields.append(f"    {field_name}: {annotation} = None")
        mapping.append((field_name, key))

    if len({field_name for field_name, _ in mapping}) != len(mapping):
        raise ValueError(f"option names of {style_name!r} collide in snake_case")

    if definition_file is None:
        imports = "from ._base import AnimationOption, ColorOption, Style, VariantOption"
        source_line = ""
    else:
        imports = "from dicebear.styles import AnimationOption, ColorOption, Style, VariantOption"
        source_line = f"    _definition_file: ClassVar[str | None] = {_q(definition_file)}\n"

    keys_lines = "\n".join(f"        {_q(field_name)}: {_q(key)}," for field_name, key in mapping)
    keys_block = (
        f"    _keys: ClassVar[dict[str, str]] = {{\n{keys_lines}\n    }}"
        if mapping
        else ("    _keys: ClassVar[dict[str, str]] = {}")
    )

    parts: list[str | None] = [
        f"# {header}",
        "# pylint: skip-file",
        "from __future__ import annotations",
        "",
        "from dataclasses import dataclass",
        "from typing import ClassVar, Literal, TypeAlias" if aliases else "from typing import ClassVar",
        "",
        imports,
        "",
        f"__all__ = [{_q(cls)}]",
        "",
    ]
    if aliases:
        parts += ["\n\n".join(aliases), ""]
    parts += [
        "",
        "@dataclass(frozen=True, kw_only=True, repr=False)",
        f"class {cls}(Style):",
        _docstring(definition, style_name),
        "",
        f"    name: ClassVar[str] = {_q(style_name)}",
        keys_block,
        source_line.rstrip("\n") if source_line else None,
        "",
        *fields,
        "",
    ]
    return "\n".join(part for part in parts if part is not None)
