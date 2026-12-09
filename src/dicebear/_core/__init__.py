"""The rendering engine: plain DiceBear option dicts in, SVG out.

Everything below this package works with DiceBear's own (camelCase) option
names and JSON-like values, so it can be checked against the shared fixtures.
"""

from __future__ import annotations

from typing import Any, NamedTuple

from .model import StyleModel
from .renderer import Renderer
from .resolver import Resolver


class Rendered(NamedTuple):
    svg: str
    resolved: dict[str, Any]


def render(style: StyleModel, options: dict[str, Any]) -> Rendered:
    """Renders validated ``options`` (DiceBear keys) with a style; never validates itself."""
    resolver = Resolver(style, options)
    svg = Renderer(style, resolver).render()
    return Rendered(svg, resolver.resolved())
