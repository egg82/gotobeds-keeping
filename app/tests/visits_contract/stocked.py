"""A world with stock and recipes, built on the visits fixtures (`build.py`): `salt` (on hand 3) and the kept `eel`
(on hand 1) are ingredients; `tea` (on hand 9) and `brine` (none) are counter remedies. Recipes: `brew` (2 salt, 2
hours, makes `tea`, known from day 1's afternoon), `pickle` (1 salt and the kept eel, 1 hour, makes `brine`, its
unchanged line `l_still`, known from day 2's morning), and `late` (1 salt, 1 hour, makes `brine`, known from day 1's
night). On case_a's visits with a due day, the `cured_a` outcome owes `tea` (promised line `l_promise`) and `worse_a`
owes `brine` (no promised line); `slept_a` and every other visit's outcomes owe nothing. Each of those visits calls back
for a remedy set aside by its own return scene, `r_<visit id>` (cast Wilf, line `l_back`)."""
from collections.abc import Sequence
from typing import Any

from gotobeds_app.engine import World, content_from_data

from tests.visits_contract import build as b


def content_data(played: Sequence[tuple[int, dict[str, list[str]]]], tea: int = 9, salt: int = 3) -> dict[str, Any]:
    d = b.content_data(played)
    d["ingredients"] = [
        {"id": "salt", "name": "Salt", "from": [{"kind": "herb_bed"}], "on_hand": salt, "source": "draft"},
        {"id": "eel", "name": "Eel", "from": [{"kind": "herb_bed"}], "kept": True, "on_hand": 1, "source": "draft"},
    ]
    d["remedies"] = [{"id": "tea", "name": "Tea", "on_hand": tea, "source": "draft"},
                     {"id": "brine", "name": "Brine", "source": "draft"}]
    for ident in ("l_still", "l_promise", "l_back"):
        d["lines"].append({"id": ident, "speaker": "shop", "mood": "neutral", "text": ident, "source": "draft"})
    d["recipes"] = [
        {"id": "brew", "inputs": {"salt": 2}, "hours": 2, "makes": "tea", "known_from": {"day": 1, "slot": "afternoon"},
         "source": "draft"},
        {"id": "pickle", "inputs": {"salt": 1, "eel": 1}, "hours": 1, "makes": "brine", "unchanged": "l_still",
         "known_from": {"day": 2, "slot": "morning"}, "source": "draft"},
        {"id": "late", "inputs": {"salt": 1}, "hours": 1, "makes": "brine", "known_from": {"day": 1, "slot": "night"},
         "source": "draft"},
    ]
    for visit in d["visits"]:
        if visit["kind"] == "diagnosis" and visit["case"] == "case_a" and "due_in_days" in visit:
            visit["on_outcome"] = {
                "cured_a": {"meets": "real_problem", "line": "l_out", "hands_over": "tea", "promised": ["l_promise"]},
                "worse_a": {"meets": "neither", "line": "l_out", "hands_over": "brine"},
                "slept_a": {"meets": "request", "line": "l_out"},
            }
            visit["returns"] = f"r_{visit['id']}"
            d["scenes"].append({"id": visit["returns"], "cast": ["wilf"], "lines": ["l_back"], "source": "draft"})
    return d


def world(played: Sequence[tuple[int, dict[str, list[str]]]] = b.STANDARD, tea: int = 9, salt: int = 3) -> World:
    return World(b.calendar(), content_from_data(content_data(played, tea, salt)), b.cases())
