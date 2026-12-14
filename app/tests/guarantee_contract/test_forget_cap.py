"""The acceptance fork counts the herb bed's per-plant cap: an owed forgetting binding two fern, whose only source is a
bed capped at one fern, can never be finished, so the search never expands it (`prune.hopeless`) and `cause` names the
cap rather than a fern never held. The control caps the bed at two: the fork searches on and the cause is the old one."""
from dataclasses import replace

from gotobeds_app.engine import Open, State, Supply, World
from gotobeds_app.engine.content import Sourcing
from gotobeds_app.sim.guarantee.cause import cause
from gotobeds_app.sim.guarantee.prune import hopeless
from tests.guarantee_contract.test_forget_needs import owed_fern, two_fern


def _bed(cap: int) -> World:
    w = two_fern()
    bed = Sourcing("bed", "Tend the bed", Supply("herb_bed", None), 2, (("fern", 1),), (), "design", cap=cap)
    return replace(w, content=replace(w.content, sourcing=(bed,)))


def _entry(state: State) -> Open:
    return next(o for o in state.ledger if o.forgets is not None)


def test_a_bundle_past_the_cap_is_hopeless_and_one_within_it_is_searched() -> None:
    one, two = _bed(1), _bed(2)
    assert hopeless(owed_fern(one, 1), one, _entry(owed_fern(one, 1)))
    assert not hopeless(owed_fern(two, 1), two, _entry(owed_fern(two, 1)))


def test_the_cause_names_the_cap() -> None:
    one, two = _bed(1), _bed(2)
    assert "fern 2 past the cap of 1" in cause(one, _entry(owed_fern(one, 1)), (owed_fern(one, 1),))
    assert "fern never held" in cause(two, _entry(owed_fern(two, 1)), (owed_fern(two, 1),))
