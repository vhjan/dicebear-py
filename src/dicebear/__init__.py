"""Typed, offline DiceBear avatars: every official style, your own styles, SVG/PNG/JPEG/WebP.

>>> from dicebear import Avatar, Options, styles
>>> avatar = Avatar(styles.Adventurer(hair_variant="long01"), seed="Jane", options=Options(size=128))
>>> avatar.save("jane.svg")
"""

from . import styles
from .avatar import Avatar, Format, StyleLike
from .definition import StyleDefinition, StyleMeta
from .errors import (
    CircularColorReferenceError,
    DiceBearError,
    ErrorDetail,
    OptionsValidationError,
    RasterUnavailableError,
    StyleValidationError,
    UnknownStyleError,
    ValidationError,
)
from .options import Animation, Color, Options
from .styles import CustomStyle, Style

__version__ = "4.0.0"

__all__ = [
    "Animation",
    "Avatar",
    "CircularColorReferenceError",
    "Color",
    "CustomStyle",
    "DiceBearError",
    "ErrorDetail",
    "Format",
    "Options",
    "OptionsValidationError",
    "RasterUnavailableError",
    "Style",
    "StyleDefinition",
    "StyleLike",
    "StyleMeta",
    "StyleValidationError",
    "UnknownStyleError",
    "ValidationError",
    "styles",
]
