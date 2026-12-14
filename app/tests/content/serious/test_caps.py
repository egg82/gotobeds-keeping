"""The caps on a protected echo (docs/decisions/counter.md, "A serious case let down is echoed by its ailment"): an
ending whose case is serious or whose reply harms has its own count, kept against the season of the visit, is never
dropped after the hold, and outranks an ordinary echo for the day's one slot. Echo scenes for them are planted here over
the shipped world with its own serious echoes taken out."""
from dataclasses import replace
from functools import cache

from gotobeds_app import engine
from gotobeds_app.engine import When
from gotobeds_app.engine.counter.lapsing.pool_echo import QUIET, ailment, dropped, pool_state, window
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

FESTERED, FESTERED_HARVEST, CHAPPED, AMOS = "hob_hands_festered", "hob_hands_festered_harvest", "hob_hands_chapped", "amos_ache_stiff"
ANKLES = "ivy_ankles_standing_harvest"
HARMED = When(None, ("harmed",), pool="ivy")
PLANTED = {"echo_hob_festered_1": When(None, ("left", "missed"), pool="hob", ailment="festered"),
           "echo_hob_festered_2": When(None, ("left", "missed"), pool="hob", ailment="festered"),
           "echo_ivy_harmed": HARMED}
FULL = ("echo_wilf_left_1", "echo_wilf_left_2", "echo_wilf_left_3", "echo_amos_left_1")
"""Other villagers' echoes, one to fill each day of a window."""


@cache
def _shipped() -> engine.World:
    """The shipped world without its serious echoes: the caps below plant their own."""
    world = shipped().world()
    kept = tuple(s for s in world.content.scenes if s.when is None
                 or not any(c.ailment is not None or c.states == ("harmed",) for c in s.when.conditions))
    return replace(world, content=replace(world.content, scenes=kept))


@cache
def _world() -> engine.World:
    world = _shipped()
    like = next(s for s in world.content.scenes if s.id == "echo_hob_left_1")
    planted = tuple(replace(like, id=k, when=w) for k, w in PLANTED.items())
    return replace(world, content=replace(world.content, scenes=(*world.content.scenes, *planted)))


def _days(since: int) -> tuple[int, ...]:
    pool = _shipped().content.customers
    assert pool is not None and pool.echoes is not None
    rule = pool.echoes
    return window(_shipped(), since, rule, CHAPPED)


def _at(day: int, *let_down: tuple[str, str, int], shown: tuple[tuple[str, int], ...] = ()) -> engine.State:
    return replace(engine.new_game(6, _shipped()), day=day, let_down=let_down, pool_echoes=shown)


def test_an_ordinary_turn_away_earlier_in_the_season_does_not_swallow_a_serious_echo() -> None:
    world, day = _world(), _days(5)[0]
    shown = (("echo_hob_left_1", 4),)
    assert ailment(world, FESTERED) == "festered" and ailment(world, CHAPPED) is None
    assert pool_state(_at(day, (CHAPPED, "left", 1), (CHAPPED, "left", 5), shown=shown), world, "hob") == QUIET, \
        "control: a second ordinary turn-away that season is swallowed"
    assert pool_state(_at(day, (CHAPPED, "left", 1), (FESTERED, "left", 5), shown=shown), world, "hob", "festered") == "left"


def test_a_serious_case_left_on_the_seasons_last_played_day_still_gets_its_echo() -> None:
    world, days = _world(), _days(180)
    after = next(d.day for d in world.content.days.played if d.day > days[-1] and not d.quiet)
    full = tuple(zip(FULL, days))
    plain = _at(after, (CHAPPED, "left", 180), shown=full)
    assert pool_state(plain, world, "hob") == QUIET, "control: an ordinary one is dropped after the hold"
    assert dropped(replace(plain, day=days[-1]), plain, world) == ((CHAPPED, "left", len(days)),)
    serious = _at(after, (FESTERED, "left", 180), shown=full)
    assert pool_state(serious, world, "hob", "festered") == "left"
    assert dropped(replace(serious, day=days[-1]), serious, world) == ()


def test_the_count_belongs_to_the_visits_season() -> None:
    world = _world()
    green, harvest = _days(180)[0], _days(185)[0]
    shown = (("echo_hob_festered_1", green),)
    state = _at(harvest, (FESTERED, "left", 180), (FESTERED_HARVEST, "left", 185), shown=shown)
    assert pool_state(state, world, "hob", "festered") == "left"


def test_a_serious_echo_outranks_an_ordinary_one_which_waits_under_its_hold() -> None:
    world, days = _world(), _days(1)
    both = ((AMOS, "left", 1), (FESTERED, "left", 1))
    assert pool_state(_at(days[0], *both), _shipped(), "amos") == "left", "control: with no serious scene, no outranking"
    assert pool_state(_at(days[0], *both), world, "amos") == QUIET
    assert pool_state(_at(days[0], *both), world, "hob", "festered") == "left"
    assert pool_state(_at(days[1], *both, shown=(("echo_hob_festered_1", days[0]),)), world, "amos") == "left"


def test_ivys_foxglove_harm_plays_over_an_ordinary_echo_due_the_same_day() -> None:
    world, day = _world(), _days(1)[0]
    plain = next(v for v in world.content.customers.visits if world.content.visit_by_id[v].villager == "ivy"
                 and ailment(world, v) is None and v != ANKLES) if world.content.customers is not None else ""
    state = _at(day, (ANKLES, "harmed", 1), (plain, "left", 1), (AMOS, "left", 1))
    left = next(s.when for s in world.content.scenes if s.id == "echo_ivy_left_1")
    assert holds(_at(day, (plain, "left", 1)), world, left), "control: Ivy's ordinary echo is due alone"
    assert holds(state, world, HARMED) and not holds(state, world, left)
    assert pool_state(state, world, "amos") == QUIET
