"""A remedy owed at the counter has a recipe known by then (`content/known/checks.py`, `owed_before_known`): the angelica
draught keyed back on day 185 is caught for Maud's dropsy, placed on day 184 since #860 moved her years; keyed on her
dropsy beat it moves with the visit. The pool brings visits owing the day-4 recipes on days 1 to 3 (`pool_known`); those
recipes are known from the first promise owing their remedy, so none comes early."""
from dataclasses import replace

import pytest

from gotobeds_app.content.known import checks as known_checks
from gotobeds_app.content.known.checks import check_known, pool_known
from gotobeds_app.engine import Content, Recipe, Slot, World
from gotobeds_app.services import shipped

LIB = shipped()


def _flagged(content: Content = LIB.content) -> list[tuple[str, tuple[str, ...]]]:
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


def test_no_pool_visit_comes_before_the_recipe_it_can_owe_is_known(monkeypatch: pytest.MonkeyPatch):
    assert list(pool_known(LIB.content, LIB.calendar)) == []
    def never(_world: World, _recipe: Recipe) -> bool:
        return False
    monkeypatch.setattr(known_checks, "pool_owes", never)
    early = {p.detail[0] for p in pool_known(LIB.content, LIB.calendar)}
    assert early == {"goose_fat_rub", "warm_ginger", "barley_water", "camphor_ointment", "mustard_plaster", "oil_of_cloves"}
