---
description: >-
  Every style, every option and how values work: variants, probabilities,
  colors, ranges and animations.
---

# ✏️ Customization

An avatar combines a **style** (with options for its parts) and global [`Options`](../reference/options.md):

```python
from dicebear import Avatar, Color, Options, styles

Avatar(
    styles.Micah(mouth_variant="smile", glasses_probability=100, hair_color=Color("000000")),
    seed="Jane",
    options=Options(size=96, background_color=["b6e3f4", "c0aede"], rotate=(0, 15)),
)
```

## Styles

All 69 official DiceBear styles. Click a style to see what it looks like. The class docstrings list each style's parts, default colors and animations, and [`describe()`](dynamic-usage.md#describe-a-style) returns the same as data.

{% hint style="info" %}
Styles have their own licenses. **CC BY 4.0** styles require you to credit the artist: use `styles.Micah.meta().attribution` for a ready-made credit line. Every SVG also embeds its style's license.
{% endhint %}

| Style | Class | Creator | License |
| --- | --- | --- | --- |
| [`adventurer`](https://www.dicebear.com/styles/adventurer) | `styles.Adventurer` | [Lisa Wischofsky](https://www.instagram.com/lischi_art/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`adventurer-neutral`](https://www.dicebear.com/styles/adventurer-neutral) | `styles.AdventurerNeutral` | [Lisa Wischofsky](https://www.instagram.com/lischi_art/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`avataaars`](https://www.dicebear.com/styles/avataaars) | `styles.Avataaars` | [Pablo Stanley](https://twitter.com/pablostanley) | [Free for personal and commercial use](https://avataaars.com/) |
| [`avataaars-neutral`](https://www.dicebear.com/styles/avataaars-neutral) | `styles.AvataaarsNeutral` | [Pablo Stanley](https://twitter.com/pablostanley) | [Free for personal and commercial use.](https://avataaars.com/) |
| [`bears`](https://www.dicebear.com/styles/bears) | `styles.Bears` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`big-ears`](https://www.dicebear.com/styles/big-ears) | `styles.BigEars` | [The Visual Team](https://www.figma.com/@thevisualteam) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`big-ears-neutral`](https://www.dicebear.com/styles/big-ears-neutral) | `styles.BigEarsNeutral` | [The Visual Team](https://www.figma.com/@thevisualteam) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`big-smile`](https://www.dicebear.com/styles/big-smile) | `styles.BigSmile` | [Ashley Seo](http://www.ashleyseo.com/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`blobs`](https://www.dicebear.com/styles/blobs) | `styles.Blobs` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`bottts`](https://www.dicebear.com/styles/bottts) | `styles.Bottts` | [Pablo Stanley](https://twitter.com/pablostanley) | [Free for personal and commercial use](https://bottts.com/) |
| [`bottts-neutral`](https://www.dicebear.com/styles/bottts-neutral) | `styles.BotttsNeutral` | [Pablo Stanley](https://twitter.com/pablostanley) | [Free for personal and commercial use](https://bottts.com/) |
| [`cameo`](https://www.dicebear.com/styles/cameo) | `styles.Cameo` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`cats`](https://www.dicebear.com/styles/cats) | `styles.Cats` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`clay`](https://www.dicebear.com/styles/clay) | `styles.Clay` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`constellation`](https://www.dicebear.com/styles/constellation) | `styles.Constellation` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`critters`](https://www.dicebear.com/styles/critters) | `styles.Critters` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`croodles`](https://www.dicebear.com/styles/croodles) | `styles.Croodles` | [vijay verma](https://vjy.me/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`croodles-neutral`](https://www.dicebear.com/styles/croodles-neutral) | `styles.CroodlesNeutral` | [vijay verma](https://vjy.me/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`cutouts`](https://www.dicebear.com/styles/cutouts) | `styles.Cutouts` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`disco`](https://www.dicebear.com/styles/disco) | `styles.Disco` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`dogs`](https://www.dicebear.com/styles/dogs) | `styles.Dogs` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`dylan`](https://www.dicebear.com/styles/dylan) | `styles.Dylan` | [Natalia Spivak](https://nataspvk.tilda.ws/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`fun-emoji`](https://www.dicebear.com/styles/fun-emoji) | `styles.FunEmoji` | [Davis Uche](https://www.instagram.com/davedirect3/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`gaze`](https://www.dicebear.com/styles/gaze) | `styles.Gaze` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`gaze-3d`](https://www.dicebear.com/styles/gaze-3d) | `styles.Gaze3d` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`glass`](https://www.dicebear.com/styles/glass) | `styles.Glass` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`glyphs`](https://www.dicebear.com/styles/glyphs) | `styles.Glyphs` | [Matt Houser](https://x.com/mattkhouser) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`icons`](https://www.dicebear.com/styles/icons) | `styles.Icons` | [The Bootstrap Authors](https://getbootstrap.com/) | [MIT](https://github.com/twbs/icons/blob/main/LICENSE) |
| [`identicon`](https://www.dicebear.com/styles/identicon) | `styles.Identicon` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`initial-face`](https://www.dicebear.com/styles/initial-face) | `styles.InitialFace` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`initials`](https://www.dicebear.com/styles/initials) | `styles.Initials` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`jonna`](https://www.dicebear.com/styles/jonna) | `styles.Jonna` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`jonna-kids`](https://www.dicebear.com/styles/jonna-kids) | `styles.JonnaKids` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`landscape`](https://www.dicebear.com/styles/landscape) | `styles.Landscape` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`line-face`](https://www.dicebear.com/styles/line-face) | `styles.LineFace` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`loops`](https://www.dicebear.com/styles/loops) | `styles.Loops` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`lorelei`](https://www.dicebear.com/styles/lorelei) | `styles.Lorelei` | [Lisa Wischofsky](https://www.instagram.com/lischi_art/) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`lorelei-neutral`](https://www.dicebear.com/styles/lorelei-neutral) | `styles.LoreleiNeutral` | [Lisa Wischofsky](https://www.instagram.com/lischi_art/) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`marbles`](https://www.dicebear.com/styles/marbles) | `styles.Marbles` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`micah`](https://www.dicebear.com/styles/micah) | `styles.Micah` | [Micah Lanier](https://dribbble.com/micahlanier) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`miniavs`](https://www.dicebear.com/styles/miniavs) | `styles.Miniavs` | [Webpixels](https://webpixels.io/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`moods`](https://www.dicebear.com/styles/moods) | `styles.Moods` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`notionists`](https://www.dicebear.com/styles/notionists) | `styles.Notionists` | [Zoish](https://bio.link/heyzoish) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`notionists-neutral`](https://www.dicebear.com/styles/notionists-neutral) | `styles.NotionistsNeutral` | [Zoish](https://bio.link/heyzoish) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`open-peeps`](https://www.dicebear.com/styles/open-peeps) | `styles.OpenPeeps` | [Pablo Stanley](https://twitter.com/pablostanley) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`patchwork`](https://www.dicebear.com/styles/patchwork) | `styles.Patchwork` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`personas`](https://www.dicebear.com/styles/personas) | `styles.Personas` | [Draftbit - draftbit.com](https://draftbit.com/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`pixel-art`](https://www.dicebear.com/styles/pixel-art) | `styles.PixelArt` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`pixel-art-neutral`](https://www.dicebear.com/styles/pixel-art-neutral) | `styles.PixelArtNeutral` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`pixelbot`](https://www.dicebear.com/styles/pixelbot) | `styles.Pixelbot` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`planets`](https://www.dicebear.com/styles/planets) | `styles.Planets` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`rings`](https://www.dicebear.com/styles/rings) | `styles.Rings` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`shadows`](https://www.dicebear.com/styles/shadows) | `styles.Shadows` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`shape-face`](https://www.dicebear.com/styles/shape-face) | `styles.ShapeFace` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`shape-grid`](https://www.dicebear.com/styles/shape-grid) | `styles.ShapeGrid` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`shapes`](https://www.dicebear.com/styles/shapes) | `styles.Shapes` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`skyline`](https://www.dicebear.com/styles/skyline) | `styles.Skyline` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`slice`](https://www.dicebear.com/styles/slice) | `styles.Slice` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`sprouts`](https://www.dicebear.com/styles/sprouts) | `styles.Sprouts` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`squircles`](https://www.dicebear.com/styles/squircles) | `styles.Squircles` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`stack`](https://www.dicebear.com/styles/stack) | `styles.Stack` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`stripes`](https://www.dicebear.com/styles/stripes) | `styles.Stripes` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`thumbs`](https://www.dicebear.com/styles/thumbs) | `styles.Thumbs` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`toon-head`](https://www.dicebear.com/styles/toon-head) | `styles.ToonHead` | [Johan Melin](https://www.johanmelin.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [`triangles`](https://www.dicebear.com/styles/triangles) | `styles.Triangles` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`voxel-art`](https://www.dicebear.com/styles/voxel-art) | `styles.VoxelArt` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`voxel-bot`](https://www.dicebear.com/styles/voxel-bot) | `styles.VoxelBot` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`waves`](https://www.dicebear.com/styles/waves) | `styles.Waves` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [`weave`](https://www.dicebear.com/styles/weave) | `styles.Weave` | [DiceBear](https://www.dicebear.com) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

## Style options

Each style class has keyword arguments for its parts (components) and colors. They differ per style, and your editor completes them. All are optional.

| Argument | Type | Meaning |
| --- | --- | --- |
| `<part>_variant` | a name, a list of names, or `{name: weight}` | Which variant of a part to draw. With a list, the seed picks one; with weights, some are picked more often. |
| `<part>_probability` | `0` to `100` | How likely the part is drawn at all (`0` never, `100` always). |
| `<group>_color` | a color, a list of colors, or [`Color`](../reference/options.md#color) | The color(s) of a color group. With a list, the seed picks. |
| `<name>_animation` | `bool` or [`Animation`](../reference/options.md#animation) | Switch one named animation on or off (only for animated styles). |

```python
styles.Adventurer(
    hair_variant={"long01": 3, "short02": 1},  # long01 three times as likely
    earrings_probability=0,
    skin_color=["9e5622", "763900"],
)
```

Variant names are checked: a typo is a type error in your editor and an [`OptionsValidationError`](../reference/errors.md#optionsvalidationerror) with suggestions at runtime.

## Global options

[`Options`](../reference/options.md) work for every style. All are optional.

| Option | Type | Meaning |
| --- | --- | --- |
| `size` | `1` to `4096` | Width and height in pixels. Without it, the SVG scales to its container. |
| `title` | `str` | Accessible name (`<title>`). Without it the SVG is `aria-hidden`. |
| `background_color` | color(s) or `Color` | Background; `[]` is transparent. |
| `border_radius` | `0` to `50` | Rounded corners in percent; `50` is a circle. |
| `flip` | `"none"`, `"horizontal"`, `"vertical"`, `"both"` | Mirror the avatar. |
| `rotate` | `-360` to `360` | Rotation in degrees. |
| `scale` | `0` to `10` | Size of the drawing (`1` is normal). |
| `translate_x`, `translate_y` | `-1000` to `1000` | Move the drawing, in percent of its size. |
| `font_family`, `font_weight` | `str`, `int` | Font for styles with text, such as `initials`. |
| `tags` | `str` or list | Only use variants with these tags, such as `"hairLength:long"`; `"!facialHair"` excludes. |
| `id_randomization` | `bool` | Random id suffixes, to show one avatar several times on a page. |
| `animation` | `bool` | Animate (animated styles only). |
| `animation_speed`, `animation_delay` | number or range | Speed factor and delay in seconds of all animations. |
| `animation_respect_reduced_motion` | `bool` | Stop animating for users who prefer reduced motion (default on). |

## Ranges and lists

Numbers marked as a range accept a fixed value or `(low, high)`: the seed then picks a value in between, so every avatar differs but stays the same for its seed.

```python
Options(rotate=(-20, 20), scale=(0.9, 1.1))
```

Options that take a list (colors, variants, `flip`, `font_family`) let the seed pick one of the values.

## Colors

A color is a hex string with or without `#`: `"ff0000"`, `"#ff0000"`, or with alpha `"ff000080"`. For more control, use [`Color`](../reference/options.md#color):

```python
from dicebear import Color

Color("ff0000", "00ff00")                      # the seed picks one
Color("ff0000", "00ff00", fill="linear")       # a gradient
Color("ff0000", "00ff00", "0000ff", fill="radial", stops=3)
Color("ff0000", "00ff00", order="fixed")       # use the colors in this order
Color(fill="linear", angle=(0, 360))           # the style's own colors, as a gradient
```

## Animations

22 styles can be animated: `blobs`, `cats`, `clay`, `constellation`, `critters`, `dogs`, `gaze`, `gaze-3d`, `glass`, `initial-face`, `landscape`, `loops`, `moods`, `pixelbot`, `planets`, `shapes`, `sprouts`, `squircles`, `thumbs`, `voxel-art`, `voxel-bot` and `waves`. Animations are CSS in the SVG; they play in browsers, not in PNG, JPEG or WebP.

```python
from dicebear import Animation, Avatar, Options, styles

Avatar(styles.Thumbs, seed="Jane", options=Options(animation=True))          # every animation
Avatar(styles.Thumbs(blink_animation=True), seed="Jane")                      # just one
Avatar(styles.Thumbs(blink_animation=Animation(speed=2, delay=(0, 1))), seed="Jane")
```

## Formats

| Format | Needs | Notes |
| --- | --- | --- |
| SVG | nothing | Animations included. |
| PNG | `dicebear[all]` | Transparent background where the avatar has none. |
| JPEG | `dicebear[all]` | No transparency: drawn on white. `"jpg"` works too. |
| WebP | `dicebear[all]` | |

See [Saving & converting](saving.md).
