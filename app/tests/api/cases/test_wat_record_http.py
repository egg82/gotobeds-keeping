"""Wat's kit renewal, served the wrong answer that still meets the real trouble, keeps one verdict in the grimoire
(docs/decisions/grimoire.md, "A wrong answer names the misread row"): a record that names a misread row does not also
say the answer was the real trouble, and one that names none does."""
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_kit_renewal"
REAL_TROUBLE = "That was the real trouble."


def served(make_client: Maker, condition: str, remedy: str) -> list[str]:
    """The lines of the record Wat's renewal keeps once it is served `remedy` for `condition`."""
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == VISIT else engine.EndSlot())
    seed(save, lambda s: engine.Serve(VISIT, condition, remedy) if engine.counter(s, world) == VISIT else None)
    pages: list[dict[str, Any]] = save.client.get(f"/api/saves/{save.id}/grimoire").json()["customers"]
    [entry] = [e for p in pages for e in p["entries"] if e["id"] == f"case_{VISIT}"]
    return list(entry["record"]["lines"])


def test_a_misread_answer_that_meets_the_real_trouble_says_only_what_it_misread(make_client: Maker) -> None:
    lines = served(make_client, "keeping_holds", "not_due")
    assert lines[0] == "Found: It holds till Michaelmas"
    assert lines[1].startswith('"Kit wants the keeping to stop" was Yes.')
    assert REAL_TROUBLE not in lines and "Not what was asked. What was wrong." not in lines


def test_an_answer_that_misreads_nothing_and_meets_the_real_trouble_says_so(make_client: Maker) -> None:
    lines = served(make_client, "kit_asking", "tell_kit")
    assert lines[0] == "Found: Kit's asking to grow" and lines[-1] == REAL_TROUBLE
