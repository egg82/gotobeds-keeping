"""The reach check (`sim/branches/reached.py`) goes red on a visit or case no steered run reaches, and stays quiet once a
run reaches it, and on a pool visit the draw over its named seeds never brings (a `when` that never holds, no bag, or a
bag too big to draw); its customer check goes red on a day-one customer who asks for the right remedy, which only a draw with
day one's `customers_ask` filter off can bring. A gated daylight ask its branch run aims at its pick still goes red when
its beat cannot come."""

from dataclasses import replace

from gotobeds_app.content import Library
from gotobeds_app.engine import Customer, Days, Slot, When
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.check import check_branches
from gotobeds_app.sim.branches.reached import (
    CONTENT_REACHED, CUSTOMERS_ASK, DRAW_SEEDS, check_asked, check_feast_lines, check_reached,
)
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


def test_a_feast_line_no_run_says_goes_red_and_one_that_is_said_stays_quiet():
    world = library().world()
    feasts = [(p.id, n.line) for p in world.content.villagers for n in p.news if n.tag == "feast"]
    assert ("wilf", "wilf_news_shrove_pancakes") in feasts
    run = play(library(), 1, "diligent", 2, checked=False)

    def unsaid(said: tuple[tuple[str, str, int], ...]) -> list[str]:
        said_run = replace(run, state=replace(run.state, said=said))
        return [f.violation.detail for f in check_feast_lines(world, (said_run,))]

    assert len(unsaid(())) == len(feasts) and check_feast_lines(world, ()) != ()
    assert unsaid(tuple(("somewhere", line, 10) for _, line in feasts)) == []
    assert unsaid((("somewhere", "wilf_news_shrove_pancakes", 10),)) == [
        f"{line}, {who}'s feast line, was said in no run" for who, line in feasts if line != "wilf_news_shrove_pancakes"]


def test_a_feast_line_in_a_visit_opening_counts_as_said_and_goes_red_when_placed_nowhere():
    lib = library()
    run = play(lib, 1, "diligent", 21, checked=False)
    pancakes = "wilf_news_shrove_pancakes"
    assert ("wilf_knot", pancakes, 20) in run.state.said
    assert not [f for f in check_feast_lines(lib.world(), (run,)) if pancakes in f.violation.detail]
    content = lib.content
    bare = tuple(replace(v, opening=tuple(x for x in v.opening if x != pancakes)) for v in content.visits)
    gone = replace(lib, content=replace(content, visits=bare))
    run = play(gone, 1, "diligent", 21, checked=False)
    assert pancakes not in {line for _, line, _ in run.state.said}
    assert [f.violation.detail for f in check_feast_lines(gone.world(), (run,)) if pancakes in f.violation.detail] == [
        f"{pancakes}, wilf's feast line, was said in no run"]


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


def _pooled(copies: int = 1, seasons: tuple[str, ...] | None = ("thaw",), when: When | None = None,
            like_id: str = "hob_cough_chesty") -> Library:
    """The shipped content with `copies` copies of a pool visit planted in the pool, drawing in `seasons`."""
    lib, content = library(), library().content
    assert content.customers is not None
    like = content.visit_by_id[like_id]
    planted = tuple(replace(like, id=f"planted_pool_{i}", when=when) for i in range(copies))
    pool = replace(content.customers, pool=(*content.customers.pool, *(Customer(v.id, seasons, "draft") for v in planted)))
    return replace(lib, content=replace(content, visits=(*content.visits, *planted), customers=pool))


def _unreached_pool(lib: Library) -> list[str]:
    """What the reach check says of the planted pool visits when only the draw can bring them."""
    return [f.violation.detail for f in check_reached(lib.world(), ()) if "planted_pool" in f.violation.detail]


def test_a_pool_visit_comes_by_the_draw_over_the_named_seeds_with_no_steered_run():
    assert list(DRAW_SEEDS) == list(range(1, 51))
    assert _unreached_pool(_pooled()) == []
    world = library().world()
    pool = world.content.customers.visits if world.content.customers else frozenset[str]()
    assert pool and not [f for f in check_reached(world, ()) if f.violation.detail.split(" ")[0] in pool], \
        "every shipped pool visit comes by the draw alone"


def test_a_pool_visit_whose_when_never_holds_goes_red():
    never = When("bryony_gran_tired", ("never_an_outcome",))
    assert _unreached_pool(_pooled(when=never)) == ["planted_pool_0 came in no steered run and no draw over seeds 1-50"]


def test_a_pool_visit_in_no_bag_goes_red():
    assert _unreached_pool(_pooled(seasons=())) == ["planted_pool_0 came in no steered run and no draw over seeds 1-50"]


def test_a_pool_visit_the_draw_starves_over_the_named_seeds_goes_red():
    starved = _unreached_pool(_pooled(copies=200, seasons=("harvest",)))
    assert starved and all(d.endswith("came in no steered run and no draw over seeds 1-50") for d in starved)


def test_a_gated_daylight_ask_aimed_at_its_pick_still_goes_red_when_its_beat_cannot_come():
    lib = library()
    content = lib.content
    days = tuple(replace(d, beats={s: tuple(b for b in bs if b != "agnes_wart") + (("agnes_wart",) if d.day == 37 and s == Slot.AFTERNOON else ())
                                   for s, bs in d.beats.items()}) for d in content.days.played)
    planted = replace(lib, content=replace(content, days=Days(days, content.days.unplaced)))
    runs = tuple(b.run for b in check_branches(planted, only=frozenset({"agnes_wart"}), checked=False))
    assert len(runs) == 1, "a steered run is played, aimed at her pick"
    found = [f.violation.detail for f in check_reached(planted.world(), runs) if "agnes_wart" in f.violation.detail]
    assert found == ["agnes_wart came in no steered run"], "Agnes cannot have come home by day 37, so no aim at her pick helps"
