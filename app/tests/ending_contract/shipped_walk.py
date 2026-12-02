"""The shipped world, and a save walked to the ending day that never works a night."""
from functools import cache

from gotobeds_app.content.forgettings.cases import HearthForgetting
from gotobeds_app.engine import Decline, EndSlot, Name, Next, State, World, apply, counter, new_game
from gotobeds_app.services import shipped


@cache
def shipped_world() -> World:
    return shipped().world()


@cache
def walk(decline: frozenset[str] = frozenset()) -> State:
    """A save that never works a night, declining the offers in `decline` and letting every other visitor go, at the
    ending day's first beat."""
    w = shipped_world()
    assert w.content.endings is not None
    state = apply(new_game(1, w), Name("Ann", "she"), w)
    while state.day < w.content.endings.day:
        beat = counter(state, w)
        state = apply(state, EndSlot() if beat is None else Decline(beat) if beat in decline else Next(), w)
    return state


def results_of(visit: str) -> list[str]:
    """Every result the shipped `visit` can leave standing at the ending: each outcome's id, or the outcomes of the
    releasing or forgetting it owes; `"declined"`; `"none"` (lapsed, or let go untaken); `"left"` for an ask let go
    unanswered; and `"unmet"` when a `when` may keep it away."""
    w = shipped_world()
    v = next(v for v in w.content.visits if v.id == visit)
    found = list[str]()
    for outcome, reply in v.on_outcome.items():
        assert reply.works is None and reply.calls is None, f"{visit}: {outcome} unread"
        if reply.forgets is not None:
            burnt = w.forgettings[reply.forgets]
            assert isinstance(burnt, HearthForgetting), outcome
            found += burnt.case.outcomes.values()
        else:
            found.append(w.releases[reply.releases].outcome if reply.releases else outcome)
    assert found, visit
    return [*found, "declined", "none", *(["left"] if v.kind == "ask" else []), *(["unmet"] if v.when else [])]


def came(visit: str, results: dict[str, str]) -> bool:
    """The shipped `visit` comes after the earlier `results`: its `when` holds on them."""
    v = next(v for v in shipped_world().content.visits if v.id == visit)
    return v.when is None or all(results.get(c.beat or "", "unmet") in c.states for c in v.when.conditions)


def result_sets(*visits: str) -> list[dict[str, str]]:
    """Every set of results `visits`, in play order, can leave, a visit whose `when` fails standing `"unmet"`."""
    combos = [dict[str, str]()]
    for visit in visits:
        combos = [{**c, visit: r} for c in combos
                  for r in ([x for x in results_of(visit) if x != "unmet"] if came(visit, c) else ["unmet"])]
    return combos


def beats(state: State, limit: int = 20) -> list[str]:
    """The beats that come to the counter from `state`, in order, until none is there."""
    w, out = shipped_world(), list[str]()
    while (beat := counter(state, w)) is not None and len(out) < limit:
        out.append(beat)
        state = apply(state, Next(), w)
    return out
