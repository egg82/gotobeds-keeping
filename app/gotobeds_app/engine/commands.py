"""The player's commands (the Command pattern: a save is its seed plus the log of these). Each is a frozen value; the
stored form is a kind string and a JSON-shaped payload, so a log holds no engine types.

    Wait(hours)  ("wait", {"hours": n}): spend `n` hours watching the street or sitting by the fire; 1 <= n.
    EndSlot()    ("end_slot", {}): end this slot, leaving any hours unspent, and begin the next with its full hours.
"""

from dataclasses import dataclass

from .errors import Refused


@dataclass(frozen=True)
class Wait:
    hours: int


@dataclass(frozen=True)
class EndSlot:
    pass


type Command = Wait | EndSlot
type Payload = dict[str, object]


def to_wire(command: Command) -> tuple[str, Payload]:
    match command:
        case Wait(hours=hours):
            return "wait", {"hours": hours}
        case EndSlot():
            return "end_slot", {}


def _int(payload: Payload, key: str) -> int:
    value = payload.get(key)
    if type(value) is not int:
        raise Refused("bad_payload")
    return value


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
    raise Refused("unknown_command")
