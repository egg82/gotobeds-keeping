"""The player's own name and how lines refer to them (docs/systems/engine.md, "Commands"; the story bible's "You and Ebba").

`Name(name, gender, introduce)` is the save's first command, setting the "Introduce the shop" switch too (a name from
before introductions, with `introduce` None, turns it on with the bar's controls already introduced): the player is at turn 0 and has no name yet, or it is refused
`not_at_start`. The name is 1 to `NAME_MAX` characters, letters of any script with the marks that go on them, and
single spaces, apostrophes, hyphens and full stops between them (`JOINERS`): `bad_name` otherwise, carrying `JOINERS`' words as `allows`. `gender` is one of `GENDERS`,
else `bad_gender`.

Until the first remedy of the player's own recipe is handed over (a recipe with author `"you"`), the regulars call the player by what a
span's authored `text` says ("Ebba's one"); from then on a span with `you` says the player's own name, or a pronoun
by their gender. A span with no `you` is never touched."""

import unicodedata

from ..commands import Name
from ..content import Reply, Span
from ..errors import Refused
from ..state import State, replace
from ..world import World

NAME_MAX = 24
GENDERS = ("she", "he", "they")
PRONOUNS = {"she": ("she", "her", "her"), "he": ("he", "him", "his"), "they": ("they", "them", "their")}
JOINERS = {" ": "spaces", "'": "apostrophes", "-": "hyphens", ".": "full stops"}
"""What may sit between a name's letters, each with the plural word the refusal names it by (the curly apostrophe counts as the straight one)."""


def valid_name(name: str) -> bool:
    if not 0 < len(name) <= NAME_MAX or not unicodedata.category(name[0]).startswith("L"):
        return False
    if "  " in name or unicodedata.category(name[-1])[0] not in "LM":
        return False
    return all(ch.replace("’", "'") in JOINERS or unicodedata.category(ch)[0] in "LM" for ch in name)


def name_player(state: State, command: Name) -> State:
    if state.turn != 0 or state.name is not None:
        raise Refused("not_at_start")
    if not valid_name(command.name):
        raise Refused("bad_name", allows=tuple(JOINERS.values()))
    if command.gender not in GENDERS:
        raise Refused("bad_gender")
    old = command.introduce is None
    return replace(state, name=command.name, gender=command.gender, introducing=old or bool(command.introduce), bar_introduced=old)


def earn_name(state: State, world: World, reply: Reply) -> State:
    """`state` after a reply concluded: the first remedy handed over whose recipe is the player's own earns their name."""
    own = reply.hands_over is not None and any(r.makes == reply.hands_over and r.author == "you" for r in world.content.recipes)
    return replace(state, earned_name=True) if own and not state.earned_name else state


def said(state: State, span: Span) -> str:
    """What `span` says for this player."""
    if span.you is None or state.name is None or state.gender is None:
        return span.text
    if span.you == "address":
        return state.name if state.earned_name else span.text
    return PRONOUNS[state.gender][("subject", "object", "possessive").index(span.you)]
