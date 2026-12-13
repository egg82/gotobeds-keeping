"""Lines that claim something about the save show only when it is true: the shop's end card (a night's work in the back
room, which a stay-up is), Josiah's news of a recipe made, Wat's kit kept, Bryony's gran kept and unpaid; and the terms
lines that read what a patron was paid, as a pin."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import State, holds
from tests.ending_contract.shipped_walk import fixed, shipped_world, walk

GRAN = ("bryony_keep_gran", "gran_kept")
NOTHING = ("bryony_keep_gran", "bryony_nothing")


def _card(state: State) -> str | None:
    """The first end-card line of the ending fixed on `state` whose `when` holds."""
    w = shipped_world()
    assert w.content.endings is not None and state.ending is not None
    ending = next(e for e in w.content.endings.endings if e.id == state.ending.id)
    assert ending.end_card
    return next((c.line for c in ending.end_card if holds(state, w, c.when)), None)


def _scene_holds(scene: str, state: State) -> bool:
    w = shipped_world()
    return holds(state, w, next(s for s in w.content.scenes if s.id == scene).when)


def test_the_shop_card_says_no_night_work_only_when_no_morning_was_slept_through():
    shop = fixed("the_shop", "shop", "few")
    assert shop.slept == () and _card(shop) == "card_the_shop"
    assert _card(replace(shop, slept=(40,))) == "card_the_shop_sat_up"


@pytest.mark.parametrize(("result", "shown"), [("kit_kept", True), ("wat_not_due", False), ("wat_told", False),
                                               ("declined", False), ("none", False)])
def test_wat_promises_to_bring_kit_round_only_when_his_ring_was_kept(result: str, shown: bool):
    state = fixed("nine_nights", "patron", "light", "wat", results=(("wat_kit_renewal", result),))
    assert _scene_holds("epi_kit_kept_warm", state) is shown


def test_wat_promises_to_bring_kit_round_only_while_his_ring_is_on_the_wall():
    gave = fixed("nine_nights", "patron", "light", "wat", results=(("wat_kit_renewal", "kit_kept"),), hung=False)
    assert not _scene_holds("epi_kit_kept_warm", gave) and _scene_holds("epi_kit_gave_warm", gave)


@pytest.mark.parametrize(("gran", "terms", "shown"), [
    ("gran_kept", NOTHING, True),
    ("gran_kept", ("bryony_keep_gran", "bryony_sundew"), False),
    ("declined", NOTHING, False),
    ("left", NOTHING, False),
    ("none", NOTHING, False)])
def test_bryony_says_you_took_nothing_for_gran_only_when_gran_was_kept_and_nothing_was_taken(
        gran: str, terms: tuple[str, str], shown: bool):
    state = fixed("nine_nights", "patron", "light", "wat", results=(("bryony_keep_gran", gran),), terms=(terms,))
    assert _scene_holds("nine_nothing_paid", state) is shown


def test_josiah_s_green_news_of_a_recipe_made_waits_until_one_has_been():
    w = shipped_world()
    josiah = next(v for v in w.content.villagers if v.id == "josiah")
    news = next(n for n in josiah.news if n.line == "josiah_news_green_22")
    day = next(d for d in range(1, 200) if w.calendar.facts(d).season == "green")
    state = replace(walk(until=3), day=day, made=())
    assert news.when is not None
    assert not holds(state, w, news.when)
    assert holds(replace(state, made=(("sleep_tea", 1),)), w, news.when)


def test_josiah_comes_back_for_syrup_only_where_a_remedy_was_set_aside_for_him():
    w = shipped_world()
    visit = next(v for v in w.content.visits if v.id == "josiah_fog_cough")
    assert visit.returns == "josiah_back_for_syrup"
    assert [o for o, r in visit.on_outcome.items() if r.promised] == ["josiah_syrup"]
    assert next(s for s in w.content.scenes if s.id == visit.returns).when is None


@pytest.mark.parametrize(("scene", "terms", "visit", "result", "other"), [
    ("bryony_terms_nothing", "bryony_nothing", "bryony_keep_gran", "gran_kept", "bryony_sundew"),
    ("wat_terms_nothing", "wat_nothing", "wat_kit_renewal", "kit_kept", "wat_chestnuts"),
    ("lettice_terms_nothing", "lettice_nothing", "lettice_forget", "brother_burnt", "lettice_suppers")])
def test_a_terms_nothing_line_shows_only_after_a_job_paid_for_nothing(
        scene: str, terms: str, visit: str, result: str, other: str):
    base = fixed("the_shop", "shop", "few", results=((visit, result),))
    assert _scene_holds(scene, replace(base, terms=(*base.terms, (visit, terms))))
    assert not _scene_holds(scene, replace(base, terms=(*base.terms, (visit, other))))
    assert not _scene_holds(scene, base)
