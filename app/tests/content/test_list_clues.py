"""Three clues that the last line on Ebba's list is the shopkeeper's (#257): Ebba's last words, which Abner passes on
when he trusts the shop; the shopkeeper's note counting the list's lines, written with the first name on it; and
Bryony, on a morning she reports Ebba a post nearer, saying it is the shopkeeper's holding on that brings her."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine.marsh.figure import reports
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
LAST_WORDS = "The last line on my list is for the one I kept. When they stop holding on, the marsh lets me go."
"""The owner's words for Ebba's last words to Abner (ruling on #90), kept verbatim."""


def _scene(scene_id: str) -> engine.Scene:
    return next(s for s in LIB.content.scenes if s.id == scene_id)


def _text(line_id: str) -> str:
    return next(x.text for x in LIB.content.lines if x.id == line_id)


def test_abner_passes_on_ebba_s_last_words_in_his_offer_and_the_entry_it_writes():
    offer = _scene("abner_offer")
    assert offer.lines == ("abner_early", "abner_saw_ebba_go", "abner_ebba_last_words", "abner_offers_carry")
    assert f'"{LAST_WORDS}"' in _text("abner_ebba_last_words")
    [route] = [e for e in LIB.content.grimoire.entries if e.id == "ebba_route"]
    assert f'"{LAST_WORDS}"' in route.text and route.learned == engine.When("abner_offer", ("seen",))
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
    figure = LIB.content.figure
    assert figure is not None and figure.gauge == "ebba_gauge"
    gauge, report = _scene("ebba_gauge"), _scene("ebba_post_6")
    assert gauge.when == engine.When(None, ("even", "close"), trust="bryony", also=(engine.When("ebba_gauge", ("unmet",)),))
    assert report.when is not None and (report.when.trust, report.when.states) == ("bryony", ("even", "close"))
    hardest = engine.new_game(1, WORLD)
    played = [d.day for d in LIB.content.days.played]
    assert all(reports(replace(hardest, day=d), WORLD, d) == () for d in played), "Ebba never moves on the hardest route"
    moved = replace(hardest, workings=((1, "keeping"), (2, "keeping")))
    told = [reports(replace(moved, day=d), WORLD, d) for d in played]
    assert ("ebba_post_6", "ebba_gauge") in told and all(t in {(), ("ebba_post_6", "ebba_gauge")} for t in told)
