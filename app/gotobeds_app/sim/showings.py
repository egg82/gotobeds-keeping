"""What each showing at the counter reads (docs/decisions/counter.md, "A line plays once per showing"; "Lines carry the
scene in full sentences, and every name is introduced"). A showing is a beat at the counter, from when it arrives until
the counter moves to another. No line id is shown twice in one day, unless the scene carrying it is `repeatable`, and a
villager's arrival lines play once in a game, whatever day it comes round to, and so do an ordinary customer's ask and
signs: a case family that comes back opens on its `again` line. A
showing that is someone's first meeting opens on their arrival, with a line in their own voice, before the beat's own
lines: never on the beat's ask alone. An ending's herald (a winter passage's `herald`) is spoken by people already met:
it is never a first meeting."""

from dataclasses import dataclass, field

from gotobeds_app.engine import Slot, State, World, arriving, counter, met, request_lines, scene_lines
from gotobeds_app.engine.counter.news import opening_lines
from gotobeds_app.engine.marsh.written import item_lines
from gotobeds_app.engine.standing.first_case import given, given_at

from .violation import ARRIVAL, HERALD_UNMET, LINE_TWICE, UNFILLED, Violation


def cast_of(world: World, beat: str) -> tuple[str, ...]:
    """Who is at the counter for `beat`: a visit's villager or a scene's cast."""
    visit = world.content.visit_by_id.get(beat)
    return (visit.villager,) if visit is not None else world.content.scene_by_id[beat].cast


def own_lines(world: World, beat: str, state: State) -> tuple[str, ...]:
    """The line ids of `beat` itself as it arrives at `state`, after any arrival."""
    scene = world.content.scene_by_id.get(beat)
    if scene is not None:
        return item_lines(state, world, beat, scene_lines(state, world, scene.lines), True)
    visit = world.content.visit_by_id[beat]
    return (*opening_lines(state, world, visit), *request_lines(state, world, visit))


def lines_of(world: World, beat: str, state: State) -> tuple[tuple[str, ...], bool]:
    """The line ids the page reads for `beat` as it arrives at `state`, and whether the beat may come round again in a
    day."""
    own = own_lines(world, beat, state)
    scene = world.content.scene_by_id.get(beat)
    return (*arriving(state, world.content, cast_of(world, beat), own), *own), scene is not None and scene.repeatable


def arrivals(state: State, world: World, beat: str, ids: tuple[str, ...]) -> list[Violation]:
    """A violation for each of `beat`'s people met here for the first time whose arrival `ids` do not open on, or whose
    arrival has no line in their own voice, unless the beat opens on its own entrance (a line that `enters`), which plays in
    place of the arrival; the keeper, whose page is open from the start, has none. A first meeting plays at most one line
    that `enters`."""
    content, found = world.content, list[Violation]()
    known, lines = met(state), content.line_by_id
    entering = bool(ids) and lines[ids[0]].enters
    at, first = 0, False
    for who in cast_of(world, beat):
        villager = next(v for v in content.villagers if v.id == who)
        if who in known or villager.role == "keeper":
            continue
        first, own = True, ids[at:at + len(villager.arrival)]
        if villager.arrival and own == villager.arrival:
            if all(lines[x].speaker != who for x in own):
                found.append(Violation(ARRIVAL, f"day {state.day}: {who}'s arrival at {beat} has no line of theirs"))
            at += len(villager.arrival)
        elif not (entering and at == 0):
            found.append(Violation(ARRIVAL, f"day {state.day}: {who} first met at {beat} with no arrival"))
    entrances = [x for x in ids if lines[x].enters]
    if first and len(entrances) > 1:
        found.append(Violation(ARRIVAL, f"day {state.day}: {beat} plays {len(entrances)} entrances at a first meeting: {', '.join(entrances)}"))
    return found


def herald_unmet(state: State, world: World, beat: str) -> list[Violation]:
    """A violation for each of the people in `beat`, an ending's herald, not met before it comes."""
    passed = world.content.days_passed
    if passed is None or all(p.herald != beat for p in passed.passages):
        return []
    known = met(state)
    return [Violation(HERALD_UNMET, f"day {state.day}: {who} not met before the herald {beat}")
            for who in cast_of(world, beat) if who not in known]


def unfilled(state: State, world: World, beat: str, ids: tuple[str, ...]) -> list[Violation]:
    """A violation for each line of `beat` with a span saying what was given when nothing was given at the case it speaks
    of: the visit's own villager's first case of the season, or the visit a scene's `when` is keyed on."""
    content = world.content
    says = [x for x in ids if any(s.fills == "given" for s in content.line_by_id[x].spans)]
    if not says:
        return []
    scene = content.scene_by_id.get(beat)
    visit = content.visit_by_id.get(beat)
    name = (given_at(state, world, scene.when.beat) if scene is not None and scene.when is not None and scene.when.beat is not None
            else given(state, world, visit.villager) if visit is not None else None)
    return [] if name is not None else [Violation(UNFILLED, f"day {state.day}: {x} shown by {beat} with nothing given to say") for x in says]


@dataclass
class Showings:
    """What one run has shown: the beat at the counter now, and the line ids each beat showed on the day it is on."""
    now: tuple[int, Slot, str] | None = None
    day: int = 0
    shown: dict[str, str] = field(default_factory=lambda: dict[str, str]())
    """Line id to the beat that showed it, today."""
    arrived: dict[str, str] = field(default_factory=lambda: dict[str, str]())
    """Arrival line id to the beat that showed it, in the whole run."""
    asked: dict[str, str] = field(default_factory=lambda: dict[str, str]())
    """A customer's ask and signs line id to the beat that showed it, in the whole run."""

    def returns(self, beat: str, ids: tuple[str, ...], world: World, day: int) -> list[Violation]:
        """A violation for each ask or signs line of `beat`, a customer with a return line, that an earlier showing read,
        and for a case family that has been asked before whose showing does not open on its return line."""
        visit = world.content.visit_by_id.get(beat)
        if visit is None or not visit.again:
            return []
        found = [Violation(LINE_TWICE, f"day {day}: {line} shown by {beat} and again, after {self.asked[line]}")
                 for line in visit.request[:2] if line in ids and line in self.asked]
        if visit.request[0] in self.asked and not set(visit.again) & set(ids):
            found.append(Violation(LINE_TWICE, f"day {day}: {beat} came back without its return line {' or '.join(visit.again)}"))
        self.asked.update({line: beat for line in visit.request[:2] if line in ids})
        return found

    def record(self, after: State, world: World) -> list[Violation]:
        """Note what `after` puts at the counter; a line already shown today by another showing, and a first meeting
        that does not open on its arrival, are violations."""
        beat = counter(after, world)
        key = None if beat is None else (after.day, after.slot, beat)
        if key == self.now:
            return []
        self.now = key
        if after.day != self.day:
            self.day, self.shown = after.day, {}
        if beat is None:
            return []
        ids, repeatable = lines_of(world, beat, after)
        found = [Violation(LINE_TWICE, f"day {after.day}: {line} shown by {beat} and by {self.shown[line]}")
                 for line in ids if line in self.shown and not repeatable]
        arrival = arriving(after, world.content, cast_of(world, beat), own_lines(world, beat, after))
        found += [Violation(LINE_TWICE, f"day {after.day}: arrival {line} shown by {beat} and again, after {self.arrived[line]}")
                  for line in arrival if line in self.arrived and line not in self.shown]
        self.shown.update({line: beat for line in ids})
        self.arrived.update({line: beat for line in arrival})
        return [*found, *self.returns(beat, ids, world, after.day), *arrivals(after, world, beat, ids),
                *herald_unmet(after, world, beat), *unfilled(after, world, beat, ids)]
