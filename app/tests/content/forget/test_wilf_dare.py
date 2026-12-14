"""Wilf's forgetting when his eels were left (#1134): a sibling visit brings a copy of his Agnes bundle whose eel herb reads
the night on your step, since he never sold the shop an eel."""
import json
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.services import shipped
from tests.api.test_make_http import Maker, Save
from tests.content.forget.test_forget_later_visits import BURNT, WILF, at, beats_at_counter

LIB = shipped()
DATA = Path(__file__).parents[3] / "gotobeds_app" / "content" / "data" / "workings" / "forgettings.json"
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
