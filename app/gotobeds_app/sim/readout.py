"""The pacing and rhythm readouts: printed for every run, never a failure (docs/decisions/days.md, "Every played day is
worth playing")."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import (Burn, Choose, Command, Daylight, EndSlot, Make, Serve, State, Thread, Unthread, World, beat_kind, holding, wanted,
                                 closing, counter, ending, is_customer, level_now, post_on, sealed_nights,
                                 daylight_pick, move_source, slot_beats)
from gotobeds_app.engine.counter.lapsing.stays_away import barred
from gotobeds_app.engine.standing.record import record as counter_record

from .guarantee.lapses import NOTHING, Lapses
from .guarantee.misses import Misses
from .story.measured import MEASURED
from .story.said.news import News
from .story.nights import Nights
from .story.pacing import Pacing
from .story.empty import EmptyNights
from .story.cobb.again import CobbAgain
from .story.slept import SleptMornings
from .story.rounds import Rounds
from .guarantee.trades import Trades

# Estimated minutes of player time per command, by the kind `beat_kind` gives it: the same kinds, and the same unit,
# that tools/play_minutes.py measures from real play and prints beside each of these. Every value is a tuning
# placeholder until real play measures it: what the readout charged before it priced by command (a kind it never
# charged is 0).
MINUTES_SERVE = 6.0
"""A diagnosis served: reading the table, pencilling, committing."""
MINUTES_MAKE = 0.0
MINUTES_HAND_OVER = 6.0
MINUTES_SET_ASIDE = 0.0
MINUTES_KEEPING = 6.0
"""A ring threaded at night."""
MINUTES_RELEASING = 6.0
"""A keeping released at night."""
MINUTES_CALLING_BACK = 6.0
"""A bottle sealed at night."""
MINUTES_FORGETTING = 6.0
"""A bundle burnt at night."""
MINUTES_DAYLIGHT = 6.0
"""A daylight form performed at the counter (so far the everyday bottle)."""
MINUTES_RENEW = 0.0
MINUTES_WAIT = 0.0
MINUTES_SCENE = 2.0
"""A scene seen at the counter."""
MINUTES_LET_GO = 1.0
"""A visit let go: its opening, read."""
MINUTES_CLOSES_TERMS = 0.0
"""A served visit let go while its terms are asked, taking none."""
MINUTES_TRADE = 2.0
MINUTES_DECLINE = 6.0
MINUTES_LET_IT_GO = 1.0
"""A commission let go now: the note's button and its confirm."""
MINUTES_CHOOSE = 0.0
MINUTES_TERMS = 0.0
MINUTES_SOURCE = 0.0
MINUTES_END_SLOT = 0.0
MINUTES_WAIT_FOR = 0.0
MINUTES_STAY_UP = 0.0
MINUTES_FIND_CLUE = 0.0
MINUTES_NAME = 0.0
MINUTES_INTRODUCE = 0.0

MINUTES = {"serve": MINUTES_SERVE, "make": MINUTES_MAKE, "hand_over": MINUTES_HAND_OVER, "set_aside": MINUTES_SET_ASIDE, "keeping": MINUTES_KEEPING,
           "releasing": MINUTES_RELEASING, "calling_back": MINUTES_CALLING_BACK, "forgetting": MINUTES_FORGETTING,
           "daylight": MINUTES_DAYLIGHT, "renew": MINUTES_RENEW, "wait": MINUTES_WAIT, "scene": MINUTES_SCENE, "let_go": MINUTES_LET_GO,
           "closes_terms": MINUTES_CLOSES_TERMS, "trade": MINUTES_TRADE, "decline": MINUTES_DECLINE, "let_it_go": MINUTES_LET_IT_GO,
           "choose": MINUTES_CHOOSE, "terms": MINUTES_TERMS, "source": MINUTES_SOURCE, "end_slot": MINUTES_END_SLOT,
           "wait_for": MINUTES_WAIT_FOR, "stay_up": MINUTES_STAY_UP, "find_clue": MINUTES_FIND_CLUE,
           "name": MINUTES_NAME, "introduce": MINUTES_INTRODUCE}
"""Each kind's price, in the order the tool prints them; each is the constant `MINUTES_<KIND>`."""

RUN_HOURS = (10.0, 14.0)
"""The hours a run to a first ending is expected to take (docs/decisions/days.md, "Every played day is worth playing"):
printed beside each policy's estimate, never a target or a failure."""

REPEAT_TARGET = 0.25
"""The most of a season's ordinary customers that should bring a villager-and-problem pair already seen that season
(docs/decisions/counter.md, "The front room's ordinary customers"): printed beside each season's repeats, never a
failure."""

MARTINMAS = "martinmas"
"""The feast the first year's story runs to; where Ebba stands then is read out to tune her pace."""


@dataclass
class Readout:
    played_days: set[int] = field(default_factory=set[int])
    """The played days (those the content fills) the run reached."""
    beats: dict[int, Counter[str]] = field(default_factory=dict[int, Counter[str]])
    """Per day, the beats concluded by kind (`diagnosis`, `trade`, `scene`), the day they concluded on."""
    diagnoses: int = 0
    """Minigames played: diagnoses served."""
    makes: int = 0
    """Remedies made (or tried on a kept input) at the counter."""
    hand_overs: int = 0
    """Owed remedies handed over (as a villager's return or other beat took what was set aside, or by a logged
    `HandOver`)."""
    set_asides: int = 0
    """Remedies set aside for a promise, at making or from the shelf."""
    contested: int = 0
    """Commands after which an owed commission with nothing set aside owed a remedy that another holds a unit of, and no
    move to it was offered: the squeeze with no rule for it (docs/decisions/counter.md, "A promised remedy is set aside,
    and collected")."""
    threadings: int = 0
    """Rings threaded at night."""
    releasings: int = 0
    """Keepings released at night."""
    forgettings: int = 0
    """Bundles burnt at night."""
    lapses: Lapses = field(default_factory=Lapses)
    """Commissions settled with nothing, let go by the run's choice or lapsed, per season (`guarantee/lapses.py`)."""
    exempt_book: int = 0
    """Acceptance forks forgiven because a book absence decided after the acceptance left no day to make the work (`guarantee/exempt.py`)."""
    misses: Misses = field(default_factory=Misses)
    """Of the lapses owing a remedy, whose miss each was (`misses.py`)."""
    trades: Trades = field(default_factory=Trades)
    """The lots bought on the days the cart came (`trades.py`)."""
    missed_in_seal: int = 0
    """Of those, the ones due on a night the Assessor sealed: the player's doing, never a failure."""
    assessor_level: int = 0
    """The highest the Assessor's ladder stood (`marsh/assessor.py`)."""
    minutes: float = 0.0
    """Estimated minutes of player time: every command applied, priced by its kind (`MINUTES`, the model)."""
    measured_minutes: float = 0.0
    """The same commands priced by what real play measured (`measured.py`): only kinds it covers, so partial while
    `unmeasured` is not empty. Never blended with `minutes`."""
    unmeasured: Counter[str] = field(default_factory=Counter[str])
    """The commands applied whose kind real play has not measured, by kind: their time is in no `measured_minutes`."""
    closed: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Per season, the vignettes done front-room slots closed on, in the order said."""
    repeated: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the closings that said a vignette the run had already said, in that season or an earlier one."""
    martinmas_post: int | None = None
    """The causeway post Ebba's figure stood at on Martinmas (`marsh/figure.py`), the gauge's tuning readout; None when
    the run never reached it."""
    ending: str | None = None
    """The ending the run reached, as `id:colouring:record=band:right/serves:broken=n`, the counter's record then
    (`endings/`, `standing/record.py`); None when it never reached one."""
    customers: int = 0
    """Of `diagnoses`, the front room's ordinary customers served."""
    customer_minutes: float = 0.0
    """Of `minutes`, those spent on ordinary customers: each one served or let go (`MINUTES`)."""
    came: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Per season, the ordinary customers each slot reached brought, in the order they came (`engine/counter/customers.py`)."""
    came_on: dict[int, list[str]] = field(default_factory=dict[int, list[str]])
    """The same customers by the day they came."""
    written: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the ordinary customers the slots reached write down (the played days' `customers`)."""
    short: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the slots reached that brought fewer ordinary customers than they write down."""
    rounds: Rounds = field(default_factory=Rounds)
    """Who of the ordinary customers has come this season, for the rounds check and the spread readout (`rounds.py`)."""
    slots: set[tuple[int, str]] = field(default_factory=set[tuple[int, str]])
    """The slots reached, so each one's customers are counted once."""
    taken: set[tuple[str, str]] = field(default_factory=set[tuple[str, str]])
    """(visit, case) for each case a visit carries that the run took on: its diagnosis case once served, or the ring,
    releasing, calling back or forgetting a reply owes once promised (`branches/reached.py`)."""
    nights: Nights = field(default_factory=Nights)
    """Night work against open nights over each named window of days (`story/nights.py`)."""
    news: News = field(default_factory=News)
    """The news the ordinary customers said and the silences, per season (`story/said/news.py`)."""
    slept: SleptMornings = field(default_factory=SleptMornings)
    """The mornings slept through, and those on a day nobody plays (`story/slept.py`)."""
    cobb_again: CobbAgain = field(default_factory=CobbAgain)
    """Cobb's showings per stage and those past the end of the stage's again-list (`story/cobb/again.py`)."""
    empty: EmptyNights = field(default_factory=EmptyNights)
    """The longest run of nights reached with an empty ledger (`story/empty.py`)."""
    pacing: Pacing = field(default_factory=Pacing)
    """The minutes by season and kind of command, model and measured (`story/pacing.py`)."""
    first_came: dict[str, int] = field(default_factory=dict[str, int])
    """Each visit or scene that reached the counter, with the day it first did (`story/marks.py` counts the marks)."""

    def reach(self, state: State, world: World) -> None:
        if any(d.day == state.day for d in world.content.days.played):
            self.played_days.add(state.day)
        if (state.day, state.slot.value) not in self.slots:
            self.slots.add((state.day, state.slot.value))
            here = [b for b in slot_beats(state, world, state.day, state.slot) if is_customer(world, b)]
            season = world.calendar.facts(state.day).season or "-"
            played = world.content.played_by_day.get(state.day)
            want = 0 if played is None else wanted(world.content, played, state.slot)
            if want:
                self.written[season] = self.written.get(season, 0) + want
                self.short[season] = self.short.get(season, 0) + (len(here) < want)
            if here:
                self.came.setdefault(season, []).extend(here)
                self.came_on.setdefault(state.day, []).extend(here)
                self.rounds.slot(world, season, state.day, here, holding(state, world), barred(state, world))
        self.trades.reach(state, world)
        self.nights.reach(state, world)
        self.news.reach(state, world)
        self.empty.reach(state)
        at = counter(state, world)
        if at is not None:
            self.first_came.setdefault(at, state.day)
        martinmas = world.calendar.next_start(0, MARTINMAS)
        if self.martinmas_post is None and martinmas is not None and state.day >= martinmas:
            self.martinmas_post = post_on(state, martinmas)
        reached = ending(state, world) if self.ending is None else None
        if reached is not None:
            found = counter_record(state, world)
            self.ending = (f"{reached.id}:{reached.colouring}:record={found.band}:{found.right}/{found.serves}"
                           f":broken={found.broken}")

    def record(self, before: State, after: State, world: World, command: Command) -> None:
        dues = {o.visit: o.due for o in before.ledger}
        for beat, result in after.results[len(before.results):]:
            if result in NOTHING:
                self.missed_in_seal += dues.get(beat, 0) in sealed_nights(before, world)
                continue
            if beat in world.content.scene_by_id and result != "seen":
                continue
            visit = world.content.visit_by_id.get(beat)
            self.beats.setdefault(before.day, Counter())["scene" if visit is None else visit.kind] += 1
        self.trades.record(before, command, world)
        self.lapses.record(before, after, world, command)
        self.nights.record(before, command)
        self.slept.record(before, after, world)
        self.cobb_again.record(before, after, world)
        kind = beat_kind(command, before, after)
        self.minutes += MINUTES[kind]
        real = MEASURED.get(kind)
        self.measured_minutes += real.median if real else 0.0
        if real is None:
            self.unmeasured[kind] += 1
        self.diagnoses += isinstance(command, Serve)
        served = isinstance(command, Serve) and is_customer(world, command.visit)
        self.customers += served
        let_go = kind == "let_go" and is_customer(world, counter(before, world) or "")
        self.customer_minutes += MINUTES[kind] if served or let_go else 0.0
        self.pacing.record(world.calendar.facts(before.day).season or "-", kind, served or let_go, MINUTES[kind], real)
        if isinstance(command, Serve | Choose | Daylight):
            self.taken.update(_taken(after, world, command))
        self.makes += isinstance(command, Make)
        owing = {o.visit for o in before.ledger if o.owes is not None}
        self.hand_overs += sum(b in owing and r not in NOTHING for b, r in after.results[len(before.results):])
        self.set_asides += sum(o.set_aside for o in after.ledger) > sum(o.set_aside for o in before.ledger)
        held = {o.owes for o in after.ledger if o.set_aside}
        self.contested += any(o.owes in held and not o.set_aside and move_source(after, o.visit) is None for o in after.ledger)
        self.threadings += isinstance(command, Thread)
        self.releasings += isinstance(command, Unthread)
        self.forgettings += isinstance(command, Burn)
        said = closing(before, world) if isinstance(command, EndSlot) else None
        if said is not None:
            season = world.calendar.facts(before.day).season or "-"
            self.repeated[season] = self.repeated.get(season, 0) + any(said.id in ids for ids in self.closed.values())
            self.closed.setdefault(season, []).append(said.id)
        if after.day != before.day:
            self.assessor_level = max(self.assessor_level, level_now(after, world))

    @property
    def lapsed(self) -> int:
        """Promises that ran out unserved, the run not having let them go (`guarantee/lapses.py`)."""
        return sum(self.lapses.lapsed.values())

    def repeats(self) -> dict[str, tuple[int, int]]:
        """Per season, (slots closed on a vignette, closings that said a vignette the run had already said, that season or before)."""
        return {season: (len(said), self.repeated.get(season, 0)) for season, said in sorted(self.closed.items())}

    def customer_repeats(self) -> dict[str, tuple[int, int]]:
        """Per season, (ordinary customers who came, those who brought a villager-and-problem pair already seen that season)."""
        return {season: (len(came), len(came) - len(set(came))) for season, came in sorted(self.came.items())}

    def customer_shares(self) -> dict[str, tuple[int, int, float, bool]]:
        """Per season, (came, repeats, the repeats' share of those who came, whether that share is over `REPEAT_TARGET`)."""
        return {season: (came, repeats, repeats / came, repeats / came > REPEAT_TARGET)
                for season, (came, repeats) in self.customer_repeats().items()}

    def total(self) -> Counter[str]:
        out: Counter[str] = Counter()
        for day in self.beats.values():
            out.update(day)
        return out


def _taken(after: State, world: World, command: Serve | Choose | Daylight) -> set[tuple[str, str]]:
    """The cases `command`, a serve, an ask's choice or a daylight form, took on: a served visit's diagnosis case, a
    daylight form's case, and whatever night work the ledger now owes for the visit."""
    visit = next((v for v in world.content.visits if v.id == command.visit), None)
    pick = daylight_pick(visit) if visit is not None and isinstance(command, Daylight) else None
    form = visit.on_outcome[pick.outcome].daylight if visit is not None and pick is not None else None
    case = (visit.case if visit is not None and isinstance(command, Serve) else form.case if form is not None else None)
    owed = {(o.visit, x) for o in after.ledger if o.visit == command.visit
            for x in (o.works, o.releases, o.calls, o.forgets) if x is not None}
    return owed | ({(command.visit, case)} if case is not None else set())
