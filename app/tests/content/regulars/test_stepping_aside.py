"""A `when` has no negation, so a line or scene that steps aside for a variant lists the other states of its beat by hand.
In every combination of states its keyed beats can stand in (`content/when_checks.py`, `beat_states`), exactly one of
the group comes; for a day's echoes of one ask, at most one does. A combination a keyed visit's own `when` rules out
(Bryony's day-46 plea comes only after day 4 went `none` or `bryony_settled`) is never reached, so it is not counted."""
from collections.abc import Sequence
from dataclasses import replace
from itertools import product

import pytest

from gotobeds_app import engine
from gotobeds_app.engine import CERTAIN_DAYS
from gotobeds_app.content.when_checks import UNSETTLED, beat_states, last_open, placed_days
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
CONTENT = LIB.content
START = engine.new_game(1, WORLD)
COUGH, AGAIN, GRAN, COTTAGE = "bryony_tom_cough", "bryony_tom_again", "bryony_keep_gran", "bryony_keep_cottage"
Member = tuple[str, engine.When | None]


def states(beat: str) -> list[str]:
    return sorted(beat_states(CONTENT, LIB.threadings, LIB.unthreadings, beat, LIB.callings, LIB.forgettings))


def on(when: engine.When | None, keyed: Sequence[str]) -> engine.When | None:
    """`when`'s conditions on the keyed beats alone; None when it has none."""
    found = [c for c in (when.conditions if when is not None else ()) if c.beat in keyed]
    return replace(found[0], also=tuple(found[1:])) if found else None


def settled(beat: str, state: str, day: int) -> bool:
    """`state` is an unsettled one that `beat`, a visit, can no longer stand in on `day`: it is open only until its due day,
    and unmet only if its own `when` can keep it from coming at all."""
    days = placed_days(CONTENT)
    visit = CONTENT.visit_by_id.get(beat)
    if visit is None or beat not in days or state not in UNSETTLED:
        return False
    after = days[beat] <= day - CERTAIN_DAYS
    return after and (state == "open" and last_open(CONTENT, beat, days[beat]) + CERTAIN_DAYS < day
                      or state == "unmet" and visit.when is None)


def combos(keyed: Sequence[str], day: int | None = None) -> list[engine.State]:
    """A state for each combination of the keyed beats' states that the keyed visits' own `when`s allow; with `day`, not
    those that stand a beat in a state it has settled out of by that day (`settled`)."""
    out: list[engine.State] = []
    for picked in product(*([s for s in states(b) if day is None or not settled(b, s, day)] for b in keyed)):
        state = replace(START, results=tuple((b, s) for b, s in zip(keyed, picked) if s != "unmet"))
        if all(s == "unmet" or holds(state, WORLD, on(_own(b), keyed)) for b, s in zip(keyed, picked)):
            out.append(state)
    return out


def _own(beat: str) -> engine.When | None:
    entry = CONTENT.visit_by_id.get(beat) or CONTENT.scene_by_id.get(beat)
    return None if entry is None else entry.when


def playing(members: Sequence[Member], keyed: Sequence[str], day: int | None = None) -> list[tuple[tuple[tuple[str, str], ...], list[str]]]:
    """For each reachable combination, the combination and the members that come in it."""
    return [(s.results, [m for m, w in members if holds(s, WORLD, on(w, keyed))]) for s in combos(keyed, day)]


def opening(visit: str, *lines: str) -> list[Member]:
    v = CONTENT.visit_by_id[visit]
    whens = dict(zip(v.opening, v.opening_when or (None,) * len(v.opening)))
    assert set(lines) <= set(whens), lines
    return [(line, whens[line]) for line in lines]


def scenes(*ids: str) -> list[Member]:
    return [(i, CONTENT.scene_by_id[i].when) for i in ids]


ONE_OF = {
    "tom_bottle_cottage": (opening("tom_bottle", "tom_bottle_cottage", "tom_bottle_cottage_cough"), (COUGH,)),
    "bryony_gran_church": (opening("bryony_keep_gran", "bryony_gran_church", "bryony_gran_church_off",
                                   "bryony_gran_church_cough"), (COUGH,)),
    "bryony_eighteen_soon": (opening("bryony_asks_seventeen", "bryony_eighteen_soon", "bryony_eighteen_soon_gran"), (GRAN,)),
    "tom_lady_day": (scenes("tom_lady_day", "tom_lady_day_cough", "tom_lady_day_cough_late"), (COUGH, AGAIN)),
    "bryony_grey_hair": (scenes("bryony_grey_hair", "bryony_grey_hair_gran_gone"), (COTTAGE,)),
}


SCENE_DAY = {"tom_lady_day": 54}
"""The day a group's scenes play, for the groups whose scenes come after the keyed visits have settled."""


@pytest.mark.parametrize("group", ONE_OF)
def test_exactly_one_of_a_base_and_its_variants_comes_in_every_state(group: str) -> None:
    members, keyed = ONE_OF[group]
    found = playing(members, keyed, SCENE_DAY.get(group))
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
    base, *variants = members
    always = playing([(base[0], None), *variants], keyed)
    assert any(len(who) == 2 for _, who in always), "a base with no `when` plays beside its variant"
    when = base[1]
    assert when is not None
    short = replace(when, states=tuple(s for s in when.states if s != "none"))
    never = playing([(base[0], short), *variants], keyed)
    assert any(who == [] for _, who in never), "a base missing a state leaves that state with nothing"
