---
description: Get an avatar as SVG, PNG, JPEG or WebP, as text, bytes, a file or a Pillow image.
---

# 💾 Saving & converting

## SVG

SVG needs nothing extra and keeps animations.

```python
from dicebear import Avatar, styles

avatar = Avatar(styles.Bottts, seed="John")

avatar.svg               # the markup, a str (str(avatar) gives the same)
avatar.to_data_uri()     # 'data:image/svg+xml;charset=utf-8,...' for <img src> or CSS url()
avatar.to_bytes()        # UTF-8 bytes
avatar.save("john.svg")  # returns the Path it wrote
```

In a Jupyter notebook, an avatar displays itself.

## PNG, JPEG and WebP

Raster formats need the `all` extra, which adds [resvg-py](https://pypi.org/project/resvg-py/) (the SVG renderer) and [Pillow](https://pypi.org/project/pillow/):

```shell
pip install -U "dicebear[all]"
```

Without it, these methods raise [`RasterUnavailableError`](../reference/errors.md#rasterunavailableerror), an `ImportError` that tells you what to install.

```python
from dicebear import Format

avatar.save("john.png")                    # the format follows the extension
avatar.save("john.jpg", size=512)          # jpg and jpeg both work
avatar.save("avatar", format=Format.WEBP)  # or give it: "png", "jpeg", "webp", "svg"
data = avatar.to_bytes("png", size=128)    # e.g. for an HTTP response
image = avatar.pillow()                    # a PIL.Image.Image in RGBA mode
```

* The image is `size` pixels square. Without `size`, it uses [`Options.size`](../reference/options.md), or 256.
* JPEG has no transparency, so the avatar is drawn on white. Use PNG or WebP to keep a transparent background.
* Animations only play in SVG; raster images show the first frame.

## Viewing

```python
avatar.view()  # writes a temporary SVG and opens it in your browser
```

## Serving avatars from a web app

Avatars are deterministic, so you can render them on request and let browsers cache them:

```python
from dicebear import Avatar, styles

def avatar_response(user_id: str) -> tuple[bytes, str]:
    avatar = Avatar(styles.Thumbs, seed=user_id)
    return avatar.to_bytes(), "image/svg+xml"
```

To let users choose their style and options, see [Dynamic usage](dynamic-usage.md).
