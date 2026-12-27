"""A villager who calls with nothing to trade can still be asked for an ingredient: once the one reed salve is gone, Bryony
comes on day 261 without a trade, and the sundew Josiah's shawl needs can be asked of her, so the promise can be kept."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.exits import exit_of
from gotobeds_app.engine import SLOT_HOURS, Choose, Next, Slot, Source, State, apply, counter, new_game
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
