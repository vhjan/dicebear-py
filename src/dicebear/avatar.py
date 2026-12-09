"""The :class:`Avatar`: a style, a seed and options, rendered locally."""

from __future__ import annotations

import copy
import os
import random
import secrets
import tempfile
import webbrowser
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from functools import cached_property
from pathlib import Path
from typing import Any, Union

from . import _raster, styles
from ._core import Rendered, render
from ._core.text import data_uri
from ._core.validate import validate_options
from ._naming import to_camel
from .definition import StyleDefinition
from .errors import ErrorDetail, OptionsValidationError
from .options import GLOBAL_KEYS, Options, snake_path
from .styles import CustomStyle, Style

__all__ = ["Avatar", "Format", "StyleLike"]

StyleLike = Union[Style, type[Style], CustomStyle, StyleDefinition]
"""A style instance, a style class (all defaults), a :class:`CustomStyle` or a bare :class:`StyleDefinition`."""

_DEFAULT_RASTER_SIZE = 256


class Format(str, Enum):
    """Output formats. ``"jpg"`` is accepted as an alias of ``JPEG``."""

    SVG = "svg"
    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"

    @classmethod
    def _missing_(cls, value: object) -> Format | None:
        if isinstance(value, str):
            name = value.lower().lstrip(".")
            name = "jpeg" if name == "jpg" else name
            for member in cls:
                if member.value == name:
                    return member
        return None

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, init=False)
class Avatar:
    """An avatar, rendered locally and deterministically: the same input always gives the same image.

    >>> from dicebear import Avatar, Options, styles
    >>> avatar = Avatar(styles.Adventurer(hair_variant="long01"), seed="Jane", options=Options(size=128))
    >>> avatar.svg            # the SVG markup
    >>> avatar.save("jane.png")
    """

    style: Style | CustomStyle
    seed: str
    options: Options

    def __init__(self, style: StyleLike, seed: str = "", options: Options | Mapping[str, Any] | None = None) -> None:
        if isinstance(style, type) and issubclass(style, Style):
            style = style()
        elif isinstance(style, StyleDefinition):
            style = CustomStyle(style)
        elif not isinstance(style, (Style, CustomStyle)):
            raise TypeError(f"style must be a style class, style, CustomStyle or StyleDefinition, not {style!r}")

        if options is None:
            options = Options()
        elif isinstance(options, Mapping):
            options = Options.from_dict(options)
        elif not isinstance(options, Options):
            raise TypeError(f"options must be Options or a mapping, not {options!r}")

        object.__setattr__(self, "style", style)
        object.__setattr__(self, "seed", seed)
        object.__setattr__(self, "options", options)
        object.__setattr__(self, "_raw", self._validated())

    def _validated(self) -> dict[str, Any]:
        raw = {"seed": self.seed, **self.options.to_dict(), **self.style.to_dict()}
        try:
            return validate_options(raw)
        except OptionsValidationError as error:
            raise OptionsValidationError(snake_path(detail) for detail in error.errors) from None

    @property
    def definition(self) -> StyleDefinition:
        return self.style.definition()

    @cached_property
    def _rendered(self) -> Rendered:
        raw: dict[str, Any] = object.__getattribute__(self, "_raw")
        return render(self.definition.model, raw)

    @property
    def svg(self) -> str:
        """The SVG markup."""
        return self._rendered.svg

    def __str__(self) -> str:
        return self.svg

    def _repr_svg_(self) -> str:
        """Lets Jupyter notebooks display the avatar."""
        return self.svg

    def to_data_uri(self) -> str:
        """``data:image/svg+xml`` URI, ready for an ``<img src>`` or CSS ``url()``."""
        return data_uri(self.svg)

    def to_json(self) -> dict[str, Any]:
        """``{"svg": ..., "options": ...}`` with every value the seed picked (DiceBear's format)."""
        rendered = self._rendered
        return {"svg": rendered.svg, "options": copy.deepcopy(rendered.resolved)}

    def to_dict(self) -> dict[str, Any]:
        """``{"style", "seed", "options"}`` with DiceBear option names; :meth:`from_dict` rebuilds the avatar."""
        return {
            "style": self.definition.name,
            "seed": self.seed,
            "options": {**self.options.to_dict(), **self.style.to_dict()},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], *, style: StyleDefinition | type[Style] | None = None) -> Avatar:
        """Rebuilds an avatar from :meth:`to_dict` output, JSON or form data.

        ``data["style"]`` names a built-in style; pass ``style=`` for your own
        (a :class:`StyleDefinition` or a generated class). ``data["options"]``
        is one flat mapping; global and style options are told apart by name,
        in snake_case or camelCase.
        """
        if not isinstance(data, Mapping):
            raise TypeError(f"data must be a mapping, not {type(data).__name__}")

        flat = {to_camel(key): value for key, value in dict(data.get("options") or {}).items()}
        seed = data.get("seed", flat.pop("seed", ""))
        global_options = {key: value for key, value in flat.items() if key in GLOBAL_KEYS}
        style_options = {key: value for key, value in flat.items() if key not in GLOBAL_KEYS}

        if style is None:
            style = styles.get(data.get("style", ""))

        built: Style | CustomStyle | None = None
        options: Options | None = None
        issues: list[ErrorDetail] = []
        try:
            built = (
                CustomStyle.from_dict(style, style_options)
                if isinstance(style, StyleDefinition)
                else (style.from_dict(style_options))
            )
        except OptionsValidationError as error:
            issues.extend(error.errors)
        try:
            options = Options.from_dict(global_options)
        except OptionsValidationError as error:
            issues.extend(error.errors)
        if issues or built is None or options is None:
            raise OptionsValidationError(sorted(issues, key=lambda detail: detail.path))

        return cls(built, seed, options)

    @classmethod
    def random(cls, style: StyleLike | None = None, *, options: Options | Mapping[str, Any] | None = None) -> Avatar:
        """An avatar with a random seed, and a random built-in style unless ``style`` is given."""
        chosen = style if style is not None else random.choice(styles.ALL)
        return cls(chosen, secrets.token_urlsafe(12), options)

    # -- files and images --------------------------------------------------------------------------

    def _raster_size(self, size: int | None) -> int:
        return size or self.options.size or _DEFAULT_RASTER_SIZE

    # ``format`` mirrors Pillow's ``Image.save(fp, format=...)``.
    def to_bytes(
        self, format: Format | str = Format.SVG, *, size: int | None = None  # pylint: disable=redefined-builtin
    ) -> bytes:
        """The image in ``format``; raster formats are ``size`` pixels wide (default ``options.size`` or 256).

        PNG, JPEG and WebP need ``pip install "dicebear[all]"``.
        """
        image_format = Format(format)
        if image_format is Format.SVG:
            return self.svg.encode("utf-8")
        return _raster.encode(self.svg, self._raster_size(size), image_format.value)

    def save(
        self,
        path: str | os.PathLike[str],
        format: Format | str | None = None,  # pylint: disable=redefined-builtin
        *,
        size: int | None = None,
    ) -> Path:
        """Writes the image and returns its path. The format follows the file extension unless given.

        Without an extension (and without ``format``) an SVG is written and ``.svg`` appended.
        """
        target = Path(path)
        if format is None:
            if not target.suffix:
                target = target.with_suffix(".svg")
            try:
                format = Format(target.suffix)
            except ValueError:
                raise ValueError(
                    f"unknown image extension {target.suffix!r}; pass format= (svg, png, jpeg or webp)"
                ) from None
        target.write_bytes(self.to_bytes(format, size=size))
        return target

    def pillow(self, *, size: int | None = None) -> Any:
        """A ``PIL.Image.Image`` (RGBA). Needs ``pip install "dicebear[all]"``."""
        return _raster.pillow(self.svg, self._raster_size(size))

    def view(self) -> Path:
        """Opens the SVG in the default browser (animations included) and returns the temporary file."""
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as file:
            file.write(self.svg)
        path = Path(file.name)
        webbrowser.open(path.as_uri())
        return path
