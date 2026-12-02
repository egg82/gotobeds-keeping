"""A reply's own `trust` (`engine/content/__init__.py`, the visit format; `standing/patrons.py`, `worth`): a real problem
met earns that many points in place of the 2 it is worth, and it is refused anywhere else."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, Next, Serve, TRUST_FOR, World, content_from_data, new_game, trust
from tests.back_room_contract.build import Case, Keeping, content_data
from tests.visits_contract.build import calendar, do


def _data(reply: str, weight: object) -> dict[str, Any]:
    d: dict[str, Any] = content_data()
    d["visits"][1]["on_outcome"][reply]["trust"] = weight
    return d


def _served(d: dict[str, Any], remedy: str) -> int:
    d["visits"][1]["on_outcome"]["o_real"].setdefault("credits", "pat")
    w = World(calendar(), content_from_data(d), {"case": Case()}, {"k": Keeping()})
    return trust(do(new_game(1, w), w, Next(), Serve("v_reg", "c1", remedy)), "pat")


def test_a_real_problem_met_earns_its_own_weight_in_place_of_two() -> None:
    assert _served(_data("o_real", 4), "real") == 4
    assert _served(_data("o_real", 3), "real") == 3
    assert _served(content_data(), "real") == TRUST_FOR["real_problem"]


@pytest.mark.parametrize(("reply", "weight"), [("o_real", 2), ("o_real", True), ("o_real", "4"), ("o_odd", 4)])
def test_a_weight_is_a_count_above_two_and_only_beside_a_real_problem(reply: str, weight: object) -> None:
    with pytest.raises(ContentFormatError):
        content_from_data(_data(reply, weight))
