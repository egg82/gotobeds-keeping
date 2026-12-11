"""A patron's fate in Everyone else is all right is their letting go: their name written on Ebba's list by any of their
letting-go entries, read in one place (`engine/endings/fixed.py`) by the ending rule, every `when` on `fate`, the reach
bound, the simulator and the content checks. Being asked, or the angelica draught, are steps toward a fate, never one, and
Wat's easy end writes his name without meeting his. No scene keeps a copy of itself per entry that can meet a fate."""
from dataclasses import replace

import pytest

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import EndingType, Scene, State, When, list_names
from gotobeds_app.engine.content.model_endings import Fate
from gotobeds_app.engine.endings.fixed import UNMET, fate_entries, fate_holds, fate_routes, fate_written, fates, fixed_everything
from gotobeds_app.engine.standing.known import write
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import steered
from tests.ending_contract.shipped_walk import shipped_world, walk

MEETS = {"lettice": {"list_lettice", "list_lettice_late"}, "abner": {"list_abner_water", "list_abner_changing"},
         "bryony": {"list_bryony_gran", "list_bryony_cottage", "list_bryony_tom", "list_bryony_tom_late"},
         "wat": {"list_wat_grows"}}
"""The letting-go entries of each patron that meet their fate (design rulings on #94, and on #270 with Wat's amendment)."""


def _bare() -> State:
    """The walked save with no name written on Ebba's list."""
    names = {e.id for e in shipped_world().content.grimoire.entries if e.about[0] == "list"}
    return replace(walk(), learned=tuple(x for x in walk().learned if x[0] not in names), workings=())


def test_each_patron_s_fate_is_met_by_exactly_their_letting_go_entries():
    w = shipped_world()
    assert {f.patron: {e.id for e in fate_entries(w, f.patron)} for f in fates(w)} == MEETS


@pytest.mark.parametrize(("patron", "entry"), [(p, e) for p, es in sorted(MEETS.items()) for e in sorted(es)])
def test_every_letting_go_entry_meets_its_patron_s_fate_and_is_what_the_fate_reads(patron: str, entry: str):
    w, base = shipped_world(), _bare()
    others = tuple((sorted(es)[0], 100) for p, es in MEETS.items() if p != patron)
    assert fate_written(base, w, patron) == () and not fixed_everything(replace(base, learned=others), w)
    met = replace(base, learned=(*others, (entry, 100)))
    assert fate_written(met, w, patron) == (entry,) and fixed_everything(met, w)
    assert fate_holds(met, w, patron, (entry,)) and not fate_holds(met, w, patron, (UNMET,))
    assert not fixed_everything(replace(met, workings=((1, "keeping"),)), w), "a keeping rules it out"


@pytest.mark.parametrize(("patron", "step"), [("wat", ("wat_kit_renewal", "wat_told")),
                                              ("wat", ("wat_kit_supper", "wat_told_again")),
                                              ("abner", ("abner_maud_dropsy", "abner_angelica"))])
def test_being_asked_or_the_angelica_draught_is_a_step_toward_a_fate_and_meets_none(patron: str, step: tuple[str, str]):
    w, base = shipped_world(), _bare()
    stepped = write(replace(base, results=(*base.results, step)), w)
    assert fate_written(stepped, w, patron) == () and fate_holds(stepped, w, patron, (UNMET,))


def test_wat_s_easy_end_writes_his_name_for_every_other_reader_but_does_not_meet_his_fate():
    w = shipped_world()
    eased = write(replace(_bare(), results=(*_bare().results, ("wat_kit_cough", "wat_easy_end"))), w)
    assert [n.entry for n in list_names(eased, w) if n.patron == "wat"] == ["list_wat_easy_end"]
    assert fate_written(eased, w, "wat") == ()
    others = tuple((sorted(es)[0], 100) for p, es in MEETS.items() if p != "wat")
    assert not fixed_everything(replace(eased, learned=(*eased.learned, *others)), w)


def test_a_when_on_a_fate_holds_once_any_entry_it_names_is_written_whichever_came_first():
    w = shipped_world()
    both = replace(_bare(), learned=(("list_bryony_gran", 54), ("list_bryony_tom", 89)))
    assert fate_holds(both, w, "bryony", ("list_bryony_tom", "list_bryony_tom_late"))
    assert not fate_holds(replace(both, learned=both.learned[:1]), w, "bryony", ("list_bryony_tom", "list_bryony_tom_late"))


def _copies(scenes: tuple[Scene, ...]) -> list[tuple[str, str]]:
    """Pairs of scenes with the same lines whose `when`s differ only in which route of one fate they read."""
    w = shipped_world()
    routes = {(c.beat, c.states): p for p in MEETS for r in fate_routes(w, p) for c in r.conditions}

    def key(s: Scene) -> tuple[object, ...] | None:
        conds = s.when.conditions if s.when is not None else ()
        read = [routes[(c.beat, c.states)] for c in conds if (c.beat, c.states) in routes]
        rest = tuple(c for c in conds if (c.beat, c.states) not in routes)
        return (s.lines, read[0], rest) if len(read) == 1 else None

    seen: dict[tuple[object, ...], str] = {}
    out: list[tuple[str, str]] = []
    for s in scenes:
        k = key(s)
        if k is not None and k in seen:
            out.append((seen[k], s.id))
        elif k is not None:
            seen[k] = s.id
    return out


def test_no_scene_keeps_a_copy_of_itself_for_each_entry_that_can_meet_a_fate():
    scenes = shipped().content.scenes
    assert _copies(scenes) == []
    base = scenes[0]
    one = replace(base, id="planted_one", when=When("abner_maud_water", ("abner_let_go", "abner_gate_goodbye")))
    two = replace(base, id="planted_two", when=When("abner_maud_changing", ("maud_changing",)))
    assert _copies((*scenes, one, two)) == [("planted_one", "planted_two")], "the guard sees a copy"


def _learned(aims: tuple[tuple[str, str], ...], day: int) -> tuple[dict[str, str], set[str]]:
    played = play(shipped(), 1, "steered", day, using=steered(aims), checked=False)
    assert played.failures == ()
    return dict(played.state.results), {e for e, _ in played.state.learned}


@pytest.mark.parametrize(("aims", "scene", "entry"), [
    ((("bryony_tom_cough", "bryony_told"),), "bryony_called_it_off", "list_bryony_tom"),
    ((("bryony_tom_cough", "none"), ("bryony_tom_again", "bryony_told_again")), "bryony_called_it_off_late",
     "list_bryony_tom_late")])
def test_bryony_says_she_called_it_off_and_her_name_is_written_by_either_visit(
        aims: tuple[tuple[str, str], ...], scene: str, entry: str):
    results, learned = _learned(aims, 55)
    assert results[scene] == "seen" and entry in learned


@pytest.mark.parametrize(("aims", "entry"), [
    ((("lettice_dream", "lettice_confessed"), ("lettice_coat", "coat_burns")), "list_lettice"),
    ((("lettice_dream", "none"), ("lettice_coat_held", "coat_held")), "list_lettice_late")])
def test_lettice_s_name_is_written_when_the_coat_burns_by_either_visit(aims: tuple[tuple[str, str], ...], entry: str):
    _, learned = _learned(aims, 34)
    assert entry in learned


def test_the_loader_refuses_a_fate_no_patron_has_a_state_it_cannot_stand_in_and_a_visit_waiting_on_one():
    w = shipped_world()
    content = w.content
    scenes, visits = content.scenes, content.visits
    i, j = len(scenes), next(k for k, v in enumerate(visits) if v.when is None)
    planted = replace(content, scenes=(*scenes, replace(scenes[0], id="planted", when=When(
        None, ("list_bryony_tom",), fate="bryony", also=(When(None, (UNMET,), fate="nobody"),
                                                       When(None, ("list_wat_easy_end",), fate="wat"))))),
        visits=(*visits[:j], replace(visits[j], when=When(None, (UNMET, "list_lettice"), fate="lettice")), *visits[j + 1:]))
    found = {(p.where, p.reason) for p in check_endings(planted, w.calendar)}
    assert {(f"scenes[{i}].when[1].fate", "unknown_id"), (f"scenes[{i}].when[2].is[0]", "unknown_state"),
            (f"visits[{j}].when.is[0]", "unsettled_state")} <= found
    assert (f"visits[{j}].when.is[1]", "unsettled_state") not in found, "a written entry stays written"
    assert (f"scenes[{i}].when[0].is[0]", "unknown_state") not in found, "an entry that meets the fate is a state"
    assert not {p for p in check_endings(content, w.calendar) if ".fate" in p.where or "unsettled" in p.reason}


def test_the_loader_refuses_a_not_by_that_names_no_entry_or_another_patron_s_name():
    w = shipped_world()
    endings = w.content.endings
    assert endings is not None
    k, row = next((k, e) for k, e in enumerate(endings.endings) if e.kind == "everyone_else")
    fates = (*row.fates, Fate("lettice", ("no_such_entry", "list_abner_water")))
    planted: EndingType = replace(row, fates=fates)
    content = replace(w.content, endings=replace(endings, endings=(*endings.endings[:k], planted, *endings.endings[k + 1:])))
    found = {(p.where, p.reason) for p in check_endings(content, w.calendar)}
    n = len(row.fates)
    assert {(f"endings.endings[{k}].fates[{n}].not_by[0]", "unknown_id"),
            (f"endings.endings[{k}].fates[{n}].not_by[1]", "not_patrons_entry")} <= found
