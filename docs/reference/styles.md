---
description: The typed style classes, finding styles by name, and style definitions.
---

# Styles

```python
from dicebear import CustomStyle, StyleDefinition, styles
```

## The style classes

`dicebear.styles` has one class per official style: `styles.Adventurer`, `styles.PixelArt`, ... (see the [list](../start/customization.md#styles)). Each is an immutable dataclass with keyword-only arguments for that style's parts, colors and animations, typed with the exact variant names. Arguments are validated at runtime too.

```python
styles.Adventurer(hair_variant="long01", glasses_probability=0)
```

Every class (and [`CustomStyle`](#customstyle)) has:

| Member | |
| --- | --- |
| `name` | The style's name, e.g. `"pixel-art"`. |
| `definition()` | Its [`StyleDefinition`](#styledefinition). |
| `meta()` | A [`StyleMeta`](#stylemeta): title, creator, license and attribution. |
| `describe()` | Components, variants, colors, animations, tags and every option, JSON-serializable. See [Dynamic usage](../start/dynamic-usage.md#describe-a-style). |
| `from_dict(data)` | Builds the style from snake_case or camelCase option names (class method; `CustomStyle.from_dict(definition, data)`). |
| `to_dict()` | The options you set, with DiceBear's names. |

The classes are generated from the installed [`dicebear-styles`](https://pypi.org/project/dicebear-styles/). Their base class is `dicebear.Style`.

## Finding styles

| | |
| --- | --- |
| `styles.names()` | The names of all styles, sorted: `['adventurer', ...]`. |
| `styles.ALL` | The classes, in the same order. |
| `styles.get(name)` | The class for `"pixel-art"`, `"pixel_art"` or `"PixelArt"`. Raises [`UnknownStyleError`](errors.md#unknownstyleerror) with suggestions. |
| `styles.STYLES_VERSION` | The `dicebear-styles` version the classes were generated from. |

## `CustomStyle`

```python
CustomStyle(definition, /, **options)
```

Any style definition with its options given by name (snake_case or camelCase), checked like the typed classes. `definition` is a [`StyleDefinition`](#styledefinition), a parsed definition (validated), or a path to a `.json` file. See [Custom styles](../start/custom-styles.md).

## `StyleDefinition`

An immutable, validated style definition.

| | |
| --- | --- |
| `StyleDefinition.builtin(name)` | A style of the installed `dicebear-styles`, e.g. `"adventurer"`. |
| `StyleDefinition.from_file(path, name=None)` | Loads and validates a `.json` file. The name defaults to the file name. |
| `StyleDefinition.from_json(text, name=None)` | Parses and validates JSON. |
| `StyleDefinition.from_dict(data, name=None)` | Validates a parsed definition (a copy is kept). |
| `name` | The style name. |
| `meta` | A [`StyleMeta`](#stylemeta). |
| `describe()` | Every option the style accepts, by DiceBear name. |
| `to_dict()` | A copy of the definition. |

Invalid definitions raise [`StyleValidationError`](errors.md#stylevalidationerror).

## `StyleMeta`

Frozen dataclass with `title`, `source_url`, `creator`, `creator_url`, `license`, `license_url` and `attribution`, a ready-made credit line such as *“Adventurer” (https://...) by “Lisa Wischofsky”, licensed under “CC BY 4.0” (https://...)*.

## Generating classes

```shell
python -m dicebear generate my-style.json [-o my_style.py] [--class-name MyStyle] [--name my-style]
```

Writes a typed class for a style definition. See [Custom styles](../start/custom-styles.md#generate-a-typed-class).
