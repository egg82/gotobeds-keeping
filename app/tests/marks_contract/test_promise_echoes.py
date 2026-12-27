"""The kept and lapsed promises' echoes (#760): what is said of a promise is what became of it, on the day after the
funeral for Bryony's keepings and on day 275 for Josiah's shawl."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped


def _slot(day: int, slot: str) -> tuple[str, ...]:
    played = shipped().content.played_by_day[day]
    return next(beats for s, beats in played.beats.items() if s.value == slot)


def _echo_day(gran: str, asked: tuple[tuple[str, str], ...] = (), cottage: str = "left", beats: int = 4) -> list[str]:
    """The lines of the first beats of Bryony's visit on the day after the funeral (day 75, morning), in the order
    they come, when her keeping of Gran ended as `gran` ("unmet" when it never came), `asked` is who asked for what, and
    the cottage's keeping ended as `cottage`."""
    world = shipped().world()
    state = replace(engine.State(seed=0, day=75, slot=engine.Slot.MORNING, hours_left=4, turn=0), beat=0, asked=asked,
                    results=(("bryony_keep_gran", gran), ("bryony_keep_cottage", cottage)))
    seen: list[str] = []
    for _ in range(beats):
        view = counter_view(state, world)
        if view is None:
            break
        seen += [x.id for x in view.lines if x.id not in seen]
        state = engine.apply(state, engine.Next(), world)
    assert seen
    return seen


GRAN_ECHO = ["echo_gran_refused_unsaid", "echo_gran_never_knew"]
GRAN_LAPSED = {"bryony": "echo_gran_lapsed_asked", "shop": "echo_gran_lapsed_offered"}
GRAN_BURIED = {"bryony": "echo_gran_lapsed_asked_buried", "shop": "echo_gran_lapsed_offered_buried"}
"""Her lapsed keeping said beside a kept cottage, where her word on the funeral follows, and said with the burial in it
on every other cottage ending."""
GRAN_ALL = {*GRAN_LAPSED.values(), *GRAN_BURIED.values()}


@pytest.mark.parametrize("gran", ["declined", "left"])
def test_the_funeral_day_remembers_a_keeping_she_asked_for_and_was_not_given(gran: str) -> None:
    ids = _echo_day(gran)
    assert ids.index("echo_bryony_in_black") < ids.index(GRAN_ECHO[0]) and ids.index(GRAN_ECHO[0]) + 1 == ids.index(GRAN_ECHO[1])
    assert not GRAN_ALL & set(ids)


@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_a_lapsed_keeping_is_said_as_a_yes_not_done_with_no_unsaid_line(asker: str) -> None:
    ids = _echo_day("none", (("gran", asker),))
    assert ids.index("echo_bryony_in_black") < ids.index(GRAN_BURIED[asker])
    assert not (set(GRAN_ECHO) | GRAN_ALL - {GRAN_BURIED[asker]}) & set(ids)
    assert ids.count("echo_bryony_in_black") == 1


@pytest.mark.parametrize("gran,asked", [("gran_kept", (("gran", "bryony"),)), ("unmet", ())])
def test_a_kept_or_unreached_keeping_has_no_such_line(gran: str, asked: tuple[tuple[str, str], ...]) -> None:
    assert not (set(GRAN_ECHO) | GRAN_ALL) & set(_echo_day(gran, asked))


def test_a_lapsed_keeping_beside_a_kept_cottage_is_read_by_who_asked_for_gran() -> None:
    ids = _echo_day("none", (("gran", "shop"), ("cottage", "bryony")), "cottage_kept")
    assert GRAN_LAPSED["shop"] in ids and not GRAN_ALL - {GRAN_LAPSED["shop"]} & set(ids)
    ids = _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "cottage_kept")
    assert GRAN_LAPSED["bryony"] in ids and not GRAN_ALL - {GRAN_LAPSED["bryony"]} & set(ids)


@pytest.mark.parametrize("cottage", ["cottage_kept", "cottage_kept_latch"])
@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_a_kept_cottage_leaves_the_burial_to_her_word_at_the_funeral(asker: str, cottage: str) -> None:
    ids = _echo_day("none", (("gran", asker), ("cottage", "bryony")), cottage, beats=6)
    assert ids.index(GRAN_LAPSED[asker]) < ids.index("bryony_after_funeral") and not set(GRAN_BURIED.values()) & set(ids)


@pytest.mark.parametrize("cottage", ["declined", "left", "none"])
@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_any_other_cottage_ending_has_the_burial_in_the_lapse_line(asker: str, cottage: str) -> None:
    ids = _echo_day("none", (("gran", asker), ("cottage", "bryony")), cottage, beats=6)
    assert GRAN_BURIED[asker] in ids and "bryony_after_funeral" not in ids and not set(GRAN_LAPSED.values()) & set(ids)


def test_a_lapsed_cottage_asks_for_the_key_after_the_neighbours_and_gran() -> None:
    ids = _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "none")
    assert ids.index("echo_cottage_unkept") < ids.index(GRAN_BURIED["bryony"]) < ids.index("echo_cottage_lapsed_said")
    assert "echo_cottage_lapsed_said" not in _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "left")


JOSIAH_ECHOES = ("echo_josiah_shawl_lapsed", "echo_shawl_promise_lapsed")
"""What Josiah says on day 275 of a shawl let go: the ask put off (`left`), and the promise let lapse (`none`, always owed)."""


@pytest.mark.parametrize(("standing", "said"), [("left", ["echo_josiah_shawl_lapsed"]), ("none", ["echo_shawl_promise_lapsed"]),
                                                ("declined", []), ("shawl_called", [])])
def test_a_shawl_let_go_is_said_once_by_the_way_it_went(standing: str, said: list[str]) -> None:
    world = shipped().world()
    state = replace(engine.State(seed=0, day=275, slot=engine.Slot.AFTERNOON, hours_left=4, turn=0), results=(("josiah_shawl", standing),))
    assert all(e in _slot(275, "afternoon") for e in JOSIAH_ECHOES)
    assert [e for e in JOSIAH_ECHOES if comes(state, world, e)] == said
