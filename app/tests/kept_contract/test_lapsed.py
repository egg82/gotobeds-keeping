"""`StateView.lapsed`: an ordinary customer's lapsed promise, up from the end of its due day through the first played day
after it; and the line `customer_promised`."""
from collections import Counter

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.test_make_http import Save
from tests.kept_contract import walk as w
from tests.kept_contract.walk import AMOS, IVY, OINTMENT, Maker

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


def test_a_note_names_the_villager_the_remedy_and_the_due_day_and_offers_nothing(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 13)
    state = save.state()
    [note] = state["lapsed"]
    assert set(note) == {"visit", "villager", "remedy", "due"}
    assert (note["visit"], note["villager"]["id"], note["remedy"]["id"], note["due"]["day"]) == (AMOS, "amos", OINTMENT, 12)
    assert note["villager"]["name"] and note["remedy"]["name"]
    assert [e["visit"] for e in state["ledger"] if e["owes"]] == [IVY]
    for kind, code in (("let_it_go", "not_here"), ("set_aside", "not_owed")):
        refused = save.send(kind, {"visit": AMOS})
        assert (refused.status_code, refused.json()) == (422, {"error": code})


def test_a_promise_let_go_before_or_on_its_due_day_leaves_no_note(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 7)
    w.do(save, engine.LetItGo(IVY))
    w.advance(save, 12)
    w.do(save, engine.LetItGo(AMOS))
    w.advance(save, 14, answer=None)
    state = save.state()
    assert ([e for e in state["ledger"] if e["owes"]], state["lapsed"]) == ([], [])


def test_a_promise_set_aside_leaves_no_note_while_held_or_once_collected(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 12, camphor=1)
    w.do(save, engine.Make(OINTMENT, AMOS))
    assert w.lapsed(save.state()) == []
    w.advance(save, 14, answer=None)
    state = save.state()
    assert AMOS not in [e["visit"] for e in state["ledger"]], "Amos has collected it"
    assert w.lapsed(state) == [IVY]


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


def test_a_later_due_day_keeps_its_note_to_the_next_played_day_and_drops_it_after(make_client: Maker) -> None:
    last = played_after(48)
    save = w.new(make_client, w.SHARED_SEED)
    w.advance(save, 49)
    assert sorted(w.lapsed(save.state())) == [AMOS, IVY]
    assert {n["due"]["day"] for n in save.state()["lapsed"]} == {48}
    assert w.advance(save, last, answer=None).day == last
    assert sorted(w.lapsed(save.state())) == [AMOS, IVY]
    w.advance(save, last + 1, answer=None)
    assert w.lapsed(save.state()) == []


def test_the_promised_line_is_said_on_a_pool_serve_with_each_fill_once(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 4, answer=None)
    world = w.world_of(save)
    w.seed(save, lambda s: None if engine.counter(s, world) == AMOS else engine.Next())
    served = save.send("serve", {"visit": AMOS, "condition": "chilblains", "remedy": "comfrey"}).json()
    [line] = [ln for ln in served["said"] if ln["id"] == "customer_promised"]
    spoken = "".join(s["text"] for s in line["spans"])
    assert served["state"]["ledger"][-1]["villager"]["name"].split()[0] in spoken
    fills = Counter(s.fills for s in shipped().world().content.line_by_id["customer_promised"].spans if s.fills)
    assert fills == {"remedy": 1, "visitor": 1, "due": 1}
