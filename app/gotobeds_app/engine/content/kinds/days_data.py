"""Parser for the `days` table: the played days, the unplaced beats and the scenes riding along."""

from typing import Any

from ...day import ORDER, Slot
from ...fields import Fault, at, choice, count, faults_as, flag, listed, obj, text, texts
from ..error import ContentFormatError, source
from ..model_days import Days, PlayedDay, Riding, Unplaced


def _day(o: Any, where: str, earlier: tuple[PlayedDay, ...]) -> int:
    """The played day's `day`, or the day `after.days` past the earlier played day that places `after.beat`."""
    if "day" in o and "after" in o:
        raise Fault(where, "conflicting_fields")
    if "day" in o:
        return count(o["day"], at(where, "day"))
    if "after" not in o:
        raise Fault(at(where, "day"), "missing_field")
    aw = at(where, "after")
    a = obj(o["after"], aw, ("beat", "days"))
    beat, days = text(a["beat"], at(aw, "beat")), count(a["days"], at(aw, "days"))
    anchor = next((d for d in earlier if any(beat in beats for beats in d.beats.values())), None)
    if anchor is None:
        raise Fault(at(aw, "beat"), "bad_value")
    return anchor.day + days


def _played(data: Any, where: str, earlier: tuple[PlayedDay, ...]) -> PlayedDay:
    o = obj(data, where, (*(s.value for s in ORDER), "source"),
            ("day", "after", "ends_arc", "skip_line", "customers", "customers_ask", *_FLAGS))
    day = _day(o, where, earlier)
    beats: dict[Slot, tuple[str, ...]] = {s: texts(o[s.value], at(where, s.value)) for s in ORDER}
    ends_arc = flag(o["ends_arc"], at(where, "ends_arc")) if "ends_arc" in o else False
    skip_line = text(o["skip_line"], at(where, "skip_line")) if "skip_line" in o else None
    return PlayedDay(day, beats, ends_arc, source(o, where), skip_line, _customers(o.get("customers"), at(where, "customers")),
                     choice(o["customers_ask"], at(where, "customers_ask"), ASKS) if "customers_ask" in o else None,
                     **{k: flag(o[k], at(where, k)) for k in _FLAGS if k in o})


_FLAGS = ("quiet", "echo_pair", "event_hold")
ASKS = ("wrong",)
"""What a played day's `customers_ask` may say: only that its customers ask for the wrong remedy."""


def _customers(data: Any, where: str) -> dict[Slot, int]:
    """A played day's `customers`: how many come in each front-room slot named, each at least 1."""
    if data is None:
        return {}
    o = obj(data, where, (), (Slot.MORNING.value, Slot.AFTERNOON.value))
    return {Slot(k): count(v, at(where, k), 1) for k, v in o.items()}


def _unplaced(data: Any, where: str) -> Unplaced:
    o = obj(data, where, ("beat", "week", "source"))
    return Unplaced(text(o["beat"], at(where, "beat")), count(o["week"], at(where, "week")), source(o, where))


def _riding(data: Any, where: str) -> Riding:
    o = obj(data, where, ("scene",), ("villager",))
    return Riding(text(o["scene"], at(where, "scene")), text(o["villager"], at(where, "villager")) if "villager" in o else None)


@faults_as(ContentFormatError)
def days_from_data(data: Any, where: str = "") -> Days:
    o = obj(data, where, ("played", "unplaced"), ("riding",))
    pw, uw = at(where, "played"), at(where, "unplaced")
    played: tuple[PlayedDay, ...] = ()
    for i, d in enumerate(listed(o["played"], pw)):
        played += (_played(d, f"{pw}[{i}]", played),)
    for i in range(1, len(played)):
        if played[i].day <= played[i - 1].day:
            raise Fault(f"{pw}[{i}].day", "bad_value")
    riding = tuple(_riding(r, f"{at(where, 'riding')}[{i}]") for i, r in enumerate(listed(o.get("riding", []), at(where, "riding"))))
    return Days(played, tuple(_unplaced(u, f"{uw}[{i}]") for i, u in enumerate(listed(o["unplaced"], uw))), riding)
