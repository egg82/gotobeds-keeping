"""The parser for a scene: one JSON-shaped value in, one frozen entry out."""

from typing import Any

from ...fields import Fault, at, choice, faults_as, flag, obj, text, texts
from ..error import ContentFormatError, source
from .when_data import when_from_data
from ..model_days import SCENE_STEPS, Scene, Want


@faults_as(ContentFormatError)
def scene_from_data(data: Any, where: str = "") -> Scene:
    o = obj(data, where, ("id", "cast", "lines", "source"), ("when", "guides_make", "lets_go", "shows_list", "step",
                                                                     "leaves", "repeatable", "wants", "label",
                                                                     "aftermath", "heavy", "echo", "variants",
                                                                     "collects", "stops_by", "outside"))
    if o.get("stops_by", False) and not o["cast"]:
        raise Fault(at(where, "stops_by"), "bad_value")
    if ("label" in o) != (o.get("step") == "keep_label"):
        raise Fault(at(where, "label"), "bad_value")
    return Scene(text(o["id"], at(where, "id")), texts(o["cast"], at(where, "cast")), texts(o["lines"], at(where, "lines")),
                 source(o, where), when_from_data(o["when"], at(where, "when")) if "when" in o else None,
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
                 echo=flag(o["echo"], at(where, "echo")) if "echo" in o else False,
                 variants=texts(o["variants"], at(where, "variants"), 1) if "variants" in o else (),
                 collects=text(o["collects"], at(where, "collects")) if "collects" in o else None,
                 stops_by=flag(o["stops_by"], at(where, "stops_by")) if "stops_by" in o else False,
                 outside=flag(o["outside"], at(where, "outside")) if "outside" in o else False)


def _want(data: Any, where: str) -> Want:
    keys = ("recipe", "line", "come", "now", "later", "short", "let_go")
    o = obj(data, where, keys, ("event", "decline", "who"))
    if ("decline" in o) == ("who" in o):
        raise Fault(at(where, "who"), "conflicting_fields")
    return Want(event=text(o["event"], at(where, "event")) if "event" in o else None, **{k: text(o[k], at(where, k)) for k in keys},
                decline=text(o["decline"], at(where, "decline")) if "decline" in o else None,
                who=text(o["who"], at(where, "who")) if "who" in o else None)
