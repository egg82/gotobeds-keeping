"""The room changes with the story (docs/decisions/presentation.md, "The room changes with the story"): each place shows
its first option whose `when` holds, the format refuses a place with no default, the checks catch a `when` naming a beat
or a state that does not exist, and every ending the content has dresses the room at least once."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.content.dressing.checks import check_dressing
from gotobeds_app.content.when_checks import check_whens
from gotobeds_app.engine.content.kinds.dressing import Dressing, dressing_from_data
from gotobeds_app.engine.passing.beat_state import when_of
from gotobeds_app.engine.room.dressing import dressing
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
_FOUND = LIB.content.dressing
assert _FOUND is not None
DRESSING: Dressing = _FOUND


def at(*results: tuple[str, str], day: int = 40) -> engine.State:
    return engine.State(seed=5, day=day, slot=engine.Slot.MORNING, hours_left=4, turn=1, results=results)


def place(data: object) -> dict[str, object]:
    return {"places": [{"id": "corner.chair", "options": data}], "source": "design"}


def test_a_new_save_shows_each_place_s_default() -> None:
    shown = dressing(at(day=2), WORLD)
    assert list(shown) == [p.id for p in DRESSING.places]
    assert {k: v for k, v in shown.items() if k != "window.sill"} == {p.id: p.options[-1].prop for p in DRESSING.places
                                                                      if p.id != "window.sill"}


def test_the_first_option_that_holds_is_the_one_shown() -> None:
    assert dressing(at(("amos_street_knew_chair", "seen")), WORLD)["corner.chair"] == "chair_back"
    both = at(("amos_street_knew_chair", "seen"), ("new_walks_in", "seen"))
    assert dressing(both, WORLD)["corner.chair"] == "chair_side", "a later beat listed first wins"


def test_a_piece_taken_away_shows_nothing() -> None:
    assert dressing(at(("abner_offer", "abner_carried")), WORLD)["wall.jar"] is None
    assert dressing(at(), WORLD)["wall.jar"] == "linctus_jar"
    back = at(("abner_offer", "abner_carried"), ("new_jar_back", "seen"))
    assert dressing(back, WORLD)["wall.jar"] == "linctus_jar", "Ebba sets the jar back once Something new says so"


def test_the_cups_move_from_the_shelf_to_the_counter() -> None:
    kept = at(("lettice_offers_cups", "cups_kept"))
    assert (dressing(kept, WORLD)["wall.cups"], dressing(kept, WORLD)["counter.cups"]) == ("two_cups", None)
    down = at(("lettice_offers_cups", "cups_kept"), ("sent_cups", "seen"))
    assert (dressing(down, WORLD)["wall.cups"], dressing(down, WORLD)["counter.cups"]) == (None, "two_cups")


@pytest.mark.parametrize("scene", ["nine_close", "honest_calling", "honest_calling_step", "allright_apron", "led_stays", "led_stays_mixed", "led_stays_poor"])
def test_the_blue_apron_leaves_its_hook_once_the_text_takes_it(scene: str) -> None:
    assert dressing(at(), WORLD)["door.hook"] == "apron_blue"
    assert dressing(at((scene, "seen")), WORLD)["door.hook"] is None


def test_wat_s_crates_come_only_with_his_case_served() -> None:
    assert dressing(at(("wat_sedge_rings", "girl_freed")), WORLD)["back.crates"] == "crates_pair"
    assert dressing(at(("wat_sedge_rings", "ferry_lapse")), WORLD)["back.crates"] == "crates_pair"
    for unserved in ("left", "declined", "none"):
        assert dressing(at(("wat_sedge_rings", unserved)), WORLD)["back.crates"] == "crates"


def test_winter_sets_nothing_on_the_sill() -> None:
    sill = next(p for p in DRESSING.places if p.id == "window.sill")
    seasons = {s for o in sill.options if o.when is not None for c in o.when.conditions if c.season for s in c.states}
    assert seasons == {"thaw", "green", "harvest"}
    assert sill.options[-1].prop is None


def test_without_dressing_content_nothing_is_dressed() -> None:
    bare = replace(WORLD, content=replace(WORLD.content, dressing=None))
    assert dressing(at(), bare) == {}


@pytest.mark.parametrize(("options", "where"), [
    ([{"prop": "chair_side"}, {"prop": "chair_back"}], "dressing.places[0].options[0].when"),
    ([{"prop": "chair_back", "when": {"beat": "x", "is": ["seen"]}}], "dressing.places[0].options[0].when"),
    ([], "dressing.places[0].options"),
])
def test_a_place_needs_one_default_and_it_comes_last(options: list[object], where: str) -> None:
    with pytest.raises(engine.ContentFormatError) as e:
        dressing_from_data(place(options))
    assert e.value.where == where


def test_a_place_id_is_used_once() -> None:
    data = {"places": [{"id": "a", "options": [{"prop": None}]}, {"id": "a", "options": [{"prop": None}]}],
            "source": "design"}
    with pytest.raises(engine.ContentFormatError) as e:
        dressing_from_data(data)
    assert (e.value.where, e.value.reason) == ("dressing.places[1].id", "duplicate_id")


def with_dressing(found: Dressing) -> engine.Content:
    return replace(LIB.content, dressing=found)


def test_the_checks_find_a_beat_or_a_state_that_does_not_exist() -> None:
    assert list(check_dressing(LIB.content)) == []
    wrong = dressing_from_data(place([{"prop": "chair_back", "when": [{"beat": "amos_street_knew_chair", "is": ["seen"]},
                                                                      {"beat": "no_such_beat", "is": ["seen"]}]},
                                      {"prop": "chair_back", "when": {"beat": "cobb_notice", "is": ["owed"]}},
                                      {"prop": "chair_back", "when": {"season": "today", "is": ["midsummer"]}},
                                      {"prop": "chair_side"}]))
    content = with_dressing(wrong)
    assert [(p.where, p.reason) for p in check_dressing(content)] == [
        ("dressing.places[0].options[0].when[1].beat", "unknown_id")]
    found = {(p.where, p.reason) for p in check_whens(content, LIB.threadings, LIB.unthreadings, LIB.callings, LIB.forgettings)}
    assert ("dressing.places[0].options[1].when.is[0]", "unknown_state") in found


def endings_named(when: engine.When | None) -> set[str]:
    out: set[str] = set()
    for c in () if when is None else when.conditions:
        up = when_of(WORLD, c.beat) if c.beat else None
        out |= {c.ending} if c.ending else set()
        out |= {x.ending for x in (() if up is None else up.conditions) if x.ending}
    return out


def test_every_ending_dresses_the_room() -> None:
    assert LIB.content.endings is not None
    keyed = {e for p in DRESSING.places for o in p.options for e in endings_named(o.when)}
    endings = {e.id for e in LIB.content.endings.endings}
    assert len(endings) > 5, "the check would pass on no endings"
    assert endings - keyed == set()


@pytest.mark.parametrize("scene", ["new_carried", "new_carried_alone", "new_carried_step", "new_carried_step_abner"])
def test_the_cords_lie_on_the_back_table_after_any_telling_of_the_autumn_s_cords(scene: str) -> None:
    assert dressing(at(day=290), WORLD)["back.table"] is None
    assert dressing(at((scene, "seen"), day=290), WORLD)["back.table"] == "cord_coil"
