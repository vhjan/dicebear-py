"""Cross-port parity of the building blocks, against DiceBear's shared fixtures."""

import pytest

from dicebear._core import color, text
from dicebear._core.prng import Mulberry32, Prng, fnv1a, fnv1a_hex

from .conftest import load_fixture


def _ids(cases, field="id"):
    return [str(case.get(field, index)) for index, case in enumerate(cases)]


@pytest.mark.parametrize("case", load_fixture("fnv1a.json"))
def test_fnv1a(case):
    assert fnv1a(case["input"]) == case["hash"]
    assert fnv1a_hex(case["input"]) == case["hex"]


@pytest.mark.parametrize("case", load_fixture("mulberry32.json"), ids=lambda case: str(case["seed"]))
def test_mulberry32(case):
    generator = Mulberry32(case["seed"])
    for step in case["sequence"]:
        assert generator.next_float() == step["float"]
        signed_state = generator.state - (1 << 32) if generator.state >= 1 << 31 else generator.state
        assert signed_state == step["state"]


PRNG = load_fixture("prng.json")


@pytest.mark.parametrize("case", PRNG["getValue"])
def test_prng_value(case):
    assert Prng(case["seed"]).value(case["key"]) == case["result"]


@pytest.mark.parametrize("case", PRNG["pick"])
def test_prng_pick(case):
    assert Prng(case["seed"]).pick(case["key"], case["items"]) == case["result"]


@pytest.mark.parametrize("case", PRNG["weightedPick"])
def test_prng_weighted_pick(case):
    assert Prng(case["seed"]).weighted_pick(case["key"], case["weights"]) == case["result"]


@pytest.mark.parametrize("case", PRNG["bool"])
def test_prng_chance(case):
    assert Prng(case["seed"]).chance(case["key"], case["likelihood"]) == case["result"]


@pytest.mark.parametrize("case", PRNG["float"])
def test_prng_number(case):
    spec = case["range"]
    result = Prng(case["seed"]).number(case["key"], spec["min"], spec["max"], spec.get("step"))
    assert result == case["result"]


@pytest.mark.parametrize("case", PRNG["integer"])
def test_prng_integer(case):
    spec = case["range"]
    assert Prng(case["seed"]).integer(case["key"], spec["min"], spec["max"]) == case["result"]


@pytest.mark.parametrize("case", PRNG["shuffle"])
def test_prng_shuffle(case):
    assert Prng(case["seed"]).shuffle(case["key"], case["items"]) == case["result"]


@pytest.mark.parametrize("case", load_fixture("numbers.json"), ids=lambda case: repr(case["input"]))
def test_format_number(case):
    assert text.format_number(case["input"]) == case["output"]


@pytest.mark.parametrize("case", load_fixture("initials.json"), ids=lambda case: case["seed"])
def test_initials(case):
    assert text.initials(case["seed"]) == case["result"]


COLORS = load_fixture("colors.json")


@pytest.mark.parametrize("case", COLORS["toHex"])
def test_to_hex(case):
    assert color.to_hex(case["input"]) == case["result"]


@pytest.mark.parametrize("case", COLORS["toRgbHex"])
def test_to_rgb_hex(case):
    assert color.to_rgb_hex(case["input"]) == case["result"]


@pytest.mark.parametrize("case", COLORS["parseHex"])
def test_parse_hex(case):
    assert list(color.parse_hex(case["input"])) == case["result"]


@pytest.mark.parametrize("case", COLORS["luminance"])
def test_luminance(case):
    assert color.luminance(case["input"]) == case["result"]


@pytest.mark.parametrize("case", COLORS["sortByContrast"])
def test_sort_by_contrast(case):
    assert color.sort_by_contrast(case["candidates"], case["refColor"]) == case["result"]


@pytest.mark.parametrize("case", COLORS["filterNotEqualTo"])
def test_filter_not_equal_to(case):
    assert color.filter_not_equal_to(case["candidates"], case["excluded"]) == case["result"]


@pytest.mark.parametrize("case", COLORS["filterMinContrast"], ids=_ids(COLORS["filterMinContrast"]))
def test_filter_min_contrast(case):
    references = [(reference["color"], reference["ratio"]) for reference in case["references"]]
    assert color.filter_min_contrast(case["candidates"], references) == case["result"]


@pytest.mark.parametrize("case", load_fixture("ill-formed-text.json")["utf16"])
def test_well_formed_utf16(case):
    raw = b"".join(unit.to_bytes(2, "little") for unit in case["input"]).decode("utf-16-le", "surrogatepass")
    assert text.well_formed(raw) == case["wellFormed"]
