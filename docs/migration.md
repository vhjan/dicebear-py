---
description: Upgrade from dicebear 3.x (the API wrapper) to 4.0 (local rendering).
---

# 🧳 Migrating from 3.x to 4.0

## Why 4.0 changed

Up to 3.x, this package was a wrapper around DiceBear's hosted API: every avatar was an HTTP request to `api.dicebear.com`. DiceBear 11 moved to **local rendering**: styles are published as data, and avatars are drawn on your own machine. Version 4 follows that:

* **No internet connection**, no rate limits, no latency: an avatar takes about a millisecond.
* **Same output** as DiceBear's own libraries, byte for byte.
* **69 styles** instead of 31, all with typed options and autocompletion.
* **Your own styles** can be rendered too.
* No telemetry: the optional usage statistics are gone.

Because almost every name changed, 4.0 is a clean break: there are no compatibility aliases. This page lists every change.

{% hint style="info" %}
Not ready to migrate? Pin the old version: `pip install "dicebear<4"`. Note that it depends on DiceBear's hosted API.
{% endhint %}

## Installing

```shell
pip install -U dicebear          # SVG
pip install -U "dicebear[all]"   # also PNG, JPEG, WebP and pillow()
```

`requests` is no longer needed. Pillow is now part of the `all` extra.

## Before and after

{% tabs %}
{% tab title="3.x" %}
```python
from dicebear import DAvatar, DStyle, DOptions, DColor, DFormat

av = DAvatar(
    style=DStyle.pixel_art,
    seed="John Apple",
    options=DOptions(backgroundColor=DColor("00ddd0"), rotate=90),
)
print(av.url_svg)
av.edit(extra_options=DOptions(backgroundColor=DColor("000000")))
av.customise(blank_options={"face": "variant04"})
av.save(location=None, file_name="dicebear_avatar", file_format=DFormat.png, overwrite=True)
img = av.pillow()
```
{% endtab %}

{% tab title="4.0" %}
```python
import dataclasses
from dicebear import Avatar, Options, styles

av = Avatar(
    styles.PixelArt,
    seed="John Apple",
    options=Options(background_color="00ddd0", rotate=90),
)
print(av.svg)
av = dataclasses.replace(av, options=dataclasses.replace(av.options, background_color="000000"))
av = Avatar(styles.PixelArt(glasses_variant="dark01"), seed=av.seed, options=av.options)
av.save("dicebear_avatar.png")
img = av.pillow()
```
{% endtab %}
{% endtabs %}

## Renamed and replaced

| 3.x | 4.0 |
| --- | --- |
| `DAvatar(style, seed, options, customisations)` | [`Avatar(style, seed, options)`](reference/avatar.md); the style carries its own options: `Avatar(styles.Bottts(eyes_variant="bulging"), seed=...)` |
| `DStyle.pixel_art`, `DStyle.from_str("pixel-art")` | `styles.PixelArt`, `styles.get("pixel-art")` |
| `DStyle.list`, `DStyle.random()` | `styles.names()` / `styles.ALL`, `random.choice(styles.ALL)` |
| `DStyle.get_schema(style)`, `av.schema` | `styles.PixelArt.describe()` (offline, JSON-serializable) |
| `DOptions(backgroundColor=..., ...)` | [`Options(background_color=..., ...)`](reference/options.md): snake_case names |
| `DColor("ff0000")`, `DColor(["ff0000", "00ff00"])` | `"ff0000"`, `["ff0000", "00ff00"]` or [`Color("ff0000", "00ff00", fill="linear")`](reference/options.md#color) |
| `DColor.random()` | Leave the color out: the seed picks from the style's palette. |
| `DFormat.png` | `Format.PNG`, or simply `"png"` |
| customisations dict (`{"face": "variant04"}`) | style arguments: `styles.PixelArt(glasses_variant="dark01")`, validated and typed |
| `av.edit(...)`, `av.customise(...)` | Avatars are immutable: `dataclasses.replace(...)` or create a new `Avatar` |
| `av.text()` | `av.svg` or `str(av)` |
| `av.bytes(DFormat.png)` (a `BytesIO`) | `av.to_bytes("png")` (`bytes`; wrap in `io.BytesIO` if needed) |
| `av.save(location, file_name, file_format, overwrite, open_after_save)` | `av.save("folder/name.png")`: always overwrites; returns the path |
| `av.view()`, `av.open(use_pil=True)` | `av.view()` (opens the SVG in your browser) or `av.pillow().show()` |
| `create_avatar(style, seed, options, customisations)` | `Avatar(...)`, or [`Avatar.from_dict(...)`](start/dynamic-usage.md#build-from-data) for untyped input |
| `create_random()` | `Avatar.random()` |
| `bulk_create(style, amount)` | `[Avatar.random(style) for _ in range(amount)]` |

## Removed

* **URLs** (`url_svg`, `url_png`, ...): nothing is hosted anymore. Use `av.to_data_uri()` for an `<img src>`, or serve `av.to_bytes()` yourself (see [Saving & converting](start/saving.md#serving-avatars-from-a-web-app)).
* **AVIF** and **JSON** formats. For DiceBear's JSON output use `av.to_json()`.
* **Caching** (`save_to_cache`): rendering is local and fast.
* **Usage statistics** (`ENABLE_PYTHON_DICEBEAR_USAGE_STATS`).
* `API_VERSION` and the `metadata` module: use `styles.STYLES_VERSION` and `styles.X.meta()`.

## Option changes (DiceBear 10 → 11)

DiceBear 11 changed several options. Python names are snake_case versions of DiceBear's names.

| DiceBear 10 (3.x) | 4.0 |
| --- | --- |
| `radius` | `border_radius` |
| `randomizeIds` | `id_randomization` |
| `backgroundType=["gradientLinear"]` | `background_color=Color(..., fill="linear")` |
| `backgroundRotation` | `background_color=Color(..., angle=...)` |
| `backgroundColor=DColor("transparent")` | `background_color=[]` (or leave it out where the style has no background) |
| `flip=True` | `flip="horizontal"` (also `"vertical"`, `"both"`) |
| `scale=100` (percent) | `scale=1` (a factor, `0` to `10`) |
| `size` up to 256 | `size` up to 4096; without it the SVG scales to its container |
| style options such as `hair=["long01"]` | `hair_variant=["long01"]`, `hairProbability` → `hair_probability`, `hairColor` → `hair_color` |

New options: `title`, `font_family`, `font_weight`, `tags`, color fills, gradients and animations. See [Customization](start/customization.md).

## Errors

| 3.x | 4.0 |
| --- | --- |
| `IncorrectColor`, `InvalidOption` | [`OptionsValidationError`](reference/errors.md#optionsvalidationerror) (a `ValueError`), listing every problem |
| `HTTPError` | gone: nothing goes over the network |
| `PILError`, `ImageError`, ... | [`RasterUnavailableError`](reference/errors.md#rasterunavailableerror) (an `ImportError`) when `dicebear[all]` is missing |

All errors now derive from `dicebear.DiceBearError`.

## Avatars look different

DiceBear 11 changed how a seed picks values and updated several styles, so the same seed can give a different avatar than in 3.x. If you stored customisations, check their variant names against `styles.X.describe()`: unknown names raise an error with suggestions instead of being ignored.
