"""Every offer has its echo (`content/when_checks.py`, `check_echoes`): a beat waiting on the offer standing `"declined"` alone, placed
after the last day it can be turned down; an offer with no played day after that day is left to the endings. The
shipped content passes, and the simulator's offer check goes red on an offer no open slot can finish."""
from typing import Any

from gotobeds_app.content import load_content
from gotobeds_app.content.when_checks import check_echoes
from gotobeds_app.engine import Next, World, calendar_from_data, content_from_data, new_game
from gotobeds_app.sim.deadlines import check_offer

from tests.back_room_contract import build as bb
from tests.visits_contract import build as b


def _content(echo_day: int | None, echo_is: tuple[str, ...] = ("declined",), last_day: int = 9) -> Any:
    data = b.content_data([(1, b.day_of(["d_three"])), (last_day, b.day_of(["s_one"]))])
    if echo_day is not None:
        data["scenes"].append({"id": "echo", "cast": ["wilf"], "lines": ["l_req"], "source": "draft",
                               "when": {"beat": "d_three", "is": list(echo_is)}})
        days = data["days"]["played"]
        days.insert(1, {"day": echo_day, "morning": ["echo"], "afternoon": [], "night": [], "source": "draft"})
    return content_from_data(data)


def test_an_offer_with_its_echo_after_its_due_day_passes() -> None:
    assert check_echoes(_content(5)) == ()


def test_an_offer_with_no_echo_or_one_that_could_come_before_it_is_settled_is_reported() -> None:
    for content in (_content(None), _content(4), _content(5, ("declined", "none"))):
        assert [(p.where, p.reason) for p in check_echoes(content)] == [("visits[0]", "decline_without_echo")]


def test_an_offer_with_no_played_day_after_it_is_left_to_the_endings() -> None:
    assert check_echoes(_content(None, last_day=4)) == ()


def test_every_shipped_offer_with_a_day_after_it_has_an_echo() -> None:
    assert check_echoes(load_content().content) == ()


def test_the_simulator_reports_an_offer_that_cannot_be_finished_alone() -> None:
    w = b.world([(1, b.day_of(["s_one", "d_three"]))])
    state = b.start(w)
    assert check_offer(state, b.do(state, w, Next()), w) == []
    cal = b.calendar_data()
    cal["events"].append({"id": "dark", "name": "Dark", "when": {"dates": ["2026-02-02", "2026-02-03", "2026-02-04"]},
                          "closes": ["night"]})  # v_reg owes a ring by day 3, and nights 1 to 3 are closed
    dark = World(calendar_from_data(cal), content_from_data(bb.content_data()), {"case": bb.Case()}, {"k": bb.Keeping()})
    first = new_game(1, dark)
    found = check_offer(first, b.do(first, dark, Next()), dark)
    assert [v.invariant for v in found] == ["offer_impossible"]
