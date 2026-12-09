"""Download the upstream DiceBear parity fixtures into tests/fixtures/parity.

The fixtures are MIT licensed test data from https://github.com/dicebear/dicebear
(``tests/fixtures/parity``). They pin the exact output our renderer must produce.

Usage: python scripts/update_fixtures.py [--ref v11.2.0]
"""

from __future__ import annotations

import argparse
import json
import shutil
import urllib.request
from pathlib import Path

REPO = "dicebear/dicebear"
SOURCE_DIR = "tests/fixtures/parity"
TARGET = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "parity"
SKIP = {"generate.mjs"}


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "dicebear-py-fixture-sync"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def _walk(ref: str, path: str):
    listing = json.loads(_get(f"https://api.github.com/repos/{REPO}/contents/{path}?ref={ref}"))
    for entry in listing:
        if entry["name"] in SKIP:
            continue
        if entry["type"] == "dir":
            yield from _walk(ref, entry["path"])
        elif entry["type"] == "file":
            yield entry["path"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="v11.2.0", help="git tag or commit of dicebear/dicebear")
    args = parser.parse_args()

    commit = json.loads(_get(f"https://api.github.com/repos/{REPO}/commits/{args.ref}"))["sha"]
    if TARGET.exists():
        shutil.rmtree(TARGET)

    for path in _walk(commit, SOURCE_DIR):
        data = _get(f"https://raw.githubusercontent.com/{REPO}/{commit}/{path}")
        json.loads(data)  # every fixture is JSON; refuse anything else
        out = TARGET / Path(path).relative_to(SOURCE_DIR)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

    (TARGET / "LICENSE").write_bytes(_get(f"https://raw.githubusercontent.com/{REPO}/{commit}/LICENSE"))
    (TARGET / "README.md").write_text(
        "# DiceBear parity fixtures\n\n"
        f"Copied verbatim from https://github.com/{REPO}/tree/{commit}/{SOURCE_DIR}\n"
        f"(ref `{args.ref}`, commit `{commit}`), licensed under the MIT license in `LICENSE`.\n\n"
        "Regenerate with `python scripts/update_fixtures.py --ref <tag>`.\n",
        encoding="utf-8",
    )
    print(f"fixtures updated from {args.ref} ({commit})")


if __name__ == "__main__":
    main()
