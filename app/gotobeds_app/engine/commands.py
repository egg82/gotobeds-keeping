"""The player's commands (the Command pattern: a save is its seed plus the log of these). Each is a frozen value; the
stored form is a kind string and a JSON-shaped payload, so a log holds no engine types.

    Wait(hours)  ("wait", {"hours": n}): spend `n` hours watching the street or sitting by the fire; 1 <= n.
    EndSlot()    ("end_slot", {}): end this slot, leaving any hours unspent, and begin the next with its full hours.
    WaitFor(target)  ("wait_for", {"target": str}): give up the rest of today and pass days until the feast or event
                 with id `target` next begins; any string is a valid payload (`apply` refuses an unknown one).
    Next()       ("next", {}): let the beat at the counter go without acting on it (`counter/visits.py`).
    Serve(visit, condition, remedy)  ("serve", {"visit": str, "condition": str, "remedy": str}): commit a diagnosis
                 for the visit at the counter or an open commission: the case condition and remedy chosen.
    Trade(visit)  ("trade", {"visit": str}): take the trade the visitor at the counter offers.
    Make(recipe)  ("make", {"recipe": str}): make a known remedy at the front counter from stock (`make.py`).
    HandOver(visit)  ("hand_over", {"visit": str}): hand an owed commission its remedy from stock (`counter/visits.py`).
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
Payload strings may be any string; `apply` refuses ids it does not know.
"""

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


type Command = (Wait | EndSlot | WaitFor | Next | Serve | Trade | Make | HandOver | Thread | Renew | Name | Choose | Source
                | Unthread | StayUp | Terms | CallBack | Burn)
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
        case Serve(visit=visit, condition=condition, remedy=remedy):
            return "serve", {"visit": visit, "condition": condition, "remedy": remedy}
        case Trade(visit=visit):
            return "trade", {"visit": visit}
        case Make(recipe=recipe):
            return "make", {"recipe": recipe}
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


def from_wire(kind: str, payload: Payload) -> Command:
    """The command a stored (kind, payload) names. Refused("unknown_command") for an unknown kind;
    Refused("bad_payload") for missing, extra or mistyped fields (a bool is not an int)."""
    if kind == "wait":
        if set(payload) != {"hours"}:
            raise Refused("bad_payload")
        return Wait(_int(payload, "hours"))
    if kind == "end_slot":
        if payload:
            raise Refused("bad_payload")
        return EndSlot()
    if kind == "wait_for":
        if set(payload) != {"target"}:
            raise Refused("bad_payload")
        return WaitFor(_str(payload, "target"))
    if kind == "next":
        if payload:
            raise Refused("bad_payload")
        return Next()
    if kind == "serve":
        if set(payload) != {"visit", "condition", "remedy"}:
            raise Refused("bad_payload")
        return Serve(_str(payload, "visit"), _str(payload, "condition"), _str(payload, "remedy"))
    if kind == "trade":
        if set(payload) != {"visit"}:
            raise Refused("bad_payload")
        return Trade(_str(payload, "visit"))
    if kind == "make":
        if set(payload) != {"recipe"}:
            raise Refused("bad_payload")
        return Make(_str(payload, "recipe"))
    if kind == "hand_over":
        if set(payload) != {"visit"}:
            raise Refused("bad_payload")
        return HandOver(_str(payload, "visit"))
    if kind == "thread":
        if set(payload) != {"visit", "charms"}:
            raise Refused("bad_payload")
        return Thread(_str(payload, "visit"), _strs(payload, "charms"))
    if kind == "renew":
        if set(payload) != {"ring", "charms"}:
            raise Refused("bad_payload")
        return Renew(_str(payload, "ring"), _strs(payload, "charms"))
    if kind == "name":
        if set(payload) != {"name", "gender"}:
            raise Refused("bad_payload")
        return Name(_str(payload, "name"), _str(payload, "gender"))
    if kind == "choose":
        if set(payload) != {"visit", "pick"}:
            raise Refused("bad_payload")
        return Choose(_str(payload, "visit"), _str(payload, "pick"))
    if kind == "source":
        if set(payload) != {"sourcing"}:
            raise Refused("bad_payload")
        return Source(_str(payload, "sourcing"))
    if kind == "unthread":
        if set(payload) != {"visit", "charms"}:
            raise Refused("bad_payload")
        return Unthread(_str(payload, "visit"), _strs(payload, "charms"))
    if kind == "call_back":
        if set(payload) != {"visit", "layers"}:
            raise Refused("bad_payload")
        return CallBack(_str(payload, "visit"), _strs(payload, "layers"))
    if kind == "stay_up":
        if payload:
            raise Refused("bad_payload")
        return StayUp()
    if kind == "terms":
        if set(payload) != {"visit", "term"}:
            raise Refused("bad_payload")
        return Terms(_str(payload, "visit"), _str(payload, "term"))
    if kind == "burn":
        if set(payload) != {"visit", "light", "wet", "cut"}:
            raise Refused("bad_payload")
        return Burn(_str(payload, "visit"), _str(payload, "light"), _maybe_str(payload, "wet"), _maybe_str(payload, "cut"))
    raise Refused("unknown_command")
