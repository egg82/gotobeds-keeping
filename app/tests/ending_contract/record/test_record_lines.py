"""The lines that judge the counter, keyed on its record (docs/decisions/endings.md, "The counter's record"): for each
group, every band and cause plays exactly one of the group's scenes, or deliberately none. The shipped walk's record is
its one wrong serve (poor, wrong); a planted state adds right serves of a winning answer and let-down rows."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import State
from gotobeds_app.engine.standing.record import KEPT_BROKEN, POOR_BROKEN, record
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import fixed, seen, shipped_world, walk

ROWS = {"poor wrong": (0, 0), "poor broken": (3, POOR_BROKEN), "poor both": (0, POOR_BROKEN), "mixed": (1, 0),
        "mixed broken": (3, KEPT_BROKEN + 1), "kept": (3, KEPT_BROKEN)}
"""Each record's right serves added to the walk's one wrong serve, and promises broken."""
LED, BROKER = "led_stays", "broker_close_stays"


def planted(state: State, right: int, broken: int) -> State:
    (visit, _, _), = state.diagnosed
    answer = winners(shipped().cases[shipped_world().content.visit_by_id[visit].case or ""])[0]
    return replace(state, diagnosed=(*state.diagnosed, *((visit, answer.condition, answer.remedy),) * right),
                   let_down=(*state.let_down, *((visit, "none", 5),) * broken))


def _morning(name: str, made: bool) -> list[str]:
    state = planted(walk(), *ROWS[name])
    state = replace(state, made=tuple(sorted({**dict(state.made), **({"linctus": 1} if made else {})}.items())))
    return [b for _, _, b in seen(replace(state, ending=None), 284)[0] if b.startswith("shop_last_morning")]


def _closing(ending: str, kind: str, colouring: str, name: str, prefix: str, until: int) -> list[str]:
    years, slept = {"years": (6, 2), "light": (1, 3)}.get(colouring, (0, 0))
    state = planted(fixed(ending, kind, colouring), *ROWS[name])
    state = replace(state, workings=tuple((d, "keeping") for d in range(1, years + 1)), slept=tuple(range(2, 2 + slept)))
    return [b for _, _, b in seen(state, until)[0] if b.startswith(prefix)]


def test_the_planted_records_stand_in_the_bands_and_causes_they_are_named_for() -> None:
    w = shipped_world()
    found = {n: (record(planted(walk(), *r), w).band, record(planted(walk(), *r), w).cause) for n, r in ROWS.items()}
    assert found == {"poor wrong": ("poor", "wrong"), "poor broken": ("poor", "broken"), "poor both": ("poor", "both"),
                     "mixed": ("mixed", "none"), "mixed broken": ("mixed", "none"), "kept": ("kept", "none")}


@pytest.mark.parametrize(("name", "made", "unmade"), [
    ("poor wrong", "shop_last_morning_middling", "shop_last_morning_unmade_poor"),
    ("poor broken", "shop_last_morning_broken", "shop_last_morning_unmade_poor"),
    ("poor both", "shop_last_morning_middling", "shop_last_morning_unmade_poor"),
    ("mixed", "shop_last_morning", "shop_last_morning_unmade"),
    ("mixed broken", "shop_last_morning", "shop_last_morning_unmade"),
    ("kept", "shop_last_morning", "shop_last_morning_unmade"),
])
def test_the_shops_last_morning_plays_one_scene_by_the_record_and_whether_linctus_was_made(
        name: str, made: str, unmade: str) -> None:
    assert _morning(name, True) == [made] and _morning(name, False) == [unmade]


def test_cobbs_report_is_pinned_only_beside_a_record_that_is_not_poor() -> None:
    lines = {s.id: s.lines for s in shipped().content.scenes}
    pinned = {n for n in ROWS for made in (True, False) for b in _morning(n, made) if "shop_clean_report" in lines[b]}
    assert pinned == {"mixed", "mixed broken", "kept"}
    assert all("shop_linctus_middling" in lines[b] for b in _morning("poor wrong", True))


@pytest.mark.parametrize(("name", "scene"), [
    ("poor wrong", "led_stays_poor"), ("poor broken", "led_stays_poor"), ("poor both", "led_stays_poor"),
    ("mixed", "led_stays_mixed"), ("mixed broken", "led_stays_mixed"), ("kept", "led_stays"),
])
def test_led_home_ends_by_the_record_kept_mixed_or_poor(name: str, scene: str) -> None:
    assert _closing("led_home", "mix", "years", name, LED, 408) == [scene]


@pytest.mark.parametrize(("name", "plain"), [
    ("poor wrong", False), ("poor broken", True), ("poor both", False), ("mixed", True), ("mixed broken", True),
    ("kept", True),
])
@pytest.mark.parametrize(("colouring", "scene"), [("years", BROKER), ("light", BROKER + "_light")])
def test_the_broker_says_you_were_always_better_unless_the_remedies_were_wrong(
        name: str, plain: bool, colouring: str, scene: str) -> None:
    got = _closing("the_broker", "mix", colouring, name, BROKER, 366)
    assert got == [scene if plain else scene + "_hang"]
