"""Rendered SVGs and resolved options are byte-identical to every other DiceBear port."""

import functools
import json

import pytest

from dicebear._core import render
from dicebear._core.model import StyleModel
from dicebear._core.text import data_uri
from dicebear._core.validate import validate_definition, validate_options
from dicebear.errors import CircularColorReferenceError

from .conftest import PARITY, load_fixture

STYLE_NAMES = sorted(path.stem for path in (PARITY / "avatars").glob("*.json"))


@functools.cache
def _style(name):
    return StyleModel(validate_definition(load_fixture(f"styles/{name}.json")))


def _cases():
    for name in STYLE_NAMES:
        for case in load_fixture(f"avatars/{name}.json"):
            yield pytest.param(name, case, id=f"{name}/{case['id']}")


@pytest.mark.parametrize(("style_name", "case"), list(_cases()))
def test_avatar(style_name, case):
    rendered = render(_style(style_name), validate_options(case["options"]))

    assert rendered.svg == case["svg"]
    assert json.dumps(rendered.resolved) == json.dumps(case["resolvedOptions"])
    if "dataUri" in case:
        assert data_uri(rendered.svg) == case["dataUri"]


def _ill_formed():
    fixture = load_fixture("ill-formed-text.json")
    for index, case in enumerate(fixture["utf16"]):
        raw = b"".join(unit.to_bytes(2, "little") for unit in case["input"]).decode("utf-16-le", "surrogatepass")
        yield pytest.param(raw, case, id=f"utf16-{index}")
    for index, case in enumerate(fixture["utf8"]):
        yield pytest.param(bytes.fromhex(case["input"]).decode("utf-8", "replace"), case, id=f"utf8-{index}")


@pytest.mark.parametrize(("text", "case"), list(_ill_formed()))
def test_ill_formed_text(text, case):
    rendered = render(_style("initials"), validate_options({"seed": text, "title": text}))
    assert rendered.svg == case["svg"]


@pytest.mark.parametrize("case", load_fixture("validation.json")["circularColors"], ids=lambda case: case["id"])
def test_circular_colors(case):
    with pytest.raises(CircularColorReferenceError) as raised:
        render(StyleModel(case["style"]), validate_options(case["options"]))
    assert list(raised.value.chain) == case["chain"]
