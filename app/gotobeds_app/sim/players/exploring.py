"""The exploring player: its base player's play, except that it answers each visit with the answer its seed turns to, and
finds each shelf's clue, so that across seeds every answer a visit offers is taken and every clue seen (`policies/answers.py`
lists what no run did). The visits in `LETS_GO` open the visits that follow only when they are let go unanswered, so it lets
each go on the seeds that turn so (`lets_go`), at the counter and again from the ledger. A diagnosis is served the remedy at index `(seed + crc32(visit id)) % remedies`, an ask takes the pick
at the same index among those it may take now (an ask its policy's `chooses` names takes that outcome instead), and the clue of each shelf is seen on the first step from day `2 + seed % 60`.
Whatever the engine would refuse is left to the base player."""

import random
from collections.abc import Mapping
from zlib import crc32

from gotobeds_app.content import Library
from gotobeds_app.engine import (
    Choose, Command, Daylight, EndSlot, FindClue, Next, Refused, Serve, State, World, clue_seen, counter,
)

from ..applied import applied
from . import Player, payable
from .picks import picks, take

FIRST_CLUE_DAY = 2
CLUE_SPREAD = 60
LETS_GO = ("bryony_keep_gran", "wat_kit_renewal", "wat_kit_again", "abner_years_again")
"""The offers whose being let go opens a visit the base player never reaches: Agnes's aches (Gran not kept), Wat's supper
(the renewal lapsed), the cough visit Wat's second chance of undoing Kit's keeping would close (Kit not undone) and
Abner's water (the second chance of Maud's years let go)."""


def _accepted(state: State, world: World, command: Command) -> bool:
    try:
        applied(state, command, world)
    except Refused:
        return False
    return True


def clue(state: State, world: World, seed: int) -> FindClue | None:
    if state.day < FIRST_CLUE_DAY + seed % CLUE_SPREAD:
        return None
    return next((FindClue(s.id) for s in world.content.shelves if s.clue and not clue_seen(state, s.id)), None)


def lets_go(seed: int, visit: str) -> bool:
    return visit in LETS_GO and (seed + crc32(b"go" + visit.encode())) % 2 == 0


def answer(library: Library, world: World, seed: int, serve: Serve) -> Serve:
    case = library.cases[world.content.visit_by_id[serve.visit].case or ""]
    remedy = case.remedies[(seed + crc32(serve.visit.encode())) % len(case.remedies)]
    condition = next((c for c in case.conditions if remedy.id in case.treats.get(c.id, ())), case.conditions[0])
    return Serve(serve.visit, condition.id, remedy.id)


def _pick(state: State, library: Library, world: World, seed: int, choose: Choose | Daylight,
          chooses: Mapping[str, str]) -> Command | None:
    visit = world.content.visit_by_id[choose.visit]
    if visit.id in chooses:
        own = take(library, visit, chooses[visit.id])
        return own if payable(state, world, own) else None
    now = picks(state, library, world)
    may = [c for p in visit.picks if (c := take(library, visit, p.outcome)) in now and payable(state, world, c)]
    return may[(seed + crc32(visit.id.encode())) % len(may)] if may else None


def exploring(base: Player, seed: int, chooses: Mapping[str, str]) -> Player:
    """`base`, answering by `seed` and finding clues, and taking `chooses`' outcome at each visit it names; see the module."""
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        command = base(state, library, world, rng)
        if (here := counter(state, world)) is not None and lets_go(seed, here) and _accepted(state, world, Next()):
            return Next()
        if isinstance(command, Serve) and lets_go(seed, command.visit):
            return EndSlot()
        found = clue(state, world, seed)
        if found is not None and _accepted(state, world, found):
            return found
        match command:
            case Serve():
                other = answer(library, world, seed, command)
            case Choose() | Daylight():
                other = _pick(state, library, world, seed, command, chooses)
            case _:
                other = None
        return other if other is not None and _accepted(state, world, other) else command
    return player
