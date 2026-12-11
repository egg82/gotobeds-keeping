"""A regular remembers their first case of the season (#769, `engine/standing/first_case.py`): serving a pool visit whose
outcome id alone says right or wrong writes it, a later serve in the season never replaces it, and the regular's next
visit says the line for how it went, naming what was given. A visit whose winning remedy also treats a second
condition writes nothing. The content check holds every eligible season to a right and a wrong line."""
from dataclasses import replace

from gotobeds_app.engine import Serve, State, Visit, World, apply, new_game
from gotobeds_app.engine.standing.first_case import FIRST_CASE_STATES, first_case, given as given_name, season_start
from gotobeds_app.content.news.first_case import check_first_cases
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped

LIB = shipped()
W: World = LIB.world()
THAW, GREEN = 19, 100


def visit(ident: str) -> Visit:
    return W.content.visit_by_id[ident]


def answer(v: Visit, right: bool) -> Answer:
    case = LIB.cases[v.case or ""]
    won = winners(case)
    return next(Answer(c, r) for c, rs in case.treats.items() for r in rs if (Answer(c, r) in won) == right)


def served(state: State, ident: str, right: bool) -> State:
    a = answer(visit(ident), right)
    return apply(replace(state, next_up=(ident,)), Serve(ident, a.condition, a.remedy), W)


def said_by(state: State, line: str) -> str | None:
    """The villager whose visit said `line` (the next of theirs to reach the counter), or None."""
    where = next((at for at, said, _ in state.said if said == line), None)
    return None if where is None else visit(where).villager


def at(day: int) -> State:
    """A new game on `day`, with Hob's Shrove line already told so that it does not take the stay the first-case line is read at."""
    return replace(new_game(1, W), day=day, said=(("hob_tooth_hollow", "hob_news_thaw_1", day - 1),))


def test_a_right_first_case_is_remembered_by_the_next_visit_naming_what_was_given() -> None:
    assert first_case(at(THAW), W, "hob") == "none"
    after = served(at(THAW), "hob_cough_chesty", True)
    assert first_case(after, W, "hob") == "right"
    given = answer(visit("hob_cough_chesty"), True).remedy
    assert given_name(after, W, "hob") == LIB.cases["cough_chesty"].remedy(given).name
    assert said_by(after, "hob_first_case_thaw_right") == "hob"


def test_a_wrong_first_case_says_the_wrong_line_and_a_later_right_one_does_not_replace_it() -> None:
    after = served(served(at(THAW), "hob_cough_chesty", False), "hob_stomach_indigestion", True)
    assert first_case(after, W, "hob") == "wrong"
    assert said_by(after, "hob_first_case_thaw_wrong") == "hob"
    assert said_by(after, "hob_first_case_thaw_right") is None


def test_the_record_is_the_seasons_own_and_another_villagers_is_apart() -> None:
    after = served(at(THAW), "hob_cough_chesty", True)
    assert first_case(replace(after, day=GREEN), W, "hob") == "none"
    assert first_case(after, W, "ivy") == "none"


def test_a_season_is_keyed_on_its_first_day_so_the_december_winter_is_not_januarys() -> None:
    """Winter is named twice a year (January to mid-February, and December). A record keyed on the season's name would be
    read again in December; keyed on the season's first day it is not. No pool visit comes in December today (play
    after the ending day is the ending's own scenes), so the old key's misreading was latent, not reached."""
    dec = next(d for d in range(14, 400) if W.calendar.facts(d).season == "winter")
    assert W.calendar.date_of(dec).month == 12 and season_start(W, dec) == dec and season_start(W, 5) == 1
    assert W.calendar.facts(dec + 3).season == W.calendar.facts(5).season
    after = served(at(5), "hob_cough_chesty", True)
    assert after.first_cases == (("hob", 1, "hob_cough_chesty"),)
    assert first_case(replace(after, day=10), W, "hob") == "right"
    assert first_case(replace(after, day=dec + 3), W, "hob") == "none"


def test_a_visit_whose_outcome_cannot_tell_writes_nothing_and_the_control_does() -> None:
    harvest = 200
    assert first_case(served(at(harvest), "hob_cough_dry_harvest", True), W, "hob") == "none"
    assert first_case(served(at(harvest), "hob_cough_chesty_harvest", True), W, "hob") == "right"


def test_each_regular_remembers_every_season_but_where_no_later_visit_is_free_to_say_it() -> None:
    """Wilf comes once in winter in every run, so no later winter visit of his is left to say a line. Hob's two winter
    visits and his harvest ones carry his story lines (the sour churn on day 9, the red heifer, the drove gate after Moss
    and his mark on the vestry list), which come first. Measured: none of those four seasons' lines was said in 170 runs
    (seeds 1-10, every player and policy variant), so they are not written."""
    covered = {(p.id, s) for p in W.content.villagers for n in p.news if n.when is not None
               and any(c.first_case == p.id for c in n.when.conditions)
               for c in n.when.conditions if c.season is not None for s in c.states}
    seasons = ("winter", "thaw", "green", "harvest")
    unsaid = {("wilf", "winter"), ("hob", "winter"), ("hob", "harvest")}
    assert covered == {(w, s) for w in ("hob", "ivy", "amos", "wilf") for s in seasons} - unsaid


def test_the_check_wants_both_lines_for_every_season_an_eligible_visit_comes_in() -> None:
    assert list(check_first_cases(W.content, LIB.cases, LIB.calendar)) == []
    hob = next(i for i, v in enumerate(W.content.villagers) if v.id == "hob")
    kept = tuple(n for n in W.content.villagers[hob].news if n.line != "hob_first_case_green_wrong")
    villagers = tuple(replace(v, news=kept) if i == hob else v for i, v in enumerate(W.content.villagers))
    found = list(check_first_cases(replace(W.content, villagers=villagers), LIB.cases, LIB.calendar))
    assert [(p.where, p.reason) for p in found] == [(f"villagers[{hob}].news.green.wrong", "missing_first_case")]


def test_the_check_refuses_an_unknown_state_or_villager() -> None:
    hob = next(i for i, v in enumerate(W.content.villagers) if v.id == "hob")
    news = W.content.villagers[hob].news
    j, first = next((j, n) for j, n in enumerate(news) if n.when is not None and n.when.first_case == "hob")
    assert first.when is not None and set(first.when.states) <= set(FIRST_CASE_STATES)
    bad = replace(first, when=replace(first.when, first_case="nobody", states=("cured",)))
    villagers = tuple(replace(v, news=(*news[:j], bad, *news[j + 1:])) if i == hob else v for i, v in enumerate(W.content.villagers))
    reasons = {p.reason for p in check_first_cases(replace(W.content, villagers=villagers), LIB.cases, LIB.calendar)}
    assert {"unknown_id", "unknown_state"} <= reasons
