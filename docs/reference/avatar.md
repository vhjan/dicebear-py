---
description: An avatar is a style, a seed and options, rendered locally.
---

# Avatar

```python
from dicebear import Avatar, Format
```

## `Avatar`

```python
Avatar(style, seed="", options=None)
```

An immutable avatar. Its options are validated when it is created; the SVG is rendered the first time you use it, then kept. Avatars with the same style, seed and options are equal and draw the same image.

| Parameter | Type | |
| --- | --- | --- |
| `style` | a style instance, a style class, a [`CustomStyle`](styles.md#customstyle) or a [`StyleDefinition`](styles.md#styledefinition) | A class or definition alone means all defaults. |
| `seed` | `str` | Any text; the same seed gives the same avatar. |
| `options` | [`Options`](options.md#options), a mapping, or `None` | A mapping goes through [`Options.from_dict`](options.md#options). |

Raises [`OptionsValidationError`](errors.md#optionsvalidationerror) for invalid options, and `TypeError` for arguments of the wrong kind.

### Attributes

* `style`, `seed`, `options`: what the avatar was made of.
* `definition`: the [`StyleDefinition`](styles.md#styledefinition) it draws.
* `svg`: the SVG markup. `str(avatar)` returns it too, and Jupyter displays it.

### Methods

#### `to_data_uri() -> str`

A `data:image/svg+xml` URI for `<img src>` or CSS `url()`.

#### `to_bytes(format="svg", *, size=None) -> bytes`

The image as bytes. `format` is a [`Format`](#format) or its name. Raster images are `size` pixels square (default: `options.size`, else 256). PNG, JPEG and WebP need `dicebear[all]`, otherwise [`RasterUnavailableError`](errors.md#rasterunavailableerror).

#### `save(path, format=None, *, size=None) -> Path`

Writes the image and returns its path. The format follows the extension unless given; without an extension an SVG is written and `.svg` appended. An unknown extension raises `ValueError`.

#### `pillow(*, size=None) -> PIL.Image.Image`

The avatar as a Pillow image in RGBA mode. Needs `dicebear[all]`.

#### `view() -> Path`

Writes the SVG to a temporary file, opens it in your browser and returns the file.

#### `to_dict() -> dict`

`{"style", "seed", "options"}` with DiceBear's option names, JSON-serializable. [`from_dict`](#from_dict) rebuilds the same avatar.

#### `to_json() -> dict`

DiceBear's format: `{"svg": ..., "options": ...}`, where `options` holds every value the seed picked.

### Class methods

#### `from_dict`

```python
Avatar.from_dict(data, *, style=None)
```

Builds an avatar from `{"style": name, "seed": ..., "options": {...}}`, such as the output of `to_dict()`, JSON or form data. `options` is one flat mapping with snake_case or camelCase keys. For your own styles pass `style=` (a `StyleDefinition` or a generated class) and leave out `data["style"]`. Every problem with the options is reported at once.

#### `random`

```python
Avatar.random(style=None, *, options=None)
```

An avatar with a random seed, and a random built-in style unless you give one.

## `Format`

```python
class Format(str, Enum):
    SVG = "svg"
    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"
```

Wherever a format is accepted, its name works too (`"png"`, `"PNG"`, `".png"`); `"jpg"` means JPEG.
