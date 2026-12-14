"""Led home in the shipped content: at closing on the ending day Lettice fills the two cups and the shopkeeper drinks the
second, forgetting Ebba as in Sent home, every label going blank; at dusk on the first of the next year's nine nights
Bryony goes out toward the lamp and comes back with a woman already let go, who writes the labels back in while Bryony
tells you who she is, and stays. Memories are always heavy here; only the light version believes her before Bryony
finishes (owner ruling on #111)."""
import pytest

from gotobeds_app.engine import Slot, State
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import fixed, results_of, seen, shipped_world, walk

ENDING_DAY, FIRST_NIGHT = 284, 408
"""The ending day, Thursday 12 November; Tuesday 16 March, the first of the nine nights."""


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = ()) -> State:
    return fixed("led_home", "mix", colouring, None, results)


def _ours(state: State) -> list[tuple[int, Slot, str]]:
    return [(d, s, b) for d, s, b in seen(state, FIRST_NIGHT)[0] if b.startswith("led_")]


def test_the_cups_come_at_closing_on_the_ending_day_and_the_next_scene_is_the_first_night():
    ours = _ours(_in())
    assert ours[0] == (ENDING_DAY, Slot.MORNING, "led_herald")
    assert ours[1:4] == [(ENDING_DAY, Slot.AFTERNOON, b) for b in ("led_cups_remembers", "led_lettice_remembers", "led_drink")]
    assert ours[4] == (FIRST_NIGHT, Slot.AFTERNOON, "led_dusk")


def test_drinking_forgets_ebba_and_blanks_every_label_and_she_writes_them_back_in():
    w, before = shipped_world(), _in()
    drunk = seen(before, ENDING_DAY)[1]
    assert not before.forgot_ebba and drunk.forgot_ebba
    assert set(drunk.forgotten) == {r.id for r in w.content.recipes}
    assert seen(drunk, FIRST_NIGHT)[1].forgotten == ()


@pytest.mark.parametrize(("colouring", "after"), [("memories", ["led_doubt"]), ("sleep", ["led_doubt", "led_sleep"]),
                                                  ("years", ["led_doubt", "led_years"]), ("light", ["led_light"])])
def test_bryony_brings_her_in_on_the_first_night_and_she_writes_the_labels_back_in(colouring: str, after: list[str]):
    night = [b for d, _, b in _ours(_in(colouring)) if d == FIRST_NIGHT]
    assert night == ["led_dusk", "led_nan_shawl", "led_back", "led_labels", *after, "led_stays_poor"]


def test_exactly_one_clause_for_lettice_s_forgetting_shows_for_every_result_it_can_leave():
    w, clauses = shipped_world(), ["led_lettice_forgot", "led_lettice_remembers"]
    for result in results_of("lettice_forget"):
        state = _in("memories", results=(("lettice_forget", result),))
        wanted = "led_lettice_forgot" if result == "brother_burnt" else "led_lettice_remembers"
        assert [c for c in clauses if comes(state, w, c)] == [wanted], result


def _keep_gran_results() -> list[str]:
    """Every result Gran's keeping can leave: what its ring's threading records once it holds, or the visit declined,
    let go untaken or left unanswered."""
    lib, w = shipped(), shipped_world()
    visit = next(v for v in w.content.visits if v.id == "bryony_keep_gran")
    rings = {r.id: r for r in w.content.rings}
    holds = {h for reply in visit.on_outcome.values() if reply.works is not None
             for h in lib.threadings[rings[reply.works].threading or ""].holds.values()}
    assert holds
    return [*sorted(holds), "declined", "none", "left"]


def test_exactly_one_clause_for_nan_shows_for_every_result_her_keeping_can_leave():
    w, clauses = shipped_world(), ["led_nan_scarf", "led_nan_shawl"]
    for result in _keep_gran_results():
        state = _in("years", results=(("bryony_keep_gran", result),))
        wanted = "led_nan_scarf" if result == "gran_kept" else "led_nan_shawl"
        assert [c for c in clauses if comes(state, w, c)] == [wanted], result


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "led_home" for c in s.when.conditions)}
    assert "led_back" in ours and not ours & {b for _, _, b in seen(walk(), FIRST_NIGHT)[0]}
