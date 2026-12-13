"""What the grimoire can say (docs/systems/engine.md, "Grimoire"): the tags ingredients carry, and every entry the shopkeeper or
Ebba writes about an ingredient, a villager or a patron's way back to Ebba. Which entries a save has written is `State.learned`
(`standing/known.py`). Format, in `grimoire.json` (an optional content kind, empty when absent):

```
grimoire: {"tags": [tag, ...], "entries": [entry, ...], "record"?: {"found", "real_trouble", "not_seen_to", "let_go", "yes", "no", "misread_one", "misread_two", "misread_ring"}}
tag:      {"id", "name"}   an ingredient's `tags` name these ids; `name` is display text
entry:    {"id", "about": {"ingredient": id} | {"villager": id} | {"way": patron id} | {"list": patron id or "you"} (exactly one key),
           "hand": "mine" | "ebba" (whose writing it is), "kind": "fact" | "guess" | "gap", "text",
           "learned"?: learned, "closes"?: entry id, "finishes"?: bool, "counts_when_learned"?: bool, "went"?: {outcome id: text, ...}, "source"}
learned:  {"beat": id, "is": [beat state, ...]} | {"trust": patron id, "is": [band, ...]} | {"hold": reading, "is": [band, ...]}
        | {"asked": villager id, "is": [...]} | [condition, ...]   (as a scene's `when`: a list must all hold)
        | {"used": ingredient id}   (the first time making something uses it up: a fact about the ingredient)
        | {"recipe": recipe id}      (the first time making it is committed, stopped or not: a fact about the recipe)
        | {"paid": term id}          (once a secret term is paid: what a patron told the shopkeeper as their terms)
        | {"clue": shelf id}         (the first time the player sees that arranging shelf's clue)
        | {"case": visit id}         (once that diagnosis visit has a result: its case record)
        | {"met": villager id}       (once that villager has been met at the counter: what their arrival showed)
        | {"shown": beat id}         (once that visit or scene has reached the counter, whatever it came to)
```

An entry with no `learned` is on the page from the start; one with `learned` is written the first time it holds, and
never unwritten. `closes`: writing this entry crosses out an earlier guess or answers an earlier gap. `finishes`: on a
way's page, writing this entry finishes the way. `counts_when_learned`: on a way's page, the entry is no piece of the page
(no blank line, nothing in its count) until it is written. An entry about `list` writes that patron's name on Ebba's list; its
`text` is the name as written, and a patron with several (one per way of letting go) is named by the first written. One
about `{"list": "you"}` is the shopkeeper's own line, written in the save's own name, so its `text` is only what the
content calls it. An
entry learned by `case` is that visit's record: its `text` is what was asked and `went` says how each outcome went;
`record` holds the words every record shares (display text); each `misread_*` is a template whose `{fields}` are exactly
`MISREAD_FIELDS`'s for it (`bad_value` otherwise). A
repeated tag or
entry id is `duplicate_id`; `about` with both or neither key is `conflicting_fields` or `missing_field`. References are
checked by `gotobeds_app.content.check_content`. `text` and `name` are display words only."""

from string import Formatter
from typing import Any

from ..fields import Fault, at, choice, faults_as, flag, listed, mapping, obj, text, unique
from .error import ContentFormatError, source
from .model_grimoire import ABOUT, ENTRY_KINDS, HANDS, MISREAD_FIELDS, Concluded, Entry, Grimoire, Found, Learned, Made, Met, Paid, RecordWords, Shown, Tag, Used
from .parse_visits import when_from_data


def _about(data: Any, where: str) -> tuple[str, str]:
    o = obj(data, where, (), ABOUT)
    if len(o) != 1:
        raise Fault(where, "conflicting_fields" if o else "missing_field")
    kind = next(iter(o))
    return kind, text(o[kind], at(where, kind))


def _learned(data: Any, where: str) -> Learned:
    if isinstance(data, list):
        return when_from_data(data, where)
    head = obj(data, where, (), ("used", "recipe", "paid", "clue", "case", "met", "shown", "beat", "trust", "hold", "asked", "is"))
    if "met" in head:
        return Met(text(obj(data, where, ("met",))["met"], at(where, "met")))
    if "shown" in head:
        return Shown(text(obj(data, where, ("shown",))["shown"], at(where, "shown")))
    if "case" in head:
        o = obj(data, where, ("case",))
        return Concluded(text(o["case"], at(where, "case")))
    if "clue" in head:
        o = obj(data, where, ("clue",))
        return Found(text(o["clue"], at(where, "clue")))
    if "paid" in head:
        o = obj(data, where, ("paid",))
        return Paid(text(o["paid"], at(where, "paid")))
    if "used" in head:
        o = obj(data, where, ("used",))
        return Used(text(o["used"], at(where, "used")))
    if "recipe" in head:
        o = obj(data, where, ("recipe",))
        return Made(text(o["recipe"], at(where, "recipe")))
    return when_from_data(data, where)


def _entry(data: Any, where: str) -> Entry:
    o = obj(data, where, ("id", "about", "hand", "kind", "text", "source"), ("learned", "closes", "finishes", "counts_when_learned", "went"))
    return Entry(
        id=text(o["id"], at(where, "id")), about=_about(o["about"], at(where, "about")),
        hand=choice(o["hand"], at(where, "hand"), HANDS), kind=choice(o["kind"], at(where, "kind"), ENTRY_KINDS),
        text=text(o["text"], at(where, "text")),
        learned=_learned(o["learned"], at(where, "learned")) if "learned" in o else None,
        closes=text(o["closes"], at(where, "closes")) if "closes" in o else None, source=source(o, where),
        finishes=flag(o["finishes"], at(where, "finishes")) if "finishes" in o else False,
        counts_when_learned=flag(o["counts_when_learned"], at(where, "counts_when_learned")) if "counts_when_learned" in o else False,
        went=_went(o["went"], at(where, "went")) if "went" in o else (),
    )


def _went(data: Any, where: str) -> tuple[tuple[str, str], ...]:
    o = mapping(data, where)
    if not o:
        raise Fault(where, "bad_value")
    return tuple((text(k, where), text(v, at(where, str(k)))) for k, v in o.items())


def _tag(data: Any, where: str) -> Tag:
    o = obj(data, where, ("id", "name"))
    return Tag(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")))


@faults_as(ContentFormatError)
def grimoire_from_data(data: Any, where: str = "") -> Grimoire:
    o = obj(data, where, ("tags", "entries"), ("record",))
    tw, ew = at(where, "tags"), at(where, "entries")
    tags = tuple(_tag(t, f"{tw}[{i}]") for i, t in enumerate(listed(o["tags"], tw)))
    entries = tuple(_entry(e, f"{ew}[{i}]") for i, e in enumerate(listed(o["entries"], ew)))
    unique([t.id for t in tags], tw)
    unique([e.id for e in entries], ew)
    return Grimoire(tags, entries, _record(o["record"], at(where, "record")) if "record" in o else None)


def _record(data: Any, where: str) -> RecordWords:
    o = obj(data, where, ("found", "real_trouble", "not_seen_to", "let_go", "yes", "no", *MISREAD_FIELDS))
    words = {k: text(v, at(where, k)) for k, v in o.items()}
    for k, fields in MISREAD_FIELDS.items():
        if _template_fields(words[k]) != fields:
            raise Fault(at(where, k), "bad_value")
    return RecordWords(**words)


def _template_fields(template: str) -> frozenset[str]:
    """The `{names}` in `template`; none when it is not a template (an unmatched brace)."""
    try:
        return frozenset(name for _, name, _, _ in Formatter().parse(template) if name is not None)
    except ValueError:
        return frozenset()
