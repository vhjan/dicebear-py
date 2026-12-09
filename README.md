# DiceBear for Python
![Downloads](https://static.pepy.tech/personalized-badge/dicebear?period=total&units=international_system&left_color=grey&right_color=blue&left_text=Downloads)
![Downloads](https://static.pepy.tech/personalized-badge/dicebear?period=month&units=international_system&left_color=grey&right_color=orange&left_text=Downloads/Month) \
![PyPI](https://img.shields.io/pypi/v/dicebear)
![GitHub issues](https://img.shields.io/github/issues/vhjan/dicebear-py)
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/dicebear)
![GitHub](https://img.shields.io/github/license/vhjan/dicebear-py)
![Maintenance](https://img.shields.io/maintenance/yes/2026)
![PyPI - Status](https://img.shields.io/pypi/status/dicebear)

[`dicebear`](https://pypi.org/project/dicebear/) creates [DiceBear](https://www.dicebear.com) avatars in Python:
**offline, typed and plug-and-play**. Every official style is a class with autocompletion for its options, and
the output is byte-for-byte the same as DiceBear's own libraries.

* No network: avatars are rendered locally from DiceBear's style definitions.
* Typed: `styles.Adventurer(hair_variant="long01")`. Your editor completes the options and their values, and
  every value is validated at runtime too.
* Dynamic: pick styles and options by name, from JSON or a form: `styles.get("pixel-art")`, `Avatar.from_dict(...)`.
* Your own styles: render any DiceBear style definition, or generate a typed class for it.
* SVG, PNG, JPEG and WebP.

> **Upgrading from 3.x?** Version 4 is a rewrite. See the [migration guide](https://dicebear.vhjan.me/migration).

## Install

```shell
pip install -U dicebear          # SVG output
pip install -U "dicebear[all]"   # also PNG, JPEG and WebP
```

## Usage

```python
from dicebear import Avatar, Color, Options, styles

avatar = Avatar(
    styles.Adventurer(hair_variant=["long01", "short02"], glasses_probability=0, hair_color=Color("ac6511", "cb6820")),
    seed="Jane Doe",
    options=Options(size=128, background_color="b6e3f4", border_radius=50),
)

avatar.svg                    # the SVG markup
avatar.to_data_uri()          # for <img src="...">
avatar.save("jane.svg")
avatar.save("jane.png")       # PNG, JPEG and WebP need dicebear[all]
avatar.pillow()               # a PIL.Image.Image

Avatar(styles.Bottts, seed="John")   # a style class works too: all defaults
```

The same seed and options always give the same avatar.

### Choose styles and options at runtime

```python
from dicebear import Avatar, OptionsValidationError, styles

styles.names()                    # ['adventurer', 'adventurer-neutral', ...]
Style = styles.get("pixel-art")   # also "pixel_art" or "PixelArt"
Style.describe()                  # components, variants, colors and options, JSON-serializable

try:
    avatar = Avatar.from_dict({"style": "bottts", "seed": "John", "options": {"eyesVariant": "bulging", "size": 64}})
except OptionsValidationError as error:
    print(error.errors)           # every problem, with "did you mean" suggestions

avatar.to_dict()                  # store it, and rebuild it later with Avatar.from_dict
```

### Your own styles

```python
from dicebear import Avatar, CustomStyle, StyleDefinition

mine = StyleDefinition.from_file("my-style.json")   # validated against DiceBear's schema
Avatar(CustomStyle(mine, hair_variant="long", skin_color="ffcc00"), seed="Jane")
```

Or generate a typed class for it: `python -m dicebear generate my-style.json -o my_style.py`.

## Documentation

Find everything at **https://dicebear.vhjan.me/**: [quick start](https://dicebear.vhjan.me/start/quick-start),
[customization](https://dicebear.vhjan.me/start/customization), [dynamic usage](https://dicebear.vhjan.me/start/dynamic-usage),
[custom styles](https://dicebear.vhjan.me/start/custom-styles) and the [changelog](https://dicebear.vhjan.me/changelog).

## Useful links
* Official DiceBear: [https://www.dicebear.com/](https://www.dicebear.com/)
* PyPI: [https://pypi.org/project/dicebear/](https://pypi.org/project/dicebear/)
* Docs: [https://dicebear.vhjan.me/](https://dicebear.vhjan.me/)
* GitHub: [https://github.com/vhjan/dicebear-py](https://github.com/vhjan/dicebear-py)
* Golang package: [https://github.com/vhjan/dicebear-go](https://github.com/vhjan/dicebear-go)
* JS/TS library: [https://github.com/dicebear/dicebear](https://github.com/dicebear/dicebear)

## Credits and licenses
Special thanks to [DiceBear](https://github.com/dicebear) ([Florian Körner](https://github.com/FlorianKoerner)) and
to [all artists](https://www.dicebear.com/licenses) who created these styles!

The avatar styles have their own licenses, and some (such as CC BY 4.0) require attribution. Every SVG
embeds its style's license, and `styles.Adventurer.meta().attribution` gives a ready-made credit line.

This package is MIT licensed ([license](https://dicebear.vhjan.me/license)). Its rendering engine is an independent
implementation, verified against DiceBear's published test fixtures. Disclaimer: this repository and its owner are
not affiliated with DiceBear.
