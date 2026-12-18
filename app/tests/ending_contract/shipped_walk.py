"""The shipped world, and a save walked to the ending day that never works a night."""
from dataclasses import replace
from functools import cache

from gotobeds_app.content.forgettings.cases import HearthForgetting
from gotobeds_app.engine import close_scenes, over
from gotobeds_app.engine.content.model_days import Scene
from gotobeds_app.engine.endings.fixed import fate_entries, fates
from gotobeds_app.engine import Decline, EndSlot, Hung, Name, Next, Reached, Slot, State, World, apply, counter, new_game
from gotobeds_app.services import shipped
from tests.guided import past_guided


@cache
def shipped_world() -> World:
    return shipped().world()


@cache
def walk(decline: frozenset[str] = frozenset(), until: int | None = None) -> State:
    """A save that never works a night, declining the offers in `decline` and letting every other visitor go, at the
    first beat of day `until`, the ending day when None."""
    w = shipped_world()
    assert w.content.endings is not None
    state = past_guided(apply(new_game(1, w), Name("Ann", "she"), w), w)
    while state.day < (until or w.content.endings.day):
        beat = counter(state, w)
        state = apply(state, EndSlot() if beat is None else Decline(beat) if beat in decline else Next(), w)
    return state


def fates_met(state: State) -> State:
    """`state` with one letting-go entry written for every patron's fate, so only a harmful working can rule the ending out."""
    w = shipped_world()
    return replace(state, learned=(*state.learned, *((fate_entries(w, f.patron)[0].id, 100) for f in fates(w))))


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
    return v.when is None or all(standing_in(results, c.beat or "") in c.states for c in v.when.conditions)


def standing_in(results: dict[str, str], beat: str) -> str:
    """Where `beat` stands in `results`: as its second chance does once that has a result (`engine.stands`)."""
    again = next((v.id for v in shipped_world().content.visits if v.second_chance_of == beat), None)
    later = results.get(again or "", "unmet")
    return results.get(beat, "unmet") if later == "unmet" else later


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
        if beat not in close_scenes(w.content):
            out.append(beat)
        state = apply(state, Next(), w)
    return out


def overriding(state: State, results: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    """`state`'s results with `results` added, a visit's earlier result and that of its second chance dropped: the walk
    let the second chance go, and what it left would stand in for the result being set."""
    set_here = {b for b, _ in results}
    again = {v.id for v in shipped_world().content.visits if v.second_chance_of in set_here}
    return (*(r for r in state.results if r[0] not in again), *results)


def kit_ring(state: State, hung: bool = True) -> State:
    """`state` with Kit's ring renewed at Michaelmas and on the wall, or (not `hung`) as the walk leaves it, given way."""
    return replace(state, wall=(*state.wall, Hung("kit", 605))) if hung else state


def fixed(ending: str, kind: str, colouring: str, door: str | None = None, results: tuple[tuple[str, str], ...] = (),
          terms: tuple[tuple[str, str], ...] = (), hung: bool = True) -> State:
    """The walked save with `ending` fixed on it, coloured so, with `door` at the door and `results` and `terms` added,
    and Kit's ring hung unless `hung` is False."""
    state = kit_ring(walk(), hung)
    return replace(state, ending=Reached(ending, kind, colouring, door), results=overriding(state, results),
                   terms=(*state.terms, *terms))


COBB_MET = ("cobb_inspector", "cobb_church_door")
"""What meeting Mr Cobb writes in the grimoire."""


def cobb_unmet(state: State) -> State:
    """`state` as if Mr Cobb were not yet met: the walk lets his everyday bottle visit go on day 176, which meets him, and
    a test of his first meeting at an ending's scene needs him unmet."""
    return replace(state, met=tuple(m for m in state.met if m != "cobb"),
                   learned=tuple(e for e in state.learned if e[0] not in COBB_MET))


def seen(state: State, until: int) -> tuple[list[tuple[int, Slot, str]], State]:
    """Every beat seen from `state` to the end of day `until`, with its day and slot, and the state reached."""
    w, out = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until and not over(state, w):
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
            out.append((state.day, state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return out, state


def kit_fate(results: dict[str, str], hung: bool = True) -> str:
    """What became of Kit, from his two visits' results and where his ring stands, worked out apart from any scene's
    `when`: `"grows"` (let grow), `"saltcote"`, `"easy_end"`, `"kept"` (still nine, his ring renewed) or `"gave"` (his
    ring gave way)."""
    if results.get("wat_kit_grow") == "kit_grows":
        return "grows"
    return {"kit_to_saltcote": "saltcote", "wat_easy_end": "easy_end", "wat_awake_end": "easy_end"}.get(
        results.get("wat_kit_cough", ""), "kept" if hung else "gave")


def differ_beyond(scenes: list[Scene], own: dict[str, str], beat: str) -> list[str]:
    """What sets `scenes` apart other than the one line each tells (`own`, scene id to that line id) and the `beat`
    condition: a copied scene whose cast, lines around that one, order or other conditions have drifted."""
    def shape(s: Scene) -> tuple[object, ...]:
        rest = tuple(c for c in s.when.conditions if c.beat != beat) if s.when else ()
        return (s.cast, tuple("OWN" if x == own[s.id] else x for x in s.lines), rest,
                replace(s, id="", cast=(), lines=(), source="", when=None))
    first, *others = scenes
    return [s.id for s in others if shape(s) != shape(first)]
