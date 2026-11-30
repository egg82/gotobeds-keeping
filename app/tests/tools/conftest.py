from pathlib import Path

import pytest

from assets.specs import all_cuts
from tests.tools.packs import fake_packs


@pytest.fixture
def packs(tmp_path: Path) -> Path:
    root = tmp_path / "packs"
    root.mkdir()
    assert fake_packs(root, all_cuts()) > 10, "the generated packs should cover many sheets"
    return root
