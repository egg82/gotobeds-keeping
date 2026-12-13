"""A remedy owed at the counter has a recipe known by then (`content/known_checks.py`, `owed_before_known`): the angelica
draught keyed back on day 185 is caught for Maud's dropsy, placed on day 184 since #860 moved her years; keyed on her
dropsy beat it moves with the visit. The pool half (`pool_known`) waits on a ruling: the shipped pool brings visits owing
the day-4 recipes on days 1 to 3."""
from dataclasses import replace

import pytest

from gotobeds_app.content.known_checks import check_known, pool_known
from gotobeds_app.engine import Slot
from gotobeds_app.services import shipped

LIB = shipped()


def _flagged(content=LIB.content) -> list[tuple[str, tuple[str, ...]]]:
    return [(content.visits[int(p.where.split("[")[1].split("]")[0])].id, p.detail) for p in check_known(content, LIB.calendar)]


def test_the_angelica_draught_known_from_a_day_after_the_dropsy_is_caught_and_keyed_on_the_beat_is_not():
    assert _flagged() == []
    recipes = tuple(replace(r, known_day=185, known_slot=Slot.MORNING) if r.id == "angelica_draught" else r
                    for r in LIB.content.recipes)
    assert _flagged(replace(LIB.content, recipes=recipes)) == [
        ("abner_maud_dropsy", ("angelica_draught", "known day 185 morning", "comes day 184 morning"))]


def test_a_recipe_a_scene_teaches_in_the_visits_slot_counts_as_known():
    sleep = next(r for r in LIB.content.recipes if r.id == "sleep_tea")
    assert (sleep.known_day, sleep.known_slot) == (1, Slot.AFTERNOON)
    unguided = tuple(replace(s, guides_make=None) for s in LIB.content.scenes)
    assert [v for v, _ in _flagged(replace(LIB.content, scenes=unguided))] == ["bryony_gran_tired"]


@pytest.mark.xfail(strict=True, reason="#984: pool visits owing day-4 recipes come on days 1 to 3; waits on a ruling")
def test_no_pool_visit_comes_before_the_recipe_it_can_owe_is_known():
    assert list(pool_known(LIB.content, LIB.calendar)) == []
