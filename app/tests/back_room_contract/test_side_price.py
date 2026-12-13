"""A threading tied with its side effect costs a year more (docs/decisions/workings.md, "A working may win with a side
effect"): the listing shows that price beside the clean one, tying it off pays it, and the year is derived from the side
outcome on `State.results`, so it is paid once: a renewal later costs the ordinary price, and the year stays paid."""
from dataclasses import replace

from gotobeds_app.api.back_room_views import night_work_view
from gotobeds_app.api.views.costs.costs import costs_view
from gotobeds_app.engine import (SIDE_YEARS, YEARS_LIMIT, Open, Renew, Serve, Slot, State, Thread, World, apply, keeping_price,
                                 new_game, night_work, takes_last_years, walk_day, years_after_next, years_more, years_spent)
from tests.back_room_contract.build import Keeping, RING_DUE_DAY, world
from gotobeds_app.services import shipped
from tests.rings_contract.build import hung_and_clear, night_of
from tests.rings_contract.build import world as wall_world
from tests.visits_contract.build import to_slot

CLEAN, SIDE = ("a", "b", "c"), ("b", "a", "c")


class SideKeeping(Keeping):
    costs_more = frozenset({"o_kept_side"})

    def tie(self, charms: tuple[str, ...]) -> str:
        return "o_kept_side" if charms == SIDE else super().tie(charms)


def side_world(w: World) -> World:
    return replace(w, keepings={"k": SideKeeping()})


def owed_night(w: World) -> State:
    return to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night")


def test_the_listing_shows_the_side_price_a_year_over_the_clean_one() -> None:
    w = side_world(world())
    [work] = night_work(owed_night(w), w)
    assert (work.years, work.years_side) == (3, 3 + SIDE_YEARS)
    [plain] = night_work(owed_night(world()), world())
    assert plain.years_side is None


def test_tying_off_with_the_side_effect_pays_the_side_price_and_clean_pays_the_clean_one() -> None:
    w = side_world(world())
    night = owed_night(w)
    [work] = night_work(night, w)
    side, clean = apply(night, Thread("v_pat", SIDE), w), apply(night, Thread("v_pat", CLEAN), w)
    assert side.results[-1] == ("v_pat", "o_kept_side") and years_more(side, w) == SIDE_YEARS
    assert years_spent(side, w) - years_spent(night, w) == work.years_side
    assert years_spent(side, w) == years_after_next(night, w, SIDE_YEARS)
    assert years_spent(clean, w) - years_spent(night, w) == work.years and years_more(clean, w) == 0
    assert side.workings == clean.workings, "a side effect is not a second working"


def test_a_renewal_after_a_side_effect_costs_the_ordinary_price_and_the_year_stays_paid() -> None:
    w = side_world(wall_world())
    night = replace(night_of(hung_and_clear(w), RING_DUE_DAY), results=(("v_pat", "o_kept_side"),))
    after = apply(night, Renew("r"), w)
    assert years_spent(after, w) - years_spent(night, w) == keeping_price(night)
    assert after.results == night.results and years_more(after, w) == SIDE_YEARS


def test_the_side_year_counts_toward_the_walk() -> None:
    w = side_world(world())
    paid = replace(new_game(1, w), workings=((1, "keeping"),) * 7)
    assert years_spent(paid, w) == 42 and takes_last_years(paid, w)
    with_side = replace(paid, results=(("v_pat", "o_kept_side"),))
    assert years_spent(with_side, w) == 43 and walk_day(with_side, w) is None
    assert walk_day(replace(with_side, workings=((1, "keeping"),) * 8), w) == 2


def test_walk_day_is_exact_while_no_running_price_total_falls_within_the_side_years_below_the_limit() -> None:
    """`walk_day` counts the side years from the first working, since a result carries no day: it can name an earlier
    dawn only when a running total of the prices alone sits within the side years a save can pay below the limit."""
    lib = shipped()
    most = SIDE_YEARS * sum(case.side is not None for case in lib.threadings.values())
    assert most >= 1, "control: the shipped cottage keeping has a side effect"
    w = world()
    totals = [years_spent(replace(new_game(1, w), workings=((1, "keeping"),) * k), w) for k in range(1, 12)]
    assert totals[-1] >= YEARS_LIMIT
    assert not [t for t in totals if YEARS_LIMIT - most <= t < YEARS_LIMIT], totals


def owed_cottage_night(world: World) -> State:
    """A night with the cottage's keeping owed, set up on a new save: playing to day 71 costs more than a test's time."""
    entry = Open("bryony_keep_cottage", 4, outcome="bryony_asked_cottage", works="cottage")
    return replace(new_game(1, world), slot=Slot.NIGHT, hours_left=6, ledger=(entry,), workings=((1, "keeping"),) * 2)


def test_the_cottage_lists_its_side_price_and_tying_the_latch_in_leaves_the_years_it_showed() -> None:
    world = shipped().world()
    night = owed_cottage_night(world)
    [work] = night_work_view(night, world)
    side = work.side
    assert side is not None and side.years == work.years + 1 == 6
    assert side.years_after_next == costs_view(night, world).years_after_next + 1 == 13
    tied = apply(night, Thread("bryony_keep_cottage", ("grass", "key", "nail", "latch_string")), world)
    assert tied.results[-1] == ("bryony_keep_cottage", "cottage_kept_latch") and years_spent(tied, world) == side.years_after_next
    clean = apply(night, Thread("bryony_keep_cottage", ("feather", "latch_string", "key", "nail")), world)
    assert clean.results[-1] == ("bryony_keep_cottage", "cottage_kept") and years_spent(clean, world) == side.years_after_next - 1
