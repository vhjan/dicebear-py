"""Avatar behaviour: output, files, equality and the global options."""

import dataclasses
import json
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote

import pytest

import dicebear
from dicebear import Animation, Avatar, Color, Format, Options, StyleDefinition, styles

from .conftest import FIXTURES


def test_same_input_same_svg() -> None:
    first = Avatar(styles.Bottts(eyes_variant="bulging"), seed="Jane", options=Options(size=64))
    second = Avatar(styles.Bottts(eyes_variant="bulging"), seed="Jane", options={"size": 64})
    assert first == second and hash(first) == hash(second)
    assert first.svg == second.svg == str(first) == first._repr_svg_()
    assert first.svg != Avatar(styles.Bottts, seed="John").svg
    assert 'width="64"' in first.svg


def test_style_class_and_definition_work_as_style() -> None:
    assert Avatar(styles.Thumbs, "x").svg == Avatar(styles.Thumbs(), "x").svg
    assert Avatar(StyleDefinition.builtin("thumbs"), "x").svg == Avatar(styles.Thumbs(), "x").svg
    with pytest.raises(TypeError):
        Avatar("thumbs", "x")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        Avatar(styles.Thumbs, "x", options=[("size", 3)])  # type: ignore[arg-type]


def test_avatars_are_immutable() -> None:
    avatar = Avatar(styles.Thumbs, "x")
    with pytest.raises(dataclasses.FrozenInstanceError):
        avatar.seed = "y"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        Options(size=3).size = 4  # type: ignore[misc]


def test_data_uri_and_json() -> None:
    avatar = Avatar(styles.Initials, "Jane Doe", Options(title="Jane & co"))
    uri = avatar.to_data_uri()
    assert uri.startswith("data:image/svg+xml;charset=utf-8,")
    assert unquote(uri.split(",", 1)[1]) == avatar.svg
    data = avatar.to_json()
    assert data["svg"] == avatar.svg
    assert json.loads(json.dumps(data))["options"]["title"] == "Jane & co"
    assert "<title>Jane &amp; co</title>" in avatar.svg


def test_colors_and_animations_expand_to_dicebear_keys() -> None:
    style = styles.Thumbs(
        shape_color=Color("ff0000", "00ff00", fill=["linear", "radial"], stops=(2, 3), angle=(0, 90), order="fixed"),
        blink_animation=Animation(speed=(0.5, 2), delay=1),
        sway_animation=False,
    )
    assert style.to_dict() == {
        "shapeColor": ["ff0000", "00ff00"],
        "shapeColorFill": ["linear", "radial"],
        "shapeColorFillStops": [2, 3],
        "shapeColorAngle": [0, 90],
        "shapeColorOrder": "fixed",
        "blinkAnimation": True,
        "blinkAnimationSpeed": [0.5, 2],
        "blinkAnimationDelay": 1,
        "swayAnimation": False,
    }
    assert Options(background_color=Color(fill="radial"), translate_x=(-5, 5)).to_dict() == {
        "translateX": [-5, 5],
        "backgroundColorFill": "radial",
    }


def test_transparent_background() -> None:
    assert "<rect" not in Avatar(styles.Initials, "x", Options(background_color=[])).svg.split("<g", 1)[0]


def test_repr_shows_only_what_is_set() -> None:
    assert repr(styles.Bottts(eyes_variant="bulging")) == "Bottts(eyes_variant='bulging')"
    assert repr(Options(size=3)) == "Options(size=3)"


def test_random() -> None:
    first, second = Avatar.random(), Avatar.random(styles.Thumbs, options=Options(size=16))
    assert first.svg.startswith("<svg") and first.seed
    assert isinstance(second.style, styles.Thumbs) and second.options.size == 16


def test_save_svg(tmp_path: Path) -> None:
    avatar = Avatar(styles.Thumbs, "x")
    assert avatar.save(tmp_path / "a.svg").read_text(encoding="utf-8") == avatar.svg
    assert avatar.save(tmp_path / "b") == tmp_path / "b.svg"
    assert avatar.save(tmp_path / "c.txt", format="svg").read_bytes() == avatar.to_bytes()
    with pytest.raises(ValueError, match="unknown image extension"):
        avatar.save(tmp_path / "d.gif")


@pytest.mark.parametrize(("value", "expected"), [("png", Format.PNG), ("JPG", Format.JPEG), (".webp", Format.WEBP)])
def test_format_aliases(value: str, expected: Format) -> None:
    assert Format(value) is expected
    assert str(expected) == expected.value


def test_view(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    path = Avatar(styles.Thumbs, "x").view()
    try:
        assert opened == [path.as_uri()] and path.read_text(encoding="utf-8").startswith("<svg")
    finally:
        path.unlink()


def test_versions() -> None:
    assert styles.STYLES_VERSION == metadata.version("dicebear-styles")
    assert dicebear.__version__.startswith("4.")


def test_generated_styles_are_up_to_date() -> None:
    script = Path(__file__).resolve().parent.parent / "scripts" / "generate_styles.py"
    result = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_every_style_renders_with_every_component() -> None:
    golden = json.loads((FIXTURES / "golden.json").read_text(encoding="utf-8"))
    assert sorted(golden["styles"]) == styles.names()
    for cls in styles.ALL:
        assert cls.meta().license
        assert Avatar(cls, "x").svg.startswith("<svg")
