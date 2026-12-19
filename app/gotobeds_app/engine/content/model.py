"""Content entries as frozen values (Type Object: a villager, ingredient, line, visit or scene is data, never a class).
Every field behaviour keys on is explicit; `name` and line text are display words only."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .model_days import News
from .model_when import When
from .model_stock import Term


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
    arrival: tuple[str, ...] = ()
    """The line ids read before the first beat that brings them to the counter: they come in and greet the shopkeeper
    (`standing/met.py`, `arriving`). Empty for the keeper."""
    news: tuple["News", ...] = ()
    """News candidates for every one of this villager's diagnosis visits, checked before the visit's own list: each has a
    `when` and is said once a save, like a visit's own (`counter/news.py`)."""
    called: str | None = None
    """What the narration calls them where a name fills a span, when that is not the first word of `name`
    (`called_name`)."""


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
    fills: str | None = None
    """What fills this span where the line is said, one of `FILLS`: the name the visitor is called (`"visitor"`, `called_name`) or the day
    their commission falls due (`"due"`), from the same calendar function the ledger shows it by; or, in a days-passed
    fragment (`kinds/days_passed.py`), the count in words (`"count"`), a weekday (`"weekday"`, `"first"`,
    `"last"`), a feast's name (`"feast"`) or the day a one-day chalk fragment is on (`"when"`); or, in a news line, the name of what was given at the speaker's first case
    of the season (`"given"`, `standing/first_case.py`); or, in a line saying a name written on Ebba's list, that patron's full name (`"name"`, `standing/blank_list.py`); or, in a line a stage's `found` adds, the rare ingredient the visit names, by its `said` (`"item"`, `marsh/written.py`), and the one the stage's previous showing recorded (`"item_before"`); or, in a cart lot's bought line, what paid and the good (`"pays"`, `"good"`, `kinds/lots.py`); or, in a pool visit's promise line and call-back scene, the name of the remedy the commission owes (`"remedy"`); or, in a cart line on a squeeze, another promise's villager's called name (`"who"`, and a second's, `"other"`, `api/views/wall/squeeze.py`); or, in the note's line for today's cart, the slot it comes in (`"slot"`, `api/views/wall/carts.py`); `text` stands in where there is nothing to fill it from."""


@dataclass(frozen=True)
class Line:
    """`speaker` is a villager id or `"shop"`. `spans` is the text in order (a plain line is one span pointing at
    nothing); `text` joins the spans, and `linked` is true when any span has `points_at`."""
    id: str
    speaker: str
    """A villager id, or `"shop"` for the shop's own voice."""
    mood: str
    spans: tuple[Span, ...]
    source: str
    backdrop: str | None = None
    """The picture a scene's page draws behind this line, one of `BACKDROPS`; None leaves the page's own."""
    figures: tuple[int, ...] = ()
    """The posts a still figure stands at in the picture, one entry per figure (0 is the back step); only posts the
    backdrop shows (`SHOWN_POSTS`)."""
    light: str | None = None
    """The light the picture is drawn in, one of `LIGHTS`; None draws it in the slot's own hour."""
    hand: str | None = None
    """Whose hand the page writes the line in, one of `HANDS` (Ebba's, with no portrait); None: as its speaker's."""
    names_weekday: tuple[str, ...] = ()  # weekdays named as one particular day, never a habit (`content/weekday_lines`)
    enters: bool = False
    """The line brings its villager in: a first meeting whose beat opens on one skips the arrival (`standing/met.py`)."""
    act: str | None = None
    """The words of the button on the card before this line, in place of "Go on": this line is an ending's big act, which
    the player's tap makes happen. It is still only an advance; a scene never opens on such a line (`act_opens_scene`)."""

    @property
    def text(self) -> str:
        return "".join(s.text for s in self.spans)

    @property
    def linked(self) -> bool:
        return any(s.points_at for s in self.spans)


@dataclass(frozen=True)
class DaylightForm:
    """A daylight form a reply performs at the counter: its `kind` keys the rules (`counter/daylight.py`, `FORMS`) and
    `case` is the case of that kind it plays."""
    kind: str
    case: str
    miss: str | None = None
    """The id of the line the asker says when the form is refused `MISS` (nothing performed, nothing recorded); required
    by the content checks for every case without a guide (`content/daylight/checks.py`)."""


@dataclass(frozen=True)
class Reply:
    """What serving a diagnosis remedy with this `outcome` id means: `meets` is `"real_problem"`, `"request"` or
    `"neither"` (`met`: the first); `line` is what the villager says."""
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
    lapses: str | None = None
    """The ring this outcome leaves to give way by its own date, which the visit hangs (`hangs`): the serve concludes at
    once and owes nothing, so this only says which ring the page dates beside the choice (`api/views/ways.py`)."""
    daylight: DaylightForm | None = None
    """The daylight form this ask pick performs at the counter there and then (`counter/daylight.py`), or None. For a
    bottle, the case is a calling case marked `everyday`. It owes nothing and is no night's work: the pick is performed,
    never chosen."""
    stays_until: int | None = None
    """The last day a lapsed commission for this reply's `calls` can still be called back, from the night listing, as
    the guided First (`back_room/call.py`); None: a lapse ends it. Set only beside `calls`."""
    left_with_you: str | None = None
    """What the patron left with the shop when the commission lapsed, with its article ("the mare's browband"): what the
    night slip's let-go sends back. Set exactly when `stays_until` is (the content check says when it is missing)."""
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
    concludes: bool = False
    """An ask pick with this reply concludes the visit as it is chosen, owing no work and performing no form."""
    goes: bool = False
    """`line` shows the visitor go, so no exit follows it. Only beside `concludes`."""
    promises: str | None = None
    """The ending's scene step (`SCENE_STEPS`) a concluding pick promises, paid only if that ending comes; None: nothing."""
    harms: bool = False
    """Serving it does harm: a pool visit served it is let down as `"harmed"` (`counter/lapsing/pool_echo.py`)."""
    hours: int = 0
    """The shop's own time a story answer spends when served (`counter/customers.py`, `serve_hours`); 0: free."""

    @property
    def met(self) -> bool:
        return self.meets == "real_problem"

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
class Pick:
    """One choice an ask visit offers before the asking is finished: `outcome` keys its `on_outcome` reply, `lines` are
    said when it is chosen, and `name` is what the choice says (display text)."""
    outcome: str
    name: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Visit:
    """Someone at the counter. Kind `"diagnosis"` uses `case`, `request`, `news`, `on_outcome`, `guided`, `due_in_days`; kind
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
    waits_until: int | None = None
    """An unannounced visit that has not come waits: it comes in its slot on each later played day through this one
    while its `when` holds, until it has come (`counter/waiting.py`). None: its own day only."""
    leaves: Mapping[str, str] = MappingProxyType({})
    """The line showing the visitor go, by how the visit ended (a `LEAVE_KINDS` key), said after the last word of that
    ending while they are in the shop (`api/counter_views.py`, `said_lines`). A way of ending with no key shows no exit:
    a scene of the same villager that follows carries it (`Scene.leaves`)."""
    second_chance_of: str | None = None
    """The ask visit this one offers again: once this has a standing, that visit stands as it does (`passing/stood.py`). Ask visits only."""
    returns: str | None = None
    """The scene of the villager calling back for a remedy set aside for this visit (`counter/aside.py`): placed by the
    engine at the start of the next front-room slot entered, never by the days. Required of a visit whose reply hands
    over a remedy."""
    fixed_by_date: bool = False
    """The fiction fixes the visit to its day, so no later visit can make up for missing it: the simulator's route floor
    never counts it as a beat whose miss closes an ending or a way (`sim/branches/floor.py`)."""
    settles: bool = False
    """A standing arrangement: the trade is made as the visit goes (`Next()`), with no decision, at no hours. Trade
    visits only."""
    aftermath: str | None = None
    """As `Scene.aftermath`: the line a slot which played the visit closes on, in place of a vignette."""
    heavy: bool = False
    """As `Scene.heavy`."""
    news: tuple[News, ...] = ()
    """The village news said after `request`, as ordered candidates: the first whose `when` holds and that the save has not
    said is said, and none when every one is said or waits (`counter/news.py`, `request_lines`)."""
    again: tuple[str, ...] = ()
    """An ordinary customer's return lines, in order: the first not yet said in the save is said in place of the first two
    request lines when the villager's case family has come before (`counter/news.py`); each carries the asked span."""
    again_signs: tuple[str, ...] = ()
    """The lines a return may say after `again`, picked the same way, in new words, each pointing at the same features as
    the second request line, so a return's grid can be read from what it says."""
    opening_when: tuple[When | None, ...] = ()
    """The `when` each opening line carries (`counter/news.py`), or () when none does."""
    request_when: tuple[When | None, ...] = ()
    """The `when` each request line carries, or () when none does: a line is said only while its `when` holds
    (`counter/news.py`, `request_lines`), and the same clues are said in every state (`content/openings/requests.py`,
    `content/variants/checks.py`). The first two lines carry none."""
    opening_before: tuple[tuple[int, ...], ...] = ()
    request_before: tuple[tuple[int, ...], ...] = ()
    """For each opening or request line, the positions of the earlier members of its variant group: it is said only
    while none of their `when`s holds (`kinds/gated_lines.py`); () when no line has variants."""
    reaction: Mapping[str, tuple[str, ...]] = MappingProxyType({})
    outside: bool = False
    """The villager stays outside the shop until the exit line puts the door between you: the content check on kept people
    (`tests/content_contract/checks/kept/`) reads this and no word of text."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "on_outcome", MappingProxyType(dict(self.on_outcome)))

    @property
    def is_offer(self) -> bool:
        """It offers work the player may turn down: a diagnosis visit with a due day, or an ask visit whose picks owe work.
        An ask that only makes up an everyday bottle is a customer's errand, let go as an ordinary customer is."""
        return ((self.kind == "ask" and any(r.owes_work for r in self.on_outcome.values()))
                or (self.kind == "diagnosis" and self.due_in_days is not None))

    @property
    def lines(self) -> tuple[str, ...]:
        """Every line id the visit can say: opening, request, each news candidate, each pick's lines, then each reply's
        line, promised line, terms' lines and daylight miss line in data order."""
        replies = (x for r in self.on_outcome.values() for x in (r.line, *r.promised, *(t.line for t in r.terms),
                                                                 *((r.daylight.miss,) if r.daylight and r.daylight.miss else ())))
        return (*self.opening, *self.request, *self.again, *self.again_signs, *(n.line for n in self.news), *(x for p in self.picks for x in p.lines), *replies, *self.leaves.values())


NEWS_TAGS = ("ordinary", "feast", "thread", "marsh", "premise", "filler")
"""What a villager's news line is: an ordinary line of their work, kin or the village's year, a feast taken as a pleasure,
a line that sets up or pays off a beat, one that shows the marsh, a premise line that keeps its hand-set place, a filler
that goes after the visit's list. A villager's own news keeps its order, and a visit's `first` entries go in right after their last premise line (ahead of it all when they have none)."""
PREMISE = "premise"
FIRST = "first"
"""The tag a visit's own news entry carries to go in right after the villager's last `premise` news line, or ahead of all their own news when there is none, as a villager's `filler` goes after the visit's."""
LEAVE_KINDS = ("served", "owed", "promised", "left", "declined", "traded", "missed")
"""How a visit can end with the visitor in the shop: concluded by a serve or a hand-over, owed a counter remedy they come
back for, owed night work, let go, turned down, traded with, or served wrongly (`missed`: a pool regular's reply that does
not meet the real problem)."""
OWN_ONLY_KINDS = ("traded", "missed")
"""The kinds no shared exit stands in for: a visit authors its own, or shows none."""
