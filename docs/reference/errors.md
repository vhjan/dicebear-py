---
description: Every error dicebear raises, and what is in it.
---

# Errors

```python
from dicebear import errors  # or import them from dicebear directly
```

Every error is a `DiceBearError`, and also the built-in exception you'd expect, so `except ValueError` works as well.

## `DiceBearError`

Base class of all errors of this package.

## `OptionsValidationError`

`ValidationError` → `DiceBearError`, `ValueError`

Avatar options are invalid: an unknown option, an unknown variant name, a wrong type or a value out of range.

## `StyleValidationError`

`ValidationError` → `DiceBearError`, `ValueError`

A style definition is invalid. Raised by `StyleDefinition.from_file`, `from_json` and `from_dict`.

## `ValidationError`

Base class of both validation errors. `errors` is a tuple of `ErrorDetail`, one for **every** problem found:

```python
try:
    ...
except ValidationError as error:
    for detail in error.errors:
        print(detail.path, detail.message)
```

### `ErrorDetail`

Frozen dataclass:

* `path`: a JSON pointer to the problem, such as `/hair_variant` or `/rotate/0` (`""` for the value as a whole). Option names are in snake_case.
* `message`: what is wrong, with suggestions where possible.

## `UnknownStyleError`

`DiceBearError`, `LookupError`

`styles.get()` or `StyleDefinition.builtin()` got a name that is not a style. The message suggests similar names.

## `CircularColorReferenceError`

`DiceBearError`, `ValueError`

A style's colors depend on each other in a loop (through `notEqualTo` or `contrastTo`). `chain` lists the colors in the loop.

## `RasterUnavailableError`

`DiceBearError`, `ImportError`

PNG, JPEG, WebP or `pillow()` was used without the optional dependencies. Install them with `pip install "dicebear[all]"`.
