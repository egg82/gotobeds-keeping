"""Content entries as frozen values (Type Object: a villager, ingredient, line, visit or scene is data, never a class).
Every field behaviour keys on is explicit; `name` and line text are display words only."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..day import Slot
from .book import EMPTY_BOOK, Book


@dataclass(frozen=True)
class Villager:
    """`role` is `"patron"` (keeps trust in the shopkeeper) or `"regular"`; `portrait` a cut face's sprite id or None."""
    id: str
    name: str
    role: str
    """`"patron"` (keeps trust in the shopkeeper) or `"regular"`."""
    portrait: str | None
    """A sprite id among the cut faces, or None when no owned face fits yet."""
    source: str


@dataclass(frozen=True)
class Supply:
    """One way an ingredient reaches the shop. `kind` is `"herb_bed"`, `"event"` (`ref` is a calendar event id),
    `"trade"` or `"forage"` (`ref` is a villager id)."""
    kind: str
    ref: str | None


@dataclass(frozen=True)
class Ingredient:
    """`kept`: under a keeping, so it cannot come inside and front-counter work does nothing to it. `on_hand`: how many
    the shop holds on day one. `icon`: a cut icon's sprite id or None."""
    id: str
    name: str
    supplies: tuple[Supply, ...]
    kept: bool
    """Under a keeping: it cannot come inside, and front-counter work does nothing to it."""
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str


@dataclass(frozen=True)
class CounterRemedy:
    """Something the front counter makes and hands over, as a trade's price or a diagnosis remedy's hand-over."""
    id: str
    name: str
    on_hand: int
    """How many the shop holds on day one."""
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""
    source: str
    label: str | None = None
    """Ebba's label for it: what it treats and for whom, shown wherever the remedy is offered; None when she left none."""


@dataclass(frozen=True)
class Recipe:
    """A known remedy the front counter makes: `inputs` (ingredient id, count) pairs in data order, taken from stock,
    for `hours` of the slot, giving one `makes` counter remedy. `unchanged` is the shop's line when an input is kept
    (and nothing is made), or None. Makeable from `known_day`'s `known_slot` onward."""
    id: str
    inputs: tuple[tuple[str, int], ...]
    hours: int
    makes: str
    unchanged: str | None
    known_day: int
    known_slot: Slot
    source: str


@dataclass(frozen=True)
class Sourcing:
    """An afternoon's way of bringing stock in without leaving the shop: on a day its `supply` comes (the herb bed any
    day, a calendar event on the days it holds) it takes `hours`, one of the first `wants` counter remedy the shop holds
    (nothing when `wants` is empty), and puts each `brings` (ingredient id, count) in stock. `name` is display text."""
    id: str
    name: str
    supply: Supply
    hours: int
    brings: tuple[tuple[str, int], ...]
    wants: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class Piece:
    """A diagnosis piece a phrase points at: `kind` is `"feature"`, `"condition"` or `"remedy"`."""
    kind: str
    id: str


@dataclass(frozen=True)
class Span:
    text: str
    points_at: tuple[Piece, ...]
    cue: str | None
    """A portrait beat shown as this span is read (`"yawn"`), or None."""
    you: str | None = None
    """How this span refers to the player (`"address"`, `"subject"`, `"object"` or `"possessive"`), or None for plain
    text; `text` is what it says until the player has a name and gender to say instead (`standing/you.py`)."""


@dataclass(frozen=True)
class Line:
    """`speaker` is a villager id or `"shop"`. `spans` is the text in order (a plain line is one span pointing at
    nothing); `text` joins the spans, and `linked` is true when any span has `points_at`."""
    id: str
    speaker: str
    """A villager id, or `"shop"` for the shop's own voice."""
    mood: str
    spans: tuple[Span, ...]
    """The text in order; a plain line is one span pointing at nothing."""
    source: str

    @property
    def text(self) -> str:
        return "".join(s.text for s in self.spans)

    @property
    def linked(self) -> bool:
        return any(s.points_at for s in self.spans)


@dataclass(frozen=True)
class Reply:
    """What serving a diagnosis remedy with this `outcome` id means: `meets` is `"real_problem"`, `"request"` or
    `"neither"`; `line` is what the villager says."""
    meets: str
    line: str
    hands_over: str | None = None
    """The counter remedy this diagnosis owes, handed over later from stock, or None when the serve concludes it."""
    promised: str | None = None
    """What the villager says when the work is promised (at the serve that makes it owed), or None."""
    works: str | None = None
    """The ring this outcome owes a threading of, worked at night (`back_room/night.py`), or None. At most one of
    `hands_over` and `works` is set."""
    off_book: bool = False
    """The remedy this reply concludes with is not in Ebba's book: the first one the player sells earns them their
    own name (`standing/you.py`)."""
    asker: str | None = None
    """Who asked outright for the keeping `works` promises (story bible, "Never asked, never owed"): a villager id, or
    `"shop"` when the shopkeeper asked for it themself. Set exactly when `works` is."""
    lets_go: str | None = None
    """A ring the visit's villager lets go of as the visit concludes (story bible, "It holds only while someone can't
    let go"), or None. Never set beside `works` or `hands_over`."""


@dataclass(frozen=True)
class Pick:
    """One choice an ask visit offers before the asking is finished: `outcome` keys its `on_outcome` reply, `lines` are
    said when it is chosen, and `name` is what the choice says (display text)."""
    outcome: str
    name: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class When:
    """A beat comes only while beat `beat` stands in one of `states`: `"open"` (on the ledger, undiagnosed), `"owed"`
    (on the ledger, owed work), `"unmet"` (neither on the ledger nor concluded), or the last result it recorded (an
    outcome id, `"traded"`, `"left"`, `"seen"`, `"none"`)."""
    beat: str
    states: tuple[str, ...]


@dataclass(frozen=True)
class TrustWhen:
    """A scene comes only while patron `patron`'s trust stands in one of `bands` (`standing/patrons.py`, `BANDS`)."""
    patron: str
    bands: tuple[str, ...]


@dataclass(frozen=True)
class Visit:
    """Someone at the counter. Kind `"diagnosis"` uses `case`, `request`, `on_outcome`, `guided`, `due_in_days`; kind
    `"trade"` uses `offers` and `wants`; kind `"ask"` uses `picks`, `on_outcome` and `due_in_days`. Fields of the other
    kinds are empty."""
    id: str
    villager: str
    kind: str
    opening: tuple[str, ...]
    case: str | None
    request: tuple[str, ...]
    on_outcome: Mapping[str, Reply]
    """Keyed by the `outcome` id of a case remedy."""
    guided: bool
    due_in_days: int | None
    offers: tuple[str, ...]
    wants: tuple[str, ...]
    """Counter remedy ids the villager takes for what they offer."""
    source: str
    hangs: tuple[str, ...] = ()
    """Ring ids the villager brings: each goes on the back-room wall once the visit leaves the counter."""
    picks: tuple[Pick, ...] = ()
    """An ask visit's choices, offered after its opening, in data order."""
    when: When | None = None
    """A diagnosis or ask visit comes only while this holds; None: always. A trade visit never has one."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "on_outcome", MappingProxyType(dict(self.on_outcome)))

    @property
    def lines(self) -> tuple[str, ...]:
        """Every line id the visit can say: opening, request, each pick's lines, then each reply's line and promised line
        in data order."""
        replies = (x for r in self.on_outcome.values() for x in (r.line, r.promised) if x is not None)
        return (*self.opening, *self.request, *(x for p in self.picks for x in p.lines), *replies)


@dataclass(frozen=True)
class Ring:
    """A keeping in place, drawn as a ring of charms on a back-room peg. `threading` is the ring threading case that
    ties or renews it; it falls due each year on `due`, a (month, day). `name` is display text."""
    id: str
    name: str
    villager: str
    """The patron whose keeping it is. Who asked for it outright, once that happens in play, is `State.asked`."""
    threading: str
    due: tuple[int, int]
    holders: tuple[str, ...]
    """Villager ids of everyone who can't let go of the kept thing when the ring is hung; never empty."""
    source: str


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
    offers_wait: str | None = None
    """A calendar event or feast id: the scene offers waiting for it, when the rules allow that wait now."""
    trust: TrustWhen | None = None
    """The scene comes only while this holds too; None: always. Only a scene has one: trust moves after the calendar
    has shown a day's visitors, so a visit gated on it could make the calendar wrong."""


@dataclass(frozen=True)
class PlayedDay:
    """`beats` maps every slot, each present, to its visit and scene ids in order (read-only). `ends_arc`: the day
    closes an arc, so the skip after it ends on its `skip_line`."""
    day: int
    beats: Mapping[Slot, tuple[str, ...]]
    """Visit and scene ids in each slot, in order; every slot is present."""
    ends_arc: bool
    """The day closes an arc: the days skipped after it end on its `skip_line` (docs/decisions.md, "Every played day is
    worth playing")."""
    source: str
    skip_line: str | None = None
    """The line id, in the shop's voice, that the days skipped after this day end on; checked content gives one exactly
    when `ends_arc` is true."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "beats", MappingProxyType(dict(self.beats)))


@dataclass(frozen=True)
class Unplaced:
    """A beat the story places in a week but on no day yet."""
    beat: str
    week: int
    source: str


@dataclass(frozen=True)
class Days:
    played: tuple[PlayedDay, ...]
    unplaced: tuple[Unplaced, ...]


@dataclass(frozen=True)
class Content:
    villagers: tuple[Villager, ...]
    ingredients: tuple[Ingredient, ...]
    remedies: tuple[CounterRemedy, ...]
    lines: tuple[Line, ...]
    visits: tuple[Visit, ...]
    scenes: tuple[Scene, ...]
    days: Days
    recipes: tuple[Recipe, ...] = ()
    rings: tuple[Ring, ...] = ()
    rumours: tuple[Rumour, ...] = ()
    book: Book = EMPTY_BOOK
    sourcing: tuple[Sourcing, ...] = ()
