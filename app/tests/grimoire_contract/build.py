"""Worlds for the grimoire contract tests: the make contract's world (`make_contract/build.py`) with salt brought by
trade instead of the herb bed, so its tags are learned only by use, and a grimoire of the given entries."""
from typing import Any

from gotobeds_app.engine import World, content_from_data

from tests.make_contract import build as mb
from tests.visits_contract import build as vb

SRC = {"source": "draft"}
WORDS = {"found": "Found:", "real_trouble": "What was wrong.", "not_seen_to": "Not seen to.", "let_go": "Had to let it go.", "yes": "Yes", "no": "No",
         "misread_one": '"{row}" was {truth}. {condition} needs {has}.',
         "misread_two": '"{row1}" was {truth1}, and "{row2}" was {truth2}. {condition} needs both the other way.',
         "misread_ring": '"{row}" was {truth}, and {ring} shows it. {condition} needs {has}.'}
"""The words every case record shares, with the three templates a wrong answer's line is made from."""
TAGS = [{"id": "warming", "name": "warming"}, {"id": "binding", "name": "binding"}]


def entry(ident: str, learned: dict[str, Any] | list[dict[str, Any]] | None = None, about: str = "salt", kind: str = "fact",
          closes: str | None = None) -> dict[str, Any]:
    e: dict[str, Any] = {"id": ident, "about": {"ingredient": about}, "hand": "mine", "kind": kind, "text": ident, **SRC}
    if learned is not None:
        e["learned"] = learned
    if closes is not None:
        e["closes"] = closes
    return e


def content_data(entries: list[dict[str, Any]]) -> dict[str, Any]:
    data = mb.content_data()
    for x in data["ingredients"]:
        x["tags"] = ["warming"]
        if x["id"] == "salt":
            x["from"] = [{"kind": "trade", "villager": "wilf"}]
    data["grimoire"] = {"tags": TAGS, "entries": entries}
    return data


def world(*entries: dict[str, Any]) -> World:
    return World(vb.calendar(), content_from_data(content_data(list(entries))), vb.cases())
