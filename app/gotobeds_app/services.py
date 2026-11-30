"""The service locator (docs/systems.md, "Service locator"): which implementation answers each system. One instance per
app, built by its entry point and held on `app.state.services`; every field defaults to its Null Object, so an entry
point that wires nothing gets systems that answer "unavailable", never a plausible wrong answer. Callers hold the
interfaces named here, never an implementation."""

from dataclasses import dataclass, field

from .accounts.interface import Accounts, NullAccounts
from .content import load_calendar
from .engine import Calendar, World
from .saves.interface import NullSaves, Saves


@dataclass(frozen=True)
class Services:
    accounts: Accounts = field(default_factory=NullAccounts)
    saves: Saves = field(default_factory=NullSaves)
    calendar: Calendar = field(default_factory=load_calendar)
    """The game's calendar: content data, read once when the services are built."""

    @property
    def world(self) -> World:
        return World(self.calendar)
