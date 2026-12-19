"""Every branch is reachable and none softlocks: for each visit or scene with a `when`, placed on a played day, and for
each state its `when` names, a steered run plays the beat it waits on into that state (and, when that beat has a
`when` of its own, the beat that one waits on into its first state, and so on up the chain) and plays on to the day
after the gated beat's day. The gated beat must come to the counter while the beat it waits on stands in that state,
and every invariant holds on the way. A `when` on a patron's trust gets one steered run per band it names
(`trust.py`). A condition on the marsh's hold is steered by nothing of its own, but for the Saltcote count, which is steered
through its children's `stands` beats (`steering/saltcote.py`), and Ebba's post short of the back step, which is steered
by letting go the work that brings her nearer (`steering/otherwise.py`): its run plays the other conditions'
first states, and the gated beat must come while the hold stands in the band named. A condition on a patron's fate is
steered to each list entry it names through that entry's `learned` (`engine/endings/fixed.py`); unmet has no aims of
its own. A visit aimed unmet, or a scene, is held out by its own `when` (`steering/held_out.py`), unless that lets go a
visit another condition names in other states. A condition on a promise lapsed is steered by making that promise and leaving it undone (`steering/lapsed.py`);
`"never"` has no aims of its own. One on a trade's rivals is steered by letting them go, or by making the first of them (`rivals.py`). A condition on the season, the weather or a feast or event is steered by nothing either: the day a beat is
placed on fixes it, so a run plays the other conditions' aims and the beat comes on that day or not. A base with
variants reads its `when` narrowed by them and gets one "otherwise" run, not one per state (`steering/otherwise.py`)."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from gotobeds_app.content import Library
from gotobeds_app.engine import State, When, World, read_of
from gotobeds_app.engine.endings.fixed import fate_entries

from ..run import Failure, Run, steps
from ..violation import BRANCH_REACHABLE, CHECKED_NIGHTLY, NOT_CHECKED, Violation
from ..sweep.shard import mine, pick
from .holds.guided import LAPSED, is_guided
from .holds.late import after_aims, seed_after
from .memories import memory_aims
from .steering.otherwise import runs, short_of_step
from .pool import Steer, play_judged
from .rivals import rivals
from .steer import Aim
from .asked import asked_aims, performed
from .steering.held_out import held_apart
from .steering.lapsed import LAPSE, lapse_visit
from .steering.saltcote import saltcote_states
from .steering.conditions import KIND, WANTED, anchor, condition_kind, placed, raw, wanted
from .trust import short_aims, trust_aims
from .terms import terms_aims

SEED = 1
RIDING_UNSTEERED = "branch_reachable_riding"
"""Named in `NOT_CHECKED` when content has riding scenes: no run is steered to the name or post they wait on, so they are
reached only as far as the seeded players bring them (`tests/content/regulars/test_regulars.py` reaches each). The ones
that wait on the back step are checked in the sweep (`sim/story/pace.py`); Ebba's reports of her nearer posts and Hob's
milk are not."""
SECOND_CHANCE_UNSTEERED = "branch_reachable_second_chance"
"""Named in `NOT_CHECKED` when a second chance (`Visit.second_chance_of`) waits on its first offer unmet and that first
offer's `when` is not on trust alone: a run holds trust short of it on its day (`trust.short_aims`), and nothing else."""
MEMORIES_UNSTEERED = "branch_reachable_memories"
"""Named in `NOT_CHECKED` when a forgetting's outcome costs more memories than a steered run can pay, even with the
recipes a patron's rarities make (`memories.py`)."""
SAVE_STATE_UNSTEERED = "branch_reachable_save_state"
"""Named in `NOT_CHECKED` when a beat waits on a morning slept through, a shelf's clue seen, a ring let lapse or a news line
said, alone or beside other conditions: the player's own choice or the draw's, which no steered run aims at
(`tests/content/throughline/test_throughline.py` plays them; `tests/branch_contract/lapsed/test_coldhythe_promised.py` the
Coldhythe deaths after a promised release that lapsed)."""
ENDING_UNSTEERED = "branch_reachable_ending"
"""Named in `CHECKED_NIGHTLY` when a beat waits on an ending: those beats are skipped here and steered per scene by the
nightly simulator's `--endings` job (`scenes/endings.py`); here every ending is reached by the route floor's routes, and
its rule is checked on every seeded run (`story/endings.py`)."""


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
    """Condition `c` of `beat`, or another condition of its `when`, reads the save (`reads_save`), or `c` names a first
    offer or scene `unmet` that no run can hold short (`trust.short_aims`) nor hold out by its own `when`
    (`steering/held_out.py`): no run is steered to it."""
    when = read_of(world, beat)
    return (reads_save(c) or when is not None and any(reads_save(o) for o in when.conditions)
            or unmet_first(world, beat, c, state) and short_aims(world, c.beat or "") is None
            and not held_apart(world, beat, c.beat or ""))


def reads_save(c: When) -> bool:
    """Condition `c` reads a morning slept through, a shelf's clue seen, a ring let lapse or a news line said, which a
    steered run never aims at."""
    return c.slept is not None or c.made is not None or c.clue is not None or c.ring is not None or c.said is not None


def unmet_first(world: World, beat: str, c: When, state: str) -> bool:
    """`beat` waits on `c.beat` unmet: it is the second chance of that offer, or that beat is another scene, or an
    unannounced visit, which comes as a scene does, or a visit whose `when` is on trust alone; each stays unseen while
    the trust it waits on is held short."""
    if state != "unmet":
        return False
    other = world.content.visit_by_id.get(c.beat or "")
    return any(v.id == beat and v.second_chance_of == c.beat for v in world.content.visits) or (
        c.beat is not None and c.beat != beat and (c.beat in world.content.scene_by_id or (
            other is not None and (other.unannounced or short_aims(world, other.id) is not None))))


def _ahead(library: Library, world: World, beat: str, c: When, state: str, day: int) -> tuple[tuple[Aim, ...], tuple[Aim, ...]] | None:
    """The aims a run steered to `c` in `state` takes beside its conditions' own, ahead of them and after them: a first
    offer unmet held short of its band (`trust.short_aims`), or another visit or scene unmet held out by its own `when`
    (`steering/held_out.py`), which the conditions' aims on the same visits give way to,
    since the steered player falls through to a later aim on a visit an earlier one leaves alone; and a forgetting paid
    with a patron's rarity (`memories.py`). None, naming it in `NOT_CHECKED`, when no run can be steered so."""
    if unmet_first(world, beat, c, state):
        short = short_aims(world, c.beat or "")
        short = held_apart(world, beat, c.beat or "") or None if short is None else short
    else:
        short = held_apart(world, beat, c.beat or "") if state == "unmet" else ()
    paid = memory_aims(library, world, c, state, day)
    if short is None:
        NOT_CHECKED[SECOND_CHANCE_UNSTEERED] = "no steered run holds a first offer's when short but on trust"
    if paid is None:
        NOT_CHECKED[MEMORIES_UNSTEERED] = "no steered run can pay a forgetting's memories, a patron's rarities included"
    return None if short is None or paid is None else (short, paid)


def gated(world: World) -> tuple[tuple[str, int, When], ...]:
    """Each beat with a `when` that a played day places, with that day and what it reads (`read_of`), in day then slot
    order: a base whose variants key a beat is one, with a `when` of its own or not."""
    out: list[tuple[str, int, When]] = []
    for d in world.content.days.played:
        for beats in d.beats.values():
            out += [(b, d.day, w) for b in beats if (w := read_of(world, b)) is not None]
    return tuple(out)


def save_state_beats(world: World) -> tuple[str, ...]:
    """The beats `check_branches` leaves unsteered because a condition reads the save (`reads_save`), sorted: each is
    named in `NOT_CHECKED`, and `tests/branch_contract/test_sim.py` pins the set so a new one cannot join unseen."""
    return tuple(sorted({b for b, _, w in gated(world) if not any(c.on_ending for c in w.conditions)
                         and any(reads_save(c) for c in w.conditions)}))


def aims(world: World, beat: str, state: str) -> tuple[Aim, ...]:
    """`beat` played into `state`, then up the chain of the `when`s on beats that it waits on, each into its first
    state, ahead of the trust, asking and terms aims beside it (a visit takes the first aim naming it, and a trust aim
    serves every visit of the patron). A condition there on trust, asking, terms or a fate is steered into its first state too, as of the day the beat
    waiting on it is placed (an unannounced visit waits on Bryony's trust and asking); the chain goes on through every
    condition on a beat, so a beat waiting on two others has both played. A beat aimed `unmet` has no chain: playing what
    it waits on into its first states would bring it in."""
    out: list[Aim] = [(beat, state)]
    seen, queue = {beat}, [beat] if state != "unmet" else []
    while queue:
        at = queue.pop(0)
        up = read_of(world, at)
        if up is None:
            continue
        ahead = [c.beat for c in up.conditions if c.beat is not None and c.beat not in seen]
        out += [(c.beat, c.states[0]) for c in up.conditions if c.beat in ahead]
        steer = [(c, c.states[0]) for c in up.conditions if c.trust or c.asked or c.terms or c.fate or c.lapsed or c.rival_trade]
        out += together(world, steer, _placed_on(world, at)) if steer else ()
        seen.update(ahead)
        queue += ahead
    out = [(b, LAPSED if s == "none" and is_guided(world, b) else s) for b, s in out]
    aimed = {b for b, _ in out}
    out += [r for b, s in out if s == "traded" for r in rivals(world, b) if r[0] not in aimed]
    return (*out, *left_alone(world, [b for b, _ in out]))


def left_alone(world: World, beats: Iterable[str], but: str | None = None) -> tuple[Aim, ...]:
    """Each second chance (`Visit.second_chance_of`) of `beats`, aimed `left`: a run steered to a first visit missed is
    not also steered through its second offer, which would make the first stand otherwise. `but`, the second chance a
    run is steered to, is aimed at its first pick instead, so the work it offers is taken too (and the run drops the
    `left` aim the chain's own `left_alone` gives it); a scene's own condition on such a second chance, aimed otherwise,
    drops it too (`check_branches`)."""
    return tuple((v.id, v.picks[0].outcome if v.id == but and v.picks else "left") for v in world.content.visits
                 if v.second_chance_of in set(beats))


def _placed_on(world: World, beat: str) -> int:
    return next(d.day for d in world.content.days.played if any(beat in b for b in d.beats.values()))


def _came(state: State, beat: str) -> bool:
    return any(b == beat for b, _ in state.results) or any(o.visit == beat for o in state.ledger)


def stood(world: World, run: Run, beat: str, at: Callable[[State], str]) -> tuple[str, ...]:
    """Where `at` stood just before and just after the command `beat` came in, replaying `run`; empty if it never
    came. Both, because one command (ending a slot) can let the anchor and then the beat go."""
    for before, after in steps(run, world):
        if after is None:
            return ()
        if _came(after, beat):
            return (at(before), at(after))
    return ()


def check_branches(library: Library, only: frozenset[str] | None = None,
                   states: frozenset[str] | None = None, jobs: int = 1, checked: bool = True) -> tuple[Branch, ...]:
    """One steered run per gated beat and state (or band) its `when` names; `only` limits it to those beats, `states`
    to those states. The runs are played across `jobs` processes (`pool.py`); `checked=False` leaves the invariants
    of each to the sweep (`play`), and a branch still fails when its beat does not come."""
    world = library.world()
    steers: list[Steer] = []
    judges: list[Callable[[Run], Branch]] = []
    if world.content.days.riding:
        NOT_CHECKED[RIDING_UNSTEERED] = ("no steered run aims at a riding scene's name or post; they ride along unchecked, "
                                         "except those on the back step (`sim/story/pace.py`)")
    for beat, day, when in gated(world):
        if only is not None and beat not in only:
            continue
        conds = when.conditions
        if any(c.on_ending for c in conds):
            CHECKED_NIGHTLY[ENDING_UNSTEERED] = "per-scene: nightly (--endings)"
            continue
        if any(reads_save(c) for c in conds):
            NOT_CHECKED[SAVE_STATE_UNSTEERED] = ("no steered run sleeps through a morning, finds a shelf's clue, lets a ring lapse or hears a news line: "
                                                 + ", ".join(save_state_beats(world)))
            continue
        for i, state in runs(world, beat, conds, states):
            c = conds[i]
            if condition_kind(c) == "placed":
                continue
            extra = _ahead(library, world, beat, c, state, day)
            if extra is None:
                continue
            aimed = [(o, raw(world, o, state if j == i else o.states[0])) for j, o in enumerate(conds)]
            rest = left_alone(world, (o.beat for o, _ in aimed if o.beat), beat)
            held = {b for b, _ in extra[0]}
            named = {o.beat: s for o, s in aimed if o.beat}
            body = tuple(a for a in together(world, aimed, day) if a[0] not in held and a != (beat, "left")
                         and not (a[1] == "left" and named.get(a[0], "left") not in ("left", "unmet", "none")))
            late = after_aims(world, [o.beat for o, s in aimed if s == "unmet" and o.beat])
            steers.append((seed_after(world, late, SEED), f"{KIND[condition_kind(c)]}:{beat}:{state}", day + 1,
                           (*late, *extra[0], *body, *performed(world, beat), *rest, *extra[1],
                            *short_of_step(world, conds, day))))
            judges.append(_judge(world, beat, c, state))
    keep = mine([(s[0], s[1]) for s in steers])
    return tuple(play_judged(library, pick(steers, keep), pick(judges, keep), jobs, checked))


def _judge(world: World, beat: str, c: When, state: str) -> Callable[[Run], Branch]:
    """The branch a run steered to `c` in `state` makes: whether `beat` came with `c` standing so."""
    def judge(run: Run) -> Branch:
        if c.beat is not None or c.hold is not None or c.fate is not None or c.lapsed is not None or c.rival_trade is not None:
            return Branch(beat, state, run, state in stood(world, run, beat, anchor(world, c, state)), wanted(c))
        return Branch(beat, state, run, _came(run.state, beat), WANTED[condition_kind(c)].format(c.trust or c.asked or c.terms))
    return judge


def _aims(world: World, c: When, state: str, day: int) -> tuple[Aim, ...]:
    """The aims that put condition `c` in `state`. None steer the marsh's hold: it is a projection of the work the other
    conditions' aims and the diligent player do, so its band is only checked where the beat comes."""
    if c.hold == "saltcote":
        return tuple(a for beat, to in saltcote_states(world, state) for a in aims(world, beat, to))
    if c.hold is not None or placed(c):
        return ()
    if c.trust is not None:
        return trust_aims(world, c.trust, state, day)
    if c.asked is not None:
        return asked_aims(world, c.asked, state, day)
    if c.terms is not None:
        return terms_aims(world, c.terms, state, day, c.job)
    if c.fate is not None:
        meets = {e.id: e.learned for e in fate_entries(world, c.fate)}
        learned = meets.get(state)
        first = next((x for x in learned.conditions if x.beat is not None), None) if isinstance(learned, When) else None
        return aims(world, first.beat or "", first.states[0]) if first is not None else ()
    if c.lapsed is not None:
        promised = lapse_visit(world, c, state)
        return aims(world, promised, LAPSE + state) if promised is not None else ()
    if c.rival_trade is not None:
        others = rivals(world, c.rival_trade)
        return aims(world, others[0][0], "traded") if state == "traded" and others else others
    return aims(world, c.beat or "", state)


def together(world: World, aimed: list[tuple[When, str]], day: int) -> tuple[Aim, ...]:
    """Every condition's aims, those on asking first and those on terms last: the steered player follows the first aim
    for a beat, a trust aim would let an asking visit go that the asking condition needs answered, and a beat aim picks
    which reply owes the work that a terms aim on the same visit then takes its term on."""
    first = sorted(aimed, key=lambda x: (x[0].asked is None, x[0].terms is not None))
    return tuple(a for c, s in first for a in _aims(world, c, s, day))
