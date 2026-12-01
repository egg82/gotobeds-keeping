"""Abner's later visits as shipped (story bible, "Abner Thew", visits 2 to 4 and his offer): Maud's ring is one object
across four visits, each releasing letting it out "like a hem" from where the last left it; a visit missed earlier makes
the next night cost more hours, never makes it unsolvable; the dropsy comes back once her years are freed; and the last
visit lets her keep changing or, if he was failed, sends her back to the water."""
from collections.abc import Mapping
from functools import cache

from gotobeds_app.content import Library
from gotobeds_app.services import shipped
from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.engine import EndSlot, Hung, Next, Serve, State, Unthread, World, apply, counter, new_game, release_work
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.sim import play


@cache
def lib() -> Library:
    return shipped()


def _condition(visit: str, remedy: str) -> str:
    case = lib().cases[next(v for v in lib().content.visits if v.id == visit).case or ""]
    return next(c for c, rs in case.treats.items() if remedy in rs)


def drive(serve: Mapping[str, str], until: int) -> tuple[State, list[int]]:
    """Play to the morning of day `until`: each visit in `serve` is served that remedy, every other beat is let go, and
    each releasing owed is unthreaded at night by its first winning plan. Also returns the hours each releasing needed."""
    world: World = lib().world()
    state, hours = new_game(1, world), list[int]()
    while state.day < until:
        beat = counter(state, world)
        if beat is not None:
            served = beat in serve and all(o.visit != beat for o in state.ledger)  # once served, Next asks no terms
            state = apply(state, Serve(beat, _condition(beat, serve[beat]), serve[beat]) if served else Next(), world)
            continue
        work = [w for w in release_work(state, world) if w.refused is None]
        if work:
            case = hanging(lib().unthreadings[work[0].release].case, work[0].off, work[0].settled)
            hours.append(case.hours)
            state = apply(state, Unthread(work[0].visit, unthread.winners(case)[0]), world)
            continue
        state = apply(state, EndSlot(), world)
    return state, hours


def maud(state: State) -> Hung | None:
    return next((h for h in state.wall if h.ring == "maud"), None)


RELEASE = {"abner_maud_sleep": "release_nights", "abner_maud_yesterday": "release_yesterday",
           "abner_maud_years": "release_years", "abner_maud_changing": "release_whole"}


def test_the_visits_fall_on_the_year_plans_days_and_owe_what_the_bible_asks() -> None:
    days = {b: d.day for d in lib().content.days.played for beats in d.beats.values() for b in beats}
    visits = {v.id: v for v in lib().content.visits}
    assert [days[b] for b in ("abner_maud_yesterday", "abner_maud_years", "abner_maud_dropsy", "abner_offer",
                              "abner_maud_changing", "abner_maud_water")] == [125, 176, 185, 215, 276, 276]
    assert [visits[v].due_in_days for v in ("abner_maud_yesterday", "abner_maud_years", "abner_maud_changing")] == [6, 5, 7]
    [offer_day] = [d for d in lib().content.days.played if d.day == 215]
    assert offer_day.ends_arc
    assert [lib().unthreadings[c].case.frees for c in ("maud_yesterday", "maud_years", "maud_whole")] == [
        ("nights", "twelfth"), ("nights", "twelfth", "years"), ("nights", "twelfth", "years", "maud")]


def test_each_releasing_lets_the_ring_out_from_where_the_last_left_it() -> None:
    state, hours = drive(RELEASE, 177)
    ring = maud(state)
    assert ring is not None and ring.settled == ("nights", "twelfth", "years")
    assert ring.off == ("lead", "taper", "ring_gold", "nail")
    assert hours == [1, 2, 1]
    results = dict(state.results)
    assert (results["abner_maud_yesterday"], results["abner_maud_years"]) == ("maud_yesterday", "maud_grey_hair")
    assert results["abner_maud_remembers"] == "seen" and "abner_sage_failed" not in results


def test_missed_visits_make_the_next_night_longer_and_the_last_releasing_ends_the_keeping() -> None:
    caught_up = {"abner_maud_sleep": "sleep_tea_maud", "abner_maud_yesterday": "sage_maud",
                 "abner_maud_years": "release_years", "abner_maud_changing": "release_whole"}
    state, hours = drive(caught_up, 278)
    assert hours == [4, 1]
    assert maud(state) is None and ("maud", "released") in state.released
    results = dict(state.results)
    assert results["abner_sage_failed"] == "seen" and results["abner_maud_changing"] == "maud_changing"


def test_failed_on_his_years_he_lets_her_go_back_to_the_water_and_offers_nothing() -> None:
    failed = {"abner_maud_sleep": "tonic_abner", "abner_maud_years": "tonic_maud", "abner_maud_water": "let_go_maud"}
    state, hours = drive(failed, 277)
    results = dict(state.results)
    assert hours == [] and results["abner_maud_water"] == "abner_let_go"
    assert maud(state) is None and ("maud", "let_go") in state.released
    assert not {"abner_maud_dropsy", "abner_maud_changing", "abner_offer"} & set(results)


def test_a_trusted_shop_has_his_offer_and_treats_her_dropsy_at_the_counter() -> None:
    run = play(lib(), 1, "diligent", 216)
    results = dict(run.state.results)
    assert (results["abner_maud_dropsy"], results["abner_offer"]) == ("abner_angelica", "seen")
    assert "ebba_route" in dict(run.state.learned) and dict(run.state.tried)["angelica_draught"] == 185
