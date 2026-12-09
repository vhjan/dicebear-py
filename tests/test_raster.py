"""PNG, JPEG and WebP output (needs the "all" extra)."""

import builtins
import io
from pathlib import Path

import pytest

from dicebear import Avatar, Format, Options, RasterUnavailableError, styles

Image = pytest.importorskip("PIL.Image")
pytest.importorskip("resvg_py")

SIGNATURES = {Format.PNG: b"\x89PNG", Format.JPEG: b"\xff\xd8\xff", Format.WEBP: b"RIFF"}


@pytest.mark.parametrize("image_format", [Format.PNG, Format.JPEG, Format.WEBP])
def test_formats(image_format: Format) -> None:
    data = Avatar(styles.Lorelei, "x").to_bytes(image_format, size=48)
    assert data.startswith(SIGNATURES[image_format])
    assert Image.open(io.BytesIO(data)).size == (48, 48)


def test_size_defaults_to_options_then_256() -> None:
    assert Avatar(styles.Thumbs, "x", Options(size=40)).pillow().size == (40, 40)
    assert Avatar(styles.Thumbs, "x").pillow().size == (256, 256)


def test_jpeg_has_white_background() -> None:
    avatar = Avatar(styles.Initials, "x", Options(background_color=[]))
    image = Image.open(io.BytesIO(avatar.to_bytes("jpg", size=32)))
    assert image.mode == "RGB"
    assert image.getpixel((0, 0)) == pytest.approx((255, 255, 255), abs=2)


def test_save_picks_format_from_extension(tmp_path: Path) -> None:
    avatar = Avatar(styles.Thumbs, "x")
    for name, signature in [
        ("a.png", b"\x89PNG"),
        ("a.jpeg", b"\xff\xd8"),
        ("a.JPG", b"\xff\xd8"),
        ("a.webp", b"RIFF"),
    ]:
        assert avatar.save(tmp_path / name, size=16).read_bytes().startswith(signature)


def test_missing_extra_is_explained(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__

    def blocked(name: str, *args: object, **kwargs: object) -> object:
        if name == "resvg_py":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(RasterUnavailableError, match=r"dicebear\[all\]") as caught:
        Avatar(styles.Thumbs, "x").to_bytes("png")
    assert isinstance(caught.value, ImportError)
