"""Describes every option a style accepts, for tooling, code generation and form builders."""

from __future__ import annotations

from typing import Any

from .model import StyleModel
from .text import sort_key

_ROTATE = {"type": "range", "min": -360, "max": 360}
_TRANSLATE = {"type": "range", "min": -1000, "max": 1000}
_SPEED = {"type": "range", "min": 0.1, "max": 10}
_DELAY = {"type": "range", "min": -3600, "max": 3600}


def describe(style: StyleModel) -> dict[str, dict[str, Any]]:
    """Option name (DiceBear camelCase) to field description, in DiceBear's canonical order."""
    result: dict[str, dict[str, Any]] = {
        "seed": {"type": "string"},
        "size": {"type": "number", "min": 1, "max": 4096},
        "idRandomization": {"type": "boolean"},
        "title": {"type": "string"},
        "flip": {"type": "enum", "values": ["none", "horizontal", "vertical", "both"], "list": True},
        "fontFamily": {"type": "string", "list": True},
        "fontWeight": {"type": "number", "min": 1, "max": 1000, "list": True},
        "scale": {"type": "range", "min": 0, "max": 10},
        "borderRadius": {"type": "range", "min": 0, "max": 50},
        "rotate": dict(_ROTATE),
        "translateX": dict(_TRANSLATE),
        "translateY": dict(_TRANSLATE),
    }

    for name, component in style.components.items():
        if component.extends is not None:
            continue
        result[f"{name}Variant"] = {
            "type": "enum",
            "values": sorted(component.variants, key=sort_key),
            "list": True,
            "weighted": True,
        }
        result[f"{name}Probability"] = {"type": "number", "min": 0, "max": 100}

    for name in [*style.colors, "background"]:
        group = style.colors.get(name)
        field: dict[str, Any] = {"type": "color", "list": True}
        if group is not None and group.contrast_to:
            field["contrastTo"] = group.contrast_to
        if group is not None and group.not_equal_to:
            field["notEqualTo"] = list(group.not_equal_to)
        if group is not None and group.min_contrast:
            field["minContrast"] = dict(group.min_contrast)

        result[f"{name}Color"] = field
        result[f"{name}ColorFill"] = {"type": "enum", "values": ["solid", "linear", "radial"], "list": True}
        result[f"{name}ColorFillStops"] = {"type": "range", "min": 2}
        result[f"{name}ColorAngle"] = dict(_ROTATE)
        result[f"{name}ColorOrder"] = {"type": "enum", "values": ["random", "fixed"]}

    if style.tags:
        result["tags"] = {"type": "enum", "values": list(style.tags), "list": True, "open": True}

    if style.has_animations:
        result["animation"] = {"type": "boolean"}
        result["animationSpeed"] = dict(_SPEED)
        result["animationDelay"] = dict(_DELAY)
        result["animationRespectReducedMotion"] = {"type": "boolean"}
        for name in style.animation_names:
            result[f"{name}Animation"] = {"type": "boolean"}
            result[f"{name}AnimationSpeed"] = dict(_SPEED)
            result[f"{name}AnimationDelay"] = dict(_DELAY)

    return result
