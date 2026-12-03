"""The pacing and rhythm readouts: printed for every run, never a failure (docs/decisions.md, "Every played day is
worth playing")."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import (Burn, CallBack, Choose, Command, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, Make, Name,
                                 Next,
                                 Renew, Serve, SetAside, Source, State, StayUp, Terms, Thread, Trade, Unthread, Wait, WaitFor, World,
                                 closing, counter, ending, is_customer, level_now, post_on, promises_kept, sealed_nights,
                                 slot_beats)

from .story.measured import MEASURED
from .story.nights import Nights
from .story.pacing import Pacing
from .story.slept import SleptMornings
from .story.rounds import Rounds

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
           "renew": MINUTES_RENEW, "wait": MINUTES_WAIT, "scene": MINUTES_SCENE, "let_go": MINUTES_LET_GO,
           "closes_terms": MINUTES_CLOSES_TERMS, "trade": MINUTES_TRADE, "decline": MINUTES_DECLINE,
           "choose": MINUTES_CHOOSE, "terms": MINUTES_TERMS, "source": MINUTES_SOURCE, "end_slot": MINUTES_END_SLOT,
           "wait_for": MINUTES_WAIT_FOR, "stay_up": MINUTES_STAY_UP, "find_clue": MINUTES_FIND_CLUE,
           "name": MINUTES_NAME, "introduce": MINUTES_INTRODUCE}
"""Each kind's price, in the order the tool prints them; each is the constant `MINUTES_<KIND>`."""

KINDS: dict[type[Command], str] = {
    Serve: "serve", Make: "make", HandOver: "hand_over", SetAside: "set_aside", Thread: "keeping", Unthread: "releasing",
    CallBack: "calling_back", Burn: "forgetting", Renew: "renew", Wait: "wait", Trade: "trade", Decline: "decline",
    Choose: "choose", Terms: "terms", Source: "source", EndSlot: "end_slot", WaitFor: "wait_for", StayUp: "stay_up",
    FindClue: "find_clue", Name: "name", Introduce: "introduce", IntroduceShop: "introduce"}
"""The kind of every command but Next, whose kind depends on what it did; a night working by `State.workings`'s name."""


def beat_kind(command: Command, before: State, after: State) -> str:
    """The kind a command is priced as, from its type and the state fields applying it changed: a Next that closed a
    terms asking (`State.terms` grew) is `closes_terms`, one that saw a scene (a `"seen"` result) is `scene`, and any
    other lets a visit go."""
    if not isinstance(command, Next):
        return KINDS[type(command)]
    if len(after.terms) > len(before.terms):
        return "closes_terms"
    return "scene" if any(r == "seen" for _, r in after.results[len(before.results):]) else "let_go"


RUN_HOURS = (10.0, 14.0)
"""The hours a run to a first ending is expected to take (docs/decisions.md): printed beside each policy's estimate,
never a target or a failure."""

REPEAT_TARGET = 0.25
"""The most of a season's ordinary customers that should bring a villager-and-problem pair already seen that season
(docs/decisions.md, "The front room's ordinary customers"): printed beside each season's repeats, never a failure."""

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
    """Commands after which two or more owed commissions with nothing set aside owed the same remedy: the squeeze the
    player settles by setting one aside (docs/decisions.md, "A promised remedy is set aside, and collected")."""
    threadings: int = 0
    """Rings threaded at night."""
    releasings: int = 0
    """Keepings released at night."""
    forgettings: int = 0
    """Bundles burnt at night."""
    lapsed: int = 0
    """Commissions that ran out unserved."""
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
    martinmas_post: int | None = None
    """The causeway post Ebba's figure stood at on Martinmas (`marsh/figure.py`), the gauge's tuning readout; None when
    the run never reached it."""
    ending: str | None = None
    """The ending the run reached, as `id:colouring:kept=n`, n the promises kept at the counter then (`endings/`); None
    when it never reached one."""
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
    slept: SleptMornings = field(default_factory=SleptMornings)
    """The mornings slept through, and those on a day nobody plays (`story/slept.py`)."""
    pacing: Pacing = field(default_factory=Pacing)
    """The minutes by season and kind of command, model and measured (`story/pacing.py`)."""

    def reach(self, state: State, world: World) -> None:
        if any(d.day == state.day for d in world.content.days.played):
            self.played_days.add(state.day)
        if (state.day, state.slot.value) not in self.slots:
            self.slots.add((state.day, state.slot.value))
            here = [b for b in slot_beats(state, world, state.day, state.slot) if is_customer(world, b)]
            season = world.calendar.facts(state.day).season or "-"
            played = world.content.played_by_day.get(state.day)
            want = 0 if played is None else played.customers.get(state.slot, 0)
            if want:
                self.written[season] = self.written.get(season, 0) + want
                self.short[season] = self.short.get(season, 0) + (len(here) < want)
            if here:
                self.came.setdefault(season, []).extend(here)
                self.came_on.setdefault(state.day, []).extend(here)
                self.rounds.slot(world, season, state.day, here)
        self.nights.reach(state, world)
        martinmas = world.calendar.next_start(0, MARTINMAS)
        if self.martinmas_post is None and martinmas is not None and state.day >= martinmas:
            self.martinmas_post = post_on(state, martinmas)
        reached = ending(state, world) if self.ending is None else None
        if reached is not None:
            self.ending = f"{reached.id}:{reached.colouring}:kept={promises_kept(state, world)}"

    def record(self, before: State, after: State, world: World, command: Command) -> None:
        kinds = {v.id: v.kind for v in world.content.visits}
        dues = {o.visit: o.due for o in before.ledger}
        for beat, result in after.results[len(before.results):]:
            if result == "none":
                self.lapsed += 1
                self.missed_in_seal += dues.get(beat, 0) in sealed_nights(before, world)
                continue
            self.beats.setdefault(before.day, Counter())[kinds.get(beat, "scene")] += 1
        self.nights.record(before, command)
        self.slept.record(before, after, world)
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
        if isinstance(command, Serve | Choose):
            self.taken.update(_taken(after, world, command))
        self.makes += isinstance(command, Make)
        owing = {o.visit for o in before.ledger if o.owes is not None}
        self.hand_overs += sum(b in owing and r != "none" for b, r in after.results[len(before.results):])
        self.set_asides += sum(o.set_aside for o in after.ledger) > sum(o.set_aside for o in before.ledger)
        waiting = [o.owes for o in after.ledger if o.owes is not None and not o.set_aside]
        self.contested += len(waiting) > len(set(waiting))
        self.threadings += isinstance(command, Thread)
        self.releasings += isinstance(command, Unthread)
        self.forgettings += isinstance(command, Burn)
        said = closing(before, world) if isinstance(command, EndSlot) else None
        if said is not None:
            self.closed.setdefault(world.calendar.facts(before.day).season or "-", []).append(said.id)
        if after.day != before.day:
            self.assessor_level = max(self.assessor_level, level_now(after, world))

    def repeats(self) -> dict[str, tuple[int, int]]:
        """Per season, (slots closed on a vignette, closings that said a vignette already said that season)."""
        return {season: (len(said), len(said) - len(set(said))) for season, said in sorted(self.closed.items())}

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


def _taken(after: State, world: World, command: Serve | Choose) -> set[tuple[str, str]]:
    """The cases `command`, a serve or an ask's choice, took on: a served visit's diagnosis case, and whatever night work
    the ledger now owes for the visit."""
    case = next((v.case for v in world.content.visits if v.id == command.visit), None) if isinstance(command, Serve) else None
    owed = {(o.visit, x) for o in after.ledger if o.visit == command.visit
            for x in (o.works, o.releases, o.calls, o.forgets) if x is not None}
    return owed | ({(command.visit, case)} if case is not None else set())
