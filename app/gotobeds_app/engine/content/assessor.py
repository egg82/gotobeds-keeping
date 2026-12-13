"""The Assessor as content (docs/decisions/marsh.md, "The Assessor reads the chalk"): the calendar event he comes on,
his stages, each a Type Object whose fields say what a visit at that stage does, Wat's warning and the village's signs.
Format, in `assessor.json` (an optional content kind; without it nobody comes):

```
assessor: {"visits_on": calendar event id, "stages": [stage, ...] (at least 1, `level` rising),
           "warning"?: scene id (the day before a visit at `warning_from` or higher; the scene's own `when` decides
           who warns), "warning_from"?: stage id (default the first stage),
           "call"?: scene id (comes first on the afternoon a visit reaches a stage that no played morning carries, and
           then the stage's scene),
           "unmet"?: unmet (what the page calls him until the player has met him), "signs": [sign, ...], "source"}
unmet:    {"until": scene id (his introduction: once its result `seen` is recorded the page names him),
           "name": str (his calendar event's name, until then), "village_name": str (its village name, until then)}
stage:    {"id", "name": str (what a visit at this stage does, as the page says it after "Cobb"),
           "label": str (one or two plain words for it, where the page has no room for the name),
           "level": int >= 1 (the fewest stages up the ladder he must stand), "scene": scene id (his visit,
           riding along on a played visit day; its lines are what the state's block quotes),
           "book_away_days"?: int (Ebba's recipe book goes to the county for this many days),
           "seal_nights"?: int (the back room is sealed for this many nights, from the visit's own),
           "writes"?: true (the visit writes down the first rare ingredient the shelves hold, in data order),
           "cites"?: stage id (a stage that `writes`: the visit cites what that stage's last visit wrote),
           "takes"?: true (beside `cites`: the visit takes every unit held of the item it cites, for good),
           "takes_name"?: str (beside `takes`: `name` while the weighing's last visit wrote an item down, its
           `{item}` saying the item),
           "found"?: found (beside `writes` or `cites`: lines the scene adds when an item is written or cited),
           "again"?: [again, ...] (at least 1: a visit at a stage played n times before says the nth one's lines
           in place of the scene's, the last one again past the end), "source"}
found:    {"after": line id of the stage's scene, "lines": [line id, ...] (at least 1; their `item` spans say the item),
           "same"?: [line id, ...] (at least 1: said in place of `lines` when the stage's previous showing recorded
           the same item), "new"?: [line id, ...] (at least 1: in place of `lines` when it recorded another, which
           their `item_before` spans say),
           "took"?: [line id, ...] (on a stage that `takes`: added after `lines` when the visit took the item),
           "instead"?: {line id of the stage's scene: line id, ...} (each said in place of the scene's own line)}
again:    {"lines": [line id, ...] (at least 1), "after": line id among `lines` (beside `found`, and only there: where
           the found lines go), "instead"?: {line id among `lines`: line id, ...} (`found.instead` for this scene)}
sign:     {"id", "from": stage id (shown while he stands at that stage or higher), "line": line id,
           "label": str (a few words for beside the chalk: display text only),
           "instead_of"?: line id (a scene says this sign's line in that line's place while the sign shows), "source"}
```

Ids are unique per list (`duplicate_id`); a `level` not above the stage before is `bad_value`; a `warning_from` naming no
stage is `unknown_id`; a `cites` naming no stage that `writes` is `unknown_id`; `found` beside neither `writes` nor `cites`,
or beside both, `takes` without `cites`, `takes_name` without `takes` or with no `{item}`, `found.took` on a stage
that does not take, and an again-scene's `after` missing beside `found`, given without it, or with its `after` or
`instead` naming a line it does not say, are `bad_value`. What the ids name is
checked across kinds (`content/checks.py`). The numbers are placeholders under #64."""

from dataclasses import dataclass
from typing import Any

from ..fields import Fault, at, count, faults_as, flag, listed, mapping, obj, text, texts, unique
from .error import ContentFormatError, source


@dataclass(frozen=True)
class ItemLines:
    """Lines a stage's scene adds after the line `after` when the visit has an item to name."""
    after: str
    lines: tuple[str, ...]
    took: tuple[str, ...] = ()
    """Added after `lines` when the visit took the item (`Stage.takes`)."""
    instead: tuple[tuple[str, str], ...] = ()
    """(a line of the stage's scene, the line said in its place) when the visit names an item."""
    same: tuple[str, ...] = ()
    """In place of `lines` when the stage's previous showing recorded the item the visit names."""
    new: tuple[str, ...] = ()
    """In place of `lines` when the stage's previous showing recorded another item."""


@dataclass(frozen=True)
class Again:
    """A scene's lines for a stage's repeat visit: `lines` in place of the scene's, `after` and `instead` in place of
    `found`'s."""
    lines: tuple[str, ...]
    after: str | None = None
    instead: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Stage:
    id: str
    name: str
    """Display text only."""
    label: str
    """One or two plain words for the stage, for the day strip's chalk line: display text only."""
    level: int
    """The fewest steps up the ladder (`marsh/assessor.py`) this stage needs."""
    scene: str
    source: str
    book_away_days: int = 0
    """Days Ebba's recipe book is away from a visit at this stage; 0: it stays."""
    seal_nights: int = 0
    """Nights the back room is sealed from a visit at this stage, its own night first; 0: none."""
    writes: bool = False
    """The visit writes down the first rare ingredient the shelves hold (`marsh/written.py`)."""
    cites: str | None = None
    """A stage id: the visit cites the item that stage's last visit wrote down."""
    found: ItemLines | None = None
    """What the scene adds when there is an item to name."""
    takes: bool = False
    """The visit takes every unit held of the item it cites into the county's keeping, for good (`marsh/written.py`)."""
    takes_name: str | None = None
    """`name` while the weighing's last visit wrote an item down, with `{item}` for the item: display text only."""
    again: tuple[Again, ...] = ()
    """The scenes of its repeat visits, in order (`marsh/written.py`, `item_lines`)."""


@dataclass(frozen=True)
class Sign:
    """A sign that the village is turning: shown beside the water mark while the Assessor stands at `start` or higher."""
    id: str
    start: str
    line: str
    label: str
    """A few words, shown beside the church door's chalk; the line says it in full."""
    source: str
    instead_of: str | None = None
    """A line id: every scene says the sign's line where it would say that line while the sign shows."""


@dataclass(frozen=True)
class Unmet:
    """What the page calls the Assessor's calendar event until the scene `until` has been seen: display text only."""
    until: str
    name: str
    village_name: str


@dataclass(frozen=True)
class Assessor:
    visits_on: str
    stages: tuple[Stage, ...]
    signs: tuple[Sign, ...]
    source: str
    warning: str | None = None
    warning_from: int = 1
    """The lowest `level` whose visit Wat warns of: the `warning_from` stage's."""
    call: str | None = None
    """The scene that opens a visit played on its own afternoon, ahead of the stage's scene."""
    unmet: Unmet | None = None


def _instead(data: Any, where: str) -> tuple[tuple[str, str], ...]:
    pairs = mapping(data, where)
    if not pairs:
        raise Fault(where, "bad_value")
    return tuple((text(k, where), text(v, at(where, k))) for k, v in pairs.items())


def _found(data: Any, where: str) -> ItemLines:
    o = obj(data, where, ("after", "lines"), ("took", "instead", "same", "new"))
    return ItemLines(text(o["after"], at(where, "after")), texts(o["lines"], at(where, "lines"), 1),
                     texts(o["took"], at(where, "took"), 1) if "took" in o else (),
                     _instead(o["instead"], at(where, "instead")) if "instead" in o else (),
                     texts(o["same"], at(where, "same"), 1) if "same" in o else (),
                     texts(o["new"], at(where, "new"), 1) if "new" in o else ())


def _again(data: Any, where: str, found: bool) -> Again:
    o = obj(data, where, ("lines",), ("after", "instead"))
    lines = texts(o["lines"], at(where, "lines"), 1)
    after = text(o["after"], at(where, "after")) if "after" in o else None
    instead = _instead(o["instead"], at(where, "instead")) if "instead" in o else ()
    if found != (after is not None) or (after is not None and after not in lines):
        raise Fault(at(where, "after"), "bad_value")
    if any(k not in lines for k, _ in instead):
        raise Fault(at(where, "instead"), "bad_value")
    return Again(lines, after, instead)


def _stage(data: Any, where: str) -> Stage:
    o = obj(data, where, ("id", "name", "label", "level", "scene", "source"),
            ("book_away_days", "seal_nights", "writes", "cites", "takes", "takes_name", "found", "again"))
    writes = flag(o["writes"], at(where, "writes")) if "writes" in o else False
    cites = text(o["cites"], at(where, "cites")) if "cites" in o else None
    takes = flag(o["takes"], at(where, "takes")) if "takes" in o else False
    takes_name = text(o["takes_name"], at(where, "takes_name")) if "takes_name" in o else None
    found = _found(o["found"], at(where, "found")) if "found" in o else None
    aw = at(where, "again")
    again = tuple(_again(x, f"{aw}[{i}]", found is not None) for i, x in enumerate(listed(o["again"], aw, 1))) if "again" in o else ()
    if found is not None and writes == (cites is not None):
        raise Fault(at(where, "found"), "bad_value")
    if takes and cites is None:
        raise Fault(at(where, "takes"), "bad_value")
    if found is not None and found.took and not takes:
        raise Fault(at(where, "found.took"), "bad_value")
    if takes_name is not None and (not takes or "{item}" not in takes_name):
        raise Fault(at(where, "takes_name"), "bad_value")
    return Stage(text(o["id"], at(where, "id")), text(o["name"], at(where, "name")), text(o["label"], at(where, "label")),
                 count(o["level"], at(where, "level")), text(o["scene"], at(where, "scene")),
                 source(o, where), count(o.get("book_away_days", 0), at(where, "book_away_days"), 0),
                 count(o.get("seal_nights", 0), at(where, "seal_nights"), 0), writes, cites, found, takes, takes_name, again)


def _unmet(data: Any, where: str) -> Unmet:
    o = obj(data, where, ("until", "name", "village_name"))
    return Unmet(text(o["until"], at(where, "until")), text(o["name"], at(where, "name")), text(o["village_name"], at(where, "village_name")))


def _sign(data: Any, where: str) -> Sign:
    o = obj(data, where, ("id", "from", "line", "label", "source"), ("instead_of",))
    return Sign(text(o["id"], at(where, "id")), text(o["from"], at(where, "from")), text(o["line"], at(where, "line")),
                text(o["label"], at(where, "label")), source(o, where),
                text(o["instead_of"], at(where, "instead_of")) if "instead_of" in o else None)


@faults_as(ContentFormatError)
def assessor_from_data(data: Any, where: str = "") -> Assessor:
    o = obj(data, where, ("visits_on", "stages", "signs", "source"), ("warning", "warning_from", "call", "unmet"))
    sw, gw = at(where, "stages"), at(where, "signs")
    stages = tuple(_stage(s, f"{sw}[{i}]") for i, s in enumerate(listed(o["stages"], sw, 1)))
    signs = tuple(_sign(s, f"{gw}[{i}]") for i, s in enumerate(listed(o["signs"], gw)))
    unique([s.id for s in stages], sw)
    unique([s.id for s in signs], gw)
    for i, s in enumerate(stages):
        if s.cites is not None and not any(t.id == s.cites and t.writes for t in stages):
            raise Fault(f"{sw}[{i}].cites", "unknown_id")
    for i in range(1, len(stages)):
        if stages[i].level <= stages[i - 1].level:
            raise Fault(f"{sw}[{i}].level", "bad_value")
    warning = text(o["warning"], at(where, "warning")) if "warning" in o else None
    fw = at(where, "warning_from")
    first = text(o["warning_from"], fw) if "warning_from" in o else stages[0].id
    level = next((s.level for s in stages if s.id == first), None)
    if level is None:
        raise Fault(fw, "unknown_id")
    call = text(o["call"], at(where, "call")) if "call" in o else None
    unmet = _unmet(o["unmet"], at(where, "unmet")) if "unmet" in o else None
    return Assessor(text(o["visits_on"], at(where, "visits_on")), stages, signs, source(o, where), warning, level, call, unmet)
