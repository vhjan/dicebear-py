"""Options and style definitions are accepted or refused exactly like every other DiceBear port."""

import pytest

from dicebear._core.validate import validate_definition, validate_options
from dicebear.errors import OptionsValidationError, StyleValidationError

from .conftest import load_fixture

VALIDATION = load_fixture("validation.json")


@pytest.mark.parametrize("case", VALIDATION["options"], ids=lambda case: case["id"])
def test_options(case):
    if case["valid"]:
        assert validate_options(case["options"]) == case["options"]
    else:
        with pytest.raises(OptionsValidationError) as raised:
            validate_options(case["options"])
        assert raised.value.errors


@pytest.mark.parametrize("case", VALIDATION["styles"], ids=lambda case: case["id"])
def test_definitions(case):
    if case["valid"]:
        validate_definition(case["definition"])
    else:
        with pytest.raises(StyleValidationError) as raised:
            validate_definition(case["definition"])
        assert raised.value.errors


def test_non_finite_numbers_are_refused():
    with pytest.raises(OptionsValidationError) as raised:
        validate_options({"eyesVariant": {"a": float("inf")}})
    assert raised.value.errors[0].path == "/eyesVariant/a"


def test_every_problem_is_reported():
    with pytest.raises(OptionsValidationError) as raised:
        validate_options({"size": 0, "flip": "diagonal", "unknownOption": 1, "rotate": [400]})
    assert sorted(error.path for error in raised.value.errors) == ["/flip", "/rotate/0", "/size", "/unknownOption"]
