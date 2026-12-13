"""Parsers for visits, scenes and the played days: one JSON-shaped value in, one frozen entry out."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from ..day import ORDER, Slot
from ..fields import Fault, at, choice, count, faults_as, flag, listed, mapping, obj, text, texts
from .error import ContentFormatError, source
from .model import LEAVE_KINDS, OWN_ONLY_KINDS, DaylightForm, Pick, Reply, Term, Visit, When
from .kinds.news_data import news_candidates
from .kinds.gated_lines import gated_lines_from_data
from .kinds.when_data import when_from_data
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
                 "credits", "terms", "stays_until", "left_with_you", "trust", "daylight", "lapses", "concludes", "goes", "promises", "harms", "hours"))
        hands_over = text(r["hands_over"], at(w, "hands_over")) if "hands_over" in r else None
        promised = texts(r["promised"], at(w, "promised"), 1) if "promised" in r else ()
        works = text(r["works"], at(w, "works")) if "works" in r else None
        asker = text(r["asker"], at(w, "asker")) if "asker" in r else None
        lets_go = text(r["lets_go"], at(w, "lets_go")) if "lets_go" in r else None
        releases = text(r["releases"], at(w, "releases")) if "releases" in r else None
        calls = text(r["calls"], at(w, "calls")) if "calls" in r else None
        forgets = text(r["forgets"], at(w, "forgets")) if "forgets" in r else None
        daylight = _daylight(r["daylight"], at(w, "daylight")) if "daylight" in r else None
        lapses = text(r["lapses"], at(w, "lapses")) if "lapses" in r else None
        night = (works, releases, calls, forgets)
        if sum(x is not None for x in (hands_over, daylight, lapses, *night)) > 1 or (lets_go is not None and any((works, releases, calls))):
            raise Fault(w, "conflicting_fields")
        stays_until = count(r["stays_until"], at(w, "stays_until")) if "stays_until" in r else None
        if stays_until is not None and calls is None:
            raise Fault(at(w, "stays_until"), "unknown_field")
        left_with_you = text(r["left_with_you"], at(w, "left_with_you")) if "left_with_you" in r else None
        if left_with_you is not None and stays_until is None:
            raise Fault(at(w, "left_with_you"), "unknown_field")
        meets = choice(r["meets"], at(w, "meets"), MEETS)
        for k in ("trust", "harms"):
            if k in r and (k == "trust") != (meets == "real_problem"):
                raise Fault(at(w, k), "unknown_field")
        if "harms" in r and r["harms"] is not True:
            raise Fault(at(w, "harms"), "bad_value")
        concludes = flag(r["concludes"], at(w, "concludes")) if "concludes" in r else False
        if concludes and any(x is not None for x in (hands_over, daylight, lapses, *night)):
            raise Fault(w, "conflicting_fields")
        if ("goes" in r or "promises" in r) and not concludes:
            raise Fault(w, "unknown_field")
        promises = choice(r["promises"], at(w, "promises"), SCENE_STEPS) if "promises" in r else None
        hours = count(r["hours"], at(w, "hours")) if "hours" in r else 0
        if hours and (concludes or any(x is not None for x in (hands_over, daylight, *night))):
            raise Fault(at(w, "hours"), "unknown_field")
        out[text(key, w)] = Reply(meets, text(r["line"], at(w, "line")), hands_over,
                                  promised, works, releases, asker=asker, lets_go=lets_go,
                                  calls=calls, forgets=forgets, lapses=lapses, daylight=daylight, stays_until=stays_until, left_with_you=left_with_you, pays=_pays(r["pays"], at(w, "pays")) if "pays" in r else (),
                                  credits=text(r["credits"], at(w, "credits")) if "credits" in r else None,
                                  trust=count(r["trust"], at(w, "trust"), 3) if "trust" in r else None,
                                  terms=_terms(r["terms"], at(w, "terms")) if "terms" in r else (), concludes=concludes,
                                  goes=flag(r["goes"], at(w, "goes")) if "goes" in r else False, promises=promises, harms="harms" in r, hours=hours)
    return out


def _daylight(data: Any, where: str) -> DaylightForm:
    o = obj(data, where, ("kind", "case"), ("miss",))
    return DaylightForm(text(o["kind"], at(where, "kind")), text(o["case"], at(where, "case")),
                        text(o["miss"], at(where, "miss")) if "miss" in o else None)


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
                        texts(p["lines"], at(w, "lines"))))
    if len({p.outcome for p in out}) < len(out):
        raise Fault(where, "bad_value")
    return tuple(out)


_FIELDS = {
    "diagnosis": ((*_COMMON, "case", "request", "on_outcome"),
                  ("opening", "guided", "due_in_days", "hangs", "when", "fixed_by_date", "leaves", "returns", "aftermath", "heavy",
                   "news", "again", "again_signs")),
    "trade": ((*_COMMON, "opening", "offers", "wants"), ("when", "leaves", "settles", "aftermath", "heavy")),
    "ask": ((*_COMMON, "opening", "picks", "on_outcome"), ("due_in_days", "hangs", "when", "unannounced", "waits_until", "second_chance_of", "fixed_by_date", "leaves",
                                                            "aftermath", "heavy", "reaction")),
}


def _waits(o: Any, where: str) -> int | None:
    """The last day an unannounced visit waits to; no other waits, since the calendar would show it."""
    if "waits_until" in o and not o.get("unannounced", False):
        raise Fault(at(where, "waits_until"), "unknown_field")
    return count(o["waits_until"], at(where, "waits_until")) if "waits_until" in o else None


def _when(o: Any, where: str) -> When | None:
    """The entry's optional `when`."""
    return when_from_data(o["when"], at(where, "when")) if "when" in o else None


def _leaves(data: Any, where: str) -> Mapping[str, str]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return MappingProxyType({choice(k, at(where, str(k)), LEAVE_KINDS): text(v, at(where, str(k))) for k, v in o.items()})


def _reaction(data: Any, where: str) -> Mapping[str, tuple[str, ...]]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return MappingProxyType({text(k, where): texts(v, at(where, str(k)), 1) for k, v in o.items()})


@faults_as(ContentFormatError)
def exits_from_data(data: Any, where: str = "exits") -> Mapping[str, tuple[str, ...]]:
    """The shared exits for each way of ending but `traded`: {kind: [line id, ...] (at least 1)}."""
    o = mapping(data, where)
    kinds = tuple(k for k in LEAVE_KINDS if k not in OWN_ONLY_KINDS)
    return MappingProxyType({choice(k, at(where, str(k)), kinds): texts(v, at(where, str(k)), 1) for k, v in o.items()})


@faults_as(ContentFormatError)
def visit_from_data(data: Any, where: str = "") -> Visit:
    head = obj(data, where, _COMMON, ("opening", "case", "request", "on_outcome", "guided", "due_in_days", "offers", "wants",
                                      "hangs", "picks", "when", "unannounced", "waits_until", "second_chance_of", "fixed_by_date", "leaves",
                                      "returns", "settles", "aftermath", "heavy", "news", "again",
                                      "again_signs", "reaction"))
    kind = choice(head["kind"], at(where, "kind"), VISIT_KINDS)
    o = obj(data, where, *_FIELDS[kind])
    opening, opening_when = gated_lines_from_data(o.get("opening", []), at(where, "opening"), 0 if kind == "diagnosis" else 1)
    request, request_when = gated_lines_from_data(o["request"], at(where, "request"), 1, 2) if "request" in o else ((), ())
    on_outcome = _replies(o["on_outcome"], at(where, "on_outcome")) if "on_outcome" in o else {}
    picks = _picks(o["picks"], at(where, "picks")) if "picks" in o else ()
    for i, p in enumerate(picks):
        if not p.lines and not (p.outcome in on_outcome and on_outcome[p.outcome].concludes):
            raise Fault(at(f"{at(where, 'picks')}[{i}]", "lines"), "bad_value")
    return Visit(
        id=text(o["id"], at(where, "id")), villager=text(o["villager"], at(where, "villager")), kind=kind, opening=opening, opening_when=opening_when,
        case=text(o["case"], at(where, "case")) if "case" in o else None,
        request=request, request_when=request_when,
        on_outcome=on_outcome,
        guided=flag(o["guided"], at(where, "guided")) if "guided" in o else False,
        due_in_days=count(o["due_in_days"], at(where, "due_in_days")) if "due_in_days" in o else None,
        offers=texts(o["offers"], at(where, "offers"), 1) if "offers" in o else (),
        wants=texts(o["wants"], at(where, "wants"), 1) if "wants" in o else (),
        source=source(o, where),
        hangs=texts(o["hangs"], at(where, "hangs"), 1) if "hangs" in o else (),
        picks=picks,
        when=_when(o, where),
        unannounced=flag(o["unannounced"], at(where, "unannounced")) if "unannounced" in o else False,
        waits_until=_waits(o, where),
        second_chance_of=text(o["second_chance_of"], at(where, "second_chance_of")) if "second_chance_of" in o else None,
        fixed_by_date=flag(o["fixed_by_date"], at(where, "fixed_by_date")) if "fixed_by_date" in o else False,
        leaves=_leaves(o["leaves"], at(where, "leaves")) if "leaves" in o else MappingProxyType({}),
        returns=text(o["returns"], at(where, "returns")) if "returns" in o else None,
        settles=flag(o["settles"], at(where, "settles")) if "settles" in o else False,
        aftermath=text(o["aftermath"], at(where, "aftermath")) if "aftermath" in o else None,
        heavy=flag(o["heavy"], at(where, "heavy")) if "heavy" in o else False,
        news=news_candidates(o["news"], at(where, "news"), last_holds=False) if "news" in o else (),
        again=texts(o["again"], at(where, "again"), 1) if "again" in o else (),
        again_signs=texts(o["again_signs"], at(where, "again_signs"), 1) if "again_signs" in o else (),
        reaction=_reaction(o["reaction"], at(where, "reaction")) if "reaction" in o else MappingProxyType({}),
    )


@faults_as(ContentFormatError)
def scene_from_data(data: Any, where: str = "") -> Scene:
    o = obj(data, where, ("id", "cast", "lines", "source"), ("when", "guides_make", "lets_go", "shows_list", "step",
                                                                     "leaves", "repeatable", "wants", "label",
                                                                     "aftermath", "heavy", "echo"))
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
                 aftermath=text(o["aftermath"], at(where, "aftermath")) if "aftermath" in o else None,
                 heavy=flag(o["heavy"], at(where, "heavy")) if "heavy" in o else False,
                 echo=flag(o["echo"], at(where, "echo")) if "echo" in o else False)


def _want(data: Any, where: str) -> Want:
    keys = ("recipe", "line", "come", "now", "later", "short", "let_go")
    o = obj(data, where, keys, ("event", "decline", "who"))
    if ("decline" in o) == ("who" in o):
        raise Fault(at(where, "who"), "conflicting_fields")
    return Want(event=text(o["event"], at(where, "event")) if "event" in o else None, **{k: text(o[k], at(where, k)) for k in keys},
                decline=text(o["decline"], at(where, "decline")) if "decline" in o else None,
                who=text(o["who"], at(where, "who")) if "who" in o else None)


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
