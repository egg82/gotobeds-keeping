"""Wilf's forgetting when his eels were left (#1134): a sibling visit brings a copy of his Agnes bundle whose eel herb reads
the night on your step, since he never sold the shop an eel."""
import json
from copy import deepcopy
from pathlib import Path
from typing import Any, TypeGuard

import pytest

from gotobeds_app.services import shipped
from tests.api.test_make_http import Maker, Save
from tests.content.at_counter import beats_at_counter
from tests.content.forget.start import BURNT, WILF, at

LIB = shipped()
CONTENT = Path(__file__).parents[3] / "gotobeds_app" / "content" / "data"
DATA = CONTENT / "workings" / "forgettings.json"
DARE = "wilf_forget_dare"
LEFT = (("agnes_walks_home", "seen"), ("wilf_eels", "left"))
STEP = "the night on your step with the eel"


def _raw(case: str) -> dict[str, Any]:
    return next(c for c in json.loads(DATA.read_text()) if c["id"] == case)


def _without_that_memory(case: dict[str, Any]) -> dict[str, Any]:
    herbs = [h for h in case["herbs"] if h["id"] != "eel"]
    return {**case, "id": None, "herbs": herbs}


def _twins_differ(base: dict[str, Any], copy: dict[str, Any]) -> list[str]:
    """What the copy changes beyond its id and the eel herb's memory."""
    a, b = _without_that_memory(base), _without_that_memory(copy)
    found = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
    eel_a = next(h for h in base["herbs"] if h["id"] == "eel")
    eel_b = next(h for h in copy["herbs"] if h["id"] == "eel")
    found += [f"eel.{k}" for k in eel_a.keys() | eel_b.keys() if k != "memory" and eel_a.get(k) != eel_b.get(k)]
    return found


def test_the_copy_differs_from_wilfs_bundle_only_in_the_eel_herbs_memory() -> None:
    base, copy = _raw("wilf_agnes"), _raw("wilf_agnes_dare")
    assert _twins_differ(base, copy) == []
    eel_a = next(h for h in base["herbs"] if h["id"] == "eel")
    eel_b = next(h for h in copy["herbs"] if h["id"] == "eel")
    assert (eel_a["memory"], eel_b["memory"]) == ("the first eel he sold you", STEP)


@pytest.mark.parametrize("plant", ["rule", "outcomes", "tie", "piece", "eel_rule"])
def test_a_planted_change_to_the_copy_turns_the_check_red(plant: str) -> None:
    base, copy = _raw("wilf_agnes"), _raw("wilf_agnes_dare")
    if plant == "rule":
        copy["herbs"][0]["rule"] += " "
    elif plant == "outcomes":
        copy["outcomes"] = {**copy["outcomes"], "wish_lost": "wilf_eel_kept"}
    elif plant == "tie":
        copy["ties"] = copy["ties"][:-1]
    elif plant == "piece":
        copy["herbs"][1]["memory"] = "something else"
    else:
        next(h for h in copy["herbs"] if h["id"] == "eel")["ingredient"] = "sage"
    assert _twins_differ(base, copy) != []


def test_each_visit_comes_in_its_own_eel_state() -> None:
    assert beats_at_counter(at(79, results=(*BURNT, *WILF))) == ["wilf_forget"]
    assert beats_at_counter(at(79, results=(*BURNT, *LEFT))) == ["wilf_forget_dare"]
    assert beats_at_counter(at(79, results=LEFT)) == []


def test_each_visit_brings_its_own_case() -> None:
    forgets = {v.id: r.forgets for v in LIB.content.visits if v.id.startswith("wilf_forget")
               for r in v.on_outcome.values()}
    assert forgets == {"wilf_forget": "wilf_agnes", "wilf_forget_dare": "wilf_agnes_dare"}


def test_the_left_path_forgetting_shows_the_new_memory_over_http(make_client: Maker) -> None:
    client = Save(make_client).client
    left = client.get("/api/forgettings/wilf_agnes_dare").json()
    traded = client.get("/api/forgettings/wilf_agnes").json()
    assert {h["id"]: h["memory"] for h in left["herbs"]}["eel"] == STEP
    assert {h["id"]: h["memory"] for h in traded["herbs"]}["eel"] == "the first eel he sold you"


def _read(name: str) -> Any:
    return json.loads((CONTENT / name).read_text())


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _is_dict(x: object) -> TypeGuard[dict[str, Any]]:
    return isinstance(x, dict)


def _swap(x: Any) -> Any:
    """`x` with the sibling visit's id read as the original's, the one key a copy changes."""
    if isinstance(x, str):
        return "wilf_forget" if x == DARE else x
    if _is_list(x):
        return [_swap(y) for y in x]
    if _is_dict(x):
        return {k: _swap(y) for k, y in x.items()}
    return x


def _scene_drift(scenes: list[dict[str, Any]]) -> list[str]:
    """The `_dare` scenes that differ from the original they copy in anything but id and the visit their `when` reads."""
    by_id = {s["id"]: s for s in scenes}
    copies = ["echo_wilf_forget_dare", "echo_wilf_forget_lapsed_dare", "echo_wilf_promise_lapsed_dare"]
    return [i for i in copies if {**_swap(by_id[i]), "id": None} != {**by_id[i.removesuffix("_dare")], "id": None}]


def _grimoire_drift(entries: list[dict[str, Any]]) -> list[str]:
    by_id = {e["id"]: e for e in entries}
    pairs = {"wilf_forgot_dare": "wilf_forgot", "wilf_twelve_dare": "wilf_twelve"}
    return [c for c, o in pairs.items() if {**_swap(by_id[c]), "id": None} != {**by_id[o], "id": None}]


def _once(conditions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [c for i, c in enumerate(conditions) if c not in conditions[:i]]


def _news_drift(news: list[dict[str, Any]]) -> list[str]:
    """Each news line that reads the sibling visit must read it as it reads the original: a line carrying both conditions
    holds them equal, a line copied for the sibling equals the line it copies."""
    named = [n for n in news if DARE in json.dumps(n["when"])]
    assert sorted({n["line"] for n in named}) == ["wilf_news_green_19", "wilf_news_green_19_dodge",
                                                  "wilf_news_stone_skimming", "wilf_news_stone_skimming_dodge"]
    found: list[str] = []
    for n in named:
        swapped = {**_swap(n), "when": _once(_swap(n["when"]))}
        both = [c for c in n["when"] if c.get("beat") == "wilf_forget"]
        if both:
            alone = {**n, "when": [c for c in n["when"] if c.get("beat") != DARE]}
            ok = swapped == alone
        else:
            ok = any({**_swap(n), "when": _once(_swap(n["when"]))} == m for m in news if m["line"] == n["line"] and m is not n
                     and DARE not in json.dumps(m["when"]))
        if not ok:
            found.append(n["line"])
    return found


def _news() -> list[dict[str, Any]]:
    return next(v for v in _read("villagers.json") if v["id"] == "wilf")["news"]


def test_each_echo_scene_equals_the_scene_it_copies_in_all_but_its_id_and_visit() -> None:
    assert _scene_drift(_read("scenes.json")) == []


def test_each_grimoire_entry_equals_the_entry_it_copies_in_all_but_its_id_and_visit() -> None:
    assert _grimoire_drift(_read("grimoire.json")["entries"]) == []


def test_each_news_line_reads_the_sibling_as_it_reads_the_original() -> None:
    assert _news_drift(_news()) == []


def test_a_planted_change_to_a_copied_scene_turns_its_check_red() -> None:
    scenes = _read("scenes.json")
    next(s for s in scenes if s["id"] == "echo_wilf_forget_lapsed_dare")["lines"].reverse()
    assert _scene_drift(scenes) == ["echo_wilf_forget_lapsed_dare"]


def test_a_planted_change_to_a_copied_grimoire_entry_turns_its_check_red() -> None:
    entries = _read("grimoire.json")["entries"]
    next(e for e in entries if e["id"] == "wilf_twelve_dare")["text"] += "."
    assert _grimoire_drift(entries) == ["wilf_twelve_dare"]


@pytest.mark.parametrize("line", ["wilf_news_stone_skimming", "wilf_news_green_19_dodge"])
def test_a_planted_change_to_a_news_line_turns_its_check_red(line: str) -> None:
    news = deepcopy(_news())
    mine = next(n for n in news if n["line"] == line and DARE in json.dumps(n["when"]))
    dare = next(c for c in mine["when"] if c.get("beat") == DARE)
    dare["is"] = dare["is"][:-1]
    assert _news_drift(news) == [line]
