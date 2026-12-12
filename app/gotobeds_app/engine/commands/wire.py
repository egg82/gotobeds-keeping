"""A command's stored form: a kind string and a JSON-shaped payload (`__init__.py` lists each). `from_wire` is the only
way a stored command becomes one, so a log holds no engine types."""

from collections.abc import Callable
from typing import TypeGuard

from . import (Burn, CallBack, Choose, Command, Daylight, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, LetItGo, Make, Name, Next, Payload,
                       MoveAside, Renew, Serve, SetAside, Source, StayUp, Terms, Thread, Trade, Unthread, Wait, WaitFor)
from ..errors import Refused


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
        case LetItGo(visit=visit):
            return "let_it_go", {"visit": visit}
        case Serve(visit=visit, condition=condition, remedy=remedy):
            return "serve", {"visit": visit, "condition": condition, "remedy": remedy}
        case Trade(visit=visit):
            return "trade", {"visit": visit}
        case Make(recipe=recipe, aside=aside):
            return "make", {"recipe": recipe} if aside is None else {"recipe": recipe, "aside": aside}
        case SetAside(visit=visit):
            return "set_aside", {"visit": visit}
        case MoveAside(visit=visit, source=source):
            return "move_aside", {"visit": visit, "source": source}
        case HandOver(visit=visit):
            return "hand_over", {"visit": visit}
        case Thread(visit=visit, charms=charms):
            return "thread", {"visit": visit, "charms": list(charms)}
        case Renew(ring=ring):
            return "renew", {"ring": ring}
        case Name(name=name, gender=gender, introduce=introduce):
            return "name", {"name": name, "gender": gender} if introduce is None else {"name": name, "gender": gender, "introduce": introduce}
        case Choose(visit=visit, pick=pick):
            return "choose", {"visit": visit, "pick": pick}
        case Source(sourcing=sourcing, pays=pays):
            return "source", {"sourcing": sourcing} if pays is None else {"sourcing": sourcing, "pays": pays}
        case Unthread(visit=visit, charms=charms):
            return "unthread", {"visit": visit, "charms": list(charms)}
        case CallBack(visit=visit, layers=layers):
            return "call_back", {"visit": visit, "layers": list(layers)}
        case Daylight(visit=visit, plan=plan):
            return "daylight", {"visit": visit, "plan": list(plan)}
        case StayUp():
            return "stay_up", {}
        case Terms(visit=visit, term=term):
            return "terms", {"visit": visit, "term": term}
        case FindClue(shelf=shelf):
            return "find_clue", {"shelf": shelf}
        case Introduce(intro=intro):
            return "introduce", {"intro": intro}
        case IntroduceShop(on=on):
            return "introduce_shop", {"on": on}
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


def _bool(payload: Payload, key: str) -> bool:
    value = payload.get(key)
    if type(value) is not bool:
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
    "let_it_go": (frozenset({"visit"}), lambda p: LetItGo(_str(p, "visit"))),
    "serve": (frozenset({"visit", "condition", "remedy"}),
              lambda p: Serve(_str(p, "visit"), _str(p, "condition"), _str(p, "remedy"))),
    "trade": (frozenset({"visit"}), lambda p: Trade(_str(p, "visit"))),
    "make": (frozenset({"recipe"}), lambda p: Make(_str(p, "recipe"))),
    "set_aside": (frozenset({"visit"}), lambda p: SetAside(_str(p, "visit"))),
    "move_aside": (frozenset({"visit", "source"}), lambda p: MoveAside(_str(p, "visit"), _str(p, "source"))),
    "hand_over": (frozenset({"visit"}), lambda p: HandOver(_str(p, "visit"))),
    "thread": (frozenset({"visit", "charms"}), lambda p: Thread(_str(p, "visit"), _strs(p, "charms"))),
    "renew": (frozenset({"ring"}), lambda p: Renew(_str(p, "ring"))),
    "name": (frozenset({"name", "gender"}), lambda p: Name(_str(p, "name"), _str(p, "gender"))),
    "choose": (frozenset({"visit", "pick"}), lambda p: Choose(_str(p, "visit"), _str(p, "pick"))),
    "source": (frozenset({"sourcing"}), lambda p: Source(_str(p, "sourcing"))),
    "unthread": (frozenset({"visit", "charms"}), lambda p: Unthread(_str(p, "visit"), _strs(p, "charms"))),
    "call_back": (frozenset({"visit", "layers"}), lambda p: CallBack(_str(p, "visit"), _strs(p, "layers"))),
    "daylight": (frozenset({"visit", "plan"}), lambda p: Daylight(_str(p, "visit"), _strs(p, "plan"))),
    "bottle": (frozenset({"visit", "layers"}), lambda p: Daylight(_str(p, "visit"), _strs(p, "layers"))),
    "stay_up": (frozenset(), lambda p: StayUp()),
    "terms": (frozenset({"visit", "term"}), lambda p: Terms(_str(p, "visit"), _str(p, "term"))),
    "find_clue": (frozenset({"shelf"}), lambda p: FindClue(_str(p, "shelf"))),
    "introduce": (frozenset({"intro"}), lambda p: Introduce(_str(p, "intro"))),
    "introduce_shop": (frozenset({"on"}), lambda p: IntroduceShop(_bool(p, "on"))),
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
    if kind == "source" and frozenset(payload) == frozenset({"sourcing", "pays"}):
        return Source(_str(payload, "sourcing"), _str(payload, "pays"))
    if kind == "name" and frozenset(payload) == frozenset({"name", "gender", "introduce"}):
        return Name(_str(payload, "name"), _str(payload, "gender"), _bool(payload, "introduce"))
    keys, build = _FIELDS[kind]
    if frozenset(payload) != keys:
        raise Refused("bad_payload")
    return build(payload)
