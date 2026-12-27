"""The shipped content (gotobeds_app/content/data/): it loads clean, every face and icon it names is
cut, and every load-time check goes red on a planted fault, so a clean load means something."""
import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from assets.specs.faces import PORTRAITS
from assets.specs.icons import PICKS
from gotobeds_app import engine
from gotobeds_app.content import ContentCheckError, check_content, load_calendar, load_content
from gotobeds_app.services import shipped
from gotobeds_app.content.cases import cases_from_data
from gotobeds_app.content.load import DATA, kind_path

LIB = shipped()


def raw() -> dict[str, Any]:
    kinds = (*engine.CONTENT_KINDS, *engine.OPTIONAL_CONTENT_KINDS, "cases", "threadings")
    return {k: json.loads(kind_path(DATA, k).read_text(encoding="utf-8")) for k in kinds}


def problems(data: dict[str, Any]) -> list[tuple[str, str]]:
    content = engine.content_from_data({k: data[k] for k in (*engine.CONTENT_KINDS, *engine.OPTIONAL_CONTENT_KINDS)})
    return [(p.where, p.reason) for p in check_content(content, load_calendar(), cases_from_data(data["cases"]))]


def test_the_shipped_content_has_no_problems() -> None:
    assert problems(raw()) == []
    assert LIB.content.visits and LIB.cases


def faceless(content: engine.Content, cut: set[str]) -> list[str]:
    """Villagers with a spoken line or a visit whose `portrait` is missing or not cut. A line written in a hand (Ebba's)
    is drawn with no face."""
    appear = {ln.speaker for ln in content.lines if ln.hand is None} | {v.villager for v in content.visits}
    return sorted(v.id for v in content.villagers if v.id in appear and v.portrait not in cut)


def test_every_villager_who_speaks_or_visits_has_a_cut_face() -> None:
    assert faceless(LIB.content, set(PORTRAITS)) == []


def test_a_missing_or_uncut_face_is_a_fault() -> None:
    villagers = LIB.content.villagers
    wat = next(v for v in villagers if v.id == "wat")
    bare = replace(LIB.content, villagers=tuple(replace(v, portrait=None) if v is wat else v for v in villagers))
    assert faceless(bare, set(PORTRAITS)) == ["wat"]
    assert faceless(LIB.content, set(PORTRAITS) - {"wat"}) == ["wat"]


def test_every_icon_is_a_cut_icon() -> None:
    assert {i.icon for i in (*LIB.content.ingredients, *LIB.content.remedies) if i.icon} <= set(PICKS)


def test_every_ingredient_and_remedy_names_a_cut_icon() -> None:
    held = [*LIB.content.ingredients, *LIB.content.remedies]
    assert held and [i.id for i in held if i.icon not in PICKS] == []


def test_every_bottle_item_and_charm_has_a_pick() -> None:
    items = {i.id for c in LIB.callings.values() for i in c.case.items}
    charms = {ch.id for t in LIB.threadings.values() for ch in t.charms}
    assert items and charms
    assert sorted((items | charms) - set(PICKS)) == []


def shared_cells(tables: dict[str, list[str]], picks: dict[str, tuple[int, int]]) -> list[tuple[str, str, str]]:
    """Per table, the (table, first id, second id) pairs whose icons are the same cell of the icon sheet."""
    clash: list[tuple[str, str, str]] = []
    for table, ids in tables.items():
        seen: dict[tuple[int, int], str] = {}
        for i in ids:
            if picks[i] in seen:
                clash.append((table, seen[picks[i]], i))
            seen.setdefault(picks[i], i)
    return clash


def test_no_two_items_shown_together_share_an_icon() -> None:
    tables = {f"calling {k}": [i.id for i in c.case.items] for k, c in LIB.callings.items()}
    tables |= {f"threading {k}": [ch.id for ch in t.charms] for k, t in LIB.threadings.items()}
    tables["ingredients"] = [i.icon for i in LIB.content.ingredients if i.icon]
    tables["remedies"] = [r.icon for r in LIB.content.remedies if r.icon]
    assert len(tables) > 15 and shared_cells(tables, PICKS) == []


def test_two_items_on_one_icon_cell_are_a_fault() -> None:
    assert shared_cells({"t": ["honey", "salt"]}, PICKS) == []
    assert shared_cells({"t": ["honey", "salt"]}, {**PICKS, "salt": PICKS["honey"]}) == [("t", "honey", "salt")]


def plant(path: list[Any], value: Any, data: dict[str, Any] | None = None) -> dict[str, Any]:
    d = copy.deepcopy(data or raw())
    node: Any = d
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return d


def rename_outcome(d: dict[str, Any]) -> dict[str, Any]:
    d["visits"][0]["on_outcome"]["gran_honey"] = d["visits"][0]["on_outcome"].pop("gran_tonic")
    return d


def herb_bed_eel(d: dict[str, Any]) -> dict[str, Any]:
    d["ingredients"][0]["from"] = [{"kind": "herb_bed"}]
    return d


def plain(d: dict[str, Any]) -> dict[str, Any]:
    for i in (0, 1, 2, 3):
        d["lines"][i] = {k: v for k, v in d["lines"][i].items() if k != "spans"} | {"text": "Plain."}
    return d


PLANTS: list[tuple[str, dict[str, Any], tuple[str, str]]] = [
    ("speaker", plant(["lines", 0, "speaker"], "nobody"), ("lines[0].speaker", "unknown_id")),
    ("event", plant(["ingredients", 1, "from", 0, "event"], "nobody"), ("ingredients[1].from[0]", "unknown_id")),
    ("case", plant(["visits", 0, "case"], "nobody"), ("visits[0].case", "unknown_id")),
    ("offer", plant(["visits", 1, "offers", 0], "nobody"), ("visits[1].offers[0]", "unknown_id")),
    ("want", plant(["visits", 1, "wants", 0], "nobody"), ("visits[1].wants[0]", "unknown_id")),
    ("cast", plant(["scenes", 0, "cast", 0], "wilf"), ("scenes[0]:bryony_never_asked", "wrong_speaker")),
    ("orphan", plant(["scenes", 1, "lines"], ["wilf_dare"]), ("lines[17]", "unused_line")),
    ("links", plant(["visits", 0, "opening"], ["bryony_gran_sharp"], plant(["visits", 0, "request"], ["bryony_asks_for_gran"])),
     ("lines[3]", "links_outside_request")),
    ("missing outcome", rename_outcome(raw()), ("visits[0].on_outcome", "missing_outcome")),
    ("unknown outcome", rename_outcome(raw()), ("visits[0].on_outcome.gran_honey", "unknown_outcome")),
    ("piece", plant(["lines", 3, "spans", 1, "points_at", 0, "id"], "nothing"),
     ("visits[0].request[3]:bryony_gran_sharp.spans[1].points_at[0]", "unknown_id")),
    ("guided", plain(raw()), ("visits[0].request", "guided_without_links")),
    ("trade", herb_bed_eel(raw()), ("visits[1].offers[0]", "not_offered_by")),
    ("case fails", plant(["cases", 0, "truth"], {"gran_opinions": "no", "bryony_yawning": "no"}), ("cases.bryony_gran_tired", "case_fails")),
    ("placed twice", plant(["days", "played", 0, "afternoon"], ["wilf_eels"]), ("visits[1]", "placed_twice")),
    ("when beat", plant(["scenes", 4, "when", "beat"], "nobody"), ("scenes[4].when.beat", "unknown_id")),
    ("guides make", plant(["scenes", 2, "guides_make"], "nothing"), ("scenes[2].guides_make", "unknown_id")),
    ("unplaced", plant(["days", "played", 1, "night"], []), ("scenes[1]", "unplaced")),
    ("unknown beat", plant(["days", "played", 0, "afternoon"], ["nothing"]), ("days.played[0].afternoon[0]", "unknown_id")),
    ("vignette line", plant(["idle", "vignettes", 0, "line"], "nothing"), ("idle.vignettes[0].line", "unknown_id")),
    ("vignette season", plant(["idle", "vignettes", 4, "season"], "summer"), ("idle.vignettes[4].season", "unknown_id")),
    ("aftermath line", plant(["scenes", 2, "aftermath"], "nothing"), ("scenes[2].aftermath", "unknown_id")),
    ("aftermath voice", plant(["visits", 0, "aftermath"], "bryony_gran_sharp"),
     ("visits[0].aftermath:bryony_gran_sharp", "wrong_speaker")),
    ("off pool", plant(["idle", "vignettes"], [v for v in raw()["idle"]["vignettes"] if not v.get("off")]),
     ("idle.off.winter", "empty_pool")),
]


@pytest.mark.parametrize("data,expect", [p[1:] for p in PLANTS], ids=[p[0] for p in PLANTS])
def test_each_check_goes_red_on_a_planted_fault(data: dict[str, Any], expect: tuple[str, str]) -> None:
    assert expect in problems(data)


def test_load_content_raises_with_every_problem(tmp_path: Path) -> None:
    d = plant(["lines", 0, "speaker"], "nobody", plant(["visits", 0, "case"], "nobody"))
    for k, v in d.items():
        (tmp_path / f"{k}.json").write_text(json.dumps(v), encoding="utf-8")
    with pytest.raises(ContentCheckError) as e:
        load_content(tmp_path)
    assert {p.reason for p in e.value.problems} >= {"unknown_id"} and len(e.value.problems) >= 2


def test_a_malformed_case_reports_its_path_inside_cases() -> None:
    d = raw()
    del d["cases"][0]["truth"]
    with pytest.raises(engine.ContentFormatError) as e:
        cases_from_data(d["cases"])
    assert (e.value.where, e.value.reason) == ("cases[0].truth", "missing_field")
