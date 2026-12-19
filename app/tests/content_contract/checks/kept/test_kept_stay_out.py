"""Nothing kept crosses the step (the story bible's magic rules, the step): a scene or visit that casts a kept person, placed
after the beat that keeps them, and whose `when` lets that beat stand kept, must say the scene is `outside`, or it is held by
id in `kept_inside.json`. The ledger is #1226's sweep of Bryony: a row whose beat now says `outside`, is gone or no longer
admits her kept is stale, so it only shrinks. The check reads fields (`cast`, `villager`, `when`, `outside`, the days), never
a word of text. Only Bryony is kept by a result a `when` can read; a second kept person is one more row of `KEPT`."""
import json
from collections.abc import Iterable, Mapping
from dataclasses import replace
from pathlib import Path

from gotobeds_app.engine import Scene, When
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from gotobeds_app.services import shipped

KEPT = {"bryony": ("bryony_asks_seventeen", "bryony_kept")}
"""Each kept person: the beat whose result keeps them, and that result."""
LEDGER = Path(__file__).with_name("kept_inside.json")


def admits(when: When | None, beat: str, state: str) -> bool:
    """`when` can hold with `beat` standing `state`: no condition on that beat leaves the state out."""
    return all(state in c.states for c in (when.conditions if when is not None else ()) if c.beat == beat)


def first_days(days: Iterable[tuple[int, Iterable[str]]]) -> dict[str, int]:
    """The first played day each beat id is placed on."""
    out: dict[str, int] = {}
    for day, ids in days:
        for i in ids:
            out.setdefault(i, day)
    return out


def inside(scenes: Iterable[Scene], visits: Iterable[tuple[str, str, When | None]], reads: Mapping[str, When],
           placed: Mapping[str, int]) -> set[tuple[str, str]]:
    """Every (kind, id) of a scene or visit of a kept person that can play after their keeping, not `outside`."""
    found: set[tuple[str, str]] = set()
    for who, (beat, state) in KEPT.items():
        kept_from = placed[beat]
        for s in scenes:
            if who in s.cast and not s.outside and placed.get(s.id, 0) > kept_from and admits(reads.get(s.id, s.when), beat, state):
                found.add(("scene", s.id))
        for vid, villager, when in visits:
            if villager == who and placed.get(vid, 0) > kept_from and admits(when, beat, state):
                found.add(("visit", vid))
    return found


def shipped_inside(extra: tuple[Scene, ...] = ()) -> set[tuple[str, str]]:
    content = shipped().content
    placed = first_days((d.day, (i for ids in d.beats.values() for i in ids)) for d in content.days.played)
    return inside((*content.scenes, *extra), [(v.id, v.villager, v.when) for v in content.visits], content.reads,
                  {**placed, **{s.id: 300 for s in extra}})


def held() -> set[tuple[str, str]]:
    return {(r["kind"], r["id"]) for r in json.loads(LEDGER.read_text())["held"]}


def test_every_kept_person_scene_is_outside_or_held_and_every_held_row_is_one() -> None:
    found = shipped_inside()
    assert found, "the check saw no beat of a kept person, so it can no longer see them"
    assert (sorted(found - held()), sorted(held() - found)) == ([], []), "new: mark the scene `outside`; stale: delete its row"


def test_a_planted_kept_scene_without_outside_is_caught_and_outside_clears_it() -> None:
    content = shipped().content
    base = next(s for s in content.scenes if s.id == "echo_bryony_reeds_salved_kept")
    assert base.outside and ("scene", base.id) not in shipped_inside()
    planted = replace(base, id="planted_kept_inside", outside=False, when=None)
    assert ("scene", "planted_kept_inside") in shipped_inside((planted,))
    assert ("scene", "planted_kept_inside") not in shipped_inside((replace(planted, outside=True),))
    unkept = replace(planted, when=when_from_data([{"beat": "bryony_asks_seventeen", "is": ["declined"]}], "planted"))
    assert ("scene", "planted_kept_inside") not in shipped_inside((unkept,))
