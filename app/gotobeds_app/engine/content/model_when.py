"""A beat's `when`, as a frozen value: what a visit or scene waits on, and what writes a grimoire entry."""

from dataclasses import dataclass, replace
from functools import cached_property


@dataclass(frozen=True)
class When:
    """A beat comes only while beat `beat` stands in one of `states`: `"open"` (on the ledger, undiagnosed), `"owed"`
    (on the ledger, owed work), `"unmet"` (neither on the ledger nor concluded), or the last result it recorded (an
    outcome id, `"traded"`, `"left"`, `"seen"`, `"handed"` (a scene that `collects` took one), `"none"`). With `trust` set instead, `beat` is None and `states` are
    bands: the beat comes only while that patron's trust stands in one of them (`standing/patrons.py`, `BANDS`). With
    `hold` set, `beat` is None and `states` are bands of that reading of the marsh's hold (`marsh/hold.py`). With
    `asked` set, `states` say whether that villager has asked for a keeping (`standing/patrons.py`, `ASKED_STATES`).
    With `terms` set, `states` name the kind of terms that patron was last paid on (`counter/terms.py`), or with `job` set
    too, the kind that one visit of theirs was paid on. With `ending`
    set, `states` name colourings of that ending: the beat comes only once it is the ending reached, coloured so
    (`endings/pick.py`). With `door` set, `states` name patrons: the beat comes only once that ending is the one reached
    with one of them at the door in its last scene. With `fiction` set, `states` name colourings: the beat comes only once
    the ending reached carries that fiction (`EndingType.fiction`), coloured so, whichever ending it is. With `way` set,
    `states` say how far that patron's way has come (`standing/pages.py`, `WAY_STATES`), and with `ring` set where that
    ring stands (`back_room/wall.py`, `RING_STATES`). With `heavier` set, `states` name which cost of that pair was paid
    more often (`endings/colour.py`, `heavier`). With `fate` set, `states` name list entries that meet that patron's
    fate in Everyone else is all right, or `"unmet"`: it holds once one named is written, or, for `"unmet"`, while none
    is (`endings/fixed.py`, `fate_holds`): which way they let go. With `returned` set, `states` name whether a return scene
    was shown this day (`RETURNED_STATES`). With `slept` set, `states` name whether this day's morning (`"today"`) or any morning so far (`"ever"`) is slept through
    (`SLEPT_STATES`); with `clue` set, whether that shelf's clue has been seen (`CLUE_STATES`); with `said` set, whether that once-limited line was shown (`SAID_STATES`, `State.said`).
    With `season` or `weather` set, `states` name today's calendar season or weather (`"none"` for ordinary weather), and with `calendar` set,
    whether today falls in `within` days of that feast or event's start (`CALENDAR_STATES`; the calendar's facts, never a date in the data).
    With `years` set, `states` name bands of the years spent (`YEARS_BANDS`; `standing/years_line.py`). With `first_case`
    set, `states` name how that villager's first pool case of this season went (`FIRST_CASE_STATES`; `standing/first_case.py`).
    With `pool` set, `states` name the result of that villager's ordinary visit that ended without its remedy and is
    echoed today (`POOL_STATES`; `counter/lapsing/pool_echo.py`), or with `ailment` too, of their serious one of it.
    With `made` set, `states` name whether any recipe (`"any"`) or the recipe named has been made (`MADE_STATES`; `State.made`).
    With `lapsed` set, `states` name outcomes of those visits' replies that owe work, or `"never"`: it holds once one of
    them broke the promise of a reply named, or, for `"never"`, while none broke one (`standing/lapsed.py`).
    With `record` set, `states` name the counter's record (`RECORDS`; `standing/record.py`): its band for `"counter"`, the
    cause of a poor one for `"cause"`. With `rival_trade` set, `states` name whether another trade wanting what that trade
    visit wants has been made (`RIVAL_TRADE_STATES`; `standing/rival_trade.py`).
    Exactly one of `beat`, `trust`, `hold`, `asked`, `terms`, `ending`, `door`,
    `fiction`, `way`, `ring`, `heavier`, `fate`, `returned`, `slept`, `clue`, `said`, `years`, `season`, `weather`, `calendar`, `first_case`, `made`, `lapsed`, `pool`, `record` and `rival_trade` is set; `also` holds further conditions, all of which must hold too."""
    beat: str | None
    states: tuple[str, ...]
    trust: str | None = None
    """The patron whose trust band `states` names, or None."""
    hold: str | None = None
    """A key of `HOLD_BANDS`: the reading of the marsh's hold whose band `states` names, or None. The kind also reads named marsh facts such as the Saltcote count."""
    asked: str | None = None
    """The villager whose asking `states` names, or None."""
    terms: str | None = None
    """The patron whose last paid terms `states` names, by kind (`counter/terms.py`, `TERM_KINDS`), or None."""
    also: tuple["When", ...] = ()
    """More conditions, none with an `also` of its own; the `when` holds only while every one does."""
    ending: str | None = None
    """The ending whose colouring `states` names, or None."""
    door: str | None = None
    """The ending whose patron at the door `states` names, or None."""
    fiction: str | None = None
    """The fiction (`FICTIONS`) the ending reached must carry for `states` to name its colouring, or None."""
    way: str | None = None
    """The patron whose way's progress `states` names, or None."""
    ring: str | None = None
    """The content ring whose state `states` names, or None."""
    heavier: tuple[str, ...] | None = None
    """The two costs (`COSTS`) whose heavier one `states` names, in tie order, or None."""
    fate: str | None = None
    """The patron whose fate `states` reads by the entries that meet it, or None."""
    returned: str | None = None
    """`"today"` when `states` name whether a return scene was shown this day (`RETURNED_STATES`), or None."""
    slept: str | None = None
    """`"today"` when `states` name whether this day's morning is slept through, `"ever"` whether any morning has been (`State.slept`; `SLEPT_STATES`), or None."""
    clue: str | None = None
    """The shelf whose clue `states` name as seen or not (`State.clues`; `CLUE_STATES`), or None."""
    said: str | None = None
    """The once-limited line whose having been shown `states` names (`State.said`; `SAID_STATES`), or None."""
    season: str | None = None
    """`"today"` when `states` name today's calendar season, or None."""
    weather: str | None = None
    """`"today"` when `states` name today's calendar weather, or None."""
    calendar: str | None = None
    """The feast or event whose start `states` place today against, by `within`, or None."""
    within: tuple[int, int] | None = None
    """With `calendar`: the first and last day, counted from the start of the feast or event (negative: before it)."""
    years: str | None = None
    """`"spent"` when `states` name bands of the years spent (`YEARS_BANDS`); `"left"` when they name `YEARS_LEFT`, whether
    the years left are at the edge the workings-to-spare figure shows (`standing/costs.py`, `at_edge`); or None."""
    first_case: str | None = None
    """The villager whose first pool case of this season `states` names as right, wrong or none, or None."""
    pool: str | None = None
    """The villager whose ordinary visit ended without its remedy, echoed today, `states` names by its result
    (`POOL_STATES`, `counter/lapsing/pool_echo.py`), or None."""
    made: str | None = None
    """`"any"` or a recipe id when `states` name whether any recipe, or that one, has been made (`State.made`; `MADE_STATES`), or None."""
    lapsed: tuple[str, ...] | None = None
    """The visits whose broken promise `states` names by its reply's outcome, or None."""
    job: str | None = None
    """With `terms`: the visit of that patron whose paid terms `states` names, in place of their last, or None."""
    ailment: str | None = None
    """With `pool`: the ailment of the serious endings `states` names (`Diagnosis.ailment`); None: ordinary endings only."""
    record: str | None = None
    """A key of `RECORDS`: `"counter"` when `states` name bands of the counter's record, `"cause"` when they name why it is
    poor; or None."""
    rival_trade: str | None = None
    """The trade visit whose rivals for what it wants `states` name as traded or not, or None."""

    @property
    def on_years(self) -> bool:
        """This condition or one of its `also` reads the years spent: the line it gates is one the street says of them."""
        return any(c.years is not None for c in self.conditions)

    @property
    def on_ending(self) -> bool:
        """This condition, without `also`, keys on the ending reached: its colouring, its door or its fiction."""
        return self.ending is not None or self.door is not None or self.fiction is not None

    @cached_property
    def conditions(self) -> tuple["When", ...]:
        """This condition without `also`, then each of `also`; worked out once, since a `when` never changes."""
        return (replace(self, also=()), *self.also)
