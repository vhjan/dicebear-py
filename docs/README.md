---
description: >-
  Typed, offline DiceBear avatars for Python: every official style, your own
  styles, SVG/PNG/JPEG/WebP.
---

# 🐻 DiceBear for Python

<figure><img src="https://img.shields.io/pypi/v/dicebear" alt="Version"><figcaption><p><strong>CURRENT VERSION</strong></p></figcaption></figure>

![Total Downloads](https://static.pepy.tech/badge/dicebear?period=total\&units=international_system\&left_color=grey\&right_color=blue\&left_text=Downloads) ![Downloads / Month](https://static.pepy.tech/badge/dicebear/month?period=month\&units=international_system\&left_color=grey\&right_color=orange\&left_text=Downloads/Month) ![License](https://img.shields.io/github/license/vhjan/dicebear-py)

![Supported Python Versions](https://img.shields.io/pypi/pyversions/dicebear) ![GitHub Issues](https://img.shields.io/github/issues/vhjan/dicebear-py) ![Maintenance](https://img.shields.io/maintenance/yes/2026) ![Version Status](https://img.shields.io/pypi/status/dicebear)

{% hint style="info" %}
`dicebear` 4 renders avatars locally, like DiceBear 11. It is up-to-date with DiceBear's styles 11.2.
{% endhint %}

{% hint style="warning" %}
Upgrading from 3.x? Version 4 is a rewrite: read the [migration guide](migration.md).
{% endhint %}

## Introduction

[`dicebear`](https://pypi.org/project/dicebear/) creates [DiceBear](https://www.dicebear.com) avatars in Python. It works **offline**: avatars are drawn from DiceBear's style definitions on your machine, with the same result, byte for byte, as DiceBear's own libraries.

* **Typed and plug-and-play**: every official style is a class whose options your editor completes, values included. Every value is validated at runtime as well.
* **Dynamic**: choose styles and options by name, from JSON or from a form, and get every validation problem at once. See [Dynamic usage](start/dynamic-usage.md).
* **Your own styles**: render any DiceBear style definition, or generate a typed class for it. See [Custom styles](start/custom-styles.md).
* **SVG, PNG, JPEG and WebP** output.

```python
from dicebear import Avatar, Options, styles

avatar = Avatar(styles.Lorelei(hair_variant="variant10"), seed="Jane", options=Options(size=128))
avatar.save("jane.png")
```

Get started with the [quick start](start/quick-start.md).

## Useful links

* Official DiceBear: [https://www.dicebear.com/](https://www.dicebear.com/)
* PyPI: [https://pypi.org/project/dicebear/](https://pypi.org/project/dicebear/)
* GitHub: [https://github.com/vhjan/dicebear-py](https://github.com/vhjan/dicebear-py)
* Golang package: [https://github.com/vhjan/dicebear-go](https://github.com/vhjan/dicebear-go)
* JS/TS library: [https://github.com/dicebear/dicebear](https://github.com/dicebear/dicebear)

## Credits

Special thanks to [DiceBear](https://github.com/dicebear) ([Florian Körner](https://github.com/FlorianKoerner)) and to [all artists](https://www.dicebear.com/licenses) who created these styles!

## Licenses

The avatar styles have their own licenses, listed per style in [Customization](start/customization.md#styles). Some, such as CC BY 4.0, require you to credit the artist: `styles.Adventurer.meta().attribution` gives a ready-made credit line, and every SVG embeds its style's license.

This package is [MIT licensed](license.md). Its rendering engine is an independent implementation, verified against DiceBear's published test fixtures. This project and its owner are not affiliated with DiceBear.
