"""The Everyone else is all right ending in the shipped content: it is reached when each patron's fate is met (their
name on Ebba's list, `test_fates_read.py`) and nothing harmful was worked; on the ending day's afternoon each patron's fate
is shown, then Saltcote's count and the signs of the names on Ebba's list; on the clear ninth of March the
causeway is empty and the shopkeeper writes their own name on the list's last line; on the Friday the carter passes a
woman on the Coldhythe road. Two versions, sleep and light."""
from dataclasses import replace

import pytest

from gotobeds_app.api.views.blank_list import blank_list_view
from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import close_scenes, over
from gotobeds_app.engine import EndSlot, Next, Reached, Slot, State, When, apply, counter, list_names, yours_written
from gotobeds_app.engine.endings.fixed import fate_entries, fate_routes, fates
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import steered
from gotobeds_app.sim.story.endings import changed_after
from tests.ending_contract.shipped_walk import shipped_world, walk

ENDING_DAY, CLEAR, FRIDAY = 284, 401, 404
"""Thursday 12 November; Tuesday 9 March, the first clear morning after it and the date Ebba walked out; Friday 12
March, a cart day."""
FATES = {"allright_bryony": "bryony_tom_cough", "allright_lettice": "lettice_dream", "allright_kit": "wat_kit_grow",
         "allright_maud": "abner_maud_changing"}
"""Each patron's scene and the visit whose result the walk is left with."""
NAMES = ("list_lettice", "list_bryony_tom", "list_wat_grows", "list_abner_changing")
VILLAGE = ["allright_afternoon", *FATES, "allright_saltcote", "allright_signs"]


def _in(colouring: str = "light") -> State:
    """The walked save with Everyone else is all right fixed on it, coloured so, each patron's fate standing as the rule
    leaves it and the four names written."""
    state, w = walk(), shipped_world()
    results = tuple((b, r) for b, r in state.results if b not in {*FATES.values(), "abner_maud_years", "lettice_coat"})
    met = (("bryony_tom_cough", "bryony_told"), ("lettice_dream", "lettice_confessed"), ("lettice_coat", "coat_burns"),
           ("wat_kit_grow", "kit_grows"), ("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing"))
    learned = (*state.learned, *((n, 100) for n in NAMES))
    out = replace(state, ending=Reached("everyone_else", "everyone_else", colouring), results=(*results, *met),
                  learned=learned)
    assert len(list_names(out, w)) == 4
    return out


def _seen(state: State, until: int = FRIDAY) -> list[tuple[int, Slot, str]]:
    w, seen = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until and not over(state, w):
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
            seen.append((state.day, state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return seen


@pytest.mark.parametrize("colouring", ["sleep", "light"])
def test_the_village_comes_by_on_the_ending_day_s_afternoon_in_every_version(colouring: str):
    ours = [(d, s, b) for d, s, b in _seen(_in(colouring), ENDING_DAY) if b.startswith("allright_")]
    assert ours == [(ENDING_DAY, Slot.MORNING, "allright_herald"), *((ENDING_DAY, Slot.AFTERNOON, b) for b in VILLAGE)]


@pytest.mark.parametrize(("colouring", "opens", "closes"), [("sleep", "allright_sleep", "allright_sleep_relief"),
                                                            ("light", "allright_light", "allright_light_door")])
def test_the_causeway_is_empty_on_the_clear_ninth_of_march_and_the_carter_comes_on_the_friday(
        colouring: str, opens: str, closes: str):
    later = [(d, s, b) for d, s, b in _seen(_in(colouring)) if d > ENDING_DAY]
    assert later == [*((CLEAR, Slot.MORNING, b) for b in (opens, "allright_causeway", "allright_list", closes, "allright_apron")),
                     (FRIDAY, Slot.MORNING, "allright_carter")]
    assert shipped_world().calendar.facts(CLEAR).weather is None, "the causeway is seen on a clear morning"
    assert shipped_world().calendar.facts(FRIDAY).weekday == "friday"


def test_the_shopkeeper_s_own_name_goes_on_the_last_line_before_the_list_is_shown():
    w, state = shipped_world(), _in()
    while counter(state, w) != "allright_list":
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    assert yours_written(state, w) == CLEAR and len(list_names(state, w)) == 4, "it is not a patron's name"
    view = blank_list_view(state, w, True)
    assert view is not None and [line.name for line in view.lines] == [
        "Lettice Crane", "Bryony Teale", "Wat Fenner", "Abner Thew", "Ann"]
    assert view.lines[-1].yours and view.lines[-1].written is not None


def test_a_played_save_with_every_name_written_reaches_the_ending_and_the_shopkeeper_writes_the_last_line():
    w, eve = shipped_world(), walk(until=ENDING_DAY - 2)
    kept = tuple((b, r) for b, r in eve.results if b not in {*FATES.values(), "abner_maud_years", "lettice_coat"})
    met = (("bryony_tom_cough", "bryony_told"), ("lettice_dream", "lettice_confessed"), ("lettice_coat", "coat_burns"),
           ("wat_kit_grow", "kit_grows"), ("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing"))
    state = replace(eve, results=(*kept, *met), learned=(*eve.learned, *((n, 100) for n in NAMES)), ledger=(),
                    workings=((81, "releasing"),))
    while state.ending is None:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    assert state.ending.id == "everyone_else", "the rule picked it from the names written"
    while state.day <= CLEAR and not over(state, w):
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    assert yours_written(state, w) == CLEAR


def test_no_other_ending_writes_the_shopkeeper_s_line():
    w = shipped_world()
    state = walk()
    assert yours_written(state, w) is None
    view = blank_list_view(state, w, True)
    assert view is not None and view.lines[-1].yours and view.lines[-1].name is None


CLAUSES = {"allright_bryony": ("bryony", {"list_bryony_tom", "list_bryony_tom_late"}),
           "allright_lettice": ("lettice", {"list_lettice", "list_lettice_late"}),
           "allright_kit": ("wat", {"list_wat_grows"}), "allright_maud": ("abner", {"list_abner_changing"}),
           "allright_maud_water": ("abner", {"list_abner_water"})}
"""Each patron's clause on the ending day and the entries on Ebba's list it reads."""
KEPT = {"list_bryony_gran": "bryony_keep_gran", "list_bryony_cottage": "bryony_keep_cottage"}
"""The letting-go entries no clause reads, each with the visit up its chain whose every reply is a keeping."""


def test_each_patron_s_clause_reads_which_entry_wrote_their_name():
    w = shipped_world()
    scenes = {s.id: s.when for s in w.content.scenes}
    for scene, (patron, entries) in CLAUSES.items():
        when = scenes[scene]
        assert when is not None and [(c.ending, c.fate, set(c.states) if c.fate else None) for c in when.conditions] == [
            ("everyone_else", None, None), (None, patron, entries)], scene
    read = {e for _, es in CLAUSES.values() for e in es}
    assert read | set(KEPT) == {e.id for f in fates(w) for e in fate_entries(w, f.patron)}


def test_an_entry_no_clause_reads_waits_on_a_keeping_which_rules_the_ending_out():
    w = shipped_world()
    for visit in KEPT.values():
        v = next(v for v in w.content.visits if v.id == visit)
        assert v.on_outcome and all(r.works is not None for r in v.on_outcome.values()), visit


def test_maud_s_clause_follows_the_way_abner_let_her_go():
    w, state = shipped_world(), _in()
    water = replace(state, learned=tuple(x for x in state.learned if x[0] != "list_abner_changing") + (
        ("list_abner_water", 100),))
    assert [s for s in ("allright_maud", "allright_maud_water") if comes(state, w, s)] == ["allright_maud"]
    assert [s for s in ("allright_maud", "allright_maud_water") if comes(water, w, s)] == ["allright_maud_water"]


def test_saltcote_reads_nan_unkept_since_every_reply_to_her_keeping_is_a_keeping():
    w = shipped_world()
    when = next(s.when for s in w.content.scenes if s.id == "allright_saltcote")
    assert when is not None
    [read] = [c for c in when.conditions if c.beat is not None]
    v = next(v for v in w.content.visits if v.id == read.beat)
    assert v.kind == "ask" and v.when is None and all(r.works is not None for r in v.on_outcome.values())
    assert set(read.states) == {"none", "declined", "left"}


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "everyone_else" for c in s.when.conditions)}
    assert "allright_causeway" in ours and not ours & {b for _, _, b in _seen(walk())}


def test_only_a_scene_of_this_ending_may_write_the_shopkeeper_s_line():
    lib = shipped()
    entries = lib.content.grimoire.entries
    i = next(i for i, e in enumerate(entries) if e.id == "list_yours")
    learned = entries[i].learned
    assert isinstance(learned, When)
    moved = replace(entries[i], learned=replace(learned, beat="bryony_called_it_off"))
    planted = replace(lib.content, grimoire=replace(lib.content.grimoire, entries=(*entries[:i], moved, *entries[i + 1:])))
    problems = {(p.where, p.reason) for p in check_grimoire(planted, {}, {})}
    assert (f"grimoire.entries[{i}].learned", "not_hardest") in problems
    assert not {p for p in check_grimoire(lib.content, {}, {}) if p.reason == "not_hardest"}


def test_the_freeze_lets_this_ending_s_scene_write_the_line_and_nothing_else():
    w, state = shipped_world(), _in()
    assert changed_after(state, replace(state, learned=(*state.learned, ("list_yours", CLEAR))), w) == []
    assert changed_after(state, replace(state, learned=(*state.learned, ("list_wat_easy_end", CLEAR))), w) == ["learned"]


def test_a_confession_through_the_held_coat_burns_the_coat_before_the_ending_day():
    w = shipped_world()
    scene = next(s for s in w.content.scenes if s.id == "lettice_coat_burns_late")
    assert scene.when is not None and (scene.when.beat, scene.when.states) == ("lettice_coat_held", ("coat_held", "coat_ribbon"))
    assert When("lettice_coat_burns_late", ("seen",)) in fate_routes(w, "lettice"), "the burning writes the name"
    days = {b: d.day for d in w.content.days.played for beats in d.beats.values() for b in beats}
    visit = next(v for v in w.content.visits if v.id == "lettice_coat_held")
    assert days["lettice_coat_burns_late"] > days["lettice_coat_held"] + (visit.due_in_days or 0)
    assert w.content.endings is not None and days["lettice_coat_burns_late"] < w.content.endings.day
    played = play(shipped(), 1, "steered", days["lettice_coat_burns_late"] + 1,
                  using=steered((("lettice_dream", "none"), ("lettice_coat_held", "coat_held"))), checked=False)
    results = dict(played.state.results)
    assert played.failures == () and results["lettice_coat_held"] == "coat_held"
    assert results["lettice_coat_burns_late"] == "seen"
