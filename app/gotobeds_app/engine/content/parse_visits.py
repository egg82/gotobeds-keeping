"""Parsers for visits, scenes and the played days: one JSON-shaped value in, one frozen entry out."""

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import Any

from ..day import ORDER, Slot
from ..fields import Fault, at, choice, count, faults_as, flag, listed, mapping, obj, text, texts
from .error import ContentFormatError, source
from .model import LEAVE_KINDS, OWN_ONLY_KINDS, DaylightForm, Pick, Reply, Term, Visit, When
from .model_days import SCENE_STEPS, Days, PlayedDay, Riding, Scene, Unplaced, Want

VISIT_KINDS = ("diagnosis", "trade", "ask")
MEETS = ("real_problem", "request", "neither")
_COMMON = ("id", "villager", "kind", "source")


def _replies(data: Any, where: str) -> dict[str, Reply]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    out: dict[str, Reply] = {}
    for key, value in o.items():
        w = at(where, str(key))
        r = obj(value, w, ("meets", "line"),
                ("hands_over", "promised", "works", "releases", "calls", "forgets", "asker", "lets_go", "pays",
                 "credits", "terms", "stays_until", "trust", "daylight"))
        hands_over = text(r["hands_over"], at(w, "hands_over")) if "hands_over" in r else None
        promised = texts(r["promised"], at(w, "promised"), 1) if "promised" in r else ()
        works = text(r["works"], at(w, "works")) if "works" in r else None
        asker = text(r["asker"], at(w, "asker")) if "asker" in r else None
        lets_go = text(r["lets_go"], at(w, "lets_go")) if "lets_go" in r else None
        releases = text(r["releases"], at(w, "releases")) if "releases" in r else None
        calls = text(r["calls"], at(w, "calls")) if "calls" in r else None
        forgets = text(r["forgets"], at(w, "forgets")) if "forgets" in r else None
        daylight = _daylight(r["daylight"], at(w, "daylight")) if "daylight" in r else None
        night = (works, releases, calls, forgets)
        if sum(x is not None for x in (hands_over, daylight, *night)) > 1 or (lets_go is not None and any((works, releases, calls))):
            raise Fault(w, "conflicting_fields")
        stays_until = count(r["stays_until"], at(w, "stays_until")) if "stays_until" in r else None
        if stays_until is not None and calls is None:
            raise Fault(at(w, "stays_until"), "unknown_field")
        meets = choice(r["meets"], at(w, "meets"), MEETS)
        if "trust" in r and meets != "real_problem":
            raise Fault(at(w, "trust"), "unknown_field")
        out[text(key, w)] = Reply(meets, text(r["line"], at(w, "line")), hands_over,
                                  promised, works, releases, asker=asker, lets_go=lets_go,
                                  calls=calls, forgets=forgets, daylight=daylight, stays_until=stays_until, pays=_pays(r["pays"], at(w, "pays")) if "pays" in r else (),
                                  credits=text(r["credits"], at(w, "credits")) if "credits" in r else None,
                                  trust=count(r["trust"], at(w, "trust"), 3) if "trust" in r else None,
                                  terms=_terms(r["terms"], at(w, "terms")) if "terms" in r else ())
    return out


def _daylight(data: Any, where: str) -> DaylightForm:
    o = obj(data, where, ("kind", "case"))
    return DaylightForm(text(o["kind"], at(where, "kind")), text(o["case"], at(where, "case")))


def _pays(data: Any, where: str) -> tuple[tuple[str, int], ...]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return tuple((text(k, at(where, str(k))), count(v, at(where, str(k)))) for k, v in o.items())


TERM_KINDS = ("rarity", "secret", "nothing")


def _term(data: Any, where: str) -> Term:
    t = obj(data, where, ("id", "kind", "name", "line"), ("brings", "trust"))
    kind = choice(t["kind"], at(where, "kind"), TERM_KINDS)
    if (kind == "rarity") != ("brings" in t):
        raise Fault(at(where, "brings"), "missing_field" if kind == "rarity" else "unknown_field")
    return Term(text(t["id"], at(where, "id")), kind, text(t["name"], at(where, "name")), text(t["line"], at(where, "line")),
                _pays(t["brings"], at(where, "brings")) if "brings" in t else (),
                texts(t["trust"], at(where, "trust"), 1) if "trust" in t else ())


def _terms(data: Any, where: str) -> tuple[Term, ...]:
    out = tuple(_term(v, f"{where}[{i}]") for i, v in enumerate(listed(data, where, 2)))
    if len({t.id for t in out}) < len(out) or sum(t.kind == "nothing" for t in out) != 1:
        raise Fault(where, "bad_value")
    return out


def _picks(data: Any, where: str) -> tuple[Pick, ...]:
    out: list[Pick] = []
    for i, value in enumerate(listed(data, where, 1)):
        w = f"{where}[{i}]"
        p = obj(value, w, ("outcome", "name", "lines"))
        out.append(Pick(text(p["outcome"], at(w, "outcome")), text(p["name"], at(w, "name")),
                        texts(p["lines"], at(w, "lines"), 1)))
    if len({p.outcome for p in out}) < len(out):
        raise Fault(where, "bad_value")
    return tuple(out)


_FIELDS = {
    "diagnosis": ((*_COMMON, "case", "request", "on_outcome"),
                  ("opening", "guided", "due_in_days", "hangs", "when", "fixed_by_date", "leaves", "returns", "aftermath")),
    "trade": ((*_COMMON, "opening", "offers", "wants"), ("when", "leaves", "settles", "aftermath")),
    "ask": ((*_COMMON, "opening", "picks", "on_outcome"), ("due_in_days", "hangs", "when", "unannounced", "second_chance_of", "fixed_by_date", "leaves",
                                                            "aftermath")),
}


def _when(o: Any, where: str) -> When | None:
    """The entry's optional `when`."""
    return when_from_data(o["when"], at(where, "when")) if "when" in o else None


CONDITION_KEYS = ("beat", "trust", "hold", "asked", "terms", "ending", "door", "fiction", "way", "ring", "heavier", "fate", "returned", "slept", "clue")


def _condition(data: Any, here: str) -> When:
    w = obj(data, here, ("is",), CONDITION_KEYS)
    named = [k for k in CONDITION_KEYS if k in w]
    if len(named) != 1:
        raise Fault(here, "conflicting_fields")
    states = texts(w["is"], at(here, "is"), 1)
    if named[0] == "heavier":
        return When(None, states, heavier=texts(w["heavier"], at(here, "heavier")))
    on = text(w[named[0]], at(here, named[0]))
    if named[0] == "beat":
        return When(on, states)
    if named[0] == "trust":
        return When(None, states, trust=on)
    if named[0] == "terms":
        return When(None, states, terms=on)
    if named[0] == "ending":
        return When(None, states, ending=on)
    if named[0] == "door":
        return When(None, states, door=on)
    if named[0] == "fiction":
        return When(None, states, fiction=on)
    if named[0] == "way":
        return When(None, states, way=on)
    if named[0] == "ring":
        return When(None, states, ring=on)
    if named[0] == "fate":
        return When(None, states, fate=on)
    if named[0] == "returned":
        return When(None, states, returned=on)
    if named[0] == "slept":
        return When(None, states, slept=on)
    if named[0] == "clue":
        return When(None, states, clue=on)
    return When(None, states, hold=on) if named[0] == "hold" else When(None, states, asked=on)


def when_from_data(data: Any, here: str) -> When:
    """A `when`: one condition (a beat's state, a patron's trust band, a band of the marsh's hold, a villager's asking,
    a patron's last terms, the ending's colouring, the patron at its door, the colouring of whichever ending carries a
    fiction, how far a patron's way has come, where a ring stands, which of a pair of costs was paid more often, or
    which list entry met a patron's fate), or a list of them that must all hold."""
    if not isinstance(data, list):
        return _condition(data, here)
    first, *rest = (_condition(c, f"{here}[{i}]") for i, c in enumerate(listed(data, here, 1)))
    return replace(first, also=tuple(rest))


def _leaves(data: Any, where: str) -> Mapping[str, str]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return MappingProxyType({choice(k, at(where, str(k)), LEAVE_KINDS): text(v, at(where, str(k))) for k, v in o.items()})


@faults_as(ContentFormatError)
def exits_from_data(data: Any, where: str = "exits") -> Mapping[str, tuple[str, ...]]:
    """The shared exits for each way of ending but `traded`: {kind: [line id, ...] (at least 1)}."""
    o = mapping(data, where)
    kinds = tuple(k for k in LEAVE_KINDS if k not in OWN_ONLY_KINDS)
    return MappingProxyType({choice(k, at(where, str(k)), kinds): texts(v, at(where, str(k)), 1) for k, v in o.items()})


@faults_as(ContentFormatError)
def visit_from_data(data: Any, where: str = "") -> Visit:
    head = obj(data, where, _COMMON, ("opening", "case", "request", "on_outcome", "guided", "due_in_days", "offers", "wants",
                                      "hangs", "picks", "when", "unannounced", "second_chance_of", "fixed_by_date", "leaves",
                                      "returns", "settles", "aftermath"))
    kind = choice(head["kind"], at(where, "kind"), VISIT_KINDS)
    o = obj(data, where, *_FIELDS[kind])
    opening = texts(o.get("opening", []), at(where, "opening"), 0 if kind == "diagnosis" else 1)
    return Visit(
        id=text(o["id"], at(where, "id")), villager=text(o["villager"], at(where, "villager")), kind=kind, opening=opening,
        case=text(o["case"], at(where, "case")) if "case" in o else None,
        request=texts(o["request"], at(where, "request"), 1) if "request" in o else (),
        on_outcome=_replies(o["on_outcome"], at(where, "on_outcome")) if "on_outcome" in o else {},
        guided=flag(o["guided"], at(where, "guided")) if "guided" in o else False,
        due_in_days=count(o["due_in_days"], at(where, "due_in_days")) if "due_in_days" in o else None,
        offers=texts(o["offers"], at(where, "offers"), 1) if "offers" in o else (),
        wants=texts(o["wants"], at(where, "wants"), 1) if "wants" in o else (),
        source=source(o, where),
        hangs=texts(o["hangs"], at(where, "hangs"), 1) if "hangs" in o else (),
        picks=_picks(o["picks"], at(where, "picks")) if "picks" in o else (),
        when=_when(o, where),
        unannounced=flag(o["unannounced"], at(where, "unannounced")) if "unannounced" in o else False,
        second_chance_of=text(o["second_chance_of"], at(where, "second_chance_of")) if "second_chance_of" in o else None,
        fixed_by_date=flag(o["fixed_by_date"], at(where, "fixed_by_date")) if "fixed_by_date" in o else False,
        leaves=_leaves(o["leaves"], at(where, "leaves")) if "leaves" in o else MappingProxyType({}),
        returns=text(o["returns"], at(where, "returns")) if "returns" in o else None,
        settles=flag(o["settles"], at(where, "settles")) if "settles" in o else False,
        aftermath=text(o["aftermath"], at(where, "aftermath")) if "aftermath" in o else None,
    )


@faults_as(ContentFormatError)
def scene_from_data(data: Any, where: str = "") -> Scene:
    o = obj(data, where, ("id", "cast", "lines", "source"), ("when", "guides_make", "lets_go", "shows_list", "step",
                                                                     "leaves", "repeatable", "wants", "label",
                                                                     "aftermath"))
    if ("label" in o) != (o.get("step") == "keep_label"):
        raise Fault(at(where, "label"), "bad_value")
    return Scene(text(o["id"], at(where, "id")), texts(o["cast"], at(where, "cast")), texts(o["lines"], at(where, "lines")),
                 source(o, where), _when(o, where),
                 text(o["guides_make"], at(where, "guides_make")) if "guides_make" in o else None,
                 text(o["lets_go"], at(where, "lets_go")) if "lets_go" in o else None,
                 flag(o["shows_list"], at(where, "shows_list")) if "shows_list" in o else False,
                 choice(o["step"], at(where, "step"), SCENE_STEPS) if "step" in o else None,
                 text(o["label"], at(where, "label")) if "label" in o else None,
                 text(o["leaves"], at(where, "leaves")) if "leaves" in o else None,
                 flag(o["repeatable"], at(where, "repeatable")) if "repeatable" in o else False,
                 wants=_want(o["wants"], at(where, "wants")) if "wants" in o else None,
                 aftermath=text(o["aftermath"], at(where, "aftermath")) if "aftermath" in o else None)


def _want(data: Any, where: str) -> Want:
    keys = ("recipe", "event", "line", "come", "now", "later", "short", "let_go", "decline")
    o = obj(data, where, keys, ())
    return Want(*(text(o[k], at(where, k)) for k in keys))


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
            ("day", "after", "ends_arc", "skip_line", "customers", "customers_ask", "quiet"))
    day = _day(o, where, earlier)
    beats: dict[Slot, tuple[str, ...]] = {s: texts(o[s.value], at(where, s.value)) for s in ORDER}
    ends_arc = flag(o["ends_arc"], at(where, "ends_arc")) if "ends_arc" in o else False
    skip_line = text(o["skip_line"], at(where, "skip_line")) if "skip_line" in o else None
    return PlayedDay(day, beats, ends_arc, source(o, where), skip_line, _customers(o.get("customers"), at(where, "customers")),
                     choice(o["customers_ask"], at(where, "customers_ask"), ASKS) if "customers_ask" in o else None,
                     flag(o["quiet"], at(where, "quiet")) if "quiet" in o else False)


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
