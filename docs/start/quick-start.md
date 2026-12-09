---
description: Install dicebear and create your first avatar in a minute.
---

# 🚀 Quick Start

## Installing

```shell
pip install -U dicebear
```

For PNG, JPEG and WebP output (and [`Avatar.pillow()`](../reference/avatar.md#pillow)), install the `all` extra. It adds [resvg-py](https://pypi.org/project/resvg-py/) and [Pillow](https://pypi.org/project/pillow/):

```shell
pip install -U "dicebear[all]"
```

Python 3.10 or newer is required. No internet connection is needed: avatars are drawn on your machine.

## Your first avatar

```python
from dicebear import Avatar, styles

avatar = Avatar(styles.Bottts, seed="John")
avatar.save("john.svg")
```

An avatar is a **style**, a **seed** and optional **options**. The seed is any text, such as a user name or id: the same seed always gives the same avatar, so you don't need to store the image.

## Customizing

Every style is a class in `dicebear.styles`. Its keyword arguments are the parts of that style. Your editor completes them, including the allowed values:

```python
from dicebear import Avatar, Color, Options, styles

avatar = Avatar(
    styles.Adventurer(
        hair_variant=["long01", "short02"],  # the seed picks one of these
        glasses_probability=0,               # never glasses
        hair_color=Color("ac6511", "cb6820"),
    ),
    seed="Jane",
    options=Options(size=128, background_color="b6e3f4", border_radius=50),
)
```

[`Options`](../reference/options.md) holds the options every style understands: size, background, rotation, flipping and more. See [Customization](customization.md) for everything you can change.

## Getting the image

```python
avatar.svg                        # the SVG markup (str(avatar) too)
avatar.to_data_uri()              # data:image/svg+xml;... for <img src="...">
avatar.save("jane.png")           # the format follows the extension
avatar.to_bytes("webp", size=64)  # bytes, e.g. for an HTTP response
avatar.pillow()                   # a PIL.Image.Image
avatar.view()                     # open it in your browser
```

See [Saving & converting](saving.md) for the details.

## Next steps

* [Customization](customization.md): every style and option.
* [Dynamic usage](dynamic-usage.md): let your users pick styles and options, store and rebuild avatars, validate input.
* [Custom styles](custom-styles.md): render your own style definitions.
* Coming from version 3? Read the [migration guide](../migration.md).
