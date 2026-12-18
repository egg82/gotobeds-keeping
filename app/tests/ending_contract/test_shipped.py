"""The shipped endings: a save that never opens the back room reaches The shop the day after Martinmas, its scenes come in
order, coloured by the counter's record; the ending stays fixed whatever is done after; Abner's last offers,
turned down, are echoed that morning; and the simulator's ending check goes red on a moved ending or a broken rule."""
from dataclasses import replace

from gotobeds_app.engine import Reached, State, WaitFor, apply, ending, finishing_piece, fix
from gotobeds_app.engine.standing.record import KEPT_BROKEN
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped
from gotobeds_app.sim.story.endings import broken_rule, check_ending
from tests.ending_contract.build import on, world
from tests.ending_contract.shipped_walk import beats as _beats, shipped_world as _world, walk as _walk


def _martinmas() -> State:
    return _walk()


def _unfixed(state: State) -> State:
    """`state` with its fixed ending dropped and recomputed from the save: the morning the ending was reached."""
    return fix(replace(state, ending=None), _world())


def test_a_save_that_never_works_a_night_reaches_the_shop_the_day_after_martinmas():
    state = _martinmas()
    assert not state.workings and (state.day, state.beat) == (284, 0)
    assert state.ending == Reached("the_shop", "shop", "few", None), "fixed by the command that reached it"
    assert _beats(state) == ["echo_josiah_round_left", "shop_last_morning_unmade_poor", "shop_maud_unanswered", "shop_few", "shop_kit_unanswered",
                              "shop_new_label_unmade", "cobb_call_forty"]


def test_a_save_that_made_linctus_hears_the_shop_known_for_it_and_its_new_label_beside_ebbas():
    state = _martinmas()
    made = replace(state, made=tuple(sorted({**dict(state.made), "linctus": 1}.items())))
    assert _beats(made) == ["echo_josiah_round_left", "shop_last_morning_middling", "shop_maud_unanswered", "shop_few", "shop_kit_unanswered",
                              "shop_new_label", "cobb_call_forty"]


def test_the_better_the_counters_record_the_fuller_the_last_morning():
    state = _martinmas()
    (visit, _, _), = state.diagnosed
    answer = winners(shipped().cases[_world().content.visit_by_id[visit].case or ""])[0]

    def morning(right: int, broken: int = 0) -> str:
        served = replace(state, diagnosed=(*state.diagnosed, *((visit, answer.condition, answer.remedy),) * right),
                         let_down=(*state.let_down, *((visit, "none", 5),) * broken))
        return next(b for b in _beats(_unfixed(served)) if b in ("shop_few", "shop_some", "shop_many"))
    assert [morning(2), morning(3), morning(3, KEPT_BROKEN + 1)] == ["shop_some", "shop_many", "shop_some"], \
        "the walk's one wrong serve beside two right is 66%, beside three 75%; a promise past the kept edge thins it"


def test_wat_comes_to_the_window_when_kit_went_to_saltcote():
    state = _martinmas()
    beats = _beats(replace(state, results=(*state.results, ("wat_kit_cough", "kit_to_saltcote"))))
    assert beats == ["echo_josiah_round_left", "shop_last_morning_unmade_poor", "shop_maud_unanswered", "shop_few", "shop_kit_saltcote", "shop_new_label_unmade", "cobb_call_forty"]


def test_a_save_that_worked_a_night_never_sees_the_shop():
    assert _beats(_unfixed(replace(_martinmas(), workings=((40, "keeping"),)))) == ["spread_herald", "echo_josiah_round_left", "spread_notes", "spread_kept", "cobb_call_forty"]


def test_abner_s_last_offer_turned_down_is_echoed_on_the_ending_morning():
    state = _walk(frozenset({"abner_maud_water"}))
    assert ("abner_maud_water", "declined") in state.results
    assert _beats(state) == ["echo_abner_maud_water", "echo_josiah_round_left", "shop_last_morning_unmade_poor", "shop_few", "shop_kit_unanswered",
                              "shop_new_label_unmade", "cobb_call_forty"]


def test_the_ending_stays_fixed_and_a_save_changed_after_it_or_an_unfixed_ending_is_caught():
    w, state = _world(), _martinmas()
    worked = replace(state, day=state.day + 3, workings=((285, "keeping"),) * 6, slept=(286, 287, 288))
    assert ending(worked, w) == state.ending, "nothing after the ending day changes the ending shown"
    assert [v.detail for v in check_ending(state, worked, w)] == [
        "the_shop fixed, and a command changed ['workings', 'slept']"]
    assert check_ending(state, replace(state, day=state.day + 3, turn=state.turn + 1), w) == []
    unfrozen = replace(worked, ending=None)
    assert [v.detail for v in check_ending(replace(state, ending=None), unfrozen, w)] == [
        "the ending moved from the_shop:few to spread_thin:years after it was reached"]


def test_the_simulator_s_ending_check_goes_red_on_a_broken_rule():
    w = world()
    worked = on(trust={"a": 4}, finished={"a": 1})
    assert check_ending(on(day=9), worked, w) == []
    assert broken_rule(worked, w, Reached("shop", "shop", "few")) == "shop reached with 1 workings done"
    assert broken_rule(worked, w, Reached("thin", "spread_thin", "light")) == "thin reached with a way finished"
    assert broken_rule(on(), w, Reached("a_own", "patron", "light", "b")) == "a_own reached with none of its patrons' ways finished"
    assert broken_rule(worked, w, Reached("a_own", "patron", "light", "a")) == "a_own has its own patron a at the door"
    assert broken_rule(on(trust={"a": 4, "b": 3}, finished={"a": 1}), w, Reached("ab_mix", "mix", "light")) == \
        "ab_mix reached without the ways its row requires"
    assert broken_rule(on(trust={"a": 4}, finished={"a": 1, "b": 1}), w, Reached("ab_mix", "mix", "light")) == \
        "ab_mix reached with a patron's trust at 0 or below"


def test_nine_nights_at_the_back_step_needs_the_yard_report_heard():
    state, piece = _martinmas(), finishing_piece(_world(), "bryony")
    assert piece is not None
    stepped = replace(state, workings=tuple((d, "forgetting") for d in range(100, 108)),
                      learned=(*state.learned, (piece.id, 89)))
    nine = Reached("nine_nights", "patron", "light", None)
    assert broken_rule(stepped, _world(), nine) == (
        "nine_nights reached with Ebba at the back step and Bryony's report that she won't cross the yard unheard")
    assert broken_rule(replace(stepped, results=(*stepped.results, ("ebba_post_0", "seen"))), _world(), nine) is None
    assert broken_rule(replace(stepped, workings=stepped.workings[:3]), _world(), nine) is None


def test_a_wait_after_the_ending_is_fixed_changes_nothing_but_the_time_even_on_a_calendar_never_opened():
    w, state = _world(), _martinmas()
    # Spread thin closes on day 429's morning, so a wait from it is still a wait in play; the walked shop is over by then.
    state = replace(state, day=429, beat=0, ending=Reached("spread_thin", "spread_thin", "light", None), bar_introduced=False,
                    introduced=tuple(i for i in state.introduced if i[0] != "calendar"))
    after = apply(state, WaitFor("lammas"), w)
    assert check_ending(state, after, w) == []
