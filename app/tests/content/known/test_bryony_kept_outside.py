"""Once Bryony is kept she does not cross the step (#1226; story bible, magic rules, the step): each echo of her hands or
wrists, and her arrival at Wat's cough, has a kept variant in place of the plain one, so exactly one of the two comes in every
state, and the June basket in the two kept answers is held out over the sill."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Next, Slot, State, apply, counter, new_game
from gotobeds_app.services import shipped

WORLD = shipped().world()
KEPT = ("bryony_asks_seventeen", "bryony_kept")
TAUGHT = (("wat_teaches_calling", "browband_called"),)
PAIRS = {
    "reeds left": (177, (*TAUGHT, ("bryony_reed_cuts", "left")), "echo_bryony_reeds_left"),
    "reeds salved": (177, (*TAUGHT, ("bryony_reed_cuts", "traded")), "echo_bryony_reeds_salved"),
    "fen left": (275, (*TAUGHT, ("bryony_fen_edge", "left")), "echo_bryony_fen_left"),
    "fen salved": (275, (*TAUGHT, ("bryony_fen_edge", "traded")), "echo_bryony_fen_salved"),
    "Kit's cough": (275, (("wat_kit_cough", "declined"),), "echo_wat_kit_cough"),
}


def came(day: int, results: tuple[tuple[str, str], ...]) -> list[str]:
    state: State | None = replace(new_game(2, WORLD), day=day, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON],
                                  results=results, stock=())
    out: list[str] = []
    while state is not None and (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


@pytest.mark.parametrize(("day", "results", "base"), PAIRS.values(), ids=PAIRS)
def test_kept_she_is_met_at_the_step_and_otherwise_as_before(day: int, results: tuple[tuple[str, str], ...], base: str) -> None:
    kept = came(day, (*results, KEPT))
    assert f"{base}_kept" in kept and base not in kept
    for other in ("unmet", "declined", "left", "none"):
        plain = came(day, (*results, (KEPT[0], other)))
        assert base in plain and f"{base}_kept" not in plain


def test_the_variants_say_what_the_issue_gives() -> None:
    lines = WORLD.content.line_by_id
    said = {i: lines[i].text for i in ("bryony_june_basket_kept", "echo_bryony_at_step", "echo_bryony_fen_salved_kept")}
    assert said == {"bryony_june_basket_kept": "Bryony stops at the step with the basket and holds it out to you over the sill. "
                                              "She doesn't try to come in.",
                    "echo_bryony_at_step": "Bryony stops at the step.",
                    "echo_bryony_fen_salved_kept": "Bryony holds the basket out to you over the sill with her sleeves rolled up. "
                                                   "The bramble scratches on her wrists are as red as the day she got them."}
    scenes = WORLD.content.scene_by_id
    assert all(scenes[s].lines[0] == "bryony_june_basket_kept" for s in ("bryony_seventeen_sundew", "bryony_seventeen_nothing"))
    assert all(scenes[s].lines[0] == "bryony_june_basket" for s in ("echo_bryony_asks_seventeen", "bryony_eighteen_anyway",
                                                                   "bryony_seventeen_broken"))
