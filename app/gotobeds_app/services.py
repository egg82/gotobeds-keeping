"""The service locator (docs/systems.md, "Service locator"): which implementation answers each system. One instance per
app, built by its entry point and held on `app.state.services`; every field defaults to its Null Object, so an entry
point that wires nothing gets systems that answer "unavailable", never a plausible wrong answer. Callers hold the
interfaces named here, never an implementation."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cache

from .accounts.interface import Accounts, NullAccounts
from .content import CaseTable, Library, RingTable, UnthreadTable, load_content, ring_tables_of, tables_of, unthread_tables_of
from .engine import World
from .saves.interface import NullSaves, Saves


@cache
def shipped() -> Library:
    """The shipped content, read and checked once."""
    return load_content()


@dataclass(frozen=True)
class Services:
    accounts: Accounts = field(default_factory=NullAccounts)
    saves: Saves = field(default_factory=NullSaves)
    world: World = field(default_factory=lambda: shipped().world())
    """What every save is played against: calendar, content and cases, read once when the services are built."""
    tables: Mapping[str, CaseTable] = field(default_factory=lambda: tables_of(shipped().cases))
    """Each case's public table by case id: what the page may know of a case before it commits."""
    rings: Mapping[str, RingTable] = field(default_factory=lambda: ring_tables_of(shipped().threadings))
    """Each ring threading case's public table by case id: what the page may know of it before it ties off."""
    unthreads: Mapping[str, UnthreadTable] = field(default_factory=lambda: unthread_tables_of(shipped().unthreadings))
    """Each releasing case's public table by case id: what the page may know of it before it unthreads."""
