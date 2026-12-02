"""Every ending reads a patron's fate the one way the ending rule does (`when` on `fate`, `engine/endings/fixed.py`), so a
fate met by any of its visits reads as met wherever a scene names it, and no scene keeps a copy of itself per visit.
Bryony's name on Ebba's list follows her fate, and Lettice's follows the coat burning, by either visit."""
from dataclasses import replace

import pytest

from gotobeds_app.content.endings.checks import check_endings
from gotobeds_app.engine import Scene, When
from gotobeds_app.engine.endings.fixed import fate_state
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import steered
from tests.ending_contract.shipped_walk import shipped_world, walk

def _fates() -> dict[str, list[When]]:
    endings = shipped_world().content.endings
    assert endings is not None
    row = endings.of_kind("everyone_else")
    assert row is not None
    return {f.patron: list(f.met) for f in row.fates}


def _reading(patron: str) -> list[tuple[str, When]]:
    """Each shipped scene's condition on `patron`'s fate."""
    return [(s.id, c) for s in shipped_world().content.scenes if s.when is not None
            for c in s.when.conditions if c.fate == patron]


ALL_ROUTES = [(p, i) for p, met in _fates().items() for i in range(len(met))]


@pytest.mark.parametrize(("patron", "route"), ALL_ROUTES)
def test_a_fate_met_by_any_one_of_its_visits_reads_as_met_in_every_scene_that_names_it(patron: str, route: int):
    w = shipped_world()
    met = _fates()
    base = replace(walk(), results=tuple(r for r in walk().results if r[0] not in {x.beat for x in met[patron]}),
                   ledger=())
    assert fate_state(base, w, patron) == "unmet"
    visit = met[patron][route]
    state = replace(base, results=(*base.results, (visit.beat or "", visit.states[0])))
    assert fate_state(state, w, patron) == "met", f"{visit.beat} {visit.states[0]}"
    for scene, c in _reading(patron):
        assert holds(state, w, c) and not holds(base, w, c), (scene, visit.beat)


def test_bryony_s_fate_is_read_by_her_day_54_scene_and_her_spread_thin_clause():
    assert {s for s, _ in _reading("bryony")} == {"bryony_called_it_off", "spread_bryony_free"}


def _copies(scenes: tuple[Scene, ...]) -> list[tuple[str, str]]:
    """Pairs of scenes with the same lines whose `when`s differ only in which visit of one fate they read met."""
    routes = {(w.beat, w.states): p for p, met in _fates().items() for w in met}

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


def test_no_scene_keeps_a_copy_of_itself_for_each_visit_that_can_meet_a_fate():
    scenes = shipped().content.scenes
    assert _copies(scenes) == []
    called = next(s for s in scenes if s.id == "bryony_called_it_off")
    one = replace(called, id="planted_one", when=When("bryony_tom_cough", ("bryony_told",)))
    two = replace(called, id="planted_two", when=When("bryony_tom_again", ("bryony_told_again",)))
    assert _copies((*scenes, one, two)) == [("planted_one", "planted_two")], "the guard sees a copy"


def _learned(aims: tuple[tuple[str, str], ...], day: int) -> tuple[dict[str, str], set[str]]:
    played = play(shipped(), 1, "steered", day, using=steered(aims), checked=False)
    assert played.failures == ()
    return dict(played.state.results), {e for e, _ in played.state.learned}


@pytest.mark.parametrize("aims", [(("bryony_tom_cough", "bryony_told"),),
                                  (("bryony_tom_cough", "none"), ("bryony_tom_again", "bryony_told_again"))])
def test_bryony_says_she_called_it_off_and_her_name_is_written_by_either_visit(aims: tuple[tuple[str, str], ...]):
    results, learned = _learned(aims, 55)
    assert results["bryony_called_it_off"] == "seen" and "list_bryony_tom" in learned


@pytest.mark.parametrize(("aims", "entry"), [
    ((("lettice_dream", "lettice_confessed"), ("lettice_coat", "coat_burns")), "list_lettice"),
    ((("lettice_dream", "none"), ("lettice_coat_held", "coat_held")), "list_lettice_late")])
def test_lettice_s_name_is_written_when_the_coat_burns_by_either_visit(aims: tuple[tuple[str, str], ...], entry: str):
    _, learned = _learned(aims, 32)
    assert entry in learned


def test_the_loader_refuses_a_fate_no_patron_has_a_state_it_cannot_stand_in_and_a_visit_waiting_on_one():
    w = shipped_world()
    content = w.content
    scenes, visits = content.scenes, content.visits
    i, j = len(scenes), next(k for k, v in enumerate(visits) if v.when is None)
    planted = replace(content, scenes=(*scenes, replace(scenes[0], id="planted", when=When(
        None, ("met",), fate="bryony", also=(When(None, ("met",), fate="nobody"), When(None, ("sometimes",), fate="bryony"))))),
        visits=(*visits[:j], replace(visits[j], when=When(None, ("met",), fate="lettice")), *visits[j + 1:]))
    found = {(p.where, p.reason) for p in check_endings(planted, w.calendar)}
    assert {(f"scenes[{i}].when[1].fate", "unknown_id"), (f"scenes[{i}].when[2].is[0]", "unknown_state"),
            (f"visits[{j}].when.is[0]", "unsettled_state")} <= found
    assert not {p for p in check_endings(content, w.calendar) if ".fate" in p.where or "unsettled" in p.reason}
