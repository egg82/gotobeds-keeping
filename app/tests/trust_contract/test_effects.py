"""Trust shows along the way (docs/decisions/trust.md, "Per-patron trust, no global meter"), on the shipped content: a
wary Wat asks more for his horse chestnuts, and each patron's effects are scenes keyed on a band."""
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.engine import EndSlot, Refused, Serve, State, Terms, World, apply, counter, new_game, terms_offered
from gotobeds_app.sim.branches.trust import trust_aims
from tests.guided import unheld

LIB = shipped()
SEDGE = "wat_sedge_rings"


@cache
def world() -> World:
    return LIB.world()


@cache
def at_sedge() -> State:
    """Every earlier beat let go, until Wat is at the counter with Mother Sedge's rings."""
    state = new_game(1, world())
    while counter(state, world()) != SEDGE:
        state = apply(state, unheld(state, world(), EndSlot()), world())
    return state


def asking(trust: int) -> State:
    """Wat at `trust`, the almswoman's releasing promised, his terms being asked."""
    state = replace(at_sedge(), trust=(("wat", trust),))
    return apply(state, Serve(SEDGE, "alms_wrong", "alms_release"), world())


def offered(state: State) -> list[tuple[str, tuple[tuple[str, int], ...]]]:
    [entry] = [o for o in state.ledger if o.visit == SEDGE]
    return [(t.id, t.brings) for t in terms_offered(state, world(), entry)]


def test_an_even_wat_offers_two_chestnuts() -> None:
    assert offered(asking(0)) == [
        ("wat_chestnuts", (("horse_chestnut", 2),)), ("wat_spirits", ()), ("wat_nothing", ())]


def test_a_wary_wat_offers_one_chestnut_in_place_of_two() -> None:
    assert offered(asking(-1)) == [
        ("wat_chestnuts_dear", (("horse_chestnut", 1),)), ("wat_spirits", ()), ("wat_nothing", ())]


def test_a_term_for_another_band_is_refused() -> None:
    with pytest.raises(Refused, match="unknown_term"):
        apply(asking(0), Terms(SEDGE, "wat_chestnuts_dear"), world())


def test_the_term_taken_while_wary_is_the_one_recorded() -> None:
    state = apply(asking(-1), Terms(SEDGE, "wat_chestnuts_dear"), world())
    assert (SEDGE, "wat_chestnuts_dear") in state.terms


def _band_scenes() -> dict[str, tuple[str, tuple[str, ...]]]:
    return {s.id: (c.trust, c.states) for s in LIB.content.scenes if s.when is not None
            for c in s.when.conditions if c.trust is not None}


@pytest.mark.parametrize(("scene", "patron", "bands"), [
    ("bryony_basket_on_step", "bryony", ("wary",)),
    ("bryony_basket_left", "bryony", ("wary",)),
    ("lettice_passes_gossip", "lettice", ("close",)),
    ("abner_knocks_first", "abner", ("wary",)),
    ("abner_lingers_outside", "abner", ("wary",)),
    ("abner_rethatches", "abner", ("close",)),
])
def test_each_effect_is_a_scene_keyed_on_its_band(scene: str, patron: str, bands: tuple[str, ...]) -> None:
    assert _band_scenes()[scene] == (patron, bands)


def test_a_wary_run_leaves_a_releasing_owed_to_lapse() -> None:
    """Abner's first job is a releasing, which owes night work: the steered wary run leaves it owed."""
    assert trust_aims(world(), "abner", "wary", 31)[0] == ("abner_maud_sleep", "owed")
