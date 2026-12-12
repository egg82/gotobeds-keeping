"""The cart's lots keep the ingredient guarantee with one sourcing a day (`not_sourced_in_time`, `unsourced`): the shipped
rotation passes, a rotation planted without salt fails on Wilf's salt-jar want, and two inputs that only one day's single
sourcing could bring are flagged."""
from dataclasses import replace

from gotobeds_app.content import Problem, check_content
from gotobeds_app.engine import World, arrivals_on, unsourced
from gotobeds_app.services import shipped

FAILS = ("not_sourced_in_time", "not_offered_in_time")


def _problems(drop: str | None) -> list[Problem]:
    lib = shipped()
    lots = lib.content.lots
    assert lots is not None
    seasons = {k: tuple(tuple(x for x in load if x != drop) for load in loads) for k, loads in lots.seasons.items()}
    content = replace(lib.content, lots=replace(lots, seasons=seasons, unheld=tuple(x for x in lots.unheld if x != drop)))
    return [p for p in check_content(content, lib.calendar, lib.cases) if p.reason in FAILS]


def test_the_shipped_rotation_leaves_no_input_unsourced_and_one_without_salt_fails() -> None:
    assert _problems(None) == []
    planted = _problems("carter_order")
    salt = [p for p in planted if p.reason == "not_sourced_in_time" and p.where.startswith("scenes[")]
    assert any("salt" in p.detail for p in salt)


def test_a_rotation_dropping_one_made_remedys_good_fails_the_pool_promise_and_the_shipped_one_does_not() -> None:
    assert [p for p in _problems(None) if p.where.startswith("customers.pool[")] == []
    planted = [p for p in _problems("cart_ginger") if p.where.startswith("customers.pool[")]
    assert planted and all(p.reason == "not_offered_in_time" and p.detail[0] == "ginger" for p in planted)


def test_salt_and_spirits_on_one_cart_day_are_two_sourcings_and_a_cycle_of_carts_holds_them_both() -> None:
    world: World = shipped().world()
    day = next(d for d in range(3, 40) if any(a.by == "event" and {"salt", "spirits"} <= set(a.ingredients) for a in arrivals_on(world, d)))
    both = [("salt", 1), ("spirits", 1)]
    assert unsourced(world, both, day, day) == ("salt", "spirits")
    assert unsourced(world, both, day, day + 11) == ()
    assert unsourced(world, [("salt", 2)], day, day) == ("salt",)  # control: one bag a day


def _priced(world: World, wants: tuple[str, ...]) -> World:
    sourcing = tuple(replace(s, wants=wants) if s.supply.kind == "event" else s for s in world.content.sourcing)
    return World(world.calendar, replace(world.content, sourcing=sourcing))


def test_a_lot_counts_only_when_its_price_is_payable_by_a_player_on_no_patrons_route() -> None:
    world: World = shipped().world()
    day = next(d for d in range(3, 40) if any(a.by == "event" and "salt" in a.ingredients for a in arrivals_on(world, d)))
    assert unsourced(world, [("salt", 1)], day, day) == ()
    assert unsourced(_priced(world, ("sage",)), [("salt", 1)], day, day) == ()  # a herb the bed grows
    assert unsourced(_priced(world, ("sleep_tea",)), [("salt", 1)], day, day) == ()  # a remedy a known recipe makes from one
    assert unsourced(_priced(world, ("moonstone",)), [("salt", 1)], day, day) == ("salt",)  # a good nobody holds
    assert unsourced(_priced(world, ("moonstone",)), [("salt", 1)], day, day + 11) == ("salt",)
    assert day < 185 and unsourced(_priced(world, ("angelica_draught",)), [("salt", 1)], day, day) == ("salt",)  # its recipe is not known yet
    assert unsourced(_priced(world, ("angelica_draught",)), [("salt", 1)], 190, 200) == ()  # control: known by then
