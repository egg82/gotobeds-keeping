"""The shipped content (gotobeds_app/content/data/): it loads clean, day one holds what the story gives it, and every
load-time check goes red on a planted fault, so a clean load means something."""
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
from gotobeds_app.minigames.diagnosis import check_case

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


def test_day_one_brings_one_new_thing_a_slot_diagnosis_making_then_a_trade_and_a_wait() -> None:
    day = LIB.content.days.played[0]
    assert day.day == 1
    assert day.beats[engine.Slot.MORNING] == ("bryony_gran_tired", "sleep_tea_label")
    assert day.beats[engine.Slot.AFTERNOON] == ()
    assert day.beats[engine.Slot.NIGHT] == ("wilf_eels", "salt_jar_empty")
    scenes = {s.id: s for s in LIB.content.scenes}
    assert scenes["sleep_tea_label"].guides_make == "sleep_tea"
    assert scenes["bryony_back_for_tea"].when is None  # the engine places it once the tea is set aside for her
    assert next(v for v in LIB.content.visits if v.id == "bryony_gran_tired").returns == "bryony_back_for_tea"
    assert scenes["salt_jar_empty"].when == engine.When("wilf_eels", ("traded",))  # the wait for the cart comes after he goes
    assert scenes["salt_jar_empty"].lines == ("wilf_takes_salve", "salt_jar_empty")  # his side of the trade closes before the jar


def test_bryony_walks_back_in_on_day_four_with_what_each_remedy_came_to_or_the_tea_still_owed() -> None:
    day = next(d for d in LIB.content.days.played if d.day == 4)
    visit = next(v for v in LIB.content.visits if v.id == "bryony_gran_tired")
    scenes = {s.id: s for s in LIB.content.scenes}
    whens = [scenes[b].when for b in day.beats[engine.Slot.MORNING] if b in scenes]
    assert sorted(o for w in whens if w is not None for o in w.states) == sorted([*visit.on_outcome, "owed"])
    assert all(w is not None and w.beat == visit.id for w in whens)


def test_the_guided_case_is_tiny_and_passes_the_solver() -> None:
    visit = next(v for v in LIB.content.visits if v.guided)
    case = LIB.cases[visit.case or ""]
    verdict = check_case(case)
    assert verdict.ok and len(case.features) <= 3 and len(case.conditions) <= 3
    assert visit.on_outcome[case.remedy(verdict.winners[0].remedy).outcome].meets == "real_problem"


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


def test_the_kept_eel_comes_only_by_trade_for_a_counter_remedy() -> None:
    eel = next(i for i in LIB.content.ingredients if i.kept)
    assert [s.kind for s in eel.supplies] == ["trade"]
    trade = next(v for v in LIB.content.visits if eel.id in v.offers)
    assert trade.wants and set(trade.wants) <= {r.id for r in LIB.content.remedies}


def test_the_shop_starts_without_salt_and_the_carter_brings_it() -> None:
    salt = next(i for i in LIB.content.ingredients if i.id == "salt")
    assert salt.on_hand == 0
    assert [(s.kind, s.ref) for s in salt.supplies] == [("event", "carter"), ("trade", "josiah")]
    assert "carter" not in {e.id for e in LIB.calendar.facts(1).events}
    assert "carter" in {e.id for e in LIB.calendar.facts(2).events}
    day_two = next(d for d in LIB.content.days.played if d.day == 2)
    cart = next(v for v in LIB.content.visits if v.id in day_two.beats[engine.Slot.MORNING])
    assert (cart.villager, cart.kind, cart.offers) == ("josiah", "trade", ("salt",))


def test_the_yawn_is_a_shop_beat_between_her_two_attempts() -> None:
    gran = next(v for v in LIB.content.visits if v.id == "bryony_gran_tired")
    assert gran.request[:3] == ("bryony_asks_for_gran", "bryony_yawns", "bryony_asks_again")
    line = next(x for x in LIB.content.lines if x.id == "bryony_yawns")
    yawn = [s for s in line.spans if s.cue == "yawn"]
    assert line.speaker == "shop"
    assert len(yawn) == 1 and engine.Piece("feature", "bryony_yawning") in yawn[0].points_at


def test_week_one_ends_with_the_walk_on_a_clear_morning_and_an_arc() -> None:
    [last] = [d for d in LIB.content.days.played if d.day <= 7 and d.ends_arc]
    assert (last.day, last.beats[engine.Slot.MORNING][0]) == (7, "walk_to_third_post")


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
    ("collects", plant(["scenes", 2, "collects"], "nothing"), ("scenes[2].collects", "unknown_id")),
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
