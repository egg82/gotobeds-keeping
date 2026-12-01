"""What the grimoire can say (docs/systems.md, "Grimoire"): the tags ingredients carry, and every entry the shopkeeper or
Ebba writes about an ingredient or a villager. Which entries a save has written is `State.learned`
(`standing/known.py`). Format, in `grimoire.json` (an optional content kind, empty when absent):

```
grimoire: {"tags": [tag, ...], "entries": [entry, ...]}
tag:      {"id", "name"}   an ingredient's `tags` name these ids; `name` is display text
entry:    {"id", "about": {"ingredient": id} | {"villager": id} (exactly one key),
           "hand": "mine" | "ebba" (whose writing it is), "kind": "fact" | "guess" | "gap", "text",
           "learned"?: learned, "closes"?: entry id, "source"}
learned:  {"beat": id, "is": [beat state, ...]} | {"trust": patron id, "is": [band, ...]} | {"hold": reading, "is": [band, ...]}   (as a scene's `when`)
        | {"used": ingredient id}   (the first time making something uses it up: a fact about the ingredient)
        | {"recipe": recipe id}      (the first time making it is committed, stopped or not: a fact about the recipe)
```

An entry with no `learned` is on the page from the start; one with `learned` is written the first time it holds, and
never unwritten. `closes`: writing this entry crosses out an earlier guess or answers an earlier gap. A repeated tag or
entry id is `duplicate_id`; `about` with both or neither key is `conflicting_fields` or `missing_field`. References are
checked by `gotobeds_app.content.check_content`. `text` and `name` are display words only."""

from typing import Any

from ..fields import Fault, at, choice, faults_as, listed, obj, text, unique
from .error import ContentFormatError, source
from .model_grimoire import ABOUT, ENTRY_KINDS, HANDS, Entry, Grimoire, Made, Tag, Used
from .model_when import When
from .parse_visits import when_from_data


def _about(data: Any, where: str) -> tuple[str, str]:
    o = obj(data, where, (), ABOUT)
    if len(o) != 1:
        raise Fault(where, "conflicting_fields" if o else "missing_field")
    kind = next(iter(o))
    return kind, text(o[kind], at(where, kind))


def _learned(data: Any, where: str) -> When | Used | Made:
    head = obj(data, where, (), ("used", "recipe", "beat", "trust", "hold", "is"))
    if "used" in head:
        o = obj(data, where, ("used",))
        return Used(text(o["used"], at(where, "used")))
    if "recipe" in head:
        o = obj(data, where, ("recipe",))
        return Made(text(o["recipe"], at(where, "recipe")))
    return when_from_data(data, where)


def _entry(data: Any, where: str) -> Entry:
    o = obj(data, where, ("id", "about", "hand", "kind", "text", "source"), ("learned", "closes"))
    return Entry(
        id=text(o["id"], at(where, "id")), about=_about(o["about"], at(where, "about")),
        hand=choice(o["hand"], at(where, "hand"), HANDS), kind=choice(o["kind"], at(where, "kind"), ENTRY_KINDS),
        text=text(o["text"], at(where, "text")),
        learned=_learned(o["learned"], at(where, "learned")) if "learned" in o else None,
        closes=text(o["closes"], at(where, "closes")) if "closes" in o else None, source=source(o, where),
    )


def _tag(data: Any, where: str) -> Tag:
    o = obj(data, where, ("id", "name"))
    return Tag(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")))


@faults_as(ContentFormatError)
def grimoire_from_data(data: Any, where: str = "") -> Grimoire:
    o = obj(data, where, ("tags", "entries"))
    tw, ew = at(where, "tags"), at(where, "entries")
    tags = tuple(_tag(t, f"{tw}[{i}]") for i, t in enumerate(listed(o["tags"], tw)))
    entries = tuple(_entry(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["entries"], ew)))
    unique([t.id for t in tags], tw)
    unique([e.id for e in entries], ew)
    return Grimoire(tags, entries)
