"""Parsers for villagers, ingredients and lines: one JSON-shaped dict in, one frozen entry out."""

from typing import Any

from ..fields import Fault, at, choice, faults_as, flag, listed, obj, text
from .error import ContentFormatError, source
from .model import Ingredient, Line, Piece, Span, Supply, Villager

ROLES = ("patron", "regular")
SUPPLY_KINDS = ("herb_bed", "event", "trade", "forage")
SUPPLY_REF = {"herb_bed": None, "event": "event", "trade": "villager", "forage": "villager"}
MOODS = ("neutral", "glad", "worried", "sheepish", "cross")
PIECE_KINDS = ("feature", "condition", "remedy")


@faults_as(ContentFormatError)
def villager_from_data(data: Any, where: str = "") -> Villager:
    o = obj(data, where, ("id", "name", "role", "source"), ("portrait",))
    portrait = text(o["portrait"], at(where, "portrait")) if "portrait" in o else None
    return Villager(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")),
                    choice(o["role"], at(where, "role"), ROLES), portrait, source(o, where))


def _supply(data: Any, where: str) -> Supply:
    head = obj(data, where, ("kind",), ("event", "villager"))
    kind = choice(head["kind"], at(where, "kind"), SUPPLY_KINDS)
    ref_key = SUPPLY_REF[kind]
    o = obj(data, where, ("kind",) if ref_key is None else ("kind", ref_key))
    return Supply(kind, None if ref_key is None else text(o[ref_key], at(where, ref_key)))


@faults_as(ContentFormatError)
def ingredient_from_data(data: Any, where: str = "") -> Ingredient:
    o = obj(data, where, ("id", "name", "from", "source"), ("kept",))
    supplies = tuple(_supply(s, f"{at(where, 'from')}[{i}]") for i, s in enumerate(listed(o["from"], at(where, "from"), 1)))
    kept = flag(o["kept"], at(where, "kept")) if "kept" in o else False
    return Ingredient(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), supplies, kept, source(o, where))


def _piece(data: Any, where: str) -> Piece:
    o = obj(data, where, ("kind", "id"))
    return Piece(choice(o["kind"], at(where, "kind"), PIECE_KINDS), text(o["id"], at(where, "id")))


def _span(data: Any, where: str) -> Span:
    o = obj(data, where, ("text",), ("points_at",))
    pieces: tuple[Piece, ...] = ()
    if "points_at" in o:
        w = at(where, "points_at")
        pieces = tuple(_piece(p, f"{w}[{i}]") for i, p in enumerate(listed(o["points_at"], w, 1)))
    return Span(text(o["text"], at(where, "text")), pieces)


@faults_as(ContentFormatError)
def line_from_data(data: Any, where: str = "") -> Line:
    o = obj(data, where, ("id", "speaker", "mood", "source"), ("text", "spans"))
    if "text" in o and "spans" in o:
        raise Fault(where, "conflicting_fields")
    if "spans" in o:
        w = at(where, "spans")
        spans = tuple(_span(s, f"{w}[{i}]") for i, s in enumerate(listed(o["spans"], w, 1)))
    elif "text" in o:
        spans = (Span(text(o["text"], at(where, "text")), ()),)
    else:
        raise Fault(at(where, "text"), "missing_field")
    return Line(text(o["id"], at(where, "id")), text(o["speaker"], at(where, "speaker")),
                choice(o["mood"], at(where, "mood"), MOODS), spans, source(o, where))
