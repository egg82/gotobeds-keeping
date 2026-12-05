"""The earliest place a remedy owed at the counter can reach its villager, for `reach.py`'s trust bound: served at the
counter with it in stock, at once; otherwise once one is set aside, as the next beat of theirs goes or at their call-back
(docs/decisions/counter.md, "A promised remedy is set aside, and collected")."""

from ..counter.aside import next_front_room
from ..counter.order import slot_beats
from ..day import ORDER
from ..content import Visit
from ..standing.patrons import worth
from ..state import Open, State
from ..world import World

Pos = tuple[int, int, int]


def _theirs(world: World, beat: str, villager: str) -> bool:
    visit, scene = world.content.visit_by_id.get(beat), world.content.scene_by_id.get(beat)
    return visit.villager == villager if visit is not None else scene is not None and villager in scene.cast


def handed_from(state: State, world: World, villager: str, at: Pos) -> Pos:
    """The earliest place a remedy set aside for `villager` no earlier than `at` is handed over: just after the first beat
    of theirs from `at` on in that slot, else the start of the next front-room slot (their call-back)."""
    day, i, k = at
    beats = slot_beats(state, world, day, ORDER[i])
    mine = next((j for j in range(k, len(beats)) if _theirs(world, beats[j], villager)), None)
    if mine is not None:
        return day, i, mine + 1
    back_day, back_slot = next_front_room(state, day, ORDER[i])
    return back_day, ORDER.index(back_slot), 0


def owed_handed(state: State, world: World, entry: Open, at: Pos) -> Pos:
    """The earliest place the owed `entry`, settling no earlier than `at`, is handed its remedy: `at` itself while its
    return scene is still to come in this slot, else as `handed_from` says."""
    visit = world.content.visit_by_id[entry.visit]
    if entry.set_aside and visit.returns in state.next_up and at[:2] == (state.day, ORDER.index(state.slot)):
        return at
    return handed_from(state, world, visit.villager, at)


def gain_by(state: State, world: World, visit: Visit, patron: str, settle: Pos, at_counter: bool, before: Pos) -> int:
    """The most `visit`, settling at `settle` (served at the counter when `at_counter`), can add to `patron`'s trust before
    `before`: a reply that hands over a remedy adds only once it can be handed over; one owed already, only its own."""
    entry = next((o for o in state.ledger if o.visit == visit.id), None)
    if entry is not None and entry.owes is not None:
        reply = visit.on_outcome[entry.outcome or ""]
        mine = (reply.credits or visit.villager) == patron
        return worth(reply) if mine and owed_handed(state, world, entry, settle) <= before else 0
    replies = [r for r in visit.on_outcome.values() if (r.credits or visit.villager) == patron]
    late = any(r.hands_over is not None for r in replies) and not at_counter
    lands = handed_from(state, world, visit.villager, settle) if late else settle
    return max((worth(r) for r in replies if r.hands_over is None or lands <= before), default=0)
