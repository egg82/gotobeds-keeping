"""Entries written by meeting someone (`met`) or by a beat reaching the counter (`shown`): what a villager's arrival and a
beat's lines showed (engine/standing/known.py, engine/standing/met.py)."""
import pytest

from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import ContentFormatError, EndSlot, Met, Next, Serve, Shown, State, apply, content_from_data, grimoire_from_data

from tests.grimoire_contract import build as gb
from tests.visits_contract import build as vb


def written(state: State) -> list[str]:
    return [x for x, _ in state.learned]


def test_met_and_shown_parse_to_their_villager_and_beat() -> None:
    g = grimoire_from_data({"tags": gb.TAGS, "entries": [gb.entry("m", {"met": "wilf"}), gb.entry("s", {"shown": "d_plain"})]})
    assert [e.learned for e in g.entries] == [Met("wilf"), Shown("d_plain")]


@pytest.mark.parametrize("learned", [{"met": "wilf", "is": ["seen"]}, {"shown": "d_plain", "beat": "d_plain"}])
def test_met_or_shown_with_anything_beside_it_is_refused(learned: dict[str, object]) -> None:
    with pytest.raises(ContentFormatError) as raised:
        grimoire_from_data({"tags": gb.TAGS, "entries": [gb.entry("e", learned)]}, "grimoire")
    assert raised.value.reason == "unknown_field"


def test_an_unknown_villager_or_beat_is_unknown_id_and_known_ones_are_sound() -> None:
    def problems(*entries: dict[str, object]) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in check_grimoire(content_from_data(gb.content_data(list(entries))), {}, {})]
    assert problems(gb.entry("m", {"met": "wilf"}), gb.entry("s", {"shown": "d_plain"})) == []
    assert problems(gb.entry("m", {"met": "nobody"}), gb.entry("s", {"shown": "no_beat"})) == [
        ("grimoire.entries[0].learned.met", "unknown_id"), ("grimoire.entries[1].learned.shown", "unknown_id")]


def test_meeting_someone_writes_their_entry_dated_and_a_shown_entry_waits_for_its_beat() -> None:
    w = gb.world(gb.entry("m", {"met": "wilf"}), gb.entry("s", {"shown": "d_plain"}))
    start = vb.start(w)
    assert written(start) == []
    met = apply(start, Next(), w)  # the first visit, let go at the counter: Wilf is met
    assert met.learned == (("m", start.day),)
    at_plain = vb.to_counter(met, w, "d_plain")
    assert written(at_plain) == ["m"], "at the counter is not yet shown: it is written as the beat goes"
    assert written(apply(at_plain, Serve("d_plain", "c1", "r1"), w)) == ["m", "s"]


def test_a_beat_the_slot_ends_over_before_it_reaches_the_counter_writes_nothing() -> None:
    w = gb.world(gb.entry("first", {"shown": "d_owe"}), gb.entry("passed", {"shown": "d_plain"}))
    after = apply(vb.start(w), EndSlot(), w)
    assert "d_plain" in after.passed and written(after) == ["first"]
