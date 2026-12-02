"""Content entries as frozen values (Type Object: a villager, ingredient, line, visit or scene is data, never a class).
Every field behaviour keys on is explicit; `name` and line text are display words only."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from ..day import Slot
from .model_when import When


@dataclass(frozen=True)
class Villager:
    """`role` is `"patron"` (keeps trust in the shopkeeper) or `"regular"`; `portrait` a cut face's sprite id or None."""
    id: str
    name: str
    role: str
    """`"patron"` (keeps trust in the shopkeeper), `"regular"`, or `"keeper"` (Ebba, whose page is open from the start)."""
    portrait: str | None
    """A sprite id among the cut faces, or None when no owned face fits yet."""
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
    promised: tuple[str, ...] = ()
    """What is said when the work is promised (at the serve that makes it owed), in order; empty for nothing."""
    works: str | None = None
    """The ring this outcome owes a threading of, worked at night (`back_room/night.py`), or None. At most one of
    `hands_over`, `works`, `releases`, `calls` and `forgets` is set."""
    releases: str | None = None
    """The unthreading case this outcome owes a releasing of, done at night (`back_room/release.py`), or None."""
    calls: str | None = None
    """The calling case this outcome owes a calling back of, sealed at night (`back_room/call.py`), or None."""
    forgets: str | None = None
    """The forgetting case this outcome owes, burnt at the hearth at night (`back_room/forgetting.py`), or None."""
    stays_until: int | None = None
    """The last day a lapsed commission for this reply's `calls` can still be called back, from the night listing, as
    the guided First (`back_room/call.py`); None: a lapse ends it. Set only beside `calls`."""
    asker: str | None = None
    """Who asked outright for the keeping `works` promises (story bible, "Never asked, never owed"): a villager id, or
    `"shop"` when the shopkeeper asked for it themself. Set exactly when `works` is."""
    lets_go: str | None = None
    """A ring the visit's villager lets go of as the visit concludes (story bible, "It holds only while someone can't
    let go"), or None. Beside `hands_over` it happens at the hand-over, which concludes the visit; beside `forgets` as
    the burn concludes it, the keeping's last holder forgetting what holds it; never beside other night work."""
    credits: str | None = None
    """The patron whose trust this reply's work moves when it concludes, in place of the visit's villager (Gran's
    releasing is Bryony's real problem met), or None. A promise broken still falls on the visit's villager."""
    trust: int | None = None
    """The trust this reply earns when it concludes, in place of what `meets` is worth (`standing/patrons.py`, `worth`),
    or None. Set only beside `"real_problem"`: a real problem met that matters more to the patron than another."""
    pays: tuple[tuple[str, int], ...] = ()
    """What the villager pays as the visit concludes with this reply, as (ingredient id, count) pairs put in stock: a
    patron's rarity (story bible, "Where your stock comes from"). Empty: nothing."""
    terms: tuple["Term", ...] = ()
    """What the shopkeeper may ask in return for the night work this reply promises, offered as it is promised
    (`counter/terms.py`); empty: no terms. Checked content gives a non-empty one exactly one `"nothing"` term."""

    @property
    def at_night(self) -> bool:
        """This outcome owes work done in the back room at night: a threading, a releasing, a calling back or a
        forgetting."""
        return self.works is not None or self.releases is not None or self.calls is not None or self.forgets is not None

    @property
    def owes_work(self) -> bool:
        """This outcome leaves the visit owed: a remedy to hand over, or night work."""
        return self.hands_over is not None or self.at_night


@dataclass(frozen=True)
class Term:
    """One thing the shopkeeper may ask a patron for night work: `kind` is `"rarity"` (`brings` goes into stock),
    `"secret"` (the grimoire entry whose `learned` is `{"paid": id}` is written) or `"nothing"`, paid when the work
    concludes. `name` is what the choice says (display text); `line` is the patron's answer."""
    id: str
    kind: str
    name: str
    line: str
    brings: tuple[tuple[str, int], ...] = ()
    """A rarity's (ingredient id, count) pairs; empty for any other kind."""
    trust: tuple[str, ...] = ()
    """The bands of the paying patron's trust it is offered in (`standing/patrons.py`); empty for every band."""


@dataclass(frozen=True)
class Pick:
    """One choice an ask visit offers before the asking is finished: `outcome` keys its `on_outcome` reply, `lines` are
    said when it is chosen, and `name` is what the choice says (display text)."""
    outcome: str
    name: str
    lines: tuple[str, ...]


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
    """The visit comes only while this holds; None: always."""
    unannounced: bool = False
    """The calendar never lists the visit's villager as expected (`supply/schedule.py`), so it comes as a scene does and
    its `when` may wait on whatever a scene's may (Bryony asking at the May fair to be kept at seventeen). Ask visits
    only."""
    leaves: Mapping[str, str] = MappingProxyType({})
    """The line showing the visitor go, by how the visit ended (a `LEAVE_KINDS` key), said after the last word of that
    ending while they are in the shop (`api/counter_views.py`, `said_lines`). A way of ending with no key shows no exit:
    a scene of the same villager that follows carries it (`Scene.leaves`)."""
    second_chance_of: str | None = None
    """The ask visit this one offers again: while that one stands unmet or left, its standing reads as this one's once this
    has one (`passing/stood.py`), so what waits on the first visit's result also holds for this one's. Ask visits only."""
    fixed_by_date: bool = False
    """The fiction fixes the visit to its day, so no later visit can make up for missing it: the simulator's route floor
    never counts it as a beat whose miss closes an ending or a way (`sim/branches/floor.py`)."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "on_outcome", MappingProxyType(dict(self.on_outcome)))

    @property
    def is_offer(self) -> bool:
        """It offers work the player may turn down: a diagnosis visit with a due day, or an ask visit."""
        return self.kind == "ask" or (self.kind == "diagnosis" and self.due_in_days is not None)

    @property
    def lines(self) -> tuple[str, ...]:
        """Every line id the visit can say: opening, request, each pick's lines, then each reply's line, promised line
        and terms' lines in data order."""
        replies = (x for r in self.on_outcome.values() for x in (r.line, *r.promised, *(t.line for t in r.terms)))
        return (*self.opening, *self.request, *(x for p in self.picks for x in p.lines), *replies, *self.leaves.values())


@dataclass(frozen=True)
class Ring:
    """A keeping in place, drawn as a ring of charms on a back-room peg. `threading` is the ring threading case that
    ties or renews it; it falls due each year on `due`, a (month, day). `name` is display text. A `calling_back` ring
    is held by the water (story bible, Magic rules, "The worker pays"): it has no `due` and no `threading`, and never
    slackens, lapses or offers a renewal. Every other ring has both (`content.check_rings`)."""
    id: str
    name: str
    villager: str
    """The patron whose keeping it is. Who asked for it outright, once that happens in play, is `State.asked`."""
    threading: str | None
    due: tuple[int, int] | None
    holders: tuple[str, ...]
    """Villager ids of everyone who can't let go of the kept thing when the ring is hung; never empty."""
    source: str
    calling_back: bool = False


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


SCENE_STEPS = ("forget_ebba", "write_labels", "keep_blank_label", "keep_named_label")
"""What a scene may write on the save as it is seen (`endings/after.py`, `scene_step`)."""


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
    lets_go: str | None = None
    """A ring every holder in the cast lets go of as the scene is seen (story bible, "It holds only while someone can't
    let go"), or None."""
    shows_list: bool = False
    """The page shows Ebba's list beside the scene's lines, as her notes show it (the marsh ending's last scene)."""
    step: str | None = None
    """What seeing the scene writes on the save beyond its result, one of `SCENE_STEPS`; only a scene keyed on an ending
    has one."""
    leaves: str | None = None
    """The line showing the cast go, said as the scene leaves the counter; None when nobody leaves (a scene with no
    cast, or one whose villager stays on into the next beat)."""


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
class Riding:
    """A scene that rides along on played mornings (docs/decisions.md, "A regular's sign rides along when its condition
    first holds"): its own `when` says when it comes. With `villager` set it rides only on a played day that has a visit
    or scene of that villager's."""
    scene: str
    villager: str | None = None


@dataclass(frozen=True)
class Days:
    played: tuple[PlayedDay, ...]
    unplaced: tuple[Unplaced, ...]
    riding: tuple[Riding, ...] = ()
