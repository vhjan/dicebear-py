"""Writes tests/fixtures/golden.json: hashes of upstream output for every built-in style.

The parity fixtures only cover upstream's small test styles. This file covers
the 69 real ones. It must be run with the upstream Python port as oracle, in a
separate virtual environment (``dicebear-core`` also imports as ``dicebear``,
so it can never be installed next to this package):

    python -m venv .oracle
    .oracle/bin/pip install "dicebear-core==11.2.0" "dicebear-styles==11.2.0"
    .oracle/bin/python scripts/make_golden.py

The oracle is only used here; the package never imports it.
"""

from __future__ import annotations

import hashlib
import json
import sys
from importlib import metadata
from importlib.resources import files
from pathlib import Path
from typing import Any

import dicebear  # the upstream port (dicebear-core), see above

# pylint: disable=no-member  # linted against this package, but run against dicebear-core

OUTPUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "golden.json"

COLORS = ["ff0000", "00ff00", "0000ff", "ffcc00"]


def cases(descriptor: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """A handful of seeds and option sets that together touch every option of a style."""
    variants = {key: field["values"] for key, field in descriptor.items() if key.endswith("Variant")}
    probabilities = [key for key in descriptor if key.endswith("Probability")]
    colors = [key for key in descriptor if key.endswith("Color") and key != "backgroundColor"]
    animated = "animation" in descriptor

    result: list[tuple[str, dict[str, Any]]] = [
        ("Felix", {}),
        ("", {}),
        ("Aneka", {"size": 128, "backgroundColor": ["b6e3f4", "c0aede"], "borderRadius": 50}),
        (
            "dicebear-py",
            {
                "flip": "horizontal",
                "rotate": [0, 30],
                "scale": [0.8, 1.2],
                "translateX": [-10, 10],
                "translateY": 5,
                "backgroundColor": [],
                "title": 'Avatar <of> "Jane" & co',
            },
        ),
        (
            "Jane Doe",
            {
                **{key: values[-1:] for key, values in variants.items()},
                **{key: 100 for key in probabilities},
            },
        ),
        (
            "colors",
            {
                **{key: COLORS for key in colors},
                **{f"{key}Fill": ["linear", "radial"] for key in colors},
                **{f"{key}Angle": [0, 360] for key in colors},
                **{f"{key}FillStops": [2, 3] for key in colors},
                "backgroundColor": COLORS,
                "backgroundColorFill": "linear",
                "idRandomization": False,
            },
        ),
    ]
    if animated:
        result.append(("animated", {"animation": True, "animationSpeed": [0.5, 2], "animationDelay": [0, 1]}))
    if descriptor.get("tags", {}).get("values"):
        result.append(("tagged", {"tags": [descriptor["tags"]["values"][0]]}))
    return result


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    if not hasattr(dicebear, "OptionsDescriptor"):
        print("run this with dicebear-core installed, not with this package; see the docstring", file=sys.stderr)
        return 1

    root = files("dicebear_styles")
    golden: dict[str, Any] = {
        "oracle": f"dicebear-core {metadata.version('dicebear-core')}",
        "styles_version": metadata.version("dicebear-styles"),
        "styles": {},
    }
    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if not entry.name.endswith(".json"):
            continue
        style = dicebear.Style(json.loads(entry.read_text(encoding="utf-8")))
        descriptor = dicebear.OptionsDescriptor(style).to_json()
        results = []
        for seed, options in cases(descriptor):
            avatar = dicebear.Avatar(style, {"seed": seed, **options})
            svg = avatar.to_string()
            results.append(
                {
                    "seed": seed,
                    "options": options,
                    "svg_sha256": sha256(svg),
                    "svg_length": len(svg),
                    "resolved_sha256": sha256(json.dumps(avatar.to_json()["options"])),
                }
            )
        golden["styles"][entry.name[:-5]] = results

    OUTPUT.write_text(json.dumps(golden, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT} ({len(golden['styles'])} styles)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
