"""A villager is met once a visit with them began at the counter: a beat let go before it reached the counter (the rest
of a slot's beats when the slot ends) leaves them unmet, so their account-book page shows when they do come."""
from dataclasses import replace

from gotobeds_app.api.counter_views import pages_view
from gotobeds_app.engine import EndSlot, Next, Slot, State, World, apply, content_from_data, counter, met, new_game
from gotobeds_app.services import shipped

from tests.visits_contract import build as b


def two_people() -> World:
    """The standard world, with the morning's trade (`t_one`) being Bo's and the afternoon's second diagnosis (`d_two`) too."""
    data = b.content_data(b.STANDARD)
    data["villagers"].append({"id": "bo", "name": "Bo", "role": "patron", "source": "draft"})
    for beat in ("t_one", "d_two"):
        next(v for v in data["visits"] if v["id"] == beat)["villager"] = "bo"
    return World(b.calendar(), content_from_data(data), b.cases())


def people(state: State, w: World) -> frozenset[str]:
    return met(state, w.content)


def test_ending_the_slot_meets_only_the_beat_at_the_counter() -> None:
    w = two_people()
    after = apply(new_game(1, w), EndSlot(), w)
    assert people(after, w) == {"wilf"}


def test_a_villager_let_go_on_their_first_visit_has_their_page_on_the_next() -> None:
    w = shipped().world()
    afternoon = replace(new_game(1, w), day=10, slot=Slot.AFTERNOON, hours_left=4)
    after = apply(afternoon, EndSlot(), w)
    assert counter(afternoon, w) == "bryony_jory_gossip" and [p.villager.id for p in pages_view(after, w.content, ("nan",))] == ["nan"]


def test_a_beat_the_player_lets_go_by_next_was_at_the_counter() -> None:
    w = two_people()
    state = apply(apply(apply(new_game(1, w), Next(), w), Next(), w), Next(), w)
    assert people(state, w) == {"wilf", "bo"}


def test_a_commission_opened_as_the_slot_ended_is_met_once_it_is_diagnosed() -> None:
    w = two_people()
    afternoon = apply(apply(new_game(1, w), EndSlot(), w), EndSlot(), w)
    after = apply(afternoon, EndSlot(), w)
    assert {o.visit for o in after.ledger} >= {"d_two"} and people(after, w) == {"wilf"} and "d_two" in after.passed
    diagnosed = replace(after, diagnosed=(("d_two", "c1", "r1"),))
    assert people(diagnosed, w) == {"wilf", "bo"}
