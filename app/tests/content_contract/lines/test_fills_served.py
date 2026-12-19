"""Every line with a filled span is held by something whose view says what fills it (docs/decisions/counter.md, "The
front room's ordinary customers"): the unfilled text of a span is a placeholder, and no view may serve it. Each place
content holds a line id says, below, which fills the view built for it gives; a line held anywhere else, or carrying a fill
its holder's view does not give, fails here before any play reaches it."""
import dataclasses
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from gotobeds_app import engine
from gotobeds_app.services import shipped

CONTENT = shipped().content
SERVED: dict[str, set[str]] = {
    "assessor.stages": {"item", "item_before"},
    "customers.call_back": {"remedy", "visitor"},
    "exits": {"due", "visitor"},
    "idle.vignettes": {"name"},
    "scenes.lines": {"given", "remedy", "visitor"},
    "villagers.news": {"given"},
    "visits.leaves": {"due"},
    "visits.on_outcome": {"due", "remedy", "visitor"},
    "days_passed.counts": {"count", "weekday"},
    "days_passed.events": {"first", "last", "weekday", "when"},
    "days_passed.feasts": {"feast", "first", "last"},
    "days_passed.story_events": {"feast"},
    "days_passed.when": {"weekday"},
    "lots.bought": {"good", "pays"},
    "lots.missed": {"due", "good"},
    "lots.missed_into": {"due", "good", "remedy", "who"},
    "lots.needed_too": {"who"},
    "lots.needed_too_others": {"count", "who"},
    "lots.needed_too_two": {"other", "who"},
    "lots.needs": {"due", "good"},
    "lots.needs_today": {"good", "slot"},
    "lots.none_left": {"good"},
    "lots.squeeze": {"count", "due", "good", "who"},
    "lots.squeeze_many": {"count", "due", "good", "who"},
    "lots.squeeze_others": {"count", "due", "good", "who"},
    "lots.squeeze_others_many": {"count", "due", "good", "who"},
    "lots.unbought_last": {"good", "remedy", "who"},
    "lots.unbought_some": {"good"},
}
"""Holder (a content field and the field of it that names the line) to the fills its view gives."""
IDS = ("lines.id", "scenes.id", "days.played", "line_by_id")
"""Where an id is only named: the line's own entry, and a scene's or day's listing of scenes."""


def _fills_by_line(content: engine.Content) -> dict[str, set[str]]:
    return {ln.id: {s.fills for s in ln.spans if s.fills} for ln in content.lines if any(s.fills for s in ln.spans)}


def _kind(o: object) -> str:
    return ("text" if isinstance(o, str) else "map" if isinstance(o, Mapping) else
            "seq" if isinstance(o, (list, tuple, set, frozenset)) else
            "data" if dataclasses.is_dataclass(o) and not isinstance(o, type) else "other")


def _walk(o: Any, root: str, fills: dict[str, set[str]], found: dict[str, set[str]]) -> None:
    kind = _kind(o)
    if kind == "text":
        if o in fills:
            found[root] |= fills[o]
    elif kind == "map":
        for k, v in o.items():
            _walk(v, root, fills, found)
            _walk(k, root, fills, found)
    elif kind == "seq":
        for i in o:
            _walk(i, root, fills, found)
    elif kind == "data":
        for f in dataclasses.fields(o):
            _walk(getattr(o, f.name), root, fills, found)


def holders(content: engine.Content) -> dict[str, set[str]]:
    """Each place content holds a line with a fill, and the fills of the lines it holds there."""
    fills, found = _fills_by_line(content), defaultdict[str, set[str]](set)
    for top in dataclasses.fields(content):
        value: Any = getattr(content, top.name)
        for item in value if _kind(value) == "seq" else [value]:
            if _kind(item) == "data":
                for f in dataclasses.fields(item):
                    _walk(getattr(item, f.name), f"{top.name}.{f.name}", fills, found)
            else:
                _walk(item, top.name, fills, found)
    return {k: v for k, v in found.items() if not any(k.startswith(i) for i in IDS)}


def unserved(content: engine.Content, served: Mapping[str, set[str]]) -> list[str]:
    """What content holds that no view fills: a holder with no entry, a fill its entry lacks, or a scene with a `given` line
    that no diagnosis visit's `when` brings (its view has nothing to name)."""
    found = [f"{h}: {sorted(f - served.get(h, set()))}" for h, f in holders(content).items() if f - served.get(h, set())]
    given = {ln for ln, f in _fills_by_line(content).items() if "given" in f}
    for scene in content.scenes:
        beat = None if scene.when is None else scene.when.beat
        visit = content.visit_by_id.get(beat or "")
        if given & set(scene.lines) and (visit is None or visit.case is None):
            found.append(f"scene {scene.id} says what was given and no diagnosis visit brings it")
    return found


def test_every_filled_line_is_held_where_its_view_fills_it() -> None:
    assert unserved(CONTENT, SERVED) == []


def test_the_check_sees_what_it_checks() -> None:
    assert len(holders(CONTENT)) >= 20 and "scenes.lines" in holders(CONTENT)


def test_a_fill_its_holders_view_lacks_fails() -> None:
    assert unserved(CONTENT, {**SERVED, "scenes.lines": {"remedy", "visitor"}}) == ["scenes.lines: ['given']"]
    assert unserved(CONTENT, {k: v for k, v in SERVED.items() if k != "villagers.news"}) == ["villagers.news: ['given']"]


def test_a_scene_that_says_what_was_given_without_a_visit_to_say_it_of_fails() -> None:
    scene = next(s for s in CONTENT.scenes if s.id == "nan_first_case_right")
    planted = replace(CONTENT, scenes=tuple(replace(s, when=None) if s is scene else s for s in CONTENT.scenes))
    assert unserved(planted, SERVED) == ["scene nan_first_case_right says what was given and no diagnosis visit brings it"]
