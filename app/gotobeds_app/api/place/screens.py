"""The screens laid over the counter that a place keeps (`views.py`): which sheet, surface or room is open and what the
page had drawn on it that the rules never saw (a working's pencilled plan, the grimoire's page, the shelves' order), so
a reload comes back to it, down to a charm picked up or a jar lifted. The page says what is open; the server holds it to these shapes and to the order screens can
stand in, and the page checks each id against what it opens before drawing it, falling back to the screen's start."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

Id = Annotated[str, StringConstraints(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_.:-]+$")]
"""A content or visit id, as the page read it from the API."""
MANY = 32
"""The most ids a screen may hold in one list or map: far past any table's pieces, so a wrong one is bounded."""
FAR = 999
"""The furthest page or line a screen may name; the page clamps what lies past its table."""


class PlainScreen(BaseModel):
    """A sheet whose drawing the state alone decides: the window, the supplies, an offered wait, ending the slot, the
    jar shelf."""

    screen: Literal["window", "source", "wait", "end_slot", "jars"]


class CalendarScreen(BaseModel):
    screen: Literal["calendar"]
    wait: Id | None = None
    """The wait whose costs are open under the leaves; None for the list of waits."""


class Lifted(BaseModel):
    shelf: Id
    at: int = Field(ge=0, le=MANY)


class ShelvesScreen(BaseModel):
    screen: Literal["shelves"]
    orders: dict[Id, Annotated[list[Id], Field(max_length=MANY)]] = Field(default={}, max_length=MANY)
    """Each shelf's jars in the order the player has them, by shelf id."""
    lifted: Lifted | None = None
    """The jar lifted to be swapped, by its shelf and place."""


class GrimoireScreen(BaseModel):
    screen: Literal["grimoire"]
    section: int = Field(default=0, ge=0, le=FAR)
    page: int = Field(default=0, ge=0, le=FAR)


class MakeScreen(BaseModel):
    screen: Literal["make"]
    aside: dict[Id, Id | None] = Field(default={}, max_length=MANY)
    """Who each recipe is for, as picked on its card: the owed visit, or None for the shelf."""


class BackRoomScreen(BaseModel):
    screen: Literal["back_room"]
    table: Literal["said", "note"] | None = None
    """What the room's table reads: what the place's command said, its note, or nothing yet."""


class Worked(BaseModel):
    """A surface whose one command commits it: the diagnosis and the night's workings."""

    visit: Id
    walked: bool = False
    """The commit was played and its walk-through is open, the plan locked as it was committed; the place belongs to
    the log length after that commit, whose last command is it."""


class DiagnosisScreen(Worked):
    screen: Literal["diagnosis"]
    marks: dict[Id, Literal["yes", "no"]] = Field(default={}, max_length=MANY)
    condition: Id | None = None
    remedy: Id | None = None


class ThreadingScreen(Worked):
    """A threading over the back room, or a daylight knot straight over the counter."""

    screen: Literal["threading"]
    ring: list[Id | None] = Field(default=[], max_length=MANY)
    """The charm in each place of the cord, or None for an empty one."""
    picked: Id | None = None


class PlanScreen(Worked):
    """A releasing's charms taken off, or a bottle's layers put in, in order. A bottle opens over the back room for a
    calling back, or straight over the counter for an everyday bottle."""

    screen: Literal["unthreading", "bottle"]
    plan: list[Id] = Field(default=[], max_length=MANY)


class ForgettingScreen(Worked):
    """A bundle burnt over the back room, or a smoke bound straight over the counter."""

    screen: Literal["forgetting"]
    light: Id | None = None
    wet: Id | None = None
    cut: Id | None = None


class LetItGoScreen(BaseModel):
    """The confirm before a commission is let go: whose it is, by its visit."""

    screen: Literal["let_it_go"]
    visit: Id


class RingSheetScreen(BaseModel):
    """A ring's own sheet over the back room: a renewal's, keyed on its ring, or a one-tap releasing's, keyed on its visit
    (which also names its ring)."""

    screen: Literal["ring_sheet"]
    ring: Id
    visit: Id | None = None
    """The releasing's visit; None for a renewal."""


class OpeningScreen(BaseModel):
    screen: Literal["opening"]
    index: int = Field(default=0, ge=0, le=FAR)
    """The opening's line being read, once the ledger is signed."""


Screen = Annotated[PlainScreen | CalendarScreen | ShelvesScreen | GrimoireScreen | MakeScreen | BackRoomScreen
                   | DiagnosisScreen | ThreadingScreen | PlanScreen | ForgettingScreen | OpeningScreen | LetItGoScreen
                   | RingSheetScreen,
                   Field(discriminator="screen")]

OVER_COUNTER = {"calendar", "window", "shelves", "grimoire", "make", "source", "wait", "end_slot", "diagnosis", "opening",
                "back_room", "bottle", "threading", "forgetting", "let_it_go"}
OVER_BACK_ROOM = {"calendar", "window", "grimoire", "jars", "end_slot", "threading", "unthreading", "bottle", "forgetting", "let_it_go",
                  "ring_sheet"}


class Screens(BaseModel):
    """The screens open over the counter, bottom first: one laid over the counter, and over the back room one more."""

    screens: list[Screen] = Field(default=[], max_length=2)

    @model_validator(mode="after")
    def _in_order(self) -> "Screens":
        names = [s.screen for s in self.screens]
        if names and names[0] not in OVER_COUNTER:
            raise ValueError(f"{names[0]} does not open over the counter")
        if len(names) == 2 and (names[0] != "back_room" or names[1] not in OVER_BACK_ROOM):
            raise ValueError(f"{names[1]} does not open over {names[0]}")
        return self
