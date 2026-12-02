"""The pacing and rhythm readouts: printed for every run, never a failure (docs/decisions.md, "Every played day is
worth playing")."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import (Burn, CallBack, Command, HandOver, Make, Serve, State, Thread, Unthread, Wait, World,
                                 ending, level_now, post_on, promises_kept, sealed_nights, vignette)

MINUTES_DIAGNOSIS = 6.0
"""Estimated minutes of one diagnosis served: reading the table, pencilling, committing. A tuning placeholder."""
MINUTES_TRADE = 2.0
"""Estimated minutes of one trade taken."""
MINUTES_SCENE = 2.0
"""Estimated minutes of one scene seen."""
MINUTES_LEFT = 1.0
"""Estimated minutes of a visit let go: its opening, read."""
# One per kind of night working, each still MINUTES_DIAGNOSIS's placeholder until real play measures it
# (tools/play_minutes.py prints the measured value beside each).
MINUTES_KEEPING = 6.0
"""Estimated minutes of one ring threaded at night."""
MINUTES_RELEASING = 6.0
"""Estimated minutes of one keeping released at night."""
MINUTES_CALLING_BACK = 6.0
"""Estimated minutes of one bottle sealed at night."""
MINUTES_FORGETTING = 6.0
"""Estimated minutes of one bundle burnt at night."""

WORKINGS: dict[type[Command], str] = {
    Thread: "keeping", Unthread: "releasing", CallBack: "calling_back", Burn: "forgetting"}
"""The kind of working (`State.workings`'s names) each night working command is."""
MINUTES_WORKING = {"keeping": MINUTES_KEEPING, "releasing": MINUTES_RELEASING, "calling_back": MINUTES_CALLING_BACK,
                   "forgetting": MINUTES_FORGETTING}

RUN_HOURS = (10.0, 14.0)
"""The hours a run to a first ending is expected to take (docs/decisions.md): printed beside each policy's estimate,
never a target or a failure."""

MARTINMAS = "martinmas"
"""The feast the first year's story runs to; where Ebba stands then is read out to tune her pace."""

_MINUTES = {"traded": MINUTES_TRADE, "seen": MINUTES_SCENE, "left": MINUTES_LEFT}


def _priced(command: Command) -> float:
    """The minutes of a beat the command concluded with a result of its own: a night working by its kind, anything else
    (a diagnosis served, a remedy handed over, an offer declined) as a diagnosis."""
    working = WORKINGS.get(type(command))
    return MINUTES_DIAGNOSIS if working is None else MINUTES_WORKING[working]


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
    """Owed remedies handed over."""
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
    sat: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Per season, the vignettes front-room waits said, in the order said."""
    martinmas_post: int | None = None
    """The causeway post Ebba's figure stood at on Martinmas (`marsh/figure.py`), the gauge's tuning readout; None when
    the run never reached it."""
    ending: str | None = None
    """The ending the run reached, as `id:colouring:kept=n`, n the promises kept at the counter then (`endings/`); None
    when it never reached one."""

    def reach(self, state: State, world: World) -> None:
        if any(d.day == state.day for d in world.content.days.played):
            self.played_days.add(state.day)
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
            self.minutes += _MINUTES.get(result, _priced(command))
        self.diagnoses += isinstance(command, Serve)
        self.makes += isinstance(command, Make)
        self.hand_overs += isinstance(command, HandOver)
        self.threadings += isinstance(command, Thread)
        self.releasings += isinstance(command, Unthread)
        self.forgettings += isinstance(command, Burn)
        said = vignette(before, world) if isinstance(command, Wait) else None
        if said is not None:
            self.sat.setdefault(world.calendar.facts(before.day).season or "-", []).append(said.id)
        if after.day != before.day:
            self.assessor_level = max(self.assessor_level, level_now(after, world))

    def repeats(self) -> dict[str, tuple[int, int]]:
        """Per season, (waits sat, waits that said a vignette already said that season)."""
        return {season: (len(said), len(said) - len(set(said))) for season, said in sorted(self.sat.items())}

    def total(self) -> Counter[str]:
        out: Counter[str] = Counter()
        for day in self.beats.values():
            out.update(day)
        return out
