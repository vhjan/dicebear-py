"""Turns a style definition and a resolver into SVG markup.

A renderer is single use: it collects ``<defs>`` entries and animation CSS while
it walks the element tree.
"""

from __future__ import annotations

import random
import re
from typing import Any

from .model import Component, Element, StyleModel
from .prng import fnv1a_hex
from .resolver import Resolver
from .text import format_number as num
from .text import initials as initials_of
from .text import xml_escape

# Outermost to innermost wrapper; every port nests animation tracks in this order.
_TRACK_ORDER = ("translateX", "translateY", "rotate", "scaleX", "scaleY", "opacity")
_DIRECTIONS = {"normal": "normal", "reverse": "reverse", "alternate": "alternate", "alternateReverse": "alternate-reverse"}
_EASINGS = {
    "linear": "linear",
    "ease": "ease",
    "easeIn": "ease-in",
    "easeOut": "ease-out",
    "easeInOut": "ease-in-out",
    "hold": "step-end",
}


def license_text(style: StyleModel) -> str:
    """One-line attribution, e.g. ``Remix of “Source” (url) by “Creator”, licensed under “CC BY 4.0” (url)``."""
    source_name = style.meta("source", "name")
    source_url = style.meta("source", "url")
    creator_name = style.meta("creator", "name")
    license_name = style.meta("license", "name")
    license_url = style.meta("license", "url")

    if not source_name and not creator_name and not license_name:
        return ""

    title = f"“{source_name}”" if source_name else "Design"
    if source_url:
        title += f" ({source_url})"

    result = ""
    if license_name != "MIT" and creator_name != "DiceBear" and source_name:
        result += "Remix of "
    result += f"{title} by “{creator_name if creator_name is not None else 'Unknown'}”"

    if license_name:
        result += f", licensed under “{license_name}”"
        if license_url:
            result += f" ({license_url})"

    return result


def license_metadata(style: StyleModel) -> str:
    """Dublin Core ``<metadata>`` describing the style's source, creator and license."""
    title = style.meta("source", "name")
    creator = style.meta("creator", "name")
    source_url = style.meta("source", "url")
    license_url = style.meta("license", "url")
    rights = license_text(style)

    fields = []
    if title:
        fields.append(f"<dc:title>{xml_escape(title)}</dc:title>")
    if creator:
        fields.append(f"<dc:creator>{xml_escape(creator)}</dc:creator>")
    if source_url:
        fields.append(f'<dc:source xsi:type="dcterms:URI">{xml_escape(source_url)}</dc:source>')
    if license_url:
        fields.append(f'<dcterms:license xsi:type="dcterms:URI">{xml_escape(license_url)}</dcterms:license>')
    if rights:
        fields.append(f"<dc:rights>{xml_escape(rights)}</dc:rights>")

    if not fields:
        return ""

    return (
        '<metadata xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
        ' xmlns:dc="http://purl.org/dc/elements/1.1/"'
        ' xmlns:dcterms="http://purl.org/dc/terms/">'
        f"<rdf:RDF><rdf:Description>{''.join(fields)}</rdf:Description></rdf:RDF></metadata>"
    )


class Renderer:
    def __init__(self, style: StyleModel, resolver: Resolver) -> None:
        self._style = style
        self._resolver = resolver
        self._defs: dict[str, str] = {}
        self._seed_hash: str | None = None
        self._animation_hash: str | None = None
        self._random_suffix: str | None = None
        self._initials: str | None = None
        self._keyframes_css: list[str] = []
        self._animation_css: list[str] = []
        self._keyframes_by_body: dict[str, str] = {}
        self._class_counter = 0

    def render(self) -> str:
        style, resolver = self._style, self._resolver
        width, height = style.width, style.height

        background = self._background()
        body = self._elements(style.elements)
        body = self._apply_scale(body)
        body = self._apply_flip(body)
        body = self._apply_rotate(body)
        body = self._apply_translate(body)
        body = self._apply_clip(background + body)

        self._register_animation_style()

        metadata = license_metadata(style)
        defs = f"<defs>{''.join(self._defs.values())}</defs>" if self._defs else ""
        size = resolver.size()
        title = resolver.title()
        escaped_title = xml_escape(title) if title is not None else None

        attributes = ['xmlns="http://www.w3.org/2000/svg"', f'viewBox="0 0 {num(width)} {num(height)}"']
        root_attributes = self._attributes(style.attributes)
        if root_attributes:
            attributes.append(root_attributes.lstrip())
        if escaped_title is not None:
            attributes += ['role="img"', f'aria-label="{escaped_title}"']
        else:
            attributes.append('aria-hidden="true"')
        if size is not None:
            attributes += [f'width="{num(size)}"', f'height="{num(size)}"']

        title_element = f"<title>{escaped_title}</title>" if escaped_title is not None else ""
        svg = (
            f"<svg {' '.join(attributes)}><!-- Generated by DiceBear (https://www.dicebear.com) -->"
            f"{metadata}{defs}{title_element}{body}</svg>"
        )

        return self._randomize_ids(svg) if resolver.id_randomization() else svg

    # -- canvas transforms -------------------------------------------------------------------------

    def _apply_scale(self, body: str) -> str:
        scale = self._resolver.scale()
        if scale == 1:
            return body
        cx, cy = self._style.width / 2, self._style.height / 2
        return (
            f'<g transform="translate({num(cx)}, {num(cy)}) scale({num(scale)}) '
            f'translate({num(-cx)}, {num(-cy)})">{body}</g>'
        )

    def _apply_flip(self, body: str) -> str:
        flip = self._resolver.flip()
        width, height = num(self._style.width), num(self._style.height)
        transforms = {
            "horizontal": f"translate({width}, 0) scale(-1, 1)",
            "vertical": f"translate(0, {height}) scale(1, -1)",
            "both": f"translate({width}, {height}) scale(-1, -1)",
        }
        if flip not in transforms:
            return body
        return f'<g transform="{transforms[flip]}">{body}</g>'

    def _apply_rotate(self, body: str) -> str:
        rotate = self._resolver.rotate()
        if rotate == 0:
            return body
        cx, cy = self._style.width / 2, self._style.height / 2
        return f'<g transform="rotate({num(rotate)}, {num(cx)}, {num(cy)})">{body}</g>'

    def _apply_translate(self, body: str) -> str:
        tx, ty = self._resolver.translate_x(), self._resolver.translate_y()
        if tx == 0 and ty == 0:
            return body
        x = num(tx / 100 * self._style.width)
        y = num(ty / 100 * self._style.height)
        return f'<g transform="translate({x}, {y})">{body}</g>'

    def _apply_clip(self, body: str) -> str:
        """Always clips to the canvas (rounded by ``borderRadius``) so nothing bleeds out."""
        radius = self._resolver.border_radius()
        clip_id = f"clip-{self._hash_seed()}"
        width, height = self._style.width, self._style.height
        self._defs[clip_id] = (
            f'<clipPath id="{clip_id}"><rect width="{num(width)}" height="{num(height)}" '
            f'rx="{num(radius / 100 * width)}" ry="{num(radius / 100 * height)}"/></clipPath>'
        )
        return f'<g clip-path="url(#{clip_id})">{body}</g>'

    def _background(self) -> str:
        if not self._resolver.color("background"):
            return ""
        width, height = num(self._style.width), num(self._style.height)
        return f'<rect width="{width}" height="{height}" fill="{xml_escape(self._color_reference("background"))}"/>'

    # -- ids and hashes ----------------------------------------------------------------------------

    def _hash_seed(self) -> str:
        """Namespaces ids by style and seed, so avatars inlined on one page never collide."""
        if self._seed_hash is None:
            self._seed_hash = fnv1a_hex(f"{self._style.meta('source', 'name') or ''}:{self._resolver.seed}")
        return self._seed_hash

    def _suffix(self) -> str:
        """Random (deliberately not seed based) suffix for ``idRandomization``."""
        if self._random_suffix is None:
            self._random_suffix = format(random.randrange(0xFFFFFF), "06x")
        return self._random_suffix

    def _randomize_ids(self, svg: str) -> str:
        ids = list(dict.fromkeys(re.findall(r'\bid="([^"]+)"', svg)))
        if not ids:
            return svg
        suffix = self._suffix()
        pattern = re.compile(r'(id="|url\(#|href="#)(' + "|".join(re.escape(i) for i in ids) + r')("|\))')
        return pattern.sub(lambda match: f"{match[1]}{match[2]}-{suffix}{match[3]}", svg)

    # -- elements ----------------------------------------------------------------------------------

    def _elements(self, elements: list[Element]) -> str:
        return "".join(self._element(element) for element in elements)

    def _element(self, element: Element) -> str:
        kind = element.get("type")
        if kind == "element":
            return self._svg_element(element)
        if kind == "text":
            value = element.get("value")
            return xml_escape(self._value(value)) if value is not None else ""
        if kind == "component":
            return self._component(element)
        return ""

    def _svg_element(self, element: Element) -> str:
        name = element.get("name")
        if not name:
            return ""

        child_elements = element.get("children", [])
        attributes = element.get("attributes")

        if name == "defs":
            for child in child_elements:
                rendered = self._element(child)
                if rendered:
                    child_id = (child.get("attributes") or {}).get("id")
                    self._defs[child_id if isinstance(child_id, str) else f"_{len(self._defs)}"] = rendered
            return ""

        children = self._elements(child_elements)

        # A wrapper left empty by optional components draws nothing; strict parsers reject an
        # empty masked group, so drop it unless something may reference its id.
        if not children and child_elements and (attributes is None or "id" not in attributes):
            return ""

        active = self._active_animations(element)
        rendered_attributes = self._attributes(self._without_animated_opacity(attributes, active))
        markup = f"<{name}{rendered_attributes}>{children}</{name}>" if children else f"<{name}{rendered_attributes}/>"
        return self._apply_animations(markup, element, active)

    def _component(self, element: Element) -> str:
        """A ``<use>`` of the picked variant; the variant body is rendered once into ``<defs>``."""
        name = element.get("name")
        if not isinstance(name, str):
            return ""

        variant_name = self._resolver.variant(name)
        if not variant_name:
            return ""

        component = self._style.components.get(name)
        if component is None or variant_name not in component.variants:
            return ""

        def_id = f"{component.source_name}-{variant_name}-{self._hash_seed()}"
        if def_id not in self._defs:
            body = self._elements(component.variants[variant_name].elements)
            self._defs[def_id] = f'<g id="{def_id}">{body}</g>'

        transforms = self._component_transforms(component)
        active = self._active_animations(element)
        attributes = self._without_animated_opacity(element.get("attributes"), active)

        if transforms:
            own = (attributes or {}).get("transform")
            parts = [own, *transforms] if isinstance(own, str) and own else transforms
            attributes = {**(attributes or {}), "transform": " ".join(parts)}

        markup = f'<use{self._attributes(attributes)} href="#{def_id}" data-dicebear-component="{name}"/>'
        return self._apply_animations(markup, element, active)

    def _component_transforms(self, component: Component) -> list[str]:
        """Translate, rotate, then scale (innermost), as fragments of one ``transform``."""
        rotate, translate_x, translate_y, scale = self._resolver.component_transform(component)
        if translate_x == 0 and translate_y == 0 and rotate == 0 and scale == 1:
            return []

        cx, cy = component.width / 2, component.height / 2
        transforms = []

        if translate_x != 0 or translate_y != 0:
            x = num(translate_x / 100 * component.width)
            y = num(translate_y / 100 * component.height)
            transforms.append(f"translate({x}, {y})")
        if rotate != 0:
            transforms.append(f"rotate({num(rotate)}, {num(cx)}, {num(cy)})")
        if scale != 1:
            transforms.append(f"translate({num(cx)}, {num(cy)}) scale({num(scale)}) translate({num(-cx)}, {num(-cy)})")

        return transforms

    # -- attributes and values ---------------------------------------------------------------------

    def _attributes(self, attributes: dict[str, Any] | None) -> str:
        if not attributes:
            return ""
        parts = [
            f'{key}="{xml_escape(self._attribute_value(value))}"'
            for key, value in attributes.items()
            if value is not None
        ]
        return " " + " ".join(parts) if parts else ""

    def _attribute_value(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        if value.get("type") == "color":
            return self._color_reference(value["name"])
        return self._variable(value["name"])

    def _value(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        if value.get("type") == "variable":
            return self._variable(value["name"])
        return ""

    def _variable(self, name: str) -> str:
        if name == "initial":
            return self._initials_text()[:1]
        if name == "initials":
            return self._initials_text()
        if name == "fontWeight":
            return num(self._resolver.font_weight())
        if name == "fontFamily":
            return self._resolver.font_family()
        return ""

    def _initials_text(self) -> str:
        if self._initials is None:
            self._initials = initials_of(self._resolver.seed)
        return self._initials

    def _color_reference(self, name: str) -> str:
        """A hex color, or a ``url(#…)`` to a gradient registered in ``<defs>``."""
        colors = self._resolver.color(name)
        fill = self._resolver.color_fill(name)

        if fill == "solid" or len(colors) <= 1:
            return colors[0] if colors else "none"

        angle = self._resolver.color_angle(name)
        gradient_id = f"{name}-color-{self._hash_seed()}"
        tag = "linearGradient" if fill == "linear" else "radialGradient"
        rotation = f' gradientTransform="rotate({num(angle)}, 0.5, 0.5)"' if angle != 0 else ""
        stops = "".join(
            f'<stop offset="{num(index / (len(colors) - 1) * 100)}%" stop-color="{xml_escape(value)}"/>'
            for index, value in enumerate(colors)
        )

        self._defs[gradient_id] = f'<{tag} id="{gradient_id}"{rotation}>{stops}</{tag}>'
        return f"url(#{gradient_id})"

    # -- animations --------------------------------------------------------------------------------

    def _active_animations(self, element: Element) -> list[dict[str, Any]]:
        """The element's playing timelines. The global switch is always read first when there are any."""
        animations: list[dict[str, Any]] = element.get("animations", [])
        if not animations:
            return animations

        self._resolver.animation()
        return [animation for animation in animations if self._resolver.animation_plays(animation.get("name"))]

    @staticmethod
    def _without_animated_opacity(
        attributes: dict[str, Any] | None, active: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        """An animated opacity track owns the opacity: the attribute moves to the animating wrapper."""
        if attributes is None or "opacity" not in attributes:
            return attributes
        if not any("opacity" in animation["tracks"] for animation in active):
            return attributes
        return {key: value for key, value in attributes.items() if key != "opacity"}

    def _apply_animations(self, markup: str, element: Element, active: list[dict[str, Any]]) -> str:
        """Wraps the markup in one ``<g class>`` per track: block 0 outermost, tracks in canonical order."""
        if not markup or not active:
            return markup

        classes: list[str] = []
        opacity_wrapper = -1

        for animation in active:
            for track in _TRACK_ORDER:
                data = animation["tracks"].get(track)
                if data is not None:
                    if track == "opacity":
                        opacity_wrapper = len(classes)
                    classes.append(self._animation_class(animation, track, data["keyframes"]))

        resting_opacity = (element.get("attributes") or {}).get("opacity")
        result = markup

        for index in range(len(classes) - 1, -1, -1):
            opacity = ""
            if index == opacity_wrapper and resting_opacity is not None:
                opacity = self._attributes({"opacity": resting_opacity})
            result = f'<g class="{classes[index]}"{opacity}>{result}</g>'

        return result

    def _animation_class(self, animation: dict[str, Any], track: str, keyframes: list[dict[str, Any]]) -> str:
        default_easing = animation.get("easing", "linear")
        body = self._keyframes_body(track, keyframes, default_easing)

        keyframes_name = self._keyframes_by_body.get(body)
        if keyframes_name is None:
            keyframes_name = f"dbk-{self._hash_animation()}-{len(self._keyframes_by_body)}"
            self._keyframes_by_body[body] = keyframes_name
            self._keyframes_css.append(f"@keyframes {keyframes_name}{{{body}}}")

        name = animation.get("name")
        speed = self._resolver.animation_speed(name)
        duration = num(animation["duration"] / speed)
        # The user's offset is in seconds of playback, added after the speed scaled the authored delay.
        delay = num(animation.get("delay", 0) / speed + self._resolver.animation_delay(name))
        iterations = animation.get("iterations", "infinite")
        iterations = "infinite" if iterations == "infinite" else num(iterations)
        direction = _DIRECTIONS[animation.get("direction", "normal")]
        fill = animation.get("fill", "none")

        origin_css = ""
        if track in ("rotate", "scaleX", "scaleY"):
            origin = animation.get("origin", {"x": 50, "y": 50})
            origin_css = f"transform-box:fill-box;transform-origin:{num(origin['x'])}% {num(origin['y'])}%;"

        class_name = f"dba-{self._hash_animation()}-{self._class_counter}"
        self._class_counter += 1
        self._animation_css.append(
            f".{class_name}{{{origin_css}animation:{duration}s {_easing_css(default_easing)} {delay}s "
            f"{iterations} {direction} {fill} {keyframes_name}}}"
        )
        return class_name

    def _hash_animation(self) -> str:
        """Namespaces animation names by seed, speed, delay and the state of every named timeline."""
        if self._animation_hash is not None:
            return self._animation_hash

        resolver = self._resolver
        random_part = ":" + self._suffix() if resolver.id_randomization() else ""
        states = [
            (
                f"{name}:{num(resolver.animation_speed(name))}:{num(resolver.animation_delay(name))}"
                if resolver.animation_plays(name)
                else f"{name}:off"
            )
            for name in self._style.animation_names
        ]
        named = ":" + ",".join(states) if states else ""
        motion = "" if resolver.animation_respect_reduced_motion() else ":nomotionquery"

        self._animation_hash = fnv1a_hex(
            f"{self._style.meta('source', 'name') or ''}:{resolver.seed}:"
            f"{num(resolver.animation_speed())}:{num(resolver.animation_delay())}"
            f"{named}{motion}{random_part}"
        )
        return self._animation_hash

    def _keyframes_body(self, track: str, keyframes: list[dict[str, Any]], default_easing: Any) -> str:
        """Keyframes padded to 0% and 100% with the nearest value; easings only where they differ."""
        frames = list(keyframes)
        if frames[0]["at"] > 0:
            frames.insert(0, {"at": 0, "value": frames[0]["value"]})
        if frames[-1]["at"] < 100:
            frames.append({"at": 100, "value": frames[-1]["value"]})

        default_css = _easing_css(default_easing)
        parts = []

        for index, frame in enumerate(frames):
            easing_css = (
                _easing_css(frame["easing"]) if "easing" in frame and index < len(frames) - 1 else default_css
            )
            timing = f";animation-timing-function:{easing_css}" if easing_css != default_css else ""
            parts.append(f"{num(frame['at'])}%{{{_track_declaration(track, frame['value'])}{timing}}}")

        return "".join(parts)

    def _register_animation_style(self) -> None:
        if not self._keyframes_css:
            return

        key = "animation-style"
        while key in self._defs:
            key += "-"

        css = "".join(self._keyframes_css) + "".join(self._animation_css)
        if self._resolver.animation_respect_reduced_motion():
            self._defs[key] = f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>"
        else:
            self._defs[key] = f"<style>{css}</style>"


def _track_declaration(track: str, value: float) -> str:
    formatted = num(value)
    return {
        "translateX": f"transform:translateX({formatted}px)",
        "translateY": f"transform:translateY({formatted}px)",
        "rotate": f"transform:rotate({formatted}deg)",
        "scaleX": f"transform:scaleX({formatted})",
        "scaleY": f"transform:scaleY({formatted})",
        "opacity": f"opacity:{formatted}",
    }[track]


def _easing_css(easing: Any) -> str:
    if isinstance(easing, str):
        return _EASINGS[easing]
    return f"cubic-bezier({num(easing['x1'])}, {num(easing['y1'])}, {num(easing['x2'])}, {num(easing['y2'])})"
