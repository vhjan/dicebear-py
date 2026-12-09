"""Style definitions: the JSON documents that describe how a DiceBear style draws."""

from __future__ import annotations

import copy
import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property, lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from ._core.descriptor import describe
from ._core.model import StyleModel
from ._core.renderer import license_text
from ._core.validate import validate_definition
from ._naming import suggest
from .errors import ErrorDetail, StyleValidationError, UnknownStyleError

__all__ = ["StyleDefinition", "StyleMeta", "builtin_style_names"]


@dataclass(frozen=True)
class StyleMeta:
    """Who made a style and how it may be used. Every rendered SVG embeds this as well."""

    title: str | None
    source_url: str | None
    creator: str | None
    creator_url: str | None
    license: str | None
    license_url: str | None
    attribution: str


@lru_cache(maxsize=1)
def builtin_style_names() -> tuple[str, ...]:
    """Names of the styles in the installed ``dicebear-styles`` package, e.g. ``"pixel-art"``."""
    root = files("dicebear_styles")
    return tuple(sorted(entry.name[:-5] for entry in root.iterdir() if entry.name.endswith(".json")))


class StyleDefinition:
    """An immutable, validated style definition.

    Built-in styles come from :meth:`builtin`. Your own definitions are loaded with
    :meth:`from_file`, :meth:`from_json` or :meth:`from_dict` and always validated
    against the official DiceBear schema, so a definition from an untrusted source
    can not inject scripts or load remote resources into the SVG.
    """

    def __init__(self, data: dict[str, Any], name: str) -> None:
        self._data = data
        self.name = name

    def __repr__(self) -> str:
        return f"StyleDefinition({self.name!r})"

    @classmethod
    def builtin(cls, name: str) -> StyleDefinition:
        """A style of the installed ``dicebear-styles`` package, e.g. ``"adventurer"``."""
        return _builtin(name)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], name: str | None = None) -> StyleDefinition:
        """Validates ``data`` (a parsed definition) and wraps a copy of it."""
        plain = validate_definition(data)
        return cls(plain, name or _default_name(plain))

    @classmethod
    def from_json(cls, text: str | bytes, name: str | None = None) -> StyleDefinition:
        try:
            data = json.loads(text)
        except ValueError as error:
            raise StyleValidationError([ErrorDetail("", f"is not valid JSON: {error}")]) from error
        return cls.from_dict(data, name)

    @classmethod
    def from_file(cls, path: str | os.PathLike[str], name: str | None = None) -> StyleDefinition:
        """Loads a ``.json`` definition; the name defaults to the file name without extension."""
        file = Path(path)
        return cls.from_json(file.read_bytes(), name or file.stem)

    @cached_property
    def model(self) -> StyleModel:
        return StyleModel(self._data)

    @cached_property
    def _descriptor(self) -> dict[str, dict[str, Any]]:
        return describe(self.model)

    def describe(self) -> dict[str, dict[str, Any]]:
        """Every option the style accepts, keyed by DiceBear's (camelCase) option name."""
        return copy.deepcopy(self._descriptor)

    def option_keys(self) -> frozenset[str]:
        return frozenset(self._descriptor)

    def variants(self, option_key: str) -> list[str] | None:
        """Variant names allowed for a ``…Variant`` option key, or ``None`` for other keys."""
        field = self._descriptor.get(option_key)
        if field is None or not option_key.endswith("Variant"):
            return None
        values: list[str] = field["values"]
        return values

    @property
    def meta(self) -> StyleMeta:
        model = self.model
        return StyleMeta(
            title=model.meta("source", "name"),
            source_url=model.meta("source", "url"),
            creator=model.meta("creator", "name"),
            creator_url=model.meta("creator", "url"),
            license=model.meta("license", "name"),
            license_url=model.meta("license", "url"),
            attribution=license_text(model),
        )

    def to_dict(self) -> dict[str, Any]:
        """A deep copy of the definition."""
        return copy.deepcopy(self._data)


@lru_cache(maxsize=None)
def _builtin(name: str) -> StyleDefinition:
    if name not in builtin_style_names():
        raise UnknownStyleError(name, suggest(name, builtin_style_names()))
    data = json.loads(files("dicebear_styles").joinpath(f"{name}.json").read_text(encoding="utf-8"))
    return StyleDefinition(data, name)


def _default_name(data: Mapping[str, Any]) -> str:
    title = data.get("meta", {}).get("source", {}).get("name")
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") if isinstance(title, str) and title else "custom"
