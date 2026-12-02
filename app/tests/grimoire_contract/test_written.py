"""What the grimoire writes (engine/standing/known.py): entries the first time their `learned` holds, once and dated;
ingredients used up by making; and which ingredients' tags are known."""
from gotobeds_app.engine import EndSlot, HandOver, Make, Next, Serve, State, World, apply, replay, tags_known

from tests.grimoire_contract import build as gb
from tests.visits_contract import build as vb


def at(w: World, beat: str) -> State:
    return vb.to_counter(vb.start(w), w, beat)


def written(state: State) -> list[str]:
    return [x for x, _ in state.learned]


def test_an_entry_with_no_learned_is_never_listed() -> None:
    w = gb.world(gb.entry("from_start"))
    state = vb.start(w)
    assert state.learned == ()
    assert written(apply(at(w, "d_plain"), Serve("d_plain", "c1", "r1"), w)) == []


def test_a_beat_entry_is_written_with_the_day_by_the_command_that_makes_it_hold() -> None:
    w = gb.world(gb.entry("cured", {"beat": "d_plain", "is": ["cured_a"]}),
                 gb.entry("worse", {"beat": "d_plain", "is": ["worse_a"]}))
    before = at(w, "d_plain")
    assert written(before) == []
    after = apply(before, Serve("d_plain", "c1", "r1"), w)
    assert after.learned == (("cured", before.day),)


def test_a_written_entry_stays_after_its_learned_stops_holding() -> None:
    w = gb.world(gb.entry("owed", {"beat": "d_owe", "is": ["owed"]}))
    owed = vb.owing(at(w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    assert written(owed) == ["owed"]
    handed = apply(owed, HandOver("d_owe"), w)
    assert all(o.visit != "d_owe" for o in handed.ledger)
    assert written(handed) == ["owed"]
    for _ in range(6):
        handed = apply(handed, EndSlot(), w)
    assert written(handed) == ["owed"]


def test_entries_made_true_by_one_command_are_written_in_data_order() -> None:
    w = gb.world(gb.entry("second", {"beat": "d_plain", "is": ["cured_a"]}),
                 gb.entry("first", {"beat": "d_plain", "is": ["cured_a", "worse_a"]}))
    after = apply(at(w, "d_plain"), Serve("d_plain", "c1", "r1"), w)
    assert written(after) == ["second", "first"]


def test_a_lapse_writes_on_the_day_it_lapses() -> None:
    w = gb.world(gb.entry("lapsed", {"beat": "d_plain", "is": ["none"]}))
    state = vb.start(w)
    while not state.learned:
        state = apply(state, EndSlot(), w)
    assert state.learned == (("lapsed", state.day),) and state.day > 1


def test_making_records_each_ingredient_it_uses_up_once_dated() -> None:
    w = gb.world()
    first = apply(vb.start(w), Make("r_tonic"), w)
    assert first.used == (("salt", 1), ("dew", 1))
    assert apply(first, Make("r_kept"), w).used == first.used


def test_a_kept_input_is_not_used_up() -> None:
    w = gb.world()
    after = apply(vb.start(w), Make("r_kept"), w)
    assert after.used == (("dew", 1),)


def test_a_used_entry_is_written_by_the_first_make_that_uses_it() -> None:
    w = gb.world(gb.entry("salted", {"used": "salt"}), gb.entry("ferned", {"used": "fern"}))
    start = vb.start(w)
    assert written(apply(start, Make("r_kept"), w)) == []
    assert apply(start, Make("r_tonic"), w).learned == (("salted", 1),)


def test_tags_are_known_for_the_herb_bed_and_once_used() -> None:
    w = gb.world()
    found = {x.id: x for x in w.content.ingredients}
    start = vb.start(w)
    assert tags_known(start, w, found["dew"]) and tags_known(start, w, found["fern"])
    assert not tags_known(start, w, found["salt"])
    assert tags_known(apply(start, Make("r_tonic"), w), w, found["salt"])


def test_replay_writes_the_same_grimoire() -> None:
    w = gb.world(gb.entry("cured", {"beat": "d_plain", "is": ["cured_a"]}), gb.entry("salted", {"used": "salt"}))
    log = [Make("r_tonic"), Next(), Next(), Serve("d_plain", "c1", "r1")]
    state = vb.do(vb.start(w), w, *log)
    assert written(state) == ["salted", "cured"]
    assert replay(1, log, w).learned == state.learned


def test_making_records_each_recipe_once_dated_stopped_or_not() -> None:
    w = gb.world()
    kept = apply(vb.start(w), Make("r_kept"), w)
    assert kept.tried == (("r_kept", 1),)
    both = apply(apply(kept, Make("r_tonic"), w), Make("r_kept"), w)
    assert both.tried == (("r_kept", 1), ("r_tonic", 1))


def test_a_recipe_entry_is_written_by_the_first_make_even_one_a_kept_input_stops() -> None:
    w = gb.world(gb.entry("kept_fact", {"recipe": "r_kept"}, about="fern"), gb.entry("tonic_fact", {"recipe": "r_tonic"}))
    start = vb.start(w)
    assert written(start) == []
    assert apply(start, Make("r_kept"), w).learned == (("kept_fact", 1),)


def test_a_recipe_is_dated_the_day_it_is_first_made() -> None:
    w = gb.world()
    state = vb.start(w)
    while state.day == 1:
        state = apply(state, EndSlot(), w)
    assert state.day > 1 and state.slot.value in ("morning", "afternoon")
    assert apply(state, Make("r_tonic"), w).tried == (("r_tonic", state.day),)
