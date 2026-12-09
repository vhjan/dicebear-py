---
description: >-
  Render your own DiceBear style definitions, with the same validation,
  options and typed classes as the built-in styles.
---

# 🎨 Custom styles

DiceBear styles are JSON **style definitions**: the drawing (SVG elements), its parts and their variants, color palettes and animations. The built-in styles come from the [`dicebear-styles`](https://pypi.org/project/dicebear-styles/) package, but you can render your own definitions exactly the same way. Built-in styles go through the same code path as yours.

The format is described by DiceBear's definition schema, published as [`dicebear-schema`](https://pypi.org/project/dicebear-schema/) (see the [DiceBear GitHub organization](https://github.com/dicebear) for the schema and the official styles). A good start is to copy an official style and change it.

## Load a definition

```python
from dicebear import StyleDefinition

mine = StyleDefinition.from_file("my-style.json")   # name: "my-style", from the file name
mine = StyleDefinition.from_json(text, name="my-style")
mine = StyleDefinition.from_dict(data, name="my-style")

StyleDefinition.builtin("adventurer")                # any style of the installed dicebear-styles
```

Definitions you load are **always validated** against DiceBear's schema, plus checks the schema can't express (aliases, hidden parts, loops between parts, animation keyframes). The schema also blocks scripts, external resources and CSS injection, so a definition from an untrusted source can't put anything harmful in the SVG. Problems raise [`StyleValidationError`](../reference/errors.md#stylevalidationerror) with every problem in `errors`:

```python
from dicebear import StyleValidationError

try:
    StyleDefinition.from_file("broken.json")
except StyleValidationError as error:
    for problem in error.errors:
        print(problem.path, problem.message)   # e.g. /canvas/width -1 is less than the minimum of 1
```

A `StyleDefinition` is immutable. Load it once and reuse it: validating a large definition takes a fraction of a second, rendering takes about a millisecond.

## Render it

[`CustomStyle`](../reference/styles.md#customstyle) takes a definition and the style options by name, in snake_case or camelCase. They are checked against the definition, like the typed classes:

```python
from dicebear import Avatar, Color, CustomStyle, Options

style = CustomStyle(mine, hair_variant=["long", "curly"], skin_color=Color("ffcc00", "f2d3b1"))
avatar = Avatar(style, seed="Jane", options=Options(size=128))

Avatar(mine, seed="Jane")                  # a definition alone: all defaults
CustomStyle("my-style.json", hair_variant="long")   # a path works too
```

Everything else works as usual: [`describe()`](dynamic-usage.md#describe-a-style), `meta()`, [`to_dict()` and `Avatar.from_dict(data, style=mine)`](dynamic-usage.md#store-and-rebuild), and every output format.

## Generate a typed class

For autocompletion and type checking, generate a class for your style, just like the built-in ones:

```shell
python -m dicebear generate my-style.json -o my_style.py
```

```python
from dicebear import Avatar
from my_style import MyStyle

Avatar(MyStyle(hair_variant="long"), seed="Jane")   # your editor completes hair_variant and "long"
```

* The class loads the definition from its path relative to the generated module, so keep both together (for example in your package) or regenerate after moving one.
* Options: `--class-name` to choose the class name, `--name` to choose the style name (default: the file name).
* Regenerate whenever you change the definition. The generated class validates its options against the definition at runtime, so a stale class reports options that no longer exist instead of drawing something wrong.

## Tips

* Give the definition a `meta` section with the source, creator and license: it is embedded in every SVG and returned by `meta()`.
* Test a definition quickly with `Avatar(StyleDefinition.from_file("my-style.json"), seed="test").view()`.
* Variant names, color groups and animation names become the option names: `hair` gives `hair_variant`, `hair_probability` and, with a `hair` color group, `hair_color`.
