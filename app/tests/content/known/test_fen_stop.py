"""Bryony on the afternoon of day 261 as shipped (#1228): with the one reed salve still in the shop she asks for it
(`bryony_fen_edge`); once any other trade has taken it she calls with nothing to trade (`bryony_fen_stop`) and can still be
asked for the sundew Josiah's shawl needs. One of the two comes wherever the calling back was taught, never both."""
from dataclasses import replace
from itertools import product

import pytest

from gotobeds_app.api.views.exits import exit_of
from gotobeds_app.engine import (
    SLOT_HOURS, Choose, Next, Slot, Source, State, Trade, apply, counter, expected_on, new_game, schedule,
)
from gotobeds_app.engine.counter.news import opening_lines
from gotobeds_app.services import shipped
from gotobeds_app.sim.guarantee import check_accepted

LIB = shipped()
WORLD = LIB.world()
TRADE, STOP = "bryony_fen_edge", "bryony_fen_stop"
TAUGHT = (("wat_teaches_calling", "browband_called"),)
LATE = (("wat_teaches_calling", "left"), ("wat_teaches_again", "browband_called"))
GONE = {
    "to Wilf, July let go": (*TAUGHT, ("wilf_eels", "traded"), ("bryony_reed_cuts", "left")),
    "to Wilf, taught late": (("wilf_eels", "traded"), *LATE),
    "to Bryony in July": (("wilf_eels", "left"), *TAUGHT, ("bryony_reed_cuts", "traded")),
}
"""Each state the salve is gone in by day 261."""


def at(day: int, slot: Slot, results: tuple[tuple[str, str], ...], **fields: object) -> State:
    return replace(new_game(2, WORLD), day=day, slot=slot, hours_left=SLOT_HOURS[slot], results=results, **{"stock": (), **fields})


def came(state: State) -> list[str]:
    out: list[str] = []
    while (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


@pytest.mark.parametrize("results", GONE.values(), ids=GONE)
def test_with_the_salve_gone_she_calls_with_no_trade_and_can_be_asked_for_sundew(results: tuple[tuple[str, str], ...]) -> None:
    afternoon = at(261, Slot.AFTERNOON, results, stock=(("sleep_tea", 1),))
    assert counter(afternoon, WORLD) == STOP and TRADE not in came(afternoon)
    asked = apply(afternoon, Source("bryony_sundew"), WORLD)
    assert [(c.day, c.sourcing) for c in asked.coming] == [(263, "bryony_sundew")] and counter(asked, WORLD) == STOP
    after = apply(asked, Next(), WORLD)
    assert dict(after.results)[STOP] == "seen" and TRADE not in dict(after.results)
    said = exit_of(asked, after, Next(), WORLD)
    assert said is not None and said[0] == "bryony_fen_stop_goes"


@pytest.mark.parametrize("results", GONE.values(), ids=GONE)
def test_with_the_salve_gone_the_shawl_taken_with_nothing_on_the_shelf_can_be_finished(results: tuple[tuple[str, str], ...]) -> None:
    before = at(261, Slot.MORNING, results)
    assert counter(before, WORLD) == "josiah_shawl"
    assert check_accepted(before, apply(before, Choose("josiah_shawl", "josiah_shawl_owed"), WORLD), LIB, WORLD) == []


@pytest.mark.parametrize("results", GONE.values(), ids=GONE)
def test_neither_echo_of_the_trade_follows_the_stop(results: tuple[tuple[str, str], ...]) -> None:
    after = came(at(275, Slot.AFTERNOON, (*results, (STOP, "seen"))))
    assert after and not {"echo_bryony_fen_salved", "echo_bryony_fen_left"} & set(after)
    assert "echo_bryony_fen_left" in came(at(275, Slot.AFTERNOON, (*TAUGHT, (TRADE, "left")))), "the probe sees an echo that comes"


@pytest.mark.parametrize(("results", "asks"), [
    ((("wilf_eels", "left"), *TAUGHT, ("bryony_reed_cuts", "left")), "bryony_wants_salve_again_left"),
    ((("wilf_eels", "left"), *LATE), "bryony_wants_salve_again"),
], ids=("let go in July", "taught late"))
def test_with_the_salve_here_she_asks_for_it_and_only_the_trade_comes(results: tuple[tuple[str, str], ...], asks: str) -> None:
    afternoon = at(261, Slot.AFTERNOON, results, stock=(("reed_salve", 1),))
    assert counter(afternoon, WORLD) == TRADE
    assert opening_lines(afternoon, WORLD, WORLD.content.visit_by_id[TRADE]) == ("bryony_back_from_brambles", asks)
    for command in (Trade(TRADE), Next()):
        assert STOP not in came(apply(afternoon, command, WORLD)), command


def test_exactly_one_comes_wherever_the_calling_was_taught_and_the_calendar_lists_her_either_way() -> None:
    seen: set[tuple[str, ...]] = set()
    for first, again, wilf, july in product(("browband_called", "left", "none", "declined"), (None, "browband_called", "left", "none"),
                                            ("traded", "left", None), ("traded", "left", None)):
        if again is not None and first != "left" or wilf == july == "traded":
            continue
        results = tuple((b, r) for b, r in (("wilf_eels", wilf), ("wat_teaches_calling", first), ("bryony_reed_cuts", july),
                                            ("wat_teaches_again", again)) if r is not None)
        both = tuple(b for b in came(at(261, Slot.AFTERNOON, results)) if b in (TRADE, STOP))
        taught = "browband_called" in (first, again)
        assert both == ((STOP if "traded" in (wilf, july) else TRADE,) if taught else ()), results
        assert ("bryony" in expected_on(at(259, Slot.MORNING, results), WORLD, 261)) == taught, results
        [day] = [d for d in schedule(at(259, Slot.MORNING, results), WORLD).certain if d.day == 261]
        assert (TRADE in {a.ref for a in day.arrivals}) == (both == (TRADE,)), "her valerian is shown only with the trade"
        seen.add(both)
    assert seen == {(), (TRADE,), (STOP,)}


def test_no_other_scene_of_hers_can_be_asked() -> None:
    assert [s.id for s in WORLD.content.scenes if s.stops_by] == [STOP]
    echo = at(275, Slot.AFTERNOON, (*TAUGHT, (TRADE, "left")), stock=(("sleep_tea", 1),))
    while counter(echo, WORLD) != "echo_bryony_fen_left":
        echo = apply(echo, Next(), WORLD)
    with pytest.raises(Exception, match="not_today"):
        apply(echo, Source("bryony_sundew"), WORLD)
