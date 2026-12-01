"""Which jars a save has earned (`engine.earned`): each kind of `earned_by` against the shipped content, earned exactly
when the derivation it reads says so. States are built by hand from the fields each kind reads; ids come from the
shipped content, never retyped where the content can be asked."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine.endings.reached import Reached
from gotobeds_app.engine.standing.achievements import has_earned
from gotobeds_app.services import shipped

WORLD = shipped().world()
START = engine.State(seed=0, day=1, slot=engine.Slot.MORNING, hours_left=0, turn=0)


def _finishing(patron: str) -> str:
    return next(e.id for e in engine.pieces(WORLD, patron) if e.finishes)


def _reply(meets: str) -> tuple[str, str]:
    """A (visit, outcome) whose reply meets `meets`."""
    return next((v.id, o) for v in WORLD.content.visits for o, r in v.on_outcome.items() if r.meets == meets)


def test_every_kind_can_be_asked_and_the_shipped_shelf_uses_each():
    for kind in engine.EARNED_BY:
        assert has_earned(START, WORLD, engine.Achievement("x", "t", "l", kind, "any", "draft")) is False
    assert {a.by for a in WORLD.content.achievements} == set(engine.EARNED_BY)


def test_a_new_game_has_earned_nothing():
    assert engine.earned(START, WORLD) == ()


def test_a_way_is_earned_by_its_finishing_piece_and_no_other():
    others = tuple((e.id, 3) for e in engine.pieces(WORLD, "bryony") if e.learned is not None and not e.finishes)
    assert "way_bryony" not in engine.earned(replace(START, learned=others), WORLD)
    assert engine.earned(replace(START, learned=((_finishing("bryony"), 9),)), WORLD) == ("way_bryony",)


def test_any_name_on_ebbas_list_earns_the_name_jar():
    entry = next(e.id for e in WORLD.content.grimoire.entries if e.about == ("list", "lettice"))
    assert engine.earned(replace(START, learned=((entry, 40),)), WORLD) == ("first_name",)


def test_the_saltcote_jar_needs_the_count_taken_and_moved():
    law = WORLD.content.saltcote
    assert law is not None
    gran_kept = replace(START, day=law.day, results=(("bryony_keep_gran", "gran_kept"),))
    assert engine.saltcote_counted(gran_kept, WORLD) == law.always
    assert "saltcote_moved" not in engine.earned(gran_kept, WORLD)
    moved = replace(START, day=law.day)
    assert engine.saltcote_counted(moved, WORLD) != law.always
    assert "saltcote_moved" in engine.earned(moved, WORLD)
    assert "saltcote_moved" not in engine.earned(replace(moved, day=law.day - 1), WORLD)


def test_a_releasing_earns_its_jar_and_a_keeping_does_not():
    assert "first_release" not in engine.earned(replace(START, workings=((4, "keeping"),)), WORLD)
    assert "first_release" in engine.earned(replace(START, workings=((4, "keeping"), (6, "releasing"))), WORLD)


def test_the_real_trouble_jar_needs_a_concluded_reply_that_met_the_real_problem():
    assert "real_trouble" not in engine.earned(replace(START, results=(_reply("request"),)), WORLD)
    assert "real_trouble" in engine.earned(replace(START, results=(_reply("request"), _reply("real_problem"))), WORLD)
    visit, _ = _reply("real_problem")
    assert "real_trouble" not in engine.earned(replace(START, results=((visit, "none"),)), WORLD)


def test_an_ending_jar_is_earned_by_the_ending_reached_and_no_other():
    jar = next(a for a in WORLD.content.achievements if a.by == "ending")
    other = next(e.id for e in WORLD.content.endings.endings if e.id != jar.of) if WORLD.content.endings else ""
    assert jar.spoiler
    assert jar.id not in engine.earned(replace(START, ending=Reached(other, "patron", "light")), WORLD)
    assert jar.id in engine.earned(replace(START, ending=Reached(jar.of, "patron", "light")), WORLD)


def test_every_ending_has_its_jar_and_every_ending_jar_is_a_spoiler():
    assert WORLD.content.endings is not None
    jars = {a.of: a for a in WORLD.content.achievements if a.by == "ending"}
    assert set(jars) == {e.id for e in WORLD.content.endings.endings}
    assert all(a.spoiler for a in jars.values())
    assert not any(a.spoiler for a in WORLD.content.achievements if a.by != "ending")
