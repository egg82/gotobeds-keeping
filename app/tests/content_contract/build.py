"""Content data for the content contract tests: a minimal valid set built from dicts, which each test mutates a copy of.
Only the documented exports are used (`gotobeds_app.engine`, `gotobeds_app.content`); nothing here restates the shipped
data, so a change to the shipped content never moves these tests."""
import copy
import json
from pathlib import Path
from typing import Any

from gotobeds_app.content import Problem, check_content
from gotobeds_app.engine import Calendar
from gotobeds_app.content.cases import cases_from_data
from gotobeds_app.engine import Content, content_from_data
from tests.calendar_contract.build import cal, event, feast

Data = dict[str, Any]
WHAT = ("villagers", "ingredients", "remedies", "recipes", "lines", "visits", "scenes", "days", "cases", "threadings")


def case() -> Data:
    """A solvable diagnosis case: two features, three conditions, three remedies each ending one condition."""
    return {
        "id": "case_a",
        "features": [{"id": "f_cough", "name": "A cough"}, {"id": "f_pale", "name": "Pale"}],
        "conditions": [
            {"id": "c_tired", "name": "Tired", "ends": "Tonic.", "has": {"f_cough": "either", "f_pale": "no"}},
            {"id": "c_low", "name": "Low", "ends": "Cordial.", "has": {"f_cough": "no", "f_pale": "either"}},
            {"id": "c_sleepless", "name": "Sleepless", "ends": "Tea.", "has": {"f_cough": "either", "f_pale": "yes"}},
        ],
        "remedies": [
            {"id": "r_tonic", "name": "Tonic", "outcome": "o_tonic"},
            {"id": "r_cordial", "name": "Cordial", "outcome": "o_cordial"},
            {"id": "r_tea", "name": "Tea", "outcome": "o_tea"},
        ],
        "treats": {"c_tired": ["r_tonic"], "c_low": ["r_cordial"], "c_sleepless": ["r_tea"]},
        "truth": {"f_cough": "yes", "f_pale": "yes"},
    }


def span(text: str, *points: tuple[str, str], cue: str | None = None) -> Data:
    out: Data = {"text": text}
    if points:
        out["points_at"] = [{"kind": kind, "id": ident} for kind, ident in points]
    if cue is not None:
        out["cue"] = cue
    return out


def line(ident: str, speaker: str, text: str | None = "words", mood: str = "neutral", source: str = "draft",
         spans: list[Data] | None = None) -> Data:
    out: Data = {"id": ident, "speaker": speaker, "mood": mood, "source": source}
    if spans is not None:
        out["spans"] = spans
    elif text is not None:
        out["text"] = text
    return out


def threading() -> Data:
    """A solvable ring threading case: three places, a namer, a hold, a root and a free; one ring of four holds."""
    def charm(ident: str, kind: str, **extra: Any) -> Data:
        return {"id": ident, "name": ident, "kind": kind, "rule": "r", **extra}
    return {"id": "ring_a", "places": 3, "subjects": [{"id": "s", "name": "S"}], "goal": "s",
            "charms": [charm("n", "name", names="s"), charm("h", "hold"), charm("r", "root"), charm("f", "free")],
            "holds": {"fast": "o_kept"}}


def data() -> Data:
    """A fresh valid content set: two villagers, a diagnosis visit (guided, with linked request lines) and a trade visit,
    one scene, both visits placed on day 1 and the scene unplaced in week 1, plus the case the diagnosis visit uses
    and one ring threading case.
    The calendar is `calendar()`; `carter` is one of its events."""
    return copy.deepcopy({
        "villagers": [
            {"id": "ann", "name": "Ann", "role": "patron", "portrait": "ann", "source": "bible"},
            {"id": "bo", "name": "Bo", "role": "regular", "source": "design"},
        ],
        "ingredients": [
            {"id": "mint", "name": "Mint", "from": [{"kind": "trade", "villager": "bo"}], "source": "draft"},
            {"id": "fern", "name": "Fern", "from": [{"kind": "herb_bed"}, {"kind": "event", "event": "carter"},
                                                     {"kind": "forage", "villager": "ann"}],
             "kept": True, "on_hand": 2, "icon": "fern", "source": "design"},
        ],
        "remedies": [{"id": "balm", "name": "Balm", "icon": "pot", "source": "draft"}],
        "recipes": [],
        "lines": [
            line("ann_ask", "ann", spans=[
                span("Something "), span("for her", ("condition", "c_tired"), ("condition", "c_low")),
                span(" and a ", ("feature", "f_cough"), ("feature", "f_pale")), span("yawn", ("feature", "f_pale"), cue="yawn"),
                span(" for ", ("remedy", "r_tea")),
            ]),
            line("ann_plain", "ann", "She coughs."),
            line("ann_tonic", "ann", "Ta."),
            line("ann_cordial", "ann", "Hm."),
            line("ann_tea", "ann", "Oh."),
            line("bo_hi", "bo", "Got mint."),
            line("shop_says", "shop", "Anything else?"),
            line("scene_line", "bo", "Evening."),
        ],
        "visits": [
            {"id": "ann_visit", "villager": "ann", "kind": "diagnosis", "source": "bible", "case": "case_a",
             "guided": True, "due_in_days": 5, "opening": ["shop_says"], "request": ["ann_ask", "ann_plain"],
             "on_outcome": {
                 "o_tea": {"meets": "real_problem", "line": "ann_tea"},
                 "o_tonic": {"meets": "request", "line": "ann_tonic"},
                 "o_cordial": {"meets": "neither", "line": "ann_cordial"},
             }},
            {"id": "bo_visit", "villager": "bo", "kind": "trade", "source": "draft", "opening": ["bo_hi"],
             "offers": ["mint"], "wants": ["balm"]},
        ],
        "scenes": [{"id": "dusk", "cast": ["bo", "ann"], "lines": ["scene_line", "shop_says"], "source": "design"}],
        "days": {
            "played": [{"day": 1, "morning": ["ann_visit"], "afternoon": ["bo_visit"], "night": [], "source": "design"}],
            "unplaced": [{"beat": "dusk", "week": 1, "source": "draft"}],
        },
        "cases": [case()],
        "threadings": [threading()],
    })


def calendar() -> Calendar:
    """A small calendar: events `carter` and `market`, and one feast, `fest` (a feast id is not an event id)."""
    return cal("2000-01-01", feasts=[feast("fest", {"dates": ["2000-01-03"]})],
               events=[event("carter", {"weekdays": ["tuesday"]}), event("market", {"weekdays": ["saturday"]})])


def kinds(d: Data) -> Data:
    return {k: v for k, v in d.items() if k not in ("cases", "threadings")}


def content(d: Data) -> Content:
    return content_from_data(kinds(d))


def problems(d: Data) -> tuple[Problem, ...]:
    return check_content(content(d), calendar(), cases_from_data(d["cases"]))


def listing(d: Data) -> list[tuple[str, str, tuple[str, ...]]]:
    """Every problem as (where, reason, detail), in the order the checks report them."""
    return [(p.where, p.reason, tuple(p.detail)) for p in problems(d)]


GONE = object()


def put(d: Data, path: tuple[str | int, ...], value: Any) -> Data:
    """Set the value at `path` inside `d` (`GONE` removes the key), and return `d`."""
    node: Any = d
    for step in path[:-1]:
        node = node[step]
    if value is GONE:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return d


def lapse_echo(d: Data) -> Data:
    """Add a castless echo scene reading each lapsed promise of the first visit, and return `d` (a promise that can lapse
    has one)."""
    first = content(d).visits[0]
    owing = [o for o, r in first.on_outcome.items() if r.owes_work]
    d["scenes"].append({"id": "lapse_echo", "cast": ["bo", "ann"], "lines": ["scene_line", "shop_says"],
                        "when": {"lapsed": [first.id], "is": owing}, "echo": True, "source": "design"})
    d["days"]["unplaced"].append({"beat": "lapse_echo", "week": 1, "source": "draft"})
    return d


def entry(d: Data, kind: str, ident: str) -> Data:
    """The entry of `kind` with this id, inside `d` (mutate it in place)."""
    return next(e for e in d[kind] if e["id"] == ident)


def write(d: Data, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for kind in WHAT:
        (directory / f"{kind}.json").write_text(json.dumps(d[kind]))
    return directory


def returning(d: Data, visit: int = 0, scene: str = "ann_back") -> Data:
    """`d` with visit `visit` calling back for a remedy set aside for it, by a return scene of its own: content needs one
    for every visit a reply of which hands over a remedy (`content/returns/checks.py`)."""
    d["scenes"].append({"id": scene, "cast": [d["visits"][visit]["villager"]], "lines": ["shop_says"], "source": "draft"})
    d["visits"][visit]["returns"] = scene
    return d
