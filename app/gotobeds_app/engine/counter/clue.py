"""Seeing a shelf's clue (docs/decisions/counter.md, "A shelf is put in order in page state; its clue is the server's").
The page sends `FindClue` when a shelf it has put in order shows its clue; the shelf is arranged in the page, so the
server takes the page's word. It takes no time. The shelf goes on `State.clues` with the day, once, and a grimoire entry
keyed `{"clue": shelf id}` is written after it (`standing/known.py`)."""

from dataclasses import replace

from ..commands import FindClue
from ..errors import Refused
from ..state import State
from ..world import World


def seen(state: State, shelf: str) -> bool:
    return any(x == shelf for x, _ in state.clues)


def find_clue(state: State, world: World, command: FindClue) -> State:
    """`state` with the shelf's clue recorded, dated today. Refused("unknown_shelf") for a shelf the content lacks,
    Refused("no_clue") for one that holds none; a clue already seen leaves `state` as it was."""
    shelf = next((s for s in world.content.shelves if s.id == command.shelf), None)
    if shelf is None:
        raise Refused("unknown_shelf")
    if not shelf.clue:
        raise Refused("no_clue")
    return state if seen(state, shelf.id) else replace(state, clues=(*state.clues, (shelf.id, state.day)))
