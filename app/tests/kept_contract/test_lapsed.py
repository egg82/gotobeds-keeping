"""`StateView.lapsed`: an ordinary customer's lapsed promise, up from the end of its due day through the first played day
after it."""
from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.test_make_http import Save
from tests.kept_contract import walk as w
from tests.kept_contract.walk import AMOS, IVY, Maker

BRYONY = "bryony_gran_tired"


def played_after(day: int) -> int:
    return min(d.day for d in shipped().world().content.days.played if d.day > day)


def by_slot(save: Save, start: int, stop: int) -> dict[tuple[int, str], list[str]]:
    """The notes up at every slot play stands on from `start` to `stop` inclusive."""
    seen: dict[tuple[int, str], list[str]] = {}
    state = w.advance(save, start, answer=None)
    while state.day <= stop:
        seen[state.day, state.slot.value] = w.lapsed(save.state())
        slot = ("morning", "afternoon", "night").index(state.slot.value)
        state = w.advance(save, state.day + (slot == 2), ("afternoon", "night", "morning")[slot], answer=None)
    return seen


def test_notes_go_up_when_the_due_day_is_over_and_stay_through_the_next_played_day(make_client: Maker) -> None:
    last = played_after(13)
    assert last == played_after(12) == 16
    save = w.new(make_client)
    w.advance(save, 12)
    seen = by_slot(save, 12, last + 1)
    assert {day for day, _ in seen} >= {12, 13, last, last + 1}
    assert len([1 for day, _ in seen if day == last]) > 1
    for (day, slot), notes in seen.items():
        expected = [] if day <= 12 or day > last else [AMOS] if day == 13 else [AMOS, IVY]
        assert notes == expected, (day, slot)


def test_a_customer_let_go_at_the_counter_or_served_the_wrong_thing_leaves_no_note(make_client: Maker) -> None:
    for answer in (None, w.WRONG):
        save = w.new(make_client)
        state = w.advance(save, 14, answer=answer)
        served = {visit for visit, _ in state.results}
        assert {AMOS, IVY} <= served and save.state()["lapsed"] == [], answer


def test_a_patrons_lapsed_promise_leaves_no_note(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 14, answer=None, first=engine.Serve(BRYONY, "bryony_sleepless", "sleep_tea"))
    state = save.state()
    assert state["day"] > 13 and BRYONY not in [e["visit"] for e in state["ledger"]]
    assert state["lapsed"] == []
