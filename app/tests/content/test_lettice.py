"""Lettice's first two visits as shipped (story bible, "Lettice Crane", visits 1 and 2): Bryony's gossip on day ten, the
dream on day fifteen whose chart reads to asking about the door, and ten days later Jory's coat, which burns only if
she said what she did. The coat keys on her first visit's recorded result through each coat visit's `when`."""
from collections.abc import Callable

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.minigames.diagnosis import check_case
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
COATS = ("lettice_coat", "lettice_coat_held")


def visit(beat: str) -> engine.Visit:
    return next(v for v in LIB.content.visits if v.id == beat)


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(121):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    raise AssertionError("never reached")


def at(*beats: str) -> Callable[[engine.State], bool]:
    return lambda s: engine.counter(s, WORLD) in beats


def coat_after(serve: engine.Serve | None) -> engine.State:
    """The day-26 coat visit at the counter, after serving Lettice's first visit with `serve` (None lets her go)."""
    state = until(engine.replay(1, (), WORLD), at("lettice_dream"))
    if serve is not None:
        state = engine.apply(state, serve, WORLD)
    return until(state, at(*COATS))


def test_lettice_is_a_patron_with_a_face_and_a_page_and_her_visits_fall_on_the_plans_days():
    [lettice] = [v for v in LIB.content.villagers if v.id == "lettice"]
    assert (lettice.role, lettice.portrait) == ("patron", "lettice")
    assert any(p.villager == "lettice" for p in LIB.content.book.pages)
    days = {d.day: d.beats for d in LIB.content.days.played}
    assert days[9][engine.Slot.MORNING] == ("wat_kit_renewal", "amos_honey_winter")
    assert days[9][engine.Slot.AFTERNOON][1] == "bryony_jory_gossip"
    assert days[16][engine.Slot.MORNING][0] == "lettice_dream" and days[26][engine.Slot.MORNING][-2:] == COATS
    assert (visit("lettice_dream").due_in_days, visit("lettice_coat").due_in_days) == (5, 4)


def test_the_dream_chart_adds_a_third_mark_and_reads_to_asking_about_the_door():
    case = LIB.cases["lettice_dream"]
    verdict = check_case(case)
    assert verdict.ok and len(case.features) == 3 and verdict.min_reading >= 2
    assert {w.remedy for w in verdict.winners} == {"ask_door", "read_label"}
    for win in verdict.winners:
        reply = visit("lettice_dream").on_outcome[case.remedy(win.remedy).outcome]
        assert reply.meets == "real_problem" and reply.hands_over is None and reply.works is None
    assert {r.meets for r in visit("lettice_dream").on_outcome.values()} == {"real_problem", "request", "neither"}


def test_the_two_coat_charts_differ_only_in_whether_the_coat_came_in_and_the_second_response_to_their_own_answer():
    held, let_go = LIB.cases["lettice_coat_held"], LIB.cases["lettice_coat_let_go"]
    assert check_case(held).ok and check_case(let_go).ok
    assert held.features == let_go.features
    assert [(c.id, c.has) for c in held.conditions] == [(c.id, c.has) for c in let_go.conditions]
    assert {k for k in held.truth if held.truth[k] != let_go.truth[k]} == {"came_in"}
    own = {"held": "ask_ribbon", "let_go": "burn_at_home"}
    assert held.treats["held"] == ("tell_held", own["held"]) and let_go.treats["let_go"] == ("burn_with_her", own["let_go"])
    first = {k: v[0] for k, v in held.treats.items()}
    assert first == {k: v[0] for k, v in let_go.treats.items()}


def test_after_she_confesses_the_coat_comes_in_and_burns():
    state = coat_after(engine.Serve("lettice_dream", "guilt", "ask_door"))
    assert (state.day, engine.counter(state, WORLD)) == (26, "lettice_coat")
    win = next(w for w in check_case(LIB.cases["lettice_coat_let_go"]).winners if w.remedy == "burn_with_her")
    after = engine.apply(state, engine.Serve("lettice_coat", win.condition, win.remedy), WORLD)
    assert after.results[-1] == ("lettice_coat", "coat_burns")
    assert engine.trust(after, "lettice") == 4
    [name] = engine.list_names(after, WORLD)
    assert (name.patron, name.day) == ("lettice", 26), "the coat burning writes her name, first, on Ebba's list"
    assert next(e.text for e in LIB.content.grimoire.entries if e.id == name.entry) == "Lettice Crane"


def test_without_a_confession_the_coat_stops_at_the_step_and_will_not_burn():
    for serve in (engine.Serve("lettice_dream", "poor_sleep", "strong_tea"), None):
        state = coat_after(serve)
        assert (state.day, engine.counter(state, WORLD)) == (26, "lettice_coat_held")
        burned = engine.apply(state, engine.Serve("lettice_coat_held", "let_go", "burn_with_her"), WORLD)
        assert burned.results[-1] == ("lettice_coat_held", "coat_wont_burn")
        told = engine.apply(state, engine.Serve("lettice_coat_held", "held", "tell_held"), WORLD)
        assert told.results[-1] == ("lettice_coat_held", "coat_held")
        assert all(b != "lettice_coat" for b, _ in told.results)
        assert engine.list_names(burned, WORLD) == engine.list_names(told, WORLD) == ()
