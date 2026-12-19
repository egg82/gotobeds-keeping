"""Parsers for villagers, ingredients, counter remedies, recipes, sourcing, lines and rumours: one JSON-shaped dict in,
one frozen entry out."""

from collections.abc import Mapping
from typing import Any

from ..calendar import WEEKDAYS
from ..day import ORDER, Slot
from ..fields import Fault, at, choice, count, faults_as, flag, listed, mapping, obj, text, texts
from ..marsh.posts import BACK_STEP, FAR_POST
from .error import ContentFormatError, source
from .model import Line, Piece, Span, Villager
from .model_days import Rumour
from .kinds.news_data import speaker_news
from .model_stock import CounterRemedy, Ingredient, Recipe, Sourcing, Supply

ROLES = ("patron", "regular", "keeper")
SUPPLY_KINDS = ("herb_bed", "event", "trade", "forage")
SUPPLY_REF = {"herb_bed": None, "event": "event", "trade": "villager", "forage": "villager"}
SOURCING_KINDS = ("herb_bed", "event", "forage")
"""The supply kinds a sourcing may come from; trades come as visits."""
MOODS = ("neutral", "glad", "worried", "sheepish", "cross")
BACKDROPS = ("counter", "window", "front", "step")
"""The counter itself; the causeway through the window; the shop's front seen from outside, its door standing open; the
causeway from the back door, with its step in the foreground."""
SHOWN_POSTS: dict[str, range] = {"counter": range(0), "front": range(0), "window": range(BACK_STEP + 1, FAR_POST + 1),
                                 "step": range(BACK_STEP, FAR_POST + 1)}
"""The posts each backdrop can stand a figure at: the window never sees the back step."""
LIGHTS = ("dawn", "four_am", "dusk", "lamp")
HANDS = ("ebba",)
"""Whose hand a line may be written in: Ebba's, the slanted face and violet ink of her notes (owner, on #758)."""
PIECE_KINDS = ("feature", "condition", "remedy")
CUES = ("yawn", "door", "back_door")
FILLS = ("visitor", "due", "count", "weekday", "first", "last", "feast", "when", "given", "name", "item", "item_before", "pays", "good", "remedy", "who", "other", "slot")
AUTHORS = ("ebba", "you")
YOU = ("address", "subject", "object", "possessive")


@faults_as(ContentFormatError)
def villager_from_data(data: Any, where: str = "") -> Villager:
    o = obj(data, where, ("id", "name", "role", "source"), ("portrait", "arrival", "news", "called"))
    portrait = text(o["portrait"], at(where, "portrait")) if "portrait" in o else None
    arrival = texts(o["arrival"], at(where, "arrival"), 1) if "arrival" in o else ()
    return Villager(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")),
                    choice(o["role"], at(where, "role"), ROLES), portrait, source(o, where), arrival,
                    speaker_news(o["news"], at(where, "news")) if "news" in o else (),
                    text(o["called"], at(where, "called")) if "called" in o else None)


def _supply(data: Any, where: str) -> Supply:
    head = obj(data, where, ("kind",), ("event", "villager"))
    kind = choice(head["kind"], at(where, "kind"), SUPPLY_KINDS)
    ref_key = SUPPLY_REF[kind]
    o = obj(data, where, ("kind",) if ref_key is None else ("kind", ref_key))
    return Supply(kind, None if ref_key is None else text(o[ref_key], at(where, ref_key)))


@faults_as(ContentFormatError)
def ingredient_from_data(data: Any, where: str = "") -> Ingredient:
    o = obj(data, where, ("id", "name", "from", "source"), ("kept", "on_hand", "icon", "tags", "rare", "said"))
    rare = count(o["rare"], at(where, "rare")) if "rare" in o else None
    if (rare is not None) != ("said" in o):
        raise Fault(at(where, "said"), "missing_field" if rare is not None else "unknown_field")
    supplies = tuple(_supply(s, f"{at(where, 'from')}[{i}]") for i, s in enumerate(listed(o["from"], at(where, "from"), 1)))
    return Ingredient(
        id=text(o["id"], at(where, "id")), name=text(o["name"], at(where, "name")), supplies=supplies,
        kept=flag(o["kept"], at(where, "kept")) if "kept" in o else False,
        on_hand=count(o["on_hand"], at(where, "on_hand"), 0) if "on_hand" in o else 0,
        icon=text(o["icon"], at(where, "icon")) if "icon" in o else None, source=source(o, where),
        tags=texts(o["tags"], at(where, "tags"), 1) if "tags" in o else (),
        rare=rare, said=text(o["said"], at(where, "said")) if "said" in o else None,
    )


@faults_as(ContentFormatError)
def remedy_from_data(data: Any, where: str = "") -> CounterRemedy:
    o = obj(data, where, ("id", "name", "source"), ("on_hand", "icon", "label", "noun"))
    on_hand = count(o["on_hand"], at(where, "on_hand"), 0) if "on_hand" in o else 0
    icon = text(o["icon"], at(where, "icon")) if "icon" in o else None
    label = text(o["label"], at(where, "label")) if "label" in o else None
    noun = text(o["noun"], at(where, "noun")) if "noun" in o else None
    return CounterRemedy(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), on_hand, icon, source(o, where), label, noun)


def _inputs(data: Any, where: str) -> tuple[tuple[str, int], ...]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return tuple((text(k, at(where, str(k))), count(v, at(where, str(k)))) for k, v in o.items())


def _hours(data: Any, where: str) -> tuple[int, ...]:
    """Hours by times made: a list of ints >= 1 that never rises, or one int standing for a list of one."""
    if isinstance(data, list):
        out = tuple(count(x, f"{where}[{i}]") for i, x in enumerate(listed(data, where, 1)))
        for i in range(1, len(out)):
            if out[i] > out[i - 1]:
                raise Fault(f"{where}[{i}]", "bad_value")
        return out
    return (count(data, where),)


def _known_from(data: Any, where: str, placed: Mapping[str, tuple[int, Slot]]) -> tuple[int, Slot]:
    """A recipe's `known_from`: its day and slot, or the day and slot a played day places its `beat` in."""
    if isinstance(data, Mapping) and "beat" in data:
        beat = text(obj(data, where, ("beat",))["beat"], at(where, "beat"))
        if beat not in placed:
            raise Fault(at(where, "beat"), "bad_value")
        return placed[beat]
    known = obj(data, where, ("day", "slot"))
    return count(known["day"], at(where, "day")), Slot(choice(known["slot"], at(where, "slot"), tuple(s.value for s in ORDER)))


@faults_as(ContentFormatError)
def recipe_from_data(data: Any, where: str = "", placed: Mapping[str, tuple[int, Slot]] | None = None) -> Recipe:
    """`placed`: the day and slot each beat on a played day is placed in, for a `known_from` keyed on a beat."""
    o = obj(data, where, ("id", "inputs", "hours", "makes", "known_from", "source"), ("unchanged", "author"))
    known_day, known_slot = _known_from(o["known_from"], at(where, "known_from"), placed or {})
    return Recipe(
        id=text(o["id"], at(where, "id")), inputs=_inputs(o["inputs"], at(where, "inputs")),
        hours=_hours(o["hours"], at(where, "hours")), makes=text(o["makes"], at(where, "makes")),
        unchanged=text(o["unchanged"], at(where, "unchanged")) if "unchanged" in o else None,
        known_day=known_day, known_slot=known_slot, source=source(o, where),
        author=choice(o["author"], at(where, "author"), AUTHORS) if "author" in o else "ebba",
    )


@faults_as(ContentFormatError)
def sourcing_from_data(data: Any, where: str = "") -> Sourcing:
    o = obj(data, where, ("id", "name", "from", "hours", "brings", "source"), ("wants", "arrives_in_days", "verb", "cap"))
    supply = _supply(o["from"], at(where, "from"))
    if supply.kind not in SOURCING_KINDS:
        raise Fault(at(at(where, "from"), "kind"), "bad_value")
    if "cap" in o and o.get("arrives_in_days", 0) != 0:
        raise Fault(at(where, "cap"), "bad_value")
    wants = tuple(text(x, f"{at(where, 'wants')}[{i}]") for i, x in enumerate(listed(o["wants"], at(where, "wants"), 1))) \
        if "wants" in o else ()
    return Sourcing(id=text(o["id"], at(where, "id")), name=text(o["name"], at(where, "name")), supply=supply,
                    hours=count(o["hours"], at(where, "hours")), brings=_inputs(o["brings"], at(where, "brings")),
                    wants=wants, source=source(o, where),
                    arrives_in_days=count(o["arrives_in_days"], at(where, "arrives_in_days"), 0)
                    if "arrives_in_days" in o else 0,
                    verb=text(o["verb"], at(where, "verb")) if "verb" in o else "Do it",
                    cap=count(o["cap"], at(where, "cap")) if "cap" in o else None)


def _piece(data: Any, where: str) -> Piece:
    o = obj(data, where, ("kind", "id"))
    return Piece(choice(o["kind"], at(where, "kind"), PIECE_KINDS), text(o["id"], at(where, "id")))


def _span(data: Any, where: str) -> Span:
    o = obj(data, where, ("text",), ("points_at", "cue", "you", "fills"))
    pieces: tuple[Piece, ...] = ()
    if "points_at" in o:
        w = at(where, "points_at")
        pieces = tuple(_piece(p, f"{w}[{i}]") for i, p in enumerate(listed(o["points_at"], w, 1)))
    cue = choice(o["cue"], at(where, "cue"), CUES) if "cue" in o else None
    you = choice(o["you"], at(where, "you"), YOU) if "you" in o else None
    fills = choice(o["fills"], at(where, "fills"), FILLS) if "fills" in o else None
    return Span(text(o["text"], at(where, "text")), pieces, cue, you, fills)


def _picture(o: Any, where: str) -> tuple[str | None, tuple[int, ...], str | None]:
    """A line's `backdrop`, the posts its `figures` stand at, and its `light`. Figures and light belong to a picture, so
    either without a backdrop is a fault, and so is a figure at a post its backdrop cannot show."""
    if "backdrop" not in o:
        if "figures" in o or "light" in o:
            raise Fault(at(where, "backdrop"), "missing_field")
        return None, (), None
    backdrop = choice(o["backdrop"], at(where, "backdrop"), BACKDROPS)
    w = at(where, "figures")
    figures = tuple(count(f, f"{w}[{i}]", 0, FAR_POST) for i, f in enumerate(listed(o["figures"], w, 1))) \
        if "figures" in o else ()
    for i, post in enumerate(figures):
        if post not in SHOWN_POSTS[backdrop]:
            raise Fault(f"{w}[{i}]", "not_shown")
    return backdrop, figures, choice(o["light"], at(where, "light"), LIGHTS) if "light" in o else None


def _weekdays(o: Mapping[str, Any], where: str) -> tuple[str, ...]:
    if "names_weekday" not in o:
        return ()
    w = at(where, "names_weekday")
    return tuple(choice(x, f"{w}[{i}]", WEEKDAYS) for i, x in enumerate(listed(o["names_weekday"], w, 1)))


@faults_as(ContentFormatError)
def line_from_data(data: Any, where: str = "") -> Line:
    o = obj(data, where, ("id", "speaker", "mood", "source"), ("text", "spans", "backdrop", "figures", "light", "hand", "names_weekday", "enters", "act"))
    if "text" in o and "spans" in o:
        raise Fault(where, "conflicting_fields")
    if "spans" in o:
        w = at(where, "spans")
        spans = tuple(_span(s, f"{w}[{i}]") for i, s in enumerate(listed(o["spans"], w, 1)))
    elif "text" in o:
        spans = (Span(text(o["text"], at(where, "text")), (), None),)
    else:
        raise Fault(at(where, "text"), "missing_field")
    backdrop, figures, light = _picture(o, where)
    return Line(text(o["id"], at(where, "id")), text(o["speaker"], at(where, "speaker")),
                choice(o["mood"], at(where, "mood"), MOODS), spans, source(o, where), backdrop, figures, light,
                choice(o["hand"], at(where, "hand"), HANDS) if "hand" in o else None, _weekdays(o, where),
                flag(o["enters"], at(where, "enters")) if "enters" in o else False,
                text(o["act"], at(where, "act")) if "act" in o else None)


@faults_as(ContentFormatError)
def rumour_from_data(data: Any, where: str = "") -> Rumour:
    o = obj(data, where, ("id", "day", "line", "source"), ("icon",))
    icon = text(o["icon"], at(where, "icon")) if "icon" in o else None
    return Rumour(text(o["id"], at(where, "id")), count(o["day"], at(where, "day")), text(o["line"], at(where, "line")),
                  icon, source(o, where))
