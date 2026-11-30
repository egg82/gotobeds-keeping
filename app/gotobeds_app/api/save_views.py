"""A save as the API shows it: its stable number and its in-game date. Never a wall-clock "ago": a save's `updated_at`
orders the list and nothing more. `feast` and `village_names` mean the same as on `StateView`."""

from datetime import datetime

from pydantic import BaseModel

from .day_views import MarkView


class SaveSummary(BaseModel):
    """Where the save's calendar stands, from replaying its log; the page never shows a year."""

    day: int
    """The day number of the save's calendar, counted from its first day."""
    weekday: str
    """Lower-case English name, "monday" to "sunday"."""
    day_of_month: int
    month: int
    feast: MarkView | None
    village_names: list[str]


class SaveInfo(BaseModel):
    save_id: int
    """Unique across accounts; names the save in every route."""
    number: int
    """The save's number within its account, at least 1: given when the save is made, never reused after a delete, and
    kept while the save stays. A join gives the saves that move new numbers after the code account's."""
    created_at: datetime
    updated_at: datetime
    """When its log last grew, or when it was made. For ordering; never shown as a time ago."""
    commands: int
    summary: SaveSummary | None
    """None only when a newer build last wrote the save and this one cannot replay it; the page shows its number alone."""
