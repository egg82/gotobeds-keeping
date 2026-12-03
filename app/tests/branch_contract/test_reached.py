"""The reach check (`sim/branches/reached.py`) goes red on a visit or case no steered run reaches, and stays quiet once a
run reaches it; its customer check goes red on a day-one customer who asks for the right remedy, which only a draw with
day one's `customers_ask` filter off can bring."""

from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, Slot, When
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.reached import CONTENT_REACHED, CUSTOMERS_ASK, check_asked, check_reached
from gotobeds_app.sim.branches.steer import steered
from tests.sim_contract.lib import library


def _planted() -> Library:
    """The shipped content with two visits planted: one on day 4 that comes only after Bryony took the tonic on day 1,
    and one placed on no played day at all."""
    lib, content = library(), library().content
    like = next(v for v in content.visits if v.id == "bryony_friend_awake")
    gated = replace(like, id="planted_after_tonic", when=When("bryony_gran_tired", ("gran_tonic",)))
    unplaced = replace(like, id="planted_unplaced", when=None)
    days = tuple(replace(d, beats={**d.beats, Slot.MORNING: (*d.beats[Slot.MORNING], gated.id)}) if d.day == 4 else d
                 for d in content.days.played)
    return replace(lib, content=replace(content, visits=(*content.visits, gated, unplaced),
                                        days=Days(days, content.days.unplaced)))


def test_a_visit_or_case_no_steered_run_reaches_goes_red():
    lib = _planted()
    world = lib.world()
    tonic, cordial = (play(lib, 1, f"to:{s}", 5, using=steered((("bryony_gran_tired", s),))) for s in ("gran_tonic", "gran_cordial"))
    assert tonic.failures == cordial.failures == ()

    def planted(runs: tuple[Run, ...]) -> list[str]:
        return [f.violation.detail for f in check_reached(world, runs) if "planted" in f.violation.detail
                and f.violation.invariant == CONTENT_REACHED]

    assert planted((cordial,)) == ["planted_after_tonic came in no steered run", "planted_unplaced came in no steered run"]
    assert planted((cordial, tonic)) == ["planted_unplaced came in no steered run"]
    assert ("planted_after_tonic", "bryony_friend_awake") in tonic.readout.taken  # served, so its case is taken on
    unserved = replace(tonic, readout=replace(tonic.readout, taken=set()))
    assert planted((cordial, unserved))[0] == "bryony_friend_awake on planted_after_tonic was taken on in no steered run"


def _day_one(lib: Library) -> list[Run]:
    return [play(lib, seed, "obliging", 2, checked=False) for seed in range(1, 5)]


def test_every_customer_on_day_one_asks_wrong_and_a_draw_with_the_filter_off_goes_red():
    world = library().world()
    assert [d.customers_ask for d in world.content.days.played if d.day == 1] == ["wrong"]
    came, wrong = check_asked(world, _day_one(library()))
    assert came == 4 and wrong == ()
    content = library().content
    days = tuple(replace(d, customers_ask=None) if d.day == 1 else d for d in content.days.played)
    off = replace(library(), content=replace(content, days=Days(days, content.days.unplaced)))
    came, wrong = check_asked(world, _day_one(off))
    assert came == 4 and wrong and {f.violation.invariant for f in wrong} == {CUSTOMERS_ASK}
