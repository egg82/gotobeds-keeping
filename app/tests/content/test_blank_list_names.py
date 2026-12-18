"""Who writes each name on Ebba's list as shipped (design rulings on #94): the beat where each patron lets go without
forgetting; Wat's when he lets Kit go, released at his third visit or given an easy end at his fourth; the
shopkeeper's own on the morning Everyone else is all right shows the causeway empty. And Amos says what Ebba meant,
once. Then the three clues that the last line is the shopkeeper's (#257): Ebba's last words, which Abner passes on
when he trusts the shop; the shopkeeper's note counting the list's lines, written with the first name on it; and Bryony,
on a morning she reports Ebba a post nearer, saying it is the shopkeeper's holding on that brings her."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine import When
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
LAST_WORDS = "The last line on my list is for the one I kept. When they stop holding on, the marsh lets me go."
"""The owner's words for Ebba's last words to Abner (ruling on #90), kept verbatim."""


def test_each_name_is_written_by_the_beats_where_that_patron_lets_go() -> None:
    keys: dict[str, set[tuple[str | None, tuple[str, ...]]]] = {}
    for e in LIB.content.grimoire.entries:
        if e.about[0] == "list":
            assert isinstance(e.learned, When)
            keys.setdefault(e.about[1], set()).add((e.learned.beat, e.learned.states))
    assert keys == {
        "lettice": {("lettice_coat", ("coat_burns", "coat_dried_burns", "coat_burns_home")),
                    ("lettice_coat_burns_late", ("seen",))},
        "abner": {("abner_maud_water", ("abner_let_go", "abner_gate_goodbye")), ("abner_maud_changing", ("maud_changing",))},
        "bryony": {("nan_undo_gran", ("gran_freed",)), ("bryony_lets_cottage_go", ("seen",)),
                   ("bryony_called_it_off", ("seen",)), ("bryony_called_it_off_late", ("seen",))},
        "wat": {("wat_kit_grow", ("kit_grows",)), ("wat_kit_cough", ("wat_easy_end", "wat_awake_end"))},
        "you": {("allright_causeway", ("seen",))},
    }


def test_amos_explains_ebbas_saying_once_at_his_pear_whether_or_not_a_name_is_written() -> None:
    [pear] = [s for s in LIB.content.scenes if s.id == "amos_pear"]
    assert pear.when is None and "amos_ebba_saying" in pear.lines
    assert [d.day for d in LIB.content.days.played for b in d.beats.values() if "amos_pear" in b] == [215]
    assert sum("amos_ebba_saying" in s.lines for s in LIB.content.scenes) == 1


def _scene(scene_id: str) -> engine.Scene:
    return next(s for s in LIB.content.scenes if s.id == scene_id)


def _text(line_id: str) -> str:
    return next(x.text for x in LIB.content.lines if x.id == line_id)


def test_abner_passes_on_ebba_s_last_words_in_his_offer_and_the_entry_it_writes():
    offer = next(v for v in LIB.content.visits if v.id == "abner_offer")
    assert offer.opening == ("abner_early_step", "abner_early", "abner_saw_ebba_go", "abner_ebba_last_words",
                             "abner_offers_carry_step", "abner_offers_carry")
    assert f'"{LAST_WORDS}"' in _text("abner_ebba_last_words")
    [route] = [e for e in LIB.content.grimoire.entries if e.id == "ebba_route"]
    assert f'"{LAST_WORDS}"' in route.text and route.learned == engine.When("abner_offer", ("abner_carried", "left"))
    said = [x.id for x in LIB.content.lines if LAST_WORDS in x.text]
    written = [e.id for e in LIB.content.grimoire.entries if LAST_WORDS in e.text]
    assert (said, written) == (["abner_ebba_last_words"], ["ebba_route"]), "only a trusting Abner gives them"


def _day_54(results: tuple[tuple[str, str], ...]) -> engine.State:
    """Day 54's morning, played through, on a save with no working done: the hardest route."""
    state = replace(engine.new_game(1, WORLD), day=54, beat=0, results=results)
    while engine.counter(state, WORLD) is not None:
        state = engine.apply(state, engine.Next(), WORLD)
    assert not state.workings
    return state


def test_the_shopkeeper_counts_the_lines_the_day_the_first_name_is_written_on_the_hardest_route_too():
    told = _day_54((("bryony_tom_cough", "bryony_told"),))
    learned = dict(told.learned)
    assert [n.entry for n in engine.list_names(told, WORLD)] == ["list_bryony_tom"]
    assert learned["list_counted"] == learned["list_bryony_tom"] == 54
    untold = _day_54((("bryony_tom_cough", "none"),))
    assert not engine.list_names(untold, WORLD) and "list_counted" not in dict(untold.learned), "no name, no note"
    [note] = [e for e in LIB.content.grimoire.entries if e.id == "list_counted"]
    assert note.about == ("villager", "ebba") and note.learned == engine.When(None, ("one", "two", "three", "four"), hold="names")


def test_bryony_says_whose_holding_on_brings_ebba_only_right_after_a_report():
    gauge, report = _scene("ebba_gauge"), _scene("ebba_post_6")
    due = engine.When(None, tuple("0123456"), hold="report")
    assert gauge.when == engine.When(None, ("even", "close"), trust="bryony",
                                     also=(engine.When("ebba_gauge", ("unmet",)), due))
    assert report.when is not None and (report.when.trust, report.when.states) == ("bryony", ("even", "close"))
    assert [r.scene for r in LIB.content.days.riding][-2:] == ["ebba_post_0", "ebba_gauge"], "the gauge rides after the reports"
    hardest = engine.new_game(1, WORLD)
    played = [d.day for d in LIB.content.days.played]
    assert all(engine.hold_band(replace(hardest, day=d), WORLD, "report") == "none" for d in played), "Ebba never moves on the hardest route"
    moved = replace(hardest, workings=((1, "keeping"),))
    told = {engine.hold_band(replace(moved, day=d), WORLD, "report") for d in played}
    assert told == {"none", "6"}
