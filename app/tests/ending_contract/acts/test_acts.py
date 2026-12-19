"""An ending's big act is a line with an `act` (the words of the button on the card before it, `Line.act`). A scene never
opens on one (`act_opens_scene`, `content/endings/act_checks.py`), and each version of an ending's act scene carries one."""
from dataclasses import replace

from gotobeds_app.content.endings.act_checks import check_acts
from gotobeds_app.content.when_checks import conditions
from gotobeds_app.engine import Content, Scene
from tests.ending_contract.shipped_walk import shipped_world

ACT_SCENES = {"nine_nights": ("nine_dusk",), "honest_prices": ("honest_calling",), "the_broker": ("broker_calling_dusk",),
              "sent_home": ("sent_drink",), "led_home": ("led_drink", "led_dusk")}
"""Per ending, the id stems of its scenes that hold the big act; a version is a scene of that ending whose id starts with one."""
BUTTONS = {"nine_dusk": "Set the lamp in the window", "nine_dusk_step": "Set the lamp in the window",
           "honest_calling": "Seal the bottle", "honest_calling_step": "Seal the bottle", "broker_calling_dusk": "Seal the bottle",
           "sent_drink": "Drink", "led_drink": "Drink", "led_dusk": "Set the lamp in the window"}


def versions(content: Content, ending: str) -> list[Scene]:
    """Every scene keyed on `ending` whose id starts with one of its act stems."""
    stems = ACT_SCENES[ending]
    return [s for s in content.scenes if s.id.startswith(stems) and any(c.ending == ending for _, c in conditions(s.when, s.id))]


def act_gaps(content: Content) -> list[str]:
    """Each version of each table ending's act scene that does not carry exactly one act line, behind a first card."""
    acts = {x.id for x in content.lines if x.act is not None}
    out: list[str] = []
    for ending in ACT_SCENES:
        found = versions(content, ending)
        out += [f"{ending}: no version found"] * (not found)
        for s in found:
            at = [i for i, x in enumerate(s.lines) if x in acts]
            if len(at) != 1 or at[0] == 0:
                out.append(f"{s.id}: act lines at {at}")
    return out


def test_every_version_of_each_acts_scene_carries_one_act_behind_a_first_card():
    content = shipped_world().content
    assert act_gaps(content) == []
    assert {s.id for e in ACT_SCENES for s in versions(content, e)} == set(BUTTONS)
    said = {x.id: x.act for x in content.lines}
    assert {s.id: said[next(x for x in s.lines if said[x] is not None)] for e in ACT_SCENES for s in versions(content, e)} == BUTTONS


def test_no_scene_opens_on_an_act_and_the_check_would_say_so():
    content = shipped_world().content
    assert list(check_acts(content)) == []
    first = next(s for s in content.scenes if s.id == "honest_calling_step")
    opener = replace(first, id="opens_on_act", lines=("honest_sealed", *first.lines[:2]))
    planted = replace(content, scenes=(*content.scenes, opener))
    assert [(p.where, p.reason) for p in check_acts(planted)] == [(f"scenes[{len(content.scenes)}].lines[0]", "act_opens_scene")]


def test_the_table_check_sees_an_act_dropped_from_the_line_every_version_shares():
    content = shipped_world().content
    bare = replace(content, lines=tuple(replace(x, act=None) if x.id == "honest_sealed" else x for x in content.lines))
    assert act_gaps(bare) == ["honest_calling: act lines at []", "honest_calling_step: act lines at []"]


def test_the_table_check_sees_a_later_version_that_names_the_act_in_a_line_of_its_own():
    content = shipped_world().content
    step = next(s for s in content.scenes if s.id == "honest_calling_step")
    late = replace(step, id="honest_calling_late", lines=tuple("honest_sealed_late" if x == "honest_sealed" else x for x in step.lines))
    sealed = next(x for x in content.lines if x.id == "honest_sealed")
    planted = replace(content, scenes=(*content.scenes, late), lines=(*content.lines, replace(sealed, id="honest_sealed_late", act=None)))
    assert act_gaps(planted) == ["honest_calling_late: act lines at []"]
