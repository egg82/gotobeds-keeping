"""The player's commands (the Command pattern: a save is its seed plus the log of these). Each is a frozen value; the
stored form is a kind string and a JSON-shaped payload, so a log holds no engine types.

    Wait(hours)  ("wait", {"hours": n}): spend `n` hours watching the street or sitting by the fire; 1 <= n.
    EndSlot()    ("end_slot", {}): end this slot, leaving any hours unspent, and begin the next with its full hours.
    WaitFor(target)  ("wait_for", {"target": str}): give up the rest of today and pass days until the feast or event
                 with id `target` next begins; any string is a valid payload (`apply` refuses an unknown one).
    Next()       ("next", {}): let the beat at the counter go without acting on it (`counter/visits.py`).
    Decline(visit)  ("decline", {"visit": str}): turn down the offer at the counter or an open commission
                 (`counter/decline.py`).
    Serve(visit, condition, remedy)  ("serve", {"visit": str, "condition": str, "remedy": str}): commit a diagnosis
                 for the visit at the counter or an open commission: the case condition and remedy chosen.
    Trade(visit)  ("trade", {"visit": str}): take the trade the visitor at the counter offers.
    Make(recipe, aside)  ("make", {"recipe": str} or {"recipe": str, "aside": str}): make a known remedy at the front
                 counter from stock (`make.py`), setting it aside for the owed commission `aside` names, if any.
    SetAside(visit)  ("set_aside", {"visit": str}): set one of the remedy an owed commission is owed aside for it from
                 stock (`counter/aside.py`).
    HandOver(visit)  ("hand_over", {"visit": str}): hand an owed commission its remedy (`counter/visits.py`). Never sent
                 by the page: the villager's return commits it (`counter/aside.py`); kept so logs that hold it replay.
    Name(name, gender)  ("name", {"name": str, "gender": str}): the player's own name and gender, the save's first
                 command (`standing/you.py`).
    Thread(visit, charms)  ("thread", {"visit": str, "charms": [str, ...]}): thread the ring a commission owes at night,
                 `charms[i]` at place i, and tie it off (`back_room/night.py`).
    Renew(ring, charms)  ("renew", {"ring": str, "charms": [str, ...]}): renew a slack ring on the back-room wall at
                 night, `charms[i]` at place i, and tie it off (`back_room/renewal.py`).
    Choose(visit, pick)  ("choose", {"visit": str, "pick": str}): take one of the picks the ask visit at the counter
                 offers, by its `outcome` id (`counter/ask.py`).
    Source(sourcing)  ("source", {"sourcing": str}): bring stock in by the afternoon's sourcing with that id
                 (`supply/source.py`).
    Unthread(visit, charms)  ("unthread", {"visit": str, "charms": [str, ...]}): release the keeping a commission owes
                 at night, taking `charms` off in that order, and unthread it (`back_room/release.py`).
    CallBack(visit, layers)  ("call_back", {"visit": str, "layers": [str, ...]}): call back what a commission owes at
                 night, sealing a bottle of `layers`, bottom first (`back_room/call.py`).
    Terms(visit, term)  ("terms", {"visit": str, "term": str}): take a term for the night job `visit` while its terms are
                 asked (`counter/ask.py`).
    StayUp()     ("stay_up", {}): stay up the night for another night's hours, paid by tomorrow's morning
                 (`back_room/stay_up.py`).
    Burn(visit, light, wet, cut)  ("burn", {"visit": str, "light": str, "wet": str | null, "cut": str | null}): burn the
                 bundle a commission owes at night, lit at `light`, with `wet` wetted and `cut` cut (null: none)
                 (`back_room/forgetting.py`).
    FindClue(shelf)  ("find_clue", {"shelf": str}): see the clue of the arranging shelf `shelf` once it is in order; it
                 takes no time (`counter/clue.py`).
Payload strings may be any string; `apply` refuses ids it does not know.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeGuard

from .errors import Refused


@dataclass(frozen=True)
class Wait:
    hours: int


@dataclass(frozen=True)
class EndSlot:
    pass


@dataclass(frozen=True)
class WaitFor:
    target: str


@dataclass(frozen=True)
class Next:
    pass


@dataclass(frozen=True)
class Decline:
    visit: str


@dataclass(frozen=True)
class Serve:
    visit: str
    condition: str
    remedy: str


@dataclass(frozen=True)
class Trade:
    visit: str


@dataclass(frozen=True)
class Make:
    recipe: str
    aside: str | None = None


@dataclass(frozen=True)
class SetAside:
    visit: str


@dataclass(frozen=True)
class HandOver:
    visit: str


@dataclass(frozen=True)
class Thread:
    visit: str
    charms: tuple[str, ...]


@dataclass(frozen=True)
class Renew:
    ring: str
    charms: tuple[str, ...]


@dataclass(frozen=True)
class Name:
    name: str
    gender: str


@dataclass(frozen=True)
class Choose:
    visit: str
    pick: str


@dataclass(frozen=True)
class Source:
    sourcing: str


@dataclass(frozen=True)
class Unthread:
    visit: str
    charms: tuple[str, ...]


@dataclass(frozen=True)
class CallBack:
    visit: str
    layers: tuple[str, ...]


@dataclass(frozen=True)
class StayUp:
    pass


@dataclass(frozen=True)
class Burn:
    visit: str
    light: str
    wet: str | None
    cut: str | None


@dataclass(frozen=True)
class Terms:
    visit: str
    term: str


@dataclass(frozen=True)
class FindClue:
    shelf: str


type Command = (Wait | EndSlot | WaitFor | Next | Decline | Serve | Trade | Make | SetAside | HandOver | Thread | Renew | Name | Choose | Source
                | Unthread | StayUp | Terms | CallBack | Burn | FindClue)
type Payload = dict[str, object]


def to_wire(command: Command) -> tuple[str, Payload]:
    match command:
        case Wait(hours=hours):
            return "wait", {"hours": hours}
        case EndSlot():
            return "end_slot", {}
        case WaitFor(target=target):
            return "wait_for", {"target": target}
        case Next():
            return "next", {}
        case Decline(visit=visit):
            return "decline", {"visit": visit}
        case Serve(visit=visit, condition=condition, remedy=remedy):
            return "serve", {"visit": visit, "condition": condition, "remedy": remedy}
        case Trade(visit=visit):
            return "trade", {"visit": visit}
        case Make(recipe=recipe, aside=aside):
            return "make", {"recipe": recipe} if aside is None else {"recipe": recipe, "aside": aside}
        case SetAside(visit=visit):
            return "set_aside", {"visit": visit}
        case HandOver(visit=visit):
            return "hand_over", {"visit": visit}
        case Thread(visit=visit, charms=charms):
            return "thread", {"visit": visit, "charms": list(charms)}
        case Renew(ring=ring, charms=charms):
            return "renew", {"ring": ring, "charms": list(charms)}
        case Name(name=name, gender=gender):
            return "name", {"name": name, "gender": gender}
        case Choose(visit=visit, pick=pick):
            return "choose", {"visit": visit, "pick": pick}
        case Source(sourcing=sourcing):
            return "source", {"sourcing": sourcing}
        case Unthread(visit=visit, charms=charms):
            return "unthread", {"visit": visit, "charms": list(charms)}
        case CallBack(visit=visit, layers=layers):
            return "call_back", {"visit": visit, "layers": list(layers)}
        case StayUp():
            return "stay_up", {}
        case Terms(visit=visit, term=term):
            return "terms", {"visit": visit, "term": term}
        case FindClue(shelf=shelf):
            return "find_clue", {"shelf": shelf}
        case Burn(visit=visit, light=light, wet=wet, cut=cut):
            return "burn", {"visit": visit, "light": light, "wet": wet, "cut": cut}


def _int(payload: Payload, key: str) -> int:
    value = payload.get(key)
    if type(value) is not int:
        raise Refused("bad_payload")
    return value


def _str(payload: Payload, key: str) -> str:
    value = payload.get(key)
    if type(value) is not str:
        raise Refused("bad_payload")
    return value


def _maybe_str(payload: Payload, key: str) -> str | None:
    return None if key in payload and payload[key] is None else _str(payload, key)


def _is_list(x: object) -> TypeGuard[list[object]]:
    return isinstance(x, list)


def _strs(payload: Payload, key: str) -> tuple[str, ...]:
    value = payload.get(key)
    if not _is_list(value):
        raise Refused("bad_payload")
    out = tuple(x for x in value if type(x) is str)
    if len(out) != len(value):
        raise Refused("bad_payload")
    return out


_FIELDS: dict[str, tuple[frozenset[str], Callable[[Payload], Command]]] = {
    "wait": (frozenset({"hours"}), lambda p: Wait(_int(p, "hours"))),
    "end_slot": (frozenset(), lambda p: EndSlot()),
    "wait_for": (frozenset({"target"}), lambda p: WaitFor(_str(p, "target"))),
    "next": (frozenset(), lambda p: Next()),
    "decline": (frozenset({"visit"}), lambda p: Decline(_str(p, "visit"))),
    "serve": (frozenset({"visit", "condition", "remedy"}),
              lambda p: Serve(_str(p, "visit"), _str(p, "condition"), _str(p, "remedy"))),
    "trade": (frozenset({"visit"}), lambda p: Trade(_str(p, "visit"))),
    "make": (frozenset({"recipe"}), lambda p: Make(_str(p, "recipe"))),
    "set_aside": (frozenset({"visit"}), lambda p: SetAside(_str(p, "visit"))),
    "hand_over": (frozenset({"visit"}), lambda p: HandOver(_str(p, "visit"))),
    "thread": (frozenset({"visit", "charms"}), lambda p: Thread(_str(p, "visit"), _strs(p, "charms"))),
    "renew": (frozenset({"ring", "charms"}), lambda p: Renew(_str(p, "ring"), _strs(p, "charms"))),
    "name": (frozenset({"name", "gender"}), lambda p: Name(_str(p, "name"), _str(p, "gender"))),
    "choose": (frozenset({"visit", "pick"}), lambda p: Choose(_str(p, "visit"), _str(p, "pick"))),
    "source": (frozenset({"sourcing"}), lambda p: Source(_str(p, "sourcing"))),
    "unthread": (frozenset({"visit", "charms"}), lambda p: Unthread(_str(p, "visit"), _strs(p, "charms"))),
    "call_back": (frozenset({"visit", "layers"}), lambda p: CallBack(_str(p, "visit"), _strs(p, "layers"))),
    "stay_up": (frozenset(), lambda p: StayUp()),
    "terms": (frozenset({"visit", "term"}), lambda p: Terms(_str(p, "visit"), _str(p, "term"))),
    "find_clue": (frozenset({"shelf"}), lambda p: FindClue(_str(p, "shelf"))),
    "burn": (frozenset({"visit", "light", "wet", "cut"}),
             lambda p: Burn(_str(p, "visit"), _str(p, "light"), _maybe_str(p, "wet"), _maybe_str(p, "cut"))),
}
"""Each stored kind: the payload's exact keys, and how the command is built from them."""


def from_wire(kind: str, payload: Payload) -> Command:
    """The command a stored (kind, payload) names. Refused("unknown_command") for an unknown kind;
    Refused("bad_payload") for missing, extra or mistyped fields (a bool is not an int)."""
    if kind not in _FIELDS:
        raise Refused("unknown_command")
    if kind == "make" and frozenset(payload) == frozenset({"recipe", "aside"}):
        return Make(_str(payload, "recipe"), _str(payload, "aside"))
    keys, build = _FIELDS[kind]
    if frozenset(payload) != keys:
        raise Refused("bad_payload")
    return build(payload)
