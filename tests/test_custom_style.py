"""Your own style definitions work exactly like the built-in ones."""

import functools
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dicebear import (
    Avatar,
    CustomStyle,
    OptionsValidationError,
    Style,
    StyleDefinition,
    StyleValidationError,
)
from dicebear._codegen import class_name, module_name
from dicebear.definition import builtin_style_names

from .conftest import PARITY

AVATAR_CASES = [
    pytest.param(path.stem, case, id=f"{path.stem}-{case['id']}")
    for path in sorted((PARITY / "avatars").glob("*.json"))
    for case in json.loads(path.read_text(encoding="utf-8"))
]


@functools.cache
def _definition(style: str) -> StyleDefinition:
    return StyleDefinition.from_file(PARITY / "styles" / f"{style}.json")


# DiceBear ignores options and variant names a style does not have; these fixtures test that.
# The public API rejects them instead, with "did you mean" suggestions (the engine itself
# still renders them like DiceBear, see test_parity_avatars.py).
UNKNOWN_TO_THE_STYLE = {
    "declarative-named-unknown": "/bounce_animation",
    "declarative-named-speed-unknown": "/bounce_animation_speed",
    "glass-shape-variants": "/shape1_variant",
    "glass-shape1-probability-zero": "/shape1_probability",
    "initials-variant-double": "/initials_variant",
    "initials-variant-single": "/initials_variant",
    "thumbs-eyes-mouth-variant": "/eyes_variant",
}


@pytest.mark.parametrize(("style", "case"), AVATAR_CASES)
def test_parity_through_public_api(style: str, case: dict) -> None:
    """DiceBear's avatar fixtures, rendered via from_file + Avatar.from_dict."""
    options = dict(case["options"])
    seed = options.pop("seed", "")
    data = {"seed": seed, "options": options}

    rejected = UNKNOWN_TO_THE_STYLE.get(f"{style}-{case['id']}")
    if rejected:
        with pytest.raises(OptionsValidationError) as caught:
            Avatar.from_dict(data, style=_definition(style))
        assert rejected in {detail.path for detail in caught.value.errors}
        return

    avatar = Avatar.from_dict(data, style=_definition(style))
    assert avatar.svg == case["svg"]
    if "dataUri" in case:
        assert avatar.to_data_uri() == case["dataUri"]


def test_loaders_agree() -> None:
    path = PARITY / "styles" / "thumbs.json"
    text = path.read_text(encoding="utf-8")
    from_file = StyleDefinition.from_file(path)
    from_json = StyleDefinition.from_json(text, name="thumbs")
    from_dict = StyleDefinition.from_dict(json.loads(text), name="thumbs")
    assert from_file.name == from_json.name == from_dict.name == "thumbs"
    assert from_file.to_dict() == from_json.to_dict() == from_dict.to_dict()
    assert Avatar(from_file, "x").svg == Avatar(from_dict, "x").svg == Avatar(CustomStyle(path), "x").svg


def test_definition_is_immutable() -> None:
    data = json.loads((PARITY / "styles" / "thumbs.json").read_text(encoding="utf-8"))
    definition = StyleDefinition.from_dict(data)
    before = Avatar(definition, "x").svg
    data["canvas"]["width"] = 1
    definition.to_dict()["canvas"]["width"] = 1
    assert Avatar(definition, "y").svg != before
    assert Avatar(definition, "x").svg == before


def test_invalid_definitions_list_every_problem() -> None:
    with pytest.raises(StyleValidationError) as caught:
        StyleDefinition.from_dict({"canvas": {"width": -1, "elements": []}, "bogus": True})
    assert isinstance(caught.value, ValueError)
    paths = {detail.path for detail in caught.value.errors}
    assert "/bogus" in paths and len(caught.value.errors) >= 2

    with pytest.raises(StyleValidationError, match="not valid JSON"):
        StyleDefinition.from_json("{nope")


def test_scripts_are_rejected() -> None:
    data = json.loads((PARITY / "styles" / "thumbs.json").read_text(encoding="utf-8"))
    data["canvas"]["elements"].append({"type": "element", "name": "script", "children": []})
    with pytest.raises(StyleValidationError):
        StyleDefinition.from_dict(data)


def test_custom_style_options_are_checked() -> None:
    definition = StyleDefinition.from_file(PARITY / "styles" / "thumbs.json")
    with pytest.raises(OptionsValidationError) as caught:
        CustomStyle(definition, eyes_variant="variant99", hats_variant="x", eyes_probability=101)
    assert [detail.path for detail in caught.value.errors] == ["/eyes_probability", "/eyes_variant", "/hats_variant"]


def test_describe_custom_definition() -> None:
    definition = StyleDefinition.from_file(PARITY / "styles" / "thumbs.json")
    described = CustomStyle(definition).describe()
    json.dumps(described)
    assert described["name"] == "thumbs"
    assert described["components"]["eyes"]["variants"]


def test_all_builtin_definitions_are_valid() -> None:
    names = builtin_style_names()
    assert len(names) == 69
    for name in names:
        StyleDefinition.from_dict(StyleDefinition.builtin(name).to_dict(), name)


def test_generate_cli(tmp_path: Path) -> None:
    source = tmp_path / "defs" / "my-thumbs.json"
    source.parent.mkdir()
    shutil.copy(PARITY / "styles" / "thumbs.json", source)
    output = tmp_path / "pkg" / "my_thumbs.py"
    output.parent.mkdir()

    result = subprocess.run(
        [sys.executable, "-m", "dicebear", "generate", str(source), "-o", str(output)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    code = output.read_text(encoding="utf-8")
    assert '_definition_file: ClassVar[str | None] = "../defs/my-thumbs.json"' in code

    spec = importlib.util.spec_from_file_location("my_thumbs", output)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["my_thumbs"] = module
    try:
        spec.loader.exec_module(module)
        cls = module.MyThumbs
        assert issubclass(cls, Style) and cls.name == "my-thumbs"
        typed = Avatar(cls(eyes_variant="variant02"), "x")
        untyped = Avatar(CustomStyle(source, eyes_variant="variant02"), "x")
        assert typed.svg == untyped.svg
        assert Avatar.from_dict(typed.to_dict(), style=cls).svg == typed.svg
        with pytest.raises(OptionsValidationError):
            cls(eyes_variant="variant99")
    finally:
        del sys.modules["my_thumbs"]


def test_generate_cli_reports_invalid_definitions(tmp_path: Path) -> None:
    source = tmp_path / "broken.json"
    source.write_text('{"canvas": {}}', encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "dicebear", "generate", str(source)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 1
    assert "invalid style definition" in result.stderr
    assert not (tmp_path / "broken.py").exists()


@pytest.mark.parametrize(
    ("name", "cls", "module"),
    [("pixel-art", "PixelArt", "pixel_art"), ("gaze-3d", "Gaze3d", "gaze_3d"), ("8bit", "Style8bit", None)],
)
def test_names(name: str, cls: str, module: str | None) -> None:
    assert class_name(name) == cls
    if module is None:
        with pytest.raises(ValueError):
            module_name(name)
    else:
        assert module_name(name) == module
