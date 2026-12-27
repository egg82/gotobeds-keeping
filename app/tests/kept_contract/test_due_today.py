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


def test_the_day_before_the_due_day_lists_nothing(make_client: Maker) -> None:
    save = asked(make_client, 11)
    assert owed(save) == {AMOS: 12, IVY: 13}
    nothing_to_ask(save)


def test_the_players_case_lists_amos_alone_as_a_make(make_client: Maker) -> None:
    save = asked(make_client, 12)
    w.do(save, engine.Wait(1))
    assert save.state()["hours_left"] == 3 and owed(save) == {AMOS: 12, IVY: 13}
    view = w.preview(save)
    [entry] = view["due_today"]
    assert (entry["visit"], entry["how"], entry["villager"]["id"], entry["remedy"]["id"]) == (AMOS, "make", "amos", OINTMENT)
    assert entry["villager"]["name"] and entry["remedy"]["name"]
    assert (view["due_today_all"], view["lets_go"]) == (True, True)
    w.do(save, engine.Make(OINTMENT, AMOS))
    nothing_to_ask(save)


def test_the_last_hour_is_enough_and_no_hours_are_not(make_client: Maker) -> None:
    save = asked(make_client, 12)
    w.do(save, engine.Wait(save.state()["hours_left"] - 1))
    assert w.due(w.preview(save)) == [(AMOS, "make")]
    w.do(save, engine.Wait(1))
    nothing_to_ask(save)


def test_an_input_not_held_lists_nothing(make_client: Maker) -> None:
    save = asked(make_client, 12, camphor=0)
    assert save.state()["hours_left"] > 0 and owed(save)[AMOS] == 12
    nothing_to_ask(save)


def test_the_afternoon_of_the_due_day_still_lists_it(make_client: Maker) -> None:
    assert w.due(w.preview(asked(make_client, 12, "afternoon"))) == [(AMOS, "make")]


def test_at_night_a_make_does_not_count(make_client: Maker) -> None:
    save = asked(make_client, 12, "night")
    assert owed(save)[AMOS] == 12
    view = w.preview(save)
    assert (view["due_today"], view["due_today_all"]) == ([], True)
    assert view["lets_go"] is bool(view["lapses"]), "as before: the day turning lets Amos's promise lapse"


def test_a_remedy_on_the_shelf_is_set_aside_with_no_hours_left_and_at_night(make_client: Maker) -> None:
    save = asked(make_client, 12)
    w.do(save, MAKE)
    w.do(save, engine.Wait(save.state()["hours_left"]))
    view = w.preview(save)
    assert save.state()["hours_left"] == 0
    assert (w.due(view), view["due_today_all"], view["lets_go"]) == ([(AMOS, "set_aside")], True, True)
    w.advance(save, 12, "night")
    assert save.state()["day"] == 12 and w.due(w.preview(save)) == [(AMOS, "set_aside")]
    w.do(save, engine.SetAside(AMOS))
    assert w.due(w.preview(save)) == []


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


def test_two_promises_and_camphor_for_one_are_both_listed_and_not_all_keepable(make_client: Maker) -> None:
    save = shared(make_client, 1)
    view = w.preview(save)
    assert w.due(view) == in_ledger_order(save, "make")
    assert (view["due_today_all"], view["lets_go"]) == (False, True)


def test_two_promises_need_the_hours_for_both_makes(make_client: Maker) -> None:
    save = shared(make_client, 2)
    view = w.preview(save)
    assert w.due(view) == in_ledger_order(save, "make") and view["due_today_all"] is True
    w.do(save, engine.Wait(save.state()["hours_left"] - 1))
    view = w.preview(save)
    assert w.due(view) == in_ledger_order(save, "make") and view["due_today_all"] is False


def test_one_on_the_shelf_and_camphor_for_another_keeps_both(make_client: Maker) -> None:
    save = shared(make_client, 2)
    w.do(save, MAKE)
    assert w.held(save.state(), "camphor") == 1, "Ivy could be set aside or made: the shelf is what is named"
    view = w.preview(save)
    assert (w.due(view), view["due_today_all"]) == (in_ledger_order(save, "set_aside"), True)


def test_one_on_the_shelf_and_no_camphor_keeps_only_one_of_two(make_client: Maker) -> None:
    save = shared(make_client, 1)
    w.do(save, MAKE)
    view = w.preview(save)
    assert (w.due(view), view["due_today_all"]) == (in_ledger_order(save, "set_aside"), False)


def test_end_is_still_accepted_when_it_asks_and_does_what_the_engine_previews(make_client: Maker) -> None:
    save = w.new(make_client)
    w.advance(save, 12, camphor=1)
    state = w.clear_counter(save)
    view = w.preview(save)
    engines = engine.preview_end_slot(state, w.world_of(save))
    assert (w.due(view), view["lets_go"]) == ([(AMOS, "make")], True)
    assert (view["hours_unspent"], view["next_slot"]) == (engines.hours_unspent, engines.next_slot.value)
    assert len(view["ahead"]) == len(engines.ahead) and len(view["lapses"]) == len(engines.lapses)
    w.do(save, engine.EndSlot())
    after = engine.apply(state, engine.EndSlot(), w.world_of(save))
    got = save.state()
    assert (got["day"], got["slot"], [e["visit"] for e in got["ledger"]]) == (
        after.day, after.slot.value, [o.visit for o in after.ledger])


def test_a_promise_already_set_aside_is_not_listed_though_it_could_be_made_again(make_client: Maker) -> None:
    save = shared(make_client, 2)
    w.do(save, engine.Make(OINTMENT, AMOS))
    assert w.held(save.state(), "camphor") == 1
    view = w.preview(save)
    assert (w.due(view), view["due_today_all"]) == ([(IVY, "make")], True)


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
