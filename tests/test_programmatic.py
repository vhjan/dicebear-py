"""Untyped access (names, dicts, JSON) is first-class and validated like typed access."""

import dataclasses
import json

import pytest

from dicebear import (
    Avatar,
    Color,
    CustomStyle,
    Options,
    OptionsValidationError,
    StyleDefinition,
    UnknownStyleError,
    styles,
)


@pytest.mark.parametrize("name", ["pixel-art", "pixel_art", "PixelArt", "PIXEL-ART"])
def test_get_accepts_every_spelling(name: str) -> None:
    assert styles.get(name) is styles.PixelArt


def test_get_unknown_suggests() -> None:
    with pytest.raises(UnknownStyleError) as caught:
        styles.get("botts")
    assert isinstance(caught.value, LookupError)
    assert "bottts" in str(caught.value)


def test_names_and_all_agree() -> None:
    assert styles.names() == [cls.name for cls in styles.ALL]
    assert len(styles.names()) == 69
    assert styles.names() == sorted(styles.names())


def test_from_dict_snake_and_camel_render_like_typed() -> None:
    typed = Avatar(
        styles.Adventurer(
            hair_variant=["long01", "short02"], glasses_probability=0, hair_color=Color("ff0000", fill="linear")
        ),
        seed="Jane",
        options=Options(size=64, border_radius=50),
    )
    camel = Avatar.from_dict(
        {
            "style": "adventurer",
            "seed": "Jane",
            "options": {
                "hairVariant": ["long01", "short02"],
                "glassesProbability": 0,
                "hairColor": ["ff0000"],
                "hairColorFill": "linear",
                "size": 64,
                "borderRadius": 50,
            },
        }
    )
    snake = Avatar.from_dict(
        {
            "style": "Adventurer",
            "seed": "Jane",
            "options": {
                "hair_variant": ["long01", "short02"],
                "glasses_probability": 0,
                "hair_color": "ff0000",
                "hair_color_fill": "linear",
                "size": 64,
                "border_radius": 50,
            },
        }
    )
    assert typed.svg == camel.svg == snake.svg
    assert typed == camel


def test_to_dict_round_trip_is_json() -> None:
    avatar = Avatar(
        styles.Thumbs(
            shape_color=Color("ff0000", "00ff00", angle=(0, 90)), eyes_variant={"variant01": 2, "variant02": 1}
        ),
        seed="x",
        options={"animation": True, "background_color": []},
    )
    stored = json.loads(json.dumps(avatar.to_dict()))
    assert Avatar.from_dict(stored).svg == avatar.svg


def test_every_problem_is_reported() -> None:
    with pytest.raises(OptionsValidationError) as caught:
        styles.Adventurer.from_dict({"hair_variant": "lng01", "glasses_probability": 300, "hairColour": "fff"})
    paths = sorted(detail.path for detail in caught.value.errors)
    assert paths == ["/glasses_probability", "/hair_colour", "/hair_variant"]
    messages = " ".join(detail.message for detail in caught.value.errors)
    assert "'long01'" in messages and "'hair_color'" in messages
    assert isinstance(caught.value, ValueError)


def test_global_option_errors_use_python_names() -> None:
    with pytest.raises(OptionsValidationError) as caught:
        Options.from_dict({"borderRadius": 80, "flip": "sideways", "randomizeIds": True})
    assert sorted(detail.path for detail in caught.value.errors) == ["/border_radius", "/flip", "/randomize_ids"]
    assert "'id_randomization'" in str(caught.value)


def test_avatar_from_dict_reports_style_and_global_problems_together() -> None:
    with pytest.raises(OptionsValidationError) as caught:
        Avatar.from_dict({"style": "bottts", "seed": "x", "options": {"size": 0, "eyesVariant": "nope", "wings": 1}})
    assert [detail.path for detail in caught.value.errors] == ["/eyes_variant", "/size", "/wings"]


def test_typed_fields_are_validated_at_runtime() -> None:
    with pytest.raises(OptionsValidationError, match="not a known variant"):
        styles.Bottts(eyes_variant="nope")  # type: ignore[arg-type]
    with pytest.raises(OptionsValidationError):
        Options(size="big")  # type: ignore[arg-type]
    with pytest.raises(OptionsValidationError, match="finite"):
        Options(rotate=float("nan"))
    with pytest.raises(OptionsValidationError):
        Avatar(styles.Bottts, seed=5)  # type: ignore[arg-type]


def test_replace_revalidates() -> None:
    style = styles.Bottts(eyes_variant="bulging")
    assert dataclasses.replace(style, eyes_variant="frame1").eyes_variant == "frame1"
    with pytest.raises(OptionsValidationError):
        dataclasses.replace(style, eyes_variant="nope")  # type: ignore[arg-type]


def test_avatar_from_dict_rejects_unknown_style_and_non_mappings() -> None:
    with pytest.raises(UnknownStyleError):
        Avatar.from_dict({"style": "nope", "seed": "x"})
    with pytest.raises(TypeError):
        Avatar.from_dict("adventurer")  # type: ignore[arg-type]


def test_describe_is_json_and_lists_real_names() -> None:
    described = styles.Adventurer.describe()
    json.dumps(described)
    assert described["name"] == "adventurer"
    assert "long01" in described["components"]["hair"]["variants"]
    assert described["options"]["hair_variant"]["key"] == "hairVariant"
    assert set(styles.Adventurer.describe()["options"]) >= {"hair_variant", "hair_color", "hair_color_fill"}
    assert Options.describe()["border_radius"] == {"key": "borderRadius", "type": "range", "min": 0, "max": 50}
    json.dumps(Options.describe())


def test_describe_returns_copies() -> None:
    styles.Thumbs.describe()["components"]["eyes"]["variants"].clear()
    StyleDefinition.builtin("thumbs").describe()["eyesVariant"]["values"].clear()
    assert styles.Thumbs.describe()["components"]["eyes"]["variants"]


def test_custom_style_by_name_matches_typed_class() -> None:
    untyped = CustomStyle(StyleDefinition.builtin("lorelei"), hair_variant="variant10", hairColor=["123456"])
    typed = styles.Lorelei(hair_variant="variant10", hair_color=["123456"])
    assert Avatar(untyped, "x").svg == Avatar(typed, "x").svg
    with pytest.raises(OptionsValidationError, match="not an option"):
        CustomStyle(StyleDefinition.builtin("lorelei"), wings_variant="big")


def test_every_generated_class_matches_its_descriptor() -> None:
    for cls in styles.ALL:
        descriptor = cls.definition().describe()
        for field, key in cls._keys.items():
            assert key in descriptor, (cls.name, field)
        expected = {k for k in descriptor if k.endswith(("Variant", "Probability", "Animation"))}
        expected |= {k for k in descriptor if k.endswith("Color") and k != "backgroundColor"}
        assert set(cls._keys.values()) == expected, cls.name
