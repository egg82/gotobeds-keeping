"""The acceptance fork counts an owed forgetting's herb-bed plants as what its work needs (`sim/deadlines.work_needs`):
`fork.needed` wants them, and `cause` names one the search never held enough of. A bundle its asker brings needs none."""
from dataclasses import replace

from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.engine import State, World
from gotobeds_app.minigames.forget.model import HerbsFrom
from gotobeds_app.sim.guarantee.cause import cause
from gotobeds_app.sim.guarantee.fork import needed
from tests.back_room_contract.test_forgetting import owed, world
from tests.minigames.forget.sample import bundle, first


def two_fern(herbs_from: HerbsFrom = "shop") -> World:
    """A world whose first bundle binds two fern, a herb-bed plant no recipe uses, nine of it on hand."""
    case = first()
    herbs = tuple(replace(h, ingredient="fern") if h.id in ("son", "door") else h for h in case.herbs)
    bound = HearthForgetting(replace(case, herbs=herbs, herbs_from=herbs_from))
    w = world()
    [leaf] = w.content.ingredients
    content = replace(w.content, ingredients=(leaf, replace(leaf, id="fern", name="Fern")))
    return replace(w, content=content, forgettings={"first": bound, "bundle": HearthForgetting(bundle())})


def owed_fern(w: World, fern: int) -> State:
    night = owed(w)
    return replace(night, stock=(*((k, v) for k, v in night.stock if k != "fern"), *((("fern", fern),) if fern else ())))


def test_the_fork_wants_the_plants_an_owed_forgetting_binds() -> None:
    w = two_fern()
    [entry] = (o for o in owed_fern(w, 0).ledger if o.forgets is not None)
    assert "fern" in needed(w, entry)
    asker = two_fern("asker")
    [theirs] = (o for o in owed_fern(asker, 0).ledger if o.forgets is not None)
    assert "fern" not in needed(asker, theirs)


def test_the_cause_names_a_plant_held_fewer_times_than_the_bundle_binds() -> None:
    w = two_fern()
    one = owed_fern(w, 1)
    [entry] = (o for o in one.ledger if o.forgets is not None)
    assert "fern never held" in cause(w, entry, (one,))
    assert "fern never held" not in cause(w, entry, (owed_fern(w, 2),)), "the control: two held"
