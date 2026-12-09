import json

import pytest

from dicebear._core.descriptor import describe
from dicebear._core.model import StyleModel

from .conftest import PARITY, load_fixture


@pytest.mark.parametrize("name", sorted(path.stem for path in (PARITY / "descriptors").glob("*.json")))
def test_descriptor(name):
    style = StyleModel(load_fixture(f"styles/{name}.json"))
    assert json.dumps(describe(style)) == json.dumps(load_fixture(f"descriptors/{name}.json"))
