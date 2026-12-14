"""A `when` has no negation, so a line that steps aside for a variant lists the other states of its beat by hand, and a
scene that steps aside comes after its variants in the slot and keys on each of them standing unmet. In every
combination of states its keyed beats can stand in (`content/when_checks.py`, `beat_states`), exactly one of the group
comes, the members played in slot order; for a day's echoes of one ask, at most one does. A combination a keyed visit's
own `when` rules out (Bryony's day-46 plea comes only after day 4 went `none` or `bryony_settled`) is never reached, so
it is not counted."""
from collections.abc import Sequence
from typing import Any
from dataclasses import replace
from itertools import product

import pytest

from gotobeds_app import engine
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
CONTENT = LIB.content
START = engine.new_game(1, WORLD)
COUGH, AGAIN, COTTAGE = "bryony_tom_cough", "bryony_tom_again", "bryony_keep_cottage"
Member = tuple[str, engine.When | None]


def states(beat: str) -> list[str]:
    return sorted(beat_states(CONTENT, LIB.threadings, LIB.unthreadings, beat, LIB.callings, LIB.forgettings))


def on(when: engine.When | None, keyed: Sequence[str]) -> engine.When | None:
    """`when`'s conditions on the keyed beats alone; None when it has none."""
    found = [c for c in (when.conditions if when is not None else ()) if c.beat in keyed]
    return replace(found[0], also=tuple(found[1:])) if found else None


def combos(keyed: Sequence[str]) -> list[engine.State]:
    """A state for each combination of the keyed beats' states that the keyed visits' own `when`s allow."""
    out: list[engine.State] = []
    for picked in product(*(states(b) for b in keyed)):
        state = replace(START, results=tuple((b, s) for b, s in zip(keyed, picked) if s != "unmet"))
        if all(s == "unmet" or holds(state, WORLD, on(_own(b), keyed)) for b, s in zip(keyed, picked)):
            out.append(state)
    return out


def _own(beat: str) -> engine.When | None:
    entry = CONTENT.visit_by_id.get(beat) or CONTENT.scene_by_id.get(beat)
    return None if entry is None else entry.when


def playing(members: Sequence[Member], keyed: Sequence[str]) -> list[tuple[tuple[tuple[str, str], ...], list[str]]]:
    """For each reachable combination, the combination and the members that come in it, played in the order given: a
    member that comes stands seen for those after it."""
    ids = [*keyed, *(m for m, _ in members)]
    out: list[tuple[tuple[tuple[str, str], ...], list[str]]] = []
    for start in combos(keyed):
        state, came = start, list[str]()
        for m, w in members:
            if holds(state, WORLD, on(w, ids)):
                came.append(m)
                state = replace(state, results=(*state.results, (m, "seen")))
        out.append((start.results, came))
    return out


def opening(visit: str, *lines: str) -> list[Member]:
    v = CONTENT.visit_by_id[visit]
    whens = dict(zip(v.opening, v.opening_when or (None,) * len(v.opening)))
    assert set(lines) <= set(whens), lines
    return [(line, whens[line]) for line in lines]


def scenes(*ids: str) -> list[Member]:
    return [(i, CONTENT.scene_by_id[i].when) for i in ids]


ONE_OF = {
    "tom_lady_day": (scenes("tom_lady_day_cough", "tom_lady_day_cough_late", "tom_lady_day"), (COUGH, AGAIN)),
    "bryony_grey_hair": (scenes("bryony_grey_hair", "bryony_grey_hair_gran_gone"), (COTTAGE,)),
}


@pytest.mark.parametrize("group", ONE_OF)
def test_exactly_one_of_a_base_and_its_variants_comes_in_every_state(group: str) -> None:
    members, keyed = ONE_OF[group]
    found = playing(members, keyed)
    assert len(found) >= 2 * len(members), "too few states to tell the members apart"
    assert [(where, who) for where, who in found if len(who) != 1] == []


def test_the_cough_narration_comes_exactly_where_toms_coughing_cottage_line_does() -> None:
    whens = dict(opening("tom_bottle", "tom_bottle_coughs", "tom_bottle_cottage_cough"))
    for state in combos((COUGH,)):
        assert holds(state, WORLD, whens["tom_bottle_coughs"]) == holds(state, WORLD, whens["tom_bottle_cottage_cough"])


def _day_scenes(day: int, slot: engine.Slot, keyed: str) -> list[Member]:
    """The scenes placed in `slot` of `day` whose `when` reads `keyed`."""
    placed = set(CONTENT.played_by_day[day].beats[slot])
    return [(i, s.when) for i, s in CONTENT.scene_by_id.items()
            if i in placed and s.when is not None and any(c.beat == keyed for c in s.when.conditions)]


MORNING, AFTERNOON = engine.Slot.MORNING, engine.Slot.AFTERNOON


@pytest.mark.parametrize(("day", "slot", "keyed", "least"), [
    (54, MORNING, (COUGH, AGAIN), 7), (177, MORNING, ("hob_moss",), 4), (275, AFTERNOON, ("hob_forget",), 2),
    (149, MORNING, ("ivy_forget",), 2)])
def test_at_most_one_of_a_slots_scenes_on_an_ask_comes(day: int, slot: engine.Slot, keyed: tuple[str, ...], least: int) -> None:
    members = [m for k in keyed for m in _day_scenes(day, slot, k)]
    members = list(dict(members).items())
    assert len(members) >= least, members
    assert [(where, who) for where, who in playing(members, keyed) if len(who) > 1] == []


def test_the_check_goes_red_on_a_base_that_never_steps_aside_and_on_one_that_steps_aside_too_far() -> None:
    members, keyed = ONE_OF["tom_lady_day"]
    *variants, base = members
    always = playing([*variants, (base[0], None)], keyed)
    assert any(len(who) == 2 for _, who in always), "a base with no `when` plays beside its variant"
    when = base[1]
    assert when is not None
    short = replace(when, states=("seen",))
    never = playing([*variants, (base[0], short)], keyed)
    assert any(who == [] for _, who in never), "a base missing a state leaves that state with nothing"


KEPT_SILENT = [
    # An echo or fate line that speaks to an ask stays out of the state where the ask never happened
    # (docs/decisions/counter.md, "Declining is a verb on every offer").
    ("lettice_coat_burns_late", "lettice_coat_held", "unmet"),
    ("echo_alms_still_waiting", "wat_almswoman_chest", "unmet"),
    ("echo_kit_plate", "wat_kit_supper", "unmet"),
    ("echo_gran_lapsed_buried", "bryony_keep_cottage", "unmet"),
    ("echo_wilf_forget_lapsed", "wilf_forget", "unmet"),
    ("echo_abner_dropsy_wrong", "abner_maud_dropsy", "unmet"),
    ("echo_tom_forget_lapsed", "tom_forget", "unmet"),
    ("echo_ivy_ring_lapsed", "ivy_ring", "unmet"),
    ("echo_amos_bell_lapsed", "amos_bell", "unmet"),
    # Hob's gate line would tell a man still waiting on the calling-back that nothing is left to get out
    # (docs/decisions/counter.md, "Declining is a verb on every offer").
    ("hob_news_drove_gate", "hob_moss", "owed"),
    # Her first call-off, with the same lines, already plays on that path (docs/decisions/counter.md, "Declining is a
    # verb on every offer").
    ("bryony_called_it_off_late", "bryony_tom_again", "unmet"),
]


def _keyed(base: str) -> list[Any]:
    entry = CONTENT.scene_by_id.get(base)
    when = entry.when if entry is not None else next(
        n.when for p in CONTENT.villagers for n in p.news if n.line == base)
    assert when is not None, base
    return list(when.conditions)


@pytest.mark.parametrize(("base", "beat", "state"), KEPT_SILENT)
def test_a_base_ruled_silent_in_a_state_still_leaves_it_out(base: str, beat: str, state: str) -> None:
    keyed = [c for c in _keyed(base) if c.beat == beat]
    assert keyed, "the base no longer keys this beat, so the ruling reads nothing"
    assert all(state not in c.states for c in keyed)
