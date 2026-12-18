"""Ebba's jar of linctus in the close of an ending that brings her home (docs/decisions/endings.md, "Endings read where
Ebba stands"): Abner carried it to her, so it comes back with fen mud on it from the third post while she was out on the
causeway, and with yard mud where she stood at the back step; one of the two plays, and neither without the jar."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Reached, close_chosen
from tests.ending_contract.shipped_walk import overriding, shipped_world, walk

POSTS = {"far": (0, "close_abner_home"), "near": (3, "close_abner_home"), "step": (8, "close_abner_home_step")}
"""Forgettings bringing Ebba to each band of the post, and the scene that closes on her jar there."""


@pytest.mark.parametrize("post", sorted(POSTS))
@pytest.mark.parametrize("offer", ["abner_carried", "left", "unmet"])
def test_the_jar_comes_back_with_the_mud_of_where_she_stood(post: str, offer: str) -> None:
    workings, scene = POSTS[post]
    state = walk()
    state = replace(state, ending=Reached("the_broker", "mix", "years", None),
                    results=overriding(state, (("abner_offer", offer),)),
                    workings=tuple((d, "forgetting") for d in range(100, 100 + workings)))
    home = [s for s in close_chosen(state, shipped_world(), "the_broker") if s.startswith("close_abner_home")]
    assert home == ([scene] if offer == "abner_carried" else [])
