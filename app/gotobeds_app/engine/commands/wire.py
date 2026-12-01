"""The stored form of a command: `to_wire` and `from_wire` (the kinds and payloads are listed in `types.py`)."""

from typing import TypeGuard

from ..errors import Refused
from .types import (Burn, CallBack, Choose, Command, EndSlot, FindClue, HandOver, Make, Name, Next, Payload, Renew, Serve, Source, StayUp,
                    Terms, Thread, Trade, Unthread, Wait, WaitFor)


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
    if kind == "find_clue":
        if set(payload) != {"shelf"}:
            raise Refused("bad_payload")
        return FindClue(_str(payload, "shelf"))
    raise Refused("unknown_command")
