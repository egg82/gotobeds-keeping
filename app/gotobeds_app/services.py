"""The service locator (docs/systems/app.md, "Service locator"): which implementation answers each system. One instance per
app, built by its entry point and held on `app.state.services`; every field defaults to its Null Object, so an entry
point that wires nothing gets systems that answer "unavailable", never a plausible wrong answer. Callers hold the
interfaces named here, never an implementation."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cache

from .accounts.achievements import Achievements, NullAchievements
from .accounts.interface import Accounts, NullAccounts
from .content.callings import BottleTable, bottle_tables_of
from .content.forgettings import ForgetTable, forget_tables_of
from .content import (CaseTable, Library, RingTable, UnthreadTable, Unthreading, load_content, ring_tables_of, tables_of,
                      unthread_table_hanging)
from .engine import Hung, World
from .saves.interface import NullSaves, Saves
from .saves.places import NullPlaces, Places


@cache
def shipped() -> Library:
    """The shipped content, read and checked once."""
    return load_content()


@dataclass(frozen=True)
class Services:
    accounts: Accounts = field(default_factory=NullAccounts)
    saves: Saves = field(default_factory=NullSaves)
    places: Places = field(default_factory=NullPlaces)
    achievements: Achievements = field(default_factory=NullAchievements)
    world: World = field(default_factory=lambda: shipped().world())
    """What every save is played against: calendar, content and cases, read once when the services are built."""
    tables: Mapping[str, CaseTable] = field(default_factory=lambda: tables_of(shipped().cases))
    """Each case's public table by case id: what the page may know of a case before it commits."""
    rings: Mapping[str, RingTable] = field(default_factory=lambda: ring_tables_of(shipped().threadings, shipped().knots))
    """Each ring threading case's public table by case id: what the page may know of it before it ties off."""
    unthreads: Mapping[str, Unthreading] = field(default_factory=lambda: shipped().unthreadings)
    """Each releasing case by case id, as its ring first hangs."""
    bottles: Mapping[str, BottleTable] = field(default_factory=lambda: bottle_tables_of(shipped().callings))
    """Each calling case's public table by case id: what the page may know of it before it seals."""
    forgettings: Mapping[str, ForgetTable] = field(default_factory=lambda: forget_tables_of(shipped().forgettings))
    """Each forgetting case's public table by case id: what the page may know of it before it lights the bundle."""

    def unthread_table(self, case_id: str, wall: tuple[Hung, ...]) -> UnthreadTable | None:
        """Releasing case `case_id`'s public table, opened on its ring as `wall` holds it (without the charms earlier
        releasings took off, with the subjects they freed settled); None for no such case."""
        unthreading = self.unthreads.get(case_id)
        if unthreading is None:
            return None
        ring = next((h for h in wall if h.ring == unthreading.ring), None)
        return unthread_table_hanging(unthreading, *((ring.off, ring.settled) if ring else ((), ())))

    def named(self, case_id: str, condition: str, remedy: str) -> tuple[str | None, str | None]:
        """For diagnosis case `case_id`'s table: `condition`'s name, and what the shopkeeper writes they did in giving
        `remedy` (its `did`); None for any it lacks."""
        table = self.tables.get(case_id)
        if table is None:
            return None, None
        return (next((c.name for c in table.conditions if c.id == condition), None),
                next((r.did for r in table.remedies if r.id == remedy), None))
