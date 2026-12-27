"""The Everyone else is all right ending in the shipped content: it is reached when each patron's fate is met (their
name on Ebba's list, `test_fates_read.py`) and nothing harmful was worked; on the clear ninth of March the shopkeeper
writes their own name on the list's last line, and only this ending's scene may write it; each patron's clause and
Saltcote's count read what happened."""
from dataclasses import replace


from gotobeds_app.content import check_grimoire
from gotobeds_app.engine import over
from gotobeds_app.engine import EndSlot, Next, Reached, State, When, apply, counter, list_names, yours_written
from gotobeds_app.engine.endings.fixed import fate_entries, fates
from gotobeds_app.services import shipped
from gotobeds_app.sim.story.endings import changed_after
from tests.ending_contract.shipped_walk import shipped_world, walk

ENDING_DAY, CLEAR, FRIDAY = 284, 401, 404
"""Thursday 12 November; Tuesday 9 March, the first clear morning after it and the date Ebba walked out; Friday 12
March, a cart day."""
FATES = {"allright_bryony": "bryony_tom_cough", "allright_lettice": "lettice_dream", "allright_kit": "wat_kit_grow",
         "allright_maud": "abner_maud_changing"}
"""Each patron's scene and the visit whose result the walk is left with."""
NAMES = ("list_lettice", "list_bryony_tom", "list_wat_grows", "list_abner_changing")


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


def test_saltcote_reads_nan_unkept_since_every_reply_to_her_keeping_is_a_keeping():
    w = shipped_world()
    when = next(s.when for s in w.content.scenes if s.id == "allright_saltcote")
    assert when is not None
    [read] = [c for c in when.conditions if c.beat is not None]
    v = next(v for v in w.content.visits if v.id == read.beat)
    assert v.kind == "ask" and v.when is None and all(r.works is not None for r in v.on_outcome.values())
    assert set(read.states) == {"none", "declined", "left"}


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
