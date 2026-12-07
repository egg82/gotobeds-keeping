"""Lettice's supper at the Bells (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and the
odd one is off"): the afternoon of day 31 closes on it once her passing gossip was shown, and on an ordinary vignette
when it was not."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.content.news.checks import check_speaker_news
from gotobeds_app.engine import ContentFormatError, Slot, State
from gotobeds_app.engine.content import idle_from_data
from gotobeds_app.services import shipped

WORLD = shipped().world()
SCENE = "lettice_passes_gossip"
SUPPER = "idle_bells_supper"
OLDER = tuple((v.id, v.line, 20) for v in (WORLD.content.idle.once if WORLD.content.idle else ()) if v.line != SUPPER)


def done(day: int, slot: Slot, shown: bool) -> State:
    """A state whose slot holds nothing more, with every beat the day placed there behind it and the other `once`
    vignettes, which a played month has long said, written down."""
    played = WORLD.content.played_by_day.get(day)
    beats = played.beats[slot] if played is not None else ()
    state = State(seed=5, day=day, slot=slot, hours_left=4, turn=1, beat=len(beats),
                  results=((SCENE, "seen"),) if shown else (), said=OLDER)
    assert engine.slot_done(state, WORLD)
    return state


def test_the_afternoon_of_day_31_closes_on_the_supper_once_the_gossip_was_shown() -> None:
    state = done(31, Slot.AFTERNOON, True)
    assert engine.closing_line(state, WORLD) == SUPPER


def test_it_is_said_once() -> None:
    state = done(31, Slot.AFTERNOON, True)
    ended = engine.apply(state, engine.EndSlot(), WORLD)
    assert any(line == SUPPER for _, line, _ in ended.said)
    again = replace(done(31, Slot.AFTERNOON, True), said=ended.said)
    assert engine.closing_line(again, WORLD) != SUPPER


def test_without_the_gossip_the_afternoon_closes_on_something_else() -> None:
    assert engine.closing_line(done(31, Slot.AFTERNOON, False), WORLD) != SUPPER


def test_a_once_vignette_waiting_on_an_unknown_beat_is_named() -> None:
    content = WORLD.content
    idle = content.idle
    assert idle is not None
    last = idle.once[-1]
    assert last.when is not None
    once = replace(last, when=replace(last.when, beat="nobody"))
    found = [(p.where, p.reason) for p in check_speaker_news(replace(content, idle=replace(idle, once=(once,))))]
    assert found == [("idle.once[0].when.beat", "unknown_id")]


def test_it_is_said_that_night_or_not_at_all() -> None:
    assert engine.closing_line(done(32, Slot.AFTERNOON, True), WORLD) != SUPPER
    assert engine.closing_line(done(40, Slot.AFTERNOON, True), WORLD) != SUPPER


def test_a_last_day_before_the_first_is_refused() -> None:
    once = {"id": "a", "line": "la", "from_day": 31, "to_day": 30, "source": "draft"}
    with pytest.raises(ContentFormatError) as e:
        idle_from_data({"off_one_in": 5, "source": "draft", "vignettes": [{"id": "b", "line": "lb", "source": "draft"}], "once": [once]})
    assert (e.value.where, e.value.reason) == ("once[0].to_day", "bad_value")
