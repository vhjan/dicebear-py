---
description: >-
  Choose styles and options at runtime: by name, from JSON or forms, with full
  validation. Store an avatar's settings and rebuild it later.
---

# 🧭 Dynamic usage

Typed classes are great when you know the style while writing code. When your users choose, for example in a profile editor, everything is also available by name, with the same validation.

{% hint style="warning" %}
Never build code from user input, such as `eval(f"styles.{name}")` or `getattr(styles, name)`. Use the functions below: they only accept real styles and options, and explain what is wrong otherwise.
{% endhint %}

## Find styles by name

```python
from dicebear import styles, UnknownStyleError

styles.names()             # ['adventurer', 'adventurer-neutral', 'avataaars', ...]
styles.ALL                 # the classes, in the same order

Style = styles.get("pixel-art")   # "pixel_art" and "PixelArt" work too
Style is styles.PixelArt          # True

try:
    styles.get("botts")
except UnknownStyleError as error:   # also a LookupError
    print(error)                     # Unknown style 'botts'. Did you mean 'bottts'?
```

## Describe a style

`describe()` returns everything a style offers, as plain JSON-serializable data: enough to build a style picker or an options form.

```python
info = styles.Adventurer.describe()

info["name"]                               # 'adventurer'
info["meta"]                               # creator, license and attribution
info["components"]["hair"]["variants"]     # ['long01', 'long02', ...]
info["components"]["glasses"]["probability"]  # default chance, 0 to 100
info["colors"]["hair"]["values"]           # the default palette
info["animations"]                         # [] for still styles
info["tags"]                               # e.g. ['hairLength:long', ...]
info["options"]["hair_variant"]            # {'key': 'hairVariant', 'type': 'enum', 'values': [...], 'list': True, ...}
```

`info["options"]` lists every option by its Python name, with its DiceBear name (`key`), type, range and allowed values. `Options.describe()` does the same for the [global options](customization.md#global-options).

## Build from data

`from_dict` accepts snake_case (`hair_variant`) or DiceBear's camelCase (`hairVariant`) keys, so it works with JSON from DiceBear's own tools too.

```python
from dicebear import Avatar, Options, styles

style = styles.get("adventurer").from_dict({"hairVariant": "long01", "hair_color": ["ac6511"]})
options = Options.from_dict({"size": 128, "backgroundColor": ["b6e3f4"]})
avatar = Avatar(style, seed="Jane", options=options)
```

Or all at once, with one flat options mapping: style and global options are told apart by name.

```python
avatar = Avatar.from_dict({
    "style": "adventurer",
    "seed": "Jane",
    "options": {"hairVariant": "long01", "size": 128, "borderRadius": 50},
})
```

Flat color keys such as `hairColorFill` or `background_color_angle` are combined into a [`Color`](../reference/options.md#color), and animation keys into an [`Animation`](../reference/options.md#animation).

## Store and rebuild

`to_dict()` gives the avatar's settings as plain data with DiceBear's option names. Save it as JSON, for example in a database, and rebuild the exact same avatar later:

```python
import json

stored = json.dumps(avatar.to_dict())
# {"style": "adventurer", "seed": "Jane", "options": {"size": 128, "borderRadius": 50, "hairVariant": "long01"}}

again = Avatar.from_dict(json.loads(stored))
again.svg == avatar.svg   # True
```

For your [own styles](custom-styles.md), pass the style as well: `Avatar.from_dict(data, style=my_definition)`.

`to_json()` is something else: DiceBear's `{"svg": ..., "options": ...}` with every value the seed picked.

## Validation

All input is validated, typed or not, against DiceBear's schema and against the style itself. Unknown options, unknown variant names, wrong types and out-of-range values raise [`OptionsValidationError`](../reference/errors.md#optionsvalidationerror), a `ValueError`. Its `errors` lists **every** problem, not just the first, with "did you mean" suggestions:

```python
from dicebear import Avatar, OptionsValidationError

try:
    Avatar.from_dict({"style": "bottts", "seed": "x", "options": {"eyesVariant": "bulgin", "size": 0, "wings": 1}})
except OptionsValidationError as error:
    for problem in error.errors:
        print(problem.path, problem.message)
    # /eyes_variant 'bulgin' is not a known variant. Did you mean 'bulging'?
    # /size 0 is less than the minimum of 1
    # /wings is not an option of style 'bottts'. ...
```

`path` is a JSON pointer with the Python option name, ready to show next to a form field. In a web API you can return all of them at once:

```python
except OptionsValidationError as error:
    return {"errors": [{"field": p.path, "message": p.message} for p in error.errors]}, 400
```

{% hint style="info" %}
DiceBear's JavaScript library silently ignores unknown options and variant names. This package reports them instead, so typos don't go unnoticed.
{% endhint %}

## Changing an avatar

Styles, options and avatars are immutable. Use [`dataclasses.replace`](https://docs.python.org/3/library/dataclasses.html#dataclasses.replace) to get a changed copy; it is validated again:

```python
import dataclasses

style = styles.Bottts(eyes_variant="bulging")
other = dataclasses.replace(style, eyes_variant="frame1")
```

## Random avatars

```python
Avatar.random()                      # random style and seed
Avatar.random(styles.Thumbs)         # random seed
[Avatar.random(styles.Thumbs) for _ in range(10)]
```
