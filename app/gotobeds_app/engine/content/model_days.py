"""The played days, the scenes they place, the rumours about days ahead and a visit's village news candidates, as frozen
values (`model.py` holds the other content entries)."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..day import Slot
from .model_when import When


@dataclass(frozen=True)
class Rumour:
    """Something customers say about a day ahead: shown on that day only while it lies beyond the certain days, and
    never as a promise (it may not come true)."""
    id: str
    day: int
    """The game day it is about."""
    line: str
    """The line it is told in; any villager may speak it."""
    icon: str | None
    """A sprite id among the cut icons, or None."""
    source: str


SCENE_STEPS = ("forget_ebba", "write_labels", "keep_blank_label", "keep_named_label",
               "keep_label")
"""What a scene may write on the save as it is seen (`endings/after.py`, `scene_step`)."""


@dataclass(frozen=True)
class Want:
    """Something the shop wants that a calendar event will bring or, with no event, that the shop already has the means
    for: the recipe it is wanted for, the event, and its lines in the shop's voice. It stands from the scene seen until the
    recipe is made or it is turned down."""
    recipe: str
    event: str | None
    """The calendar event whose goods it waits on; None when it waits on no arrival, only on the shop holding the inputs."""
    line: str
    """What its wall note says while the event's goods are still to come."""
    come: str
    """What the note says once they have come."""
    now: str
    """What the note says under `come` while the recipe can be made now."""
    later: str
    """What the note says under `come` while the recipe is known but the slot is one where `Make` is refused by slot."""
    short: str
    """What the note says under `come` while only the slot's hours refuse the make (`not_enough_hours`)."""
    let_go: str
    """What the end-of-slot sheet says when ending the slot with it open walks past it, so it holds no slot again."""
    decline: str | None
    """The label of the note's button that turns it down: what the player gives up, not a line in the shop's voice. None
    when `who` names the person it lets go without it."""
    who: str | None
    """The first name of the person the note's button lets go without it; the client words that button, as it does an owed
    visitor's. None when `decline` labels it."""


@dataclass(frozen=True)
class Scene:
    """A story moment away from the counter, or one no customer brings."""
    id: str
    cast: tuple[str, ...]
    """The villager ids in the scene."""
    lines: tuple[str, ...]
    source: str
    when: When | None = None
    """The scene comes only while this holds; None: always."""
    guides_make: str | None = None
    """A recipe id: while the scene is at the counter and the recipe can be made, the page guides making it (its First)."""
    lets_go: str | None = None
    """A ring every holder in the cast lets go of as the scene is seen (story bible, "It holds only while someone can't
    let go"), or None."""
    shows_list: bool = False
    """The page shows Ebba's list beside the scene's lines, as her notes show it (the marsh ending's last scene)."""
    step: str | None = None
    """What seeing the scene writes on the save beyond its result, one of `SCENE_STEPS`; only a scene keyed on an ending
    has one."""
    label: str | None = None
    """The words on the label a `keep_label` step keeps (given with that step and no other)."""
    leaves: str | None = None
    """The line showing the cast go, said as the scene leaves the counter; None when nobody leaves (a scene with no
    cast, or one whose villager stays on into the next beat)."""
    repeatable: bool = False
    """The scene may come to the counter more than once in a day; any other plays its lines once a day."""
    wants: Want | None = None
    """What seeing the scene puts on the ledger as a want (`counter/wants.py`); None for nothing."""
    aftermath: str | None = None
    """A line in the shop's voice that a slot which played the scene closes on, in place of a vignette
    (`counter/idle.py`, `aftermath`); None for the vignette."""
    heavy: bool = False
    """The scene is a heavy beat: its slot closes on its `aftermath`, else a warm line, and the next slot of the day on a
    warm line (`counter/idle.py`)."""
    echo: bool = False
    """The scene echoes how an earlier visit ended; a played day that places only echoes is an anchor day."""
    variants: tuple[str, ...] = ()
    """The scenes that come in this one's place, in order: each member of the group comes only while its own `when`
    holds and no earlier member's does, this base last (`passing/beat_state.py`, `comes`)."""
    collects: str | None = None
    """A counter remedy id its cast comes for: seen with one held, it is handed over through the hand-over's own function
    (`standing/handing.py`), one taken from stock and the scene's result `"handed"`; None for none."""
    stops_by: bool = False
    """The scene is a call its cast makes at the shop with nothing to trade or ask: the calendar lists them as it lists a
    visitor (`supply/schedule.py`), so its `when` is held to a visit's, and a forager among them can be asked for what
    they bring (`supply/source.py`)."""
    outside: bool = False
    """The cast stay outside the shop for the whole scene, at its step or a door: the page still draws their portrait, and the
    content check on kept people (`tests/content_contract/checks/kept/`) reads this and no word of text."""


@dataclass(frozen=True)
class PlayedDay:
    """`beats` maps every slot, each present, to its visit and scene ids in order (read-only). `ends_arc`: the day
    closes an arc, so the skip after it ends on its `skip_line`."""
    day: int
    beats: Mapping[Slot, tuple[str, ...]]
    """Visit and scene ids in each slot, in order; every slot is present."""
    ends_arc: bool
    """The day closes an arc: the days skipped after it end on its `skip_line` (docs/decisions/days.md, "Every played
    day is worth playing")."""
    source: str
    skip_line: str | None = None
    """The line id, in the shop's voice, that the days skipped after this day end on; checked content gives one exactly
    when `ends_arc` is true."""
    customers: Mapping[Slot, int] = MappingProxyType({})
    """How many of the front room's ordinary customers come in each front-room slot, after the slot's placed beats (a
    slot not listed has none); who they are is Chance's (`counter/customers.py`)."""
    customers_ask: str | None = None
    """`"wrong"`: the day's customers are drawn only from pool visits whose ask is wrong, ones with a reply that meets
    only the request (`counter/customers.py`, `asks_wrong`); None: from the whole pool."""

    quiet: bool = False
    """The day's own scene wants the morning to itself: no riding scene of any kind comes on it (docs/decisions/days.md,
    "A quiet day is one whose own scene wants the morning to itself")."""
    echo_pair: bool = False
    """The day carries an echo pair placed for the week cap (docs/decisions/days.md, "Every played day is worth
    playing"). The simulator holds its week to showing a mark."""
    event_hold: bool = True
    """A calendar event's sourcing accepted today holds the afternoon even with nothing open (`supply/source.py`,
    `stops`); false on a day whose own trade stands in for it (docs/decisions/trade.md, "The cart holds its afternoon")."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "beats", MappingProxyType(dict(self.beats)))
        object.__setattr__(self, "customers", MappingProxyType(dict(self.customers)))


@dataclass(frozen=True)
class Unplaced:
    """A beat the story places in a week but on no day yet."""
    beat: str
    week: int
    source: str


@dataclass(frozen=True)
class Riding:
    """A scene that rides along on played mornings (docs/decisions/marsh.md, "A regular's sign rides along when its
    condition first holds"): its own `when` says when it comes. With `villager` set it rides only on a played day that
    has a visit or scene of that villager's."""
    scene: str
    villager: str | None = None


@dataclass(frozen=True)
class Days:
    played: tuple[PlayedDay, ...]
    unplaced: tuple[Unplaced, ...]
    riding: tuple[Riding, ...] = ()


@dataclass(frozen=True)
class News:
    """One candidate for a diagnosis visit's village news: the line, said when `when` holds (None: always). A villager's
    own candidate also carries its `tag` (`NEWS_TAGS`): what the line is for, which the season check counts."""
    line: str
    when: When | None = None
    tag: str | None = None
