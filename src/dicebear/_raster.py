"""SVG to PNG/JPEG/WebP, using the optional ``resvg-py`` and Pillow packages (``dicebear[all]``)."""

from __future__ import annotations

import io
from typing import Any

from .errors import RasterUnavailableError


def png(svg: str, size: int) -> bytes:
    try:
        import resvg_py  # pylint: disable=import-outside-toplevel
    except ImportError as error:
        raise RasterUnavailableError() from error

    result: bytes = resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size)
    return result


def pillow(svg: str, size: int) -> Any:
    """A ``PIL.Image.Image`` in RGBA mode."""
    try:
        from PIL import Image  # pylint: disable=import-outside-toplevel
    except ImportError as error:
        raise RasterUnavailableError() from error

    image = Image.open(io.BytesIO(png(svg, size)))
    image.load()
    return image.convert("RGBA")


def encode(svg: str, size: int, image_format: str) -> bytes:
    """``image_format`` is ``"png"``, ``"jpeg"`` (no transparency: composited on white) or ``"webp"``."""
    if image_format == "png":
        return png(svg, size)

    image = pillow(svg, size)
    if image_format == "jpeg":
        from PIL import Image  # pylint: disable=import-outside-toplevel

        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        image = background

    buffer = io.BytesIO()
    image.save(buffer, format=image_format.upper())
    return buffer.getvalue()
