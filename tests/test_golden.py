"""Every built-in style matches DiceBear's output (hashes made by scripts/make_golden.py)."""

import hashlib
import json
from importlib import metadata

import pytest

from dicebear import Avatar

from .conftest import FIXTURES

GOLDEN = json.loads((FIXTURES / "golden.json").read_text(encoding="utf-8"))
CASES = [
    pytest.param(style, case, id=f"{style}-{index}")
    for style, cases in GOLDEN["styles"].items()
    for index, case in enumerate(cases)
]


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_golden_matches_installed_styles() -> None:
    assert GOLDEN["styles_version"] == metadata.version("dicebear-styles")


@pytest.mark.parametrize(("style", "case"), CASES)
def test_golden(style: str, case: dict) -> None:
    avatar = Avatar.from_dict({"style": style, "seed": case["seed"], "options": case["options"]})
    svg = avatar.svg
    assert (len(svg), _sha256(svg)) == (case["svg_length"], case["svg_sha256"])
    assert _sha256(json.dumps(avatar.to_json()["options"])) == case["resolved_sha256"]
