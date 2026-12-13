"""A story answer is free unless its reply carries `hours`, the shop's own time spent (docs/decisions/counter.md, "What
serving one spends: an hour, never stock"): Lettice's two dry-and-burn answers take an hour; every other coat answer is free."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from tests.content.test_lettice import WORLD, at, coat_after, until

CONFESSED = engine.Serve("lettice_dream", "guilt", "ask_door")
COSTED = (("lettice_coat", "damp", "dry_burn", CONFESSED), ("lettice_coat_held", "damp", "dry_burn", None))


@pytest.mark.xfail(strict=True, reason="a story answer is free today")
@pytest.mark.parametrize(("beat", "condition", "remedy", "first"), COSTED)
def test_drying_the_coat_to_burn_it_takes_an_hour(beat, condition, remedy, first):
    state = coat_after(first)
    after = engine.apply(state, engine.Serve(beat, condition, remedy), WORLD)
    assert state.hours_left - after.hours_left == 1


@pytest.mark.xfail(strict=True, reason="a story answer is free today")
@pytest.mark.parametrize(("beat", "condition", "remedy", "first"), COSTED)
def test_the_shop_refuses_the_dry_and_burn_with_no_hour_left(beat, condition, remedy, first):
    state = replace(coat_after(first), hours_left=0)
    with pytest.raises(engine.Refused) as refused:
        engine.apply(state, engine.Serve(beat, condition, remedy), WORLD)
    assert refused.value.reason == "not_enough_hours"


def test_the_other_coat_answers_stay_free():
    state = coat_after(CONFESSED)
    after = engine.apply(state, engine.Serve("lettice_coat", "held", "tell_held"), WORLD)
    assert after.hours_left == state.hours_left
