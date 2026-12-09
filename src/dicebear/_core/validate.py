"""Validation of avatar options and style definitions.

Both are checked against the JSON schemas published in ``dicebear-schema``,
with JavaScript regex and string-length semantics so that every DiceBear port
accepts exactly the same input, plus the rules a schema cannot express.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable, Iterator, Mapping
from functools import cache
from importlib.resources import files
from typing import Any, Union

from jsonschema import Draft7Validator, validators
from jsonschema.exceptions import ValidationError as SchemaError
from jsonschema.exceptions import best_match

from ..errors import ErrorDetail, OptionsValidationError, StyleValidationError
from .text import utf16_length

MAX_DEPTH = 64

_SHORT = 60


def _pointer(parts: Any) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def _short(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= _SHORT else text[: _SHORT - 3] + "..."


# --- Plain JSON values ----------------------------------------------------------------------------


def to_plain(value: Any, issues: list[ErrorDetail], path: str = "", depth: int = 1) -> Any:
    """Deep-copies ``value`` into plain JSON types (dict, list, str, int, float, bool, None).

    Tuples become lists and ``str`` subclasses (such as string enums) plain
    strings. Anything else, non-string keys and nesting deeper than
    :data:`MAX_DEPTH` levels are reported in ``issues``.
    """
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return "" + value
    if depth > MAX_DEPTH:
        issues.append(ErrorDetail(path, f"nesting is deeper than the {MAX_DEPTH} levels allowed"))
        return None
    if isinstance(value, Mapping):
        result = {}
        for key, inner in value.items():
            if not isinstance(key, str):
                issues.append(ErrorDetail(path, f"key {key!r} is not a string"))
                continue
            result["" + key] = to_plain(inner, issues, f"{path}/{_pointer([key])[1:]}", depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [to_plain(inner, issues, f"{path}/{index}", depth + 1) for index, inner in enumerate(value)]

    issues.append(ErrorDetail(path, f"{type(value).__name__} is not a JSON value"))
    return None


def _non_finite(value: Any, path: str = "") -> str | None:
    if isinstance(value, float):
        return None if math.isfinite(value) else path
    if isinstance(value, dict):
        items: Iterator[tuple[Any, Any]] = iter(value.items())
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        return None
    for key, inner in items:
        found = _non_finite(inner, path + _pointer([key]))
        if found is not None:
            return found
    return None


# --- Schemas --------------------------------------------------------------------------------------


def _js_regex(pattern: str) -> str:
    """Makes ``$`` match only at the very end, as in JavaScript (Python also matches before a final newline)."""
    result: list[str] = []
    escaped = in_class = False

    for char in pattern:
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "[" and not in_class:
            in_class = True
        elif char == "]" and in_class:
            in_class = False
        elif char == "$" and not in_class:
            result.append(r"\Z")
            continue
        result.append(char)

    return "".join(result)


def _forbidden_patterns(not_schema: Any) -> list[str] | None:
    """The patterns of a ``not`` that only says "a string matching none of these", else ``None``.

    Accepts ``{"type": "string", "anyOf": [{"pattern": ...}, ...]}``, where ``type`` may sit
    on every branch instead, and descriptions anywhere.
    """
    if not isinstance(not_schema, dict) or not set(not_schema) <= {"anyOf", "type", "description"}:
        return None
    branches = not_schema.get("anyOf")
    if not isinstance(branches, list) or not branches:
        return None
    for branch in branches:
        if not isinstance(branch, dict) or "pattern" not in branch:
            return None
        if not set(branch) <= {"pattern", "type", "description"} or branch.get("type", "string") != "string":
            return None
    outer_type = not_schema.get("type")
    if outer_type != "string" and (outer_type is not None or not all("type" in branch for branch in branches)):
        return None
    return [_js_regex(branch["pattern"]) for branch in branches]


def _prepared(schema: Any) -> Any:
    """The schema with JavaScript regex semantics, and its string filters made native.

    ``"not": {"anyOf": [{"type": "string", "pattern": p}, ...]}`` (the schema's filter
    against scripts and remote URLs, applied to every attribute) becomes
    ``"forbiddenPatterns": [p, ...]``: the same check without the generic machinery,
    which makes validating a style definition several times faster.
    """
    if isinstance(schema, list):
        return [_prepared(item) for item in schema]
    if not isinstance(schema, dict):
        return schema

    result: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "pattern" and isinstance(value, str):
            result[key] = _js_regex(value)
        elif key == "patternProperties" and isinstance(value, dict):
            result[key] = {_js_regex(name): _prepared(inner) for name, inner in value.items()}
        elif key == "not" and (patterns := _forbidden_patterns(value)) is not None:
            result["forbiddenPatterns"] = patterns
        else:
            result[key] = _prepared(value)
    return result


@cache
def _compiled(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


def _forbidden(_validator: Any, patterns: list[str], instance: Any, _schema: Any) -> Iterator[SchemaError]:
    if isinstance(instance, str) and any(_compiled(pattern).search(instance) for pattern in patterns):
        yield SchemaError(f"{instance!r} matches a forbidden pattern")


def _max_length(validator: Any, limit: int, instance: Any, _schema: Any) -> Iterator[SchemaError]:
    if validator.is_type(instance, "string") and utf16_length(instance) > limit:
        yield SchemaError(f"is longer than {limit} characters")


def _min_length(validator: Any, limit: int, instance: Any, _schema: Any) -> Iterator[SchemaError]:
    if validator.is_type(instance, "string") and utf16_length(instance) < limit:
        yield SchemaError(f"is shorter than {limit} characters")


_draft7_any_of = Draft7Validator.VALIDATORS["anyOf"]


def _any_of(validator: Any, branches: list[Any], instance: Any, schema: Any) -> Iterator[SchemaError]:
    """``anyOf`` that tries branches with a short-circuiting check before collecting errors.

    Same result as the standard keyword, but valid input (the common case) no longer
    builds every error of every failed branch, which halves the time to validate a
    style definition.
    """
    if any(validator.evolve(schema=branch).is_valid(instance) for branch in branches):
        return
    yield from _draft7_any_of(validator, branches, instance, schema)


_JsValidator = validators.extend(
    Draft7Validator,
    {"maxLength": _max_length, "minLength": _min_length, "anyOf": _any_of, "forbiddenPatterns": _forbidden},
)


@cache
def _schema_validator(name: str) -> Any:
    schema = json.loads(files("dicebear_schema").joinpath(name).read_text(encoding="utf-8"))
    return _JsValidator(_prepared(schema))


def _unknown_keys(error: SchemaError) -> list[str]:
    known = error.schema.get("properties", {})
    patterns = error.schema.get("patternProperties", {})
    return [key for key in error.instance if key not in known and not any(re.search(p, key) for p in patterns)]


def _details(error: SchemaError) -> Iterator[ErrorDetail]:
    if error.validator == "additionalProperties" and isinstance(error.instance, dict):
        for key in _unknown_keys(error):
            yield ErrorDetail(_pointer([*error.absolute_path, key]), "is not allowed here")
        return

    error = best_match([error])
    path = _pointer(error.absolute_path)
    instance = _short(error.instance)

    forbidden = f"{instance} contains something that is not allowed (scripts, remote URLs, CSS escapes)"
    messages: dict[str, Callable[[], str]] = {
        "pattern": lambda: f"{instance} does not have the expected format",
        "not": lambda: forbidden,
        "forbiddenPatterns": lambda: forbidden,
        "type": lambda: f"{instance} is not of type {error.validator_value!r}",
        "enum": lambda: f"{instance} is not one of {error.validator_value!r}",
        "anyOf": lambda: f"{instance} is not valid here",
        "oneOf": lambda: f"{instance} is not valid here",
        "required": lambda: error.message,
        "maxLength": lambda: f"{instance} {error.message}",
        "minLength": lambda: f"{instance} {error.message}",
    }
    factory = messages.get(str(error.validator))
    message = factory() if factory else str(error.message)
    yield ErrorDetail(path, message if len(message) <= 300 else message[:297] + "...")


_ErrorType = Union[type[OptionsValidationError], type[StyleValidationError]]


def _check_schema(name: str, value: Any, error_type: _ErrorType) -> None:
    errors = sorted(_schema_validator(name).iter_errors(value), key=lambda e: _pointer(e.absolute_path))
    if errors:
        raise error_type([detail for error in errors for detail in _details(error)])


def _plain_or_raise(value: Any, error_type: _ErrorType) -> Any:
    issues: list[ErrorDetail] = []
    plain = to_plain(value, issues)
    if issues:
        raise error_type(issues)
    return plain


# --- Options --------------------------------------------------------------------------------------


def validate_options(options: Any) -> dict[str, Any]:
    """Returns a plain copy of ``options`` or raises :class:`OptionsValidationError`."""
    plain = _plain_or_raise({} if options is None else options, OptionsValidationError)
    _check_schema("options.json", plain, OptionsValidationError)

    non_finite = _non_finite(plain)
    if non_finite is not None:
        raise OptionsValidationError([ErrorDetail(non_finite, "must be a finite number")])

    result: dict[str, Any] = plain
    return result


# --- Style definitions ----------------------------------------------------------------------------


def validate_definition(definition: Any) -> dict[str, Any]:
    """Returns a plain copy of ``definition`` or raises :class:`StyleValidationError`."""
    plain = _plain_or_raise(definition, StyleValidationError)
    _check_schema("definition.json", plain, StyleValidationError)

    for check in (_check_aliases, _check_hides, _check_component_cycles, _check_keyframes):
        issues = list(check(plain))
        if issues:
            raise StyleValidationError(issues)

    result: dict[str, Any] = plain
    return result


def _is_alias(component: Mapping[str, Any]) -> bool:
    return "extends" in component


def _check_aliases(definition: dict[str, Any]) -> Iterator[ErrorDetail]:
    """Every alias extends a base component of the same style."""
    components = definition.get("components", {})

    for name, component in components.items():
        if not _is_alias(component):
            continue
        target = component["extends"]
        path = f"/components/{name}/extends"
        if target not in components:
            yield ErrorDetail(path, f'references unknown component "{target}"')
        elif _is_alias(components[target]):
            yield ErrorDetail(path, f'references alias "{target}" — alias chains are not allowed')


def _check_hides(definition: dict[str, Any]) -> Iterator[ErrorDetail]:
    """``hides`` names known components, never the own one, and never forms chains."""
    components = definition.get("components", {})

    def reach(name: str) -> list[str]:
        if _is_alias(components[name]):
            return [name]
        return [name] + [alias for alias, data in components.items() if data.get("extends") == name]

    uses: list[tuple[str, str, str]] = []
    for hider, component in components.items():
        if _is_alias(component):
            continue
        for variant_name, variant in component["variants"].items():
            for index, target in enumerate(variant.get("hides", [])):
                path = f"/components/{hider}/variants/{variant_name}/hides/{index}"
                if target not in components:
                    yield ErrorDetail(path, f'references unknown component "{target}"')
                else:
                    uses.append((path, hider, target))

    hiding = {name for _, hider, _ in uses for name in reach(hider)}
    hidden = {name for _, _, target in uses for name in reach(target)}

    for path, hider, target in uses:
        own = reach(hider)
        reached = reach(target)
        if any(name in own for name in reached):
            yield ErrorDetail(path, f'hides "{target}", a component of its own')
        elif any(name in hiding for name in reached):
            yield ErrorDetail(path, f'hides "{target}", which hides components itself — chains are not allowed')
        elif any(name in hidden for name in own):
            yield ErrorDetail(path, f'belongs to "{hider}", which is hidden itself — chains are not allowed')


def _walk_elements(elements: list[dict[str, Any]], path: str) -> Iterator[tuple[dict[str, Any], str]]:
    for index, element in enumerate(elements):
        element_path = f"{path}/{index}"
        yield element, element_path
        yield from _walk_elements(element.get("children", []), f"{element_path}/children")


def _all_elements(definition: dict[str, Any]) -> Iterator[tuple[dict[str, Any], str]]:
    yield from _walk_elements(definition["canvas"]["elements"], "/canvas/elements")
    for name, component in definition.get("components", {}).items():
        if _is_alias(component):
            continue
        for variant_name, variant in component["variants"].items():
            yield from _walk_elements(variant["elements"], f"/components/{name}/variants/{variant_name}/elements")


def _check_component_cycles(definition: dict[str, Any]) -> Iterator[ErrorDetail]:
    """No component renders itself, directly or through other components (aliases count as their source)."""
    components = definition.get("components", {})
    references: dict[str, list[tuple[str, str, str]]] = {}

    for name, component in components.items():
        if _is_alias(component):
            continue
        found: list[tuple[str, str, str]] = []
        for variant_name, variant in component["variants"].items():
            for element, path in _walk_elements(
                variant["elements"], f"/components/{name}/variants/{variant_name}/elements"
            ):
                referenced = element.get("name")
                if element.get("type") == "component" and referenced in components:
                    source = components[referenced].get("extends", referenced)
                    found.append((str(referenced), str(source), path))
        references[name] = found

    on_stack: set[str] = set()
    done: set[str] = set()
    issues: list[ErrorDetail] = []

    def visit(name: str) -> None:
        on_stack.add(name)
        for referenced, source, path in references.get(name, []):
            if source in on_stack:
                issues.append(
                    ErrorDetail(
                        path,
                        f'references component "{referenced}", which leads back to "{source}" '
                        "— component cycles are not allowed",
                    )
                )
            elif source not in done:
                visit(source)
        on_stack.discard(name)
        done.add(name)

    for name in references:
        if name not in done:
            visit(name)

    yield from issues


def _check_keyframes(definition: dict[str, Any]) -> Iterator[ErrorDetail]:
    """Keyframes of every animation track are in strictly ascending ``at`` order."""
    for element, path in _all_elements(definition):
        for animation_index, animation in enumerate(element.get("animations", [])):
            for track_name, track in animation["tracks"].items():
                keyframes = track["keyframes"]
                for index in range(1, len(keyframes)):
                    if keyframes[index]["at"] <= keyframes[index - 1]["at"]:
                        yield ErrorDetail(
                            f"{path}/animations/{animation_index}/tracks/{track_name}/keyframes/{index}/at",
                            "must be greater than the previous keyframe",
                        )
