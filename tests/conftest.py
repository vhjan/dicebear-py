import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
PARITY = FIXTURES / "parity"


def load_fixture(name: str):
    return json.loads((PARITY / name).read_text(encoding="utf-8"))
