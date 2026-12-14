"""Every scene split on `lettice_forget` covers every result: `brother_burnt` hears the brother variant and every other
result hears the remembering one, unmet and owed included, so no save hears neither or both
(docs/decisions/endings.md, "The patron who trusts you most picks the ending")."""
from dataclasses import replace

from gotobeds_app.engine import When, read_when
from gotobeds_app.engine.content.model_days import Scene
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import results_of

WORLD = shipped().world()
SCENES = [replace(s, when=read_when(WORLD.content, s)) for s in WORLD.content.scenes]
"""Each scene with the `when` it reads: a base with variants reads the states they leave (`content/variants/reads.py`)."""
STANDING = [*results_of("lettice_forget"), "unmet", "owed"]
"""Every result the shipped visit can leave, and the two standings a beat without a result can have."""
TELLS_ONE_RESULT = {"epi_lettice_refused_marsh", "spread_lettice_remembers_unstarted", "spread_lettice_boy_remembers"}
"""Scenes that tell what one result did (a refusal) beside the forgetting, not the remembering side of a split: with her way unstarted
Spread thin says nothing of Lettice's brother where her forgetting was never asked or put off."""


def _forget(scene: Scene) -> tuple[str, ...] | None:
    return next((c.states for c in scene.when.conditions if c.beat == "lettice_forget"), None) if scene.when else None


def _splits(scenes: list[Scene]) -> list[list[Scene]]:
    """The scenes that share every other condition (at least one) and differ on `lettice_forget`, one list per split."""
    groups = dict[tuple[When, ...], list[Scene]]()
    for s in scenes:
        if s.when is not None and _forget(s) is not None:
            rest = tuple(c for c in s.when.conditions if c.beat != "lettice_forget")
            if rest and s.id not in TELLS_ONE_RESULT:
                groups.setdefault(rest, []).append(s)
    return [g for g in groups.values() if len(g) > 1 and any(_forget(s) == ("brother_burnt",) for s in g)]


def _hears(split: list[Scene], standing: str) -> list[str]:
    return [s.id for s in split if standing in (_forget(s) or ())]


def test_every_split_scene_covers_every_result_exactly_once() -> None:
    splits = _splits(SCENES)
    assert {x.id for g in splits for x in g} >= {"sent_cups_remembers", "led_lettice_remembers"} and len(splits) >= 7 and "brother_burnt" in STANDING and len(STANDING) >= 6
    for split in splits:
        for standing in STANDING:
            heard = _hears(split, standing)
            assert len(heard) == 1, (standing, [s.id for s in split], heard)
            assert (heard[0] in [s.id for s in split if _forget(s) == ("brother_burnt",)]) == (standing == "brother_burnt")


def test_a_planted_gap_in_a_split_is_caught() -> None:
    split = next(g for g in _splits(SCENES) if any(x.id == "sent_cups_remembers" for x in g))
    assert _hears(split, "owed")
    cut = [replace(s, when=_without(s, "owed")) for s in split]
    assert _hears(cut, "owed") == []


def _without(scene: Scene, state: str) -> When:
    assert scene.when is not None
    first, *also = (replace(c, states=tuple(x for x in c.states if x != state)) if c.beat == "lettice_forget" else c
                    for c in scene.when.conditions)
    return replace(first, also=tuple(also))
