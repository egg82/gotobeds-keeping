"""Where a beat stands, for a scene's or visit's `when` (`content.When`): keyed on the ledger and the recorded results,
never on text; for a `when` on `trust`, on the patron's trust band; for one on `asked`, on whether that villager has
asked for a keeping (`standing/patrons.py`); for one on `hold`, on a band of the marsh's hold (`marsh/hold.py`); for one on `terms`, on the kind of the last
terms that patron was paid on, or with `job`, that visit was paid on (`counter/terms.py`); for one on `ending`, on the ending reached and its colouring, and for one on `door`, on the patron at that ending's door
(`endings/pick.py`), for one on `fiction`, on the colouring of the ending reached when it carries that fiction, and
for one on `way`, on how far that patron's way has come (`standing/pages.py`), for one on `ring`, on where that ring
stands (`back_room/wall.py`), for one on `heavier`, on which of a pair of costs was paid more often
(`endings/colour.py`), for one on `returned`, on whether a return scene was shown this day, for one on `slept`, on whether this day's morning, or any morning so far, is slept through, for one on `made`, on whether any recipe, or the one named, has been made, for one on `clue`, on whether a shelf's clue has been seen, for one on `said`, on whether that once-limited line was shown (`counter/said.py`), and for one on `fate`, on which list entries meeting that patron's fate are written (`endings/fixed.py`), and for one on
`first_case`, on how that villager's first pool case of this season went (`standing/first_case.py`), and for one on
`pool`, on that villager's ordinary visit let down and echoed today (`counter/lapsing/pool_echo.py`),
for one on `lapsed`, on which promise of those visits lapsed (`standing/lapsed.py`), for one on `record`, on the
counter's record or its cause (`standing/record.py`), and for one on `rival_trade`, on whether another trade took what
that trade wants (`standing/rival_trade.py`). A
`when` of several conditions holds while every one does."""

from ..back_room.wall import ring_state
from ..content import When, read_when
from ..counter.lapsing.pool_echo import pool_state
from ..counter.said import was_said
from ..standing.first_case import first_case
from ..standing.lapsed import lapse_holds
from ..standing.record import record_state
from ..standing.rival_trade import rival_trade
from ..counter.clue import seen as clue_seen
from ..counter.terms import job_kind, last_kind
from ..endings.colour import heavier
from ..endings.fixed import fate_holds
from ..endings.pick import door_state, ending_state, fiction_state
from ..marsh.hold import hold_band
from ..standing.pages import way_state
from ..standing.costs import at_edge
from ..standing.years_line import reading as years_reading
from ..standing.patrons import asking, band
from ..state import State
from ..world import World
from .stood import standing as standing, stands


def holds(state: State, world: World, when: When | None) -> bool:
    """`when` holds now; None always does."""
    if when is None:
        return True
    for c in when.conditions:
        if not (fate_holds(state, world, c.fate, c.states) if c.fate is not None
                else lapse_holds(state, world, c.lapsed, c.states) if c.lapsed is not None
                else _at(state, world, c) in c.states):
            return False
    return True


RETURNED_STATES = ("shown", "none")
"""Where a `when` on `returned` stands: a return scene was shown this day (`State.returned`), or none was."""
SLEPT_STATES = ("slept", "awake")
"""Where a `when` on `slept` stands: this day's morning is slept through (`State.slept`), or is not."""
CLUE_STATES = ("seen", "unseen")
"""Where a `when` on `clue` stands: that shelf's clue is on `State.clues`, or is not (`counter/clue.py`)."""


MADE_STATES = ("made", "unmade")
"""Where a `when` on `made` stands: some recipe, or the one named, has been made (`State.made`), or not."""


SAID_STATES = ("said", "unsaid")
"""Where a `when` on `said` stands: that news line has come to the counter (`State.said`), or has not."""


CALENDAR_STATES = ("in", "out")
"""Where a `when` on `calendar` stands: today falls inside its window around that feast or event, or outside it."""


def _at(state: State, world: World, c: When) -> str:
    """Where condition `c` stands. A condition on a beat, most of them, is read first: it sets no other kind
    (`content/kinds/when_data.py` refuses a condition naming two)."""
    if c.beat is not None:
        return stands(state, world, c.beat)
    if c.season is not None:
        return world.calendar.facts(state.day).season or "none"
    if c.weather is not None:
        return world.calendar.facts(state.day).weather or "none"
    if c.calendar is not None and c.within is not None:
        return "in" if world.calendar.within(state.day, c.calendar, *c.within) else "out"
    if c.first_case is not None:
        return first_case(state, world, c.first_case)
    if c.pool is not None:
        return pool_state(state, world, c.pool, c.ailment)
    if c.said is not None:
        return "said" if was_said(state, c.said) else "unsaid"
    if c.years == "left":
        return "edge" if at_edge(state, world) else "room"
    if c.years is not None:
        return years_reading(state, world)
    if c.record is not None:
        return record_state(state, world, c.record)
    if c.rival_trade is not None:
        return rival_trade(state, world, c.rival_trade)
    if c.made is not None:
        return "made" if (state.made if c.made == "any" else dict(state.made).get(c.made)) else "unmade"
    if c.slept is not None:
        return "slept" if (state.day in state.slept if c.slept == "today" else state.slept) else "awake"
    if c.clue is not None:
        return "seen" if clue_seen(state, c.clue) else "unseen"
    if c.returned is not None:
        return "shown" if state.returned is not None and state.returned[0] == state.day else "none"
    if c.ending is not None:
        return ending_state(state, world, c.ending)
    if c.door is not None:
        return door_state(state, world, c.door)
    if c.fiction is not None:
        return fiction_state(state, world, c.fiction)
    if c.way is not None:
        return way_state(state, world, c.way)
    if c.ring is not None:
        return ring_state(state, c.ring)
    if c.heavier is not None:
        return heavier(state, (c.heavier[0], c.heavier[1]))
    if c.hold is not None:
        return hold_band(state, world, c.hold)
    if c.trust is not None:
        return band(state, c.trust)
    if c.terms is not None:
        return job_kind(state, world, c.job) if c.job is not None else last_kind(state, world, c.terms)
    return asking(state, c.asked) if c.asked is not None else stands(state, world, c.beat or "")


def when_of(world: World, beat: str) -> When | None:
    """The `when` of the visit or scene `beat`, or None."""
    entry = world.content.visit_by_id.get(beat) or world.content.scene_by_id.get(beat)
    return None if entry is None else entry.when


def read_of(world: World, beat: str) -> When | None:
    """`read_when` of the visit or scene `beat`, or None."""
    entry = world.content.visit_by_id.get(beat) or world.content.scene_by_id.get(beat)
    return None if entry is None else read_when(world.content, entry)


def comes(state: State, world: World, beat: str) -> bool:
    """`beat` comes to the counter now: it has no `when`, or its `when` holds, and no earlier member of its variant
    group's `when` holds (`Scene.variants`). A return scene (`counter/aside.py`) comes only while a remedy is set aside
    for its visit."""
    visit = world.content.returning.get(beat)
    if visit is not None:
        return any(o.visit == visit and o.set_aside for o in state.ledger)
    earlier = world.content.earlier.get(beat, ())
    return holds(state, world, when_of(world, beat)) and not any(holds(state, world, when_of(world, e)) for e in earlier)
