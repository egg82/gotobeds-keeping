"""A regular's remark on the shopkeeper's looks rides on their first visit of any kind after its band is reached, a
pool customer's included (docs/decisions/marsh.md, "A regular's sign rides along when its condition first holds"; issue
#748). Read from the shipped content with its ordinary customers, from a state whose keepings bring the years to the
band."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.customers import FRONT, coming, theirs
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.services import shipped

WORLD = shipped().world()
CONTENT = WORLD.content
SCENES = {"hob_looks_old": ("hob", 2), "wilf_gone_old": ("wilf", 3)}
"""Scene: (the regular, the keepings that bring the years to its band): the regulars the pool draws from, which Bryony
is not."""
SEED = 1


def _comes(who: str, day: int) -> bool:
    """One of the regular's pool visits comes on `day`, in either front slot."""
    return any(CONTENT.visit_by_id[v].villager == who for slot in FRONT for v in coming(WORLD, SEED, day, slot))


def _day(who: str, visits: bool) -> int:
    """The first played, not quiet day on which no beat placed there is the regular's, and whose pool visits do (or do
    not) include one of theirs."""
    return next(d.day for d in CONTENT.days.played
                if not d.quiet and who not in theirs(CONTENT, d.day) and _comes(who, d.day) == visits)


def _morning(scene: str, day: int) -> tuple[str, ...]:
    keepings = tuple((d, "keeping") for d in range(1, SCENES[scene][1] + 1))
    state = replace(engine.new_game(SEED, WORLD), day=day, workings=keepings)
    return slot_beats(state, WORLD, day, engine.Slot.MORNING)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="#748: a remark rides only on a day that places a beat of the regular's")
@pytest.mark.parametrize("scene", SCENES)
def test_a_remark_rides_on_a_pool_visit_of_the_regular(scene: str) -> None:
    assert scene in _morning(scene, _day(SCENES[scene][0], True))


@pytest.mark.parametrize("scene", SCENES)
def test_a_remark_does_not_ride_on_a_day_the_regular_does_not_come(scene: str) -> None:
    assert scene not in _morning(scene, _day(SCENES[scene][0], False))
