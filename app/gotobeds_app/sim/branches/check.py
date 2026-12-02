"""Every branch is reachable and none softlocks: for each visit or scene with a `when`, placed on a played day, and for
each state its `when` names, a steered run plays the beat it waits on into that state (and, when that beat has a
`when` of its own, the beat that one waits on into its first state, and so on up the chain) and plays on to the day
after the gated beat's day. The gated beat must come to the counter while the beat it waits on stands in that state,
and every invariant holds on the way. A `when` on a patron's trust gets one steered run per band it names
(`trust.py`). A condition on the marsh's hold is steered by nothing of its own: its run plays the other conditions'
first states, and the gated beat must come while the hold stands in the band named. A condition on a patron's fate is
steered to each list entry it names through that entry's `learned` (`engine/endings/fixed.py`); unmet has no aims of
its own."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.content.forgettings import recipes_offered
from gotobeds_app.engine import Refused, State, When, World, apply, hold_band, new_game, standing, when_of
from gotobeds_app.engine.endings.fixed import fate_entries, fate_holds
from gotobeds_app.engine.passing.stood import stands
from gotobeds_app.minigames import forget

from ..run import Failure, Run
from ..violation import BRANCH_REACHABLE, NOT_CHECKED, Violation
from .pool import Steer, play_steered
from .steer import Aim
from .asked import asked_aims
from .trust import trust_aims
from .terms import terms_aims

SEED = 1
ASSESSOR_UNSTEERED = "branch_reachable_assessor"
"""Named in `NOT_CHECKED` when content has an Assessor: no run is steered up his ladder, so the scenes that ride along
with his visits (`marsh/assessor.py`, `riders`) and the `when` on Wat's warning are not checked here."""
FIGURE_UNSTEERED = "branch_reachable_figure"
"""Named in `NOT_CHECKED` when content has Ebba's figure: no run is steered up the causeway, so the reports that ride
along (`marsh/figure.py`) are reached only as far as the seeded players' workings bring her."""
RIDING_UNSTEERED = "branch_reachable_riding"
"""Named in `NOT_CHECKED` when content has riding scenes: no run is steered to the name or the back step they wait on, so
they are reached only as far as the seeded players bring them (`tests/content/regulars/test_regulars.py` reaches each)."""
SECOND_CHANCE_UNSTEERED = "branch_reachable_second_chance"
"""Named in `NOT_CHECKED` when a second chance (`Visit.second_chance_of`) waits on its first offer unmet: that needs trust short
on the first offer's day and close by its own, which no steered run is (`tests/content/test_wat_later_visits.py` reaches it
from a seeded state). The state `left` is steered, and is what the route floor lets go."""
MEMORIES_UNSTEERED = "branch_reachable_memories"
"""Named in `NOT_CHECKED` when a forgetting's outcome costs more memories than a steered run can pay: it makes only the
recipes offered on no patron's route (`content.forgettings.recipes_offered`), never one that wants a patron's terms (the
chestnut bottle's horse chestnuts), so the outcome that burns a wish too is reached from a seeded state
(`tests/content/forget/test_forget_later_visits.py`)."""
ENDING_UNSTEERED = "branch_reachable_ending"
"""Named in `NOT_CHECKED` when a beat waits on an ending: no run is steered toward an ending, so those beats are
skipped here; the ending's rule is checked on every seeded run instead (`story/endings.py`)."""


@dataclass(frozen=True)
class Branch:
    beat: str
    """The gated beat."""
    state: str
    """The state its `when` names that this run played toward."""
    run: Run
    came: bool
    """The gated beat came to the counter while the beat its `when` waits on stood in `state` (for a `when` on trust,
    `state` is the band, which the scene needs in order to come at all)."""
    wanted: str = "its when beat standing"

    @property
    def failures(self) -> tuple[Failure, ...]:
        if self.run.failures or self.came:
            return self.run.failures
        detail = f"{self.beat} did not come with {self.wanted} {self.state}"
        return (Failure(self.run.seed, self.run.player, Violation(BRANCH_REACHABLE, detail), self.run.log),)


def unsteered(world: World, beat: str, c: When, state: str) -> bool:
    """Condition `c` of `beat` names its first offer `unmet`, a state of a second chance no run is steered to."""
    return state == "unmet" and any(v.id == beat and v.second_chance_of == c.beat for v in world.content.visits)


def unaffordable(library: Library, world: World, c: When, state: str, day: int) -> bool:
    """Condition `c` names an outcome of a forgetting whose cheapest burn, in herbs, is more memories than a steered run
    can have made by `day` (`content.forgettings.recipes_offered`)."""
    visit = next((v for v in world.content.visits if v.id == c.beat), None)
    cases = [] if visit is None else [library.forgettings[r.forgets] for r in visit.on_outcome.values() if r.forgets and r.forgets in library.forgettings]
    costs = [len(forget.reading(case, p).burnt) for case in cases for p in forget.winners(case)
             if case.outcomes[forget.reading(case, p).verdict or ""] == state]
    return bool(costs) and min(costs) > len(recipes_offered(world, day))


def gated(world: World) -> tuple[tuple[str, int, When], ...]:
    """Each beat with a `when` that a played day places, with that day, in day then slot order."""
    out: list[tuple[str, int, When]] = []
    for d in world.content.days.played:
        for beats in d.beats.values():
            out += [(b, d.day, w) for b in beats if (w := when_of(world, b)) is not None]
    return tuple(out)


def aims(world: World, beat: str, state: str) -> tuple[Aim, ...]:
    """`beat` played into `state`, then up the chain of the `when`s on beats that it waits on, each into its first
    state, ahead of the trust, asking and terms aims beside it (a visit takes the first aim naming it, and a trust aim
    serves every visit of the patron). A condition there on trust, asking, terms or a fate is steered into its first state too, as of the day the beat
    waiting on it is placed (an unannounced visit waits on Bryony's trust and asking); the chain goes on through every
    condition on a beat, so a beat waiting on two others has both played."""
    out: list[Aim] = [(beat, state)]
    seen, queue = {beat}, [beat]
    while queue:
        at = queue.pop(0)
        up = when_of(world, at)
        if up is None:
            continue
        ahead = [c.beat for c in up.conditions if c.beat is not None and c.beat not in seen]
        out += [(c.beat, c.states[0]) for c in up.conditions if c.beat in ahead]
        steer = [(c, c.states[0]) for c in up.conditions if c.trust or c.asked or c.terms or c.fate]
        out += _together(world, steer, _placed_on(world, at)) if steer else ()
        seen.update(ahead)
        queue += ahead
    return (*out, *left_alone(world, [b for b, _ in out]))


def left_alone(world: World, beats: Iterable[str]) -> tuple[Aim, ...]:
    """Each second chance (`Visit.second_chance_of`) of `beats`, aimed `left`: a run steered to a first visit missed is
    not also steered through its second offer, which would make the first stand otherwise."""
    return tuple((v.id, "left") for v in world.content.visits if v.second_chance_of in set(beats))


def _placed_on(world: World, beat: str) -> int:
    return next(d.day for d in world.content.days.played if any(beat in b for b in d.beats.values()))


def _came(state: State, beat: str) -> bool:
    return any(b == beat for b, _ in state.results) or any(o.visit == beat for o in state.ledger)


def stood(world: World, run: Run, beat: str, at: Callable[[State], str]) -> tuple[str, ...]:
    """Where `at` stood just before and just after the command `beat` came in, replaying `run`; empty if it never
    came. Both, because one command (ending a slot) can let the anchor and then the beat go."""
    state = new_game(run.seed, world)
    for command in run.log:
        try:
            after = apply(state, command, world)
        except Refused:
            return ()
        if _came(after, beat):
            return (at(state), at(after))
        state = after
    return ()


def check_branches(library: Library, only: frozenset[str] | None = None,
                   states: frozenset[str] | None = None, jobs: int = 1, checked: bool = True) -> tuple[Branch, ...]:
    """One steered run per gated beat and state (or band) its `when` names; `only` limits it to those beats, `states`
    to those states. The runs are played across `jobs` processes (`pool.py`); `checked=False` leaves the invariants
    of each to the sweep (`play`), and a branch still fails when its beat does not come."""
    world = library.world()
    steers: list[Steer] = []
    judges: list[Callable[[Run], Branch]] = []
    if world.content.assessor is not None:
        NOT_CHECKED[ASSESSOR_UNSTEERED] = "no steered run climbs the Assessor's ladder; his scenes ride along unchecked"
    if world.content.days.riding:
        NOT_CHECKED[RIDING_UNSTEERED] = "no steered run aims at a riding scene's name or post; they ride along unchecked"
    if world.content.figure is not None:
        NOT_CHECKED[FIGURE_UNSTEERED] = "no steered run brings Ebba up the causeway; her nearer posts' reports ride along unchecked"
    for beat, day, when in gated(world):
        if only is not None and beat not in only:
            continue
        conds = when.conditions
        if any(c.on_ending for c in conds):
            NOT_CHECKED[ENDING_UNSTEERED] = "no steered run aims at an ending; its scenes are not checked as branches"
            continue
        for i, c in enumerate(conds):
            for state in (x for x in c.states if states is None or x in states):
                if unaffordable(library, world, c, state, day):
                    NOT_CHECKED[MEMORIES_UNSTEERED] = "no steered run can pay a forgetting's memories beyond the recipes offered on no patron's route"
                    continue
                if unsteered(world, beat, c, state):
                    NOT_CHECKED[SECOND_CHANCE_UNSTEERED] = "no steered run is short of trust on a first offer and close on its second chance"
                    continue
                aimed = [(o, _raw(world, o, state if j == i else o.states[0])) for j, o in enumerate(conds)]
                aims = (*_together(world, aimed, day), *left_alone(world, (o.beat for o, _ in aimed if o.beat)))
                steers.append((SEED, f"{_KIND[condition_kind(c)]}:{beat}:{state}", day + 1, aims))
                judges.append(_judge(world, beat, c, state))
    return tuple(judge(run) for judge, run in zip(judges, play_steered(library, steers, jobs, checked), strict=True))


def _judge(world: World, beat: str, c: When, state: str) -> Callable[[Run], Branch]:
    """The branch a run steered to `c` in `state` makes: whether `beat` came with `c` standing so."""
    def judge(run: Run) -> Branch:
        if c.beat is not None or c.hold is not None or c.fate is not None:
            return Branch(beat, state, run, state in stood(world, run, beat, _anchor(world, c, state)), _wanted(c))
        return Branch(beat, state, run, _came(run.state, beat), _WANTED[condition_kind(c)].format(c.trust or c.asked or c.terms))
    return judge


_KIND = {"beat": "branch", "trust": "trust", "asked": "asked", "terms": "terms", "hold": "hold", "fate": "fate"}
_WANTED = {"trust": "{}'s trust", "asked": "{}'s asking", "terms": "{}'s last terms"}


def condition_kind(c: When) -> str:
    """Which steering condition `c` takes: "terms", "trust", "asked", "hold", "fate" or "beat"."""
    if c.terms is not None:
        return "terms"
    if c.fate is not None:
        return "fate"
    return "trust" if c.trust is not None else "asked" if c.asked is not None else "hold" if c.hold else "beat"


def _raw(world: World, c: When, state: str) -> str:
    """The state to steer `c`'s beat into for it to stand `state`: a diagnosis stands `left` only as its second chance
    left stands in for it, so it is let go itself."""
    first = next((v for v in world.content.visits if v.id == c.beat), None)
    return "none" if state == "left" and first is not None and first.kind == "diagnosis" else state


def _anchor(world: World, c: When, state: str) -> Callable[[State], str]:
    """Where condition `c`, on a beat, the marsh's hold or a patron's fate, stands in a state."""
    if c.hold is not None:
        reading = c.hold
        return lambda s: hold_band(s, world, reading)
    if c.fate is not None:
        patron = c.fate
        return lambda s: state if fate_holds(s, world, patron, (state,)) else ""
    anchor = c.beat or ""
    if _raw(world, c, state) != state:
        return lambda s: stands(s, world, anchor)
    return lambda s: standing(s, anchor)


def _wanted(c: When) -> str:
    if c.fate is not None:
        return f"{c.fate}'s fate"
    return f"the marsh's {c.hold}" if c.hold is not None else "its when beat standing"


def _aims(world: World, c: When, state: str, day: int) -> tuple[Aim, ...]:
    """The aims that put condition `c` in `state`. None steer the marsh's hold: it is a projection of the work the other
    conditions' aims and the diligent player do, so its band is only checked where the beat comes."""
    if c.hold is not None:
        return ()
    if c.trust is not None:
        return trust_aims(world, c.trust, state, day)
    if c.asked is not None:
        return asked_aims(world, c.asked, state, day)
    if c.terms is not None:
        return terms_aims(world, c.terms, state, day)
    if c.fate is not None:
        meets = {e.id: e.learned for e in fate_entries(world, c.fate)}
        learned = meets.get(state)
        first = next((x for x in learned.conditions if x.beat is not None), None) if isinstance(learned, When) else None
        return aims(world, first.beat or "", first.states[0]) if first is not None else ()
    return aims(world, c.beat or "", state)


def _together(world: World, aimed: list[tuple[When, str]], day: int) -> tuple[Aim, ...]:
    """Every condition's aims, those on asking first and those on terms last: the steered player follows the first aim
    for a beat, a trust aim would let an asking visit go that the asking condition needs answered, and a beat aim picks
    which reply owes the work that a terms aim on the same visit then takes its term on."""
    first = sorted(aimed, key=lambda x: (x[0].asked is None, x[0].terms is not None))
    return tuple(a for c, s in first for a in _aims(world, c, s, day))
