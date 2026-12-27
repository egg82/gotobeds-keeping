"""`end-slot-preview`'s `due_today`, `due_today_all` and `lets_go`: the promises due today that one command would still
keep."""
from gotobeds_app import engine
from tests.api.test_make_http import Save
from tests.kept_contract import walk as w
from tests.kept_contract.walk import AMOS, IVY, OINTMENT, Maker

BRYONY = "bryony_gran_tired"
MAKE = engine.Make(OINTMENT)


def asked(make_client: Maker, day: int, slot: str = "morning", camphor: int = 1, save_seed: int | None = None) -> Save:
    save = w.new(make_client, save_seed)
    w.advance(save, day, slot, camphor=camphor)
    w.clear_counter(save)
    state = save.state()
    assert (state["day"], state["slot"], w.held(state, "camphor")) == (day, slot, camphor)
    return save


def owed(save: Save) -> dict[str, int]:
    return {e["visit"]: e["due"]["day"] for e in save.state()["ledger"] if e["owes"]}


def nothing_to_ask(save: Save) -> None:
    view = w.preview(save)
    assert (view["due_today"], view["due_today_all"], view["lets_go"]) == ([], True, False)


def test_a_unit_set_aside_for_someone_else_does_not_count(make_client: Maker) -> None:
    save = asked(make_client, 12)
    w.do(save, MAKE, engine.SetAside(IVY))
    assert {e["visit"]: e["set_aside"] for e in save.state()["ledger"] if e["owes"]} == {AMOS: False, IVY: True}
    nothing_to_ask(save)


def test_a_patrons_promise_is_listed_too(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 13, answer=None, first=engine.Serve(BRYONY, "bryony_sleepless", "sleep_tea"))
    w.clear_counter(save)
    assert owed(save) == {BRYONY: 13}
    assert w.due(w.preview(save)) == [(BRYONY, "make")]


def shared(make_client: Maker, camphor: int) -> Save:
    save = asked(make_client, 48, camphor=camphor, save_seed=w.SHARED_SEED)
    assert sorted(owed(save).items()) == [(AMOS, 48), (IVY, 48)]
    return save


def in_ledger_order(save: Save, how: str) -> list[tuple[str, str]]:
    return [(e["visit"], how) for e in save.state()["ledger"] if e["owes"]]


def test_two_promises_need_the_hours_for_both_makes(make_client: Maker) -> None:
    save = shared(make_client, 2)
    view = w.preview(save)
    assert w.due(view) == in_ledger_order(save, "make") and view["due_today_all"] is True
    w.do(save, engine.Wait(save.state()["hours_left"] - 1))
    view = w.preview(save)
    assert w.due(view) == in_ledger_order(save, "make") and view["due_today_all"] is False


def test_one_on_the_shelf_and_no_camphor_keeps_only_one_of_two(make_client: Maker) -> None:
    save = shared(make_client, 1)
    w.do(save, MAKE)
    view = w.preview(save)
    assert (w.due(view), view["due_today_all"]) == (in_ledger_order(save, "set_aside"), False)


def test_once_an_ending_is_fixed_nothing_is_due_and_no_note_is_up(make_client: Maker) -> None:
    save = w.new(make_client)
    save.send("serve", {"visit": BRYONY, "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    world = w.world_of(save)
    w.seed(save, lambda s: None if engine.frozen(s) else
           engine.EndSlot() if engine.counter(s, world) is None else engine.Next())
    state = save.state()
    assert state["ending_fixed"] is True
    view = w.preview(save)
    assert (view["due_today"], view["due_today_all"], state["lapsed"]) == ([], True, [])
