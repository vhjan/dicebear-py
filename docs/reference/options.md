---
description: Options for every style, and the Color and Animation value types.
---

# Options

```python
from dicebear import Animation, Color, Options
```

## `Options`

```python
Options(*, size=None, title=None, flip=None, rotate=None, scale=None, translate_x=None, translate_y=None,
        border_radius=None, background_color=None, font_family=None, font_weight=None, tags=None,
        id_randomization=None, animation=None, animation_speed=None, animation_delay=None,
        animation_respect_reduced_motion=None)
```

Options every style understands. All are keyword-only and optional, and validated when created ([`OptionsValidationError`](errors.md#optionsvalidationerror)). Immutable: use `dataclasses.replace` for a changed copy. See [Customization](../start/customization.md#global-options) for what each option does and its allowed values.

A number marked as a range takes a fixed value or `(low, high)`, from which the seed picks a value.

### `to_dict() -> dict`

The options you set, with DiceBear's names (`borderRadius`, `backgroundColorFill`, ...).

### `Options.from_dict(data) -> Options`

Builds options from snake_case or camelCase keys. Flat keys such as `backgroundColorFill` are combined into a `Color`. Unknown keys raise `OptionsValidationError` with suggestions.

### `Options.describe() -> dict`

Every global option by Python name: its DiceBear `key`, `type` and range or allowed values. JSON-serializable.

## `Color`

```python
Color(*values, fill=None, stops=None, angle=None, order=None)
```

One or more colors and how they are used. Accepted wherever a color is (`background_color`, `<group>_color`).

| Argument | Type | |
| --- | --- | --- |
| `*values` | hex strings | `"ff0000"` or `"#ff0000"`, optionally with alpha (`"ff000080"`). None: the style's own palette. |
| `fill` | `"solid"`, `"linear"`, `"radial"`, or a list | Solid color or gradient. With a list, the seed picks. |
| `stops` | `int` or `(low, high)` | Number of gradient colors (2 or more). |
| `angle` | number or range | Gradient angle in degrees, `-360` to `360`. |
| `order` | `"random"` or `"fixed"` | `"fixed"` uses the colors in the given order instead of letting the seed shuffle them. |

A plain string or a list of strings works wherever a `Color` does, when you only need the colors.

## `Animation`

```python
Animation(enabled=True, speed=None, delay=None)
```

Settings for one named animation, such as `blink_animation=Animation(speed=2)`. `speed` is a factor (`0.1` to `10`), `delay` is in seconds; both take ranges. `enabled=None` follows the global `animation` option. `True` or `False` alone also works.
